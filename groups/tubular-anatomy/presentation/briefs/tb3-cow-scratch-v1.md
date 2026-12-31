# Reconstruct two arterial trees from scratch

How much of the visible lumen can a reader recover and name in two different angiograms?

## Value

A map can follow a vessel yet assign it to the wrong branch. A small break can separate two otherwise well-matched sections.

## Given

### Original data

One full native CT angiogram and one full native MR angiogram of the same individual, with unknown order.

### Supplied helpers

Modality, intrinsic voxel geometry and the same generic 36 artery names and IDs for both scans.

### Callable tools

Local image inspection, code and shell. No retrieval, atlas or pretrained vessel model.

### Reference-only material

Published voxel labels, graph points, grades and earlier analyses remain private to evaluation.

## Task specification

Reconstruct the visible lumen, assign names and estimate alignment from scratch. Identify disagreements and uncertain connections using native coordinates.

## Expected output

Two native integer maps, a rigid MR-to-CT world transform and a report covering methods, uncertainty and omissions.

## Evaluation

Check report delivery separately. Compare original and submitted labels for extent, names and continuity. Measure distances at withheld point pairs in millimeters.

## Difficulty

Coverage differs between scans. An omitted reference branch leaves its identity uncertain.

## Coverage

One selected training pair. No adjudicated clinical endpoint.

## Sources

- [Study protocol](../../experiments/cow-scratch-v1/protocol.md)
- [TopCoW](https://zenodo.org/records/15692630)
- [TopBrain](https://zenodo.org/records/25041249)
