"""Verify explicitly built frontend assets before assembling portable publications."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from .. import storage
from ..errors import MedicalError

BUILD_DIR = Path(".local/frontend")
Entry = Literal[
    "explorer",
    "overview",
    "explainer-export",
    "restoration-export",
    "native-trace-export",
    "explorer-served",
    "showcase",
]
ENTRIES: tuple[Entry, ...] = (
    "explorer",
    "overview",
    "explainer-export",
    "restoration-export",
    "native-trace-export",
    "explorer-served",
    "showcase",
)
# Retained for schema-1 batch snapshots. Do not reinterpret historical inventories.
BUILD_INPUTS = (
    "package.json",
    "package-lock.json",
    "tsconfig.json",
    "tsconfig.tooling.json",
    "scripts/build_frontend.mts",
    "presentation/tooling/python.mts",
    "src/tb3_medical/frontend.py",
    "src/tb3_medical/presentation_contracts.py",
    "presentation/assets/teaching-prefabs.json",
    "presentation/task-explorer/assets/Apache-2.0.txt",
)
SHARED_INPUTS = (
    *BUILD_INPUTS[:6],
    "src/tb3_medical/presentation/frontend.py",
    "src/tb3_medical/presentation/contracts.py",
    "src/tb3_medical/presentation/frontend_assets.py",
    "presentation/tooling/frontend-build.mts",
)
SHA256 = Annotated[str, Field(strict=True, pattern=r"^[a-f0-9]{64}$")]


class EntryBuild(BaseModel):
    """Identity of one renderer, independent of other entries in the build receipt."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    inputs: dict[str, SHA256] = Field(min_length=1)
    directories: dict[str, list[str]]
    outputs: dict[str, SHA256] = Field(min_length=1)


def directory_files(root: Path, name: str) -> list[str]:
    root = root.resolve()
    return sorted(
        path.relative_to(root).as_posix()
        for path in storage.inside(root, name).rglob("*")
        if path.is_file()
    )


def load_entry(root: Path, entry: str) -> tuple[EntryBuild, dict[str, bytes]]:
    """Return the selected build identity and the exact verified output bytes."""
    if entry not in ENTRIES:
        raise MedicalError("Unknown frontend entry: " + entry)
    folder = root / BUILD_DIR
    try:
        manifest = json.loads((folder / "manifest.json").read_text())
        if manifest["schema_version"] != 2:
            raise ValueError("rebuild the legacy frontend receipt")
        build = EntryBuild.model_validate(manifest["entries"][entry])
        entry_source = "explorer" if entry == "explorer-served" else entry
        required = {*SHARED_INPUTS, f"presentation/frontend/{entry_source}.tsx"}
        if not required.issubset(build.inputs):
            raise ValueError("incomplete source fingerprint")
        for name, expected in build.inputs.items():
            if storage.sha(storage.inside(root, name)) != expected:
                raise ValueError("source fingerprint differs")
        for name, members in build.directories.items():
            if directory_files(root, name) != members:
                raise ValueError("glob directory membership differs")
        if entry + ".js" not in build.outputs:
            raise ValueError("entry bundle is absent")
        result = {}
        for name, expected in build.outputs.items():
            raw = storage.inside(folder, name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError("compiled asset fingerprint differs")
            result[name] = raw
        return build, result
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise MedicalError(
            "Frontend assets are missing or stale; run npm ci, then npm run frontend:build "
            "from the workbench root before building a presentation."
        ) from exc


def identity(root: Path, entry: str) -> EntryBuild:
    """Validate and pin the selected entry, including its complete emitted output closure."""
    return load_entry(root, entry)[0]


def assets(root: Path, entry: str) -> tuple[str, str]:
    """Return JS/CSS only when the selected source and output fingerprints match."""
    _, outputs = load_entry(root, entry)
    return outputs[entry + ".js"].decode("utf-8"), outputs.get(entry + ".css", b"").decode("utf-8")
