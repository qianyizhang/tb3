"""Assess exact-task controls and publish scoped experiment reviews."""

from __future__ import annotations

from collections.abc import Sequence

from .. import core as c
from .. import storage
from ..errors import MedicalError
from ..types import Document, Pathish
from .tasks import restore_freeze


def check_controls(root: Pathish, digest: str, *, pending_review: Document | None = None) -> None:
    rows = c.projection(root, pending_review=pending_review)
    available = set()
    unavailable = []
    blocked = []
    for row in c.execution_observations(rows).values():
        if row.get("task_digest") != digest or row.get("agent") not in {"oracle", "nop"}:
            continue
        owner = rows[rows[row["attempt_id"]]["experiment_id"]]
        state = owner["current"]
        if state["assessment"] in {"needs_review", "invalidated"}:
            blocked.append(
                f"{row['attempt_id']} (owner {owner['id']}, {state['assessment']}): "
                + state.get("assessment_reason", "Owner assessment requires a usable scoped review")
            )
            continue
        if (
            row.get("freeze_checksum_verified")
            and row["execution_state"] == "completed"
            and not row.get("partial")
            and row["outcome"] == ("pass" if row["agent"] == "oracle" else "fail")
        ):
            try:
                c.verify_inputs(root, row.get("evidence", []))
            except MedicalError as exc:
                unavailable.append(str(exc))
                continue
            available.add(row["agent"])
    if not {"oracle", "nop"}.issubset(available):
        raise MedicalError(
            "Verified runs require current oracle pass and no-op fail on this task from "
            "experiments without unresolved review flags; use --diagnostic for exploration"
            + (". Blocked controls: " + "; ".join(blocked) if blocked else "")
            + (". Unavailable evidence: " + "; ".join(unavailable) if unavailable else "")
        )


def qualify_attempt(
    root: Pathish, experiment: str, identity: str, *, pending_review: Document | None = None
) -> Document:
    """Reassess a diagnostic attempt using existing exact inputs and controls.

    This establishes local control eligibility, not current submission approval.
    """
    rows = c.projection(root, pending_review=pending_review)
    attempt = rows[identity]
    if attempt["kind"] != "attempt" or attempt["experiment_id"] != experiment:
        raise MedicalError("Select an attempt from the reviewed experiment")
    if rows[experiment]["current"]["assessment"] in {"needs_review", "invalidated"}:
        raise MedicalError("Resolve the experiment issue in a usable scoped review first")
    if not attempt.get("freeze_id"):
        raise MedicalError("This historical attempt has no verified task binding")
    frozen = rows[attempt["freeze_id"]]
    restore_freeze(root, frozen)
    check_controls(root, frozen["task_digest"], pending_review=pending_review)
    selected = c.execution_observations(rows).get(identity)
    if not (
        selected
        and selected["execution_state"] == "completed"
        and selected["outcome"] in {"pass", "fail"}
        and not selected.get("partial")
        and selected.get("task_digest") == frozen["task_digest"]
        and selected.get("freeze_checksum_verified")
    ):
        raise MedicalError("No normally completed scoring observation bound to that exact task")
    c.verify_inputs(root, selected.get("evidence", []))
    return {
        "attempt_id": identity,
        "observation_id": selected["id"],
        "task_digest": frozen["task_digest"],
        "scope": "Local exact-task controls verified; target submission rules still apply.",
    }


def review(
    root: Pathish,
    experiment: str,
    assessment: str,
    reason: str,
    scope: str,
    paths: Sequence[str],
    actor: str,
    resolves: Sequence[str] = (),
    eligible_attempts: Sequence[str] = (),
    *,
    qualify_attempts: Sequence[str] = (),
) -> Document:
    owner = c.lookup(root, experiment)
    if owner["kind"] != "experiment" or not reason or not scope:
        raise MedicalError("Review an experiment's stated conclusions with reason and scope")
    if assessment == "not_assessed" and c.projection(root)[experiment]["current"]["assessment"] in {
        "needs_review",
        "invalidated",
    }:
        raise MedicalError(
            "An adverse assessment cannot be reset to not_assessed; record a usable scoped "
            "reassessment and resolve outstanding issues first"
        )
    for key in resolves:
        issue_row = c.lookup(root, key)
        if issue_row["kind"] != "issue" or experiment not in issue_row["experiment_ids"]:
            raise MedicalError("The issue must affect this experiment")
    event = {
        "schema_version": 2,
        "kind": "review",
        "id": c.uid("review"),
        "group_id": owner["group_id"],
        "experiment_id": experiment,
        "assessment": assessment,
        "reason": reason,
        "scope": scope,
        "actor": actor,
        "created_at": c.now(),
        "resolves": list(resolves),
        "eligible_attempts": list(eligible_attempts),
        "evidence": [c.evidence(root, p) for p in paths],
    }
    c.validate_record(event, experiment)
    if qualify_attempts:
        if assessment != "usable":
            raise MedicalError("Attempt qualification requires a usable scoped review")

        # Check the proposed resolution before publishing any optimistic state.
        event["eligible_attempts"].extend(
            qualify_attempt(root, experiment, identity, pending_review=event)
            for identity in qualify_attempts
        )
    storage.write_new(c.destination(root, owner, "reviews") / (event["id"] + ".json"), event)
    return event
