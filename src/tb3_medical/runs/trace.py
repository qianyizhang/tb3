"""Locate trace files declared by an indexed attempt."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .. import harbor, storage
from ..errors import MedicalError
from .index import RunSummary, label, launch_job, recorded_job


@dataclass(frozen=True, slots=True)
class TraceFile:
    path: str
    kind: Literal["trajectory", "session"]


@dataclass(frozen=True, slots=True)
class RunTrace:
    attempt_id: str
    trace_declared: bool
    job: str | None
    receipt_path: str | None
    receipt_status: str
    receipt_state: str | None
    candidate_trials: tuple[str, ...]
    ambiguous_trials: bool
    files: tuple[TraceFile, ...]
    status: Literal["available", "missing", "ambiguous", "unsafe"]


def _receipt(root: Path, run: RunSummary) -> tuple[str, str | None]:
    if run.execution_path is None:
        return "not-declared", None
    if launch_job(run.attempt_id, run.execution_path) is None:
        return "ownership-mismatch", None
    try:
        path = storage.inside(root, run.execution_path)
        if not path.is_file():
            return "not-retained", None
        record = storage.read_object(path)
    except (MedicalError, OSError, ValueError):
        return "unreadable", None
    if record.get("attempt_id") != run.attempt_id:
        return "ownership-mismatch", None
    return "present", label(record.get("execution_state"))


def locate_trace(root: Path, run: RunSummary) -> RunTrace:
    receipt_status, receipt_state = _receipt(root, run)
    job = launch_job(run.attempt_id, run.execution_path)
    trials: list[Path] = []
    unsafe = False
    try:
        if run.source_result:
            source = storage.inside(root, run.source_result)
            if job and not source.is_relative_to(root / job):
                raise MedicalError("Source result is outside the attempt's launch job")
            trials = [source.parent] if source.parent != root and source.parent.is_dir() else []
            job = job or recorded_job(run.source_result)
        elif job:
            trials = harbor.candidate_trials(root, storage.inside(root, job))
        elif run.execution_path:
            unsafe = True
    except MedicalError:
        unsafe = True
    files: list[TraceFile] = []
    for trial in trials:
        traces = harbor.trace_locations(root, trial)
        if harbor.safe_trial_file(root, traces.trajectory):
            files.append(TraceFile(traces.trajectory.relative_to(root).as_posix(), "trajectory"))
        files.extend(
            TraceFile(path.relative_to(root).as_posix(), "session")
            for path in traces.sessions
            if harbor.safe_trial_file(root, path)
        )
    return RunTrace(
        run.attempt_id,
        run.trace_declared,
        job.as_posix() if job else None,
        run.execution_path,
        receipt_status,
        receipt_state,
        tuple(trial.relative_to(root).as_posix() for trial in trials),
        len(trials) > 1,
        tuple(files),
        "unsafe"
        if unsafe
        else "ambiguous"
        if len(trials) > 1
        else "available"
        if files
        else "missing",
    )


def select_trace(trace: RunTrace, path: str | None) -> TraceFile:
    choices = ", ".join(file.path for file in trace.files)
    if path is not None:
        for file in trace.files:
            if file.path == path:
                return file
        raise MedicalError(
            f"Trace file is not a listed choice: {path}. Available: {choices or 'none'}"
        )
    if not trace.files:
        raise MedicalError("No local trace files available")
    if not trace.ambiguous_trials:
        trajectory = next((file for file in trace.files if file.kind == "trajectory"), None)
        if trajectory:
            return trajectory
        if len(trace.files) == 1:
            return trace.files[0]
    raise MedicalError(f"Ambiguous trace; select a listed file with --file. Available: {choices}")
