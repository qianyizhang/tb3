"""Prepare, execute and collect a selected task; never launch from inspection."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from . import core as c
from . import harbor, storage
from .errors import MedicalError
from .types import Document, Pathish, Records


@dataclass(frozen=True, slots=True)
class ValidatedTask:
    """Resolved inputs for one operation; callers treat nested mappings as read-only."""

    experiment: Document
    case: Document
    directory: Path
    file_hashes: dict[str, str]


def task_files(path: Pathish) -> dict[str, str]:
    result = {}
    for file in sorted(Path(path).rglob("*")):
        if file.is_symlink():
            raise MedicalError(f"Task contains a symlink: {file}")
        if file.is_file() and "__pycache__" not in file.parts and file.suffix != ".pyc":
            result[file.relative_to(path).as_posix()] = storage.sha(file)
    return result


def tree_digest(files: Mapping[str, str]) -> str:
    """Hash task files with the established compact JSON encoding."""
    return hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def new(root: Pathish, group: str, key: str, title: str) -> Document:
    owner = c.lookup(root, group)
    if owner["kind"] != "group" or key in c.load(root):
        raise MedicalError("Select a group and an unused experiment ID")
    c.identifier(key)
    base = c.destination(root, owner, "experiments") / key
    base.mkdir(parents=True, exist_ok=False)
    row = {
        "schema_version": 2,
        "kind": "experiment",
        "id": key,
        "group_id": group,
        "title": title,
        "experiment_stage": "draft",
        "assessment": "not_assessed",
        "historical": False,
        "protocol": "protocol.md",
        "task_path": str((base / "task").relative_to(root)),
    }
    storage.write_new(base / "experiment.toml", row)
    (base / "protocol.md").write_text(
        f"# {title}\n\n## Question and method\n\n## Inputs and reference\n\n## Findings and limits\n"
    )
    task = base / "task"
    for folder in ("environment", "tests", "solution"):
        (task / folder).mkdir(parents=True)
    (task / "instruction.md").write_text("# Task\n\nDescribe the requested deliverable.\n")
    (task / "task.toml").write_text(
        'version = "1.0"\n[agent]\ntimeout_sec = 600.0\n[verifier]\ntimeout_sec = 60.0\n[environment]\nbuild_timeout_sec = 600.0\ncpus = 1\nmemory_mb = 2048\nstorage_mb = 4096\n'
    )
    (task / "environment/Dockerfile").write_text("FROM python:3.12-slim\nWORKDIR /app\n")
    for name in ("tests/test.sh", "solution/solve.sh"):
        (task / name).write_text(
            '#!/bin/sh\nset -eu\necho "Implement the verifier/oracle before qualification" >&2\nexit 1\n'
        )
    return row


def task_spec(experiment: Document, case: str | None = None) -> Document:
    tasks: list[Document] = experiment.get("tasks", [])
    if tasks:
        if case is None and len(tasks) == 1:
            return tasks[0]
        for task in tasks:
            if task["id"] == case:
                return task
        raise MedicalError("Choose --case from: " + ", ".join(t["id"] for t in tasks))
    if experiment.get("task_path"):
        return {"id": "default", "task_path": experiment["task_path"]}
    raise MedicalError("Historical evidence only; no maintained task recipe is declared")


def task_validate(root: Pathish, experiment: str, case: str | None = None) -> ValidatedTask:
    exp = c.lookup(root, experiment)
    if exp["kind"] != "experiment":
        raise MedicalError("Select an experiment")
    spec = task_spec(exp, case)
    task = storage.inside(root, spec["task_path"])
    required = (
        "instruction.md",
        "task.toml",
        "environment/Dockerfile",
        "tests/test.sh",
        "solution/solve.sh",
    )
    missing = [name for name in required if not (task / name).is_file()]
    if missing:
        raise MedicalError("Missing task inputs; prepare first: " + ", ".join(missing))
    tomllib.loads((task / "task.toml").read_text())
    return ValidatedTask(exp, spec, task, task_files(task))


def prepare(
    root: Pathish,
    experiment: str,
    case: str | None = None,
    execute: bool = False,
    *,
    input_root: Pathish | None = None,
    output: Pathish | None = None,
) -> Document:
    exp = c.lookup(root, experiment)
    spec = task_spec(exp, case)
    if exp.get("method") in {"landmarks", "task_package"}:
        from .methods import method_for

        return method_for(root, exp).prepare(spec, execute, input_root=input_root, output=output)
    command = exp.get("prepare_command", [])
    if execute:
        if not command or not all(isinstance(x, str) for x in command):
            raise MedicalError("No preparation command; author the task files directly")
        subprocess.run(command, cwd=root, check=True)
    return {"command": command, "executed": execute, "task_path": spec["task_path"]}


def freeze(root: Pathish, experiment: str, case: str | None = None) -> Document:
    validated = task_validate(root, experiment, case)
    digest = tree_digest(validated.file_hashes)
    key = "freeze-" + hashlib.sha256((experiment + digest).encode()).hexdigest()[:24]
    records = c.load(root)
    if key in records:
        restore_freeze(root, records[key])
        return records[key]
    snapshot = Path(root) / ".local/freezes" / digest / "task"
    if not snapshot.exists():
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(
            validated.directory, snapshot, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
    if (
        task_files(snapshot) != validated.file_hashes
        or task_files(validated.directory) != validated.file_hashes
    ):
        raise MedicalError("Task changed while preparing its exact snapshot")
    row = {
        "schema_version": 2,
        "kind": "freeze",
        "id": key,
        "experiment_id": experiment,
        "group_id": validated.experiment["group_id"],
        "case": validated.case["id"],
        "created_at": c.now(),
        "task_digest": digest,
        "files": validated.file_hashes,
        "source_path": validated.case["task_path"],
        "snapshot_path": str(snapshot.relative_to(root)),
    }
    storage.write_new(c.local_run_path(root, row), row)
    return row


def restore_freeze(root: Pathish, frozen: Document) -> Path:
    snapshot = storage.inside(root, frozen["snapshot_path"])
    if not snapshot.exists():
        source = storage.inside(root, frozen["source_path"])
        if task_files(source) != frozen["files"]:
            raise MedicalError("Restore the selected frozen inputs before replay or execution")
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, snapshot, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if task_files(snapshot) != frozen["files"]:
        raise MedicalError("Frozen task bytes changed")
    return snapshot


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
    if receipt.get("frozen_payload_unchanged") and unchanged:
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
    exp = c.lookup(root, experiment)
    if exp["kind"] != "experiment":
        raise MedicalError("Collect into an experiment")
    results = []
    for source in sources:
        source_path = storage.inside(root, source)
        imported = harbor.import_trial(root, source_path)
        rows = c.load(root)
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


def check_controls(root: Pathish, digest: str, *, pending_review: Document | None = None) -> None:
    rows = c.projection(root, pending_review=pending_review)
    available = set()
    unavailable = []
    blocked = []
    for row in c.execution_observations(rows).values():
        if row.get("task_digest") != digest or row.get("agent") not in {"oracle", "nop"}:
            continue
        owner = rows[rows[row["attempt_id"]]["experiment_id"]]
        state = owner["current"]
        if state["assessment"] in {"needs_review", "invalidated"}:
            blocked.append(
                f"{row['attempt_id']} (owner {owner['id']}, {state['assessment']}): "
                + state.get("assessment_reason", "Owner assessment requires a usable scoped review")
            )
            continue
        if (
            row.get("freeze_checksum_verified")
            and row["execution_state"] == "completed"
            and not row.get("partial")
            and row["outcome"] == ("pass" if row["agent"] == "oracle" else "fail")
        ):
            try:
                c.verify_inputs(root, row.get("evidence", []))
            except MedicalError as exc:
                unavailable.append(str(exc))
                continue
            available.add(row["agent"])
    if not {"oracle", "nop"}.issubset(available):
        raise MedicalError(
            "Verified runs require current oracle pass and no-op fail on this task from "
            "experiments without unresolved review flags; use --diagnostic for exploration"
            + (". Blocked controls: " + "; ".join(blocked) if blocked else "")
            + (". Unavailable evidence: " + "; ".join(unavailable) if unavailable else "")
        )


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
) -> Document:
    if agent == "codex" and not model:
        raise MedicalError("Name the model condition")
    agent_env = agent_environment(root, agent_env_file)
    validated = task_validate(root, experiment, case)
    if preview:
        return {
            "experiment_id": experiment,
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
    if not diagnostic and agent == "codex":
        state = c.projection(root)[experiment]["current"]
        if state.get("assessment") in {"needs_review", "invalidated"}:
            raise MedicalError("Resolve the experiment issue or use an explicitly diagnostic run")
        check_controls(root, tree_digest(validated.file_hashes))
    frozen = freeze(root, experiment, case)
    snapshot = restore_freeze(root, frozen)
    checksum = harbor_checksum(executable, snapshot)
    identity = c.uid("attempt")
    out = Path(root) / ".local/attempts" / identity
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    attempt = {
        "schema_version": 2,
        "kind": "attempt",
        "id": identity,
        "experiment_id": experiment,
        "group_id": validated.experiment["group_id"],
        "freeze_id": frozen["id"],
        "task_digest": frozen["task_digest"],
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
        "tasks": [{"path": str(snapshot)}],
        "artifacts": ["/app"],
    }
    storage.write_new(out / "config.json", config)
    (out / "config.json").chmod(0o600)
    receipt: Document = {
        "attempt_id": identity,
        "execution_state": "running",
        "started_at": c.now(),
        "harbor_task_checksum": checksum,
    }
    storage.write_new(out / "execution.json", receipt)
    try:
        with (out / "launcher.log").open("x") as log:
            process = subprocess.run(
                [executable, "run", "--config", str(out / "config.json")],
                cwd=root,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        receipt.update(
            execution_state="completed" if process.returncode == 0 else "error",
            exit_code=process.returncode,
        )
    except BaseException as exc:
        receipt.update(
            execution_state="interrupted" if isinstance(exc, KeyboardInterrupt) else "error",
            error_type=type(exc).__name__,
        )
        raise
    finally:
        receipt["finished_at"] = c.now()
        receipt["frozen_payload_unchanged"] = task_files(snapshot) == frozen["files"]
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
    receipt["collected"] = [r["id"] for r in collect(root, experiment, sources)]
    return receipt


def qualify_attempt(
    root: Pathish, experiment: str, identity: str, *, pending_review: Document | None = None
) -> Document:
    """Reassess a diagnostic attempt using existing exact inputs and controls.

    This establishes local control eligibility, not current submission approval.
    """
    rows = c.projection(root, pending_review=pending_review)
    attempt = rows[identity]
    if attempt["kind"] != "attempt" or attempt["experiment_id"] != experiment:
        raise MedicalError("Select an attempt from the reviewed experiment")
    if rows[experiment]["current"]["assessment"] in {"needs_review", "invalidated"}:
        raise MedicalError("Resolve the experiment issue in a usable scoped review first")
    if not attempt.get("freeze_id"):
        raise MedicalError("This historical attempt has no verified task binding")
    frozen = rows[attempt["freeze_id"]]
    restore_freeze(root, frozen)
    check_controls(root, frozen["task_digest"], pending_review=pending_review)
    selected = c.execution_observations(rows).get(identity)
    if not (
        selected
        and selected["execution_state"] == "completed"
        and selected["outcome"] in {"pass", "fail"}
        and not selected.get("partial")
        and selected.get("task_digest") == frozen["task_digest"]
        and selected.get("freeze_checksum_verified")
    ):
        raise MedicalError("No normally completed scoring observation bound to that exact task")
    c.verify_inputs(root, selected.get("evidence", []))
    return {
        "attempt_id": identity,
        "observation_id": selected["id"],
        "task_digest": frozen["task_digest"],
        "scope": "Local exact-task controls verified; target submission rules still apply.",
    }


def bundle(
    root: Pathish,
    experiment_id: str,
    destination: Pathish,
    *,
    case: str | None = None,
    input_root: Pathish | None = None,
    include_flagged: bool = False,
) -> Document:
    """Freeze a research handoff and retain its review state and lineage."""
    from . import task_package

    experiment = c.lookup(root, experiment_id)
    state = c.projection(root)[experiment_id]["current"]
    flagged = state.get("assessment") in {"needs_review", "invalidated"}
    if flagged and not include_flagged:
        raise MedicalError(
            "Selected evidence needs review; use --include-flagged for a research handoff"
        )
    result = task_package.materialize(
        root,
        experiment["reproduction_manifest"],
        destination,
        case=case,
        input_root=input_root,
        assessments={experiment_id: state},
    )
    digest = storage.sha(Path(result["destination"]) / "manifest.json")
    row = {
        "schema_version": 2,
        "kind": "export",
        "id": "export-" + digest[:24],
        "experiment_ids": [experiment_id],
        "recipe": experiment["reproduction_manifest"],
        "manifest_sha256": digest,
        "submission_status": "draft",
        "review_flags_at_export": {experiment_id: state} if flagged else {},
        "evidence": [c.evidence(root, experiment["reproduction_manifest"])],
        "scope": "Prepared-input reproduction bundle; no submission qualification.",
    }
    target = Path(root) / "exports/records" / (row["id"] + ".json")
    if not target.exists():
        storage.write_new(target, row)
    return {**result, "record": row["id"], "source_assessments": {experiment_id: state}}


def replay_package(
    root: Pathish,
    experiment: Document,
    package_root: Pathish,
    manifest: Document,
    case: str | None,
    python: str,
) -> Document:
    """Append replay observations without changing historical execution outcomes."""
    from . import task_package

    result = task_package.replay(package_root, manifest, case, python)
    records = c.load(root)
    recipe = experiment["reproduction_manifest"]
    for item in result["replays"]:
        source = records[item["source_evaluation"]]
        signature = json.dumps(
            [storage.sha(Path(package_root) / "manifest.json"), item], sort_keys=True
        )
        key = "replay-" + hashlib.sha256(signature.encode()).hexdigest()[:24]
        row = {
            "schema_version": 2,
            "kind": "evaluation",
            "id": key,
            "group_id": experiment["group_id"],
            "experiment_id": experiment["id"],
            "attempt_id": item["attempt_id"],
            "source_evaluation": item["source_evaluation"],
            "evaluation_kind": "saved_output_replay",
            "case": item["case"],
            "execution_state": source["execution_state"],
            "outcome": source["outcome"],
            "collected_at": c.now(),
            "metrics": item["metrics"],
            "replay_matches": item["matches"],
            "exact_match": item["exact_match"],
            "evidence": [c.evidence(root, recipe)],
            "package_manifest_sha256": storage.sha(Path(package_root) / "manifest.json"),
            "scope": result["scope"] + "; same attempt, no new model execution or qualification.",
        }
        if key not in records:
            storage.write_new(c.local_run_path(root, row), row)
            records[key] = row
        item["id"] = key
    return result
