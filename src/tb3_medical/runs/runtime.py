"""Cooperative per-user runtime leases and bounded, read-only diagnosis."""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from .. import storage
from ..errors import MedicalError
from ..experiments.codex_preflight import IMAGE
from ..types import Document

MIB = 1024**2
BASE_ID = "sha256:47dfd115c9965f3f91c64216699ab1df1bc5b689995141acf74ad6a216b3fa79"
SOCKET = "unix://" + str(Path.home() / ".colima/default/docker.sock")
DOCKER = ["docker", "--host", SOCKET]


def directory() -> Path:
    path = Path(tempfile.gettempdir()) / f"tb3-runtime-{os.getuid()}"
    path.mkdir(mode=0o700, exist_ok=True)
    if path.is_symlink() or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
        raise MedicalError("Unsafe runtime lock directory")
    return path


@contextmanager
def exclusive(path: Path) -> Iterator[None]:
    with path.open("a") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise MedicalError("Another owner holds the runtime or batch lease") from exc
        yield


def active(folder: Path) -> list[Document]:
    result = []
    for path in folder.glob("lease-*"):
        try:
            with path.open() as stream:
                try:
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    result.append(json.load(stream))
        except FileNotFoundError:
            continue
    return result


def query(*args: str) -> str:
    result = subprocess.run(args, capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise MedicalError(f"Could not inspect {args[0]} on the selected route")
    return result.stdout.strip()


def available() -> int:
    report = query("colima", "ssh", "--profile", "default", "--", "df", "-Pk", "/var/lib/docker")
    try:
        return int(report.splitlines()[-1].split()[3]) * 1024
    except (IndexError, ValueError) as exc:
        raise MedicalError("Unrecognized Colima disk report") from exc


def selected() -> bool:
    context = os.environ.get("DOCKER_CONTEXT")
    return context == "colima" if context else os.environ.get("DOCKER_HOST") == SOCKET


@contextmanager
def lease(kind: str, owner: str, *, reserve: int = 0) -> Iterator[None]:
    """Hold through all queued work. Kernel locks expire even on abrupt process exit."""
    folder = directory()
    with (folder / "shutdown").open("a") as gate:
        try:
            fcntl.flock(gate, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise MedicalError("Runtime shutdown in progress") from exc
        with tempfile.NamedTemporaryFile(dir=folder, prefix="lease-", mode="w") as record:
            with (folder / "admission").open("a") as mutex:
                fcntl.flock(mutex, fcntl.LOCK_EX)
                if reserve:
                    free = available()
                    claimed = sum(row["bytes"] for row in active(folder))
                    if free < claimed + reserve:
                        raise MedicalError(
                            f"Insufficient Colima space: {free} free, {claimed} reserved, "
                            f"{reserve} requested (bytes)"
                        )
                json.dump(
                    {"kind": kind, "owner": owner, "pid": os.getpid(), "bytes": reserve}, record
                )
                record.flush()
                fcntl.flock(record, fcntl.LOCK_EX)
            yield


def build(context: Path, margin_mib: int) -> Document:
    if margin_mib < 1 or not (context / "Dockerfile").is_file():
        raise MedicalError("Supply a Docker build context and a positive reserve in MiB")
    size = sum(p.stat().st_size for p in context.rglob("*") if p.is_file() and not p.is_symlink())
    reserve = 3 * size + margin_mib * MIB
    with lease("build", context.name, reserve=reserve):
        if f"FROM {IMAGE}" in (context / "Dockerfile").read_text():
            if query(*DOCKER, "image", "inspect", IMAGE, "--format", "{{.Id}}") != BASE_ID:
                raise MedicalError("Unexpected solver base image")
        image = subprocess.check_output(
            [*DOCKER, "build", "--network=none", "--quiet", str(context)], text=True
        ).strip()
    return {"image": image, "reserved_bytes": reserve}


def stop() -> Document:
    """Explicit, fail-closed stop of the default profile. Never invoked by launch cleanup."""
    with exclusive(directory() / "shutdown"):
        if query(*DOCKER, "ps", "--quiet"):
            raise MedicalError("Colima still has running containers")
        subprocess.run(["colima", "stop", "default"], check=True, stdout=subprocess.DEVNULL)
    return {"stopped": "default"}


def doctor(root: Path) -> Document:
    report: Document = {
        "profile": "default",
        "image": IMAGE,
        "leases": active(directory()),
        "catalog": "not probed",
        "recent_errors": [],
    }
    probes: list[tuple[str, Callable[[], object]]] = [
        ("context", lambda: query("docker", "context", "show")),
        ("free_bytes", available),
        ("containers", lambda: len(query(*DOCKER, "ps", "--quiet").splitlines())),
        ("image_id", lambda: query(*DOCKER, "image", "inspect", IMAGE, "--format", "{{.Id}}")),
    ]
    for key, probe in probes:
        try:
            report[key] = probe()
        except (MedicalError, OSError, subprocess.TimeoutExpired):
            report[key] = None
    report["base_matches"] = report["image_id"] == BASE_ID
    report["explicit_colima_route"] = selected()
    report["route"] = (
        "default Colima"
        if selected()
        else "custom Docker host"
        if os.environ.get("DOCKER_HOST") and not os.environ.get("DOCKER_CONTEXT")
        else report["context"]
    )
    report["recent_routes"] = []
    attempts = (root / ".local/run-records").glob("*/attempts/attempt-*.json")
    for path in sorted(attempts, key=lambda p: p.stat().st_mtime_ns, reverse=True)[:5]:
        row = storage.read_object(path)
        report["recent_routes"].append(
            {k: row.get(k) for k in ("id", "experiment_id", "agent", "model", "reasoning_effort")}
        )
    recent = sorted(
        (root / ".local/run-records").glob("*/evaluations/observation-*.json"),
        key=lambda p: p.stat().st_mtime_ns,
        reverse=True,
    )[:25]
    for path in recent:
        row = storage.read_object(path)
        if row.get("execution_state") == "error" or row.get("partial"):
            report["recent_errors"].append(
                {
                    k: row.get(k)
                    for k in (
                        "experiment_id",
                        "attempt_id",
                        "model",
                        "exception_type",
                        "execution_state",
                        "partial",
                    )
                }
            )
            if len(report["recent_errors"]) == 5:
                break
    return report
