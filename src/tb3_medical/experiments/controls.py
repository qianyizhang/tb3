"""Assess exact-task controls and publish scoped experiment reviews."""

from __future__ import annotations

from collections.abc import Sequence

from .. import core as c
from .. import storage
from ..errors import MedicalError
from ..types import Document, Pathish, Records
from .tasks import restore_freeze


def condition_matches(attempt: Document, result: Document) -> bool:
    """Compare all declared launcher fields, including absent model/effort on controls."""
    return all(
        attempt[key] == result.get(key)
        for key in ("agent", "model", "reasoning_effort")
        if key in attempt
    )


class ExperimentAssessment:
    """Assess all selected attempts against one projected record set; verify files at use."""

    def __init__(self, root: Pathish, records: Records, *, pending_review: Document | None = None):
        self.root = root
        self.state = c.record_state(records, pending_review=pending_review)

    def require_launch(self, experiment: str, digest: str) -> None:
        if self.state.rows[experiment]["current"].get("assessment") in {
            "needs_review",
            "invalidated",
        }:
            raise MedicalError("Resolve the experiment issue or use an explicitly diagnostic run")
        self.check_controls(digest)

    def check_controls(self, digest: str) -> None:
        available = set()
        unavailable = []
        blocked = []
        for row in self.state.executions.values():
            if row.get("task_digest") != digest or row.get("agent") not in {"oracle", "nop"}:
                continue
            attempt = self.state.rows[row["attempt_id"]]
            if not condition_matches(attempt, row):
                continue
            owner = self.state.rows[attempt["experiment_id"]]
            state = owner["current"]
            if state["assessment"] in {"needs_review", "invalidated"}:
                blocked.append(
                    f"{row['attempt_id']} (owner {owner['id']}, {state['assessment']}): "
                    + state.get(
                        "assessment_reason", "Owner assessment requires a usable scoped review"
                    )
                )
                continue
            if (
                row.get("freeze_checksum_verified")
                and row["execution_state"] == "completed"
                and not row.get("partial")
                and row["outcome"] == ("pass" if row["agent"] == "oracle" else "fail")
            ):
                try:
                    c.verify_inputs(self.root, row.get("evidence", []))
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

    def qualify_all(self, experiment: str, identities: Sequence[str]) -> list[Document]:
        return [self.qualify_attempt(experiment, identity) for identity in identities]

    def qualify_attempt(self, experiment: str, identity: str) -> Document:
        rows = self.state.rows
        attempt = c.record_by_id(rows, identity)
        if attempt["kind"] != "attempt" or attempt["experiment_id"] != experiment:
            raise MedicalError("Select an attempt from the reviewed experiment")
        if rows[experiment]["current"]["assessment"] in {"needs_review", "invalidated"}:
            raise MedicalError("Resolve the experiment issue in a usable scoped review first")
        if not attempt.get("freeze_id"):
            raise MedicalError("This historical attempt has no verified task binding")
        frozen = rows[attempt["freeze_id"]]
        restore_freeze(self.root, frozen)
        self.check_controls(frozen["task_digest"])
        selected = self.state.executions.get(identity)
        if not (
            selected
            and condition_matches(attempt, selected)
            and selected["execution_state"] == "completed"
            and selected["outcome"] in {"pass", "fail"}
            and not selected.get("partial")
            and selected.get("task_digest") == frozen["task_digest"]
            and selected.get("freeze_checksum_verified")
        ):
            raise MedicalError("No normally completed scoring observation bound to that exact task")
        c.verify_inputs(self.root, selected.get("evidence", []))
        return {
            "attempt_id": identity,
            "observation_id": selected["id"],
            "task_digest": frozen["task_digest"],
            "scope": "Local exact-task controls verified; target submission rules still apply.",
        }


def check_controls(root: Pathish, digest: str, *, pending_review: Document | None = None) -> None:
    ExperimentAssessment(root, c.load(root), pending_review=pending_review).check_controls(digest)


def qualify_attempt(
    root: Pathish, experiment: str, identity: str, *, pending_review: Document | None = None
) -> Document:
    assessment = ExperimentAssessment(root, c.load(root), pending_review=pending_review)
    return assessment.qualify_attempt(experiment, identity)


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
    records = c.load(root)
    owner = c.record_by_id(records, experiment)
    if owner["kind"] != "experiment" or not reason or not scope:
        raise MedicalError("Review an experiment's stated conclusions with reason and scope")
    if assessment == "not_assessed" and c.project_records(records)[experiment]["current"][
        "assessment"
    ] in {
        "needs_review",
        "invalidated",
    }:
        raise MedicalError(
            "An adverse assessment cannot be reset to not_assessed; record a usable scoped "
            "reassessment and resolve outstanding issues first"
        )
    for key in resolves:
        issue_row = c.record_by_id(records, key)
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
        proposed = ExperimentAssessment(root, records, pending_review=event)
        event["eligible_attempts"].extend(proposed.qualify_all(experiment, qualify_attempts))
    storage.write_new(
        c.destination(root, owner, "reviews", records=records) / (event["id"] + ".json"), event
    )
    return event
