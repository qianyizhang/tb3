# Research walkthroughs

The Workbench renders group-owned stories. The [historical ledger and retired walkthroughs](../docs/archive-index.md#retired-walkthroughs) remain recoverable in Git. The BR-003 source study and five cardiac studies now use static illustrations and source-linked results. The BR-031 material-motion and BR-035 mask-to-mechanics players remain interactive.

The [December retirements](../docs/archive-index.md#retired-walkthroughs) keep source screens and earlier contracts as static briefs. The current correspondence, dental and CT studies link their earlier conditions. The two pathology briefs separate proposed outputs from the pilots that actually ran.

## Owners

- Internal canonical scripts live in `groups/<group>/presentation/stories/`.
  Scripts own captions, narration, scope,
  sequencing and integer frame timing. Scientific briefs/protocols remain authoritative.
- `explainers/stories.py` retains the v1 route parser and adds closed v2 models
  discriminated by recipe. Frontmatter and fenced beats are parsed once; only
  integer schema 1 or 2 selects validation. Comments, spacing and CRLF are accepted;
  booleans, numeric strings, duplicate keys and malformed beats are rejected.
  It checks continuity, source locators, provenance,
  recipe dependencies and hashes before projection. No validator acquires data.
- Python presentation contracts still generate browser DTOs. Bindings are explicit
  `illustration.story_id` values, including nested WSI collections.
- [The retained pack index](assets/teaching-prefabs.json) references the existing
  route owner, selected mathematical fixture packs and the existing anatomy
  owner. Topology checks the original route hash; anatomy checks its common source
  case/frame and exact parts/notices. Explicit source-reference packs require a
  recipe-specific reader-only reveal. Evaluator references stay separate from solver inputs.
- `story-timeline.ts` returns an immutable, recipe-discriminated absolute state.
  `use-scene-player.ts` owns the single clock, seek, visibility, reduced motion and
  cleanup for both spatial and planar content.
- `stage.ts` remains the camera, lights, renderer, projection and disposal owner.
  New spatial content uses its existing native seam. Planar stories use DOM/SVG
  without creating WebGL. Recipe dispatch precedes legacy mode selection.
- `TaskVisual.tsx` composes chapters, stage, output, current caption, matching
  legend and transcript. No-GPU spatial views derive from the same fixture and
  plan. Planar stories remain interactive without a GPU. Chinese controls retain
  the explicit English-source note.

## Integrated operations

| Recipe | Distinction preserved |
| --- | --- |
| Route v1 | Original synthetic sampling ribbon; not full BR030 |
| Topology | Selected connected path vs seven-edge inventory; teaching graph is not CTA input |
| Rigid correspondence | One transform, P1–P3 fit, P4–P5 held-out checks, absent P6 and deformation boundary |
| Multiscale | Twelve supplied slots, coordinate navigation, and six-code coverage are separate stories |
| Local edit | Bounded correction, unsupported source-evidence gate, valid unchanged control |
| Shape/material | Identical analytic shells with two material maps; calculation/sparse/volume conditions distinct |
| Longitudinal | Explicit match/new/unobserved relations; actual CT task supplies no candidate locations |
| Anatomy audit | Existing seven-part s1233 assembly; label/witness schema and clean-control semantics |
| Object identity | Anonymous teaching IDs, shared source geometry, condition-specific vocabulary, assignment output and explicit source-name reveal; seven-part s1233 subset is not full A01 |
| Mixed tissue | Retained M02 CT with supplied host/donor outlines; author-only region and LPS witness revealed explicitly; whole/partial/unchanged/focused conditions stay distinct |
| Respiratory correspondence | Actual oblique CT, calibrated source/target sections, source-depth contracts, ordered historical output and separate numerical/visual judgments |
| Registration postmortem | Retained composition repairs, calibrated search boxes, actual CT patch objective and separate author controls/fresh repeats |
| Dental contract v3 | Same-target F018 pair; saved example transfer, explicit target-reference reveal, five exact pulp refinement stages, fixed canal search crop and complete-axis silhouettes; original metrics and development-case limits |
| Segmentation calibration | One public CT; fixed reference-derived slices and boxes, all 116 saved tool masks, input/output/reference separation, per-organ box sensitivity, cached encode/decode denominators and distinct CPU/MPS disagreement |
| Aneurysm localization | Full native MRA, discrete slabs and sections, returned point, weak-region matching, reference miss and source-assisted negative |
| CT organ segmentation | Ten independent binary masks; native CT, saved polygon interpolation, image-conditioned tool candidates, explicit private-reference reveals and organ-balanced comparisons |
| Named landmarks | Actual CT/MRI sections, native-to-world conversion, saved point/status outputs, private reference reveal, wrong-level detections and visible-target denominators |

V2 multiscale stories require `operation: coordinate-navigation`, `supplied-patches`
or `annotation-coverage`; topology requires `ordered-path` or `edge-inventory`.
Every correspondence beat declares `show_deformed_target: true` or `false`.
These fields drive the sampler, scenes, output and legends; renaming IDs does not
change their meaning. The six original sources at revision `0ea91a5` retain their
bytes through compiler-local path/hash/recipe matching. Editing or copying one
requires explicit fields; a familiar filename does not enable legacy decoding.

`anatomy-identity-v1` traverses anonymous teaching objects with `focus`, describes
the condition's vocabulary with `inventory`, and exposes source names only through
`reveal`. Its no-GPU projection retains the same clock, chapters and input-first
state. The retained seven-object s1233 subset shares a source with BR-013 A01;
teaching IDs and source-name rows are explicitly separate from the frozen task.

`mixed-tissue-v1` uses three native CT slices with an explicit
`reader-reference-reveal` policy. The reference region and witness are absent
from the initial rendered view, including without a GPU. Crops are oracle-centred
and labeled as such from the start; this is a reader explanation, not blind search
or solver input. The dedicated source-slice pack pins CC BY / Apache terms,
source hashes, native pixel-to-LPS transforms and separately classified reference
paths. Other recipes retain `no-reference-assets`. Rebuild instructions and
limits are in [the source notice](task-explorer/mixed-tissue/NOTICE.md).

## Build and export

`respiratory-v1` preserves dataset-world geometry across source pixel coordinates,
calibrated CT sections and the retained target points. Its source-depth reveal does
not move points. The q06 reference scene preserves the candidate-centred physical
offset, with the frozen score separate from later visual judgment. The
[source notice](task-explorer/respiratory/NOTICE.md) describes four task contracts,
two cases and reference provenance. No-GPU views use the same calibrated sections.

`registration-analysis-v1` is a planar author postmortem with explicit source-scene
cuts and `reference`, `bounds` and `curve` channels. The
[source notice](task-explorer/registration-analysis/NOTICE.md) pins recovered code,
fresh traces, original scores and diagnostic artifacts. Box extents interpolate
for teaching; only the ±9/±30 mm endpoints were executed. Objective curves sample
a diagnostic straight segment, not a solver path. Independently centred actual
CT patches compare appearance without depicting displacement. Neither presentation
constitutes a blind solver packet or a new medical execution.

`airway-repair-v1` explains the BR-033 airway pilot using [retained source assets](task-explorer/airway-repair/NOTICE.md).
Native meshes, CT sections, submitted routes and CPR coordinates share physical
RAS+ mm. `view` selects a native section, saved route cursor, CPR angle or explicitly
labeled control case; `output` and `reference` reveal separate saved and private
assets. The no-GPU projection preserves these boundaries. Whole-crop connectivity
is distinguished from the frozen route-tube check; detached preservation controls
and the valid local pass remain visible together. No solver iterations are simulated.


Build the frontend with `npm run frontend:build`, then use
`med story build route-unfold-teaching-v1 --output FRESH-DIR` for an individual
reader. The [media guide](tours/TOOL.md) covers optional capture.

## Checks and visual acceptance

```sh
.venv/bin/python -m unittest discover -s tests -p 'test_explanation*.py' -v
node tests/scene_player.cjs
node tests/explanation_story.cjs
node tests/explanation_expansion.cjs
.venv-br030/bin/python tests/expansion_fixture_numerics.py -v
node tests/explanation_story_browser.cjs ROUTE-EXPORT-DIR EXPLORER-HTML
make presentation-check
make check PYTHON=python3.12
```


Use the disposable browser harness for the retained catalogue and native readers.
Keep observations and material limitations with the owning research group.
A build checks presentation behavior only.

`longitudinal-mri-v1` uses [retained BR037 MRI](task-explorer/longitudinal-mri/NOTICE.md) for native citations, phase/sequence choice, saved component-box methods, source endpoint comparisons and forecasts. `output` gates saved points and reproduced method boxes; `reference` gates source-selected crops and source/future measurements. Initial/reset views show input previews without either. P03 acquisition phases are separate 3D files (citation phase 0). Visits remain unregistered, source diameter units unresolved, and mechanical completion distinct from clinical correctness. One same-image pair with several method changes is diagnostic, not causal.

`longitudinal-ct-revised-v1` explains revised inclusion/instance rules and broad supplied context through [audited native views](task-explorer/longitudinal-ct-revised/NOTICE.md). Twelve closed scenes separate two full CT pairs, generic rules, retained partition changes, volume dominance, all size strata, exact context fields, reported exclusions, accepted-focus contours, complete event denominators and qualified comparisons. `view` advances three native sections in each comparison; `output` and `reference` preserve saved-answer and private-label boundaries. Report-selected exclusions appear before their reference reveal. Shared CT drawing helpers retain native scale and orientation. All three saved-score sets replay exactly; no clinical adjudication, new inference or causal context effect is implied.




`ct-organ-v1` uses seventeen actual CT sections and saved masks/prompts from the
four completed single-case conditions. Its `view` channel selects discrete native
planes or organ IDs; it never morphs contours between unrelated acquisitions.
`output` and `reference` keep submitted geometry and private research labels
separate. The [source notice](task-explorer/ct-organ/NOTICE.md) pins the exact CT,
mask, polygon and candidate provenance. Six stomach planes distinguish signed-
distance mask interpolation from box interpolation followed by per-image learned
inference. Output remains ten overlapping binary masks, not one exclusive volume.
Full 3D scores and conditional same-plane diagnostics have distinct denominators.

`dental-v2-v1` compares the same F002 target with and without a supplied F008
annotation. The [native source pack](task-explorer/dental-v2/NOTICE.md) keeps the
supplied example, saved target outputs and private target reference distinct.
`transfer` wipes between the target CT and the example sampled through the saved
displacement field; it does not reenact optimization. Discrete `view` changes
select native pulp/canal sections, while `stage` shows four saved or exactly
reconstructed prior-clipping states. Macro scores retain their original active
denominators; a separately labeled common-union diagnostic and pooled pulp scores
do not replace them. The story qualifies unequal realized compute, one-target
scope and unresolved reference conventions, and supports explicit reference
reveal/reset in the shared planar player without WebGL.

`localized-ct-v1` explains supplied-location candidate judgment using [native retained views](task-explorer/localized-ct/NOTICE.md). Its `view` channel selects discrete axial, orthogonal and serial planes, while `output` and `reference` keep saved judgments and private source labels separate. Supplied points remain fixed in 3D; native affine directions, physical aspect and signed plane offsets distinguish off-plane projection from point containment. Four saved JPEG montages reconstruct exactly. The decision-first contract, empty output, reference disagreement, verifier consistency gap and clinical-report context gap remain distinct. This planar recipe works without WebGL and implies no new trial or clinical adjudication.

`mri-importer-v1` uses [retained synthetic frame records](task-explorer/mri-importer/NOTICE.md) to separate storage order, descriptor ordinals, actual acquisition labels and physical LPS coordinates. Closed scene cuts retain the original task and saved-code replay. `view` visits each actual frame or physical corner discretely; `output` reveals replayed public results and `reference` reveals private aggregate grades. Numerical tiles are exact source samples; projected geometry is labelled as a diagram. The no-GPU view uses the same SVG/DOM data. No new model execution or clinical DICOM conformance claim is implied.
