"""Export a public task to a fresh med workspace without launching a job."""

import argparse
import json
import shutil
from pathlib import Path

# Adapt these settings to the lab's synthetic task.
GROUP = "longitudinal"
GROUP_TITLE = "Longitudinal"
QUESTION = "Which visits have unambiguous links?"
TASK = "visit-links"
TITLE = "Synthetic visit links"
PROTOCOL = "Match ordered correspondences on synthetic visits."
SOLVER_SETUP = "COPY visits.json /app/"

SOURCE = Path(__file__).resolve().parents[1] / "tasks" / TASK


def workspace(target: Path) -> Path:
    target.mkdir(parents=True, exist_ok=False)
    group = target / "groups" / GROUP
    (group / "presentation").mkdir(parents=True)
    (target / "workbench.toml").write_text("version = 1\n")
    (group / "group.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "kind": "group",
                "id": GROUP,
                "title": GROUP_TITLE,
                "question": QUESTION,
            }
        )
    )
    (group / "presentation/story.md").write_text(f"# {TITLE}\n")
    return group / "experiments" / TASK


def copy_task(experiment: Path) -> None:
    shutil.copytree(
        SOURCE,
        experiment / "task",
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    (experiment / "protocol.md").write_text(
        f"# {TITLE}\n\n{PROTOCOL} The controls check the contract only.\n"
    )


def stage(target: Path) -> None:
    experiment = workspace(target)
    copy_task(experiment)
    (experiment / "experiment.toml").write_text(
        f"""schema_version = 2
kind = "experiment"
id = "{TASK}"
group_id = "{GROUP}"
title = {json.dumps(TITLE, ensure_ascii=False)}
experiment_stage = "draft"
assessment = "not_assessed"
historical = false
protocol = "protocol.md"
task_path = "groups/{GROUP}/experiments/{TASK}/task"
"""
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        stage(args.destination)
    except OSError as error:
        parser.error(str(error))
