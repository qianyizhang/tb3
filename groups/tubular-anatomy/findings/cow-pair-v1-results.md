# What did reading the two angiograms together add?

**Both conditions preserved the structural distinction between a filled tip
and a continuous supply from below.** The paired reader explicitly compared
possible causes. The two independent reports already supplied the route
decisions. This selected training case cannot establish that joint reading
is necessary or generally better.

The [protocol](../experiments/cow-pair-v1/protocol.md) covers one private
CTA, one MRA and a separate unordered joint report. No source reports,
labels, other answers or clock times reached the readers. See the
[reference atlas](topcow012-atlas.md), [route model](../ideas/topcow012-paired-reconciliation.md)
and [evidence manifest](evidence/cow-pair-v1-results.json). Private originals,
locks, native views, methods and the interactive report are in
`.local/cow-pair-v1/` (open `report.html`). This review used prior case knowledge.

## Five structures in each scan

Both conditions addressed all ten structure–scan cells. Each supported the
anterior and left posterior communicating arteries, left a right posterior
connection unproven, and described a small, uncertain left P1 connection.
Both noted the CTA basilar gap at k 87–100 and preserved MRA trunk signal.
The MRA solo considered a branch origin or tiny aneurysm at (238,250,95).
The paired reader favored branch-related fullness. The branch labels cannot
settle that differential.

After simulated loss of left cervical carotid inflow, both conditions agreed
with the [conditional graph](topcow012-discovery.md) on all eight comparisons
(two sources × two targets × two scans). Right carotid access to left M1
and A2 was possible on both maps. Lower basilar access to both was
unsupported on CTA and conditional on the posterior bridge on MRA. Removing
the anterior communicating artery therefore separates both targets. Removing
left A1 alone separates access to M1. Distal rescue is excluded. Neither
map measures perfusion.

The CTA solo and joint reports used different transition points (11.4–11.9
and 10.1–10.9 mm respectively). Independent replay found the same peak
range of 49–65 across the 14 core planes with both window rules. Joint trace
line 458 sampled the basilar course. Its face-connected thresholds reproduced
at 42 CTA and 762 MRA in separate units. Neither distance measures thrombus.
Interval change and delayed filling remain possible. The
[cohort protocol](https://zenodo.org/records/15084013/files/216-TopBrain_Segmentation_Challenge_for_Whole_Brain_Vessel_Anatomy_2025-03-23T13-15-16.pdf?download=1#page=12)
describes MRA as usually following CTA. No verified order for 012.

## Published markers and trace checks

Count one same-vessel, same-scan triple per [published marker](topcow012-atlas.md),
using native physical distance independently of grade. Six scan-specific
markers do not establish six lesions. At 1, 2 and 3 mm, pooled solo counts
were 2, 2 and 4. Joint counts were 1, 2 and 3. The extra solo proximity at
3 mm is a faint left vertebral segment at (163,212,12), 2.29 mm from the
CTA k 8 occlusion marker. It establishes neither endpoint identity nor an
occlusion call. Without it, both have three close points. Ranges were allowed.

Both conditions suspected basilar occlusion. Neither explicitly graded the
four vertebral markers as published. CTA solo trace lines 193 and 434
showed low native levels. Line 328 sampled the terminal segment. MRA solo
line 337 included a thick slab across the boundary, with width measured
elsewhere at k 22 (line 317). Paired line 444 returned low slabs from both
scans. Its final MR box covers k 6. Views do not establish recognition.

Outside the locked sample, each solo report measured focal widening at
both cervical carotid bends (CTA line 416 and MRA line 351 in the traces).
The paired reader received neck projections at line 286 and described
tortuosity without these focal measurements. The contour and its cause
lack independent adjudication. Treat this as a reporting difference.

## Trace audit of the proposed trade-off

**The paired reader sampled all four neck regions but stopped short of
reporting focal widths.** This retrospective comparison supports a difference
in local characterization. Whether comparison displaced that work is
unresolved. Line numbers below refer to the saved session JSONL for each
reader. The private companion is `.local/cow-pair-v1/audit/index.html`.

| Observable action | CTA solo | MRA solo | Paired |
| --- | --- | --- | --- |
| Full-field, single-plane axial survey | 311 planes, lines 49–89 | 174 planes, lines 45–84 | 12 CTA and 8 MRA planes, lines 183 and 428 |
| Neck follow-up | Bilateral axial, sagittal and surface views, 399, 409, 511 | Bilateral axial, oblique and rotating views, 144, 160, 359, 368 | Projections, 286. Right-sided series k 0–19, 295. Low slabs, 183 and 327 |
| Width at each carotid bend | Right 7.5, left 6.9 mm, 416 | Right and left 7.4 mm, 351 | No comparable widths in draft or final |

The survey count excludes cropped views and projections. Paired lines 31
and 84 covered both full volumes in 16- and 15-plane slabs. A returned
montage cannot establish how many slices the reader interpreted. One
repeated image at paired line 255 matched line 228 byte for byte. The
requested rendering subsequently arrived at 263. Keep all 90 returns.

Paired lines 235 and 554–557 used connected regions above a signal
threshold in four neck boxes. Replaying all 44 sampled planes reproduced
the 82 returned components. Choosing the nearest intensity-weighted center
to each solo measurement **afterward** gave distances of 0.54 and 0.78 mm
on CTA, 1.38 and 0.17 mm on MRA (right, left). No registration is needed
within a scan. These are ordinary vessel samples. Their pixel counts are
sensitive to obliquity and threshold. They do not establish recognition or
diagnosis. The two carotid paragraphs at 637 already used tortuosity alone
for neck shape and survived final edits unchanged.

**Comparison was substantive.** At 435 the paired reader fitted 13 landmark
pairs and mapped 31 MR levels to CTA windows along the basilar course.
All 31 sample rows reproduced. At 458 it also tested the native signal
without relying on that transform. The same reader retained detailed
intracranial widths and all eight route judgments. The two vertebral
severity gaps affected both conditions. At paired line 302 the MRA search
required signal above 180. The entire 9 × 9 patch around the published
k 6 point peaks at 177.99. That pass could not select a pixel in the patch.
Other displayed views still covered it.

**Diagnostic comparison only.** Paired execution took 19 min 56 s versus
30 min 24 s summed across solos. No reader reached its one-hour limit.
Only the paired prompt required explicit reconciliation. The carotid
sites were selected after seeing the answers, not sampled independently.
Neither the trace nor the two solo opinions adjudicate the contours.
Private replay in `audit/replay.py` checks the original trace and view
hashes. Its `results.json` SHA-256 is
`1148bd67b2f76c34552198d7d58c513986bf7bdf3ecea276cbb5ad6d8876ef69`.

## Execution

All three reports passed file delivery, with 78, 80 and 90 image returns
respectively. No interruption or replacement. Medical launcher time summed
to 50 min 20 s, about $15.29 at [standard 30-minute cache rates](https://developers.openai.com/api/docs/pricing).
One separate synthetic qualification took 50 s and about $0.05. These are
API-equivalent estimates. The solo budget was twice the paired ceiling.
There is no clinical score or authorization for more reads.
