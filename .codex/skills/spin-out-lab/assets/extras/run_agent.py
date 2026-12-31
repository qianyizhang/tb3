"""Preview one synthetic Codex trial. Pass --execute to run it once."""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path

from extras import stage_med

ROOT = Path(__file__).resolve().parents[1]


def select_backend(backend: str) -> Path | None:
    if backend == "harbor":
        return None
    checkout = Path(os.environ.get("TB3_ROOT", ROOT.parent / "tb3")).resolve()
    binaries = checkout / ".venv/bin"
    if (
        backend == "auto"
        and "TB3_ROOT" not in os.environ
        and not (binaries / "med").is_file()
    ):
        return None
    for name in ("med", "harbor"):
        if not (binaries / name).is_file() or not os.access(binaries / name, os.X_OK):
            raise ValueError(
                f"Missing {binaries / name}. Select --backend harbor for plain Harbor."
            )
    return binaries


def prepare(med: list[str], root: Path) -> Path:
    experiment = stage_med.workspace(root)
    subprocess.run(
        [
            *med,
            "new",
            stage_med.GROUP,
            stage_med.TASK,
            "--title",
            stage_med.TITLE,
        ],
        stdout=subprocess.DEVNULL,
        check=True,
    )
    task = experiment / "task"
    environment = task / "environment"
    dockerfile = environment / "Dockerfile"
    solver = dockerfile.read_text()
    stage_med.copy_task(experiment)
    dockerfile.write_text(f"{solver}\n{stage_med.SOLVER_SETUP}\n")
    shutil.copyfile(
        Path(__file__).with_name("solver-compose.yaml"),
        environment / "docker-compose.yaml",
    )
    return task


def run_tb3(binaries: Path, model: str, effort: str, execute: bool) -> int:
    parent = ROOT / ".local/agent"
    parent.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=parent, prefix="trial-"))
    root = run / "workbench"
    print(f"TB3 workspace: {root}", flush=True)
    med = [str(binaries / "med"), "--root", str(root)]
    task = prepare(med, root)
    command = [
        *med,
        "run",
        stage_med.TASK,
        "--diagnostic",
        "--agent",
        "codex",
        "--model",
        model,
        "--effort",
        effort,
        "--harbor",
        str(binaries / "harbor"),
    ]
    if not execute:
        return subprocess.run([*command, "--preview"]).returncode

    if os.environ.get("DOCKER_CONTEXT", "colima") != "colima" or os.environ.get(
        "DOCKER_HOST"
    ):
        raise ValueError(
            "TB3 builds require default Colima. Check DOCKER_CONTEXT and DOCKER_HOST."
        )
    login = Path(
        os.environ.get("CODEX_AUTH_JSON_PATH", Path.home() / ".codex/auth.json")
    )
    if not login.is_file():
        raise ValueError("TB3 needs a Codex login. Set CODEX_AUTH_JSON_PATH.")
    build = subprocess.check_output(
        [*med, "runtime", "build", str(task / "environment")], text=True
    )
    image = json.loads(build)["image"]
    config = task / "task.toml"
    spec = config.read_text()
    if (
        not re.fullmatch(r"sha256:[0-9a-f]{64}", image)
        or spec.count("[environment]\n") != 1
    ):
        raise ValueError("Cannot pin the staged solver image in task.toml")
    config.write_text(
        spec.replace("[environment]\n", f'[environment]\ndocker_image = "{image}"\n')
    )
    # The isolated solver drops all capabilities. Only the temporary copy is readable by its UID.
    with tempfile.TemporaryDirectory(prefix="lab-login-") as directory:
        auth = Path(directory) / "auth.json"
        shutil.copyfile(login, auth)
        auth.chmod(0o644)
        profile = Path(directory) / "agent.json"
        profile.write_text(json.dumps({"CODEX_AUTH_JSON_PATH": str(auth)}))
        with (run / "result.json").open("x") as output:
            result = subprocess.run(
                [*command, "--agent-env-file", str(profile)],
                env={**os.environ, "DOCKER_CONTEXT": "colima"},
                stdout=output,
            )
    print((run / "result.json").read_text())
    return result.returncode


def run_harbor(model: str, effort: str, execute: bool) -> int:
    command = [
        "uvx",
        "--python",
        "3.12",
        "--from",
        "harbor==0.14.0",
        "harbor",
        "run",
        "-e",
        "docker",
        "-p",
        f"tasks/{stage_med.TASK}",
        "-a",
        "codex",
        "-m",
        model,
        "--ak",
        f"reasoning_effort={effort}",
        "--max-retries",
        "0",
    ]
    print(shlex.join(command), flush=True)
    return subprocess.run(command, cwd=ROOT).returncode if execute else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["auto", "tb3", "harbor"], default="auto")
    parser.add_argument("--model", default="openai/gpt-6.3-astra")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        binaries = select_backend(args.backend)
        if binaries:
            return run_tb3(binaries, args.model, args.effort, args.execute)
        return run_harbor(args.model, args.effort, args.execute)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
