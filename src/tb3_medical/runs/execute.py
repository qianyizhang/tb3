"""Launch frozen tasks, collect observations and retain execution records."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .. import core as c
from .. import harbor, storage
from ..errors import MedicalError
from ..experiments.controls import ExperimentAssessment, condition_matches
from ..experiments.tasks import (
    FrozenTask,
    ValidatedTask,
    freeze_exact,
    task_files,
    task_validate,
    tree_digest,
)
from ..types import Document, Pathish, Records
from . import retry, runtime
from .supervision import deadline, phase_seconds, run_harbor


@dataclass(frozen=True, slots=True)
class ResultState:
    execution: Literal["error", "running", "planned", "completed"]
    outcome: Literal["pass", "fail", "no_verdict"]


def result_state(imported: harbor.ImportedTrial) -> ResultState:
    classification = imported.classification
    if classification == "execution_error":
        return ResultState("error", "no_verdict")
    if classification == "incomplete":
        return ResultState("running" if imported.started_at else "planned", "no_verdict")
    if classification in {"model_pass", "control_pass"}:
        return ResultState("completed", "pass")
    if classification in {"model_failure_candidate", "control_fail"}:
        return ResultState("completed", "fail")
    return ResultState("completed", "no_verdict")


type TerminalExecution = Literal["interrupted", "error", "completed"]


@dataclass(frozen=True, slots=True)
class VerifiedTaskBinding:
    task_digest: str
    checksum: str

    @property
    def proof(self) -> str:
        return self.task_digest + self.checksum


@dataclass(frozen=True, slots=True)
class CollectionBinding:
    """Candidate ownership and task identity; verification is trial-specific."""

    attempt_id: str | None = None
    task_digest: str | None = None
    checksum: str | None = None
    launcher_execution: TerminalExecution | None = None

    def verify(self, trial: harbor.ImportedTrial) -> VerifiedTaskBinding | None:
        if self.task_digest and self.checksum is not None and self.checksum == trial.task_checksum:
            return VerifiedTaskBinding(self.task_digest, self.checksum)
        return None


@dataclass(frozen=True, slots=True)
class ObservationState:
    execution: Literal["error", "running", "planned", "completed", "interrupted"]
    outcome: Literal["pass", "fail", "no_verdict"]
    partial: bool


def resolve_observation_state(
    trial: harbor.ImportedTrial, launcher_execution: TerminalExecution | None = None
) -> ObservationState:
    imported = result_state(trial)
    partial = trial.classification == "incomplete"
    execution = launcher_execution if partial and launcher_execution else imported.execution
    return ObservationState(execution, imported.outcome, partial)


def resolve_collection_binding(root: Path, rows: Records, source: Path) -> CollectionBinding:
    """A launched attempt owns its output, including collection after interruption."""
    owned = next(
        (
            row
            for row in rows.values()
            if row["kind"] == "attempt"
            and row.get("execution_path")
            and source.is_relative_to(storage.inside(root, row["execution_path"]).parent / "job")
        ),
        None,
    )
    if not owned:
        return CollectionBinding()
    receipt = storage.read_object(storage.inside(root, owned["execution_path"]))
    frozen = rows[owned["freeze_id"]]
    unchanged = task_files(storage.inside(root, frozen["snapshot_path"])) == frozen["files"]
    digest = checksum = None
    trials = list(
        (storage.inside(root, owned["execution_path"]).parent / "job").glob("*/result.json")
    )
    if (
        receipt.get("attempt_id") == owned["id"]
        and trials == [source]
        and receipt.get("frozen_payload_unchanged")
        and unchanged
    ):
        digest, checksum = frozen["task_digest"], receipt["harbor_task_checksum"]
    terminal = receipt.get("execution_state")
    # Normalize the extensible launcher receipt once, at its read boundary.
    launcher: TerminalExecution | None = None
    if terminal == "interrupted":
        launcher = "interrupted"
    elif terminal == "error":
        launcher = "error"
    elif terminal == "completed":
        launcher = "completed"
    return CollectionBinding(owned["id"], digest, checksum, launcher)


def evaluation_from_trial(
    trial: harbor.ImportedTrial,
    *,
    observation_id: str,
    attempt_id: str,
    experiment: Document,
    state: ObservationState,
    verified: VerifiedTaskBinding | None,
    collected_at: str,
) -> Document:
    """Project the importer contract to the established evaluation wire format."""
    row = {
        **trial.model_dump(mode="python"),
        "schema_version": 2,
        "kind": "evaluation",
        "evaluation_kind": "result",
        "id": observation_id,
        "attempt_id": attempt_id,
        "experiment_id": experiment["id"],
        "group_id": experiment["group_id"],
        "collected_at": collected_at,
        "execution_state": state.execution,
        "outcome": state.outcome,
        "partial": state.partial,
        "task_digest": verified.task_digest if verified else None,
        "freeze_checksum_verified": verified is not None,
    }
    row["source_classification"] = row.pop("classification")
    row.pop("qualifying_final_trial", None)
    return row


def collect(root: Pathish, experiment: str, sources: Sequence[str]) -> list[Document]:
    root = Path(root).resolve()
    rows = c.load(root)
    exp = c.record_by_id(rows, experiment)
    if exp["kind"] != "experiment":
        raise MedicalError("Collect into an experiment")
    results = []
    for index, source in enumerate(sources):
        if index:
            rows = c.load(root)
        source_path = storage.inside(root, source)
        imported = harbor.import_trial(root, source_path)
        current_binding = resolve_collection_binding(root, rows, source_path)
        prior = next(
            (
                r
                for r in rows.values()
                if r["kind"] == "evaluation" and r.get("source_result") == imported.source_result
            ),
            None,
        )
        identity = (
            prior["attempt_id"]
            if prior
            else current_binding.attempt_id
            or "attempt-" + hashlib.sha256(imported.source_result.encode()).hexdigest()[:24]
        )
        if identity in rows and rows[identity]["experiment_id"] != experiment:
            raise MedicalError("The attempt already belongs to another experiment")
        if identity not in rows:
            attempt = {
                "schema_version": 2,
                "kind": "attempt",
                "id": identity,
                "group_id": exp["group_id"],
                "experiment_id": experiment,
                "source_result": imported.source_result,
                "diagnostic": True,
            }
            storage.write_new(c.local_run_path(root, attempt), attempt)
        verified = current_binding.verify(imported)
        state = resolve_observation_state(imported, current_binding.launcher_execution)
        mismatch = current_binding.attempt_id is not None and not condition_matches(
            rows[current_binding.attempt_id],
            imported.model_dump(include={"agent", "model", "reasoning_effort"}),
        )
        if mismatch:
            verified = None
            state = ObservationState("error", "no_verdict", state.partial)
        proof = verified.proof if verified else ""
        latest = c.execution_observations(rows).get(identity)
        if latest and all(
            latest.get(field) == value
            for field, value in {
                "source_result": imported.source_result,
                "evidence_sha256": imported.evidence_sha256,
                "freeze_checksum_verified": verified is not None,
                "task_digest": verified.task_digest if verified else None,
                "execution_state": state.execution,
                "outcome": state.outcome,
                "partial": state.partial,
            }.items()
        ):
            results.append(latest)
            continue
        # Repeated identical collection is idempotent, but A -> B -> A is a new
        # observation. Include its predecessor so old bytes cannot hide a return.
        predecessor = latest["id"] if latest else ""
        key = (
            "observation-"
            + hashlib.sha256(
                (identity + imported.evidence_sha256 + proof + predecessor).encode()
            ).hexdigest()[:24]
        )
        row = evaluation_from_trial(
            imported,
            observation_id=key,
            attempt_id=identity,
            experiment=exp,
            state=state,
            verified=verified,
            collected_at=c.now(),
        )
        if mismatch:
            row["failure_reason"] = "condition_mismatch"
            row["warnings"].append("Agent, model or effort differs from the launch condition.")
        storage.write_new(c.local_run_path(root, row), row)
        results.append(row)
    return results


def retain(root: Pathish, identities: Sequence[str]) -> Document:
    """Copy selected run records to their experiment without moving local evidence."""
    root = Path(root).resolve()
    rows = c.projection(root)
    selected = {}
    for identity in identities:
        attempt = rows.get(identity)
        if not attempt or attempt["kind"] != "attempt":
            raise MedicalError(f"Select a known attempt: {identity}")
        if attempt["current"].get("execution_state") == "running":
            raise MedicalError(f"Wait for the attempt to stop before retaining it: {identity}")
        if frozen := attempt.get("freeze_id"):
            selected[frozen] = rows[frozen]
        selected[identity] = attempt
        selected.update(
            (row["id"], row)
            for row in rows.values()
            if row["kind"] == "evaluation" and row["attempt_id"] == identity
        )

    copies = {}
    for row in selected.values():
        source = storage.inside(root, row["record_path"])
        if source.is_relative_to(root / c.LOCAL_RUN_RECORDS):
            experiment = rows[row["experiment_id"]]
            destination = Path(experiment["record_path"]).parent / c.run_record_filename(row)
            copies[storage.inside(root, destination)] = source.read_bytes()
    for target, payload in copies.items():
        try:
            storage.publish_bytes(target, payload)
        except FileExistsError:
            if target.read_bytes() != payload:
                raise MedicalError(f"Conflicting retained record: {target}") from None
    return {
        "attempts": list(identities),
        "records": [str(path.relative_to(root)) for path in copies],
    }


def harbor_checksum(executable: str, snapshot: Path) -> str:
    resolved = Path(shutil.which(executable) or executable).resolve()
    python = resolved.parent / "python"
    if not python.is_file():
        raise MedicalError("Select the Harbor executable in its runtime environment")
    digest = subprocess.check_output(
        [
            str(python),
            "-c",
            "import sys; from dirhash import dirhash; print(dirhash(sys.argv[1], 'sha256'))",
            str(snapshot),
        ],
        text=True,
        timeout=300,
    ).strip()
    if not harbor.checksum(digest):
        raise MedicalError("Could not establish the selected Harbor task checksum")
    return digest


def agent_environment(root: Pathish, path: Pathish | None) -> dict[str, str]:
    """Load explicit local runtime settings without exposing values in records."""
    if path is None:
        return {}
    source = Path(path).expanduser()
    if not source.is_absolute():
        source = Path(root) / source
    try:
        values = json.loads(source.read_text())
    except (OSError, ValueError) as exc:
        raise MedicalError(f"Cannot read agent environment JSON: {source}") from exc
    if not isinstance(values, dict):
        raise MedicalError("Agent environment must be a JSON object of string values")
    result: dict[str, str] = {}
    for key, value in values.items():
        if (
            not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key)
            or not isinstance(value, str)
            or "\x00" in value
        ):
            raise MedicalError("Agent environment requires valid variable names and string values")
        result[key] = value
    return result


def _prepare_launch(
    root: Pathish, validated: ValidatedTask, agent: str, *, diagnostic: bool
) -> FrozenTask:
    if not diagnostic and agent == "codex":
        assessment = ExperimentAssessment(root, c.load(root))
        assessment.require_launch(validated.experiment["id"], tree_digest(validated.file_hashes))
    return freeze_exact(root, validated)


def preview_task(
    validated: ValidatedTask,
    agent: str,
    model: str | None,
    effort: str | None,
    diagnostic: bool,
    agent_env: dict[str, str],
) -> Document:
    return {
        "experiment_id": validated.experiment["id"],
        "case": validated.case["id"],
        "agent": agent,
        "model": model,
        "reasoning_effort": effort,
        "diagnostic": diagnostic,
        "task_digest": tree_digest(validated.file_hashes),
        "task_path": str(validated.directory),
        "executes": False,
        "agent_env_keys": sorted(agent_env),
    }


def run(
    root: Pathish,
    experiment: str,
    agent: str,
    executable: str,
    *,
    case: str | None = None,
    model: str | None = None,
    effort: str | None = None,
    agent_env_file: Pathish | None = None,
    diagnostic: bool = False,
    preview: bool = False,
    expected_digest: str | None = None,
    expected_env: dict[str, str] | None = None,
    on_attempt: Callable[[str], tuple[str, int]] | None = None,
) -> Document:
    if agent == "codex" and not model:
        raise MedicalError("Name the model condition")
    agent_env = agent_environment(root, agent_env_file)
    if expected_env is not None and agent_env != expected_env:
        raise MedicalError("Agent settings changed during batch dispatch")
    validated = task_validate(root, experiment, case)
    if expected_digest is not None and tree_digest(validated.file_hashes) != expected_digest:
        raise MedicalError("Task changed after batch planning")
    if preview:
        return preview_task(validated, agent, model, effort, diagnostic, agent_env)
    reserve = 0
    if runtime.selected():
        size = sum((validated.directory / name).stat().st_size for name in validated.file_hashes)
        reserve = 3 * size + 1024 * runtime.MIB
    with runtime.lease("run", experiment, reserve=reserve):
        frozen = _prepare_launch(root, validated, agent, diagnostic=diagnostic)
        checksum = harbor_checksum(executable, frozen.snapshot_path)
        return _launch(
            root,
            validated,
            agent,
            executable,
            frozen,
            checksum,
            agent_env,
            model,
            effort,
            diagnostic,
            on_attempt,
        )


def _launch(
    root: Pathish,
    validated: ValidatedTask,
    agent: str,
    executable: str,
    frozen: FrozenTask,
    checksum: str,
    agent_env: dict[str, str],
    model: str | None,
    effort: str | None,
    diagnostic: bool,
    on_attempt: Callable[[str], tuple[str, int]] | None,
) -> Document:
    experiment = validated.experiment["id"]
    identity = c.uid("attempt")
    timeout = deadline(frozen.snapshot_path)
    position = on_attempt(identity) if on_attempt else None
    out = Path(root) / ".local/attempts" / identity
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    attempt = {
        "schema_version": 2,
        "kind": "attempt",
        "id": identity,
        "experiment_id": experiment,
        "group_id": validated.experiment["group_id"],
        "freeze_id": frozen.id,
        "task_digest": frozen.digest,
        "case": validated.case["id"],
        "agent": agent,
        "model": model,
        "reasoning_effort": effort,
        "diagnostic": diagnostic,
        "agent_env_keys": sorted(agent_env),
        "execution_state": "running",
        "observed_at": c.now(),
        "execution_path": str((out / "execution.json").relative_to(root)),
    }
    if position:
        attempt["batch_id"], attempt["batch_index"] = position
    storage.write_new(c.local_run_path(root, attempt), attempt)
    config_agent: Document = {"name": agent, "env": agent_env, "kwargs": {}}
    if model:
        config_agent["model_name"] = model
    if effort:
        config_agent["kwargs"]["reasoning_effort"] = effort
    config = {
        "job_name": "job",
        "jobs_dir": str(out),
        "n_attempts": 1,
        "n_concurrent_trials": 1,
        "retry": {"max_retries": 0},
        "environment": {"type": "docker"},
        "agents": [config_agent],
        "tasks": [{"path": str(frozen.snapshot_path)}],
        "artifacts": ["/app"],
    }
    storage.write_new(out / "config.json", config)
    (out / "config.json").chmod(0o600)
    receipt: Document = {
        "attempt_id": identity,
        "execution_state": "running",
        "started_at": c.now(),
        "harbor_task_checksum": checksum,
        "timeout_seconds": timeout,
    }
    storage.write_new(out / "execution.json", receipt)
    try:
        with (out / "launcher.log").open("x") as log:
            process = run_harbor(
                [executable, "run", "--config", str(out / "config.json")],
                cwd=root,
                stdout=log,
                timeout=timeout,
            )
        receipt.update(
            execution_state="completed" if process.returncode == 0 else "error",
            exit_code=process.returncode,
        )
    except subprocess.TimeoutExpired:
        receipt.update(
            execution_state="error", error_type="TimeoutExpired", failure_reason="launcher_timeout"
        )
    except BaseException as exc:
        receipt.update(
            execution_state="interrupted" if isinstance(exc, KeyboardInterrupt) else "error",
            error_type=type(exc).__name__,
        )
        raise
    finally:
        receipt["finished_at"] = c.now()
        receipt["phase_seconds"] = phase_seconds(out, receipt)
        receipt["frozen_payload_unchanged"] = frozen.unchanged()
        storage.atomic_write(out / "execution.json", receipt)
        key = c.uid("execution")
        evaluation = {
            "schema_version": 2,
            "kind": "evaluation",
            "evaluation_kind": "execution",
            "id": key,
            "attempt_id": identity,
            "experiment_id": experiment,
            "group_id": validated.experiment["group_id"],
            "execution_state": receipt["execution_state"],
            "outcome": "no_verdict",
            "collected_at": receipt["finished_at"],
            "partial": True,
            "evidence": [c.evidence(root, attempt["execution_path"])],
        }
        storage.write_new(c.local_run_path(root, evaluation), evaluation)
    sources = [str(p.relative_to(root)) for p in sorted((out / "job").glob("*/result.json"))]
    observations = collect(root, experiment, sources)
    return launch_result(out, receipt, observations)


def launch_result(out: Path, receipt: Document, observations: list[Document]) -> Document:
    """Leave the raw process receipt intact. A launch expects exactly one bound verdict."""
    row = observations[0] if len(observations) == 1 else {}
    bound = (
        row.get("attempt_id") == receipt["attempt_id"]
        and row.get("freeze_checksum_verified") is True
        and receipt.get("frozen_payload_unchanged") is True
    )
    complete = (
        receipt["execution_state"] in ("completed", "interrupted")
        and bound
        and row.get("execution_state") == "completed"
        and row.get("partial") is False
        and row.get("outcome") in {"pass", "fail"}
    )
    eligible = (
        bound
        and receipt["execution_state"] == "completed"
        and row.get("execution_state") == "error"
        and row.get("agent") == "codex"
        and row.get("partial") is False
        and bool(row.get("finished_at"))
        and row.get("exception_type") in (None, "NonZeroAgentExitCodeError")
        and row.get("reward") != 1
    )
    result: Document = {
        **receipt,
        "launcher_state": receipt["execution_state"],
        "observation_state": row.get("execution_state"),
        "execution_state": "completed" if complete else "error",
        "outcome": row["outcome"] if complete else "no_verdict",
        "collected": [item["id"] for item in observations],
        "retryable_preflight": False,
    }
    if complete or result.get("failure_reason"):
        return result
    if not row:
        reason = "ambiguous_results" if observations else "missing_result"
    elif not bound:
        reason = row.get("failure_reason") or "unbound_result"
    elif row["partial"]:
        reason = "partial_result"
    elif any(e["label"] == harbor.TRANSPORT_LOG for e in row["evidence"]):
        reason = "transport_degraded"
        result["retryable_transport"] = eligible and retry.stopped_without_answer(out, row)
    elif eligible and retry.transient_preflight(out, row):
        reason = "transient_preflight"
        result["retryable_preflight"] = True
    else:
        reason = row.get("exception_type") or "no_verdict"
    result["failure_reason"] = reason
    return result
