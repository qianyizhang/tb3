# Do liver contours and internal vascular landmarks resolve the prior match?

**No additional control was recovered and none of the eight reporting categories
changed.** A darker area at the original projection for finding 8 persists after
excluding the estimated liver edge. That strengthens the evidence for a signal
there. Its identity remains uncertain. I would keep the
[previous boundary field](longitudinal-ct-anatomy.md) as the search aid and use
the liver contours to inspect edge effects.

2026-12-29 · Longitudinal-CT v3 · `bcbe3365e6` · 121 days · assistant analysis.
This is a cued follow-up on one exposed case. The operator knew prior outcomes.
The estimated surface approximates the liver margin. Neither a histological
capsule nor a clinically verified vessel tree was delineated.

![Control 2 still misses, control 3 remains inside, and finding 8 has two plausible prior locations near the estimated surface.](../../../.local/longitudinal-ct-capsule/final/focus.png)

## Control results

Every method starts from the same previously saved CT deformation. Each cell
is the physical distance in mm to the prior source centroid. Bold denotes a
correct nearest-voxel label. There were no wrong identities. Each miss was
background. The four queries are the same follow-up centroids for every column.

| Liver ID | Previous | Surface only | Landmarks only | Both | Distance to nearest landmark, mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 | 7.75 | 7.53 | 6.12 | 6.20 | 49.83 |
| 3 | **3.44** | **3.47** | **3.66** | **3.93** | 78.38 |
| 4 | **6.60** | **6.64** | **5.75** | **5.71** | 63.70 |
| 5 | **2.32** | **2.34** | **4.42** | **4.26** | 32.43 |
| Median | 5.02 | 5.06 | 5.09 | 4.99 | |
| Correct identities | 3/4 | 3/4 | 3/4 | 3/4 | |

Medians use stored two-decimal errors and half-up rounding. The apparent
0.03 mm gain is trivial relative to the 0.98 mm in-plane sampling and 2.0/2.5 mm
slice steps. No method was selected separately for an individual lesion.

**2 — Better depth, persistent lateral miss.** The combined estimate
(198.35,198.67,403.77) is 16.33 mm inside the estimated surface, close to
follow-up depth 16.70 mm. The true source center (192.13,199.05,404.38) is
14.75 mm deep. The residual along i alone is about 6.1 mm. Matching depth
cannot determine where to move along the surface. The original projection of
the follow-up centroid through the prior field already had a depth of 14.63 mm.

**3 — Still a hit, slightly less centered.** The combined point at
(140.92,261.04,380.49) stays inside 3. Its estimated depth of 5.37 mm matches
follow-up depth 5.24 mm more closely than the source center depth of 6.53 mm.
The error nevertheless rises by 0.49 mm. Only a short inferior slab is
available here. The previous stronger-smoothing variant also missed this
control, so this is a conditional result.

**4 and 5 — Different trade-offs.** Control 4 improves by 0.89 mm inside
a large mask. Control 5 worsens by 1.94 mm despite being the closest to a
landmark. Omitting the right branch candidate moves the combined estimate for
5 by 2.82 mm. All four controls retain the same hit/miss status when each
landmark is omitted in turn and when the nearest interior contour plane is
omitted in both visits together. These checks do not cover correlated errors.

## Finding 8 — A signal survives, identity stays open

![In each row follow the gold marks. The two baseline centers sit at similar depth but at different slices relative to the rib.](../../../.local/longitudinal-ct-capsule/final/surface.png)

The original back-projection P and the combined location C are **8.31 mm
apart**, mostly along the slice axis. The nearest candidate vascular landmark
is 95.96 mm from the follow-up point. The vascular correction alone moves the
previous estimate just 0.16 mm, and the full adjustment moves it 0.41 mm.
This is weak evidence about local vascular correspondence near the rib.

| Site, native i,j,k | Estimated depth | Depth omitting nearest plane | Original Δ HU | Interior Δ HU |
| --- | ---: | ---: | ---: | ---: |
| Follow-up 172,321,539 | 5.72 mm | 6.20 mm | +13 | +13 |
| P · prior 195,347,416 | 5.08 mm | 6.94 mm | +11 | +11 |
| C · prior 192,349,419 | 5.81 mm | 4.42 mm | 0 | +2 |

Depth is distance to the interpolated surface at fixed fractional points.
Omission removes k 538 at follow-up, k 415 for P and k 420 for C. With all
planes C fits follow-up depth more closely. With one plane omitted per site
P fits more closely. Depth agreement is partly built into the correction.

The post-hoc edge check repeated the [previous measurement](longitudinal-ct-prior-visibility.md)
using only native voxels inside the contour and at least 2 mm from it.
Δ is median HU in the 6–9 mm shell minus median HU in the 3 mm core.
At P this retained 62/62 core and 819/1,134 shell voxels. The core was 26 HU
versus 37 HU in the shell. At C it retained 57/57 and 765/1,091 respectively,
with medians 35 and 37 HU. All three interior contrasts persisted when the
nearest prompted plane was removed. Direct mixing with exterior voxels is
a weaker explanation for P. A vessel, rib-related artifact, imperfect margin
or a different patch of liver remain plausible. The estimated surface itself
excludes 23/705 voxels of the follow-up label. No independent capsule truth
is available.

> A subtle low-attenuation area is present near the proposed prior site, but
> correspondence to the follow-up finding remains uncertain.

## What the vascular test established

![The three candidate vascular locations on adjacent slices at both visits.](../../../.local/longitudinal-ct-capsule/final/vascular.png)

Three manually paired points along a putative portal course are **hypotheses**.
A is faint on the prior, B lies next to a dark hilar cleft and C blends with
a fissure. None has an independently confirmed branch identity. No point
landed inside a source lesion mask at either visit. Neighboring samples are
correlated. Holding one out tests local consistency only.

| Candidate | Prior i,j,k | Follow-up i,j,k | Previous error | Fitted | Left out |
| --- | --- | --- | ---: | ---: | ---: |
| A · right branch | 185,260,409 | 170,225,530 | 7.37 | 2.91 | 7.18 |
| B · hilar stem | 211,253,405 | 194,224,527 | 2.06 | 2.71 | 5.41 |
| C · left turn | 230,236,409 | 215,201,531 | 4.81 | 1.77 | 4.99 |

Errors in mm are relative to the manual point. Median held-out error is
5.41 mm versus 4.81 mm before correction. The fitted points can look better
without improving prediction elsewhere. Do not use these anchors to certify a
report revision.

## Other source-new sites

[9–12](../../../.local/longitudinal-ct-capsule/final/others-0.png) ·
[13–15 and persistent 5](../../../.local/longitudinal-ct-capsule/final/others-1.png).
All eight combined centers remain outside the prior masks. No unlabelled
point is a verified negative. Motion below is relative to the previous field.

| ID | Combined i,j,k | Motion, mm | Provisional judgment |
| --- | --- | ---: | --- |
| 9 | 235,218,417 | 2.42 | Indeterminate. Little internal contrast at the new point. |
| 10 | 185,268,398 | 1.93 | No convincing separate correlate. The +16 mm posterior shift still misses 5 and stays 9.70 mm from its centroid. |
| 11 | 250,239,401 | 3.91 | No convincing correlate. Cleft anatomy and 3.41 mm movement after omitting a contour limit confidence. |
| 12 | 138,249,413 | 4.22 | Indeterminate. Small focus near 13, with no distinct prior pair established. |
| 13 | 137,236,407 | 4.40 | No convincing correlate. A single omitted anchor moves the estimate up to 3.99 mm. |
| 14 | 206,269,417 | 3.78 | Indeterminate. A +9 HU difference at the combined site lacks an independently matched branch or discrete counterpart near the enlarging mass. |
| 15 | 301,195,415 | 0.55 | Indeterminate. At 2.88 mm depth, segmentation and partial volume matter. The estimate excludes 31/259 follow-up label voxels. |

## Methods and audit trail

1. The [slice recipe](../methods/longitudinal-ct-case02/capsule_slices.py)
   uses 17 baseline and 18 follow-up axial sections every 10 mm. I chose
   upper-exclusive native boxes from a CT survey without overlays. The local
   LiteMedSAM adapter used CPU and full 512×512 slices windowed to −130…180 HU,
   x=i, y=j. All 35 masks were inspected. Some slices split lobes or include
   hilar tissue. The estimate covers the sampled slab, not a whole-liver volume.
   Prompt boxes, masks and receipts stay in the local slices directory.
2. The [locked mapping](../methods/longitudinal-ct-case02/capsule_map.py)
   fills internal holes, linearly interpolates signed axial distances, then
   finds the nearest boundary crossing in 3D without artificial slab end caps.
   It corrects the previous point along the line from that crossing to the
   estimate, attenuating the depth adjustment toward the interior with a
   22 mm Gaussian and gain 0.8. A separate 38 mm Gaussian kernel with ridge
   0.35 interpolates landmark residuals. Both adjustments are capped at 6 mm.
   Combined applies landmarks first. These are local point corrections. No
   invertibility or tissue conservation is assumed.
3. The [evaluation](../methods/longitudinal-ct-case02/capsule_review.py) reads
   follow-up centers and baseline masks after those choices. It hashes inputs,
   measures identity and sensitivity, and renders selected native axial views
   with 1.15 mm in-plane Gaussian smoothing. Quantitative HU measurements use
   unsmoothed values. The original [case receipt](../examples/longitudinal-ct-case02-selection.md)
   and [experiment manifest](evidence/longitudinal-ct-prior-visibility.json)
   retain their existing meaning. No prior score or decision was replaced.

Run from the repository root with the original CTs, saved boundary field and
existing local LiteMedSAM and imaging runtimes. Choose a new root for a replay.
With retained masks, run just the second command with a fresh output path.

```sh
method=groups/longitudinal-reading/methods/longitudinal-ct-case02
root=.local/longitudinal-ct-capsule
.venv-br033/bin/python "$method/capsule_slices.py" "$root/slices"
MPLBACKEND=Agg .venv-br033/bin/python "$method/capsule_review.py" "$root" "$root/final"
```

[Measurements and mask hashes](../../../.local/longitudinal-ct-capsule/final/measurements.json)
· SHA-256 `2baf90a67d506ea85e18c406002d31f76dc9e3f511c3f9af983bfca5a0be776c`.
Scans, prompts and derived views remain local. [Longitudinal-CT v3](https://fdat.uni-tuebingen.de/records/qe950-g4h94),
Küstner, Peisen, Gatidis and collaborators, University Hospital Tübingen,
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
