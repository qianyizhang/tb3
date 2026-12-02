"""Author, run, inspect and package medical research."""

import argparse
import json
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from . import core as c
from . import frontend, hub, packaging, storage, task_catalog
from .errors import MedicalError
from .experiments import controls, methods, reproduction, tasks
from .runs import execute
from .types import Document


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="med", description=__doc__)
    parser.add_argument("--root", type=Path, help="Workspace containing workbench.toml")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("brief", help="Author or render task explanations; never launches a trial")
    brief_sub = p.add_subparsers(dest="brief_command", required=True)
    for action in ("new", "build", "check"):
        b = brief_sub.add_parser(action)
        b.add_argument("--catalog", default=task_catalog.DEFAULT_CATALOG)
        if action == "new":
            b.add_argument("id")
            b.add_argument("--title", required=True)
            b.add_argument("--repository", required=True)
            b.add_argument("--family", required=True)
            b.add_argument("--repository-id", help="Optional source-inventory repository ID")
            b.add_argument("--destination", required=True)
        elif action == "build":
            b.add_argument("--output", type=Path, default=Path("runs/task-explorer/index.html"))
            b.add_argument("--delivery", choices=["served", "offline"], default="offline")
    p = sub.add_parser(
        "evidence",
        help="Collect and validate model-free evidence inventories for agent-authored explanations",
    )
    evidence_sub = p.add_subparsers(dest="evidence_command", required=True)
    e = evidence_sub.add_parser("collect", help="Collect a structured evidence inventory")
    e.add_argument("targets", nargs="+")
    e.add_argument("--output", type=Path)
    e = evidence_sub.add_parser("check", help="Verify a saved evidence inventory")
    e.add_argument("manifest", type=Path)
    e = evidence_sub.add_parser("build", help="Render a factual Markdown index from an inventory")
    e.add_argument("manifest", type=Path)
    e.add_argument("--output", type=Path, required=True)
    e = evidence_sub.add_parser("new", help="Scaffold a first-class analysis finding")
    e.add_argument("group")
    e.add_argument("id")
    e.add_argument("targets", nargs="+")
    e.add_argument("--title", required=True)
    e.add_argument("--analysis-kind", choices=sorted(c.ANALYSIS_KINDS), required=True)
    p = sub.add_parser("story", help="Draft, check and review canonical task stories")
    story_sub = p.add_subparsers(dest="story_command", required=True)
    story_sub.add_parser("recipes", help="Inspect supported draft recipes and channels")
    s = story_sub.add_parser("export-context", help="Inspect checked renderer and exporter inputs")
    s.add_argument("--entry", choices=frontend.ENTRIES)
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
    p = sub.add_parser(
        "artifacts", help="Plan, deduplicate, recover and explicitly retire local artifacts"
    )
    artifact_sub = p.add_subparsers(dest="artifact_command", required=True)
    a = artifact_sub.add_parser(
        "init", help="Create a retention job with unclassified active scopes"
    )
    a.add_argument("paths", nargs="+")
    a.add_argument("--id", required=True)
    a.add_argument("--owner", required=True)
    a.add_argument("--source-task", required=True)
    a.add_argument("--output", type=Path, required=True)
    a = artifact_sub.add_parser(
        "plan", help="Hash a bounded scope and measure exact duplicate bytes"
    )
    a.add_argument("job", type=Path)
    a.add_argument("--output", type=Path, required=True)
    for action, description, output_help in (
        ("pack", "Store exact bytes and preserve source files", "Fresh pack receipt JSON path"),
        ("verify", "Verify stored bytes against a supplied manifest", ""),
        ("restore", "Restore independent files into a fresh directory", "Fresh recovery directory"),
        (
            "retire",
            "Remove authorized source copies after full recovery verification",
            "Fresh directory for retirement intent, events and result",
        ),
    ):
        a = artifact_sub.add_parser(action, help=description, description=description)
        a.add_argument("plan", type=Path, help="Plan JSON or stored occurrence manifest")
        a.add_argument("--store", type=Path, required=True, help="Artifact object store directory")
        if action != "verify":
            a.add_argument("--output", type=Path, required=True, help=output_help)
        if action == "retire":
            a.add_argument(
                "--recovery", type=Path, required=True, help="Complete restored copy to verify"
            )
            a.add_argument(
                "--plan-sha256", required=True, help="Exact SHA-256 pinned by the receipt"
            )
            a.add_argument(
                "--authorization", required=True, help="Source of the user's scope authorization"
            )
    p = sub.add_parser("list")
    p.add_argument("query", nargs="?", default="")
    p.add_argument("--kind", choices=sorted(c.KINDS))
    p.add_argument("--group")
    p.add_argument("--analysis-kind", choices=sorted(c.ANALYSIS_KINDS))
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("show")
    p.add_argument("id")
    p = sub.add_parser("check")
    p.add_argument(
        "--assets", action="store_true", help="Also verify retained presentation source assets"
    )
    p = sub.add_parser("new")
    p.add_argument("group")
    p.add_argument("id")
    p.add_argument("--title", required=True)
    p = sub.add_parser("idea")
    p.add_argument("group")
    p.add_argument("id")
    p.add_argument("--title", required=True)
    p.add_argument("--question", required=True)
    p.add_argument("--source", required=True)
    p = sub.add_parser("decide")
    p.add_argument("id")
    p.add_argument("state", choices=c.VOCABULARY["axes"]["idea_state"]["values"])
    p.add_argument("--reason", required=True)
    p.add_argument("--actor", choices=["user", "assistant"], required=True)
    p.add_argument("--source", required=True)
    p.add_argument(
        "--accepted",
        action="store_true",
        help="Record an already accepted decision with its user source",
    )
    p = sub.add_parser("issue")
    p.add_argument("targets", nargs="+")
    p.add_argument("--reason", required=True)
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--actor", default="assistant")
    p = sub.add_parser("review")
    p.add_argument("experiment")
    p.add_argument("assessment", choices=c.VOCABULARY["axes"]["assessment"]["values"])
    p.add_argument("--reason", required=True)
    p.add_argument("--scope", required=True)
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--actor", default="assistant")
    p.add_argument("--resolves", action="append", default=[])
    p.add_argument("--qualify-attempt", action="append", default=[])
    p = sub.add_parser("prepare")
    p.add_argument("experiment")
    p.add_argument("--case")
    p.add_argument("--execute", action="store_true")
    p.add_argument(
        "--input-root", type=Path, help="Prepared input bundle; checked against exact hashes"
    )
    p = sub.add_parser("bundle", help="Build a self-contained experiment handoff; no execution")
    p.add_argument("experiment")
    p.add_argument("destination", type=Path)
    p.add_argument("--case")
    p.add_argument("--input-root", type=Path)
    p.add_argument("--include-flagged", action="store_true")
    p = sub.add_parser("evaluate", help="Score a new answer using the selected prepared task")
    p.add_argument("experiment")
    p.add_argument("--case", required=True)
    p.add_argument("--answer", type=Path, required=True)
    p.add_argument("--python", default=sys.executable)
    from .runs import cli as runs_cli

    runs_cli.add_parser(sub)
    p = sub.add_parser("run")
    p.add_argument("experiment")
    p.add_argument("--case")
    p.add_argument("--agent", choices=["oracle", "nop", "codex"], default="codex")
    p.add_argument("--model")
    p.add_argument("--effort")
    p.add_argument(
        "--agent-env-file", type=Path, help="Local JSON object of explicit Harbor agent env values"
    )
    p.add_argument("--harbor", default="harbor")
    p.add_argument("--diagnostic", action="store_true")
    p.add_argument("--preview", action="store_true")
    p = sub.add_parser("collect")
    p.add_argument("experiment")
    p.add_argument("sources", nargs="+")
    p = sub.add_parser("retain", help="Copy selected attempt receipts into the research record")
    p.add_argument("attempts", metavar="ATTEMPT", nargs="+")
    p = sub.add_parser("hub", help="Inspect or upload existing Harbor jobs to Harbor Hub")
    hub_sub = p.add_subparsers(dest="hub_command", required=True)
    h = hub_sub.add_parser("scan", help="Inventory local jobs, their purpose, and upload blockers")
    h.add_argument("--purpose", choices=hub.PURPOSES)
    h = hub_sub.add_parser("inspect", help="List the exact files Harbor would upload")
    h.add_argument("target", help="Attempt ID or local job directory")
    h = hub_sub.add_parser("upload", help="Upload a reviewed job to Harbor Hub")
    h.add_argument("target", help="Attempt ID or local job directory")
    h.add_argument(
        "--reviewed", action="store_true", help="Acknowledge review of payload and rights"
    )
    h.add_argument("--public", action="store_true", help="Make the uploaded job public")
    h.add_argument("--harbor", default="harbor", help="Harbor CLI executable")
    p = sub.add_parser("replay")
    p.add_argument("experiment")
    p.add_argument("--case")
    p.add_argument("--python", default=sys.executable)
    p = sub.add_parser("view")
    p.add_argument("experiment")
    p.add_argument("--case", required=True)
    p.add_argument("--output", type=Path)
    p = sub.add_parser("present")
    p.add_argument("--output", type=Path, default=Path(".local/site"))
    p.add_argument("--serve", action="store_true")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--local-media", action="store_true")
    p = sub.add_parser("media")
    p.add_argument("operation", choices=["prepare", "check", "optimize"])
    p = sub.add_parser("export")
    p.add_argument("recipe")
    p.add_argument("destination", type=Path)
    p.add_argument("--include-flagged", action="store_true")
    p = sub.add_parser("verify-package")
    p.add_argument("destination", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result: Document | list[Document]
    try:
        if args.command == "verify-package":
            from . import task_package

            manifest = storage.read(args.destination / "manifest.json")
            if manifest.get("experiment_id") and manifest.get("cases"):
                if (args.destination / "INCOMPLETE").exists():
                    raise MedicalError("Package preparation is incomplete")
                result = task_package.verify(args.destination, manifest)
            else:
                result = packaging.verify(args.destination)
            print(json.dumps(result, indent=2))
            return 0
        root = (
            Path.cwd()
            if args.command == "artifacts"
            and args.artifact_command in {"init", "verify", "restore"}
            else c.workspace(args.root)
        )
        command = args.command
        if command == "runs":
            from .runs import cli as runs_cli

            runs_cli.dispatch(root, args)
            return 0
        if command == "artifacts":
            from . import artifact_retention

            if args.artifact_command == "init":
                result = artifact_retention.init_job(
                    args.paths,
                    id=args.id,
                    owner=args.owner,
                    source_task=args.source_task,
                    output=args.output,
                )
            elif args.artifact_command == "plan":
                result = artifact_retention.plan(root, args.job, args.output)
            elif args.artifact_command == "pack":
                result = artifact_retention.pack(root, args.plan, args.store, args.output)
            elif args.artifact_command == "verify":
                result = artifact_retention.verify(args.plan, args.store)
            elif args.artifact_command == "retire":
                result = artifact_retention.retire(
                    root,
                    args.plan,
                    args.store,
                    args.recovery,
                    args.output,
                    expected_sha256=args.plan_sha256,
                    authorization=args.authorization,
                )
            else:
                result = artifact_retention.restore(args.plan, args.store, args.output)
        elif command == "list":
            rows = [
                r
                for r in c.projection(root).values()
                if (not args.kind or r["kind"] == args.kind)
                and (not args.group or r.get("group_id", r["id"]) == args.group)
                and (not args.analysis_kind or r.get("analysis_kind") == args.analysis_kind)
                and all(word in json.dumps(r).lower() for word in args.query.lower().split())
            ]
            if not args.json:
                for row in rows:
                    axes = c.VOCABULARY["display_rules"].get(row["kind"] + "_primary", [])
                    labels = [
                        c.VOCABULARY["axes"][a]["values"][row["current"][a]]["label"]
                        for a in axes
                        if a in row["current"]
                    ]
                    print(
                        f"{row['kind']:11} {row['id']:55} {' / '.join(labels):30} {row.get('title', '')}"
                    )
                return 0
            result = rows
        elif command == "show":
            result = c.projection(root)[args.id]
        elif command == "check":
            from .presentation import assets, check

            result = check(root)
            from . import task_briefs

            if (root / task_briefs.DEFAULT_CATALOG).is_file():
                result["task_briefs"] = task_briefs.check(root)
            if args.assets:
                result.update(assets(root))
        elif command == "brief":
            from . import task_briefs

            if args.brief_command == "new":
                result = task_briefs.new(
                    root,
                    args.id,
                    args.title,
                    args.repository,
                    args.family,
                    args.destination,
                    args.catalog,
                    args.repository_id,
                )
            elif args.brief_command == "build":
                output = args.output if args.output.is_absolute() else root / args.output
                result = task_briefs.build(
                    root, output, args.catalog, served=args.delivery == "served"
                )
            else:
                result = task_briefs.check(root, args.catalog)
        elif command == "evidence":
            from . import evidence

            if args.evidence_command == "collect":
                result = evidence.collect(root, args.targets)
                if args.output:
                    output = args.output if args.output.is_absolute() else root / args.output
                    evidence.write_manifest(output, result)
                    result = {"output": str(output), **evidence.summary(result)}
            elif args.evidence_command == "check":
                manifest = args.manifest if args.manifest.is_absolute() else root / args.manifest
                result = evidence.check(root, manifest)
            elif args.evidence_command == "build":
                manifest = args.manifest if args.manifest.is_absolute() else root / args.manifest
                output = args.output if args.output.is_absolute() else root / args.output
                result = evidence.build(root, manifest, output)
            else:
                result = evidence.new(
                    root,
                    args.group,
                    args.id,
                    args.title,
                    args.analysis_kind,
                    args.targets,
                )
        elif command == "explainer":
            from . import explainer_queue

            if args.explainer_command == "review":
                from . import explainer_reviews

                result = explainer_reviews.record(
                    root, args.packet, args.batch, args.inspection, args.output, accept=args.accept
                )
            elif args.explainer_command == "prepare":
                result = explainer_queue.prepare(
                    root,
                    args.entry,
                    args.output,
                    regression=args.regression,
                    migration_from=args.migration_from,
                )
            elif args.explainer_command == "defer-blocked":
                result = explainer_queue.defer_blocked(
                    root, actor=args.actor, source=args.source, date=args.date
                )
            else:
                queue = explainer_queue.inspect_queue(root)
                result = queue
                if args.output:
                    relative = args.output
                    if relative.is_absolute():
                        relative = relative.relative_to(root)
                    output = storage.inside(root, relative)
                    if args.explainer_command == "dependencies":
                        output.parent.mkdir(parents=True, exist_ok=True)
                        with output.open("x") as stream:
                            stream.write(explainer_queue.render_dependency_register(queue))
                    else:
                        storage.write_new(output, queue)
                    result = {"output": str(output), "summary": queue["summary"]}
        elif command == "story":
            from . import story_authoring, story_batches

            if args.story_command == "recipes":
                result = [asdict(recipe) for recipe in story_authoring.recipes()]
            elif args.story_command == "export-context":
                result = story_batches.export_context(root, args.entry)
            elif args.story_command == "new":
                result = story_authoring.new(
                    root,
                    args.entry,
                    args.id,
                    recipe=args.recipe,
                    acquisition=args.acquisition,
                    operation=args.operation,
                    catalog=args.catalog,
                    preview=args.preview,
                )
            elif args.story_command == "check":
                result = story_authoring.check(root, args.source)
            elif args.story_command == "build":
                from .explanation_stories import build_export

                output = args.output if args.output.is_absolute() else root / args.output
                if output.exists():
                    raise MedicalError("Story build needs a fresh output directory")
                plan = build_export(root, args.id, output)
                result = {"story": plan["id"], "output": str(output)}
            elif args.batch_command == "new":
                result = story_batches.new(
                    root,
                    args.entries,
                    args.output,
                    stills_only=args.stills_only,
                    catalog=args.catalog,
                )
            elif args.batch_command == "run":
                result = story_batches.run(root, args.output)
            else:
                result = story_batches.check(root, args.output, decode=args.decode)
        elif command == "new":
            result = tasks.new(root, args.group, args.id, args.title)
        elif command == "idea":
            result = c.add_idea(root, args.group, args.id, args.title, args.question, args.source)
        elif command == "decide":
            result = c.decide(
                root, args.id, args.state, args.reason, args.actor, args.source, args.accepted
            )
        elif command == "issue":
            result = c.issue(root, args.targets, args.reason, args.evidence, args.actor)
        elif command == "review":
            result = controls.review(
                root,
                args.experiment,
                args.assessment,
                args.reason,
                args.scope,
                args.evidence,
                args.actor,
                args.resolves,
                qualify_attempts=args.qualify_attempt,
            )
        elif command == "prepare":
            result = methods.prepare(
                root, args.experiment, args.case, args.execute, input_root=args.input_root
            )
        elif command == "bundle":
            result = reproduction.bundle(
                root,
                args.experiment,
                args.destination,
                case=args.case,
                input_root=args.input_root,
                include_flagged=args.include_flagged,
            )
        elif command == "evaluate":
            method = methods.method_for(root, c.lookup(root, args.experiment))
            result = method.evaluate(args.case, args.answer, args.python)
        elif command == "run":
            result = execute.run(
                root,
                args.experiment,
                args.agent,
                args.harbor,
                case=args.case,
                model=args.model,
                effort=args.effort,
                agent_env_file=args.agent_env_file,
                diagnostic=args.diagnostic,
                preview=args.preview,
            )
        elif command == "collect":
            result = execute.collect(root, args.experiment, args.sources)
        elif command == "retain":
            result = execute.retain(root, args.attempts)
        elif command == "hub":
            if args.hub_command == "scan":
                result = hub.scan(root, purpose=args.purpose)
            elif args.hub_command == "inspect":
                result = hub.inspect(root, args.target)
            else:
                result = hub.upload(
                    root,
                    args.target,
                    reviewed=args.reviewed,
                    public=args.public,
                    executable=args.harbor,
                )
        elif command in {"replay", "view"}:
            method = methods.method_for(root, c.lookup(root, args.experiment))
            result = (
                method.replay(args.case, args.python)
                if command == "replay"
                else method.view(args.case, args.output)
            )
        elif command == "media":
            from . import media

            operations = {
                "prepare": media.prepare,
                "check": media.check,
                "optimize": media.optimize,
            }
            result = operations[args.operation](root)
        elif command == "export":
            result = packaging.export(
                root, args.recipe, args.destination, include_flagged=args.include_flagged
            )
        elif command == "present":
            from .presentation import present, serve

            output = args.output if args.output.is_absolute() else root / args.output
            result = present(root, output, args.local_media, served=args.serve)
            if args.serve:
                print(f"Open http://127.0.0.1:{args.port}/", flush=True)
                serve(output, args.port)
        else:
            raise MedicalError(f"Unknown command: {command}")
        print(json.dumps(result, indent=2, allow_nan=False))
        if command == "story" and isinstance(result, dict) and result.get("ok") is False:
            return 1
        if (
            command == "run"
            and isinstance(result, dict)
            and result.get("execution_state") in {"error", "interrupted"}
        ):
            return 1
        if command == "replay" and isinstance(result, dict) and not result.get("all_match", True):
            return 1
        if (
            command == "hub"
            and args.hub_command == "upload"
            and isinstance(result, dict)
            and not result.get("uploaded")
        ):
            return 1
        return 0
    except (
        MedicalError,
        OSError,
        ValueError,
        KeyError,
        subprocess.SubprocessError,
    ) as exc:
        print(f"med: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
