# Recovering arterial contours beside a venous map

**Use a named arterial segmenter as the first comparator and spend agent time on disputed branches.** A saved specialist map agreed far better with the MRA reference on 012. The public training case cannot tell us how well that advantage transfers. For the image-only condition, a simple rule recovered much of the coverage lost in the dual read while keeping the CTA vein conflict count unchanged.

## What the trials actually did

| Evidence | Reusable operation | Limit to preserve |
| --- | --- | --- |
| [BR-026 repair](../../findings/br026-gap-trace.md) | Sweep signal thresholds and check local attachments before editing. A simple baseline also passed the artificial gap. | The companion unchanged case has a disputed extra branch. Include intact and absent controls. |
| [Earlier route reads](../../findings/cow-pair-v1-results.md) and [image-only extraction](../../findings/topcow012-discovery.md) | Freeze threshold sweeps, skeletons, loops and free ends before testing routes. Check reachability from the actual root. | Lower trunk to left Pcom held in 0/12 CTA settings and 8/12 MRA settings. Starting at the tip bypasses the disputed stretch. Settings reuse one patient. |
| [Astra arterial](../../findings/cow-scratch-v1-results.md) and [dual](../../findings/cow-dual-v1-results.md) | Both wrote coarse-to-fine rigid fits, skeleton graphs, path refinements, local peak thresholds, bone exclusions and cleanup. The dual reader traced CTA veins separately and combined transformed contour distance with native MR signal. | Joint maps share information. A central fit below 1 mm RMS coexists with larger peripheral offsets. Preserve both source profiles and permit disagreement. |
| [Provisional attachments and tributaries](../../ideas/topcow012-paired-reconciliation.md#small-vein-review) | Compare paths to competing arterial and venous parents, with and without exclusion masks. | Review used published seeds. Three posterior routes favored an artery distally. Keep the 15 proposals outside supervision. |

In the private solver session JSONLs listed by each study's `account.json`, compare arterial lines 51, 70, 376–383 and dual lines 50, 78, 155, 286, 372, 1055. They show repeated implementation work. The arterial and dual traces respectively logged 278 and 249 tool calls and returned 195 and 293 images. Those counts identify work to measure. They do not estimate time saved. Both solvers were barred from pretrained tools.

## Read-only 012 replay

The [dual task](../../experiments/cow-dual-v1/protocol.md) reduced CTA arterial calls on labeled veins from 970 to 33, with 96 reverse conflicts. Of previously covered arterial voxels, 6,029 CTA and 15,487 MRA became blank. Only 44 and 197 became venous. This motivates testing **only the blanks**. The host already knew these outcomes. This is exploratory postprocessing of sealed maps, with no new read, training or change to a historical score.

Use the dual map as the base. Compare accepting every arterial-only proposal on a blank with the one-layer rule below. Measure on the original [December TB56 labels](../../findings/topcow012-atlas.md), using native IDs 1–36. Coverage divides recovered voxels by 111,251 CTA or 278,811 MRA. Named Dice requires exact ID agreement in the numerator. Components count all arterial foreground with face contacts, then with diagonal contacts.

| Scan and map | Recovered | Coverage | Dice | Named Dice | Components 6 / 26 | Artery on marked vein |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CTA arterial-only | 85,246 | 76.6% | .788 | .738 | 88 / 30 | 970 |
| CTA dual | 81,468 | 73.2% | .768 | .703 | 86 / 35 | 33 |
| CTA all blanks from arterial-only | 87,497 | 78.6% | .781 | .713 | 108 / 43 | 155 |
| CTA one layer from arterial-only | 85,819 | 77.1% | .784 | .717 | 86 / 35 | 33 |
| MRA arterial-only | 204,707 | 73.4% | .814 | .762 | 33 / 16 | unknown |
| MRA dual | 192,050 | 68.9% | .791 | .719 | 46 / 22 | unknown |
| MRA all blanks from arterial-only | 207,537 | 74.4% | .814 | .735 | 37 / 21 | unknown |
| MRA one layer from arterial-only | 203,067 | 72.8% | .811 | .737 | 46 / 22 | unknown |
| MRA saved ResEncM alone | 268,338 | 96.2% | .968 | .964 | 28 / 15 | unknown |
| MRA all blanks from ResEncM | 268,918 | 96.5% | .946 | .883 | 32 / 18 | unknown |
| MRA one layer from ResEncM | 243,636 | 87.4% | .902 | .837 | 46 / 22 | unknown |

**What the rule buys.** Using the arterial-only donor, 4,351 of 6,911 additions on CTA and 11,017 of 14,717 on MRA intersect marked arteries. Of these, 4,009 and 9,821 match the name. The remaining 2,560 and 3,700 additions outside marked arteries need review. Neither scan regains arterial-only named Dice. All dual-derived maps keep the original venous calls including 96 CTA and 437 MRA overlaps with marked arteries. [TB56](https://topbrain2026.grand-challenge.org/tb56-seg-track/) has no MRA venous positives for evaluation.

**Where to use the existing model.** [BR-033](../../findings/topbrain-screen-scope.md) saved one TA36 ResEncM fold-4 prediction in 141.15 seconds for this MRA. That is a different workload from an agent doing two scans, alignment and reporting. The input voxels and affine match exactly and the TA36 and TB56 MRA arterial references coincide. Treat 012 as training-exposed. Individual fold membership is unverified. Of 14,902 dual arterial voxels outside ResEncM, only 952 were marked arterial and 837 matched by name. Inspect those disagreements selectively. A blanket union or preserving every agent label costs named overlap here. No matched CTA model result was available.

## Reuse the rule

[recover.py](recover.py) is independent of case data and references. Call `recover(dual, proposal, native)` on three nibabel images from the same acquisition. Supply the native source, an integer dual map with 0, 1–36 arteries and 37–48 veins, and a second integer arterial proposal with 0–36. Confirm the label scheme upstream. Numeric ranges alone cannot identify it. All grids require matching shapes, identical affines and mm units. The result contains a new uint8 array and counts by first exclusion. Compare the array against the base for native review locations. The function writes nothing.

1. Keep every nonzero base call. Exclude blank-site candidates within 1 mm of a predicted venous voxel center in physical space. This is a proposed clearance, not calibrated uncertainty.
2. Require the same arterial name on an original face neighbor. Process once in native i, j, k order. Accepted additions never extend the search frontier.
3. In the current 3 × 3 × 3 neighborhood reject other labels and require all occupied neighbors to form one face-connected piece before insertion. Each edit therefore attaches to one existing component under either neighborhood. Order can affect adjacent decisions. This check does not guarantee loop, caliber or anatomical correctness.

This rule needs two predictions. It cannot discover a missing branch, repair a gap, undo a wrong name or verify a vein. Reusing the two costly Astra reads is an offline diagnostic. A future single-pass solver can expose proposals before final assignment and test whether that cheaper source retains the gain.

### Reproduce locally

Use the [retained Python 3.12 environment](../topcow012/README.md) from the repository root. The synthetic tests need only NumPy, SciPy and nibabel. [replay.py](replay.py) additionally needs the two sealed local study folders, dual freeze and images, original atlas inventory and labels, BR-033 source MRA and saved prediction. It verifies hashes and grids and computes predictions before scoring. Both pinned TB56 headers omit units. Only for these two references, the evaluator takes mm from the exactly matching native grid in memory. Solver inputs must declare mm.

```sh
method=groups/tubular-anatomy/methods/vessel_recovery
.venv-br030/bin/python -W error "$method/test_recover.py"
.venv-br030/bin/python -W error "$method/replay.py" | shasum -a 256
```

Expected JSON SHA-256 is `0b6254156214e1adda33798401049b6f8afe90b722d512ae7ec4936eb41adcbb`. Omit the pipe to inspect counts. Keep the [Yang et al. TopCoW](https://zenodo.org/records/15692630) and [TopBrain](https://zenodo.org/records/25041249) inputs and all derivatives private under the original study scope.

## What to build next

**First compare the cheapest available proposals.** Use the [released TA36 baseline](https://topbrain2026.grand-challenge.org/organizer-baselines/) for named arteries. For a partial venous baseline, the [2025 CTA models](https://zenodo.org/records/21959166) cover [six venous classes](https://topbrain2025.grand-challenge.org/data/). Map old 35/36 to TB56 37/38, keep old 37 as bilateral internal cerebral veins without inferring side, and map 38/39/40 to 41/42/43. Reconcile ICA splits separately. Direct ID reuse would turn the vein of Galen and straight sinus into carotids. No new checkpoint was run.

**Build an image-only library before a long solver skill.** Cache per-scan, per-scale signal and Hessian responses in physical units, candidate centerlines, local perpendicular profiles and component IDs. Save each rigid fit with residuals by region. For each disputed junction return both competing paths, minimum signal along each, tangent and caliber changes, root reachability with each edge removed, and native coordinates. Leave unsupported ends open. A short skill can request these operations and inspect only unstable junctions, boundary gaps and unmatched branches. Keep case-specific thresholds, landmarks, manual edits and reference-derived paths outside the solver.

**Learn one branch decision at a time.** Start with an explicit rule ranking arterial versus venous attachment by the margin between competing paths across thresholds. Abstain if the winner changes with small registration or threshold perturbations. Compare regularized logistic regression and a shallow tree on those features plus local contrast, vessel radius, direction, cross-scan support and missingness. Train on independently supported branch interiors and reviewed junctions. Exclude unlabeled background, ambiguous contacts and MRA venous calls from negative labels. For weak proposal recall, [HessNet](https://arxiv.org/abs/2508.15660) reports a 6,000-parameter MRA vessel extractor. Its binary output still needs typing. For naming errors after good extraction, [graph node and edge classification](https://arxiv.org/abs/2007.14472) is a more direct comparator.

**Test transfer before packaging.** Following the [FunSearch approach](https://www.nature.com/articles/s41586-023-06924-6), vary only a bounded scoring function over fixed features. Keep candidate generation, safety checks and evaluator fixed. Group both scans, crops and release versions by patient. Reserve 012 for debugging, tune on development patients only, freeze one rule and evaluate once on untouched patients outside teacher training. Compare raw, rule-only, model-only and assisted conditions with matched inputs and time budgets. Count errors in both directions, blanks, exact names, [centerline overlap and components](https://topcow24.grand-challenge.org/assessment/), incorrect root paths, missed branches, tool calls and wall time per patient. Require no added false connections on intact, absent and crossing controls. Reject gains driven by abstention or loss of named coverage. No trial is queued.
