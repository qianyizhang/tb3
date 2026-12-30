"""Private P03 analysis. Keep the two V2 branch exclusions fixed in physical space."""

import argparse
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from paired import PATIENT, PEAK, ROOT, correlate, digest, exam, require, threshold, transfer
from scipy import ndimage as ndi
from scipy import signal
from scipy.spatial import cKDTree


def branch_tree(ref):
    anchor = transfer(ref, ref, np.zeros(3))
    ok, _ = threshold(anchor)
    lab, n = ndi.label(ok & anchor.box, np.ones((3, 3, 3)))
    far = ok & anchor.box & (anchor.radius > 25)
    counts = np.bincount(lab[far], minlength=n + 1)
    ids = np.argsort(-counts)[:2]
    require(np.all(counts[ids] > 0), "missing anchor networks")
    return cKDTree(ref.world(anchor.start + np.argwhere(far & np.isin(lab, ids))))


def prepare(out):
    out.mkdir(exist_ok=True, parents=True)
    meta = json.loads((PATIENT / "manifest.json").read_text())
    hashes = {
        s["series"]: s["output_sha256"]
        for s in json.loads((ROOT / "P03-conversion-audit.json").read_text())
    }
    ref = exam(2)
    tree = branch_tree(ref)
    record = []
    for v in (1, 2, 3, 4):
        scan = ref if v == 2 else exam(v)
        reg = correlate(ref, scan) if v != 2 else {"mean": [0.0, 0.0, 0.0], "reliable": True}
        require(reg["reliable"], "inconclusive registration")
        shift = np.array(reg["mean"])
        ipsi, other = [transfer(ref, scan, shift, side) for side in (False, True)]
        # Mirror the same exclusion geometry as well as the enclosing box.
        coords = np.argwhere(ipsi.box & (ipsi.radius > 25))
        dist = tree.query(scan.world(coords + ipsi.start) - shift)[0]
        away = np.zeros(ipsi.box.shape)
        away[tuple(coords.T)] = dist
        rows = [
            s
            for s in meta["series"]
            if s["visit"] == f"V{v}" and "AX VIBRANT-SERIES" in s["sequence"]
        ]
        require(len(rows) == 8, "expected one pre and seven post phases")
        for i in (3, 4, 6, 7):
            f = PATIENT / rows[i]["file"]
            scan.hashes[f.name] = digest(f)
            require(
                scan.hashes[f.name] == hashes[rows[i]["id"]]
                and rows[i]["sequence"].startswith(f"Ph{i}/"),
                "phase mismatch",
            )
            im = nib.load(f)
            require(
                np.allclose(im.affine, nib.load(PATIENT / rows[0]["file"]).affine),
                "geometry mismatch",
            )
            for regn in (ipsi, other):
                regn.images[i] = np.asarray(
                    im.dataobj[tuple(map(slice, regn.start, regn.start + regn.box.shape))]
                ).copy()
        record.append({"visit": v, "hashes": scan.hashes, "registration": reg})
        for side, r in enumerate((ipsi, other)):
            a = away if side == 0 else away[::-1]
            mask, floor = threshold(r)
            y = np.stack([r.images[i] for i in range(8)], axis=-1)
            np.savez(
                out / f"v{v}-{side}.npz",
                y=y,
                sp=scan.sp,
                start=r.start,
                box=r.box,
                rad=r.radius,
                away=a,
                mask=mask,
                floor=floor,
                peak=scan.native(ref.world(PEAK) + shift) - r.start,
            )
        del scan, ipsi, other, r, regn
    (out / "inputs.json").write_text(json.dumps(record, indent=2) + "\n")


def tubes(y, sp, floor, limit=0.5):
    # Bright tubular ridges on an isotropic grid, using two negative transverse
    # curvatures with little curvature along the putative vessel.
    spacing = 0.8
    sigma = 1.2 / spacing
    delta = ((y[..., 2] + y[..., 5]) * 0.5 - y[..., 0]) / floor
    arr = ndi.zoom(delta, sp / spacing, order=1)
    keep = arr > 0.45
    h = np.empty((keep.sum(), 3, 3), np.float32)
    for i in range(3):
        for j in range(i, 3):
            order = np.bincount([i, j], minlength=3)
            h[:, i, j] = h[:, j, i] = ndi.gaussian_filter(arr, sigma, order=order)[keep] * sigma**2
    a, b, c = np.linalg.eigvalsh(h).T
    field = np.zeros_like(arr, dtype=bool)
    field[keep] = (b < -0.055) & (abs(c) < limit * abs(b)) & (b < 0.32 * a)
    lab, n = ndi.label(field, np.ones((3, 3, 3)))
    wide = np.zeros(n + 1)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        wide[i] = max(s.stop - s.start for s in sl) * spacing
    # Distance to ridges of varying minimum length.
    return [
        ndi.zoom(
            ndi.distance_transform_edt(~(wide[lab] >= k)) * spacing,
            np.array(delta.shape) / np.array(arr.shape),
            order=1,
        )
        for k in (8, 12, 16)
    ]


def inputs(out, v, side=0):
    with np.load(out / f"v{v}-{side}.npz") as data:
        return dict(data)


def site_match(a, b, center):
    """Check for local deformation within the previously transferred bed."""
    grid = np.mgrid[-14:15, -14:15, -14:15]
    weights = ((np.linalg.norm(grid, axis=0) >= 5) & (np.linalg.norm(grid, axis=0) <= 14)).astype(
        float
    )

    def patch(data, phase, rad):
        g = np.mgrid[-rad : rad + 1, -rad : rad + 1, -rad : rad + 1]
        points = (
            data["peak"][:, None, None, None]
            + (g + center[:, None, None, None]) / data["sp"][:, None, None, None]
        )
        require(
            points.min() >= 0
            and np.all(points.max(axis=(1, 2, 3)) < np.array(data[str(phase)].shape) - 1),
            "context truncated",
        )
        return ndi.map_coordinates(data[str(phase)], points, order=1).astype(float)

    def match(phase):
        x = patch(a, phase, 14)
        y = patch(b, phase, 26)
        template = weights * (x - np.average(x, weights=weights))

        def corr(u, w):
            return signal.correlate(u, w, mode="valid", method="fft")

        var = corr(y * y, weights) - corr(y, weights) ** 2 / weights.sum()
        score = corr(y, template) / np.sqrt(np.maximum(var * (template**2).sum(), 1))
        return float(score.max()), np.array(np.unravel_index(score.argmax(), score.shape)) - 12

    x, u = match(0)
    y, v = match(5)
    ok = bool(
        min(x, y) >= 0.35 and np.linalg.norm(u - v) <= 3 and max(abs(u).max(), abs(v).max()) < 12
    )
    return {
        "pre": x,
        "late": y,
        "offsets": [u.tolist(), v.tolist()],
        "ok": ok,
        "shift": ((u + v) / 2).tolist(),
    }


def wider(out):
    """Supply real context for cross-visit matches, including beyond the study VOI."""
    rec = json.loads((out / "inputs.json").read_text())
    for v, row in enumerate(rec, 1):
        data = inputs(out, v)
        pad = np.ceil(31 / data["sp"]).astype(int)
        start = data["start"] - pad
        stop = data["start"] + data["mask"].shape + pad
        frames = {}
        for k, (name, hsh) in enumerate(row["hashes"].items()):
            if k >= 4:
                break
            path = PATIENT / name
            require(digest(path) == hsh, "context hash")
            im = nib.load(path)
            require(np.all(start >= 0) and np.all(stop <= im.shape), "insufficient context")
            frames[str((0, 1, 2, 5)[k])] = np.asarray(
                im.dataobj[tuple(map(slice, start, stop))]
            ).copy()
        np.savez(
            out / f"context{v}.npz",
            start=start,
            peak=data["peak"] + pad,
            sp=data["sp"],
            floor=data["floor"],
            **frames,
        )


def selected(data, fraction=0.6, phase=2, disp=None, fixed=None):
    y = data["y"]
    pre = y[..., 0]
    floor = round(float(np.percentile(pre[data["box"]], 95)) * fraction) if fixed is None else fixed
    if disp is not None:
        pre = ndi.shift(pre, disp, order=1, mode="nearest")
    return assay(pre, y[..., phase], y[..., 5], floor)


def assay(pre, early, late, floor, percent=70):
    ok = (pre >= floor) & ((early - pre) * 100 >= percent * pre)
    n = ndi.convolve(ok.astype("uint8"), np.ones((3, 3, 3), "uint8"), mode="constant")
    return ok & (n >= 5) & (late > pre)


def partition(data, keep, dist, early=0.5, ratio=1.1):
    y = data["y"]
    b = y[..., 0]
    slow = y[..., 1] - b < early * b
    rising = y[..., 5:].mean(-1) - b > ratio * (y[..., 2] - b)
    tube = keep & (dist <= 1.5)
    progressive = keep & ~tube & slow & rising
    fast = keep & ~tube & ~slow & ~rising
    return {
        "tube": tube,
        "progressive": progressive,
        "fast": fast,
        "mixed": keep & ~(tube | progressive | fast),
    }


def calculate(data, distances):
    domain = data["away"] > 5
    primary = data["mask"] & domain
    require(np.array_equal(primary, selected(data) & domain), "assay replay mismatch")
    unit = float(np.prod(data["sp"]) / 1000)

    def cc(m):
        return round(float(m.sum() * unit), 7)

    def parts(m, dist=distances[1], **kwargs):
        groups = partition(data, m, dist, **kwargs)
        require(np.array_equal(sum(groups.values()), m.astype(int)), "overlap or missing sample")
        return {k: cc(z) for k, z in groups.items()}

    result = {
        "cc": cc(primary),
        "floor": int(data["floor"]),
        "groups": parts(primary),
        "variants": {},
        "tube_span": [parts(primary, d) for d in distances],
        "kinetics": [parts(primary, early=e, ratio=r) for e, r in [(0.4, 1.2), (0.6, 1.0)]],
    }
    variants = {
        "floor50": selected(data, 0.5),
        "floor70": selected(data, 0.7),
        "raw475": selected(data, fixed=475),
        "first": selected(data, phase=1),
        "third": selected(data, phase=3),
    }
    for key, m in variants.items():
        result["variants"][key] = {"cc": cc(m & domain), "retained": parts(primary & m)}
    result["shifts"] = [
        cc(selected(data, disp=shift) & domain) for shift in np.vstack([np.eye(3), -np.eye(3)])
    ]
    result["border"] = {
        str(k): cc(primary & (ndi.distance_transform_edt(data["box"], sampling=data["sp"]) <= k))
        for k in (3, 5)
    }
    result["above_baseline"] = cc(domain & (data["y"][..., 0] >= data["floor"]))
    result["later_lower"] = cc(primary & (data["y"][..., 2] > data["y"][..., 5]))
    result["domain"] = cc(domain)
    return result


def inspect_site(ref, data, center):
    row = site_match(ref, data, center)
    pt = data["peak"] + (center + row["shift"]) / data["sp"]
    lo = np.round(pt).astype(int) - 12
    sl = tuple(map(slice, lo, lo + 25))
    dims = np.mgrid[0:25, 0:25, 0:25]
    rad = np.linalg.norm(
        (dims + (lo - pt)[:, None, None, None]) * data["sp"][:, None, None, None], axis=0
    )
    pre = data["0"][sl]
    m = assay(pre, data["2"][sl], data["5"][sl], int(data["floor"]))
    unit = float(np.prod(data["sp"]) / 1000)
    row["relaxed_cc"] = {}
    for factor, percent in ((0.5, 70), (0.6, 50), (0.5, 50), (0.7, 70)):
        relaxed = assay(
            pre, data["2"][sl], data["5"][sl], round(float(data["floor"]) * factor / 0.6), percent
        )
        row["relaxed_cc"][f"{factor}-{percent}"] = round(
            float(unit * (relaxed & (rad <= 4)).sum()), 6
        )
    row["native"] = (pt + data["start"]).round(3).tolist()
    row["nearby_cc"] = [round(float(unit * (m & (rad <= d)).sum()), 6) for d in (2.5, 4, 5)]
    return row


def review(out):

    results = {}
    for v in range(1, 5):
        for side in range(2):
            data = inputs(out, v, side)
            distances = tubes(data["y"], data["sp"], data["floor"])
            row = calculate(data, distances)
            results[f"V{v}-" + ("left" if side else "right")] = row
            if not side:
                m = data["mask"] & (data["away"] > 5)
                grouped = partition(data, m, distances[1])
                np.savez(out / f"labels{v}.npz", **grouped)
    (out / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")
    v2 = inputs(out, 2)
    m = v2["mask"] & (v2["away"] > 5)
    lab, n = ndi.label(m, np.ones((3, 3, 3)))
    groups = dict(np.load(out / "labels2.npz"))
    unit = float(np.prod(v2["sp"]) / 1000)
    rows = []
    for i in range(1, n + 1):
        q = lab == i
        yy = v2["y"][q]
        center = np.argwhere(q).mean(0)
        rows.append(
            {
                "id": i,
                "cc": unit * int(q.sum()),
                "native": (center + v2["start"]).tolist(),
                "offset": ((center - v2["peak"]) * v2["sp"]).tolist(),
                "curve": np.median(yy[:, 1:] / yy[:, 0, None] * 100 - 100, axis=0)
                .round(1)
                .tolist(),
                "groups": {k: unit * int((z & q).sum()) for k, z in groups.items()},
                "matches": [],
            }
        )
    ref = dict(np.load(out / "context2.npz"))
    # Keep all components, including those for which context matching fails.
    supports = []
    for v in (1, 2, 3, 4):
        data = dict(np.load(out / f"context{v}.npz"))
        support = np.full(lab.shape, -1.0)
        current = inputs(out, v)
        tree = cKDTree(
            (np.argwhere(assay(data["0"], data["2"], data["5"], data["floor"])) - data["peak"])
            * data["sp"]
        )
        kept = cKDTree(
            (np.argwhere(current["mask"] & (current["away"] > 5)) - current["peak"]) * current["sp"]
        )
        for row in rows:
            pos = np.array(row["offset"])
            match = inspect_site(ref, data, pos)
            p = (np.argwhere(lab == row["id"]) - v2["peak"]) * v2["sp"] + match["shift"]
            d = tree.query(p)[0]
            if match["ok"]:
                support[lab == row["id"]] = d
            match["near"] = [float(unit * (d <= t).sum()) for t in (1, 2, 3)]
            match["kept"] = float(unit * (kept.query(p)[0] <= 2).sum())
            match["shift_control"] = float(
                np.mean(
                    [
                        unit * (tree.query(p + delta)[0] <= 2).sum()
                        for delta in np.vstack((np.eye(3), -np.eye(3))) * 8
                    ]
                )
            )
            row["matches"].append(match)
        if v != 2:
            supports.append(support)
        print("Matched visit", v, flush=True)
    ds = np.stack(supports)
    valid = (ds >= 0).all(axis=0)
    summary = {}
    for key, q in groups.items():

        def mass(z, group=q):
            return float(unit * (group & z).sum())

        summary[key] = {
            "inconclusive": mass(~valid),
            "supported": [mass((d >= 0) & (d <= 2)) for d in ds],
            "all_visits": mass(valid & (ds <= 2).all(0)),
            "only_v2": mass(valid & (ds > 2).all(0)),
        }
    (out / "support.json").write_text(json.dumps(summary, indent=2) + "\n")
    (out / "regions.json").write_text(json.dumps(rows, indent=2) + "\n")


def verify(out):
    prior = [0.18787826814962624, 1.141464987805413, 0.3748744787023059, 0.17196743266064085]
    metrics = json.loads((out / "metrics.json").read_text())
    for v, target in enumerate(prior, 1):
        row = metrics[f"V{v}-right"]
        require(
            abs(row["cc"] - target) < 1e-6 and abs(sum(row["groups"].values()) - target) < 1e-6,
            "residual changed",
        )
    regions = json.loads((out / "regions.json").read_text())
    require(
        len(regions) == 103 and abs(sum(z["cc"] for z in regions) - prior[1]) < 1e-6,
        "component accounting",
    )
    require(
        all(
            z["matches"][1]["ok"] and np.isclose(z["cc"], z["matches"][1]["near"][0])
            for z in regions
        ),
        "self correspondence",
    )
    x = np.ones((5, 5, 5)) * 100
    require(not assay(x, x * 1.8, x, 60).any(), "nonpositive late signal")
    require(assay(x, x * 1.7, x * 1.1, 100).all(), "inclusive threshold")
    require(not assay(x, x * 1.7, x * 1.1, 101).any(), "precontrast floor")
    require(not assay(x, x * 1.7, x * 1.1, 100, 71).any(), "enhancement threshold")
    # A flat template has no support for registration.
    a = {
        "peak": np.full(3, 28),
        "sp": np.ones(3),
        "0": np.zeros((57, 57, 57)),
        "5": np.zeros((57, 57, 57)),
    }
    require(not site_match(a, a, np.zeros(3))["ok"], "uninformative match")
    print("Residual totals, partition, V2 self matches and boundary checks passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    require(not args.out.exists(), "choose a new local output directory")
    prepare(args.out)
    wider(args.out)
    review(args.out)
    verify(args.out)
