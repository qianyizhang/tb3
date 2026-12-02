"""Inspect local Harbor jobs before an explicit Hub upload."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from . import core as c
from . import harbor, storage
from .errors import MedicalError
from .types import Document

JOB_FILES = ("config.json", "lock.json", "result.json", "analysis.md", "job.log")
TRIAL_FILES = (
    "config.json",
    "result.json",
    "analysis.md",
    "agent",
    "verifier",
    "artifacts",
    "trial.log",
    "exception.txt",
)
STEP_FILES = ("agent", "verifier", "artifacts")
PURPOSES = ("smoke", "research", "control", "unknown")


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise MedicalError(f"Cannot read Harbor JSON: {path}") from exc


def _job(root: Path, target: str) -> Path:
    if target.startswith("attempt-") and "/" not in target:
        path = root / ".local/attempts" / target / "job"
    else:
        path = root / target
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise MedicalError("Harbor job must stay inside the workbench")
    if not resolved.is_dir():
        raise MedicalError(f"No local Harbor job: {target}")
    return resolved


def _entries(job: Path, trials: list[Path]) -> list[Path]:
    paths = [job / name for name in JOB_FILES]
    for trial in trials:
        paths.extend(trial / name for name in TRIAL_FILES)
        steps = trial / "steps"
        if steps.is_dir():
            for step in sorted(p for p in steps.iterdir() if p.is_dir()):
                paths.extend(step / name for name in STEP_FILES)
    files: list[Path] = []
    for path in paths:
        if path.is_symlink():
            raise MedicalError(f"Upload payload contains a symlink: {path}")
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_symlink():
                    raise MedicalError(f"Upload payload contains a symlink: {child}")
                if child.is_file():
                    files.append(child)
    return files


def _nonempty_env(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            (key == "env" and isinstance(item, dict) and bool(item)) or _nonempty_env(item)
            for key, item in value.items()
        )
    return isinstance(value, list) and any(_nonempty_env(item) for item in value)


def inspect(root: Path, target: str, *, include_files: bool = True) -> Document:
    root = root.resolve()
    job = _job(root, target)
    problems: list[str] = []
    for name in ("config.json", "result.json"):
        if not (job / name).is_file():
            problems.append(f"missing {name}")
    if problems:
        return {"job": str(job.relative_to(root)), "status": "blocked", "problems": problems}
    try:
        result = _json(job / "result.json")
    except MedicalError:
        problems.append("invalid job result JSON")
        result = {}
    if not isinstance(result, dict) or not result.get("id"):
        problems.append("invalid job result")
        result = {}
    if not result.get("finished_at"):
        problems.append("job is unfinished")
    trials = sorted(
        path for path in job.iterdir() if path.is_dir() and (path / "result.json").is_file()
    )
    if not trials:
        problems.append("no trial results")
    planned = result.get("n_total_trials")
    if isinstance(planned, int) and len(trials) < planned:
        problems.append("trial results are missing")
    for trial in trials:
        try:
            trial_result = _json(trial / "result.json")
        except MedicalError:
            problems.append("invalid trial result JSON")
            continue
        if not isinstance(trial_result, dict) or not trial_result.get("id"):
            problems.append("invalid trial result")
        elif not trial_result.get("finished_at"):
            problems.append("trial is unfinished")
    try:
        files = _entries(job, trials)
    except MedicalError as exc:
        problems.append(str(exc))
        files = []
    for path in files:
        if path.suffix == ".json":
            try:
                if _nonempty_env(_json(path)):
                    problems.append("nonempty environment values in upload payload")
                    break
            except MedicalError:
                problems.append("unreadable JSON in upload payload")
                break
    trajectories = sum((trial / "agent/trajectory.json").is_file() for trial in trials)
    row: Document = {
        "job": str(job.relative_to(root)),
        "job_id": result.get("id"),
        "status": "blocked" if problems else "ready_for_content_review",
        "problems": problems,
        "trials": len(trials),
        "trajectories": trajectories,
        "payload_files": len(files),
        "payload_bytes": sum(path.stat().st_size for path in files),
        "scope": "Harbor 0.14 upload archive entries; review logs, trajectories, artifacts, source rights and private references before transfer.",
    }
    if include_files:
        row["files"] = [str(path.relative_to(job)) for path in files]
    return row


def _receipts(root: Path, kind: str) -> Iterator[tuple[str, Document]]:
    for path in c.run_record_paths(root, kind):
        try:
            row = _json(storage.inside(root, path.relative_to(root)))
        except MedicalError:
            continue
        if (
            isinstance(row, dict)
            and isinstance(row.get("experiment_id"), str)
            and isinstance(row.get("collected_at", ""), str)
        ):
            yield path.stem, row


def _attempts(root: Path) -> dict[str, Document]:
    # Older Hub receipts carry the attempt identity in the filename.
    attempts = {
        key: {**row, "id": key, "kind": "attempt"}
        for key, row in _receipts(root, "attempt")
        if (row.get("kind") == "attempt" and row.get("id") == key) or key.startswith("attempt-")
    }
    records = dict(attempts)
    for key, row in _receipts(root, "evaluation"):
        if row.get("kind") != "evaluation" or row.get("id") != key or key in attempts:
            continue
        if not isinstance(row.get("attempt_id"), str) or row["attempt_id"] not in attempts:
            continue
        if row.get("evaluation_kind") is not None and not isinstance(row["evaluation_kind"], str):
            continue
        evidence = row.get("evidence", [])
        if isinstance(evidence, list) and all(isinstance(item, dict) for item in evidence):
            records[key] = row
    for key, observation in c.execution_observations(records).items():
        attempts[key].update(
            {
                field: value
                for field in ("agent", "model", "source_result")
                if isinstance(value := observation.get(field), str) and value
            }
        )
    return attempts


def _smoke_jobs(root: Path) -> set[Path]:
    paths = {storage.inside(root, job) for job in harbor.smoke_job_paths(root)}
    return {path for path in paths if path.is_dir()}


def _trial_purpose(root: Path, path: Path, attempt: Document) -> str:
    recorded = harbor.classify_purpose(attempt.get("agent"), attempt.get("model"))
    if recorded != "unknown":
        return recorded
    if not harbor.safe_trial_file(root, path):
        return "unknown"
    try:
        trial = _json(path)
    except MedicalError:
        return "unknown"
    if not isinstance(trial, dict):
        return "unknown"
    agent = harbor.obj(harbor.obj(trial.get("config")).get("agent"))
    name = (
        agent.get("name") or harbor.obj(trial.get("agent_info")).get("name") or attempt.get("agent")
    )
    return harbor.classify_purpose(name, agent.get("model_name") or attempt.get("model"))


def _job_purpose(
    root: Path,
    job: Path,
    attempt: Document | None,
    by_source: dict[str, Document | None],
) -> tuple[str, str | None]:
    if attempt:
        recorded = harbor.classify_purpose(attempt.get("agent"), attempt.get("model"))
        if recorded != "unknown":
            return recorded, attempt["experiment_id"]
    purposes: set[str] = set()
    experiments: set[str | None] = set()
    for trial in harbor.candidate_trials(root, job):
        result = trial / "result.json"
        linked = attempt or by_source.get(result.relative_to(root).as_posix())
        purposes.add(_trial_purpose(root, result, linked) if linked else "unknown")
        experiments.add(linked["experiment_id"] if linked else None)
    experiment = next(iter(experiments)) if len(experiments) == 1 else None
    return next(iter(purposes)) if len(purposes) == 1 else "unknown", (
        attempt["experiment_id"] if attempt else experiment
    )


def scan(root: Path, *, purpose: str | None = None) -> Document:
    root = root.resolve()
    attempts = _attempts(root)
    by_source: dict[str, Document | None] = {}
    for attempt in attempts.values():
        source = attempt.get("source_result")
        if isinstance(source, str):
            by_source[source] = None if source in by_source else attempt
    smoke_jobs = _smoke_jobs(root)
    managed = set((root / ".local/attempts").glob("attempt-*/job"))
    legacy = {
        path.parent
        for folder in ("runs", "jobs")
        for path in (root / folder).glob("*/result.json")
        if (path.parent / "config.json").is_file()
    }
    rows = []
    for job in sorted(managed | legacy | smoke_jobs):
        label, experiment = _job_purpose(
            root, job, attempts.get(job.parent.name) if job in managed else None, by_source
        )
        if job in smoke_jobs:
            label = "smoke"
        if purpose is not None and label != purpose:
            continue
        row = inspect(root, str(job.relative_to(root)), include_files=False)
        rows.append({**row, "purpose": label, "experiment_id": experiment})
    return {
        "jobs": len(rows),
        "by_purpose": {label: sum(row["purpose"] == label for row in rows) for label in PURPOSES},
        "ready_for_content_review": sum(r["status"] == "ready_for_content_review" for r in rows),
        "blocked": sum(r["status"] == "blocked" for r in rows),
        "with_trajectories": sum(bool(r.get("trajectories")) for r in rows),
        "rows": rows,
    }


def upload(root: Path, target: str, *, reviewed: bool, public: bool, executable: str) -> Document:
    root = root.resolve()
    row = inspect(root, target, include_files=False)
    if row["status"] != "ready_for_content_review":
        raise MedicalError("Upload blocked: " + "; ".join(row["problems"]))
    if not reviewed:
        raise MedicalError(
            "Inspect the payload and pass --reviewed after checking content and rights"
        )
    harbor = shutil.which(executable) or (
        str(root / ".venv/bin/harbor") if executable == "harbor" else None
    )
    if not harbor or not Path(harbor).is_file():
        raise MedicalError("Harbor CLI unavailable; pass --harbor PATH")
    command = [harbor, "upload", str(root / row["job"]), "--public" if public else "--private"]
    completed = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    if completed.returncode:
        raise MedicalError(
            f"Harbor upload failed (exit {completed.returncode}); run Harbor auth/login diagnostics locally"
        )
    match = re.search(r"https://hub\.harborframework\.com/jobs/[A-Za-z0-9-]+", completed.stdout)
    failed = re.search(r"\bfailed (\d+) trial\(s\)", completed.stdout)
    n_failed = int(failed.group(1)) if failed else 0
    return {
        "job": row["job"],
        "visibility": "public" if public else "private",
        "url": match.group(0) if match else None,
        "failed_trials": n_failed,
        "uploaded": bool(match) and n_failed == 0,
    }
