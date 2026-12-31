# Compare two brain artery maps

Trace how blood could reach two left-sided arteries if one supply route closed.

## Value

An apparent connection in one image may be hard to follow in another. A report should show which assumptions change a route.

## Given

### Original data

One native CT angiogram, one MR angiogram or the same two scans together, without verified dates.

### Supplied helpers

Modality and voxel geometry only. The two single readers work independently.

### Callable tools

Local image viewing, Python and shell tools. No outside lookup.

### Reference-only material

Published vessel masks, graphs and focal grades stay outside the reader environment.

## Task specification

Map the arteries in each scan. Assume the left internal carotid artery stops supplying blood from the neck. Trace remaining connections to the left middle and anterior cerebral arteries. Test how losing another link changes access. The paired reader also explains differences.

## Expected output

An English report with native zero-based voxel positions or slice ranges, evidence, limitations and conditional routes.

## Evaluation

A separate verifier checks file delivery. Reviewers compare image support, paths and uncertainty. No measured flow or clinical outcome is available.

## Difficulty

A visible downstream segment can have an uncertain connection to its supply.

## Coverage

One selected pair. Native views and outputs stay private.

## Sources

- [Study protocol](../../experiments/cow-pair-v1/protocol.md)
- [Yang et al., TopCoW](https://zenodo.org/records/15692630)
