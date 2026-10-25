# Native-context presentation enhancement

**User authorization recorded on 2026-10-12:** after scoped cleanup of the two
Anatomy prototypes, extend the connection between the whole supplied input and
real retained task-solving traces across the presentation. This document records
scope and handoff; it does not restart a paused goal or authorize a new run.

## Scope and baseline

Use [scope JSON](EXPLAINER-SCOPE.json) for membership and priority and
`med explainer queue` for the original campaign's current review state. Consult
selected [ledger](EXPLAINER-LEDGER.json) rows and their audits when needed.
The earlier 154/154 core acceptance is separate from this enhancement pass.
Exclusions remain in force and original acceptance receipts remain unchanged.

Entry coverage is separate from condition coverage: each review names the actual
condition and attempt shown. New renderer/evidence reviews belong with their
group and exact source snapshot, using the existing review machinery.

## Latest recorded checkpoint

**2026-10-12: five of 154 core entries enhanced for one retained condition each;
149 remained.** These are the latest retained enhancement records, not a fresh
coverage audit. Detailed checks, source pins, scientific limits and exports have
one owner in the linked group reviews.

| Condition | Source/coordinate mapping | Canonical review |
| --- | --- | --- |
| BR-019 CT registration | [Mapping](../groups/registration/presentation/anatomy-pose/canonical-mapping.md) · [finding](../groups/registration/findings/br019-full-view-trace.md) | [CT review](../groups/registration/presentation/anatomy-pose/canonical-review.md) |
| BR-026 MRA repair | [Mapping](../groups/tubular-anatomy/presentation/anatomy-repair/canonical-mapping.md) · [finding](../groups/tubular-anatomy/findings/br026-gap-trace.md) | [MRA review](../groups/tubular-anatomy/presentation/anatomy-repair/canonical-review.md) |
| BR-039 partial-CT landmarks | [Mapping](../groups/anatomical-landmarks/presentation/native-landmark-trace/canonical-mapping.md) | [Landmark review](../groups/anatomical-landmarks/presentation/native-landmark-trace/canonical-review.md) |
| BR-037 P03 neutral longitudinal MRI | [Mapping](../groups/longitudinal-reading/presentation/native-mri-trace/canonical-mapping.md) | [MRI review](../groups/longitudinal-reading/presentation/native-mri-trace/canonical-review.md) |
| BR-030 coronary repair and CPR | [Mapping](../groups/tubular-anatomy/presentation/native-coronary-trace/canonical-mapping.md) | [Coronary review](../groups/tubular-anatomy/presentation/native-coronary-trace/canonical-review.md) |

The original [CT manuscript](../groups/registration/presentation/stories/br019-native-trace.story.md)
and [MRA manuscript](../groups/tubular-anatomy/presentation/stories/br026-native-trace.story.md)
remain source-backed examples. Shared compiler/player/reader ownership and build
commands belong in [canonical explainers](EXPLAINERS.md), not campaign checkpoints.

## Completion criteria for each applicable entry

1. **Evidence inventory:** actual input, supplied helpers, output, reference,
   trace/intermediates and their roles/hashes; explicitly identify absent artifacts.
2. **Context:** connect the decisive view to the full supplied volume, slide,
   time series or other task input. A supplied crop is not the original full scan.
3. **Process:** explain consequential observed operations using real retained
   tool actions where available. Reconstructed states are labeled. Do not invent
   cognition, continuous trajectories, patient images, predictions or scores.
4. **Interaction:** controls expose a meaningful variable or comparison and share
   the same scientific data/model as the displayed measurements. Separate reader
   controls from recorded agent actions; keep references behind explicit reveal.
5. **Interpretation:** preserve frozen results, task/reference disputes and
   condition limits. No new trial, clinical claim or difficulty promotion follows
   from an improved explanation.
6. **Integration:** use the canonical story/compiler, shared reader/player and
   selected asset packaging. Avoid expanding the prototypes into 154 independent
   applications or importing the entire visual library for one example.
7. **Verification:** inspect decisive views and reference states; check native
   coordinates/numerical claims, mobile/keyboard/fallback behavior, provenance,
   asset closure and the repository gates for the owned staged snapshot.

For entries without a retained model run, explain the supported task mechanism
and label the absent run. Follow the existing bounded source-resolution policy
before symbolic fallback; retain the top warning and acquisition route. Missing
evidence can limit a trace claim without blocking a truthful task explanation.
Do not count a symbolic demonstration as a real solving trace.

## Unresolved whole-slide handoff

The next recorded candidate is whole-slide search. The
[WSI mapping](../groups/lesion-localization/presentation/native-wsi-trace/canonical-mapping.md)
pins native geometry, exact deliveries and source/reference boundaries. The
[existing synthesis receipt](../groups/lesion-localization/findings/evidence/wsi-sol6-xhigh-v2-diagnostic-synthesis.json)
and `.local/anatomy-pose/wsi/source-resolution-20261012.json` retain source resolution:
fifteen pins across two positive and one negative Sol 6 xhigh conditions matched.
The selected `tumor_084` attempt has 27 steps and nine embedded image deliveries;
its original empty answer and 0/30 study-defined lesion-group result remain intact.

The retained implementation is scaffolding. Complete the canonical story/asset
recipe, native navigation and static fallback, legends, narrow-layout/reference
review and independent source-pinned acceptance before claiming migration.
Saved files are not automatically delivered observations. Helper crop coverage
is not complete visual access because direct TIFF reads were possible. The
50 µm grouping is a study rule, not official challenge FROC. No WSI migration or
visual acceptance is recorded here; pathological interpretation remains subject
to its existing reference and specialist-review limits.

After this bounded entry, prioritize distinct retained P0 capabilities, then
extend P1/P2 families using the current user scope and source availability.
Use [the scoped workflow](EXPLAINER-WORKFLOW.md) for ownership, regression packets
and review. Trials, runtime installs, pushes and publication need their own scope.

## Historical inventory and implementation limits

The first 2026-10-12 inventory remains at
`.local/anatomy-pose/core-evidence-inventory.json`. It followed declared pointers:
154 story files, 124 source-audit receipts, 44 explicit experiment links and
20 entries with a model result plus at least one retained trace artifact. Its
134 further-resolution entries did not establish absence of traces elsewhere.
Oracle/nop runs were excluded; files over 1 MiB had presence/size checks without
a fresh hash claim. The [inventory service](../src/tb3_medical/explainers/inventory.py)
can produce a fresh local report when availability is needed.

The two historical prototype validations used three ignored archival Markdown
dependencies and an empty scratch directory. Their logs and dependency receipt
remain under `.local/anatomy-pose/`; this is a dated validation limit, not a new
implementation dependency. The shared-reader check at
`.local/anatomy-pose/shared-reader-v4/browser-review/receipt.json` retains the CT
canvas-ownership and ordered-transparency fixes. Later canonical checks and their
limits belong to the group reviews above. Raw scans, generated media, original
manuscripts and historical acceptance remain under their existing owners.
