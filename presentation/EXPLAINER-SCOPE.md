# Explainer scope and priority

[EXPLAINER-SCOPE.json](EXPLAINER-SCOPE.json) is the membership and priority owner.
It retains the 2026-09-29 catalogue/brief audit, actor/source decisions, brief
hashes and audited ledger hash. That audit is not clinical qualification or a
fresh upstream/source-asset verification.

## Authority and resumption

Run `med explainer queue` to join scope with current review state by `entry_id`.
Only `automatic_completion=true` enters automatic work; group order followed by
ledger order determines priority. Already reviewed rows leave the production
queue. Unclassified additions need scope review before selection.

The [selection guide](EXPLAINER-CANDIDATES.md) distinguishes the original campaign
from native-context enhancement. Follow [the workflow](EXPLAINER-WORKFLOW.md) for
source resolution, supported symbolic fallback and review. Old blocker labels,
cached unfinished counts and the all-205 sequence do not select current work.

## Group priorities

| Priority | Research scope | Retained membership |
| --- | --- | ---: |
| P0 | Existing TB3 imaging questions and supporting research | 45 core |
| P1 | Clinical localization, segmentation, topology and correspondence | 41 core |
| P1 | Image interpretation, reporting and imaging workflow support | 31 core |
| P2 | Medical image formation, restoration and quantitative maps | 37 core |
| P3 | Biomedical microscopy and broader biomedical visual questions | 13 candidates |
| Outside automatic work | Generic methods, non-imaging/nonmedical work and closed history | 38 |

These membership counts describe the retained audit; derive review progress from
the queue. Per-entry classifications, reasons and source briefs remain in JSON.
In particular, the EIT, photoacoustic and USCT `scope_caveat` fields distinguish
medical modality from evidence of a clinical specimen.

## Reopening and historical review

Candidates need a specific biomedical question, image/specimen and
input/output/reference contract. Generic methods need a concrete medical
application. Record changed scope with its actual actor, source and rationale;
assistant classifications are not user decisions. Historical research stays
closed unless separately reopened.

Exclusion preserves previous files, review receipts, frozen results and source
records. Recorded assistant visual/engineering review is distinct from clinical
validity, task qualification and user acceptance. The
[original completion record](EXPLAINER-COMPLETION-20260929.md) retains the dated
154-core closeout and corrections; it does not complete the later enhancement pass.
