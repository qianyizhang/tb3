"""Compatibility entry point for ``tb3_medical.explainers.stories``."""

from .explainers.assets import compiler_hashes
from .explainers.manuscript import parse_document
from .explainers.stories import (
    COMPILER_SOURCES,
    build_export,
    compile_for_export,
    compile_story,
    parse_story,
    recipe_policy,
    resolve_stories,
    write_export,
    write_projections,
)

__all__ = [
    "COMPILER_SOURCES",
    "build_export",
    "compile_for_export",
    "compile_story",
    "compiler_hashes",
    "parse_document",
    "parse_story",
    "recipe_policy",
    "resolve_stories",
    "write_export",
    "write_projections",
]
