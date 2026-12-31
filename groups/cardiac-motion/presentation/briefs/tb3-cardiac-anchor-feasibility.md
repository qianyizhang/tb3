# Track a cavity from one or two annotated phases

BR-027 asked whether tracking could replace contours supplied at every phase. Two anchors met the development targets on this case.

## Value

One-anchor refinement improved the volume curve but still missed the shape criteria.

## Given

### Original data

One FeEcho4D acquisition (Patient001). Four radial views × 30 phases gave 120 images. The plane orientations were assumed.

### Supplied helpers

One or two annotated phases, compared with all-frame contours, interpolation and a static baseline.

### Callable tools

The authors compared dense inverse search (DIS) optical flow with a GrabCut refinement.

### Reference-only material

Eight withheld planes per phase and a dense annotation-derived volume curve.

## Task specification

Propagate the supplied contours and reconstruct the cavity through the cycle.

## Expected output

Closed phase meshes, cavity volumes and ejection fraction (EF).

## Evaluation

| Author method / assistance | Withheld Dice | Mean HD95 | Volume MAPE | EF error | Development gates |
| --- | ---: | ---: | ---: | ---: | --- |
| All-frame clean contours | 0.937 | 0.623 mm | 2.31% | 1.27 pp | Pass |
| Two-anchor DIS | 0.920 | 0.841 mm | 7.82% | 0.82 pp | Pass |
| One-anchor DIS | 0.887 | 1.114 mm | 29.16% | 21.60 pp | Fails all four metrics |
| One-anchor DIS + GrabCut | 0.869 | 1.636 mm | 7.70% | 1.32 pp | Fails shape |
| One-anchor static | 0.825 | 1.605 mm | 78.21% | 64.02 pp | Fails all four metrics |
| Two-anchor endpoint interpolation | 0.889 | 1.039 mm | 18.42% | 0.26 pp | Fails shape/curve |

Across 240 correlated plane/phase pairs, the development targets were Dice ≥0.90, mean HD95 ≤1 mm, volume MAPE ≤10% and EF error ≤5 percentage points, with mesh checks. BR-027 used curve extrema for EF. BR-025 used fixed frames.

## Difficulty

Endpoint interpolation gave a small EF error while missing shape and curve targets.

## Coverage

A single author development case with method tuning. No independent model trial. FeEcho4D research-use terms apply.

## Sources

- [BR-027 protocol and original interpretation](../../experiments/br027/protocol.md)
- [Original metrics](../../../../docs/evidence/br027-cardiac-results.json)
- [Original integrity receipt](../../../../docs/evidence/br027-cardiac-integrity.json)
- [Author implementation and access boundary](../../../../probes/cardiac-reconstruction/authoring/video_difficulty/README.md)
- [Package and saved-output audit](../sources/cardiac-anchor-audit.json)
- [FeEcho4D project and research-use terms](https://feecho4d.github.io/Website/)
