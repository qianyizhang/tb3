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

### Provisional mask review v1

The [user](codex://threads/01a2c797-ef7b-7c91-986f-bdcc66bd3341) requested a polished
working reference and a search for jointly missed or misleading labels. This
assistant review used the published [atlas](../findings/topcow012-atlas.md) and
paired images. It predates inspection of blind predictions. Keep the release as
a separate evaluation target and report this pair-specific sensitivity analysis
separately. No independent clinical adjudication or change to an earlier score.

| Target and published class | Added voxels | Median signal inside / adjacent background | Lower / higher cutoff counts |
| --- | ---: | ---: | ---: |
| CTA left M2 (19) | 103 | 111 / 66 | 120 / 86 |
| CTA left M3 (20) | 189 | 119 / 65 | 220 / 103 |
| MRA right M1 (5) | 232 | 125 / 92 | 265 / 196 |

These are same-class extensions in the release taxonomy. Signal is in each
scan's own units. Native 6- and 26-connected component counts and Euler numbers
stayed unchanged for the three edited classes. All published foreground and
the [basilar discrepancy](../findings/topcow012-discovery.md) are intact.
The counts depend on the chosen corridors and thresholds. They do not establish
complete branches, branch identity or a detection rate.

**Held for review.** MRA left M1 loses most of its connected extension at
115 instead of 112 (18 versus 335 voxels). Two other thin tracks have signal
in both images outside both annotations. The posterior track approaches
different named segments depending on scan and adjacency. The anterior
midline track has uncertain side of origin. Neither has a reliable parent.
Keep those masks separate. CTA left SCA, right AICA and left AChA lack
convincing continuous support for wholesale transfer. The original ACA
dispute remains open. No clear deletion emerged from the sampled weak
centerlines. Signal alone cannot verify vessel type or rule out a false link.

**Replay.** From the repository root, use the [rig](../methods/topcow012/README.md#paired-arterial-rig)
geometry and [script](../methods/topcow012/refine.py) with the same imaging environment
and a fresh output path.

```sh
.venv-br030/bin/python groups/tubular-anatomy/methods/topcow012/refine.py \
  .artifacts/topcow012-viewer/geometry.json .artifacts/cow-refine-v1/reference
```

The mask review and static comparison are local in `.artifacts/cow-refine-v1/`.
The manifest SHA-256 is `de93470ea114f668c51ff3691430ea6d1bf8a5db256530331e218586bfc206ef`.
For the named extensions, use selected opposite-scan guide sections to delimit
a 1.15 mm search. Keep the largest face-connected native component extending
the class into background at CTA 95 or MRA 112. Check ±5 or ±3 respectively.
The adjacent shell uses unlabeled 26-neighbors. A separate search for bright
unlabeled components identified the two review tracks. Inspect native planes,
branch origins and competing venous assignments with an independent reader
before promoting any disputed segment or using this as a definitive key.

### Connectivity audit of the v1 additions

The three extensions reach the same-side internal carotid at native k = 0
using only shared voxel faces. The ordered TB56 chains are 36 → 6 → 7 → 19
(103/103 CTA left M2 voxels), the same chain followed by 20 (189/189 CTA
left M3), and 35 → 4 → 5 (232/232 MRA right M1). The opposite-scan guide
lands inside the edited class at only 28/52, 58/91 and 32/51 stations
respectively under the 16-point fit. Gaps in the viewer strip can reflect
guide position. Isolate also hides parent classes.

The whole maps remain incomplete. Even allowing diagonal steps across
classes 1–36, four components cannot reach an imaged carotid or vertebral
root at k = 0. CTA has both ophthalmic labels (855 right, 760 left) and
22 right M2 voxels. MRA has 21 left M3 voxels. The unreachable voxel sets
match the release under both 6- and 26-neighbor rules. Neither unnamed
review track has face contact with the arterial mask. The held MRA left M1
does connect but remains threshold-sensitive. Inspect the native origins
and competing labels before filling gaps or assigning a cause. The proof
paths and paired strip comparison are in `.artifacts/cow-refine-v1/roots/`.
No masks, clinical labels or scores changed in this audit.

### Provisional GT v2 attachment review

The [user](codex://threads/01a2c797-ef7b-7c91-986f-bdcc66bd3341) requested a native
review of every disconnected component and both unassigned tracks. This assistant
revision leaves all v1 foreground intact. Open `.artifacts/cow-refine-v2/index.html`
and compare the same position across Published, v1 and v2. Use **Trace to root**
to inspect a face-connected path to an imaged inflow. The private reference and
checks are under `.artifacts/cow-refine-v2/`. Keep v1 and frozen scores separate.
This review followed exposure to the [Astra audit](../findings/cow-scratch-v1-reference-audit.md).
Predictions were not used to grow the masks. V2 is unsuitable as an independent
test of that read.

| Native grid | Added voxels | Unreachable voxels, 6 neighbors | Unreachable voxels, 26 neighbors |
| --- | ---: | ---: | ---: |
| CTA | 675 | 1,883 → 0 | 1,637 → 0 |
| MRA | 821 | 222 → 0 | 21 → 0 |

Roots are labeled internal carotid or vertebral voxels at k = 0. The CTA retains
two rooted components separated by the [basilar signal gap](../findings/topcow012-discovery.md).
MRA has one. Connectivity verifies paths in these masks only. It cannot establish
actual flow, a diagnosis, complete distal coverage or correct anatomical naming.

- Both CTA ophthalmic gaps follow native signal near bone. Under the 16-point fit,
  104/107 right and 78/80 left additions also land in the matching MRA label.
  The remaining five reviewed center voxels have paired signal. The small CTA
  right M2 and MRA left M3 repairs add 4 and 22 voxels. CTA M2 is low contrast.
- The posterior track favors the right PCA over the right SCA. The anterior track
  favors right A3 over left A3. For each proposed parent raise the minimum intensity
  on unlabeled gap voxels until all face paths disappear in the review box.
  The highest connected thresholds for PCA versus SCA are 261 versus 119 on CTA
  and 310 versus 132 on MRA. Right versus left A3 gives 117 versus 70 on CTA
  and 221 versus 127 on MRA. These post-hoc contrasts depend on the seed masks
  and box. Keep the branches as separate local IDs 57 and 58. Two ambiguous CTA
  proposal voxels next to SCA remain excluded to avoid a diagonal shortcut.
- Twenty-two diagonal contacts within a class gain 28 voxels. One additional
  MRA left vertebral voxel at (310,343,2) joins two parts that both reached
  the field edge. Its signal is 146 between 153 and 148. Treat this single-voxel
  link as especially uncertain. The v1 left M1 proposal remains outside the key.

Reopen disputed attachments for source-blinded reader tracing, especially at
the skull base, paired branch origins, low-contrast fragments and vertebral edge.
The [recipe](../methods/topcow012/README.md#replay-the-v2-attachment-review)
records the exact decisions and output identity. No clinical adjudication.

### Arterial identity versus venous contact

The v2 test compared arterial parents and preserved published foreground.
It did not determine vessel type independently. The [TB56 protocol](https://topbrain2026.grand-challenge.org/tb56-seg-track/)
provides venous and sinus classes 37–48 on CTA only. Case 012 has all 12 in
one 154,050-voxel face-connected component, with nine additional voxels.
None of 967 cumulative CTA additions touches a labeled vein even diagonally.
Blank-only edits preclude direct overlap. Missing venous labels remain possible.

With 16 landmarks, none of 1,053 cumulative MRA additions projects onto a
CTA venous label. With ten anterior landmarks, 25 of 421 samples on branch
57 hit the right basal vein. That fit also loses all 1,791 matching samples
among 2,681 nearby published right PCA P1/P2 voxels. In the original CTA
box the seed reaches right PCA at threshold 261 versus 78 for right basal
vein. Favor an arterial attachment provisionally. Reopen with independent
tracing of both arterial origins and possible drainage routes. No change
to masks or scores. The native comparison and undirected contact counts
are in `.artifacts/cow-refine-v2/venous-audit/`.

### GT v3 dual network review

The [user](codex://threads/01a2c797-ef7b-7c91-986f-bdcc66bd3341) requested
paired artery and vein navigation and reconsideration of the additions. Open
`.artifacts/cow-refine-v3/index.html`. The [builder](../methods/topcow012/networks.py)
creates disjoint, undirected networks from native components. See the
[replay notes](../methods/topcow012/README.md#gt-v3-networks). The changes concern
vessel identity, admissible contacts and visibility. Original v2 foreground
and earlier evaluations are preserved.

**Identity.** The assistant rechecked 967 CTA and 1,053 MRA voxels in 34 edits.
No finding warranted a change from artery to vein. Across the full posterior
candidate and a 15 mm margin, CTA background above 130 connects the seed
only to right PCA. At 110 right SCA also becomes reachable. At 80 the basal
vein is reachable too. For the anterior candidate at 110 only right A3 is
reachable. This checks labeled competitors with fixed seeds and face paths.
The lack of comprehensive cortical vein labels limits exclusion. Keep local
IDs 57 and 58 as probable arterial branches. Preserve the 25 alternate-fit
conflicts on 57 for review. The held left M1 proposal is probably arterial
but its unstable extent remains excluded. Keep the single-voxel left
vertebral link flagged. Independent vessel tracing could change these calls.

**Separate networks.** Exclude all 144 shared artery–vein voxel faces
and the 56 faces between the internal cerebral veins as graph edges. Do not
collapse two disjoint basilar pieces into a single node. All 12 CTA venous
classes have paths to the confluence. Nine peripheral voxels in seven small
pieces connect only diagonally and stay marked outside the face-connected
core. The routes show mask connectivity only, without measured flow.
The [venous anatomy review](https://pmc.ncbi.nlm.nih.gov/articles/PMC8446242/)
informs the route choices. The [TB56 release](https://topbrain2026.grand-challenge.org/tb56-seg-track/)
defines the class scope. No supplied MRA venous labels exist. CTA-guided
MRA candidates cover parts of the straight and bilateral sigmoid sinuses
and are outside the reference. No clinical adjudication or new trial here.

### Small vein review

The [user](codex://threads/01a2c797-ef7b-7c91-986f-bdcc66bd3341) requested
smaller veins traced back to the main network using both scans. The assistant
retained 15 proposals covering 8,923 previously blank CTA voxels for private
review. Open `.artifacts/cow-refine-v4/index.html` or the sibling
`evidence.html`. See the [replay method](../methods/topcow012/README.md#small-vein-review).
The v3 reference, MRA masks, studies and scores remain unchanged.

Discovery followed face-sharing paths from CTA vein labels through bright
background, penalizing low signal. Screens used smoothed CTA cutoffs of 70,
83 and 105 with bone and nearby labeled arteries excluded. Review used two
perpendicular curved views, native CTA junctions, MRA signal, coverage and
artery proximity under registration. A competing-path test relaxed the artery
exclusion in a box extending 26 CTA voxels around each trace. It checked
whether a continuous bright path to a labeled artery persisted as the
threshold rose. Three long posterior routes favored an artery distally.
Other paths had weak separation from the skull or insufficient contrast.
Do not extend through these crossings based on brightness.

The selected tracks reach the v3 confluence via seven published parent
classes. Eleven paths have complete MRA coverage, one partial and three none
under the primary fit. Coverage alone provides no venous confirmation. V60
and V61 form a bilateral pair at the internal cerebral veins. Their locations
are consistent with [deep tributaries](https://pmc.ncbi.nlm.nih.gov/articles/PMC7028541/).
Keep descriptive names pending independent tracing. V71, V72, V74 and V76
have incomplete paired evidence. Small arteries may be absent from both
label sets. Reopen with venographic imaging or independent vessel review
before promoting any track to a scoring key.

### Arterial review v5

The [user](codex://threads/01a2c797-ef7b-7c91-986f-bdcc66bd3341) supplied
Agy's v3 review. Independent checks on the source volumes reproduced 967
CTA and 1,053 MRA additions with no published overwrites. V4 was the
exploratory small-vein layer. Open `.artifacts/cow-refine-v5/index.html`
for the assistant's provisional revision and [replay](../methods/topcow012/README.md#arterial-review-v5).
Historical masks, scores and studies remain unchanged.

- **Distal coverage.** V3 connectivity did not detect the left posterior
  cerebral artery cutoff at CTA k 135. Of 446 unique mapped upper MRA
  samples, 330 now have the matching CTA label. The remaining 116 have
  CTA signal at most 80.1 HU. The new class 22 region has 794 voxels
  including local CTA support around those samples. The lateral limb
  is threshold sensitive. At 85 HU part of the extension loses its
  attachment. The 81 HU floor needs independent review.
- **Left middle cerebral branches.** The bright distant M3 and M2 counts
  of 190 and 84 are distributed across sites. Two M3 extensions add
  203 and 72 voxels. One M2 extension adds 81. These cover 113 and 26
  of those distant bright samples respectively. Defer ambiguous margins
  and the competing M2/M3 boundary. The reported centroids are aggregate
  locations. All four new components share faces only with their own
  arterial class among existing labels. The basilar gap is preserved.
- **Weak links.** Remove the MRA left vertebral voxel (310,343,2).
  Both residual components reach the field boundary. Keep 28 diagonal
  repairs and the 22-voxel MRA left M3 join marked for connectivity
  review and excluded from width estimates. Low margin alone is
  insufficient to remove every step. Several have paired label support.
- **Dense material.** The right internal carotid has 65 class 4 and 22
  class 35 voxels above 600 HU. Two additional class 47 sinus voxels
  also pass this screen. Preserve all original labels and flag these
  voxels for measurement exclusion. A single cutoff cannot resolve
  calcium, bone and partial volume. Reopen with independent source
  review or matched noncontrast imaging before assigning tissue identity.
