# P03 · What accounts for the remaining distant enhancement?

About half the increase had a progressively rising signal. Additional tubular
structures account for another 18% by an exploratory shape rule. Neither
observation establishes tissue identity. **No defensible tumor volume can
be assigned from these data.** The rapid-enhancement subset warrants review,
especially the small region that passed the original cutoff only at V2.

## Which volume?

The [previous analysis](ispy2-paired-extent-followup.md) measured a 1.535 cc
increase beyond 25 mm in a box transferred from V2. After excluding voxels
within 5 mm of either of the two largest distant V2 networks, 0.954 cc
remained (62.1%). These are differences of volumes across visits, not a set
of newly appeared voxels. The original visit-specific source boxes give a
different denominator. All figures here use the transferred box.

| Right breast, cc | V1 | V2 | V3 | V4 | V2 minus V1 | Share of increase |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Tubular shape | 0.057 | 0.228 | 0.244 | 0.121 | +0.170 | 18% |
| Progressive | 0.114 | 0.583 | 0.087 | 0.040 | +0.469 | 49% |
| Rapid then flat or declining | 0.003 | 0.134 | 0.008 | 0.000 | +0.131 | 14% |
| Mixed | 0.014 | 0.197 | 0.035 | 0.011 | +0.183 | 19% |
| Total | 0.188 | 1.141 | 0.375 | 0.172 | +0.954 | 100% |

Deltas and percentages precede rounding. Each visit was classified separately.
This is an unblinded post-hoc audit of one case. The earlier predictions and
failures stand. There was no new solver input, trial or pathology assessment.

## How far can the attribution go?

- **Vessels.** Region 22 at native V2 (366,287,52) follows a line visible
  through several visits even when the volume assay stops counting it.
  The shape rule looks for bright ridges in mean phase 2 and 5 subtraction,
  resampled at approximately 0.8 mm. A Gaussian Hessian at 1.2 mm must show
  two negative transverse curvatures and weaker lengthwise curvature.
  Count selected voxels within 1.5 mm of a connected ridge spanning ≥12 mm
  on one axis. Changing the minimum span to 8 or 16 mm moves the net
  estimate to +0.462 or +0.133 cc. This is a proxy, sensitive to broken or
  confluent ridges. Other vessels may escape it.
- **Background.** Among other voxels, progressive means phase 1 enhancement
  <50% of precontrast and mean late subtraction (phases 5–7) >110% of
  phase 2 subtraction. Region 3 shows a patchy example. The same mirrored
  left-breast region increased by only 0.045 cc in this category, versus
  0.469 cc on the right. At V3 and V4 the two sides were within 0.008 cc
  of each other. Ordinary background is plausible but a symmetric change
  alone poorly describes V2. The mirror is a rough control across the image
  midpoint. It does not match tissue composition, positioning or coil gain.
- **Possible tumor.** The rapid group reverses both progressive inequalities
  (≥50%, ≤110%). It rose by 0.131 cc against 0.008 cc on the left.
  Altering cutoffs to 40%/120% or 60%/100% yields +0.216 or +0.060 cc.
  Values between the two patterns are mixed. None of the rules diagnoses
  a lesion. A small bright structure with a T2-water correlate can have
  other explanations, including an intramammary node. See the
  [imaging review](https://pmc.ncbi.nlm.nih.gov/articles/PMC6849673/).
  The 5 mm water and fat slices are too coarse to establish a fatty hilum
  here. Review native planes before making a tissue judgment.
- **Technical effects overlap every row.** Varying the precontrast floor
  from 50% to 60% to 70% of local p95 gives increases of 1.654, 0.954
  and 0.566 cc. A common raw floor of 475 gives +0.201 cc but assumes
  unverified cross-exam calibration. Phase 1 instead of 2 gives +0.043 cc,
  phase 3 gives +1.281 cc. Six paired one-voxel precontrast shifts gave
  +0.600 to +0.917 cc. These are sensitivity checks, not a measured
  motion correction or an additive estimate of artifact volume.

## Which regions recur?

There were 103 connected V2 regions after exclusions. For each, refine
the previous bed translation by searching ±12 mm on a 1 mm grid. Compare
precontrast and phase 5 separately in a 5–14 mm shell about its centroid.
Accept both correlation maxima ≥0.35, within 3 mm of each other and off
the search boundary. Use the mean shift. The V1, V3 and V4 matches were
usable for 96, 100 and 103 regions respectively. Local alignment is a
plausibility check and can drift in changing tissue.

Of 1.141 cc at V2, 1.012 cc had usable baseline placement. Of this, 0.325 cc
landed within 2 mm of qualifying baseline signal in the wider field, compared
with 0.031 cc after six 8 mm offsets on average. Restricting the search to
the original residual gave 0.240 cc. Proximity measures V2 volume with a
nearby signal. Multiple voxels can share one counterpart.

Of the **0.134 cc rapid V2 volume**, 0.084 cc had baseline support, 0.049 cc
had support at all three other visits, 0.022 cc had none at any other visit
despite usable matches and 0.014 cc lacked a reliable match on at least one
visit. The first two sets overlap. These numbers describe the V2 total,
not its change or bounds on malignancy.

| V2 region | Native center i,j,k | Qualifying cc within 4 mm at V1 / V2 / V3 / V4 |
| --- | --- | --- |
| 78 | 412,310,44 | 0.035 / 0.056 / 0.013 / 0.022 |
| 98 | 423,271,42 | 0.022 / 0.056 / 0.015 / 0.007 |
| 52 | 383,293,44 | 0.019 / 0.020 / 0.008 / 0.002 |
| 92 | 418,323,43 | 0 / 0.019 / 0 / 0 |

These four contained the most rapid signal. Local spheres extend beyond
the counting box and include all qualifying patterns. Region 92 shows
subthreshold signal at the transferred site on adjacent visits. Lowering
the early enhancement cutoff from 70% to 50% gives 0.021 / 0.037 / 0.003 /
0.002 cc. Its apparent V2-only status is unstable. A breast radiologist
should trace these sites on native DCE and T2, checking continuity with
vessels, nodal anatomy and the distribution of glandular tissue. The
central secondary focus from the earlier study lies outside this analysis.

## Reproduction and evidence

Use the [BR-037 evidence manifest](evidence/ispy2-residual-signal.json),
[dataset record](../../../datasets/ispy2.json) and original [assay description](https://www.cancerimagingarchive.net/wp-content/uploads/ACRIN-6698-ISPY2-DWI-and-DCE-MRI-Data-Descriptions_20210520.pdf#page=16).
The spatial and curve screens above are additional exploratory definitions.
All eight DCE volumes per visit and the two V2 anatomical volumes are
hash-checked. Native RAS indices start at zero.

Run the [measurement](../methods/ispy2-paired-extent/residual.py) and
[view script](../methods/ispy2-paired-extent/residual_views.py) from the
repository root in the existing imaging environment with a fresh local destination.

```sh
method=groups/longitudinal-reading/methods/ispy2-paired-extent
out=.artifacts/ispy2-residual/new-replay
.venv-br037/bin/python "$method/residual.py" "$out"
.venv-br037/bin/python "$method/residual_views.py" "$out"
```

Keep all outputs private. See metrics.json for sensitivities, regions.json
for all matches, support.json for V2 voxel proximity, and partition.png,
sites.png and anatomy.png for review. Site-specific judgments are provisional.
