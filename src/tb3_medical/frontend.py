"""Compatibility entry point for ``tb3_medical.presentation.frontend``."""

from .presentation.frontend import (
    BUILD_DIR,
    BUILD_INPUTS,
    ENTRIES,
    SHARED_INPUTS,
    Entry,
    EntryBuild,
    assets,
    build_snapshot,
    directory_files,
    identity,
    input_hashes,
    load_entry,
    main,
)

__all__ = [
    "BUILD_DIR",
    "BUILD_INPUTS",
    "ENTRIES",
    "SHARED_INPUTS",
    "Entry",
    "EntryBuild",
    "assets",
    "build_snapshot",
    "directory_files",
    "identity",
    "input_hashes",
    "load_entry",
    "main",
]

if __name__ == "__main__":
    main()
