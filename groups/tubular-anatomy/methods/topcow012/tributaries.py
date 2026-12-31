"""Replay the reviewed CTA tributary proposals for TopCoW 012. No reference edits."""

import argparse
import json
from itertools import groupby
from pathlib import Path

import nibabel as nib
import numpy as np
from connectivity import arterial, verified
from networks import GEOMETRY, V2, VENOUS_LINKS, venous
from refine import digest, save, transform
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

V3 = V2.parent / "cow-refine-v3/reference"
MANIFEST = "55bd3ac43c289a2ae12564a2c79ea055d670eec1087feaa6ada56442ffe92320"
LEDGER = Path(__file__).with_suffix(".json")
SCANS = {
    "ct": "fb7ce816c4dcff765179a2154b74d63fef7db649525fcfa4e26e0a583224ca70",
    "mr": "1aa532b6c76e0fdeba85eebed58951ef355e03aca26425755b69df3505341044",
}


def grow(row, labels, signal, smooth, added):
    """Keep only the face component around the edited path, within a native tube."""
    steps = dict(zip("IJKijk", np.vstack((np.eye(3), -np.eye(3))).astype(int), strict=True))
    start = np.array(row["start"])
    p = np.vstack((start, start + np.cumsum([steps[c] for c in row["steps"]], axis=0)))
    if np.any(p < 0) or np.any(p >= labels.shape) or labels[tuple(start)] != row["parent"]:
        raise ValueError("Invalid junction")
    if np.any(labels[tuple(p[1:].T)]) or signal[tuple(p[1:].T)].min() < 65:
        raise ValueError("Expected bright background on the proposed path")
    lo = np.maximum(0, p.min(0) - 6)
    box = tuple(map(slice, lo, p.max(0) + 7))
    a = signal[box]
    seed = np.zeros(a.shape, bool)
    seed[tuple((p[1:] - lo).T)] = True
    near = ndi.distance_transform_edt(~seed) <= row["radius"]
    # Growth is stricter than the thin reviewed track. Disallow spread into skull.
    keep = near & (a >= row["threshold"]) & (smooth[box] >= row["threshold"] - 8)
    keep &= ndi.maximum_filter(a, 5) < 440
    free = (labels[box] == 0) & (added[box] == 0)
    parts, _ = ndi.label((keep | seed) & free)
    end = parts[tuple(p[-1] - lo)]
    if not end or not np.all(parts[seed & free] == end):
        raise ValueError("Disconnected proposal")
    added[box][parts == end] = row["id"]
    # The two right posterior branches share the start of the same trunk.
    expected = [65, 66] if row["id"] == 66 else [row["id"]]
    if [k for k, _ in groupby(added[tuple(p[1:].T)])] != expected:
        raise ValueError("Unexpected shared stem")
    return p


def ancestry(labels, root):
    """Use the v3 vein contacts only, ending at the same confluence voxel."""
    p = np.argwhere(venous(labels))
    pairs = cKDTree(p).query_pairs(1.001, output_type="ndarray")
    ids = labels[tuple(p.T)]
    x, y = ids[pairs.T]
    keep = x == y
    for a, b in VENOUS_LINKS:
        keep |= ((x == a) & (y == b)) | ((y == a) & (x == b))
    graph = coo_matrix((np.ones(keep.sum()), pairs[keep].T), shape=(len(p), len(p)))
    index = {tuple(point): i for i, point in enumerate(p)}
    _, prev = dijkstra(
        graph.tocsr(), directed=False, indices=index[tuple(root)], return_predecessors=True
    )

    def trace(start):
        i = index[tuple(start)]
        path = []
        while i >= 0:
            path.append(p[i])
            i = prev[i]
        if not np.array_equal(path[-1], root):
            raise ValueError("Outside confluence component")
        return np.array(path[::-1])

    return trace


def mr_check(w, grid, image, tree):
    q = transform(grid["inv"], w)
    v = ndi.map_coordinates(image, q.T, order=1, output=float, cval=np.nan)
    inside = np.isfinite(v)
    return {
        "covered": int(inside.sum()),
        "maximum": round(float(np.nanmax(v)), 1) if inside.any() else None,
        "nearest_label_mm": round(float(tree.query(w[inside])[0].min()), 2)
        if inside.any()
        else None,
    }


def build(out):
    if out.exists():
        raise FileExistsError(out)
    grid = json.loads(verified(V2 / "geometry.json", GEOMETRY).read_text())
    files = json.loads(verified(V3 / "manifest.json", MANIFEST).read_text())["files"]
    src = {m: nib.load(verified(V3 / f"{m}-v3.nii.gz", files[m + "-v3"])) for m in SCANS}
    ct, mr = (np.asarray(src[m].dataobj) for m in SCANS)
    image, mri = (
        np.asarray(nib.load(verified(Path(grid[m]["scan"]), h)).dataobj) for m, h in SCANS.items()
    )
    nets = json.loads(verified(V3 / "networks.json", files["networks.json"]).read_text())
    trace = ancestry(ct, nets["ct"]["venous"]["routes"]["44"]["ijk"][0])
    smooth = ndi.gaussian_filter(image, 0.7)
    added = np.zeros_like(ct)
    tree = cKDTree(transform(grid["mr"]["mat"], np.argwhere(mr != 0)))
    ctree = cKDTree(transform(grid["ct"]["mat"], np.argwhere(arterial(ct))))
    rows = {}
    for row in json.loads(LEDGER.read_text()):
        k = row["id"]
        p = grow(row, ct, image, smooth, added)
        full = np.vstack((trace(p[0]), p[1:]))
        chain = [int(i) for i, _ in groupby((ct + added)[tuple(full.T)])]
        if len(set(chain)) != len(chain) or chain[0] != 44 or chain[-1] != k:
            raise ValueError("Unexpected route")
        w = transform(grid["ct"]["mat"], p)
        region = np.argwhere(added == k)
        xyz = transform(grid["ct"]["mat"], region)
        fits = [
            mr_check(q, grid["mr"], mri, tree)
            for q in (w, transform(np.linalg.inv(grid["alt"]), w))
        ]
        distance = float(ctree.query(xyz)[0].min())
        if distance < 2 or tree.query(xyz)[0].min() < 2:
            raise ValueError("Arterial proximity")
        rows[k] = {
            "name": row["name"],
            "parent": row["parent"],
            "voxels": len(region),
            "route": full.tolist(),
            "chain": chain,
            "junction": len(full) - len(p),
            "samples": len(p),
            "min_ct_artery_mm": round(distance, 2),
            "mr": fits,
        }
    if np.any(added[ct != 0]) or np.any(ndi.binary_dilation(arterial(ct)) & (added > 0)):
        raise ValueError("Reference overlap or arterial contact")
    out.mkdir(parents=True)
    record = {
        "status": "Exploratory only. Do not score.",
        "v3": MANIFEST,
        "ledger": digest(LEDGER),
        "scans": SCANS,
        "branches": rows,
        "files": {},
    }
    for name, data in (
        ("ct-proposals", added),
        ("ct-veins-with-proposals", np.where(venous(ct), ct, added)),
    ):
        record["files"][name] = save(out, name, src["ct"], data)
    (out / "routes.json").write_text(json.dumps(record, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
