"""Statistics over indexed attempts and comparable execution conditions."""

from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean, median

from .. import harbor, storage
from ..errors import MedicalError
from ..types import Document
from .index import RunIndex, RunSummary


def _coverage(values: list[float | None], *, total: bool = True) -> Document:
    present = [value for value in values if value is not None]
    metrics: Document = {
        "attempts": len(values),
        "reported": len(present),
        "missing": len(values) - len(present),
        "mean": fmean(present) if present else None,
        "median": median(present) if present else None,
        "min": min(present, default=None),
        "max": max(present, default=None),
    }
    if total:
        metrics["sum"] = sum(present) if present else None
    return metrics


def _cost(root: Path, observation: Document) -> tuple[str, float | None]:
    source, digest = (
        observation.get("source_result"),
        harbor.checksum(observation.get("source_sha256")),
    )
    if not source or not digest:
        return "unverified", None
    try:
        path = storage.inside(root, source)
        if not path.is_file():
            return "missing", None
        result = harbor.reported_cost(path, digest)
    except (MedicalError, OSError, ValueError):
        return "unverified", None
    return result


def _counts(values: list[str]) -> dict[str, int]:
    return dict(sorted(Counter(values).items()))


def _aggregate(
    rows: list[RunSummary], costs: dict[str, tuple[str, float | None]] | None
) -> Document:
    scored = [
        run
        for run in rows
        if run.execution_state == "completed" and not run.partial and not run.exception_type
    ]
    rewards = _coverage([run.reward for run in scored], total=False)
    rewards.update(attempts=len(rows), eligible=len(scored), excluded=len(rows) - len(scored))
    metrics: Document = {
        "attempts": len(rows),
        "by_purpose": _counts([run.purpose for run in rows]),
        "execution_states": _counts([run.execution_state or "unknown" for run in rows]),
        "outcomes": _counts([run.outcome or "unknown" for run in rows]),
        "verdicts": sum(run.outcome in {"pass", "fail"} for run in rows),
        "execution_errors": sum(
            run.execution_state == "error" or bool(run.exception_type) for run in rows
        ),
        "reward": rewards,
        "timing_seconds": {
            field: _coverage([run.timing[field] for run in rows])
            for field in ("total", "setup", "agent", "verifier")
        },
        "tokens": {
            "input": _coverage([run.usage["n_input_tokens"] for run in rows]),
            "cached_input": _coverage([run.usage["n_cache_tokens"] for run in rows]),
            "output": _coverage([run.usage["n_output_tokens"] for run in rows]),
            "input_plus_output": _coverage([run.total_tokens for run in rows]),
            "complete_usage": sum(
                all(value is not None for value in run.usage.values()) for run in rows
            ),
        },
    }
    if costs is not None:
        selected = [costs[run.attempt_id] for run in rows]
        metrics["cost_usd"] = {
            **_coverage([value for _, value in selected]),
            "by_status": _counts([status for status, _ in selected]),
        }
    return metrics


def _activity(metrics: Document) -> Document:
    # A task ranking or selection can cover experiments with different score scales.
    return {field: value for field, value in metrics.items() if field != "reward"}


def _condition(run: RunSummary, observation: Document) -> tuple[str | None, ...]:
    digest = harbor.checksum(observation.get("task_digest"))
    if not observation.get("source_result"):
        digest = digest or run.task_digest
    return (
        run.experiment_id,
        run.case,
        run.condition,
        run.harbor_task_id,
        digest,
        run.harbor_task_checksum if not digest else None,
        run.purpose,
        run.agent,
        run.model,
        run.reasoning_effort,
    )


def _member(run: RunSummary, costs: dict[str, tuple[str, float | None]] | None) -> Document:
    row: Document = {
        "attempt_id": run.attempt_id,
        "evaluation_id": run.evaluation_id,
        "execution_state": run.execution_state,
        "outcome": run.outcome,
        "reward": run.reward,
        "partial": run.partial,
        "diagnostic": run.diagnostic,
        "exception_type": run.exception_type,
        "timing_seconds": run.timing,
        "tokens": run.usage,
    }
    if costs is not None:
        row["cost_status"], row["cost_usd"] = costs[run.attempt_id]
    return row


def report(
    index: RunIndex,
    rows: list[RunSummary],
    *,
    drill_down: bool,
    with_cost: bool,
    limit: int | None = None,
) -> Document:
    costs = (
        {
            run.attempt_id: _cost(index.root, index.executions.get(run.attempt_id, {}))
            for run in rows
        }
        if with_cost
        else None
    )
    tasks: dict[tuple[str, str], list[RunSummary]] = defaultdict(list)
    conditions: dict[tuple[str | None, ...], list[RunSummary]] = defaultdict(list)
    for row in rows:
        catalogue = row.catalogue_task_id
        key = ("catalogue", catalogue) if catalogue else ("experiment", row.experiment_id)
        tasks[key].append(row)
        if drill_down:
            conditions[_condition(row, index.executions.get(row.attempt_id, {}))].append(row)
    ranking = [
        {
            "task_id": identity,
            "identity_kind": kind,
            "experiment_ids": sorted({run.experiment_id for run in members}),
            "model_attempts": sum(run.purpose == "research" for run in members),
            **_activity(_aggregate(members, costs)),
        }
        for (kind, identity), members in tasks.items()
    ]
    ranking.sort(key=lambda row: (-row["model_attempts"], row["task_id"], row["identity_kind"]))
    columns = (
        "experiment_id",
        "case",
        "condition",
        "harbor_task_id",
        "task_digest",
        "harbor_task_checksum",
        "purpose",
        "agent",
        "model",
        "reasoning_effort",
    )
    return {
        **_activity(_aggregate(rows, costs)),
        "task_rankings_total": len(ranking),
        "task_rankings": ranking[:limit],
        "groups": [
            {
                **dict(zip(columns, key, strict=True)),
                **_aggregate(members, costs),
                "runs": [_member(run, costs) for run in members],
            }
            for key, members in sorted(
                conditions.items(), key=lambda item: tuple(v or "" for v in item[0])
            )
        ],
    }
