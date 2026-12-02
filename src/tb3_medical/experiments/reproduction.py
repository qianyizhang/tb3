"""Bundle prepared inputs and record saved-output replay provenance."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .. import core as c
from .. import storage, task_package
from ..errors import MedicalError
from ..types import Document, Pathish


def bundle(
    root: Pathish,
    experiment_id: str,
    destination: Pathish,
    *,
    case: str | None = None,
    input_root: Pathish | None = None,
    include_flagged: bool = False,
) -> Document:
    """Freeze a research handoff and retain its review state and lineage."""
    experiment = c.lookup(root, experiment_id)
    state = c.projection(root)[experiment_id]["current"]
    flagged = state.get("assessment") in {"needs_review", "invalidated"}
    if flagged and not include_flagged:
        raise MedicalError(
            "Selected evidence needs review; use --include-flagged for a research handoff"
        )
    result = task_package.materialize(
        root,
        experiment["reproduction_manifest"],
        destination,
        case=case,
        input_root=input_root,
        assessments={experiment_id: state},
    )
    digest = storage.sha(Path(result["destination"]) / "manifest.json")
    row = {
        "schema_version": 2,
        "kind": "export",
        "id": "export-" + digest[:24],
        "experiment_ids": [experiment_id],
        "recipe": experiment["reproduction_manifest"],
        "manifest_sha256": digest,
        "submission_status": "draft",
        "review_flags_at_export": {experiment_id: state} if flagged else {},
        "evidence": [c.evidence(root, experiment["reproduction_manifest"])],
        "scope": "Prepared-input reproduction bundle; no submission qualification.",
    }
    target = Path(root) / "exports/records" / (row["id"] + ".json")
    if not target.exists():
        storage.write_new(target, row)
    return {**result, "record": row["id"], "source_assessments": {experiment_id: state}}


def replay_package(
    root: Pathish,
    experiment: Document,
    package_root: Pathish,
    manifest: Document,
    case: str | None,
    python: str,
) -> Document:
    """Append replay observations without changing historical execution outcomes."""
    result = task_package.replay(package_root, manifest, case, python)
    records = c.load(root)
    recipe = experiment["reproduction_manifest"]
    for item in result["replays"]:
        source = records[item["source_evaluation"]]
        signature = json.dumps(
            [storage.sha(Path(package_root) / "manifest.json"), item], sort_keys=True
        )
        key = "replay-" + hashlib.sha256(signature.encode()).hexdigest()[:24]
        row = {
            "schema_version": 2,
            "kind": "evaluation",
            "id": key,
            "group_id": experiment["group_id"],
            "experiment_id": experiment["id"],
            "attempt_id": item["attempt_id"],
            "source_evaluation": item["source_evaluation"],
            "evaluation_kind": "saved_output_replay",
            "case": item["case"],
            "execution_state": source["execution_state"],
            "outcome": source["outcome"],
            "collected_at": c.now(),
            "metrics": item["metrics"],
            "replay_matches": item["matches"],
            "exact_match": item["exact_match"],
            "evidence": [c.evidence(root, recipe)],
            "package_manifest_sha256": storage.sha(Path(package_root) / "manifest.json"),
            "scope": result["scope"] + "; same attempt, no new model execution or qualification.",
        }
        if key not in records:
            storage.write_new(c.local_run_path(root, row), row)
            records[key] = row
        item["id"] = key
    return result
