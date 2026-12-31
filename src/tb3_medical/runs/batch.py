"""Explicit batches of independent single-case Harbor launches."""

from __future__ import annotations

import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .. import core, harbor, storage
from ..errors import MedicalError
from ..experiments.controls import condition_matches
from ..experiments.tasks import task_files, validate_case
from ..types import Document, Records
from . import execute, runtime, supervision


def recover(root: Path, identity: str, preview: Document, rows: Records) -> Document | None:
    """Reconcile a crash after collection. Never assume an absent result is safe to retry."""
    folder = storage.inside(root, Path(".local/attempts") / core.identifier(identity))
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
    sources = list((folder / "job").glob("*/result.json"))
    if not observations or len(sources) != 1:
        return None
    source = sources[0].relative_to(root).as_posix()
    if any(
        r["source_result"] != source or r["experiment_id"] != attempt["experiment_id"]
        for r in observations
    ):
        return None
    latest = max(observations, key=lambda row: (row["collected_at"], row["id"]))
    frozen = rows[attempt["freeze_id"]]
    if (
        not condition_matches(attempt, latest)
        or latest.get("task_digest") != preview["task_digest"]
        or latest.get("task_checksum") != receipt["harbor_task_checksum"]
        or task_files(storage.inside(root, frozen["snapshot_path"])) != frozen["files"]
    ):
        return None
    # Import verifies the live hashes and also detects newly added artifacts.
    current = harbor.import_trial(root, sources[0])
    if (
        current.evidence_sha256 != latest["evidence_sha256"]
        or [item.model_dump() for item in current.evidence] != latest["evidence"]
    ):
        return None
    return execute.launch_result(folder, receipt, [latest])


def reconcile(root: Path, plan: Document, state: Document, rows: Records) -> None:
    """Use append-only attempts for ordering and evidence, never mutable retry counters."""
    case = state["case"]
    history = state["attempts"]
    ids = [item["attempt_id"] for item in history]
    if state.get("active_attempt"):
        ids.append(state["active_attempt"])
    journal = sorted(
        (a["batch_index"], a["id"])
        for a in rows.values()
        if a["kind"] == "attempt" and a.get("batch_id") == plan["id"] and a["case"] == case
    )
    if (plan.get("indexed_attempts") or journal) and journal != list(enumerate(ids)):
        raise MedicalError("Batch attempt history differs from immutable run records")
    if len(ids) != len(set(ids)):
        raise MedicalError("Duplicate batch attempt")
    verified: list[Document] = []
    for index, identity in enumerate(ids):
        result = recover(root, identity, plan["cases"][case], rows)
        if result is None:
            raise MedicalError("Missing or ambiguous attempt evidence")
        if index < len(history) and result != history[index]:
            # Recollection may resolve an incomplete result, never authorize a new read.
            if (
                index != len(ids) - 1
                or result["execution_state"] != "completed"
                or history[index]["execution_state"] == "completed"
            ):
                raise MedicalError("Batch attempt evidence changed")
        if index < len(ids) - 1 and not (
            result.get("retryable_transport") or result["retryable_preflight"]
        ):
            raise MedicalError("An earlier attempt cannot authorize replacement")
        verified.append(result)
    state["attempts"] = verified
    state.pop("active_attempt", None)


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
    original = storage.read_object(manifest) if resume and manifest.exists() else None
    legacy = original is not None and "transport_retries" not in original
    indexed = original is None or "indexed_attempts" in original
    if transport_retries is None:
        transport_retries = 0 if legacy else 2
    if transport_retries not in range(3):
        raise MedicalError("Use zero to two transport retries")
    transport_budget = transport_retries
    if not model or not effort:
        raise MedicalError("Name the model and effort")
    environment = execute.agent_environment(root, agent_env_file)
    # Planning is read-only. Each launch still revalidates the current task and controls.
    exp = core.lookup(root, experiment)
    planning_hashes: dict[Path, dict[str, str]] = {}
    previews = {
        core.identifier(case): execute.preview_task(
            validate_case(root, exp, case, planning_hashes=planning_hashes),
            "codex",
            model,
            effort,
            diagnostic,
            environment,
        )
        for case in cases
    }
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
    if indexed:
        plan["indexed_attempts"] = True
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

        def mark(identity: str) -> tuple[str, int]:
            state.update(status="running", active_attempt=identity)
            storage.atomic_write(path, state)
            return batch_id, len(state["attempts"])

        def save(status: str, reason: str | None = None) -> Document:
            if reason:
                state["reason"] = reason
            else:
                state.pop("reason", None)
            if status == "completed":
                state.pop("error_type", None)
            state["status"] = status
            storage.atomic_write(path, state)
            return state

        try:
            if resume:
                reconcile(root, plan, state, resume_rows)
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
                        return save(
                            "blocked",
                            "retry_budget_exhausted"
                            if last.get("retryable_transport") or last["retryable_preflight"]
                            else last.get("failure_reason", "no_verdict"),
                        )
                    proof = recover(root, last["attempt_id"], previews[case], core.load(root))
                    if proof is None or proof != last:
                        return save("unresolved", "changed_retry_evidence")
                if not indexed:
                    return save("unresolved", "legacy_attempt_history")
                if cancelled.is_set():
                    return save("pending")
                state.pop("reason", None)
                state.pop("error_type", None)
                result = execute.run(
                    root,
                    experiment,
                    "codex",
                    executable,
                    case=case,
                    model=model,
                    effort=effort,
                    diagnostic=diagnostic,
                    agent_env_file=agent_env_file,
                    expected_digest=previews[case]["task_digest"],
                    expected_env=environment,
                    on_attempt=mark,
                )
                history.append(result)
                del state["active_attempt"]
                save("collected")
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            state["error_type"] = type(exc).__name__
            return save(
                "unresolved"
                if resume or state.get("active_attempt") or state.get("attempts")
                else "blocked",
                "reconciliation_failed"
                if resume and not state.get("active_attempt")
                else "launch_failed",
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
        resume_rows = core.load(root) if resume else {}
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


def status(root: Path, batch_id: str) -> Document:
    """Read checkpoint summaries without taking a lease or requiring staged credentials."""
    folder = storage.inside(root, Path(".local/batches") / core.identifier(batch_id))
    plan = storage.read_object(folder / "plan.json")
    if plan["id"] != batch_id:
        raise MedicalError("Wrong batch plan")
    summaries = []
    for case in plan["order"]:
        state = storage.read_object(folder / f"{core.identifier(case)}.state.json")
        if state["case"] != case:
            raise MedicalError("Wrong case checkpoint")
        history = state["attempts"]
        active = state.get("active_attempt")
        last = history[-1] if history else {}
        # A retry is consumed when its successor is dispatched.
        replaced = history if active else history[:-1]
        item: Document = {
            "case": case,
            "status": state["status"],
            "phase": state["status"],
            "attempt_id": active or last.get("attempt_id"),
            "attempt_count": len(history) + int(bool(active)),
            "last_activity_at": last.get("finished_at"),
            "reason": state.get("reason") or state.get("error_type"),
            "last_failure": next(
                (r["failure_reason"] for r in reversed(history) if r.get("failure_reason")), None
            ),
            "phase_seconds": last.get("phase_seconds"),
            "retries": {
                kind: {
                    "used": sum(bool(r.get("retryable_" + kind)) for r in replaced),
                    "budget": plan.get(kind + "_retries", 0),
                }
                for kind in ("preflight", "transport")
            },
        }
        if active:
            item.update(
                supervision.activity(
                    storage.inside(root, Path(".local/attempts") / core.identifier(active))
                )
            )
        summaries.append(item)
    return {"id": batch_id, "cases": summaries, "executes": False}
