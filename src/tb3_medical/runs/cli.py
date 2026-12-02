"""The med runs command family."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path
from shlex import quote
from typing import Any

from .. import core, storage
from ..types import Document
from . import index as runs
from . import prune, stats, trace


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
    stats = sub.add_parser("stats", help="Rank tasks and summarize comparable indexed attempts")
    stats.add_argument(
        "--with-cost",
        action="store_true",
        help="Read verified Harbor-reported costs for matched attempts",
    )
    stats.add_argument(
        "--limit", type=_limit, help="Maximum task ranking rows (totals cover all matches)"
    )
    _filters(stats)
    show = sub.add_parser("show", help="Read one indexed attempt and its observation history")
    show.add_argument("attempt")
    trace = sub.add_parser("trace", help="Locate available traces for an indexed attempt")
    trace.add_argument("attempt")
    trace.add_argument("--print", dest="print_trace", action="store_true", help="Print one trace")
    trace.add_argument(
        "--file", help="Print this exact workspace-relative trace path from the listing"
    )
    prune = sub.add_parser("prune", help="Plan cleanup of explicitly selected jobs")
    prune.add_argument(
        "--job",
        action="append",
        default=[],
        help="Exact workspace-relative job directory (repeatable)",
    )
    prune.add_argument(
        "--attempt",
        action="append",
        default=[],
        help="Inventory an indexed attempt's job (repeatable)",
    )
    prune.add_argument(
        "--registered-smoke", action="store_true", help="Select all registered smoke job paths"
    )
    prune.add_argument(
        "--apply",
        metavar="PLAN_SHA256",
        help="Apply an exact reviewed plan with the same selectors",
    )
    for command in (listing, show, trace, stats, prune):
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


def _tokens(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value:,f}".rstrip("0").rstrip(".")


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
        header, values = "TOKENS", [_tokens(run.total_tokens) for run in rows]
    else:
        header, values = (
            "TIME (UTC)",
            [
                datetime.fromtimestamp(date, UTC).strftime("%Y-%m-%d %H:%M:%S")
                if (date := run.date) is not None
                else None
                for run in rows
            ],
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
            "DECLARED",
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
                "yes" if run.trace_declared else "no",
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
        *((field, _tokens(value)) for field, value in run.usage.items()),
    )
    for name, value in fields:
        print(f"  {name:<25} {_display(value)}")
    for path in run.declared_trace_paths:
        print(f"  Recorded trace path       {path}")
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
    found = trace.locate_trace(root, run)
    if args.print_trace or args.file:
        chosen = trace.select_trace(found, args.file)
        with storage.inside(root, chosen.path).open("r", encoding="utf-8", newline="") as stream:
            if args.json:
                _json({**asdict(found), "selected": asdict(chosen), "content": stream.read()})
            else:
                for line in stream:
                    sys.stdout.write(line)
    elif args.json:
        _json(asdict(found))
    else:
        print(f"{found.attempt_id}  {found.status}")
        print(
            f"  Launch receipt  {found.receipt_status}  {_display(found.receipt_state)}  {_display(found.receipt_path)}"
        )
        print(f"  Candidate trials  {len(found.candidate_trials)}")
        for trial in found.candidate_trials:
            print(f"    {trial}")
        for file in found.files:
            print(f"  {file.kind:<12} {file.path}")


def _metric(metric: Document, *, tokens: bool = False) -> str:
    value = _tokens(metric["median"]) if tokens else _display(metric["median"])
    return f"{value} ({metric['reported']}/{metric['attempts']})"


def _counts(counts: dict[str, int]) -> str:
    return ", ".join(f"{name} {count}" for name, count in counts.items()) or "none"


def _stats_metrics(row: Document) -> None:
    print(f"  Attempts  {row['attempts']}  ({_counts(row['by_purpose'])})")
    print(f"  States  {_counts(row['execution_states'])}")
    print(
        f"  Outcomes  {_counts(row['outcomes'])}  |  verdicts {row['verdicts']}/{row['attempts']}"
    )
    print(f"  Execution errors  {row['execution_errors']}")
    print(f"  Median total seconds  {_metric(row['timing_seconds']['total'])}")
    tokens = row["tokens"]
    print(
        f"  Median tokens  input {_metric(tokens['input'], tokens=True)}  "
        f"cached input {_metric(tokens['cached_input'], tokens=True)}  output {_metric(tokens['output'], tokens=True)}"
    )
    if "cost_usd" in row:
        costs = row["cost_usd"]
        print(
            f"  Harbor-reported USD  {_display(costs['sum'])}  ({costs['reported']}/{costs['attempts']})"
        )


def _ranking(report: Document) -> None:
    print("Tasks ranked by model research attempts")
    _table(
        ("TASK", "IDENTITY", "MODEL", "ALL MATCHED", "PURPOSES", "MEDIAN SECONDS", "MEDIAN TOKENS"),
        [
            (
                row["task_id"],
                row["identity_kind"],
                row["model_attempts"],
                row["attempts"],
                _counts(row["by_purpose"]),
                _metric(row["timing_seconds"]["total"]),
                _metric(row["tokens"]["input_plus_output"], tokens=True),
            )
            for row in report["task_rankings"]
        ],
    )


def _stats(report: Document) -> None:
    _stats_metrics(report)
    shown = len(report["task_rankings"])
    total = report["task_rankings_total"]
    if shown and not (report["groups"] and total == 1):
        _ranking(report)
    if shown < total:
        print(f"Showing {shown} of {total} task rankings.")
    for group in report["groups"]:
        print()
        dimensions = (
            "experiment_id",
            "case",
            "condition",
            "harbor_task_id",
            "purpose",
            "agent",
            "model",
            "reasoning_effort",
            "task_digest",
            "harbor_task_checksum",
        )
        print(
            "  ".join(
                f"{name}={_display(group[name])}" for name in dimensions if group[name] is not None
            )
        )
        _stats_metrics(group)
        reward = group["reward"]
        print(
            f"  Scored rewards  {reward['reported']}/{reward['eligible']} eligible  "
            f"({reward['excluded']} excluded)  mean {_display(reward['mean'])}  median {_display(reward['median'])}"
        )
        _table(
            ("ATTEMPT", "EVALUATION", "STATE", "OUTCOME", "REWARD"),
            [
                (
                    row["attempt_id"],
                    row["evaluation_id"],
                    row["execution_state"],
                    row["outcome"],
                    row["reward"],
                )
                for row in group["runs"]
            ],
        )


def _prune(index: runs.RunIndex, args: argparse.Namespace) -> None:
    selection = prune.Selection(
        tuple(sorted(set(args.job))), tuple(sorted(set(args.attempt))), args.registered_smoke
    )
    if args.apply is not None:
        result = prune.apply(index, selection, args.apply)
        if args.json:
            _json(result)
        else:
            print(
                f"Removed {result['removed_jobs']} smoke jobs ({result['removed_logical_bytes']} logical bytes)"
            )
        return
    result = prune.plan(index, selection).document()
    if args.json:
        _json(result)
        return
    print(f"Dry run  {result['plan_sha256']}")
    if not result["candidates"]:
        print("No job candidates")
    for row in result["candidates"]:
        scope = row["job"] or ", ".join(row["attempts"])
        if row["absent"]:
            print(f"  {scope}  absent")
            continue
        size = (
            f"{row['logical_bytes']} logical bytes, {row['file_count']} files"
            if row["logical_bytes"] is not None
            else "size unavailable"
        )
        status = "protected" if row["protected_reasons"] else "eligible"
        print(f"  {scope}  {status}  {size}")
        for reason in row["protected_reasons"]:
            print(f"    {reason}")


def _json(result: Document) -> None:
    print(json.dumps(result, indent=2, allow_nan=False))


def dispatch(root: Path, args: argparse.Namespace) -> None:
    index = runs.RunIndex(root)
    if args.runs_command in ("list", "stats"):
        filters = _selection(args)
        rows = index.select(filters)
        if not rows and filters.agent and not filters.include_all and not args.json:
            if index.select(replace(filters, include_all=True)):
                print(
                    f"Other purposes match. Include them with --all --agent {quote(filters.agent)}.",
                    file=sys.stderr,
                )
    if args.runs_command == "list":
        rows = runs.order_runs(rows, args.sort)
        displayed = rows[: args.limit]
        if args.json:
            _json({"matched": len(rows), "rows": [asdict(row) for row in displayed]})
        elif displayed:
            _list_rows(displayed, args.sort)
        else:
            print(f"No attempts to display ({len(rows)} matched)")
    elif args.runs_command == "stats":
        report = stats.report(
            index,
            rows,
            drill_down=bool(args.task or args.experiment),
            with_cost=args.with_cost,
            limit=args.limit,
        )
        if args.json:
            _json(report)
        else:
            _stats(report)
    elif args.runs_command == "prune":
        _prune(index, args)
    elif args.runs_command == "show":
        detail = index.detail(args.attempt)
        if args.json:
            _json(asdict(detail))
        else:
            _show(detail)
    else:
        _trace(index.root, index.run(args.attempt), args)
