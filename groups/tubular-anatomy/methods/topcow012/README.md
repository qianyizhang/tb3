# Reproduce the TopCoW 012 posterior audit

Run from the repository root with the existing BR-030 interpreter (Python 3.12, NumPy 2.2.6, SciPy 1.15.3, scikit-image 0.25.2, nibabel 5.3.2, NetworkX 3.6.1, Matplotlib 3.11.2). The [finding](../../findings/topcow012-discovery.md) owns the interpretation. Keep scans, skeletons and figures local.

```sh
method=groups/tubular-anatomy/methods/topcow012
python_path=.venv-br030/bin/python
out=$(mktemp -d .artifacts/topcow012-replay-XXXXXXXX)
"$python_path" "$method/discover.py" "$out/frozen"
"$python_path" "$method/review.py" "$out/frozen"
"$python_path" "$method/verify.py" "$out/frozen" > "$out/summary.json"
cmp "$out/summary.json" groups/tubular-anatomy/findings/evidence/topcow012-discovery.json
MPLCONFIGDIR="$out/mpl" "$python_path" "$method/figures.py" "$out/frozen"
```

1. Discovery reads only the two image files. Manual native zero-based crop centers are CTA (135,145,118) and MRA (235,215,102), with half-extents 34 × 31 × 18 mm. Thresholds are CTA 100–225 by 25 and MRA 145–245 by 20, selected with prior case knowledge. Compare native and linearly resampled 0.35 mm grids. Keep all 26-connected components of at least eight grid voxels. Lee thinning gives an undirected graph, split at degrees other than two. Degree-one points are free ends. Keep cycles and fragments. The new output directory must not exist.
2. The review rejects any change to the pinned freeze or candidates. It checks source hashes before assigning nearest-voxel labels. Native boxes and peaks in `review.py` are post-hoc attribution choices. Cut all skeleton edges across CTA i 144.5 or MRA i 248.5. Assign each cut edge by midpoint to the nearest listed peak within 1.05 mm. Check the two halves separately for basilar (1) and left Pcom (9) label contact. A branch can share a downstream segment with another. X means both sides, B or P one side, o neither and a dot no assigned crossing. Each setting had at most one crossing per site.
3. Other controls test one local connected component for both labels (6/3, 4/2 or 11/12). The trunk test requires a component reaching the basilar label across interior levels CTA k 90–106 or MRA k 79–90. The lower-to-Pcom test uses the union of the trunk and junction subgraphs, requiring a common component with a caudal point, basilar label and left Pcom label. Independently check native unthinned face-connected spans. The mapped shaft record lists CTA i, j and maxima at ±4 and ±8 pixels per plane after the BR-030 fit of the MRA 185 skeleton. Previous traces are recomputed only for comparison from their recorded thresholds and anchors.
4. For apparent widths, find first crossings of half peak above a fixed local baseline (CTA 30, MRA 75) in 72 sagittal rays at 0.02 mm interpolated steps to 2.5 mm. Report the median of valid opposite pairs out of 36. This sampling increment does not improve scanner resolution. Windows for coronal maxima are CTA 40–345 and MRA 75–690, sagittal CTA 25–330 and MRA 65–450. Use the figure indices to recover the sections. In the oblique view cyan shows skeletons, pink dots mark free ends and dashed amber shows earlier guided paths.
5. Verify the graph states, replayed metrics, closed-loop handling and rejection of a modified candidate. The 32 rows in `states.json` encode trunk, upper, lower, Acom and A1, then M1 and A2 reachability in turn for right ICA, tip and lower trunk. Review numerical or byte differences before changing a receipt.

## Interval and contrast audit

Use the same interpreter and existing BR-033 TopBrain archive inventory, 012 v1 and v2 label maps and TopCoW images. From the repository root run the following commands.

```sh
out=$(mktemp -d .artifacts/topcow012-interval-XXXXXXXX)
MPLCONFIGDIR="$out/mpl" .venv-br030/bin/python groups/tubular-anatomy/methods/topcow012/interval.py "$out"
shasum -a 256 "$out/interval.json"
```

Compare that digest with the [receipt](../../findings/evidence/topcow012-interval.json). The local JSON includes source clock fields, both label version hashes, native extents and per-slice values. The [finding](../../findings/topcow012-interval.md) documents the inference limits. The profile uses the extended TA36 classes 1, 4/35, 6/36 and 25. Basilar centroids on either side define the CTA-only control, with nearest-integer centers and no limit on intensities inside the square. The duplicated-patch check compares fixed i 129–147 and j 157–179 inclusive. The figure uses native axial planes and zero-based indices with an intensity window of 0–460. All derivatives stay local.
