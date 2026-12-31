"""TopCoW 012 v3: keep scan-native arterial and venous graphs disjoint."""

import argparse
import itertools
import json
from collections import Counter
from pathlib import Path

import nibabel as nib
import numpy as np
from connectivity import arterial, verified
from refine import digest, save, transform
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

V2 = Path(".artifacts/cow-refine-v2")
GEOMETRY = "776286155d018ba7b1303ac86834a0ff4610aca8e03c8b01e04f288a9048461f"
MANIFEST = "3e4276c9423650b1ee0067433bbe9dd2c57c1bf6e254c0f2739a05b39a782ba7"
# Contacts used for undirected route review, independent of actual flow.
VENOUS_LINKS = {
    (37, 38),
    (37, 39),
    (37, 40),
    (37, 41),
    (37, 42),
    (38, 44),
    (43, 44),
    (44, 45),
    (44, 46),
    (45, 47),
    (46, 48),
}


# Case 012 review choices, not a template for other patients. For example,
# require the Acom label for communication across the anterior territories.
ARTERIAL_LINKS = {
    (1, 2),
    (1, 3),
    (1, 23),
    (1, 24),
    (1, 25),
    (1, 26),
    (1, 27),
    (1, 28),
    (23, 29),
    (24, 30),
    (2, 21),
    (2, 57),
    (3, 22),
    (3, 9),
    (6, 9),
    (4, 5),
    (4, 11),
    (4, 33),
    (4, 35),
    (6, 7),
    (6, 12),
    (6, 32),
    (6, 34),
    (6, 36),
    (10, 11),
    (10, 12),
    (11, 13),
    (12, 14),
    (13, 58),
    (5, 17),
    (7, 19),
    (17, 18),
    (19, 20),
}


def venous(a):
    return (a >= 37) & (a <= 48)


def network(array, kind, spacing):
    """One node per face-connected piece of each label. Retain contact provenance."""
    pt = np.argwhere(arterial(array) if kind == "arterial" else venous(array))
    labels = array[tuple(pt.T)]
    pairs = cKDTree(pt).query_pairs(1.001, output_type="ndarray")
    left, right = pairs.T
    different = labels[left] != labels[right]

    def graph(ij, costs):
        return coo_matrix((costs, ij.T), shape=(len(pt),) * 2).tocsr()

    equal = pairs[~different]
    count, component = connected_components(graph(equal, np.ones(len(equal))), directed=False)
    _, indices, sizes = np.unique(component, return_index=True, return_counts=True)
    nodes = [
        {
            "id": i,
            "class": int(labels[indices[i]]),
            "voxels": int(sizes[i]),
            "anchor": pt[indices[i]].tolist(),
        }
        for i in range(count)
    ]
    junctions = Counter(
        tuple(sorted((int(component[i]), int(component[j])))) for i, j in pairs[different]
    )
    links = VENOUS_LINKS if kind == "venous" else ARTERIAL_LINKS
    edges = []
    excluded = []
    for (i, j), faces in sorted(junctions.items()):
        classes = tuple(sorted([nodes[i]["class"], nodes[j]["class"]]))
        row = {"nodes": [i, j], "classes": list(classes), "faces": faces}
        if classes not in links:
            excluded.append(row)
        else:
            edges.append(row)
    keep = np.ones(len(pairs), bool)
    for ix in np.flatnonzero(different):
        keep[ix] = tuple(sorted((int(labels[left[ix]]), int(labels[right[ix]])))) in links
    if kind == "venous" and {tuple(e["classes"]) for e in edges} != VENOUS_LINKS:
        raise ValueError("Venous contact pattern changed")
    # Prefer fewer class transitions over stair-step shortcuts through adjacent labels.
    # Path costs are only for navigation, never used as measured vessel lengths.
    penalty = len(pt) * float(max(spacing)) + 1
    length = np.linalg.norm((pt[left] - pt[right]) * spacing, axis=1)
    g = graph(pairs[keep], length[keep] + penalty * different[keep])
    roots = (
        np.flatnonzero((pt[:, 2] == 0) & np.isin(labels, [23, 24, 35, 36]))
        if kind == "arterial"
        else np.flatnonzero(labels == 44)
    )
    if not len(roots):
        raise ValueError("No network anchor")
    # A central voxel in the confluence provides one common venous endpoint.
    if kind == "venous":
        roots = roots[[np.argmin(np.linalg.norm(pt[roots] - pt[roots].mean(0), axis=1))]]
    dist, prev, _ = dijkstra(
        g, directed=False, indices=roots, min_only=True, return_predecessors=True
    )
    if kind == "arterial" and not np.isfinite(dist).all():
        raise ValueError("Unrooted arterial component")
    for node in nodes:
        node["reachable"] = bool(np.isfinite(dist[indices[node["id"]]]))
    routes = {}
    for k in np.unique(labels):
        choices = np.flatnonzero((labels == k) & np.isfinite(dist))
        if not len(choices):
            raise ValueError("Class cannot reach its anchor")
        choices = choices[dist[choices] < (int(dist[choices].min() / penalty) + 1) * penalty]
        idx = choices[np.argmax(dist[choices])]
        path = []
        while idx >= 0:
            path.append(int(idx))
            idx = prev[idx]
        path.reverse()
        chain = [int(j) for j, _ in itertools.groupby(labels[path])]
        if len(set(chain)) != len(chain):
            raise ValueError(f"Repeated labels in {chain}")
        routes[int(k)] = {"chain": chain, "ijk": pt[path].tolist()}
    return {
        "nodes": nodes,
        "edges": edges,
        "excluded_contacts": excluded,
        "routes": routes,
        "unreachable_voxels": int(sum(~np.isfinite(dist))),
    }


def venous_candidates(ct, mr, image, grid):
    """Use the full CTA fit to locate review windows, then require native MRA support."""
    src = np.argwhere(venous(ct))
    ids = ct[tuple(src.T)]
    arterial_tree = cKDTree(transform(grid["mr"]["mat"], np.argwhere(arterial(mr))))
    evidence = {}
    out = np.zeros_like(mr)
    for k in range(37, 49):
        q = transform(grid["mr"]["inv"], transform(grid["ct"]["mat"], src[ids == k]))
        lo = np.maximum(0, np.floor(q.min(0)).astype(int) - 3)
        hi = np.minimum(mr.shape, np.ceil(q.max(0)).astype(int) + 3)
        sl = tuple(map(slice, lo, hi))
        x = np.argwhere(mr[sl] == 0) + lo
        world = transform(grid["mr"]["mat"], x)
        match = ndi.map_coordinates(ct, transform(grid["ct"]["inv"], world).T, order=0) == k
        x = x[match]
        separation = arterial_tree.query(world[match])[0]
        values = image[tuple(x.T)]
        counts = {}
        for cutoff in (130, 145, 160):
            foreground = np.zeros(hi - lo, bool)
            foreground[tuple((x[(values >= cutoff) & (separation > 1)] - lo).T)] = True
            cc, n = ndi.label(foreground)
            size = np.bincount(cc.ravel())[1:]
            counts[cutoff] = int(max(size, default=0))
            if cutoff == 145 and n and counts[cutoff] >= 500:
                out[sl][cc == (1 + size.argmax())] = k
        evidence[k] = {"position_samples": len(x), "largest_native_components": counts}
    if set(np.unique(out)) != {0, 38, 47, 48} or np.any(mr[out > 0]):
        raise ValueError("Unexpected MRA candidates")
    return out, evidence


def build(out):
    if out.exists():
        raise FileExistsError(out)
    grid = json.loads(verified(V2 / "geometry.json", GEOMETRY).read_text())
    info = json.loads(verified(V2 / "reference/manifest.json", MANIFEST).read_text())
    atlas = json.loads(
        (Path(__file__).resolve().parents[2] / "findings/evidence/topcow012-atlas.json").read_text()
    )
    src = {}
    arrays = {}
    graphs = {}
    for t in ["ct", "mr"]:
        src[t] = nib.load(verified(V2 / f"reference/{t}-v2.nii.gz", info[t]["files"]["v2"]))
        a = np.asarray(src[t].dataobj)
        arrays[t] = a
        graphs[t] = {"arterial": network(a, "arterial", src[t].header.get_zooms())}
    ct, mr = arrays["ct"], arrays["mr"]
    if np.any(venous(mr)) or set(np.unique(ct[venous(ct)])) != set(range(37, 49)):
        raise ValueError("Unexpected label scope")
    graphs["ct"]["venous"] = network(ct, "venous", src["ct"].header.get_zooms())
    # Do not turn accidental artery-vein contact into edges.
    contacts = Counter()
    for axis in range(3):
        b = np.moveaxis(ct, axis, 0)
        for x, y in [(b[1:], b[:-1]), (b[:-1], b[1:])]:
            mask = arterial(x) & venous(y)
            contacts.update(zip(x[mask].tolist(), y[mask].tolist(), strict=True))
    graphs["ct"]["excluded_artery_vein_contacts"] = [
        {"classes": [x, y], "faces": n} for (x, y), n in sorted(contacts.items())
    ]
    scan = nib.load(
        verified(
            grid["mr"]["scan"], atlas["sources"]["15692630/imagesTr/topcow_mr_012_0000.nii.gz"]
        )
    )
    if scan.shape != mr.shape or not np.array_equal(scan.affine, src["mr"].affine):
        raise ValueError("MRA grid differs")
    candidate, evidence = venous_candidates(ct, mr, np.asarray(scan.dataobj), grid)
    out.mkdir(mode=0o700, parents=True)
    files = {}
    for t, a in arrays.items():
        files[t + "-v3"] = save(out, t + "-v3", src[t], a)
        files[t + "-arteries"] = save(out, t + "-arteries", src[t], np.where(arterial(a), a, 0))
    files["ct-veins"] = save(out, "ct-veins", src["ct"], np.where(venous(ct), ct, 0))
    files["mr-candidates"] = save(out, "mr-candidates", src["mr"], candidate)
    for fname, content in [("networks", graphs), ("labels", grid["ct"]["name"])]:
        path = out / (fname + ".json")
        path.write_text(json.dumps(content, separators=(",", ":")) + "\n")
        files[path.name] = digest(path)
    report = {
        "base": MANIFEST,
        "geometry": GEOMETRY,
        "status": "Provisional. Arterial identity retained. Only CTA has venous labels. MRA candidates excluded from reference and scoring.",
        "files": files,
        "mr_screen": evidence,
    }
    (out / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
