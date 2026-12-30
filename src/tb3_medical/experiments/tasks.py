"""Create, validate and freeze an exact task tree."""

from __future__ import annotations

import errno
import hashlib
import json
import shutil
import tempfile
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .. import core as c
from .. import storage
from ..errors import MedicalError
from ..types import Document, Pathish
from . import codex_preflight


@dataclass(frozen=True, slots=True)
class ValidatedTask:
    """Resolved inputs for one operation; callers treat nested mappings as read-only."""

    experiment: Document
    case: Document
    directory: Path
    file_hashes: dict[str, str]


@dataclass(frozen=True, slots=True)
class FrozenTask:
    record: Document
    snapshot_path: Path

    @property
    def id(self) -> str:
        identity: str = self.record["id"]
        return identity

    @property
    def digest(self) -> str:
        digest: str = self.record["task_digest"]
        return digest

    def unchanged(self) -> bool:
        expected: dict[str, str] = self.record["files"]
        return task_files(self.snapshot_path) == expected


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
        'version = "1.0"\nartifacts = ["/app/answer"]\n[agent]\ntimeout_sec = 3600.0\n[verifier]\ntimeout_sec = 60.0\n[environment]\nbuild_timeout_sec = 600.0\ncpus = 1\nmemory_mb = 2048\nstorage_mb = 4096\n'
    )
    environment = task / "environment"
    # Let Docker's init forward TERM to the keepalive during Compose teardown.
    for context in (environment, task / "tests"):
        (context / "docker-compose.yaml").write_text("services:\n  main:\n    init: true\n")
    shutil.copyfile(codex_preflight.__file__, environment / "codex_preflight.py")
    (environment / "Dockerfile").write_text(
        f"FROM {codex_preflight.IMAGE}\n"
        "WORKDIR /app\n"
        "RUN mkdir -p /app/answer /app/work\n"
        "RUN mv /usr/local/bin/codex /usr/local/bin/codex-original\n"
        "COPY --chmod=755 codex_preflight.py /usr/local/bin/codex\n"
        f'RUN test "$(codex --version)" = "codex-cli {codex_preflight.CLIENT_VERSION}"\n'
    )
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
    return validate_case(root, c.lookup(root, experiment), case)


def validate_case(
    root: Pathish,
    exp: Document,
    case: str | None,
    *,
    planning_hashes: dict[Path, dict[str, str]] | None = None,
) -> ValidatedTask:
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
    if planning_hashes is None:
        return ValidatedTask(exp, spec, task, task_files(task))
    if task not in planning_hashes:
        planning_hashes[task] = task_files(task)
    return ValidatedTask(exp, spec, task, planning_hashes[task])


def freeze(root: Pathish, experiment: str, case: str | None = None) -> Document:
    return freeze_exact(root, task_validate(root, experiment, case)).record


def _copy_snapshot(source: Path, snapshot: Path, expected: Mapping[str, str]) -> None:
    """Publish a complete matching tree. A failed copy leaves the digest path reusable."""
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=snapshot.parent) as scratch:
        staged = Path(scratch) / "task"
        shutil.copytree(
            source, staged, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        if task_files(staged) != expected or task_files(source) != expected:
            raise MedicalError("Task changed while preparing its exact snapshot")
        try:
            staged.rename(snapshot)
        except OSError as exc:
            if exc.errno not in {errno.EEXIST, errno.ENOTEMPTY}:
                raise
            # Another writer published the shared digest. Verify its bytes below.
    if task_files(snapshot) != expected:
        raise MedicalError("Frozen task bytes changed")


def freeze_exact(root: Pathish, validated: ValidatedTask) -> FrozenTask:
    """Bind the snapshot to the hashes already selected by the caller."""
    root = Path(root).resolve()
    experiment = validated.experiment["id"]
    digest = tree_digest(validated.file_hashes)
    key = "freeze-" + hashlib.sha256((experiment + digest).encode()).hexdigest()[:24]
    records = c.load(root)

    def existing(record: Document) -> FrozenTask:
        if (
            record.get("kind") != "freeze"
            or record.get("id") != key
            or record.get("experiment_id") != experiment
            or record.get("task_digest") != digest
            or record.get("files") != validated.file_hashes
        ):
            raise MedicalError(f"Conflicting freeze record: {key}")
        return FrozenTask(record, restore_freeze(root, record))

    if key in records:
        return existing(records[key])
    snapshot = storage.inside(root, Path(".local/freezes") / digest / "task")
    if snapshot.exists():
        if task_files(snapshot) != validated.file_hashes:
            raise MedicalError("Frozen task bytes changed")
    else:
        _copy_snapshot(validated.directory, snapshot, validated.file_hashes)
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
    target = c.local_run_path(root, row)
    try:
        storage.write_new(target, row)
    except FileExistsError:
        return existing(storage.read_object(target))
    return FrozenTask(row, snapshot)


def restore_freeze(root: Pathish, frozen: Document) -> Path:
    snapshot = storage.inside(root, frozen["snapshot_path"])
    if not snapshot.exists():
        source = storage.inside(root, frozen["source_path"])
        if task_files(source) != frozen["files"]:
            raise MedicalError("Restore the selected frozen inputs before replay or execution")
        _copy_snapshot(source, snapshot, frozen["files"])
        return snapshot
    if task_files(snapshot) != frozen["files"]:
        raise MedicalError("Frozen task bytes changed")
    return snapshot
