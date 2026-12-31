"""Evidence required before replacing a Codex attempt."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .. import harbor
from ..experiments.codex_preflight import FAILURE, TRANSIENT, transport_stop
from ..types import Document


def empty_delivery(trial: Path, row: Document) -> bool:
    """Positive proof that Harbor collected the answer tree, even when it was empty."""
    artifacts = trial / "artifacts"
    manifest = artifacts / "manifest.json"
    if artifacts.is_symlink() or manifest.is_symlink() or not manifest.is_file():
        return False
    try:
        payload = manifest.read_bytes()
        entries = json.loads(payload)
    except (OSError, ValueError):
        return False
    if not isinstance(entries, list) or not any(
        e["label"] == harbor.ARTIFACT_MANIFEST
        and e["sha256"] == hashlib.sha256(payload).hexdigest()
        for e in row["evidence"]
    ):
        return False
    collected = False
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("status") not in ("ok", "empty", "skipped"):
            return False
        source = entry.get("source")
        if source in ("/app/answer", "/app") and entry["status"] != "skipped":
            if (
                entry.get("destination") != "artifacts" + source
                or entry.get("type") != "directory"
                or entry.get("service") not in (None, "main")
            ):
                return False
            collected = True
    app = artifacts / "app"
    answer = app / "answer"
    if not collected or app.is_symlink() or answer.is_symlink():
        return False
    try:
        return not any(answer.iterdir())
    except OSError:
        return False


def stopped_without_answer(out: Path, row: Document) -> bool:
    trials = list((out / "job").glob("*/result.json"))
    if len(trials) != 1:
        return False
    trial = trials[0].parent
    log = trial / "agent/codex.txt"
    return (
        log.is_file()
        and transport_stop(log) == "absent"
        and empty_delivery(trial, row)
        and not completed_session(trial / "agent/sessions")
    )


def completed_session(folder: Path) -> bool:
    """A second completion signal vetoes replacement even if stdout was truncated."""
    for path in folder.rglob("*.jsonl"):
        with path.open("rb") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except ValueError:
                    return True
                if isinstance(event, dict) and (
                    event.get("type") == "turn.completed"
                    or (
                        event.get("type") == "event_msg"
                        and harbor.obj(event.get("payload")).get("type") == "task_complete"
                    )
                ):
                    return True
    return False


def transient_preflight(out: Path, row: Document) -> bool:
    """Only a single exact launcher diagnostic and no solver artifacts permit retry."""
    trials = list((out / "job").glob("*/result.json"))
    if len(trials) != 1:
        return False
    trial = trials[0].parent
    log = trial / "agent/codex.txt"
    if not log.is_file() or log.stat().st_size > 256:
        return False
    marker = (
        re.escape(FAILURE + TRANSIENT)
        + r" reason=(?:missing_cache|proxy_unavailable|catalog_timeout) probes=\d+ elapsed_ms=\d+\n?"
    )
    return (
        re.fullmatch(marker.encode(), log.read_bytes()) is not None
        and empty_delivery(trial, row)
        and not any(
            f.is_symlink() or (not f.is_dir() and f != trial / "artifacts/manifest.json")
            for folder in ("artifacts", "agent/sessions")
            for f in (trial / folder).rglob("*")
        )
    )
