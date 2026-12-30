+++
schema_version = 2
kind = "idea"
id = "topcow012-paired-reconciliation"
group_id = "tubular-anatomy"
title = "Reconcile two vascular maps without erasing a discrepancy"
idea_state = "exploring"
next_action = "Calibrate correspondence on withheld pairs before treating any pass criterion as evidence of paired reasoning. The unordered case 012 pilot is complete. No further trial queued."
source = "https://zenodo.org/records/25041249"
+++

# Reconcile two vascular maps without erasing a discrepancy

Can a solver align CTA and MRA, keep incompatible source evidence separate and identify the structural consequences of the differences?


## Proposed clinical question

After simulated loss of left cervical ICA inflow, which **additional** edge loss would make the two image-derived graphs disagree about remaining structural access to left M1 and A2? Require the native evidence for the critical difference. Do not infer actual perfusion. The user asked for design options and objective verification. These are assistant proposals.

## Prior findings

Use the [reference atlas](../findings/topcow012-atlas.md), [contrast audit](../findings/topcow012-interval.md), [unanchored extraction](../findings/topcow012-discovery.md) and [first route study](../findings/topcow012-collaterals.md). The original [repair idea](idea-vessel-connectivity-repair.md) stays parked. The public training pair and the [published MRA example](https://topbrain2026.grand-challenge.org/stenosis-det-track/) make 012 suitable for calibration only.

### Four paired outputs and verifier checks

1. **Safe transfer of an arterial map.** Require two native segmentations, a transform, a disagreement region in each direction, matched sections and explicit accept/reject decisions on candidate transfers within joint coverage. Score overlap separately on transferable and disputed regions, physical surface errors, held-out landmarks and trunk continuity. Copying MRA basilar voxels into CTA background on k 87–100 under the [16-point fit](../../../docs/evidence/br030-adjudication.json) adds 868 voxels, changing two components to one at 99.84% whole-foreground Dice. Removing the MRA segment at k 76–87 changes one to two at 99.66%. These are simulated errors. Require preservation of both native states and a correct relation. Compare 6- and 26-neighbor results.
2. **Vertebrobasilar site reconciliation.** Match published sites within scan, vessel and grade with one-to-one physical-distance assignment. Report per-scan precision, recall and F1 at exploratory 1/2/3 mm. Independently recompute all cross-exam distances under specified fits and score the reported changes in ranking and proximity. The severe left vertebral sites are 29.21 mm apart with 16 landmarks and 29.15 mm with ten anterior landmarks. The MRA severe point lies 3.09 versus 15.80 mm from the CTA k 0 occlusion marker under those fits. Treat anatomical correspondence at the boundary as unresolved. Incorrectly transferring the severe CTA point to MRA gets pooled F1 0.833 and zero MRA matches. Omitting MRA entirely still gets 0.909 pooled F1.
3. **Fenestrated left P1 correspondence.** Extract all simple left PCA graph paths from BA boundaries to the Pcom bifurcation. Require distinct geometry and correct shared subpaths, with unordered one-to-one matching. For each path sample 101 ordered points uniformly in arc length and average Euclidean distance after fitting. The optimum over six pairings costs 0.768 mm, the upper-path swap 1.158 mm. The optimum survives 16 leave-one-out fits, but the anterior-only fit narrows the margin to 0.070 mm. Score geometric cost and topology separately. Do not demand exact clinical identity of the two upper limbs.
4. **Differential collateral vulnerability.** Keep right A1, left distal ICA, M1 and A2 open. Exclude right Pcom and distal rescue. Use the labeled basilar interruption on CTA and continuity on MRA. Enumerate the 16 subsets of Acom, left A1, left Pcom and effective left P1 connection. Check three starts (right ICA, basilar tip and lower trunk) and two targets per scan. Validate ordered paths or a reachable set containing the start and excluding the target with no edge leaving the set. Copying CTA answers scores 186/192 but misses all six differing comparisons. For access from either right ICA or lower trunk, loss of Acom alone separates both targets. Loss of left A1 alone separates M1 only. The basilar tip is a diagnostic waypoint, never a third inflow.

Local worked examples and replay instructions are in `.artifacts/topcow012-design/index.html` and `README.md`. The post-hoc probes exercise selected failures. No submission verifier, clinical threshold or model outcome is claimed.

## Reopen when

Use unexposed pairs with different reference patterns, randomized native positions and blinded IDs. Compare paired reads against CTA-only, MRA-only and independent single-scan reads plus deterministic fusion with equal budgets. Include control pairs in which the relationship holds and pairs in which it changes. Require the solver's joint answers to respond when only one input changes. Use synthetic edits as verifier controls only. Set tolerances using held-out variation and reader agreement before qualification. Keep treatment, scan order, lesion identity and flow outside the hard key.


## Unordered pilot

The [user](codex://threads/01a2c6b2-dbb3-7a41-a2b9-c54c530d9994) approved
two independent reads and one paired read of 012, one synthetic check and
no replacements. [Results](../findings/cow-pair-v1-results.md) preserve
the source-specific structural routes in both conditions. The paired reader
added causal alternatives but omitted the focal neck measurements. This
reporting pilot leaves the proposed segmentation and verifier tasks open.
The held-out controls above remain necessary before a general claim.

### Does comparison displace local characterization?

The [trace audit](../findings/cow-pair-v1-results.md#trace-audit-of-the-proposed-trade-off)
found numeric samples near all four solo neck measurements before the joint
draft. Keep sampling, explicit recognition, measurement and inclusion in
the report separate. As a future control, compare free joint reading with
a joint read that locks per-scan observations before comparison, alongside
pooled solos. Match total budgets, preselect disputed and ordinary sites
on unseen pairs and assess linkage and local coverage separately. This is
an assistant proposal. No new reads are authorized.

### Explore the pair from a 3D vessel map

The [user requested an interactive prototype](codex://threads/01a2bc66-8b0e-7071-ba61-5db5b83f773b).
The [local rig and replay](../methods/topcow012/README.md#paired-arterial-rig)
use the first 36 TB56 class IDs as a shared index. Each scan keeps its own surfaces,
components and guide choices. On the MRA basilar guide, inspect the two native
signals through CTA k 87–100 without adding a CTA edge. The two rigid fits move
the opening MRA point by 4.42 mm. Try the left vertebral boundary marker before
assuming a cross-scan match. Right Pcom has no guide in either mask.

This assistant prototype provides navigation for one annotated pair. A general
variant graph, validated local correspondences and calibrated uncertainty remain
open. The viewer supplies no new adjudication or model result.
