"""Build the private TopCoW 012 inspector from hash-pinned native sources."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

import networkx as nx
import nibabel as nib
import numpy as np
import vtk
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage import measure, morphology
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[2] / "findings/evidence/topcow012-atlas.json"


def verify(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Source hash mismatch: {path}")
    return path


def sources(receipt):
    inventory = verify(Path("runs/topcow012-atlas/inventory.json"), receipt["inventory_sha256"])
    records = json.loads(inventory.read_text())

    def source(key):
        version, member = key.split("/", 1)
        (entry,) = (
            e for e in records if str(e["id"]) == version and e["member"].endswith("/" + member)
        )
        return verify(Path(entry["path"]), entry["sha256"])

    return source


def graph(source, m):
    reader = vtk.vtkXMLPolyDataReader()
    reader.SetFileName(str(source(f"17358162/cow_graphs/topcow_{m}_012.vtp")))
    reader.Update()
    poly = reader.GetOutput()
    edges = vtk_to_numpy(poly.GetLines().GetConnectivityArray()).reshape(-1, 2)
    labels = vtk_to_numpy(poly.GetCellData().GetArray("labels"))
    nodes = json.loads(source(f"17358162/cow_nodes/topcow_{m}_012.json").read_text())
    return {
        "nodes": nodes,
        "points": vtk_to_numpy(poly.GetPoints().GetData()).copy(),
        "lines": np.column_stack((edges, labels)).tolist(),
    }


def mask_runs(mask):
    # Each pair stores a starting voxel, then a 16-bit class and 16-bit run length.
    flat = mask.ravel(order="F")
    ix = np.r_[0, np.flatnonzero(flat[1:] != flat[:-1]) + 1, len(flat)]
    keep = flat[ix[:-1]] > 0
    start = ix[:-1][keep]
    length = np.diff(ix)[keep]
    if max(length) >= 65536:
        raise ValueError("Mask run exceeds encoding")
    return encode(
        np.column_stack((start, length + flat[start].astype("int64") * 65536)).astype("<u4")
    )


def xf(mat, p):
    return np.einsum("ij,...j->...i", mat[:3, :3], p) + mat[:3, 3]


def rigid(x, y):
    u, _, vt = np.linalg.svd((x - x.mean(0)).T @ (y - y.mean(0)))
    rot = vt.T @ np.diag([1, 1, np.linalg.det(vt.T @ u.T)]) @ u.T
    f = np.eye(4)
    f[:3, :3] = rot
    f[:3, 3] = y.mean(0) - rot @ x.mean(0)
    return f


def encode(x):
    return base64.b64encode(x.tobytes()).decode()


def surface(a, o, mat):
    v, f, _, _ = measure.marching_cubes(np.pad(a.astype("uint8"), 1), 0.5, allow_degenerate=False)
    v = xf(mat, v + o - 1)
    p = vtk.vtkPoints()
    p.SetData(numpy_to_vtk(v, deep=True))
    cell = vtk.vtkCellArray()
    cell.SetData(3, numpy_to_vtkIdTypeArray(f.astype(np.int64).flatten(), deep=True))
    poly = vtk.vtkPolyData()
    poly.SetPoints(p)
    poly.SetPolys(cell)
    smooth = vtk.vtkWindowedSincPolyDataFilter()
    smooth.SetInputData(poly)
    smooth.SetNumberOfIterations(16)
    smooth.SetPassBand(0.06)
    smooth.NormalizeCoordinatesOn()
    smooth.BoundarySmoothingOff()
    smooth.FeatureEdgeSmoothingOff()
    smooth.Update()
    dec = vtk.vtkQuadricDecimation()
    dec.SetInputData(smooth.GetOutput())
    dec.SetTargetReduction(0.68)
    dec.Update()
    poly = dec.GetOutput()
    pts = vtk_to_numpy(poly.GetPoints().GetData())
    tri = vtk_to_numpy(poly.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    assert np.isfinite(pts).all() and len(pts) < 65536
    return [encode(np.rint(pts * 100).astype("<i2")), encode(tri.astype("<u2"))]


def resample(p, scale=0.25, sigma=0.42):
    p = np.array(p)
    if len(p) < 2:
        return []
    dif = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    if dif[-1] < 0.3:
        return []
    step = np.linspace(0, dif[-1], max(5, int(np.ceil(dif[-1] / scale)) + 1))
    u = np.array([np.interp(step, dif, k) for k in p.T]).T
    if sigma > 0:
        u = ndi.gaussian_filter1d(u, sigma / (step[1] - step[0]), axis=0, mode="nearest")
    u[0] = p[0]
    u[-1] = p[-1]
    return u.round(4).tolist()


def guides(a, o, mat, label):
    # No joining across components. Trace the longitudinal medial paths in each component.
    sk = morphology.skeletonize(a, method="lee")
    q = np.argwhere(sk)
    if not len(q):
        return []
    p = xf(mat, q + o)
    g = nx.Graph()
    g.add_nodes_from(range(len(p)))
    for i, j in sorted(cKDTree(q).query_pairs(1.74)):
        g.add_edge(i, j, weight=np.linalg.norm(p[i] - p[j]))
    paths = []
    for cc in nx.connected_components(g):
        if len(cc) < 2:
            continue
        sg = g.subgraph(cc)

        # Break the component at branch points by retaining off-trunk paths separately.
        def far(node, sg=sg):
            return max(nx.single_source_dijkstra_path_length(sg, node).items(), key=lambda t: t[1])[
                0
            ]

        first = far(min(cc))
        last = far(first)
        main = nx.shortest_path(sg, first, last, weight="weight")
        if label in (1, 23, 24, 35, 36) and p[first, 2] > p[last, 2]:
            main = main[::-1]
        if label not in (1, 23, 24, 35, 36) and np.linalg.norm(p[first]) > np.linalg.norm(p[last]):
            main = main[::-1]
        paths.append(p[main])
        known = set(main)
        # Keep longer offshoots accessible from a pick on a distal branch.
        while len(known) < len(cc):
            lengths, tracks = nx.multi_source_dijkstra(sg, known, weight="weight")
            tip = max(lengths, key=lengths.get)
            if lengths[tip] < 2:
                break
            paths.append(p[tracks[tip]])
            known.update(tracks[tip])

    def length(p):
        return np.linalg.norm(np.diff(p, axis=0), axis=1).sum()

    return [t for pp in sorted(paths, key=length, reverse=True) if (t := resample(pp))]


def p1(g, mat):
    gg = nx.Graph()
    gg.add_edges_from((a, b) for a, b, label in g["lines"] if label == 3)
    pts = xf(mat, g["points"])
    end = g["nodes"]["3"]["Pcom bifurcation"][0]["id"]
    paths = [
        p for z in g["nodes"]["3"]["BA boundary"] for p in nx.all_simple_paths(gg, z["id"], end)
    ]
    if len(paths) != 3:
        raise ValueError("Unexpected left P1 topology")
    return [resample(pts[p], 0.12, 0.12) for p in paths]


def generate(m, source, world, graph_data, grades, names):
    f = source(f"15692630/imagesTr/topcow_{m}_012_0000.nii.gz")
    lab = source(f"25041249/labelsTr_TB56/topcow_{m}_012.nii.gz")
    im = nib.load(f)
    j = nib.load(lab)
    arr = np.asarray(j.dataobj)
    if (
        not np.allclose(im.affine, j.affine)
        or arr.shape != im.shape
        or im.get_data_dtype() != np.dtype("<i2")
        or im.dataobj.offset != 352
    ):
        raise ValueError(f"Unexpected grid or encoding: {f}")
    mat = world @ im.affine
    shapes = {}
    traces = {}
    for k, box in enumerate(ndi.find_objects(arr, max_label=36), 1):
        if box is None:
            continue
        mask = arr[box] == k
        offset = np.array([r.start for r in box])
        shapes[k] = surface(mask, offset, mat)
        traces[k] = guides(mask, offset, mat, k)
    return {
        "shape": arr.shape,
        "mat": mat.tolist(),
        "inv": np.linalg.inv(mat).tolist(),
        "mesh": shapes,
        "paths": traces,
        "arms": p1(graph_data, world),
        "name": names,
        "grades": grades,
        "slope": im.dataobj.slope,
        "inter": im.dataobj.inter,
        "scan": str(f),
        "mask": str(lab),
        "rle": mask_runs(arr),
    }


def geometry():
    receipt = json.loads(EVIDENCE.read_text())
    source = sources(receipt)
    labels = json.loads(source("25041249/labelmap/labels_topbrain_v2_TB56.json").read_text())[
        "labels"
    ]
    names = {str(v): k for k, v in labels.items() if v}
    graphs = {m: graph(source, m) for m in ("ct", "mr")}
    ref = json.loads(Path("docs/evidence/br030-adjudication.json").read_text())
    rows = ref["landmark_rows"]

    def xyz(m):
        nodes = graphs[m]["nodes"]
        return np.array([nodes[r["label"]][r["name"]][0]["coords"] for r in rows])

    x, y = xyz("mr"), xyz("ct")
    fit = np.array(ref["mra_to_ct_ras_matrix"])
    keep = [i for i, r in enumerate(rows) if "Pcom" not in r["name"] and int(r["label"]) >= 4]
    if len(rows) != 16 or len(keep) != 10 or np.max(abs(fit - rigid(x, y))) >= 1e-5:
        raise ValueError("Registration differs from BR-030")
    alt = rigid(x[keep], y[keep])
    # Local LPS millimeters, anchored near the posterior junction.
    basis = np.diag([-1.0, -1.0, 1.0, 1.0])
    ct = nib.load(source("15692630/imagesTr/topcow_ct_012_0000.nii.gz"))
    basis[:3, 3] = -xf(basis @ ct.affine, [138, 154, 106])
    data = {}
    for m, world in [("ct", basis), ("mr", basis @ fit)]:
        grades = receipt[m]["grades"]["stenoses"]
        raw = json.loads(source(f"25041249/stenosis/topcow_{m}_012.json").read_text())
        for original, grade in zip(raw["stenoses"], grades, strict=True):
            if any(grade[key] != v for key, v in original.items()):
                raise ValueError(f"Grade mismatch: {m}")
        data[m] = generate(m, source, world, graphs[m], grades, names)
    data["alt"] = (basis @ alt @ np.linalg.inv(fit) @ np.linalg.inv(basis)).tolist()
    return data


def build(out):
    if out.exists():
        raise FileExistsError(f"Choose a fresh output directory: {out}")
    data = geometry()
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False)
    shell = (HERE / "shell.html").read_text().split("</body>")[0]
    js = "\n".join(
        (HERE / f).read_text() for f in ("app.js", "model.js", "profiles.js", "controls.js")
    )
    out.mkdir(parents=True, mode=0o700)
    (out / "geometry.json").write_text(payload)
    with (out / "index.html").open("wb") as stream:
        stream.write((shell + "<script>const DATA=" + payload + ";\n" + js + "</script>").encode())
        for m in ("ct", "mr"):
            stream.write(f'<script type="application/octet-stream" id="data{m}">'.encode())
            stream.write(base64.b64encode(Path(data[m]["scan"]).read_bytes()))
            stream.write(b"</script>")
        stream.write(b"<script>initialize()</script></body></html>")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
