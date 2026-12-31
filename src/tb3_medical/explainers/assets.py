"""Resolve the selected asset closure without acquiring or interpreting medical data."""

from pathlib import Path

from .. import storage

# Explicit compiler identity stays with selected plans, not renderer bundle freshness.
COMPILER_SOURCES = (
    "src/tb3_medical/explainers/stories.py",
    "src/tb3_medical/explainers/assets.py",
    "src/tb3_medical/explainers/manuscript.py",
    "src/tb3_medical/presentation/contracts.py",
    "src/tb3_medical/storage.py",
    "src/tb3_medical/errors.py",
    "src/tb3_medical/types.py",
    "pyproject.toml",
    "uv.lock",
)


def compiler_hashes(root: Path) -> dict[str, str]:
    return {name: storage.sha(storage.inside(root, name)) for name in COMPILER_SOURCES}


def check_dependencies(root: Path, dependencies: dict[str, str]) -> None:
    for name, expected in dependencies.items():
        if storage.sha(storage.inside(root, name)) != expected:
            raise ValueError(f"Compiled story dependency changed: {name}")
