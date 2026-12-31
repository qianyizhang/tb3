# Why did two measures of enhancing breast tissue move in opposite directions?

**The series reader measured the brightest connected tissue near the mass.
The source assay included more enhancement elsewhere in its analysis region.**
The part counted by both decreased by 0.114 mL from A to B. Source-positive
tissue outside the reader's selection increased by 2.484 mL. Together those
changes account for the 2.370 mL rise in source functional tumor volume (FTV).
This comparison identifies pixels selected by each rule. It cannot assign
them to viable tumor, vessels or background tissue.

## What the readers saw

The [protocol](../experiments/mr-series-v1/protocol.md) covers one previously
investigated I-SPY2 participant. Four independent Astra high sessions each
saw one complete exam. The joint session saw the same 244 volumes in released
date order. No reference measurements or answers crossed sessions. All five
reports passed the file check. The synthetic qualification was separate.
Each session had one hour. Four solos used 34.6 minutes combined and the
joint read used 12.4 minutes including handoff and verification. No retries.

This is a diagnostic comparison. The operator knew earlier findings and
locked a retrospective image sample before reading the new answers. Both
conditions supplied matching native points for 11 of 11 selected site–dates
at 8 mm and 5 mm. The largest distances were 2.21 mm for solos and 3.85 mm
for the series. These are four selected right breast regions, not all lesions.
The task also allowed ranges. A location match cannot certify diagnosis.

| Site | Visible sample | Solo answer lines in order | Joint lines |
| --- | --- | --- | --- |
| Upper central | A B C D | 21, 20, 21, 22 | 58, 58, 39, 41 |
| Anteromedial spot | A B | 22, 21 | 74 |
| Deeper nodule | A B | 25, 23 | 79 |
| Outer tissue island | A B D | 26, 23, 21 | 80 |

All seven transitions between successive sampled observations could be
reconstructed from the pooled solo points. The joint reader explicitly
linked each at the regional level, including B to D across the weaker outer
signal on C. The D reader prioritized that 11 mm irregular area. The series
reader found a similar tissue island earlier, without convincing structural
growth. Its matching search and delivered comparisons are at session lines
243–254 in attempt-bb809f0195044667. The D reader sampled it at lines 208–212
in attempt-6cbfe44fe1b94659. The reports differ in emphasis. Neither tissue
identity nor the preferred clinical judgment is adjudicated.

## Two measurements on the same exams

| Volume in mL | A | B | C | D |
| --- | ---: | ---: | ---: | ---: |
| Source FTV | 3.213 | 5.584 | 1.649 | 0.385 |
| Series reader's P2 components | 1.799 | 1.548 | 0.289 | 0.149 |
| Shared | 1.590 | 1.476 | — | — |
| Source only | 1.623 | 4.107 | — | — |
| Reader only | 0.208 | 0.071 | — | — |

The [source receipt](../../../docs/evidence/br037-curation.json) supplies
the four reference values. For A and B only, map positive SER voxels inside
each released analysis box into its native grid using DICOM slice origins,
orientation and spacing as in the [earlier audit](ispy2-paired-extent-audit.md).
The two masks contain 3,643 and 6,721 voxels. Replay the series calculation
(lines 381–384 of its session, report lines 47–58) in the stated 47 × 50 × 17
boxes with signed 16-bit P2 minus P0, Gaussian smoothing of 1, 1, 0.35 voxels,
a strict 45% local peak threshold and 26-connectivity. Retain the largest
component on A/B and the largest two on C/D. The counts match exactly at
2,039, 1,863, 328 and 179. Intersections contain 1,803 and 1,777 voxels.
Multiply by each exam's voxel volume before differencing. No voxel-to-voxel
identity across dates is assumed. Do not equate this partition with the
prior 15 mm distance analysis.

The upper central front-to-back span stayed near 22 mm on A/B while its
transverse width decreased. At D two weak areas spanned 18 mm vertically
including the gap. The [earlier findings](ispy2-residual-signal.md) and
uncertain source diameter units still limit interpretation. A threshold,
plane or inclusion rule can change the apparent response. No causal gain,
population estimate or clinical validation follows.

## Evidence

The [catalogue manifest](evidence/mr-series-v1-results.json) pins the six
attempts. In the private workspace `.local/mr-series-v1/`, see `report.html`,
`review.lock`, `answers.lock.json`, `match.json`, `compare.py`, `replay.json`
and `reference.json`. The full report preserves model wording and separates
post-read comparisons from the original sample. Original clinical narratives
were unavailable. The source outcome cannot label individual sites.
