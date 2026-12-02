"""The med runs command family."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from . import core, runs, storage
from .types import Document


def _filters(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--all", dest="include_all", action="store_true", help="Include other indexed purposes"
    )
    for name in ("task", "case", "experiment", "group", "model", "agent"):
        parser.add_argument(f"--{name}", help=f"Match the exact {name} ID or name")
    for axis in ("execution_state", "outcome"):
        flags = ("--execution-state", "--state") if axis == "execution_state" else ("--outcome",)
        parser.add_argument(*flags, choices=[*core.VOCABULARY["axes"][axis]["values"], "unknown"])
    parser.add_argument("--diagnostic", nargs="?", const="yes", choices=("yes", "no", "unknown"))


def _limit(value: str) -> int:
    limit = int(value)
    if limit < 0:
        raise argparse.ArgumentTypeError("limit must be non-negative")
    return limit


def add_parser(subcommands: argparse._SubParsersAction[Any]) -> None:
    parser = subcommands.add_parser("runs", help="Inspect indexed Harbor attempts")
    sub = parser.add_subparsers(dest="runs_command", required=True)
    listing = sub.add_parser("list", help="List indexed model research attempts")
    listing.add_argument(
        "--sort", choices=("newest", "oldest", "duration", "reward", "tokens"), default="newest"
    )
    listing.add_argument("--limit", type=_limit)
    _filters(listing)
    show = sub.add_parser("show", help="Read one indexed attempt and its observation history")
    show.add_argument("attempt")
    trace = sub.add_parser("trace", help="Locate available traces for an indexed attempt")
    trace.add_argument("attempt")
    trace.add_argument("--print", dest="print_trace", action="store_true", help="Print one trace")
    trace.add_argument(
        "--file", help="Print this exact workspace-relative trace path from the listing"
    )
    for command in (listing, show, trace):
        command.add_argument("--json", action="store_true", help="Emit structured JSON")


def _selection(args: argparse.Namespace) -> runs.RunFilters:
    return runs.RunFilters(
        include_all=args.include_all,
        task=args.task,
        case=args.case,
        experiment=args.experiment,
        group=args.group,
        model=args.model,
        agent=args.agent,
        execution_state=args.execution_state,
        outcome=args.outcome,
        diagnostic=args.diagnostic,
    )


def _display(value: object) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def _table(headers: tuple[str, ...], rows: list[tuple[object, ...]]) -> None:
    data = [headers, *(tuple(_display(value) for value in row) for row in rows)]
    widths = [max(map(len, column)) for column in zip(*data, strict=True)]
    for row in data:
        print(
            "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip()
        )


def _list_rows(rows: list[runs.RunSummary], sort: runs.Sort) -> None:
    values: list[object]
    if sort == "duration":
        header, values = "SECONDS", [run.timing["total"] for run in rows]
    elif sort == "tokens":
        header, values = "TOKENS", [run.total_tokens for run in rows]
    else:
        header, values = (
            "TIME",
            [run.started_at or run.observed_at or run.collected_at for run in rows],
        )
    _table(
        (
            "ATTEMPT",
            "TASK",
            "EXPERIMENT",
            "CASE",
            "PURPOSE",
            "MODEL",
            "STATE",
            "OUTCOME",
            "REWARD",
            header,
        ),
        [
            (
                run.attempt_id,
                run.task_label,
                run.experiment_id,
                run.case,
                run.purpose,
                run.model,
                run.execution_state,
                run.outcome,
                run.reward,
                value,
            )
            for run, value in zip(rows, values, strict=True)
        ],
    )


def _show(detail: runs.RunDetail) -> None:
    run = detail.run
    print(run.attempt_id)
    fields = (
        ("Task", run.task_label),
        ("Harbor task", run.harbor_task_id),
        ("Experiment", run.experiment_id),
        ("Group", run.group_id),
        ("Case", run.case),
        ("Condition", run.condition),
        ("Task digest", run.task_digest),
        ("Harbor task checksum", run.harbor_task_checksum),
        ("Purpose", run.purpose),
        ("Agent", run.agent),
        ("Model", run.model),
        ("Effort", run.reasoning_effort),
        ("Diagnostic", run.diagnostic),
        ("Execution state", run.execution_state),
        ("Outcome", run.outcome),
        ("Reward", run.reward),
        ("Exception type", run.exception_type),
        ("Partial", run.partial),
        ("Started", run.started_at),
        ("Finished", run.finished_at),
        ("Observed", run.observed_at),
        ("Collected", run.collected_at),
        ("Selected evaluation", run.evaluation_id),
        ("Source result", run.source_result),
        ("Trace declared", run.trace_declared),
        ("Launch receipt path", run.execution_path),
        ("Attempt record", run.record_path),
        ("Attempt record retained", run.retained),
        *((f"{phase} seconds", value) for phase, value in run.timing.items()),
        *((field, value) for field, value in run.usage.items()),
    )
    for name, value in fields:
        print(f"  {name:<25} {_display(value)}")
    if run.catalogue_tasks:
        print("Catalogue links")
        for link in run.catalogue_tasks:
            print(f"  {link.task_id} ({_display(link.role)})  {_display(link.scope)}")
    print("Observation history")
    if detail.history:
        _table(
            ("EVALUATION", "KIND", "COLLECTED", "STATE", "OUTCOME", "REWARD"),
            [
                (
                    row["id"],
                    row.get("evaluation_kind"),
                    row.get("collected_at"),
                    row["execution_state"],
                    row["outcome"],
                    row.get("reward"),
                )
                for row in detail.history
            ],
        )
    else:
        print("  No evaluation recorded")


def _trace(root: Path, run: runs.RunSummary, args: argparse.Namespace) -> None:
    trace = runs.locate_trace(root, run)
    if args.print_trace or args.file:
        chosen = runs.select_trace(trace, args.file)
        with storage.inside(root, chosen.path).open("r", encoding="utf-8", newline="") as stream:
            if args.json:
                _json({**asdict(trace), "selected": asdict(chosen), "content": stream.read()})
            else:
                for line in stream:
                    sys.stdout.write(line)
    elif args.json:
        _json(asdict(trace))
    else:
        print(f"{trace.attempt_id}  {trace.status}")
        print(
            f"  Launch receipt  {trace.receipt_status}  {_display(trace.receipt_state)}  {_display(trace.receipt_path)}"
        )
        print(f"  Candidate trials  {len(trace.candidate_trials)}")
        for trial in trace.candidate_trials:
            print(f"    {trial}")
        for file in trace.files:
            print(f"  {file.kind:<12} {file.path}")


def _json(result: Document) -> None:
    print(json.dumps(result, indent=2, allow_nan=False))


def dispatch(root: Path, args: argparse.Namespace) -> None:
    index = runs.RunIndex(root)
    if args.runs_command == "list":
        rows = runs.order_runs(index.select(_selection(args)), args.sort)
        displayed = rows[: args.limit]
        if args.json:
            _json({"matched": len(rows), "rows": [asdict(row) for row in displayed]})
        elif displayed:
            _list_rows(displayed, args.sort)
        else:
            print(f"No attempts to display ({len(rows)} matched)")
    elif args.runs_command == "show":
        detail = index.detail(args.attempt)
        if args.json:
            _json(asdict(detail))
        else:
            _show(detail)
    else:
        _trace(index.root, index.run(args.attempt), args)
