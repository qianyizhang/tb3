#!/usr/bin/env python3
"""Standalone Codex entry point copied into new Harbor solver images."""

from __future__ import annotations

import json
import os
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
    os.execv(client, [str(client), *args])


if __name__ == "__main__":
    sys.exit(main())
