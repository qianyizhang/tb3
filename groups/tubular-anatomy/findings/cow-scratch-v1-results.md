# Which arteries did the blinded reader reconstruct?

**The reconstructed trees were more fragmented than the published maps.** With diagonal contacts allowed, Astra returned 30 components against 5 on CTA and 16 against 3 on MRA. Yet every annotated class had some same-name overlap, including the small communicating vessels. A class hit says little about branch completeness.

One private [diagnostic read](../experiments/cow-scratch-v1/protocol.md) of the same unordered training pair used for the [narrative study](cow-pair-v1-results.md). Its new output contract precludes a performance comparison with those reports. The reader saw full native images, modality and grid information plus the generic lookup. No supplied registration, masks, case identifiers from the release, grades, prior results or pretrained vessel tools. The reviewer knew the case. No provisional mask edits entered this analysis.

## Native overlap

The [original execution](../experiments/cow-scratch-v1/evaluations/observation-14d9f17681abd4301852a30c.json) passed a report-delivery check. The following are separate saved-output measurements against the [original December TB56 maps](topcow012-atlas.md), IDs 1–36. The two submitted uint8 files match the exact native shapes and affines. All 72 reported class counts and all 66 nonempty example coordinates agree with the files.

| Measure | CTA | MRA |
| --- | ---: | ---: |
| Original / submitted voxels | 111,251 / 105,095 | 278,811 / 224,366 |
| Shared / same name | 85,246 / 79,869 | 204,707 / 191,625 |
| Original volume covered / submitted inside original | 76.6% / 81.1% | 73.4% / 91.2% |
| Vessel Dice / same-ID Dice | 0.788 / 0.738 | 0.814 / 0.762 |
| Same name among shared voxels | 93.7% | 93.6% |
| Mean class Dice over reference-present IDs | 0.662 (29) | 0.675 (32) |
| Submitted / original components, face contacts only | 88 / 15 | 33 / 15 |
| Largest submitted share with diagonal contacts | 86.3% | 96.7% |

Dice uses twice the shared count over the sum of both volumes. Same-ID Dice requires matching names. Wrong names account for 5,377 and 13,082 shared voxels respectively. A supplementary 1 mm voxel-center tolerance, ignoring names, places 97.9% and 99.1% of original voxels near a prediction. In the reverse direction those shares fall to 86.4% and 93.8%. Nearby voxels can belong to another branch. Neither test establishes caliber, identity or a usable route.

## Where the differences matter

Open the private file `.local/cow-scratch-v1/report.html`. The original mask is filled cyan, the submission filled amber, on separate copies of the same native axial crop. The viewer includes all class rows, a full-slice locator and available adjacent slices. Coordinates are zero-based NIfTI i, j, k.

- **Basilar artery.** Both maps split the CTA label into two and keep one MRA component with 26 neighbors. CTA lacks label 1 at k 85–102 in the submission versus 87–100 originally. MRA (234,257,83) has intensity 785 and maps to CTA (136.44,166.65,95.02). The rounded CTA voxel measures 39 with a local 5 × 5 × 5 maximum of 65. Intensities are scan-specific. With face contacts alone the submitted basilar masks have 11 and 2 components against 2 and 1. The apparent continuity depends on the convention.
- **Right vertebral artery.** CTA Dice reaches 0.856, yet two 26-connected pieces stop 5.50 mm apart at (91,223,0) and (102,222,0). The original joins them near the edge, including (96,223,0). The gap is real in the saved prediction. Anatomy outside the field is unknown.
- **Names and extent.** On MRA, 2,972 original left M2 voxels and 2,604 right M2 voxels received the corresponding M3 name. Inspect left (345,313,152) under both IDs 19 and 20. The reader described approximate opercular turns. Right P3/P4 has MRA Dice 0.281, with 841 shared voxels from 934 original and 5,052 submitted. Differing branch limits and inclusion of other structures remain possible.
- **Unresolved positives.** Astra included CTA IDs 26, 27, 31 and 32 and MRA ID 31 without the corresponding reference classes. At CTA (165,182,91) it proposed a tentative left superior cerebellar segment. Original background cannot adjudicate all 188 submitted voxels. Both maps omit IDs 8, 15 and 16 in each scan. No clinical absence follows.

## Alignment and trace

The rigid MR-to-CT RAS transform has median residual 0.814 mm, RMS 0.863 mm and maximum 1.424 mm over 16 withheld [graph pairs](../../../docs/evidence/br030-adjudication.json). Fitting those same nodes gives 0.764 mm RMS. The published graph derives from labels and samples central vessels. These results cannot establish peripheral accuracy, acquisition order, clinical diagnosis or flow.

In attempt `attempt-b220d73935b349bd`, local `agent/codex.txt` line 40 initializes the registration near the basilar tip, and line 1548 runs output validation. The saved report describes local thresholds, traced paths and soft cross-scan support near skull-base bone. The maps are joint estimates. The trace returned 195 images (190 distinct byte hashes). A keyword screen of 278 tool calls flagged the local package inventory at line 11. No outside retrieval was observed. This screen cannot prove absence of prior exposure to a public training case.

## Receipt

One GPT-6.3 Astra high turn took 2,923.485 agent seconds and 2,940.029 launcher seconds. No replacement or new synthetic read. Counts reconciled across 279 calls and Harbor, with 448,865 uncached input, 38,365,016 cached input, zero writes and 78,436 output tokens. The earlier study’s fixed rate assumptions give **$22.07 API equivalent**. Actual charges are unknown.

The [evidence manifest](evidence/cow-scratch-v1-results.json) binds the run. Private workspace `.local/cow-scratch-v1/` holds originals, checks, metrics, paired viewer and unmodified answers. Seal SHA-256 `0011926db7ceb9092907c2c0fb505f15d1a5747796c8bbc7ea05d3969ac62243`. Metrics SHA-256 `545d90aac24ecbe708fce06ba9b8777430e0ebf02397b55e2525da76a4434913`. One selected pair, incomplete annotation and no independent clinical adjudication limit interpretation.
