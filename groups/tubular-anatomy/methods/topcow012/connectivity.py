"""Reproduce the case 012 v2 connectivity review on the original native grids."""

import argparse
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from refine import digest, save, transform
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
GEOMETRY = Path(".artifacts/topcow012-viewer/geometry.json")
V1 = Path(".artifacts/cow-refine-v1/reference")
V1_HASH = "de93470ea114f668c51ff3691430ea6d1bf8a5db256530331e218586bfc206ef"
LOCAL_IDS = {57: "Putative right PCA side branch", 58: "Putative right A3 side branch"}
# Case-specific radius (mm), minimum signal, maximum signal in stored scan units.
WINDOWS = {
    ("ct", 17): (0.51, 75, 140),
    ("mr", 20): (0.48, 138, 260),
    ("ct", 33): (0.89, 143, 365),
    ("ct", 34): (0.86, 140, 350),
    ("ct", 57): (0.83, 145, 390),
    ("mr", 57): (0.83, 184, 390),
    ("ct", 58): (0.74, 103, 360),
    ("mr", 58): (0.74, 175, 360),
}
# Native half-open boxes with the two competing parent labels.
ORIGINS = {
    ("ct", 57): ([95, 192, 111], [108, 204, 126], 2, 25),
    ("mr", 57): ([168, 304, 93], [188, 320, 110], 2, 25),
    ("ct", 58): ([133, 91, 131], [149, 105, 150], 13, 14),
    ("mr", 58): ([226, 133, 115], [246, 152, 132], 13, 14),
}


def verified(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Input hash mismatch: {path}")
    return path


def load_inputs():
    meta = json.loads(verified(V1 / "manifest.json", V1_HASH).read_text())
    grid = json.loads(verified(GEOMETRY, meta["geometry_sha256"]).read_text())
    sources = json.loads((HERE.parents[1] / "findings/evidence/topcow012-atlas.json").read_text())[
        "sources"
    ]
    images = {}
    headers = {}
    old = {}
    tracks = {}
    for t in ("ct", "mr"):
        scan = nib.load(
            verified(grid[t]["scan"], sources[f"15692630/imagesTr/topcow_{t}_012_0000.nii.gz"])
        )
        images[t] = np.asarray(scan.dataobj)
        for key in ("provisional", "unassigned"):
            src = nib.load(verified(V1 / f"{t}-{key}.nii.gz", meta[t]["files"][key]))
            if src.shape != scan.shape or not np.array_equal(src.affine, scan.affine):
                raise ValueError("Grid mismatch")
            if key == "provisional":
                headers[t] = src
                old[t] = np.asarray(src.dataobj)
            else:
                tracks[t] = np.asarray(src.dataobj)
    return grid, images, headers, old, tracks


def arterial(a):
    return ((a >= 1) & (a <= 36)) | (a == 57) | (a == 58)


def audit(a, rank):
    mask = arterial(a)
    cc, n = ndi.label(mask, ndi.generate_binary_structure(3, rank))
    roots = np.unique(cc[:, :, 0][np.isin(a[:, :, 0], [23, 24, 35, 36])])
    missed = np.setdiff1d(np.arange(1, n + 1), roots)
    return {
        "components": int(n),
        "rootless": len(missed),
        "rootless_voxels": int(np.bincount(cc.ravel())[missed].sum()),
        "arterial_voxels": int(mask.sum()),
    }


def competing_paths(t, label, original, track, image):
    # Highest threshold preserving any face path across unlabeled gap voxels.
    # Original parent and candidate are seeds. Other labels are barriers.
    lo, hi, parent, rival = ORIGINS[t, label]
    box = tuple(map(slice, lo, hi))
    a = original[box]
    seed = track[box] == label - 56
    signal = image[box]
    levels = np.unique(signal[(a == 0) & ~seed])

    def score(k):
        left, right = 0, len(levels)
        while left < right:
            mid = (left + right) // 2
            reached = ndi.binary_propagation(seed, mask=((a == 0) & (signal >= levels[mid])) | seed)
            if np.any(ndi.binary_dilation(reached) & (a == k)):
                left = mid + 1
            else:
                right = mid
        if not left:
            raise ValueError("No path to parent in test box")
        return round(float(levels[left - 1]), 2)

    scores = {parent: score(parent), rival: score(rival)}
    if scores[parent] <= scores[rival]:
        raise ValueError("Ambiguous parent")
    return scores


def edit(t, k, kind, p, grid, images, old, tracks):
    a = old[t]
    v = images[t]
    u = tracks[t]
    if not np.all(np.sum(abs(np.diff(p, axis=0)), axis=1) == 1):
        raise ValueError("Broken witness")
    if np.any(p < 0) or np.any(p >= a.shape):
        raise ValueError("Out of bounds")
    if kind in ("step", "field-edge"):
        if not np.all(a[tuple(p[[0, -1]].T)] == k) or np.min(v[tuple(p[1:-1].T)]) < (
            70 if t == "ct" else 135
        ):
            raise ValueError("Unsupported short repair")
        return p[1:-1]
    if kind != "join" or a[tuple(p[0])] != {57: 2, 58: 13, 33: 4, 34: 6}.get(k, k):
        raise ValueError("Unexpected proximal class")
    if u[tuple(p[-1])] != k - 56 if k in LOCAL_IDS else a[tuple(p[-1])] != k:
        raise ValueError("Unexpected distal class")
    radius, cut, cap = WINDOWS[t, k]
    lo = p.min(0) - 5
    hi = p.max(0) + 6
    box = tuple(map(slice, lo, hi))
    x = np.argwhere((a[box] == 0) & (u[box] == 0)) + lo
    sig = v[tuple(x.T)]
    mat = grid[t]["mat"]
    d = cKDTree(transform(mat, p[1:-1])).query(transform(mat, x))[0]
    use = (d <= radius) & (sig >= cut) & (sig <= cap)
    if k in (33, 34):
        # Only MRA-labeled positions or reviewed center voxels with paired signal.
        q = transform(grid["mr"]["inv"], transform(mat, x)).T
        match = ndi.map_coordinates(old["mr"], q, order=0) == k
        paired = ndi.map_coordinates(images["mr"], q, order=1)
        use &= match | ((d == 0) & (paired > 110))
    allowed = np.zeros_like(a[box], bool)
    allowed[tuple((x[use] - lo).T)] = True
    seed = np.zeros_like(allowed)
    seed[tuple((p[1:-1] - lo).T)] = True
    if np.any(seed & ~allowed):
        raise ValueError("Corridor lacks native support")
    voxels = np.argwhere(ndi.binary_propagation(seed, mask=allowed)) + lo
    if k in LOCAL_IDS:
        candidate = u == k - 56
        # The held contour approaches SCA diagonally on CTA. Keep the ambiguous
        # two-voxel boundary outside the extended reference, leaving v1 intact.
        if k == 57 and t == "ct":
            candidate[102, 198, 115:117] = False
        voxels = np.vstack((voxels, np.argwhere(candidate)))
    return voxels


def build(out):
    if out.exists():
        raise FileExistsError(out)
    grid, images, headers, old, tracks = load_inputs()
    spec = HERE / "attachments.json"
    review = json.loads(spec.read_text())
    report = {
        "base_sha256": V1_HASH,
        "recipe_sha256": digest(spec),
        "status": "Provisional single-case reference. No independent clinical adjudication.",
        "extra_labels": LOCAL_IDS,
    }
    out.mkdir(mode=0o700, parents=True)
    for t, a in old.items():
        delta = np.zeros_like(a)
        changes = []
        for row in review:
            if row["scan"] != t:
                continue
            k = row["label"]
            p = np.asarray(row["route"])
            pts = edit(t, k, row["kind"], p, grid, images, old, tracks)
            coords = tuple(pts.T)
            if np.any(a[coords]) or np.any(delta[coords]):
                raise ValueError("Conflicting edit")
            delta[coords] = k
            record = {
                **row,
                "count": len(pts),
                "min_inside_route": round(float(np.min(images[t][tuple(p[1:-1].T)])), 2),
            }
            if k in LOCAL_IDS:
                record["parent_bottlenecks"] = competing_paths(t, k, a, tracks[t], images[t])
            changes.append(record)
        v2 = a + delta
        for row in changes:
            k = row["label"]
            if k not in LOCAL_IDS:
                continue
            zone = v2 == k
            if ndi.label(zone)[1] != 1:
                raise ValueError("Split side branch")
            touch = np.unique(v2[ndi.binary_dilation(zone, np.ones((3, 3, 3))) & ~zone])
            if set(touch) - {0} != {ORIGINS[t, k][2]}:
                raise ValueError("Spurious side-branch contact")
        if not np.array_equal(a == 1, v2 == 1):
            raise ValueError("Basilar mask changed")
        stats = {
            name: {str(n): audit(data, rank) for n, rank in [(6, 1), (26, 3)]}
            for name, data in [("v1", a), ("v2", v2)]
        }
        if any(
            r["rootless"] or r["components"] != (2 if t == "ct" else 1)
            for r in stats["v2"].values()
        ):
            raise ValueError("Unresolved component")
        files = {
            key: save(out, f"{t}-{key}", headers[t], data)
            for key, data in [
                ("v2", v2),
                ("added", delta),
                ("arteries", arterial(v2).astype(a.dtype)),
            ]
        }
        report[t] = {"connectivity": stats, "changes": changes, "files": files}
    (out / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
