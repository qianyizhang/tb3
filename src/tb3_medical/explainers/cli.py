"""Build individual retained research stories."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..errors import MedicalError
from ..presentation import frontend_assets
from ..types import Document


def add_parsers(sub: argparse._SubParsersAction[Any]) -> None:
    p = sub.add_parser("story", help="Render a research story")
    actions = p.add_subparsers(dest="story_command", required=True)
    context = actions.add_parser(
        "export-context", help="Inspect single-story renderer dependencies"
    )
    context.add_argument("--entry", choices=frontend_assets.ENTRIES)
    build = actions.add_parser("build", help="Assemble a standalone story")
    build.add_argument("id")
    build.add_argument("--output", type=Path, required=True)


def story(root: Path, args: argparse.Namespace) -> Document:
    if args.story_command == "export-context":
        from .packaging import export_context

        return export_context(root, args.entry)
    from .stories import build_export

    output = args.output if args.output.is_absolute() else root / args.output
    if output.exists():
        raise MedicalError("Story build needs a fresh output directory")
    plan = build_export(root, args.id, output)
    return {"story": plan["id"], "output": str(output)}
