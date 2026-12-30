# What can a blinded paired reader reconstruct from the raw images?

One selected public training pair, one diagnostic read. The [user](codex://threads/01a2c797-ef7b-7c91-986f-bdcc66bd3341) requested a fresh reconstruction, with no assistance from prior results. The host knows the case. The isolated solver receives an opaque ID.

| Condition | Fixed or changed from [cow-pair-v1](../cow-pair-v1/protocol.md) |
| --- | --- |
| Input | Same two full native scans as elm, Yang et al. [TopCoW 2024](https://zenodo.org/records/15692630) training case 012. Description cleared, voxel data and grids unchanged. Only intrinsic grid information and modality accompany them. |
| New task | Two native integer arterial lumen maps, shared generic IDs 1–36 from [TopBrain TB56](https://zenodo.org/records/25041249), B MRA to A CTA rigid world RAS mm matrix, coverage and disagreements with native evidence. Different deliverables and prompt prevent a paired performance contrast with the earlier narrative. |
| Access | Local code and image tools. No retrieval, pretrained models, atlas, supplied registration, hints, crops, reports, masks, graph or patient metadata. No refined references. Private noncommercial study with attribution. Owner permission required for commercial use. No redistribution. |
| Route | Same pinned solver, proxy, restrictions and separate offline verifier as elm. Prior imaging toy attempt-e2ecd2f37c294dc1 and paired attempt-88a4f16c618b46c5 qualify the existing route. Check login and listing before dispatch. One GPT-6.3 Astra high worker, 3600 s agent, zero replacement reads. |
| Delivery | Existing mechanical verifier checks only a regular report of at least 80 stripped characters. Retain any partials and errors. Seal all returned files and bind to task and attempt before opening predictions or decoding references. |

## Locked analysis

Compare each native map separately with the original December TB56 labels, IDs 1–36 only, using the [published inventory](../../findings/evidence/topcow012-atlas.json). Verify bytes, shape, affine and integer range. No alignment of predictions to improve overlap. Missing or invalid maps stay unscored. Report binary and exact-name Dice, annotated volume recovered, predicted volume supported, name agreement within common foreground and per-class counts, Dice and confusion. Keep absent classes visible and omit both-empty Dice. Count 6- and 26-connected components and largest shares per class and overall. Inspect interruption versus bridging of the basilar trunk and other large discrepancies on native images. Test exact, empty, fragmented and misnamed synthetic controls. Compare transformed positions at the 16 withheld [BR-030 graph pairs](../../../../docs/evidence/br030-adjudication.json) in mm with identity and a fitted descriptive baseline. These are graph correspondences with uncertain local identity.

The private workspace is `.local/cow-scratch-v1/`. Keep task, costs or usage, proof, outputs and comparison local. Unlabeled branches, differing extents, semantic boundaries and acquisition can drive disagreement. No clinical truth, flow, interval change, causal effect, generalization or benchmark qualification follows.
