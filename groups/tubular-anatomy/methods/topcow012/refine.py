"""Replay the selected case 012 edits. Never modify or replace the release files."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

# Target, arterial class, opposite-scan guide, inclusive station interval.
EXTENSIONS = [
    ("ct", 19, 1, 91, 142),
    ("ct", 20, 0, 0, 90),
    ("mr", 5, 0, 110, 160),
    ("mr", 7, 0, 90, 166),
]

# Review-only native waypoints from bright components outside both label sets.
# Truncate before ambiguous junctions. IDs 1 and 2 are local to a separate file.
UNASSIGNED = [
    (
        "mr",
        [
            (176, 314, 99),
            (178, 315, 97),
            (180, 317, 95),
            (181, 319, 94),
            (181, 321, 94),
            (181, 325, 93),
            (180, 329, 93),
            (181, 333, 92),
            (179, 337, 92),
            (177, 341, 91),
            (174, 345, 90),
            (170, 348, 90),
            (166, 350, 92),
            (162, 350, 93),
            (159, 349, 94),
        ],
    ),
    (
        "ct",
        [
            (144, 80, 140),
            (143, 81, 138),
            (142, 83, 137),
            (141, 85, 135),
            (140, 87, 134),
            (138, 89, 134),
            (138, 91, 134),
            (138, 93, 133),
            (138, 95, 134),
            (137, 96, 136),
        ],
    ),
]


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def transform(matrix, points):
    a = np.asarray(matrix)
    return np.einsum("...j,ij->...i", points, a[:3, :3]) + a[:3, 3]


def guides(data):
    tracks = {}
    for target, label, j, first, last in EXTENSIONS:
        source = "mr" if target == "ct" else "ct"
        points = data[source]["paths"][str(label)][j][first : last + 1]
        if len(points) != last - first + 1:
            raise ValueError("Guide changed")
        tracks[label] = (source, np.array(points))
    for n, (source, points) in enumerate(UNASSIGNED, 1):
        world = transform(data[source]["mat"], points)
        tracks[56 + n] = (
            source,
            np.vstack(
                [np.linspace(a, b, 12, endpoint=False) for a, b in itertools.pairwise(world)]
                + [world[-1]]
            ),
        )
    return tracks


def candidate(image, labels, grid, track, label, threshold, radius):
    """Use a search corridor only. Select voxels in the native array."""
    ijk = transform(grid["inv"], track)
    lo = np.floor(ijk.min(0)).astype(int) - 9
    hi = np.ceil(ijk.max(0)).astype(int) + 10
    if np.any(lo < 0) or np.any(hi > labels.shape):
        raise ValueError("Crop outside field of view")
    box = tuple(map(slice, lo, hi))
    raw = image[box]
    original = labels[box]
    voxels = np.argwhere((original == 0) & (raw >= threshold))
    distance = cKDTree(track).query(transform(grid["mat"], voxels + lo))[0]
    keep = np.zeros(original.shape, dtype=bool)
    keep[tuple(voxels[distance <= radius].T)] = True
    if label <= 56:
        keep = ndi.binary_propagation(ndi.binary_dilation(original == label) & keep, mask=keep)
    components, n = ndi.label(keep)
    if not n:
        raise ValueError("No connected support")
    chosen = components == 1 + np.argmax(np.bincount(components.ravel())[1:])
    around = ndi.binary_dilation(chosen, np.ones((3, 3, 3), bool)) & ~chosen
    contact = sorted(int(k) for k in np.unique(original[around]) if k)
    if label <= 56 and contact != [label]:
        raise ValueError(f"Unexpected neighbor {contact}")
    background = raw[around & (original == 0)]
    points = np.argwhere(chosen) + lo
    return points, {
        "count": len(points),
        "low": points.min(0).tolist(),
        "high": points.max(0).tolist(),
        "threshold": threshold,
        "median": float(np.median(raw[chosen])),
        "shell_median": float(np.median(background)),
        "neighbors26": contact,
    }


def save(out, name, src, array):
    path = out / (name + ".nii.gz")
    result = nib.Nifti1Image(array, src.affine, src.header.copy())
    nib.save(result, path)
    check = nib.load(path)
    if not np.array_equal(np.asarray(check.dataobj), array) or not np.array_equal(
        check.affine, src.affine
    ):
        raise ValueError("Mask round trip failed")
    return digest(path)


def replay(geometry, out):
    if out.exists():
        raise FileExistsError(out)
    if digest(geometry) != "62ca5a2599f47685784ecdbfc4a271fe1cc06c26d9a0ce636481e663ff185f26":
        raise ValueError("Use the pinned TopCoW 012 rig geometry")
    data = json.loads(geometry.read_text())
    receipt = json.loads(
        (Path(__file__).resolve().parents[2] / "findings/evidence/topcow012-atlas.json").read_text()
    )
    tracks = guides(data)
    report = {
        "geometry_sha256": digest(geometry),
        "status": "provisional, single-pair, reference-assisted, no clinical adjudication",
    }
    for t in ("ct", "mr"):
        grid = data[t]
        for field, version, suffix in [
            ("scan", "15692630/imagesTr", "_0000"),
            ("mask", "25041249/labelsTr_TB56", ""),
        ]:
            if (
                digest(grid[field])
                != receipt["sources"][f"{version}/topcow_{t}_012{suffix}.nii.gz"]
            ):
                raise ValueError("Source mismatch")
        src = nib.load(grid["mask"])
        labels = np.asarray(src.dataobj)
        scan = nib.load(grid["scan"])
        if not np.array_equal(scan.affine, src.affine) or scan.shape != src.shape:
            raise ValueError("Grid differs")
        raw = np.asarray(scan.dataobj)
        delta = np.zeros_like(labels)
        review = np.zeros_like(labels)
        sensitive = np.zeros_like(labels)
        records = {}
        for label, (source, track) in tracks.items():
            if source == t and label <= 56:
                continue
            named = label <= 56
            threshold = (95 if t == "ct" else 112) if named else (105 if t == "ct" else 152)
            radius = 1.15 if named else 1.0
            pts, row = candidate(raw, labels, grid, track, label, threshold, radius)
            coords = tuple(pts.T)
            if (
                np.any(delta[coords])
                or np.any(review[coords])
                or np.any(sensitive[coords])
                or np.any(labels[coords])
            ):
                raise ValueError("Overwrite")
            # The left M1 continuation falls from 335 to 18 voxels at 115.
            if label == 7:
                sensitive[coords] = label
                row["layer"] = "sensitive"
            elif named:
                row["layer"] = "added"
                delta[coords] = label
            else:
                row["layer"] = "unassigned"
                review[coords] = label - 56
            row["sensitivity"] = {}
            step = 5 if t == "ct" else 3
            for th in [threshold - step, threshold + step]:
                alt, _ = candidate(raw, labels, grid, track, label, th, radius)
                row["sensitivity"][str(th)] = len(alt)
            records[grid["name"][str(label)] if named else f"review-{label - 56}"] = row
        revised = labels.copy()
        revised[delta > 0] = delta[delta > 0]
        if not out.exists():
            out.mkdir(mode=0o700, parents=True)
        report[t] = {
            "regions": records,
            "files": {
                key: save(out, f"{t}-{key}", src, volume)
                for key, volume in [
                    ("provisional", revised),
                    ("added", delta),
                    ("unassigned", review),
                    *([("sensitive", sensitive)] if t == "mr" else []),
                ]
            },
        }
    (out / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    replay(args.geometry, args.out)
