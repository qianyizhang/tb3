# Five separate CT reads and one dated comparison

**The pooled reports provided matching points for 28 of 29 sampled observations.
The joint report provided 16 and linked changes explicitly. One early link
has a competing match.** Both strategies described a changing group of lung
findings. Neither the source reports nor the delivery checks establish the
correct diagnosis.

## What each reader had

The [private study](../experiments/ct-span-v1/protocol.md) used five matched
training volumes over 638 days. Each single reader saw one native scan. The
joint reader saw all five, dates and acquisition metadata. Neither condition
provided report text, target cues or clinical history. Both allowed a full
point or slice range. This stricter point comparison is diagnostic only.

A separate image-only review was locked before opening answers or translated
reports. The assistant sampled axial and coronal views, screened compact
densities and checked local anatomy on neighboring slices. Thirteen selected
regions contained 29 clearly visible centers across dates. This selection
favors change. It excludes possible precursors and does not enumerate all
findings. All six original reports were hashed before comparison.

## Native point checks

A compatible point in the correct study could match one visible center within
12 mm in three dimensions. Physical distances use native voxel spacing.
The same matches hold at 8 mm. The farthest accepted point was 3.2 mm away.

| Measure | Singles pooled | Joint |
| --- | ---: | ---: |
| Matching centers by exam A–E | 0, 3, 6, 9, 10 | 0, 2, 3, 5, 6 |
| Sites with at least one match | 13/13 | 8/13 |
| Sites with matches on multiple dates | 8/8 | 4/8 |

A had no selected visible target. This does not mean A was normal.
The pooled points let a reviewer reconstruct possible links. Only the joint
reader could report explicit changes. It distinguished two right-sided
groups with different timing. The supplied reference descriptions do not
identify every individual focus, and measurement definitions differ.

In the [joint attempt](../experiments/ct-span-v1/attempts/attempt-6cb47824f95a499a.json),
the comparison table on answer line 49 connects an early point to the
larger of two later neighbors. A retrospective smooth alignment put the
early point 2.9 mm from the smaller candidate and 18.5 mm from the larger.
A local search instead favored the higher level with weak similarity.
Identity remains open. Later searches prompted by report text, including
a disagreement about an upper abdominal finding, are outside the 29 cells.
Clinical or identity disputes require independent review on the original
volumes. A regional statement without a point can still be informative.

## Delivery and effort

The pinned synthetic image check and six GPT-6.3 Astra high sessions each
completed once. All passed their separate offline file checks. No replacements
were used. The singles used 55 minutes of agent time in total, the joint read
17.5 minutes. Overlap reduced elapsed medical time to about 41.5 minutes.
Recorded Standard API equivalents were $18.05 for the singles and $10.47 for
the joint session, plus about $0.046 for qualification. Actual charges are
unknown. The [evidence manifest](evidence/ct-span-v1-results.json) binds the
run records. Raw views, reports, per-request calculations and the comparison
remain private in `.local/ct-span-v1/`.

This is a single selected series with unequal reading budgets. No clinical
grading, population estimate or causal comparison follows. The study is
closed. No additional reads are authorized by this record.
