"""Plan and explicitly remove closed, unreferenced Harbor smoke job payloads."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import tempfile
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from .. import artifact_retention, harbor, storage
from ..errors import MedicalError
from ..types import Document
from .index import RunFilters, RunIndex, launch_job, recorded_job

SCRATCH_ROOTS = {".local", ".artifacts"}
METADATA_SUFFIXES = ("json", "jsonl", "toml", "md", "yaml", "yml", "txt")
PROTECTED = tuple(
    Path(path)
    for path in (
        ".local/attempts",
        ".local/freezes",
        ".local/inputs",
        ".local/run-records",
        ".local/retention",
        ".local/artifact-store",
        ".local/runtime",
    )
)


@dataclass(frozen=True, slots=True)
class Selection:
    jobs: tuple[str, ...]
    attempts: tuple[str, ...]
    registered_smoke: bool = False


@dataclass(frozen=True, slots=True)
class Entry:
    path: str
    signature: tuple[int, ...]
    sha256: str | None

    @property
    def size(self) -> int:
        return self.signature[2] if self.sha256 is not None else 0


@dataclass(frozen=True, slots=True)
class Candidate:
    job: str | None
    attempts: tuple[str, ...]
    logical_bytes: int | None
    file_count: int | None
    protected_reasons: tuple[str, ...]
    entries: tuple[Entry, ...] = ()
    absent: bool = False


@dataclass(frozen=True, slots=True)
class Plan:
    workspace: str
    selection: Selection
    candidates: tuple[Candidate, ...]

    def document(self) -> Document:
        body = {"schema_version": 1, "kind": "smoke-prune-plan", **asdict(self)}
        return {**body, "plan_sha256": harbor.digest_json(body)}


def _overlap(first: Path, second: Path) -> bool:
    # Scratch paths should remain disjoint on case-insensitive filesystems too.
    a, b = Path(first.as_posix().casefold()), Path(second.as_posix().casefold())
    return a.is_relative_to(b) or b.is_relative_to(a)


def _tree(job: Path, *, hash_files: bool) -> tuple[tuple[Entry, ...], int, int]:
    starting = job.lstat()
    entries = []
    pending = [job]
    total_bytes = file_count = 0
    while pending:
        path = pending.pop()
        info = path.lstat()
        digest = None
        if info.st_dev != starting.st_dev:
            raise MedicalError("Job contains a filesystem mount")
        if stat.S_ISDIR(info.st_mode):
            pending.extend(sorted(path.iterdir(), reverse=True))
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            if hash_files:
                digest, info = artifact_retention.read_source(path)
            total_bytes += info.st_size
            file_count += 1
        else:
            raise MedicalError("Job contains a symlink, hard link or special file")
        if hash_files:
            entries.append(
                Entry(
                    path.relative_to(job).as_posix(),
                    artifact_retention.file_signature(info),
                    digest,
                )
            )
    if artifact_retention.file_signature(job.lstat()) != artifact_retention.file_signature(
        starting
    ):
        raise MedicalError("Job directory changed during inventory")
    return tuple(entries), total_bytes, file_count


def _tracked_paths(root: Path) -> set[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "-z"], cwd=root, capture_output=True, check=False
    )
    if result.returncode:
        raise MedicalError("Could not verify tracked workspace paths")
    return {Path(os.fsdecode(path)) for path in result.stdout.split(b"\0") if path}


def _strings(value: object) -> Iterator[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, str):
        yield value


def _record_references(index: RunIndex, job: Path) -> set[Path]:
    refs = set()
    for record in index.records.values():
        for value in _strings(record):
            if not (value.startswith((".local/", ".artifacts/", f"{index.root}/"))):
                continue
            relative = Path(value)
            if relative.is_absolute():
                relative = relative.relative_to(index.root)
            if ".." not in relative.parts and _overlap(job, relative):
                refs.add(Path(record["record_path"]))
                break
    return refs


def _reference_pattern(root: Path, job: Path) -> re.Pattern[str]:
    parents = "|".join(re.escape(p.as_posix()) for p in job.parents if len(p.parts) > 1)
    scope = rf'"?((snapshot_|source_)?path|scope)"?\s*[:=]\s*"({re.escape(root.as_posix())}/)?({parents})/?"'
    return re.compile(rf"{re.escape(job.as_posix())}([^a-zA-Z0-9_.+-]|$)|{scope}", re.I)


def _self_reference(root: Path, path: Path, job: Path, *, cached: bool) -> bool:
    registry = Path(harbor.SMOKE_JOBS)
    if path == registry or path.is_relative_to(job):
        return True
    # The index can contain distinct entries even on a case-insensitive volume.
    if cached:
        return False
    for ancestor in (path, *path.parents):
        for owner in (registry, job):
            if ancestor.as_posix().casefold() == owner.as_posix().casefold():
                if (root / ancestor).samefile(root / owner):
                    return True
    return False


def _text_references(root: Path, jobs: list[Path]) -> dict[Path, set[Path]]:
    """Search each source once. Attribute each matching line to every job it pins."""
    refs: dict[Path, set[Path]] = defaultdict(set)
    if not jobs:
        return refs
    matchers = {job: _reference_pattern(root, job) for job in jobs}
    # Every direct reference or structured parent pin contains the first two
    # components. A literal prefilter keeps the full-tree search inexpensive.
    prefixes = sorted({Path(*job.parts[:2]).as_posix() for job in jobs})
    expressions = [arg for prefix in prefixes for arg in ("-e", prefix)]
    git = [
        "git",
        "grep",
        "--no-color",
        "--no-line-number",
        "--no-column",
        "--no-heading",
        "--no-break",
        "-H",
        "-z",
        "-I",
        "-i",
        "-F",
        *expressions,
    ]
    scans = [[*git, source, "--", "."] for source in ("--untracked", "--cached")]
    roots = [name for name in sorted(SCRATCH_ROOTS) if storage.inside(root, name).is_dir()]
    if roots:
        if scanner := shutil.which("rg"):
            globs = [arg for ext in METADATA_SUFFIXES for arg in ("--glob", f"*.{ext}")]
            scans.append(
                [
                    scanner,
                    "--no-config",
                    "--color=never",
                    "--no-heading",
                    "--no-line-number",
                    "-H",
                    "--null",
                    "--text",
                    "--hidden",
                    "--no-ignore",
                    "-i",
                    "-F",
                    *expressions,
                    *globs,
                    "--",
                    *roots,
                ]
            )
        else:
            paths = [f":(glob){name}/**/*.{ext}" for name in roots for ext in METADATA_SUFFIXES]
            scans.append([*git, "--text", "--no-index", "--no-exclude-standard", "--", *paths])

    for args in scans:
        with (
            tempfile.TemporaryFile() as errors,
            subprocess.Popen(args, cwd=root, stdout=subprocess.PIPE, stderr=errors) as process,
        ):
            assert process.stdout is not None
            # Both tools delimit the filename with NUL and the matching line with LF.
            # Consume filenames containing LF without splitting a match across paths.
            pending = b""
            for line in process.stdout:
                name, separator, content = (pending + line).partition(b"\0")
                if not separator:
                    pending = name
                    continue
                pending = b""
                path = Path(os.fsdecode(name))
                matched = os.fsdecode(content)
                for job, matcher in matchers.items():
                    if matcher.search(matched) and not _self_reference(
                        root, path, job, cached="--cached" in args
                    ):
                        refs[job].add(path)
            if pending or process.wait() not in (0, 1) or errors.tell():
                raise MedicalError("Could not verify workspace and local metadata references")
    return refs


def _candidate(
    index: RunIndex,
    relative: Path,
    owners: tuple[str, ...],
    overlaps: set[Path],
    tracked: set[Path],
    *,
    registry_only: bool,
) -> Candidate:
    reasons = []
    if owners:
        reasons.append("indexed attempt evidence")
    if relative not in index.smoke_jobs:
        reasons.append("job is not registered as smoke")
    scratch = len(relative.parts) > 2 and relative.parts[0] in SCRATCH_ROOTS
    if not scratch or any(_overlap(relative, scope) for scope in PROTECTED):
        reasons.append("scope is outside disposable scratch jobs")
    if any(other != relative and _overlap(relative, other) for other in overlaps):
        reasons.append("scope overlaps another selected or registered job")
    if any(_overlap(relative, path) for path in tracked):
        reasons.append("scope overlaps tracked files")
    try:
        job = storage.inside(index.root, relative)
        directory = stat.S_ISDIR(job.lstat().st_mode)
    except FileNotFoundError:
        if registry_only and not reasons:
            return Candidate(relative.as_posix(), owners, None, None, (), absent=True)
        directory = False
    except (MedicalError, OSError) as exc:
        return Candidate(relative.as_posix(), owners, None, None, (*reasons, str(exc)))
    if not directory:
        return Candidate(
            relative.as_posix(), owners, None, None, (*reasons, "job directory unavailable")
        )
    if not (job / "config.json").is_file() and not owners and relative not in index.smoke_jobs:
        reasons.append("scope is not a Harbor job")
    candidate = Candidate(relative.as_posix(), owners, None, None, tuple(reasons))
    return _inventory(index.root, relative, candidate) if reasons else candidate


def _inventory(root: Path, job: Path, scope: Candidate) -> Candidate:
    try:
        entries, size, count = _tree(
            storage.inside(root, job), hash_files=not scope.protected_reasons
        )
    except (MedicalError, OSError) as exc:
        return replace(scope, protected_reasons=(*scope.protected_reasons, str(exc)))
    return replace(
        scope,
        logical_bytes=size,
        file_count=count,
        entries=entries,
    )


def plan(index: RunIndex, selection: Selection) -> Plan:
    if not (selection.jobs or selection.attempts or selection.registered_smoke):
        raise MedicalError(
            "Choose an explicit prune scope with --job, --attempt or --registered-smoke"
        )
    selected = {Path(artifact_retention.relative_path(job)) for job in selection.jobs}
    explicit_jobs = selected.copy()
    if selection.registered_smoke:
        selected.update(index.smoke_jobs)
    for identity in selection.attempts:
        index.run(identity)
    owners: dict[Path, set[str]] = defaultdict(set)
    without_jobs = []
    for attempt in index.select(RunFilters(include_all=True)):
        job = launch_job(attempt.attempt_id, attempt.execution_path) or recorded_job(
            attempt.source_result
        )
        if job:
            owners[job].add(attempt.attempt_id)
        if attempt.attempt_id in selection.attempts:
            if job:
                selected.add(job)
            else:
                without_jobs.append(
                    Candidate(
                        None,
                        (attempt.attempt_id,),
                        None,
                        None,
                        ("indexed attempt has no recorded job scope",),
                    )
                )
    tracked = _tracked_paths(index.root) if selected else set()
    overlaps = selected | index.smoke_jobs | owners.keys()
    scopes = [
        _candidate(
            index,
            job,
            tuple(sorted(owners.get(job, ()))),
            overlaps,
            tracked,
            registry_only=selection.registered_smoke and job not in explicit_jobs,
        )
        for job in sorted(selected)
    ]
    searchable = [
        Path(scope.job)
        for scope in scopes
        if scope.job and not scope.absent and not scope.protected_reasons
    ]
    scan_error = None
    try:
        refs = _text_references(index.root, searchable)
    except (MedicalError, OSError) as exc:
        refs, scan_error = {}, str(exc)
    candidates = []
    for scope in scopes:
        if scope.job and not scope.absent and not scope.protected_reasons:
            job = Path(scope.job)
            references = refs.get(job, set()) | _record_references(index, job)
            reasons = [f"evidence reference in {ref.as_posix()}" for ref in sorted(references)]
            if not harbor.closed_job(index.root, index.root / job):
                reasons.append("writer closure is unknown or Harbor trials are unfinished")
            if scan_error:
                reasons.append(scan_error)
            scope = _inventory(index.root, job, replace(scope, protected_reasons=tuple(reasons)))
        candidates.append(scope)
    return Plan(str(index.root), selection, (*candidates, *without_jobs))


def _same_after_move(expected: tuple[Entry, ...], current: tuple[Entry, ...]) -> bool:
    if not expected or not current:
        return False
    # Moving the top-level directory can change only its own ctime.
    return (
        expected[0].signature[:4] == current[0].signature[:4]
        and expected[0].signature[5:] == current[0].signature[5:]
        and expected[1:] == current[1:]
    )


def _restore_held(held: list[tuple[Path, Path, tuple[Entry, ...]]]) -> list[Path]:
    stranded = []
    for original, moved, _ in reversed(held):
        try:
            if original.exists() or original.is_symlink():
                stranded.append(moved)
                continue
            moved.rename(original)
            moved.parent.rmdir()
        except OSError:
            stranded.append(moved if moved.exists() else moved.parent)
    return stranded


def apply(index: RunIndex, selection: Selection, expected_sha256: str) -> Document:
    reviewed = plan(index, selection)
    if reviewed.document()["plan_sha256"] != expected_sha256:
        raise MedicalError("Prune plan changed or hash differs. Review a fresh dry-run plan.")
    present = [row for row in reviewed.candidates if not row.absent]
    if not reviewed.candidates or any(row.protected_reasons for row in present):
        raise MedicalError(
            "Prune apply requires a reviewed plan containing only eligible smoke jobs"
        )
    root = index.root
    held: list[tuple[Path, Path, tuple[Entry, ...]]] = []
    try:
        for candidate in present:
            assert candidate.job is not None
            original = storage.inside(root, candidate.job)
            holding = Path(tempfile.mkdtemp(prefix=".med-prune-", dir=original.parent))
            moved = holding / original.name
            try:
                original.rename(moved)
            except OSError:
                holding.rmdir()
                raise
            held.append((original, moved, candidate.entries))
            current, _, _ = _tree(moved, hash_files=True)
            if not _same_after_move(candidate.entries, current) or not harbor.closed_job(
                root, moved
            ):
                raise MedicalError(f"Smoke job changed before removal: {candidate.job}")
    except BaseException as exc:
        if stranded := _restore_held(held):
            locations = ", ".join(str(path) for path in stranded)
            raise MedicalError(f"Smoke jobs could not be returned from {locations}") from exc
        raise

    for position, (_, moved, entries) in enumerate(held):
        try:
            for entry in reversed(entries):
                path = moved / entry.path
                if entry.sha256 is None:
                    path.rmdir()
                else:
                    if artifact_retention.file_signature(path.lstat()) != entry.signature:
                        raise MedicalError(f"Smoke file changed before removal: {entry.path}")
                    path.unlink()
            moved.parent.rmdir()
        except (OSError, MedicalError, KeyboardInterrupt) as exc:
            locations = ", ".join(
                str(path) for path in [moved, *_restore_held(held[position + 1 :])]
            )
            raise MedicalError(
                f"Prune interrupted. Inspect remaining job data at {locations}: {exc}"
            ) from exc
    return {
        **reviewed.document(),
        "status": "applied",
        "removed_jobs": len(held),
        "removed_logical_bytes": sum(row.logical_bytes or 0 for row in reviewed.candidates),
    }
