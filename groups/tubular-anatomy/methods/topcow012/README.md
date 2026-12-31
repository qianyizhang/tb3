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

## Paired arterial rig

Open `.artifacts/topcow012-viewer/index.html` locally. The [atlas](../../findings/topcow012-atlas.md)
owns the six published grades and their provenance. The [paired-map idea](../../ideas/topcow012-paired-reconciliation.md)
records the design boundary. No model outputs or trial code enter this viewer.

Start at **Basilar gap** and drag across either straightened strip. Switch the 3D surfaces
between CTA and MRA while leaving the MRA guide selected. Click a vessel in **Whole tree**
to move both sections to a nearby guide station. Clicking a section moves off the guide.
**Recenter** returns to the nearest station. Choose **All six sites** for the exact published
coordinates. Site 5 tests the CTA boundary. At **Left P1 split**, use **Vessel profile**
to switch between three paths per scan. Their numbers are local to each graph.

### Local rebuild and checks

Use the interpreter above with VTK 9.5.2, the retained `runs/topcow012-atlas/inventory.json`
and its original files. Run from the repository root with the existing Node dependencies
and disposable browser harness. Choose a fresh direct child of `.artifacts` so the links
to the atlas and route scenarios resolve. The browser check creates the static fallback
`start.png`, additional views and the samples for the independent numerical check.

```sh
rig=groups/tubular-anatomy/methods/topcow012/rig
out=.artifacts/topcow012-viewer
.venv-br030/bin/python "$rig/build.py" "$out"
node "$rig/check.mjs" "$out"
.venv-br030/bin/python "$rig/numerics.py" "$out"
```

The [builder](rig/build.py) verifies the inventory and input hashes and reconstructs
the [BR-030 fit](../../../../docs/evidence/br030-adjudication.json) from landmark nodes.
It embeds both complete compressed NIfTI images, masks and display geometry. Keep the
HTML and screenshots private. The 3D surfaces are smoothed and simplified. Measurements
use the native arrays. Each guide follows one connected skeleton piece or a published
P1 path. Its normalized distance runs from 0 to 1 on that piece only. The two rigid
fits show sensitivity to landmark selection. Neither establishes local accuracy.

The [browser check](rig/check.mjs) exercises picking, the linked sections, profiles,
empty entries, edge markers and the fallback. The [numerical check](rig/numerics.py)
recomputes the anterior fit and checks scanner coordinates, fit displacement, trilinear
intensities and nearest-label section diameters at the sampled cursor positions.
The connected central mask area gives an equivalent circular diameter. Sections
touching the sampling window or field boundary have no width. A reference comparison
describes changes in this proxy only. It cannot assign a clinical grade.

## Replay the v2 attachment review

Use the pinned original rig geometry and [v1 reference](../../ideas/topcow012-paired-reconciliation.md#provisional-mask-review-v1)
in their original local directories. The [attachment ledger](attachments.json) records
reviewed paths in zero-based native i, j, k including endpoints. The
[builder](connectivity.py) checks inputs, grows short native corridors around
those paths and checks every new branch and both neighborhood conventions.
Run from the repository root with a fresh output path.

```sh
.venv-br030/bin/python groups/tubular-anatomy/methods/topcow012/connectivity.py \
  .artifacts/cow-refine-v2/reference
```

The manifest SHA-256 is `3e4276c9423650b1ee0067433bbe9dd2c57c1bf6e254c0f2739a05b39a782ba7`.
Each scan has a full label volume (`*-v2.nii.gz`), an additions-only volume and
an arterial binary volume. The binary includes IDs 1–36 plus the two **local**
branch IDs 57 and 58. Consumers restricted to TB56 must explicitly separate
those classes. Do not interpret labels 37–56 as intracranial arteries.
See the [group decision and limits](../../ideas/topcow012-paired-reconciliation.md#provisional-gt-v2-attachment-review).

## GT v3 networks

Use the pinned v2 geometry and masks. The [network method](networks.py)
stores observed within-class components separately, including the split
CTA basilar label. The case-specific edge sets select contacts for review.
The route finder minimizes class transitions before grid distance. A route
represents one example per named class, with zero-based native coordinates.
It starts at an imaged inflow for arteries or a confluence voxel for veins.
The order is for navigation only.

```sh
.venv-br030/bin/python groups/tubular-anatomy/methods/topcow012/networks.py \
  .artifacts/cow-refine-v3/reference
```

Choose a fresh destination. The manifest SHA-256 is
`55bd3ac43c289a2ae12564a2c79ea055d670eec1087feaa6ada56442ffe92320`.
The label volumes retain the v2 values. V3 arterial extracts preserve class IDs
where v2 supplied binary extracts. MRA external carotid IDs 49–56 remain
outside this analysis. The full CTA maps contain the reference veins.
`mr-candidates.nii.gz` is an exploratory overlay only. Within registered CTA
venous labels, keep native MRA background over 1 mm from the arterial mask
with scaled signal at least 145 and largest face-connected component of at
least 500 voxels per class. The manifest includes sensitivity at 130 and 160.
The [group review](../../ideas/topcow012-paired-reconciliation.md#gt-v3-dual-network-review)
records the limits. Keep all generated images, masks and graphs local.

## Small vein review

Run [tributaries.py](tributaries.py) from the repository root with the original
scans, pinned v2 geometry and v3 reference available. Use a fresh destination.

```sh
.venv-br030/bin/python groups/tubular-anatomy/methods/topcow012/tributaries.py \
  .artifacts/cow-refine-v4/reference
```

This replays 15 manually selected proposals from [the path ledger](tributaries.json).
Each path starts on the published CTA label at zero-based i, j, k. Uppercase
I, J, K step forward one voxel on that axis and lowercase steps back. The
threshold and radius in voxels control how much adjacent native signal to
include around each trace. Only the face-connected piece containing the tip
is retained. V66 shares its first steps with V65. Identifiers are local,
including the gaps in the sequence. Keep both outputs out of scoring.

`ct-proposals.nii.gz` contains the additions alone. `ct-veins-with-proposals.nii.gz`
retains published CTA vein IDs and includes the review layer. The two images
use the original CTA grid. `routes.json` records native routes from the v3
confluence through each parent to its proposed tip. The junction index points
to the last published voxel. MRA coverage counts path samples from there
through the tip under the 16-landmark and anterior fits, respectively.
There is no new MRA segmentation. See the
[selection rationale](../../ideas/topcow012-paired-reconciliation.md#small-vein-review).

## Arterial review v5

V4 was the small-vein overlay. V5 is a provisional revision of the v3
arterial maps. Use a fresh directory with the private scans, v2 geometry,
v3 reference and v4 vein proposals available.

```sh
.venv-br030/bin/python groups/tubular-anatomy/methods/topcow012/arterial_review.py \
  .artifacts/cow-refine-v5/reference
```

The [replay](arterial_review.py) checks hashes, limits growth to unlabeled
CTA voxels near the same published MRA class, excludes conflicting mapped
labels and keeps the seed's face-connected component. New voxels may not
share a face with a v4 vein or sinus. The selected signal floors and radii
are specific to these four sites. See the [review](../../ideas/topcow012-paired-reconciliation.md#arterial-review-v5).

Use the full `*-v5` volumes for provenance, `*-arteries` for connectivity
and `ct-extensions` for the new CTA voxels alone. All are native NIfTI
volumes with class IDs. For lumen analysis, use the corresponding
`*-flags` file as an exclusion mask. Withhold sections intersecting a flag.
Code 1 marks CTA foreground above 600 HU, code 2 marks diagonal repairs
and code 3 marks the provisional MRA left M3 join. The separate
`arterial-networks.json` uses the updated native maps. Use v3 for the
venous network and keep the v4 proposals outside the reference.
