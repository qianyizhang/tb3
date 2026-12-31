#!/usr/bin/env python3
"""Standalone Codex entry point copied into new Harbor solver images."""

from __future__ import annotations

import json
import os
import selectors
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

CLIENT_VERSION = "0.180.0"
IMAGE = f"tb3-longitudinal-runtime:codex-{CLIENT_VERSION}"
FAILURE = "TB3_CODEX_PREFLIGHT_FAILED "
TRANSIENT = "no fresh catalog"
PROBES = 3


def transport_ready() -> bool:
    """Only check the proxy already selected for the HTTPS catalog request."""
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    if not proxy:
        return True
    try:
        target = urlsplit(proxy)
        port = target.port
    except ValueError as exc:
        raise ValueError("invalid proxy configuration") from exc
    if target.scheme not in {"http", "https"} or not target.hostname:
        # Other proxy schemes are left to the client.
        return True
    try:
        with socket.create_connection(
            (target.hostname, port or (443 if target.scheme == "https" else 80)), timeout=2
        ):
            return True
    except OSError:
        return False


def requested_model(args: list[str]) -> str:
    """Read only Harbor's flags, never the instruction after --."""
    flags = args[: args.index("--")] if "--" in args else args
    for index, flag in enumerate(flags):
        if flag in ("--model", "-m") and index + 1 < len(flags):
            return flags[index + 1].removeprefix("openai/")
        if flag.startswith("--model="):
            return flag.partition("=")[2].removeprefix("openai/")
    return ""


def check(client: Path, model: str) -> str:
    """Use Harbor's actual network, credential and fresh per-trial Codex home."""
    if not model:
        raise ValueError("missing --model")

    def probe(*args: str) -> bytes:
        # Login diagnostics can contain account or key information.
        result = subprocess.run(
            [client, *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=45
        )
        if args[0] == "debug" and any(
            signal in result.stderr.lower()
            for signal in (
                b"401 unauthorized",
                b"403 forbidden",
                b"invalid_grant",
                b"invalid authentication",
            )
        ):
            raise ValueError("catalog authentication rejected")
        if result.returncode:
            raise ValueError(f"codex {' '.join(args)} failed")
        return result.stdout + result.stderr if args[0] == "login" else result.stdout

    if probe("--version").strip() != f"codex-cli {CLIENT_VERSION}".encode():
        raise ValueError("unexpected Codex version")
    login = probe("login", "status").lower()
    if b"api key" in login and b"chatgpt" not in login:
        return "API key login only, ChatGPT catalog unchecked"

    home = os.environ.get("CODEX_HOME")
    if not home:
        raise ValueError("set a fresh CODEX_HOME")
    cache = Path(home) / "models_cache.json"
    if cache.exists():
        raise ValueError("existing model cache, use a fresh CODEX_HOME")
    # debug models can exit zero with bundled data when the network is unavailable.
    started = time.monotonic()
    for attempt in range(1, PROBES + 1):
        if attempt > 1:
            time.sleep(attempt - 1)
        if cache.exists():
            raise ValueError("unexpected model cache during retry")
        ready = transport_ready()
        reason = "proxy_unavailable"
        if ready:
            reason = "missing_cache"
            try:
                probe("debug", "models")
            except subprocess.TimeoutExpired:
                if cache.exists():
                    raise
                reason = "catalog_timeout"
                continue
            if cache.is_file():
                break
    else:
        raise ValueError(
            f"{TRANSIENT} reason={reason} probes={attempt} elapsed_ms={int((time.monotonic() - started) * 1000)}"
        )
    catalog = json.loads(cache.read_bytes())
    if (
        not isinstance(catalog, dict)
        or catalog.get("client_version") != CLIENT_VERSION
        or not catalog.get("fetched_at")
        or not isinstance(catalog.get("models"), list)
    ):
        raise ValueError("invalid catalog")
    if not any(
        isinstance(item, dict) and item.get("slug") == model and item.get("visibility") == "list"
        for item in catalog["models"]
    ):
        raise ValueError("requested model absent from visible catalog")
    return (
        f"requested model listed in fresh ChatGPT catalog probes={attempt} "
        f"elapsed_ms={int((time.monotonic() - started) * 1000)}"
    )


# This file is copied verbatim into solver images. Keep it stdlib-only.
FALLBACK = "Falling back from WebSockets to HTTPS transport."
STOP = "TB3_CODEX_TRANSPORT_DEGRADED "
ANSWER = Path("/app/answer")
GRACE_SECONDS = 180
INITIAL_WAIT = 5
PROGRESS_WAIT = 30


def event_kind(line: bytes) -> str:
    """Only trust the structured client event, never quoted tool or model text."""
    if not line.startswith(b"{"):
        return ""
    try:
        event = json.loads(line)
    except (ValueError, RecursionError):
        return ""
    if not isinstance(event, dict):
        return ""
    kind = event.get("type")
    if kind in ("turn.started", "turn.completed", "turn.failed"):
        return str(kind)
    item = event.get("item")
    if (
        kind == "item.completed"
        and isinstance(item, dict)
        and item.get("type") == "command_execution"
        and item.get("status") == "completed"
        and item.get("exit_code") == 0
    ):
        return "progress"
    if kind == "item.completed" and isinstance(item, dict) and item.get("type") == "error":
        message = item.get("message")
        if isinstance(message, str) and message.startswith(FALLBACK):
            return "fallback"
    return ""


def has_answer(folder: Path) -> bool:
    """Treat uncertain or inaccessible output as protected against replacement."""
    try:
        if folder.is_symlink():
            return True
        if not folder.exists():
            return False
        for path in folder.iterdir():
            if path.is_symlink() or path.is_dir() or path.stat().st_size:
                return True
    except OSError:
        return True
    return False


def stop_client(process: subprocess.Popen[bytes]) -> None:
    """Signal only the new process group created by this wrapper."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def watch(
    client: Path,
    args: list[str],
    folder: Path = ANSWER,
    grace: float = GRACE_SECONDS,
    *,
    initial_wait: float = INITIAL_WAIT,
    progress_wait: float = PROGRESS_WAIT,
) -> int:
    """Relay JSONL live. A monotonic deadline also works when the client goes silent."""
    deadline = None
    limit = 0.0
    protected = False
    active = False
    pending = b""
    with (
        subprocess.Popen(
            [client, *args], stdout=subprocess.PIPE, start_new_session=True
        ) as process,
        selectors.DefaultSelector() as selector,
    ):
        assert process.stdout is not None
        selector.register(process.stdout, selectors.EVENT_READ)
        try:
            while True:
                remaining = None if deadline is None else deadline - time.monotonic()
                if remaining is not None and remaining <= 0:
                    if process.poll() is not None:
                        return process.returncode
                    if not protected and has_answer(folder):
                        protected = True
                        deadline = limit
                        continue
                    stop_client(process)
                    status = "present" if protected or has_answer(folder) else "absent"
                    print(f"\n{STOP}answer={status}", flush=True)
                    return 75
                if not selector.select(remaining):
                    continue
                chunk = os.read(process.stdout.fileno(), 65536)
                if not chunk:
                    if deadline is None:
                        return process.wait()
                    try:
                        return process.wait(timeout=max(0, deadline - time.monotonic()))
                    except subprocess.TimeoutExpired:
                        continue
                sys.stdout.buffer.write(chunk)
                sys.stdout.buffer.flush()
                *lines, pending = (pending + chunk).split(b"\n")
                # Large tool results pass through without accumulating the entire line.
                if len(pending) > 65536:
                    pending = b" "
                for line in lines:
                    kind = event_kind(line)
                    if kind == "turn.started":
                        active = True
                    elif kind in ("turn.completed", "turn.failed"):
                        active = False
                        deadline = None
                    elif active and kind == "fallback" and deadline is None:
                        protected = has_answer(folder)
                        now = time.monotonic()
                        limit = now + grace
                        deadline = limit if protected else min(limit, now + initial_wait)
                    elif kind == "progress" and deadline is not None and not protected:
                        deadline = min(limit, time.monotonic() + progress_wait)
        finally:
            if process.poll() is None:
                stop_client(process)


def transport_stop(log: Path) -> str | None:
    """Require a stopped single turn and a final wrapper marker for retry evidence."""
    with log.open("rb") as stream:
        stream.seek(max(0, log.stat().st_size - 128))
        tail = stream.read().splitlines()
        if not tail or not tail[-1].startswith(STOP.encode()):
            return None
        stream.seek(0)
        started = fallback = False
        for line in stream:
            kind = event_kind(line)
            if kind == "turn.started" and not started:
                started = True
            elif kind == "fallback" and started:
                fallback = True
            elif kind and kind != "progress":
                return None
        for status in ("absent", "present"):
            if fallback and tail[-1] == f"{STOP}answer={status}".encode():
                return status
    return None


def main() -> int:
    client = Path(__file__).with_name("codex-original")
    args = sys.argv[1:]
    if args and args[0] in ("exec", "preflight"):
        try:
            status = check(client, requested_model(args))
        except (OSError, subprocess.TimeoutExpired, UnicodeError, json.JSONDecodeError):
            print(FAILURE + "could not read client or catalog", file=sys.stderr)
            return 1
        except ValueError as exc:
            print(FAILURE + str(exc), file=sys.stderr)
            return 1
        if args[0] == "preflight":
            print(status)
            return 0
        if "--json" in args[: args.index("--") if "--" in args else len(args)]:
            return watch(client, args)
    os.execv(client, [str(client), *args])


if __name__ == "__main__":
    sys.exit(main())
