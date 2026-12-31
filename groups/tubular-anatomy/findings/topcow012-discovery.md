# TopCoW 012 · Posterior branches without forced endpoints

**The earlier CTA trace started above a segment where the basilar trunk loses visible signal.** Starting from the lower trunk, the native-image graphs reach the left posterior communicating artery (Pcom) in 0/12 CTA settings and 8/12 MRA settings. The [initial comparison](topcow012-collaterals.md) tested local connections from a distal source. Its CTA basilar anchors ran from k 105 to 109. They could not test the gap at k 87–100.

This is a post-hoc, single-pair diagnostic audit. The analyst had seen the images, labels and previous paths. Separate image-only extractions were frozen before opening reference inputs for this comparison. They used a broad manually placed crop, no vessel seeds, no endpoint pairs and no gap repair. The counts measure sensitivity to six thresholds and two grids on the same data. They are neither independent observations nor probabilities.

**Reference update.** The [later reference inventory](topcow012-atlas.md) found matching left P1 fenestration flags in both companion graphs. The image-only stability counts below are unchanged.

## What changes the graph?

Keep the left cervical ICA occluded, the distal left ICA and left Pcom open, both A1 segments and Acom present, and the right Pcom outside the graph. The targets are left M1 and A2. Count either upper branch as the upper alternative only if both junctions are real.

| Assumed anatomy | Right ICA | Basilar tip | Lower basilar trunk |
| --- | --- | --- | --- |
| At least one junction track connects and the trunk connects | Both | Both | Both |
| A junction track connects but the trunk is interrupted | Both | Both | Neither |
| No junction track connects | Both | Neither | Neither |

These are structural paths in an undirected graph. The tip can be used as a local starting node even when access from below is unsupported. With Acom removed the right ICA reaches neither target. With left A1 removed but Acom present, the right ICA reaches only A2 and a connected posterior route reaches only M1. All 32 combinations of trunk, upper, lower, Acom and left A1 were checked. The original ACA strand adds no demonstrated second endpoint. No inference about actual flow, reserve, timing or clinical outcome follows.

## What the scans show

- **Trunk.** No 6-connected bright component spanned CTA k 82–106 at any of six thresholds. All six MRA thresholds spanned k 72–90. This check uses the native voxels before thinning. The first test requiring a skeleton end within two slices of the crop edge missed eight MRA settings due to endpoint shortening. The interior test found 12/12 MRA and 0/12 CTA. Both definitions are retained.
- **Alignment challenge.** In all 14 CTA planes k 87–100, even the maximum in a 17 × 17 voxel window around the mapped MRA trunk was at most 65, below the lowest CTA threshold of 100. That window extends about 4 mm each way, wider than the prior fit's 1.36 mm maximum landmark residual. The fitted residual is not a bound on local error. The 7 mm span is a signal observation, not a measured lesion length. Neither the cause of this discrepancy nor anatomical occlusion is established.
- **Junction.** At CTA i 145 and MRA i 249 there are two upper peaks and one lower peak. The additional upper limb often merges or ends freely. At CTA 175 and MRA 185 the upper crossing reaches the Pcom side but ends short on the basilar side in both native skeletons. At CTA 200 and MRA 205 the lower connection persists without the upper one. At CTA 225 and MRA 225 the lower one also loses the lateral attachment. The nearby inferior MRA branch reaches the basilar side in all 12 settings and the Pcom side in none. Its brightness alone would be misleading.

| Post-freeze test | CTA | MRA | Apparent sagittal width CTA / MRA |
| --- | ---: | ---: | --- |
| Upper crossing reaches both sides | 6/12 | 3/12 | 1.32 / 1.74 mm |
| Second upper crossing reaches both | 5/12 | 2/12 | 1.56 / 1.84 mm |
| Lower crossing reaches both | 10/12 | 8/12 | 1.59 / 1.67 mm |
| Nearby inferior crossing reaches both | No matched crossing | 0/12 | Unmeasured / 1.74 mm |
| Left Pcom region connects ICA and PCA | 12/12 | 12/12 | — |
| Right Pcom region connects ICA and PCA | 0/12 | 0/12 | — |
| Anterior communicating region connects both ACA labels | 12/12 | 12/12 | — |

The lower track is the more reproducible **candidate**. The median fraction of old lower trace points within 1 mm of any new skeleton is 100% CTA and 89% MRA, versus 83% and 68% for the original upper trace. Proximity includes fragments and neighboring vessels. Apparent widths come from one sagittal cut, with obliquity, partial volume and adjacent peaks, and cannot resolve lumen diameter. The data do not establish three independent conduits or which one is P1.

## Evidence and review

[Executable recipe](../methods/topcow012/README.md) · [Per-setting results](evidence/topcow012-discovery.json) · [Original input identities and guided anchors](evidence/topcow012-native.json) · [Earlier inventory](evidence/topcow012-collaterals.json) · [Yang et al., TopCoW training release](https://zenodo.org/records/15692630).

The local paired figures in `.artifacts/topcow012-discovery/` are `shaft.png` (native coronal maxima), `peaks.png` (sagittal sections) and `branches.png` (common oblique projection of the frozen 3D skeletons). Projection overlap can hide gaps. The original viewer retains its distal starting assumption.

Provisional engineering judgment only. Independent readers should first assess the complete basilar trunk on each source study, then trace the lower limb and adjacent branch through both junctions. Acquisition timing and any available intervening clinical history would matter for explaining the disagreement. Preserve the original BR-026 outcome and BR-030 review. No solver trial or adjudication was performed.
