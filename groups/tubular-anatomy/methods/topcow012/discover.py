"""Freeze native-image skeletons before anatomical review. Run from repository root."""

import hashlib
import json
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize

SCANS = {
    "ct": ("br030-vessel-geometry/sources", [135, 145, 118], range(100, 226, 25)),
    "mr": ("br025-vessel-curation", [235, 215, 102], range(145, 246, 20)),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(mod):
    folder, center, levels = SCANS[mod]
    path = (
        Path("runs")
        / folder
        / "TopCoW2024_Data_Release"
        / "imagesTr"
        / f"topcow_{mod}_012_0000.nii.gz"
    )
    return path, np.array(center), list(levels)


def chains(points):
    """Trace each undirected 26-neighbor edge once, including isolated cycles."""
    adj = [set() for _ in points]
    for i, j in cKDTree(points).query_pairs(1.74):
        adj[i].add(j)
        adj[j].add(i)
    deg = list(map(len, adj))
    paths = []
    for i in sorted(range(len(points)), key=lambda x: deg[x] == 2):
        while adj[i]:
            path = [i]
            while adj[path[-1]]:
                u = path[-1]
                v = min(adj[u])
                adj[u].remove(v)
                adj[v].remove(u)
                path.append(v)
                if deg[v] != 2:
                    break
            paths.append(path)
    assert 2 * sum(len(p) - 1 for p in paths) == sum(deg)
    return deg, paths


def extract(v, step, origin, level):
    # No gap closure, endpoint seed, largest-tree selection or label.
    labels, _ = ndi.label(v >= level, np.ones((3, 3, 3)))
    sizes = np.bincount(labels.ravel())
    keep = sizes >= 8
    keep[0] = False
    pts = np.argwhere(skeletonize(keep[labels], method="lee"))
    degree, paths = chains(pts)
    return {"ijk": (pts * step + origin).round(5).tolist(), "degree": degree, "chains": paths}


def freeze(out):
    out.mkdir(parents=True, exist_ok=False)
    meta = {}
    for mod in SCANS:
        path, c, levels = source(mod)
        image = nib.load(path)
        spacing = np.array(image.header.get_zooms(), dtype=float)
        r = np.rint([34, 31, 18] / spacing).astype(int)
        slab = image.get_fdata(dtype=np.float32)[tuple(map(slice, c - r, c + r + 1))]
        files = {}
        for grid, step in [("native", np.ones(3)), ("iso", 0.35 / spacing)]:
            shape = np.floor((np.array(slab.shape) - 1) / step).astype(int) + 1
            v = ndi.affine_transform(slab, np.diag(step), output_shape=tuple(shape), order=1)
            for t in levels:
                f = out / f"{mod}-{grid}-{t}.json"
                f.write_text(json.dumps(extract(v, step, c - r, t), separators=(",", ":")))
                files[f.name] = digest(f)
        meta[mod] = {
            "input": str(path),
            "sha256": digest(path),
            "center": c.tolist(),
            "radius": r.tolist(),
            "levels": levels,
            "files": files,
        }
    receipt = out / "freeze.json"
    receipt.write_text(json.dumps(meta, indent=2) + "\n")
    print(digest(receipt))


if __name__ == "__main__":
    freeze(Path(sys.argv[1]))
