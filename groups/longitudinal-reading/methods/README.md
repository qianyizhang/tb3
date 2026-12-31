# Methods

[Group overview](../README.md)

Use `uv run med list --group longitudinal-reading` for the original records.
New series studies and measurement tools live in `longitudinal-lab`.
The guides below document completed conditions, including negative results.
Their [preparation and launch scripts](../../../docs/archive-index.md#lab-handoffs)
retired. Authorizations applied only to those attempts. Preserve the frozen
tasks, private inputs and outputs for [replay](../../../docs/reproduce.md).

The anatomy and capsule findings pin five case-specific Python files by
hash. Those scripts and their `prior_visibility.py` dependency stay here
for the original review. Use the lab's `longitudinal/registration.py`
for new CT comparisons and `longitudinal/enhancement.py` for MRI analysis.

## Method guides

- [Text-only report audit and paired controls](report-audit/README.md)
- [Second-pair selection](longitudinal-ct-case02/README.md)
- [Image-only baseline](longitudinal-ct-image-only/README.md)
- [Revised image-only task](longitudinal-ct-image-only-v2/README.md)
- [Context comparison](longitudinal-ct-context-v1/README.md)
- [Comprehensive curation](longitudinal-ct-curation-v1/README.md)

## Maintained reproduction recipes

- [BR-037 — longitudinal imaging synthesis](../experiments/br037/reproduction/README.md)

## Verification history

The [2026-09-21 verification receipt](../../../docs/evidence/experiment-support-backfill-20260921.json)
records the original checked scope, hashes, controls and replay counts.
