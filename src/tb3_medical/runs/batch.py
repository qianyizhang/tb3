"""Explicit batches of independent single-case Harbor launches."""

from __future__ import annotations

import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .. import core, storage
from ..errors import MedicalError
from ..experiments.tasks import task_files
from ..types import Document
from . import execute, runtime


def recover(root: Path, identity: str, preview: Document) -> Document | None:
    """Reconcile a crash after collection. Never assume an absent result is safe to retry."""
    folder = storage.inside(root, Path(".local/attempts") / core.identifier(identity))
    rows = core.load(root)
    attempt = rows.get(identity)
    if not attempt or not (folder / "execution.json").is_file():
        return None
    if any(
        attempt.get(k) != preview[k]
        for k in (
            "experiment_id",
            "case",
            "task_digest",
            "agent",
            "model",
            "reasoning_effort",
            "diagnostic",
        )
    ):
        raise MedicalError("Attempt does not match batch plan")
    receipt = storage.read_object(folder / "execution.json")
    if receipt.get("attempt_id") != identity or receipt.get("execution_state") == "running":
        return None
    launches = [
        row
        for row in rows.values()
        if row.get("attempt_id") == identity and row.get("evaluation_kind") == "execution"
    ]
    if len(launches) != 1:
        return None
    core.verify_inputs(root, launches[0]["evidence"])
    observations = [
        row
        for row in rows.values()
        if row.get("attempt_id") == identity and row.get("evaluation_kind") == "result"
    ]
    if len(observations) != 1:
        return None
    frozen = rows[attempt["freeze_id"]]
    if (
        observations[0].get("task_digest") != preview["task_digest"]
        or task_files(storage.inside(root, frozen["snapshot_path"])) != frozen["files"]
    ):
        return None
    core.verify_inputs(root, observations[0]["evidence"])
    return execute.launch_result(folder, receipt, observations)


def run(
    root: Path,
    experiment: str,
    cases: list[str],
    *,
    batch_id: str,
    jobs: int,
    retries: int,
    transport_retries: int | None = None,
    resume: bool,
    launch: bool,
    executable: str,
    model: str,
    effort: str,
    diagnostic: bool,
    agent_env_file: Path | None,
) -> Document:
    if not cases or len(set(cases)) != len(cases):
        raise MedicalError("Select unique cases")
    if jobs < 1 or retries not in range(3):
        raise MedicalError("Use positive concurrency and zero to two preflight retries")
    folder = storage.inside(root, Path(".local/batches") / core.identifier(batch_id))

    manifest = folder / "plan.json"
    # A legacy batch never authorized replacements after inference began.
    legacy = (
        resume and manifest.exists() and "transport_retries" not in storage.read_object(manifest)
    )
    if transport_retries is None:
        transport_retries = 0 if legacy else 2
    if transport_retries not in range(3):
        raise MedicalError("Use zero to two transport retries")
    transport_budget = transport_retries
    environment = execute.agent_environment(root, agent_env_file)

    def invoke(
        case: str, *, preview: bool, digest: str | None = None, state: Document | None = None
    ) -> Document:
        def mark(identity: str) -> None:
            assert state is not None
            state.update(status="running", active_attempt=identity)
            storage.atomic_write(folder / f"{case}.state.json", state)

        return execute.run(
            root,
            experiment,
            "codex",
            executable,
            case=case,
            model=model,
            effort=effort,
            diagnostic=diagnostic,
            agent_env_file=agent_env_file,
            preview=preview,
            expected_digest=digest,
            expected_env=environment,
            on_attempt=None if preview else mark,
        )

    previews = {core.identifier(case): invoke(case, preview=True) for case in cases}
    if any(k != v["case"] for k, v in previews.items()):
        raise MedicalError("Select the exact case IDs from the experiment")
    plan: Document = {
        "id": batch_id,
        "cases": previews,
        "order": cases,
        "jobs": jobs,
        "preflight_retries": retries,
        "harbor": executable,
        "explicit_colima_route": runtime.selected(),
    }
    if not legacy or transport_budget:
        plan["transport_retries"] = transport_budget
    if not launch:
        return {**plan, "executes": False}

    cancelled = threading.Event()

    def dispatch(case: str) -> Document:
        path = folder / f"{case}.state.json"
        state = storage.read_object(path)
        if state.get("case") != case:
            raise MedicalError("Case checkpoint does not belong to the selected case")

        def save(status: str) -> Document:
            if status == "completed":
                state.pop("error_type", None)
            state["status"] = status
            storage.atomic_write(path, state)
            return state

        try:
            if state["attempts"] and state["attempts"][-1]["execution_state"] == "completed":
                saved = state["attempts"][-1]
                if recover(root, saved["attempt_id"], previews[case]) != saved:
                    return save("unresolved")
                return save("completed")
            if state.get("active_attempt"):
                result = recover(root, state["active_attempt"], previews[case])
                if result is None:
                    return save("unresolved")
                state["attempts"].append(result)
                del state["active_attempt"]
            while True:
                history = state["attempts"]
                if history:
                    last = history[-1]
                    if last["execution_state"] == "completed":
                        return save("completed")
                    if last.get("retryable_transport"):
                        allowed = (
                            sum(bool(r.get("retryable_transport")) for r in history)
                            <= transport_budget
                        )
                    elif last["retryable_preflight"]:
                        allowed = sum(bool(r["retryable_preflight"]) for r in history) <= retries
                    else:
                        allowed = False
                    if not allowed:
                        return save("blocked")
                    # Check original proof again before starting another attempt.
                    proof = recover(root, last["attempt_id"], previews[case])
                    if proof is None or proof != last:
                        return save("blocked")
                if cancelled.is_set():
                    return save("pending")
                result = invoke(
                    case, preview=False, digest=previews[case]["task_digest"], state=state
                )
                history.append(result)
                del state["active_attempt"]
                save("collected")
        except (MedicalError, OSError, ValueError, subprocess.SubprocessError) as exc:
            state["error_type"] = type(exc).__name__
            return save(
                "unresolved" if state.get("active_attempt") or state["attempts"] else "blocked"
            )

    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with runtime.exclusive(folder / "owner.lock"), runtime.lease("batch", batch_id):
        if resume:
            if any(not (folder / f"{case}.state.json").is_file() for case in cases):
                raise MedicalError(
                    "Missing batch checkpoint. Inspect existing attempts before resuming"
                )
            if not manifest.exists() or storage.read_object(manifest) != plan:
                raise MedicalError("Resume requires the original batch plan and task digests")
        elif manifest.exists():
            raise MedicalError("Batch already exists. Review it before using --resume")
        else:
            for case in cases:
                storage.write_new(
                    folder / f"{case}.state.json",
                    {"case": case, "status": "pending", "attempts": []},
                )
            storage.write_new(manifest, plan)
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            try:
                states = list(pool.map(dispatch, cases))
            except BaseException:
                cancelled.set()
                raise
    return {
        "id": batch_id,
        "cases": states,
        "counts": {
            status: sum(row["status"] == status for row in states)
            for status in ("completed", "blocked", "pending", "unresolved")
        },
        "execution_state": "completed"
        if all(s["status"] == "completed" for s in states)
        else "error",
    }
