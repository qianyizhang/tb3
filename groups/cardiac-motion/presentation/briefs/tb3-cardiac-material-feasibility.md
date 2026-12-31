# Compare tissue motion with shape and volume

BR-029 showed that the model with the smallest tissue-volume error did not also have the smallest motion error.

## Value

The coupled fit reduced radial strain error against the video-based affine fit while increasing material point error.

## Given

### Original data

One STRAUS simulation, patient01_healthy. Three long-axis planes and one short-axis plane supplied 120 images across 30 frames.

### Supplied helpers

Initial anatomy and calibrated geometry. Privileged control fits also received reference motion.

### Callable tools

The authors compared static, uniform, affine and coupled models.

### Reference-only material

Source tissue trajectories and regional labels for measuring motion and directional strain.

## Task specification

Estimate the movement of the same material points over time. Check the deformed mesh, tissue volume and directional strain separately.

## Expected output

A time series of deformed tetrahedral meshes and derived measurements.

## Evaluation

| Method / information | Material RMSE | Long. / circum. / radial MAE | Tissue-volume error |
| --- | ---: | ---: | ---: |
| Static initial body | 6.19 mm | 4.11 / 6.49 / 11.27 pp | 1.87% |
| Uniform fit, reference motion supplied | 2.53 mm | 3.53 / 3.09 / 16.72 pp | 13.85% |
| Affine fit, reference motion supplied | 2.08 mm | 2.99 / 3.03 / 17.02 pp | 13.45% |
| Affine fit from four videos | 3.76 mm | 2.56 / 3.53 / 16.67 pp | 11.91% |
| Coupled tissue fit from four videos | 4.03 mm | 4.94 / 5.97 / 6.79 pp | 1.35% |

Point RMSE uses 11,370 points across 30 frames. Directional strain errors are in percentage points, weighted by reference volume within frames. The three directions are longitudinal, circumferential and radial.

## Difficulty

The static baseline had only 1.87% tissue-volume error despite 6.19 mm material point error.

## Coverage

One simulation and author controls. Retain the original integrity correction and source amendment when comparing fits. This study provides no independent agent or clinical validation.

## Sources

- [BR-029 protocol and source amendment](../../experiments/br029/protocol.md)
- [Corrected result interpretation](../../../../docs/research-rounds/BR-029-dynamic-heart-results.md)
- [Reference/control metrics](../../../../docs/evidence/br029-dynamic-heart-results.json)
- [Tissue-fit metrics](../../../../docs/evidence/br029-dynamic-heart-tissue-results.json)
- [Original integrity and correction record](../../../../docs/evidence/br029-dynamic-heart-integrity.json)
- [Source/package/mechanics audit](../sources/cardiac-material-audit.json)
- [Source-resolution receipt](../sources/cardiac-material-resolution.json)
- [STRAUS project](https://humanheart-project.creatis.insa-lyon.fr/multimodalityStraus.html)
- [Human Heart Project access guidance](https://humanheart-project.creatis.insa-lyon.fr/faq.html)
