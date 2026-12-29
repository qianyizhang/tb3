# What drove distant enhancement in P03, and did the separate focus persist?

**The prediction that a separate focus would persist failed at both later visits.**
The V1–V2 increase was mostly distant, spread across branching structures and
other enhancing regions. The small focus changed the measured span much more
than it changed volume. All judgments below concern image signal.

## Rechecking the original boxes

The [earlier audit](ispy2-paired-extent-audit.md) and the new replay agree.
Independent recomputation from precontrast and phases 2 and 5 reproduced the
positive SER map at every in-box location for both visits (3,643 and 6,721
positive voxels). This checks the assay within one dataset, without an
independent tissue reference. Distances are from each visit's image peak.

| Distance | V1 cc | V2 cc | Net cc |
| --- | ---: | ---: | ---: |
| ≤15 mm | 1.925 | 2.408 | +0.484 |
| >15 to 25 mm | 0.189 | 0.505 | +0.316 |
| >25 mm | 1.100 | 2.670 | +1.570 |
| All | 3.213 | 5.584 | +2.370 |

Deltas precede rounding. The candidate accounted for 0.061 → 0.075 cc,
about 0.6% of the net increase. Including it extended the anterior–posterior
box edge from 24.57 to 31.21 mm at V1 and from 29.00 to 32.23 mm at V2.
These are geometric spans. The source diameter unit remains unresolved.

Of the distant increase, 1.076 cc (69%) was connected to positive signal
beyond the source box with 26-neighbor connectivity. With face neighbors
only, the corresponding contribution was 0.704 cc (45%). Thresholding can
join unrelated structures or interrupt a continuous path.

## Matching regions across visits

Moving the V2 physical box and center together gave 1.135 → 2.670 cc of
distant signal. The matched increase of 1.535 cc splits into 1.000 cc more
connected beyond the boundary and 0.535 cc more confined to the region.
These classes can change membership. A second spatial test below avoids
equating a change of connectivity with the appearance of new tissue.

Two thin branching networks dominate the V2 projection. Both extend beyond
the box. Their distant portions contain 1.035 and 0.442 cc at V2. The full
components span 37 × 52 × 54 and 55 × 28 × 36 mm. Among their distant
voxels, median enhancement over precontrast at phases 1, 2 and 5 was
51%, 102%, 122% and 20%, 108%, 151%, respectively. Only 11.6% and 3.2%
showed higher signal at phase 2 than at phase 5. Branch shape and continuity
support a vascular contribution. These data cannot isolate its volume.

Assign distant voxels to the nearest of those two V2 networks within 5 mm,
with all others counted separately. The V2 reference points are the networks'
distant voxels. A neighborhood can include nearby unconnected signal.

| Matched neighborhood, cc | V1 | V2 | V3 | V4 | V2 minus V1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Larger network | 0.720 | 1.071 | 0.204 | 0.071 | +0.351 |
| Second network | 0.228 | 0.458 | 0.056 | 0.017 | +0.230 |
| Elsewhere | 0.188 | 1.141 | 0.375 | 0.172 | +0.954 |

The two neighborhoods explain 38% of the net matched increase (38–41%
for 3, 5 and 8 mm). Selecting them on V2 favors V2. The residual 62% is
unclassified. The translation aligns the central bed better than it can
establish correspondence of distant branches.

### What changes the answer?

- Moving just the box 3 mm along each axis gave 1.05–1.17 cc at V1 and
  2.55–2.74 cc at V2. Selecting phase 1 instead gave 0.006 → 0.248 cc.
- Using 50%, 60% and 70% of each box's precontrast p95 as the floor gave
  distant increases of 2.263, 1.535 and 1.111 cc. Using each opposite
  box's floor gave +0.947 cc. A fixed raw floor of 475 reduced the change
  to +0.038 cc. Raw signal lacks between-scan calibration.
- The opposite box reflected across the image midpoint increased from
  0.617 to 0.974 cc. This rough background check cannot match glandular
  composition or exclude effects from motion, sampling or coil sensitivity.

## Follow-up results

The [prediction record](../methods/ispy2-paired-extent/predictions.md) was
hashed at 2026-12-29 02:23:03 UTC before later image inspection. SHA-256
`426b79dcde70013ced259f6002eb5475b711e99482aff7bcc12f6c0db3a4403f`.
The author had already seen downstream summaries including the V3 decline
and pathology outcome. This is a retrospective check without blinded credit.
V3 was evaluated before V4. Both were matched directly to V2.

| Locked call | V3, day 96 | V4, day 154 |
| --- | --- | --- |
| Distinct focus persists | Failed, no qualifying voxel within 5 mm | Failed, no qualifying voxel within 5 mm |
| Distant volume below 2.670 cc | Supported, 0.635 cc | Supported, 0.259 cc |
| At least 25% connects beyond box | Supported, 39.4% | Supported, 62.5% |

Four supported, two contradicted, zero inconclusive under the locked rules.
Neither later target showed a distinct rounded two-slice maximum on review.
The V3 late-only placement included three edge voxels of a component peaking
6.44 mm away. Lowering the floor to 50% produced a four-voxel V3 speck
2.91 mm away, without convincing morphological correspondence. This weakens
anatomical certainty. Neither finding rescues the primary prediction. No
biological disappearance or pathology conclusion follows.

V2 early/late acquisition offsets from precontrast were 234/517 s, versus
199/442 s and 260/544 s, within the 20% rule. Correlations for pre and late
images were 0.619/0.605 and 0.595/0.569. Translation estimates differed by
2.12 mm and 0 mm. The transferred targets rounded to (368,323,46) and
(363,303,48) in zero-based right/anterior/superior native grids. Review
used adjacent axial slices and branching landmarks. V3 and V4 volumes are
local proxies in the transferred box, separate from source workbook FTV.

## Replay

Use the [BR-037 evidence](evidence/ispy2-paired-extent-followup.json), retained
local scans and existing Python 3.12 imaging environment. From the repo root,
choose a fresh output directory. Keep all outputs author-only.

```sh
method=groups/longitudinal-reading/methods/ispy2-paired-extent
out=.artifacts/ispy2-distance/reproduction
.venv-br037/bin/python "$method/paired.py" "$out" --through 4
.venv-br037/bin/python "$method/check.py" "$out"
.venv-br037/bin/python "$method/views.py" "$out" 4
```

[Analysis](../methods/ispy2-paired-extent/paired.py) checks input hashes,
samples the registration template at 1.5 mm within 33 mm of the peak and
searches ±36 mm, excluding the two locked target neighborhoods. It uses
native measurements and a 9 mm exterior margin. [Checks](../methods/ispy2-paired-extent/check.py)
exercise time, cropping, connectivity, volume accounting and threshold
boundaries. [Views](../methods/ispy2-paired-extent/views.py) produce local
`target.png` and `distance.png`. Interpretation and morphology review remain
manual. No model launch, revised original score or clinical sign-off.
