"""Read indexed execution metadata without walking raw job trees."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from . import core, harbor, storage, task_catalog
from .errors import MedicalError
from .types import Document

type Purpose = Literal["research", "control", "smoke", "unknown"]
type Sort = Literal["newest", "oldest", "duration", "reward", "tokens"]

TIMING_FIELDS = ("total", "setup", "agent", "verifier")
TOKEN_FIELDS = ("n_input_tokens", "n_cache_tokens", "n_output_tokens")


def label(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def timestamp(value: object) -> float | None:
    if isinstance(value, str):
        try:
            date = datetime.fromisoformat(value)
            return date.replace(tzinfo=date.tzinfo or UTC).timestamp()
        except (ValueError, OverflowError, OSError):
            pass
    return None


@dataclass(frozen=True, slots=True)
class CatalogueLink:
    task_id: str
    role: str | None
    scope: str | None


@dataclass(frozen=True, slots=True)
class RunSummary:
    attempt_id: str
    experiment_id: str
    group_id: str
    case: str | None
    condition: str | None
    harbor_task_id: str | None
    catalogue_tasks: tuple[CatalogueLink, ...]
    task_label: str
    task_digest: str | None
    harbor_task_checksum: str | None
    agent: str | None
    model: str | None
    reasoning_effort: str | None
    purpose: Purpose
    diagnostic: bool | None
    execution_state: str | None
    outcome: str | None
    reward: float | None
    exception_type: str | None
    partial: bool | None
    timing: dict[str, float | None]
    usage: dict[str, float | None]
    started_at: str | None
    finished_at: str | None
    observed_at: str | None
    collected_at: str | None
    evaluation_id: str | None
    source_result: str | None
    source_sha256: str | None
    trace_declared: bool
    declared_trace_paths: tuple[str, ...]
    execution_path: str | None
    record_path: str
    retained: bool

    @property
    def catalogue_task_id(self) -> str | None:
        ids = {link.task_id for link in self.catalogue_tasks}
        return next(iter(ids)) if len(ids) == 1 else None

    @property
    def date(self) -> float | None:
        for value in (self.started_at, self.observed_at, self.finished_at, self.collected_at):
            if (date := timestamp(value)) is not None:
                return date
        return None

    @property
    def total_tokens(self) -> float | None:
        # Harbor's cached token count is a subset of input tokens.
        inputs, outputs = self.usage["n_input_tokens"], self.usage["n_output_tokens"]
        return inputs + outputs if inputs is not None and outputs is not None else None


@dataclass(frozen=True, slots=True)
class RunFilters:
    include_all: bool = False
    task: str | None = None
    case: str | None = None
    experiment: str | None = None
    group: str | None = None
    model: str | None = None
    agent: str | None = None
    execution_state: str | None = None
    outcome: str | None = None
    diagnostic: str | None = None

    def matches(self, run: RunSummary) -> bool:
        diagnostic = "unknown" if run.diagnostic is None else "yes" if run.diagnostic else "no"
        return (
            (self.include_all or run.purpose == "research")
            and (self.task is None or self.task in (run.harbor_task_id, run.catalogue_task_id))
            and all(
                requested is None or requested == recorded
                for requested, recorded in (
                    (self.case, run.case),
                    (self.experiment, run.experiment_id),
                    (self.group, run.group_id),
                    (self.model, run.model),
                    (self.agent, run.agent),
                    (self.execution_state, run.execution_state or "unknown"),
                    (self.outcome, run.outcome or "unknown"),
                    (self.diagnostic, diagnostic),
                )
            )
        )


@dataclass(frozen=True, slots=True)
class RunDetail:
    run: RunSummary
    attempt: Document
    evaluation: Document | None
    history: tuple[Document, ...]


def launch_job(attempt_id: str, receipt: str | None) -> Path | None:
    expected = Path(".local/attempts") / attempt_id / "execution.json"
    return expected.parent / "job" if receipt and Path(receipt) == expected else None


def recorded_job(source_result: str | None) -> Path | None:
    if source_result:
        source = Path(source_result)
        if not source.is_absolute() and ".." not in source.parts and len(source.parts) >= 3:
            # An individual Harbor result belongs to one trial within a job.
            job = source.parent.parent
            if job.as_posix() not in {"runs", "jobs", ".local", ".artifacts"}:
                return job
    return None


def _purpose(agent: str | None, model: str | None, smoke: bool) -> Purpose:
    if smoke:
        return "smoke"
    if agent in {"oracle", "nop"}:
        return "control"
    if agent == "codex" or (model and agent not in {"none", "unknown"}):
        return "research"
    return "unknown"


def _boolean(value: object) -> bool | None:
    return value if isinstance(value, bool) else None


class RunIndex:
    """One workbench record snapshot shared by run projections and history."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.records = core.load(self.root)
        self.executions = core.execution_observations(self.records)
        self.links: dict[str, list[CatalogueLink]] = defaultdict(list)
        catalogue = storage.inside(self.root, task_catalog.DEFAULT_CATALOG)
        if catalogue.is_file():
            for entry in task_catalog.collection(self.root, task_catalog.DEFAULT_CATALOG)[
                "entries"
            ]:
                for link in entry.get("experiments", []):
                    self.links[link["id"]].append(
                        CatalogueLink(
                            entry["id"], label(entry.get("role")), label(link.get("scope"))
                        )
                    )
        self.smoke_jobs = harbor.smoke_job_paths(self.root)

    def _summary(self, attempt: Document) -> RunSummary:
        identity, experiment = attempt["id"], attempt["experiment_id"]
        observation = self.executions.get(identity, {})
        freeze = self.records.get(attempt.get("freeze_id") or "", {})
        harbor_task = harbor.machine_label(observation.get("task_id"))
        if harbor_task == "unknown" or (harbor_task == "task" and attempt.get("freeze_id")):
            harbor_task = None
        links = tuple(sorted(self.links[experiment], key=lambda link: link.task_id))
        catalogue = links[0].task_id if len({link.task_id for link in links}) == 1 else None
        source = label(observation.get("source_result")) or label(attempt.get("source_result"))
        receipt = label(attempt.get("execution_path"))
        agent = label(observation.get("agent")) or label(attempt.get("agent"))
        model = label(observation.get("model")) or label(attempt.get("model"))
        job = launch_job(identity, receipt) or recorded_job(source)
        declared_traces = []
        for entry in observation.get("evidence", []):
            if trace_path := label(entry.get("path")):
                path = Path(trace_path)
                if path.name == "trajectory.json" or (
                    "sessions" in path.parts and path.suffix == ".jsonl"
                ):
                    declared_traces.append(trace_path)
        return RunSummary(
            attempt_id=identity,
            experiment_id=experiment,
            group_id=attempt["group_id"],
            case=label(attempt.get("case") or freeze.get("case") or observation.get("case")),
            condition=label(attempt.get("condition") or observation.get("condition")),
            harbor_task_id=harbor_task,
            catalogue_tasks=links,
            task_label=harbor_task or catalogue or experiment,
            task_digest=harbor.checksum(observation.get("task_digest"))
            or harbor.checksum(attempt.get("task_digest"))
            or harbor.checksum(freeze.get("task_digest")),
            harbor_task_checksum=harbor.checksum(observation.get("task_checksum")),
            agent=agent,
            model=model,
            reasoning_effort=label(observation.get("reasoning_effort"))
            or label(attempt.get("reasoning_effort")),
            purpose=_purpose(agent, model, job in self.smoke_jobs),
            diagnostic=_boolean(attempt.get("diagnostic")),
            execution_state=label(
                observation.get("execution_state") or attempt.get("execution_state")
            ),
            outcome=label(observation.get("outcome")),
            reward=harbor.number(observation.get("reward")),
            exception_type=label(
                observation.get("exception_type") or attempt.get("exception_type")
            ),
            partial=_boolean(observation.get("partial")),
            timing={
                field: harbor.number(harbor.obj(observation.get("timing")).get(field))
                for field in TIMING_FIELDS
            },
            usage={
                field: harbor.number(harbor.obj(observation.get("usage")).get(field))
                for field in TOKEN_FIELDS
            },
            started_at=label(observation.get("started_at")),
            finished_at=label(observation.get("finished_at")),
            observed_at=label(attempt.get("observed_at")),
            collected_at=label(observation.get("collected_at")),
            evaluation_id=label(observation.get("id")),
            source_result=source,
            source_sha256=harbor.checksum(observation.get("source_sha256")),
            trace_declared=bool(declared_traces),
            declared_trace_paths=tuple(declared_traces),
            execution_path=receipt,
            record_path=attempt["record_path"],
            retained=not Path(attempt["record_path"]).is_relative_to(core.LOCAL_RUN_RECORDS),
        )

    def select(self, filters: RunFilters) -> list[RunSummary]:
        rows = [self._summary(row) for row in self.records.values() if row["kind"] == "attempt"]
        return order_runs([row for row in rows if filters.matches(row)], "newest")

    def run(self, identity: str) -> RunSummary:
        return self._summary(self._attempt(identity))

    def _attempt(self, identity: str) -> Document:
        row = self.records.get(identity)
        if row is None or row["kind"] != "attempt":
            raise MedicalError(f"Unknown indexed attempt: {identity}. Use med runs list --all.")
        return row

    def detail(self, identity: str) -> RunDetail:
        attempt = self._attempt(identity)
        history = tuple(
            sorted(
                (
                    row
                    for row in self.records.values()
                    if row["kind"] == "evaluation" and row["attempt_id"] == identity
                ),
                key=lambda row: (row.get("collected_at", ""), row["id"]),
                reverse=True,
            )
        )
        return RunDetail(self._summary(attempt), attempt, self.executions.get(identity), history)


def order_runs(rows: list[RunSummary], sort: Sort) -> list[RunSummary]:
    def key(run: RunSummary) -> tuple[bool, float, str]:
        value = {
            "newest": run.date,
            "oldest": run.date,
            "duration": run.timing["total"],
            "reward": run.reward,
            "tokens": run.total_tokens,
        }[sort]
        return value is None, (value or 0) * (1 if sort == "oldest" else -1), run.attempt_id

    return sorted(rows, key=key)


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
