# Reconstruct a cavity from supplied contours

BR-025 tested how much left ventricular cavity geometry could be recovered when the boundaries were already supplied.

## Value

Four views tracked the dense reconstruction much more closely than one view. The study did not test whether an agent could find the boundaries in ultrasound.

## Given

### Original data

One FeEcho4D acquisition (Patient001), 30 phases and a shared set of eight withheld planes.

### Supplied helpers

Clean contours for one, two, four or eight radial views at every phase, with assumed plane geometry.

### Callable tools

The authors used a fixed reconstruction procedure.

### Reference-only material

Withheld plane masks and a dense reconstruction derived from the annotations.

## Task specification

Sample each contour along 65 polar directions, interpolate onto 72 azimuths and close the poles. Compare the resulting surfaces with a static four-view control.

## Expected output

A closed surface for each phase, a volume curve and a derived ejection fraction (EF).

## Evaluation

| Supplied views / control | Withheld Dice | Mean pair HD95 | Volume MAPE | EF error |
| --- | ---: | ---: | ---: | ---: |
| One | 0.874 | 1.405 mm | 31.10% | 2.68 pp |
| Two | 0.929 | 0.728 mm | 7.85% | 5.97 pp |
| Four | 0.937 | 0.626 mm | 2.38% | 0.59 pp |
| Eight | 0.950 | 0.509 mm | 1.43% | 0.20 pp |
| Static four-view frame 1 | 0.825 | 1.662 mm | 76.57% | 63.79 pp |

The 240 comparisons are 30 phases × eight planes from one acquisition. Dice measures overlap and HD95 measures boundary distance. Volume MAPE averages absolute percentage error across phases. EF error is in percentage points against the derived comparator at filename frames 2 and 17.

## Difficulty

A small EF error can coexist with a poor volume curve. The one-view result illustrates that distinction.

## Coverage

Author feasibility study only. The comparator shares the underlying annotations. See the FeEcho4D research terms before reusing data.

## Sources

- [BR-025 protocol and original results](../../experiments/br025/protocol.md)
- [Original source audit](../../../../docs/evidence/br025-source-audit.json)
- [Original pilot metrics](../../../../docs/evidence/br025-pilot-results.json)
- [Saved-output and source review](../sources/cardiac-contour-audit.json)
- [2026-09-29 source-resolution receipt](../sources/cardiac-contour-resolution.json)
- [FeEcho4D project and research-use terms](https://feecho4d.github.io/Website/)
- [Native release metadata](https://zenodo.org/records/21322299)
