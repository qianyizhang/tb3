# Does anatomical alignment change the prior CT comparison?

**The new map finds one more persistent lesion, but changes none of the eight
prior-visibility judgments.** On this 121-day pair, use the deformation to
start a search. Control 2 still misses despite a round trip of just 0.71 mm.
Control 3 changes from hit to miss with stronger smoothing.

2026-12-29 · assistant analysis · one selected pair · post-hoc and cued.
No clinical adjudication, prospective reader result or claim about onset.

## Did the points land in the right lesion?

![The new field recovers 3, moves toward the center of 4, still misses 2 and preserves 5.](../../../.local/longitudinal-ct-anatomy/review/controls.png)

Each entry gives **3D error in mm** from the mapped follow-up centroid to its
baseline centroid. **Bold** means the nearest native voxel carries the correct
ID. All misses land in background, with **zero wrong IDs** for each method.
The prior crop stays fixed in-plane. Each point uses its own nearest slice.
The old settings are outer radii of correlation windows. The new settings are
smoothing scales of displacement updates. Start is the new global translation
before deformation. Spread is movement from 12 to 24 mm. Return is error after
mapping the 12 mm prediction back to follow-up.

| ID | Old 22 | Old 36 | Start | New 12 | New 24 | Spread | Return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 12.15 | 15.17 | 10.90 | 7.75 | 9.10 | 1.74 | 0.71 |
| 3 | 7.94 | 9.46 | 10.68 | **3.44** | 6.48 | 4.19 | 0.57 |
| 4 | **22.05** | **21.88** | **6.67** | **6.60** | **7.01** | 3.10 | 0.48 |
| 5 | **2.12** | 7.84 | **2.46** | **2.32** | **2.52** | 0.20 | 0.07 |
| Median, mm | 10.05 | 12.32 | 8.68 | 5.02 | 6.75 | | |
| Correct ID | 2/4 | 1/4 | 2/4 | 3/4 | 2/4 | | |

Medians use the recorded two-decimal distances rounded half up. The new map
meets the rule below on this pair. Scale sensitivity, case selection and the
small denominator limit that preference.

- **3 — A shared error near a tissue boundary.** The old fits were 2 mm apart
  at k 384, both anterior and medial to the prior centroid. Both landed near
  the dark cleft, 5.83 and 5.06 mm from low-density tissue. Their overlapping
  shells shared the high-contrast edge and excluded the central 10 mm. The
  annotated center itself had zero 3D local contrast. A common edge can explain
  two similar optima without identifying the same tissue. In the new field the
  edge distances nearly agree across visits (6.93 vs 6.89 mm), and the point
  moves inside label 3 on k 381. The nearest outside voxel center is just
  2.21 mm away. Stronger smoothing loses the hit. This supports a fragile
  improvement, with no unique anatomical landmark proved.
- **4 — A forgiving mask.** The old points were 26.76 mm apart and both at
  search limits, yet both hit the 58.9 mL baseline mask. Follow-up volume
  was 369.0 mL. The new point is 17.78 mm from the nearest outside voxel
  center. Much of the gain already appears at initialization (6.67 vs
  6.60 mm). Neither mask membership nor centroid proximity establishes which
  tissue within this enlarging mass corresponds.
- **2 — A stable miss.** The map reproduces approximate depth from the
  low-density boundary (17.51 vs 19.16 mm) but overshoots along i. The
  nearest correct voxel center is still 2.70 mm away. A smooth, reversible map
  can stay wrong tangentially along a surface.
- **5 — A small regression.** The point stays inside 5 but moves 0.20 mm
  farther from its center than the best old fit. Do not reuse it for 10.

## Would the report change?

![Sagittal CT at follow-up and the two prior estimates. The rib and margin compete at 8. The green label at 10 already has its own identity.](../../../.local/longitudinal-ct-anatomy/review/sagittal.png)

The source projection and new map provide alternative search locations.
The sagittal views keep the prior j,k frame fixed while i changes.
The axial links below show each mapped center and slices 4 mm either side.
**Shift** is distance from the original automatic back-projection, not an error
against truth. **Δ** is median shell minus core attenuation in HU, using the
previous 6–9 mm shell and 3 mm core on native voxels. Positive means darker
centrally. All eight points fall outside baseline labels. None is a verified
negative. Spread and return are in mm as above.

| ID | New prior i,j,k | Shift | Spread / return | Δ | Provisional wording and decisive limitation |
| --- | --- | ---: | ---: | ---: | --- |
| [8](../../../.local/longitudinal-ct-anatomy/review/sites-a.png) | 192,349,419 | 8.16 | 0.10 / 0.28 | 0 | **Possible, less supported.** Rib and low-density margin favor different positions. |
| [9](../../../.local/longitudinal-ct-anatomy/review/sites-b.png) | 237,216,417 | 5.15 | 1.24 / 0.13 | −3 | **Indeterminate.** Similar depth from the anterior boundary, but no reproducible internal anchor in the mottled tissue. |
| [10](../../../.local/longitudinal-ct-anatomy/review/sites-a.png) | 187,268,398 | 6.48 | 1.73 / 0.48 | −9 | **No convincing separate correlate.** The posterior focus is already 5. |
| [11](../../../.local/longitudinal-ct-anatomy/review/sites-a.png) | 251,238,399 | 5.35 | 1.86 / 0.53 | −0.5 | **No convincing correlate.** A dark region on k 397 tracks the cleft on the sagittal view. No separate bounded focus established. |
| [12](../../../.local/longitudinal-ct-anatomy/review/sites-b.png) | 142,247,413 | 6.90 | 1.52 / 0.09 | 4 | **Indeterminate.** The small target and neighboring 13 remain hard to distinguish on the prior. Weak local variation alone is insufficient. |
| [13](../../../.local/longitudinal-ct-anatomy/review/sites-a.png) | 141,234,407 | 4.81 | 1.33 / 0.20 | 0 | **No convincing correlate.** No distinct rounded focus comparable to follow-up at the new site near the lateral rib. |
| [14](../../../.local/longitudinal-ct-anatomy/review/sites-b.png) | 205,265,418 | 7.50 | 0.58 / 0.02 | −2 | **Indeterminate.** The nearest low-density tissue is over 32 mm away at both visits. The field interpolates across the interior and cannot distinguish a vessel from the growing mass margin. |
| [15](../../../.local/longitudinal-ct-anatomy/review/sites-b.png) | 301,195,415 | 6.95 | 2.65 / 0.63 | −14 | **Indeterminate.** Only 3.8 mm from low-density tissue at the curved surface. The shell includes adjacent tissue. |

**8 — Keep the qualifier.** The old projected site at k 416 had Δ +11 HU
and a darker center on consecutive slices. At the new center the core and shell
are both 35 HU. The nearest low-density voxel lies 15.47 mm away, closer to the
follow-up depth of 15.77 mm than the old 21.48 mm. Yet the nearest dense
structure in this rib region is 13.06 mm away, versus 8.84 mm at the old point
and 8.19 mm at follow-up. The low-density boundary helps drive this fit, so
agreement with it is partly built in. Neither threshold locates the true
capsule. Without an internal landmark I would retain “a subtle prior correlate
is possible, limited by the liver margin.” I would not call prior visibility definite.

**10 → 5 — A useful near miss.** The new estimate is 17.38 mm from the
baseline centroid of 5. The mapped 10 and 5 are 19.36 mm apart versus 20.63 mm
at follow-up. The [old +16 mm shift](longitudinal-ct-prior-visibility.md)
hit 5. Repeating the same posterior shift from the new estimate misses, but
leaves just 2.75 mm to the nearest voxel of 5. The shifted point is inferior
to 5. A small through-plane search could still recover the wrong focus.
Enforce one-to-one identity even if the center check passes.

## Fixed before scoring the new fields

One post-hoc experiment on Longitudinal-CT v3, `bcbe3365e6`. The earlier
[audit](longitudinal-ct-prior-visibility.md) exposed the sites and controls.
This is not blinded. The [fit](../methods/longitudinal-ct-case02/anatomy_field.py)
was fixed before extracting any new per-site results. No target-specific fitting,
best-of-two selection, recentering on dark spots or tuning after label checks.

- Use the CT-only 12 mm smoothing field for all reverse mappings. Use the 24 mm
  alternative only to measure sensitivity. Independently fit the forward field
  for round-trip error. Neither check measures true localization uncertainty.
- Score the same four persistent liver centroids as the old 22 and 36 mm
  translations, with Euclidean distance in mm to baseline centroid, nearest
  native voxel identity and wrong-label count. Require improved median error
  and more correct identities than the better old result, with no wrong labels,
  to prefer the new field on this pair. Check the pre-existing 10→5 trap
  separately at the mapped point and with a +16 mm posterior displacement.
- Apply the unchanged field to all eight source-new sites. Preserve prior
  uncertainty unless local anatomy supports an identifiable change. An empty
  voxel, smooth deformation or good control result cannot establish absence.
  Stop after this audit regardless of performance.

## Reproduction and assistance

[Field recipe](../methods/longitudinal-ct-case02/anatomy_field.py) ·
[Evaluation and views](../methods/longitudinal-ct-case02/anatomy_review.py) ·
[Fit receipt](../../../.local/longitudinal-ct-anatomy/fit.json) ·
[Coordinates, RAS mm and measurements](../../../.local/longitudinal-ct-anatomy/review/evaluation.json)

The operator knew the case. Approximate abdominal crops came from a CT survey.
The field reads only the two hash-checked CTs. After 1.4 mm smoothing, collapse
all voxels above −25 HU into one class. Use signed distance to fat/air interfaces
clipped at ±15 mm on a 3 mm grid. Search global translation within ±36 mm,
then run 16 regularized optical-flow updates with an 18 mm residual cap.
The primary sampled Jacobian determinant spans 0.40–1.95. This checks for
sampled folding only. These boundaries include body wall, lung and bowel.
No segmented capsule or verified vessel branch was available. Lesion growth
can indirectly move these boundaries.

Only after fitting, query the source follow-up centroids. Reuse the old
half-voxel conversion, masks, CT affines, source projections and
[prior measurements](../../../.local/longitudinal-ct-prior-visibility/measurements.json)
for evaluation. The old translations shared an initialization derived from
source projections. The new initialization and smoothing sensitivity comparisons
are diagnostic. The control comparison cannot isolate the effect of deformation
from all other differences between recipes. Edge distances use the nearest
smoothed voxel ≤−25 or ≥180 HU within 45 mm. They are tissue proxies.
No confirmed prior negatives, blind read or response assessment were added.

Run in order from the repository root with the existing imaging environment,
the [original case](../examples/longitudinal-ct-case02-selection.md) and the
previous audit in place. Use a fresh destination for each repeat.

```sh
method=groups/longitudinal-reading/methods/longitudinal-ct-case02
out=.local/longitudinal-ct-anatomy
.venv-br033/bin/python "$method/anatomy_field.py" "$out"
MPLBACKEND=Agg .venv-br033/bin/python "$method/anatomy_review.py" "$out"
```

The [experiment manifest](evidence/longitudinal-ct-prior-visibility.json)
continues to pin the original evidence. The follow-up evaluation SHA-256 is
`a57bac9b9b0dbc4adf09a66c6fa7896c350f9e8e0ead2b5388561a25700d06ad`.
All views are local derivatives of [Longitudinal-CT v3](https://fdat.uni-tuebingen.de/records/qe950-g4h94),
Küstner, Peisen, Gatidis and collaborators, University Hospital Tübingen,
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
