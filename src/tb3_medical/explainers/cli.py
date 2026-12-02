"""Command-line adapters for canonical stories and scoped explainer reviews."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .. import storage
from ..errors import MedicalError
from ..presentation import catalog as task_catalog
from ..presentation import frontend_assets
from ..types import Document


def add_parsers(sub: argparse._SubParsersAction[Any]) -> None:
    p = sub.add_parser("story", help="Draft, check and review canonical task stories")
    story_sub = p.add_subparsers(dest="story_command", required=True)
    story_sub.add_parser("recipes", help="Inspect supported draft recipes and channels")
    s = story_sub.add_parser("export-context", help="Inspect checked renderer and exporter inputs")
    s.add_argument("--entry", choices=frontend_assets.ENTRIES)
    s = story_sub.add_parser("new", help="Create an unbound draft in its catalogue owner")
    s.add_argument("entry")
    s.add_argument("id")
    s.add_argument("--recipe", required=True)
    s.add_argument("--operation", help="Explicit recipe operation; see med story recipes")
    s.add_argument("--acquisition", choices=["ct-parallel", "mri-cartesian"])
    s.add_argument("--catalog", default=task_catalog.DEFAULT_CATALOG)
    s.add_argument("--preview", action="store_true")
    s = story_sub.add_parser("check", help="Compile a story ID or workspace path")
    s.add_argument("source")
    s = story_sub.add_parser("build", help="Assemble a standalone story; no browser or encoder")
    s.add_argument("id")
    s.add_argument("--output", type=Path, required=True)
    s = story_sub.add_parser("batch", help="Prepare, export or verify selected story entries")
    batch_sub = s.add_subparsers(dest="batch_command", required=True)
    b = batch_sub.add_parser("new", help="Pin a review batch; no browser or media execution")
    b.add_argument("entries", nargs="+")
    b.add_argument("--output", type=Path, required=True)
    b.add_argument("--catalog", default=task_catalog.DEFAULT_CATALOG)
    b.add_argument("--stills-only", action="store_true")
    for action in ("run", "check"):
        b = batch_sub.add_parser(action)
        b.add_argument("output", type=Path)
        if action == "check":
            b.add_argument("--decode", action="store_true", help="Also fully decode videos")
    p = sub.add_parser("explainer", help="Select scoped work and record deferred dependencies")
    explainer_sub = p.add_subparsers(dest="explainer_command", required=True)
    e = explainer_sub.add_parser("queue", help="Join scope eligibility with live review status")
    e.add_argument("--output", type=Path, help="Write the complete queue to a new JSON file")
    e = explainer_sub.add_parser(
        "dependencies", help="Render the live deferred dependency register"
    )
    e.add_argument("--output", type=Path, required=True)
    e = explainer_sub.add_parser("prepare", help="Prepare a pinned entry task packet")
    e.add_argument("entry")
    e.add_argument("--output", type=Path, required=True)
    e.add_argument(
        "--regression", action="store_true", help="Reviewed core only; no new completion"
    )
    e.add_argument(
        "--migration-from",
        help="Regression of a new binding; pin and preserve this original ledger story",
    )
    e = explainer_sub.add_parser(
        "defer-blocked", help="Record explicit deferral of blocked core entries"
    )
    e.add_argument("--actor", required=True)
    e.add_argument("--source", required=True)
    e.add_argument("--date", required=True)
    e = explainer_sub.add_parser(
        "review", help="Validate explicit reviewer sign-off and current evidence"
    )
    e.add_argument("--packet", type=Path, required=True)
    e.add_argument("--batch", type=Path, required=True)
    e.add_argument("--inspection", type=Path, required=True)
    e.add_argument("--output", type=Path, required=True)
    e.add_argument("--accept", action="store_true", help="Production only: update this ledger row")


def story(root: Path, args: argparse.Namespace) -> Document | list[Document]:
    from . import authoring as story_authoring
    from . import batches as story_batches

    if args.story_command == "recipes":
        return [asdict(recipe) for recipe in story_authoring.recipes()]
    if args.story_command == "export-context":
        return story_batches.export_context(root, args.entry)
    if args.story_command == "new":
        return story_authoring.new(
            root,
            args.entry,
            args.id,
            recipe=args.recipe,
            acquisition=args.acquisition,
            operation=args.operation,
            catalog=args.catalog,
            preview=args.preview,
        )
    if args.story_command == "check":
        return story_authoring.check(root, args.source)
    if args.story_command == "build":
        from .stories import build_export

        output = args.output if args.output.is_absolute() else root / args.output
        if output.exists():
            raise MedicalError("Story build needs a fresh output directory")
        plan = build_export(root, args.id, output)
        return {"story": plan["id"], "output": str(output)}
    if args.batch_command == "new":
        return story_batches.new(
            root,
            args.entries,
            args.output,
            stills_only=args.stills_only,
            catalog=args.catalog,
        )
    if args.batch_command == "run":
        return story_batches.run(root, args.output)
    return story_batches.check(root, args.output, decode=args.decode)


def explainer(root: Path, args: argparse.Namespace) -> Document:
    from . import queue as explainer_queue

    if args.explainer_command == "review":
        from . import reviews as explainer_reviews

        return explainer_reviews.record(
            root, args.packet, args.batch, args.inspection, args.output, accept=args.accept
        )
    if args.explainer_command == "prepare":
        return explainer_queue.prepare(
            root,
            args.entry,
            args.output,
            regression=args.regression,
            migration_from=args.migration_from,
        )
    if args.explainer_command == "defer-blocked":
        return explainer_queue.defer_blocked(
            root, actor=args.actor, source=args.source, date=args.date
        )

    queue = explainer_queue.inspect_queue(root)
    if not args.output:
        return queue
    relative = args.output.relative_to(root) if args.output.is_absolute() else args.output
    output = storage.inside(root, relative)
    if args.explainer_command == "dependencies":
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x") as stream:
            stream.write(explainer_queue.render_dependency_register(queue))
    else:
        storage.write_new(output, queue)
    return {"output": str(output), "summary": queue["summary"]}
