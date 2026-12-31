"""Bound one local Harbor process group and expose phase timings without raw logs."""

from __future__ import annotations

import math
import os
import signal
import subprocess
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

from .. import harbor, storage
from ..errors import MedicalError
from ..types import Document, Pathish


def deadline(snapshot: Path) -> float:
    """Reserve both builds, agent and verifier budgets, plus orchestration/cleanup."""
    task = tomllib.loads((snapshot / "task.toml").read_text())
    verifier = task.get("verifier", {})
    budgets = [
        task.get("environment", {}).get("build_timeout_sec", 600),
        task.get("agent", {}).get("timeout_sec", 3600),
        verifier.get("timeout_sec", 600),
    ]
    if verifier.get("environment_mode") == "separate" or "environment" in verifier:
        budgets.append(verifier.get("environment", {}).get("build_timeout_sec", 600))
    if any(type(n) not in (int, float) or not math.isfinite(n) or n <= 0 for n in budgets):
        raise MedicalError("Expected finite positive task timeouts")
    return float(sum(budgets)) + 300


def run_harbor(
    argv: list[str], *, cwd: Pathish, stdout: TextIO, timeout: float
) -> subprocess.CompletedProcess[bytes]:
    process = subprocess.Popen(
        argv, cwd=cwd, stdout=stdout, stderr=subprocess.STDOUT, start_new_session=True
    )
    try:
        return subprocess.CompletedProcess(argv, process.wait(timeout=timeout))
    except BaseException:
        # Keep our own descendants in scope even if their parent exits first.
        try:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=5)
        raise


def phase_seconds(out: Path, receipt: Document) -> Document:
    phases: Document = {"launcher": harbor.seconds(receipt)}
    sources = list((out / "job").glob("*/result.json"))
    if len(sources) != 1:
        return phases
    try:
        result = storage.read_object(sources[0])
    except (OSError, ValueError, MedicalError):
        return phases
    for name in ("environment_setup", "agent_setup", "agent_execution", "verifier"):
        phases[name] = harbor.seconds(result.get(name))
    phases["handoff"] = harbor.seconds(
        {
            "started_at": harbor.obj(result.get("agent_execution")).get("finished_at"),
            "finished_at": harbor.obj(result.get("verifier")).get("started_at"),
        }
    )
    return phases


def activity(out: Path) -> Document:
    """Report the last observable phase. Activity is not process liveness."""
    receipt = out / "execution.json"
    if not receipt.exists():
        return {"phase": "preparing", "last_activity_at": None}
    row = storage.read_object(receipt)
    if row["execution_state"] != "running":
        return {
            "phase": "collection",
            "last_activity_at": row.get("finished_at"),
            "launcher_state": row["execution_state"],
        }
    phases = [
        ("launcher", "launcher.log"),
        ("agent", "job/*/agent/codex.txt"),
        ("artifacts", "job/*/artifacts/manifest.json"),
        ("verifier", "job/*/verifier/*.txt"),
        ("collection", "job/*/result.json"),
    ]
    phase = "preparing"
    latest = receipt.stat().st_mtime
    for name, pattern in phases:
        for path in out.glob(pattern):
            if path.is_file():
                phase = name
                latest = max(latest, path.stat().st_mtime)
    return {
        "phase": phase,
        "last_activity_at": datetime.fromtimestamp(latest, UTC).isoformat(),
        "started_at": row["started_at"],
        "timeout_seconds": row.get("timeout_seconds"),
    }
