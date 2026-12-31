# Separate arteries and veins in two angiograms

Can a reader trace both networks while keeping nearby vessels separate?

## Value

Following a bright structure can lead from a supply artery onto a drainage vessel. A lower conflict count can also come from leaving more branches blank.

## Given

### Original data

Full native CT and MR angiograms of one individual, with unknown order.

### Supplied helpers

Modality, voxel geometry and shared IDs for 36 arterial and 12 venous classes.

### Callable tools

Local code, shell and visual inspection. No retrieval, atlas or pretrained vessel model.

### Reference-only material

Masks, landmarks, grading, the earlier arterial predictions and disputed sites stay outside the solver.

## Task specification

Reconstruct both vessel networks from the scans. Estimate their alignment, document uncertainties and distinguish signal changes from uncertain matches.

## Expected output

One native integer map per scan, a rigid MR-to-CT world transform and an account of coverage, omissions and disagreements.

## Evaluation

Compare artery labels on annotated veins with the previous arterial task. Count relabeling, abstention, new conflicts and reverse errors. Assess coverage, names and continuity separately.

## Difficulty

Adjacent vessels can look alike. Some signals cannot be assigned confidently to either network.

## Coverage

One diagnostic training pair. Venous annotations are available on CT only. No direct supervision of flow.

## Sources

- [Protocol](../../experiments/cow-dual-v1/protocol.md)
- [TopCoW](https://zenodo.org/records/15692630)
- [TopBrain](https://zenodo.org/records/25041249)
