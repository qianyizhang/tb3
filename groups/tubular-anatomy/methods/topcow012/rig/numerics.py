import json
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial.transform import Rotation

D = Path(sys.argv[1])
d = json.loads((D / "geometry.json").read_text())
samples = json.loads((D / "samples.json").read_text())
T = np.asarray(
    json.loads(Path("docs/evidence/br030-adjudication.json").read_text())["mra_to_ct_ras_matrix"]
)
orig = nib.load(d["ct"]["scan"])
anchor = nib.affines.apply_affine(orig.affine, [138, 154, 106])
flip = np.diag([-1, -1, 1])
if not __debug__ or len(samples) < 57:
    raise ValueError("Run with assertions enabled after check.mjs")
assert {r["active"] for r in samples} == set(range(1, 37))
assert {r.get("site") for r in samples if r["alternate"]} >= set(range(1, 7))
# Recompute the reduced fit from native graph landmarks independently of the builder.
inventory = json.loads(Path("runs/topcow012-atlas/inventory.json").read_text())
rows = json.loads(Path("docs/evidence/br030-adjudication.json").read_text())["landmark_rows"]


def anterior(m):
    (entry,) = [
        e
        for e in inventory
        if e["id"] == 17358162 and e["member"].endswith(f"cow_nodes/topcow_{m}_012.json")
    ]
    nodes = json.loads(Path(entry["path"]).read_text())
    return np.array(
        [
            nodes[r["label"]][r["name"]][0]["coords"]
            for r in rows
            if int(r["label"]) >= 4 and "Pcom" not in r["name"]
        ]
    )


ct, mr = anterior("ct"), anterior("mr")
rotation, _ = Rotation.align_vectors(ct - ct.mean(0), mr - mr.mean(0))
anterior_fit = np.eye(4)
anterior_fit[:3, :3] = rotation.as_matrix()
anterior_fit[:3, 3] = ct.mean(0) - rotation.apply(mr.mean(0))
checks = []
for m in ["ct", "mr"]:
    img = nib.load(d[m]["scan"])
    volume = img.get_fdata(dtype=float)
    labels = np.asarray(nib.load(d[m]["mask"]).dataobj)
    Q = np.linalg.inv(img.affine) if m == "ct" else np.linalg.inv(T @ img.affine)
    for r in samples:
        world = np.array(r["focus"])
        u = np.array(r["u"])
        v = np.array(r["v"])
        p = np.asarray(r[m])
        if m == "mr" and r["alternate"]:
            transform = np.linalg.inv(anterior_fit @ img.affine)
        else:
            transform = Q
        q = transform[:3, :3] @ (flip @ world + anchor) + transform[:3, 3]
        assert np.allclose(q, p, atol=1e-5, rtol=0)
        if m == "mr":
            native = nib.affines.apply_affine(img.affine, q)
            expected_shift = np.linalg.norm(
                nib.affines.apply_affine(T, native) - nib.affines.apply_affine(anterior_fit, native)
            )
            assert abs(expected_shift - r["shift"]) < 1e-5
        if r.get("site"):
            i = r["site"]
            loc = (
                d[m]["grades"][{1: 3, 2: 4, 3: 0, 4: 2, 5: 1, 6: 0}[i]]["location"]
                if m == ("mr" if i == 6 else "ct")
                else None
            )
            if loc:
                assert np.allclose(q, loc, atol=1e-5, rtol=0)
        level, w = r["readouts"][m == "mr"]
        p = np.where(np.abs(q - np.rint(q)) < 1e-7, np.rint(q), q)
        expect = ndi.map_coordinates(volume, p[:, None], order=1, cval=np.nan)[0]
        if np.isfinite(expect):
            assert abs(float(level) - expect) <= 0.50001
        else:
            assert level == "—"
        x, y = np.indices((81, 81)) * 0.15 - 6
        f = transform[:3, :3] @ flip
        plane = (
            p[:, None, None] + np.einsum("i,ab->iab", f @ u, x) + np.einsum("i,ab->iab", f @ v, y)
        )
        lab = ndi.map_coordinates(labels, plane, order=0, cval=255)
        comp, _ = ndi.label(lab == r["active"])
        part = comp == comp[40, 40]
        ok = comp[40, 40] and not (
            part[[0, -1]].any()
            or part[:, [0, -1]].any()
            or (ndi.binary_dilation(part) & (lab == 255)).any()
        )
        if ok:
            width = 2 * np.sqrt(part.sum() * 0.15 * 0.15 / np.pi)
            assert w != "—" and abs(float(w.split()[0]) - width) <= 0.00501, (
                r["active"],
                m,
                w,
                width,
            )
        else:
            assert w == "—", (r["active"], m, w)
        checks.append((m, np.isfinite(expect), bool(ok)))
print(
    len(checks),
    "location-modality tests,",
    sum(q[1] for q in checks),
    "in FOV,",
    sum(q[2] for q in checks),
    "mask width values. Coordinates, intensity and widths matched independent native array evaluation.",
)
