# What does the provisional arterial reference explain?

**Three additions explain 1.10% of Astra-only CTA voxels and 0.86% of Astra-only MRA voxels.** They do not establish that every remaining discrepancy is an error. The edits sampled three suspected continuations, without a representative audit of the rest.

This is a matched secondary comparison of [one frozen read](cow-scratch-v1-results.md) with the [v1 review](../ideas/topcow012-paired-reconciliation.md#provisional-mask-review-v1). The diagnostic [protocol](../experiments/cow-scratch-v1/protocol.md), [execution manifest](evidence/cow-scratch-v1-results.json), report-delivery outcome and original scores stand. Only the evaluation masks changed. The reviewer knew this training pair and used opposite-scan paths before seeing the new predictions. No new inference or clinical adjudication.

## Which outside voxels have an explanation?

These four rows partition predictions outside the original TB56 IDs 1–36. Counts are separate because native voxel sizes differ. V1 preserves all existing annotations.

| Evidence | CTA of 19,849 | MRA of 19,659 |
| --- | ---: | ---: |
| Inside a v1 extension | 219 | 169 |
| Separate review-only candidates | 405 | 953 |
| Competing published venous labels | 970 | 0 |
| Other unlabeled voxels | 18,255 | 18,537 |

Even crediting all overlapping review proposals as vessels gives 624/19,849 (3.14%) and 1,122/19,659 (5.71%). This sensitivity calculation neither verifies those proposals nor sets an upper bound on missing annotation. No candidate changed the scores below.

| Count or Dice | CTA published | CTA v1 | MRA published | MRA v1 |
| --- | ---: | ---: | ---: | ---: |
| Reference only | 26,005 | 26,078 | 74,104 | 74,167 |
| Astra only | 19,849 | 19,630 | 19,659 | 19,490 |
| Vessel on both, different name | 5,377 | 5,480 | 13,082 | 13,082 |
| Vessel disagreement | 45,854 | 45,708 | 93,763 | 93,657 |
| Vessel Dice | 0.78805 | 0.78901 | 0.81366 | 0.81395 |
| Same-ID Dice | 0.73835 | 0.73842 | 0.76166 | 0.76198 |

The net decrease in vessel disagreement is 146 CTA voxels (0.32%) and 106 MRA voxels (0.11%). The new extents include 73 and 63 voxels left blank by Astra. Including wrong names, disagreement drops by 43 and 106 voxels respectively, counting each differing location once.

## Native examples

Open `.local/cow-scratch-refine-v1/index.html` for ten selected crops and their native slices. Cyan shows the published class, green the addition, amber the frozen prediction and magenta excluded proposals. Slab projections can superimpose structures. Counts use exact native 3D intersections.

- **New support.** MRA right M1 gains 232 voxels. Astra already called 169 right M1, lifting class Dice from 0.564 to 0.598. Through ordered IDs 35 → 4 → 5 starting at k 0, Astra reaches 44 of those 169 by shared faces and all 169 with diagonal contacts. V1 reaches all 232 under both rules. Agreement on location alone does not ensure continuity.
- **Different name.** CTA left M2 gains 103 voxels around (200,194,179). Astra covered all 103 as M3. Ordered face-connected paths from the left carotid reach them in both masks. The solver described the M2/M3 transition as approximate. Left M3 gains 189 other voxels, 116 matched by name.
- **Suspected tracing error.** At CTA (134,274,133) both references mark straight sinus and Astra marks left P3/P4. Direct intersections include 312 straight sinus, 533 right basal vein, 122 left basal vein and 3 vein of Galen voxels. These conflicts are stronger evidence than blank background. Their clinical correctness remains unadjudicated.
- **Missed extent.** The largest 26-connected MRA omission more than 1 mm from every predicted artery comprises 287 left M3 voxels around (424,370,139). A shorter predicted branch is visible in the matched view. The CTA right vertebral gap at (96,223,0) persists. Its 5.50 mm endpoint separation is measured between voxel centers at the field edge.
- **Unresolved identity.** Astra covered all 381 voxels on the MRA posterior review track as right posterior cerebral segments. The parent remains uncertain. On the anterior CTA track Astra covered 146/148 with right A1/A2. Its submitted report explicitly questioned the takeoff. Keep both tracks outside the reference.

## How far apart are the masks?

Of the v1 voxels left blank by Astra, 22,563 CTA and 67,752 MRA voxels are within 1 mm of the same predicted class. Only 2,369 and 2,541 respectively lie beyond 1 mm from every predicted artery. This distinguishes near-boundary disagreement from isolated omissions without proving their causes. V1 retains 5 and 3 components against Astra’s 30 and 16 with diagonal neighbors. The right M1 sensitivity shows why the neighborhood matters.

The private workspace holds class tables, two fit sensitivity checks, paths and replay. Frozen seal SHA-256 `0011926db7ceb9092907c2c0fb505f15d1a5747796c8bbc7ea05d3969ac62243`. V1 manifest SHA-256 `de93470ea114f668c51ff3691430ea6d1bf8a5db256530331e218586bfc206ef`. A source-blinded review sampling both maps’ exclusive regions, with consistent boundary and parent rules, would be needed to estimate the overall split.
