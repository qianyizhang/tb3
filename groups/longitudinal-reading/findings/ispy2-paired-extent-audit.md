# Where did the additional enhancing volume appear in I-SPY2 P03?

Most of the increase occurred away from the dominant focus. A separate small focus
was already visible at baseline. **New fragmentation remains unproven.** A useful
paired read asks whether the smaller focus should change the reported extent and
what would establish its identity.

This is an author-only, retrospective diagnostic audit of [BR-037](../experiments/br037/protocol.md).
The author knew the source results, including downstream outcomes. Calculations use
visits 1 and 2 only. These are two ways of examining the same images. Neither is a
blinded model attempt or an independent clinical read. The historical cue condition
asked about disappearance and cannot stand in for the proposed reconciliation task.

## What the images alone can show

On the right, the day 34 focus looks narrower on first-postcontrast subtraction,
with stronger early enhancement relative to precontrast. A consistent measurement
does not give a single answer across definitions.

| P03 measure | Day 0 | Day 34 |
| --- | ---: | ---: |
| Longest box edge at 50% of local subtraction peak, phase 1 | 19.26 mm | 17.40 mm |
| Same rule, phase 2 | 21.25 mm | 20.62 mm |
| Phase 2 at 30% of peak | 24.57 mm | 25.14 mm |
| Phase 2 enhancing volume in a 25 mm radius | 1.836 cc | 2.322 cc |
| Phase 2 enhancing volume in a 15 mm radius | 1.574 cc | 1.632 cc |
| Phase 5 enhancing volume in a 15 mm radius | 2.867 cc | 2.496 cc |

The first two rows vary phase alone. The next comparison changes threshold alone.
A peak-relative contour can contract as the peak strengthens. A fixed percent
increase over precontrast can simultaneously admit more tissue.

Image-derived review centers were selected using bilateral first-subtraction
projections and local signal, with no source box in this calculation.
Zero-based native P03 centers are (388,272,59) on S54–61 and (384,303,63) on
S115–122. Both grids run right, anterior, superior. Peak locations used 3 mm
Gaussian smoothing. For spans, smooth subtraction at 1 mm, take the connected
component at the maximum within 10 mm, allow 26 neighbors, limit search to 25 mm
and count voxel edges along each axis. For volumes, use unsmoothed images,
precontrast at least 60% of the sphere's 95th percentile rounded to an integer,
at least 70% enhancement and four qualifying neighbors among 26. No late-phase
filter in this proxy. Physical volumes use each native spacing.

| Image-only phase 2 proxy, 25 mm radius | V1 → V2, cc | Source functional tumor volume, cc |
| --- | --- | --- |
| P01, S14/S22 | 3.574 → 0.148 | 3.790 → 0.120 |
| P02, S20/S40 | 19.502 → 6.223 | 22.022 → 8.216 |
| P03 | 1.836 → 2.322 | 3.213 → 5.584 |

P01 centers were (185,332,39) and (197,290,46). P02 centers were (365,175,95)
and (380,175,92). Localization at follow-up is less secure for P01. These
selected contrasts test direction only. The three matches are descriptive.

## Reconciling the source measurements

The reported diameter fell 16.7%. Its unit is unresolved. The workbook does
not validate an absolute image span. The source functional tumor volume (FTV)
rose 73.8%. The [TCIA method guide](https://www.cancerimagingarchive.net/wp-content/uploads/ACRIN-6698-ISPY2-DWI-and-DCE-MRI-Data-Descriptions_20210520.pdf#page=14)
defines the enhancement filters and signal enhancement ratio (SER).
A positive voxel is evidence of passing an assay. Tissue identity needs review.

| Inside each source box | V1, cc | V2, cc | Change, cc |
| --- | ---: | ---: | ---: |
| All positive voxels | 3.213 | 5.584 | +2.370 |
| Within 15 mm of image peak | 1.925 | 2.408 | +0.484 |
| Beyond 15 mm | 1.289 | 3.175 | +1.886 |
| High SER subset of total | 0.709 | 2.191 | +1.482 |

Differences use unrounded values. The 15 mm radius is exploratory. The outer
share of the increase is 79.6%, ranging from 66% to 90% over radii 10, 12, 15,
20 and 25 mm. These are visit-level differences without voxel correspondence.

An alternative partition uses 26-connected components. The largest increased
from 1.875 to 2.176 cc. Its median SER rose from 0.808 to 0.907.
In-box signal connected to positive voxels beyond the box increased from 0.614
to 1.719 cc, accounting for 47% of the total rise. With face-only neighbors
the share is 32%. The two largest remaining branches at V2 extend outside
the box. Thin branching shapes suggest vascular contributions. Neither a
connection nor a break establishes histology. Other in-box signal also grew
from 0.724 to 1.689 cc. Counting all 58 versus 141 components as lesions
would confound tissue, noise, vessels and thresholding.

### How to check the replay

Use the [retained evidence](evidence/ispy2-paired-extent-audit.json) and
[dataset receipts](../../../datasets/ispy2.json). The local review bundle is
`.artifacts/ispy2-paired-audit/`. Match the neutral DCE files to prepared
copies by SHA-256. Use the V1/V2 SER series identified by the author-only
`runs/br037-longitudinal-reading/grounding-summary.json`. Sort slices using
patient positions mapped through the native affine, handle the V2 reversed
slice order, and use inclusive DICOM (0117,10A1–10A2) bounds. Native starts
and sizes are (347,238,34) with (84,100,34) and (340,269,41) with (86,104,33).

For P03 the core lab used phases 0, 2 and 5. Early and late sample times in
(0117,1034) are about 137 and 412 s versus 141 and 424 s. The split series
each have a single zero offset in the solver manifest. Do not interpret this
as simultaneous acquisition. Apply the precontrast floors 475 and 353 and
the 70% enhancement and four-neighbor tests above before trimming to the box.
Require positive late subtraction. Divide early by late subtraction to obtain
SER. This reproduces every positive-map location (3,643 and 6,721 voxels)
with zero mask disagreements and SER error below 0.00051 on positive voxels.
Using unrounded SER ≥ 0.9 reproduces 804 and 2,637 voxels. The local field
`ftv_washout_cc` includes values below 1.0, where late enhancement can still
exceed early enhancement. Restricting to SER > 1 gives 0.250 and 1.274 cc.

The positive-map count matches the source total on five of six exams. P02 V1
has 44,586 versus 44,544 voxels, an unexplained 0.021 cc excess. Do not use
it as an exact spatial reference. No original label or evaluation was changed.

### Technical counterchecks

- Total volume increased in all 12 combinations of early phases 1–4 and
  enhancement cutoffs 50%, 70% and 90%, keeping phase 5 late and the source
  boxes and floors fixed per exam. Phase 1 at 70% gives 0.130 → 1.470 cc.
- The precontrast 95th percentile fell from 791 to 588. Using 50%, 60%, 70%
  or 80% of each visit's percentile preserved the increase. Applying the raw
  V1 floor of 475 to both produces 3.213 → 2.887 cc. Raw MRI scales are
  uncalibrated across visits. This demonstrates sensitivity, not correction.
- A rough opposite-side control mirrored the box across the image midpoint
  with its own floor. It also increased, 0.785 → 1.105 cc. This was neither
  anatomically registered nor a tissue-matched control.
- Moving centers independently by up to 2 mm on each axis left outer volume
  higher at V2 in all 27 positions per exam. Six one-voxel precontrast
  shifts per exam also preserved the outer increase. These perturbations
  do not estimate real motion or exclude deformation.

## A falsifiable follow-up target

A round focus at (376,294,60) and (373,325,64) is visible on adjacent slices.
It lies approximately 7–8 mm medial, 14–15 mm anterior and 2 mm superior to
the respective peak. The relative offsets differ by 0.98 mm. These are
plausible counterparts selected after review. Source component volumes are
0.061 and 0.075 cc. Including the candidate changes the main component's
anterior–posterior span from 24.57 to 31.21 mm at V1 and 29.00 to 32.23 mm
at V2. The components stay separate at 60%, 70%, 80% and 90% enhancement.
At 50% they join at V2 alone. A threshold-dependent bridge is weak evidence
of physical continuity.

**Provisional prediction.** At the next examination, expect this focus to
remain separately identifiable even if the dominant focus contracts. Confidence
is low. Match the bed first using surrounding glandular and vascular landmarks.
Look within 5 mm of the mapped candidate for a rounded local maximum on at least
two adjacent slices, separate at 70% on the same phase rule. A confidently
matched absence, continuous vessel or merged enhancement contradicts the
prediction. Unreliable correspondence or incompatible acquisition is unevaluable.
This author hypothesis has no blinded forecast credit.

## Two proposed solver conditions

Use independent fresh contexts and identical anonymized V1/V2 images, metadata,
tools and output requirements. Discovery receives no numbers. Reconciliation
adds only the two percentage changes. Keep source regions, private tags, this
audit, identities, later images and pathology inaccessible. Require native
citations, matched measurements, candidate correspondence, an alternative
explanation and forecasts locked before any reveal.

Score direction discovery only in the first condition. Compare reproducibility,
localization, competing explanations and unsupported assertions in both. Ask two
breast radiologists independently to mark the dominant region, candidate and
possible vessels before seeing the maps or forecasts. Preserve disagreement
for adjudication. Evaluate next-visit span, source FTV and candidate persistence
separately against a simple smaller-span baseline and persistence controls.
Report pathology independently if later authorized. Use fresh cases for claims
about solver performance.
