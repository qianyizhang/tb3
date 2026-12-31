# TopCoW 012 · Which collateral routes remain?

**The anterior crossing is supported on both scans. Basilar access is plausible, but the two apparent tracks near the basilar tip need independent review.** The ACA strand changes no modeled route with the attachment observed here.

This diagnostic comparison uses [Yang et al., TopCoW 2024](https://zenodo.org/records/15692630), training case 012. The user selected the Circle of Willis first. These provisional judgments are an assistant review of one case. No model trial, expert adjudication or change to the [earlier result](../../../docs/research-rounds/BR-026-results.md) is implied.

## Counterfactual

Remove left cervical internal carotid artery (ICA) inflow, preserving the distal ICA and left posterior communicating artery (Pcom) origin. Use undirected edges with the right ICA and basilar artery as sources. Endpoints are proximal left middle cerebral artery (M1) and postcommunicating anterior cerebral artery (A2). Distal collaterals and external carotid pathways are outside scope.

| Change from the provisional graph | Right ICA can reach | Basilar can reach |
| --- | --- | --- |
| Acom and left A1 present, at least one true posterior link | M1 and A2 | M1 and A2 |
| Neither posterior candidate connects | M1 and A2 | Neither |
| Remove anterior communicating artery (Acom) | Neither | M1 and A2 |
| Remove left A1 | A2 only | M1 only |
| Add or omit the ACA strand as a side branch | Unchanged | Unchanged |

The right ICA reaches the Acom through right A1. Crossing left A1 toward the left ICA terminus would then reach M1. The basilar route requires a true link to the left posterior cerebral artery–Pcom junction and continuity through the left Pcom to distal ICA. It needs left A1 to reach A2. Removing Acom or A1 is a stress test of a supported edge.

Checked all 32 combinations of Acom, upper candidate, lower candidate, left A1 and strand against these reachability rules. The candidates represent alternative explanations for **one** connection. Counting either requires both ends to join. No graph test establishes direction, reserve, tissue supply or tolerance of occlusion. [Flow-sensitive imaging](https://pmc.ncbi.nlm.nih.gov/articles/PMC8118955/) addresses a different question.

## What differs on the two scans?

The training labels agree on the named edges. Visibility differs. No definite present-versus-absent contradiction emerged. The following values are the minimum signal on the brightest continuous path within each search corridor, expressed as a fraction of that scan's left Pcom contrast. This exploratory index has no clinical cutoff.

| Segment | CTA | MRA | Provisional reading |
| --- | ---: | ---: | --- |
| Acom | 62% | 34% | Crossing supported in both |
| Left A1 | 78% | 70% | Strong on both |
| Left Pcom | 91% | 80% | Strong on both |
| Upper posterior candidate | 43% | 18% | Less conspicuous on MRA |
| Lower posterior candidate | 58% | 29% | Traceable signal, junction identity uncertain |
| Right Pcom search | 9% | 5% | No convincing bridge, excluded without asserting absence |

Inspect the coronal slabs at CTA j 156–170 and MRA j 239–261, then separate the tracks on sagittal slices. In the upper search, widening the radius from 1.65 to 3.5 mm raised the MRA minimum from 162 to 214 by taking a lower path. A separately centered lower search reached 223. Both candidate traces stay inside reference labels 1, 3 and 9 in both scans. Neither the label union nor the derived graph can distinguish a genuine junction from partial volume or an adjacent branch. Median bidirectional nearest-point distances after the [16-point fit](../../../docs/evidence/br030-adjudication.json) were 0.53 mm upper and 0.42 mm lower. Their proximity is descriptive given the fitted landmark median residual of 0.71 mm.

### The earlier ACA dispute

BR-026 V02 supplied an unchanged proposed mask and MRA. Its frozen preservation failure remains. The [244 added voxels](../../../docs/evidence/br026-discrepancy-review.json) touch 167 reference voxels under 26-neighbor contact, all left ACA. Inspect MRA i 230–238 and CTA i 135–141. A curved MRA signal is visible beside the ACA. CTA has a weaker nearby ridge.

For each MRA k 104–109 take the brightest added voxel. Trilinear CTA samples at the rigid fit span 43–60. Searching 81 common integer translations within 1.23 mm to maximize the minimum sample gives 82–109 at (+1, −1, −1) CTA voxels, a 0.86 mm displacement. This post-hoc search can favor nearby structures. Even the rounded projection of the whole addition touches three right ACA reference voxels in CTA as well as left ACA, illustrating why a projected contact cannot establish a bridge. A small real branch, scope difference and false attachment remain open. No demonstrated second named endpoint warrants an extra route.

## Reproduction and review

- [Original evidence inventory](evidence/topcow012-collaterals.json) and [native image hashes, anchors and results](evidence/topcow012-native.json). Native zero-based i, j, k. CTA spacing 0.498 × 0.498 × 0.500 mm and MRA 0.297 × 0.297 × 0.600 mm.
- Unblinded search guided by native images and reference contacts. Solve each volume separately without constraining paths to labels. Sample 100 equally spaced points per anchor segment. Admit voxel centers within 2.25 mm of this set, 1.65 mm for either posterior candidate and 3.5 mm for the right Pcom search. Raise the rounded intensity threshold until the anchors disconnect. Compare 6 and 26 neighbors. Table uses 26. Select a short path at the last connected threshold with voxel cost (box maximum / signal)² + 0.15 × distance², distance in mm, using geometric lattice step costs.
- Subtract median background in half-open native boxes CTA [121:131,151:158,105:116] or MRA [211:228,229:243,92:102]. Divide by the rounded median left Pcom path signal minus this background. CTA uses approximately (signal − 9) / (373 − 9), MRA (signal − 64) / (612 − 64). These are within-scan comparisons. Different acquisition planes, resolution, contrast and chosen corridors limit direct comparison.
- Local review bundle at `.artifacts/cow012/index.html` includes signal and reference surfaces, native slices and route switches. Static views are `overview.png`, `posterior.png` and `dispute.png` in that directory. Media stay local. Colors indicate nearest route, not measured flow.
- Have independent neuroradiology readers trace both posterior candidates through both junctions and the ACA strand to its endpoints before revealing masks or the fit. Record visible lumen, adjacency, uncertain identity and [annotation scope](https://pmc.ncbi.nlm.nih.gov/articles/PMC13496301/) separately. Reopen the graph only with evidence of a different connection.
