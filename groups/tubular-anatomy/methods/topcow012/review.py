"""Post-freeze attribution and falsification checks. No new skeleton edges."""

import json
import sys
from itertools import pairwise, product
from pathlib import Path

import networkx as nx
import nibabel as nib
import numpy as np
from discover import SCANS, digest, source
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.graph import route_through_array

RECEIPT = "ca3f09cd2a02d42eba6888c7ab60a55330abab53e96ffc122041a7b5dfc11e64"
PRIOR = Path(__file__).resolve().parents[2] / "findings/evidence/topcow012-native.json"
# Post-hoc native sagittal maxima, ordered anterior upper, second upper, lower, neighbor.
PEAKS = {
    "ct": [[145, 158, 110], [145, 162, 111], [145, 166, 105], [145, 168, 99]],
    "mr": [[249, 243, 95], [249, 248, 97], [249, 255, 91], [249, 258, 86]],
}
NAMES = ["upper", "second", "lower", "neighbor"]
# Inclusive attribution boxes, not discovery ROIs.
BOXES = {
    "ct": {
        "posterior": ([129, 154, 99], [158, 174, 116]),
        "trunk": ([126, 155, 82], [150, 187, 112]),
        "left": ([146, 136, 100], [175, 167, 122]),
        "right": ([96, 132, 97], [130, 172, 127]),
        "acom": ([127, 116, 112], [151, 139, 127]),
    },
    "mr": {
        "posterior": ([220, 237, 80], [272, 271, 102]),
        "trunk": ([215, 238, 72], [261, 293, 99]),
        "left": ([248, 200, 83], [296, 256, 103]),
        "right": ([165, 200, 83], [222, 264, 111]),
        "acom": ([212, 175, 99], [258, 213, 115]),
    },
}


def load_scan(mod):
    path, _, _ = source(mod)
    img = nib.load(path)
    mask = path.parents[1] / "cow_seg_labelsTr" / f"topcow_{mod}_012.nii.gz"
    ref = nib.load(mask)
    if not np.allclose(img.affine, ref.affine) or img.shape != ref.shape:
        raise ValueError("grid mismatch")
    return (
        img.get_fdata(dtype=np.float32),
        np.array(img.header.get_zooms(), float),
        np.asarray(ref.dataobj),
        img.affine,
    )


def read_graph(path):
    data = json.loads(path.read_text())
    p = np.array(data["ijk"])
    graph = nx.Graph()
    graph.add_nodes_from(range(len(p)))
    for chain in data["chains"]:
        nx.add_path(graph, chain)
    assert [graph.degree(i) for i in range(len(p))] == data["degree"]
    return p, graph


def local(graph, p, box):
    lo, hi = box
    return graph.subgraph(np.where(((p >= lo) & (p <= hi)).all(1))[0]).copy()


def cut(mod, graph, p, lab, sp):
    """Do the halves of a crossing independently reach BA and Pcom labels?"""
    h = local(graph, p, BOXES[mod]["posterior"])
    peaks = np.array(PEAKS[mod])
    split = peaks[0, 0] - 0.5
    cross = [
        (u, v) if p[u, 0] < split else (v, u)
        for u, v in h.edges
        if (p[u, 0] < split) != (p[v, 0] < split)
    ]
    h.remove_edges_from(cross)
    found = {}
    for u, v in cross:
        dist = np.linalg.norm(((p[u] + p[v]) * 0.5 - peaks) * sp, axis=1)
        k = dist.argmin()
        if dist[k] > 1.05:
            continue
        a, b = [nx.node_connected_component(h, x) for x in [u, v]]
        sides = [1 in lab[list(a)], 9 in lab[list(b)]]
        name = NAMES[k]
        found.setdefault(name, []).append(
            {
                "cross": p[v].tolist(),
                "BA": sides[0],
                "Pcom": sides[1],
                "medial_tips": [p[x].tolist() for x in sorted(a) if graph.degree(x) == 1],
                "lateral_tips": [p[x].tolist() for x in sorted(b) if graph.degree(x) == 1],
            }
        )
    return found


def controls(mod, graph, p, lab):
    res = {}
    for key, (a, b) in {"left": (6, 3), "right": (4, 2), "acom": (11, 12)}.items():
        h = local(graph, p, BOXES[mod][key])
        res[key] = any({a, b} <= set(lab[list(c)]) for c in nx.connected_components(h))
    h = local(graph, p, BOXES[mod]["trunk"])
    low = BOXES[mod]["trunk"][0][2]
    res["near_crop_edge"] = any(
        np.min(p[list(c), 2]) <= low + 2
        and 1 in lab[list(c)]
        and np.max(p[list(c), 2]) >= (106 if mod == "ct" else 90)
        for c in nx.connected_components(h)
    )
    res["trunk"] = any(
        np.min(p[list(c), 2]) <= (90 if mod == "ct" else 79)
        and 1 in lab[list(c)]
        and np.max(p[list(c), 2]) >= (106 if mod == "ct" else 90)
        for c in nx.connected_components(h)
    )
    # Verify an actual local graph path from the caudal region through the junction.
    shaft = local(graph, p, BOXES[mod]["trunk"])
    joint = local(graph, p, BOXES[mod]["posterior"])
    res["shaft_to_pcom"] = any(
        9 in lab[list(nodes)]
        and 1 in lab[list(nodes)]
        and any(x in shaft and p[x, 2] <= (90 if mod == "ct" else 79) for x in nodes)
        for nodes in nx.connected_components(nx.compose(shaft, joint))
    )
    return res


def previous(v, sp, rec):
    """Replay the pinned guided path for comparison only."""
    p = np.array(rec["anchors"])
    r = rec["radius"]
    lo = p.min(0) - np.ceil(r / sp).astype(int)
    hi = p.max(0) + np.ceil(r / sp).astype(int) + 1
    a = v[tuple(map(slice, lo, hi))]
    tree = cKDTree(np.concatenate([np.linspace(i, j, 100) for i, j in pairwise(p)]) * sp)
    d = tree.query((np.indices(a.shape).reshape(3, -1).T + lo) * sp)[0].reshape(a.shape)
    cost = np.where(
        (d <= r) & (a >= rec["floor26"] - 0.5),
        (np.max(a) / np.maximum(a, 1)) ** 2 + 0.15 * d**2,
        np.inf,
    )
    path, _ = route_through_array(cost, tuple(p[0] - lo), tuple(p[-1] - lo))
    return np.array(path) + lo


def widths(v, sp, mod):
    # Apparent sagittal half-height spans at native local maxima, no diameter correction.
    out = {}
    for name, center in zip(NAMES, PEAKS[mod], strict=True):
        i, j, k = center
        peak = float(v[i, j, k])
        if peak < 100:
            continue
        r = np.arange(0.02, 2.51, 0.02)
        theta = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        yz = np.array(
            [j + np.outer(np.cos(theta), r) / sp[1], k + np.outer(np.sin(theta), r) / sp[2]]
        )
        profile = ndi.map_coordinates(v[i], yz, order=1)
        half = (peak + (30 if mod == "ct" else 75)) / 2
        below = profile < half
        radii = np.where(below.any(1), r[np.argmax(below, axis=1)], np.nan)
        span = radii[:36] + radii[36:]
        out[name] = {
            "peak": round(peak),
            "width_mm": round(float(np.nanmedian(span)), 2),
            "valid": int(np.isfinite(span).sum()),
        }
    return out


def scenarios():
    rows = []
    for trunk, upper, lower, acom, a1 in product((False, True), repeat=5):
        g = nx.Graph()
        g.add_edges_from([("R", "RA"), ("LA", "A2"), ("J", "I"), ("I", "M1")])
        g.add_nodes_from(["source", "tip"])
        for yes, u, v in [
            (trunk, "source", "tip"),
            (upper or lower, "tip", "J"),
            (acom, "RA", "LA"),
            (a1, "LA", "I"),
        ]:
            if yes:
                g.add_edge(u, v)
        reach = [nx.has_path(g, x, y) for x in ["R", "tip", "source"] for y in ["M1", "A2"]]
        link = upper or lower
        assert reach == [
            acom and a1,
            acom,
            link,
            link and a1,
            trunk and link,
            trunk and link and a1,
        ]
        rows.append([trunk, upper, lower, acom, a1, *reach])
    return rows


def trunk_check(v, mod):
    """Check unthinned components across two axial levels, independent of skeleton ends."""
    lo, hi = BOXES[mod]["trunk"]
    sub = v[tuple(map(slice, lo, np.add(hi, 1)))]
    first, last = (82, 106) if mod == "ct" else (72, 90)

    def spans(t):
        lab, _ = ndi.label(sub >= t, ndi.generate_binary_structure(3, 1))
        return bool(
            (set(np.unique(lab[:, :, first - lo[2]])) & set(np.unique(lab[:, :, last - lo[2]])))
            - {0}
        )

    return {str(t): spans(t) for t in SCANS[mod][2]}


def mapped_trunk(folder):
    """Audit the missing signal along the frozen MR shaft (never used for extraction)."""
    v, _sp, _, aff = load_scan("ct")
    mr_aff = nib.load(source("mr")[0]).affine
    fit = json.loads(Path("docs/evidence/br030-adjudication.json").read_text())
    mat = np.linalg.inv(aff) @ np.array(fit["mra_to_ct_ras_matrix"]) @ mr_aff
    p, g = read_graph(folder / "mr-native-185.json")
    h = local(g, p, BOXES["mr"]["trunk"])
    shaft = p[sorted(max(nx.connected_components(h), key=len))]
    xyz = shaft[
        (shaft[:, 2] <= 90) & (shaft[:, 2] >= 76) & (shaft[:, 0] >= 230) & (shaft[:, 0] <= 241)
    ]
    q = nib.affines.apply_affine(mat, xyz)
    out = {}
    for k in range(87, 101):
        x, y = np.rint(q[np.argmin(abs(q[:, 2] - k)), :2]).astype(int)
        out[k] = [
            int(x),
            int(y),
            round(float(v[x - 4 : x + 5, y - 4 : y + 5, k].max())),
            round(float(v[x - 8 : x + 9, y - 8 : y + 9, k].max())),
        ]
    return out


def review(folder):
    receipt = folder / "freeze.json"
    if digest(receipt) != RECEIPT:
        raise ValueError("unexpected freeze")
    files = json.loads(receipt.read_text())
    for entry in files.values():
        for name, sha in entry["files"].items():
            if digest(folder / name) != sha:
                raise ValueError(name)
    prior = json.loads(PRIOR.read_text())
    for name, sha in prior["source_sha256"].items():
        if digest(Path(name)) != sha:
            raise ValueError(name)
    out = {}
    for mod in SCANS:
        v, sp, labels, _ = load_scan(mod)
        paths = {
            k: previous(v, sp, prior["paths"][mod][k])
            for k in ["L-P1", "Lower", "L-Pcom", "R-Pcom?", "Acom"]
        }
        tests = {}
        for name in files[mod]["files"]:
            p, g = read_graph(folder / name)
            lab = labels[tuple(np.rint(p).astype(int).T)]
            tree = cKDTree(p * sp)
            match = {
                k: round(float((tree.query(q * sp)[0] <= 1).mean()), 3) for k, q in paths.items()
            }
            tests[name] = {
                "controls": controls(mod, g, p, lab),
                "cut": cut(mod, g, p, lab, sp),
                "within_mm": match,
            }
        out[mod] = {"widths": widths(v, sp, mod), "tests": tests, "unthinned": trunk_check(v, mod)}
    out["ct"]["shaft"] = mapped_trunk(folder)
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = review(folder)
    (folder.parent / "audit.json").write_text(json.dumps(result, indent=2))
    (folder.parent / "states.json").write_text(json.dumps(scenarios()))
    for mod, d in result.items():
        print(mod, d["widths"])
        for name, res in d["tests"].items():
            print(
                name,
                *[int(x) for x in res["controls"].values()],
                *[
                    ",".join(
                        ("B" if r["BA"] else "-") + ("P" if r["Pcom"] else "-")
                        for r in res["cut"].get(k, [])
                    )
                    or "."
                    for k in NAMES
                ],
                *res["within_mm"].values(),
            )
