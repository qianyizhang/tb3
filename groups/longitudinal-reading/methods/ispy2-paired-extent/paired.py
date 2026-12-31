"""P03 only. Read native DCE series and reproduce the locked transfer test."""

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import nibabel as nib
import numpy as np
import pydicom
from scipy import ndimage as ndi
from scipy import signal
from scipy.spatial import cKDTree

ROOT = Path("runs/br037-longitudinal-reading")
PATIENT = ROOT / "prepared/P03"
LOCK = "426b79dcde70013ced259f6002eb5475b711e99482aff7bcc12f6c0db3a4403f"
PEAK = np.array([384, 303, 63])
FOCUS = np.array([373, 325, 64])
START = np.array([340, 269, 41])
SIZE = np.array([86, 104, 33])


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(test, reason):
    if not test:
        raise ValueError(reason)


@dataclass
class Exam:
    visit: int
    origin: np.ndarray
    sp: np.ndarray
    frames: dict
    seconds: np.ndarray
    hashes: dict

    def world(self, p):
        return self.origin + self.sp * p

    def native(self, p):
        return (p - self.origin) / self.sp


def exam(v):
    rows = [
        s
        for s in json.loads((PATIENT / "manifest.json").read_text())["series"]
        if s["visit"] == f"V{v}" and "AX VIBRANT-SERIES" in s["sequence"]
    ]
    audit = {s["series"]: s for s in json.loads((ROOT / "P03-conversion-audit.json").read_text())}
    frames, hashes, times = {}, {}, []
    for phase in (0, 1, 2, 5):
        s = rows[phase]
        prefix = f"Ph{phase}/" if phase else ""
        require(s["sequence"] == prefix + "AX VIBRANT-SERIES", "incompatible phase")
        p = PATIENT / s["file"]
        meta = audit[s["id"]]
        hashes[p.name] = digest(p)
        require(hashes[p.name] == meta["output_sha256"], "conversion digest changed")
        im = nib.load(p)
        if not frames:
            affine = im.affine
            sp = np.diag(affine)[:3]
            require(
                np.all(sp > 0) and np.allclose(affine[:3, :3], np.diag(sp)), "expected axial RAS"
            )
        require(
            np.allclose(im.affine, affine) and im.shape == tuple(rows[0]["shape"]),
            "unaligned phases",
        )
        frames[phase] = np.asarray(im.dataobj)
        sample = pydicom.dcmread(
            ROOT / meta["sample_checks"][0]["source"], specific_tags=["AcquisitionTime"]
        )
        t = sample.AcquisitionTime
        times.append(int(t[:2]) * 3600 + int(t[2:4]) * 60 + float(t[4:]))
    return Exam(v, affine[:3, 3], sp, frames, (np.array(times) - times[0]) % 86400, hashes)


def correlate(ref, other):
    # Sample only for registration. All measurements below stay on native grids.
    center = ref.world(PEAK)
    focus = ref.world(FOCUS) - center
    step = 1.5
    grid = np.mgrid[-22:23, -22:23, -22:23] * step
    mask = (
        (np.linalg.norm(grid, axis=0) <= 33)
        & (np.linalg.norm(grid, axis=0) > 10)
        & (np.linalg.norm(grid - focus[:, None, None, None], axis=0) > 10)
    )

    def sample(scan, i, r):
        coords = np.mgrid[-r : r + 1, -r : r + 1, -r : r + 1] * step
        points = (coords + (center - scan.origin)[:, None, None, None]) / scan.sp[
            :, None, None, None
        ]
        return ndi.map_coordinates(scan.frames[i], points, order=1, mode="nearest").astype(float)

    def match(i):
        a = sample(ref, i, 22)
        b = sample(other, i, 46)
        w = mask.astype(float)
        a = w * (a - a[mask].mean())

        def dot(x, y):
            return signal.correlate(x, y, mode="valid", method="fft")

        variance = np.maximum(0, dot(b * b, w) - dot(b, w) ** 2 / w.sum())
        score = dot(b, a) / np.sqrt(np.maximum(variance * (a * a).sum(), 1))
        peak = np.array(np.unravel_index(score.argmax(), score.shape))
        return {"ncc": float(score.max()), "shift": ((peak - 24) * step).tolist()}

    reg = [match(i) for i in (0, 5)]
    shifts = np.array([x["shift"] for x in reg])
    dist = float(np.linalg.norm(shifts[0] - shifts[1]))
    return {
        "matches": reg,
        "disagreement": dist,
        "mean": shifts.mean(0).tolist(),
        "reliable": bool(
            dist <= 4 and min(x["ncc"] for x in reg) >= 0.25 and np.max(abs(shifts)) < 36
        ),
    }


def bounds(ref, scan, shift):
    lo = ref.world(START - 0.5) + shift
    hi = lo + SIZE * ref.sp
    return np.ceil(scan.native(lo)).astype(int), np.ceil(scan.native(hi)).astype(int)


def compare_times(ref, scan):
    return bool(np.all(abs(scan.seconds[2:] / ref.seconds[2:] - 1) <= 0.2))


@dataclass
class Region:
    scan: Exam
    start: np.ndarray
    cut: tuple
    box: np.ndarray
    radius: np.ndarray
    target: np.ndarray
    images: dict

    def unit(self):
        return np.prod(self.scan.sp) / 1000


def region(scan, lo, hi, peak, focus):
    pad = np.ceil(9 / scan.sp).astype(int)
    start = lo - pad
    end = hi + pad
    require(np.all(start >= 0) and np.all(end <= scan.frames[0].shape), "region truncated")
    sl = tuple(map(slice, start, end))
    cut = tuple(map(slice, pad, pad + hi - lo))
    ims = {k: x[sl] for k, x in scan.frames.items()}
    box = np.zeros(ims[0].shape, bool)
    box[cut] = True
    axes = np.ogrid[tuple(map(slice, start, end))]

    def distance(point):
        return np.sqrt(
            sum(((x - c) * s) ** 2 for x, c, s in zip(axes, point, scan.sp, strict=True))
        )

    return Region(scan, start, cut, box, distance(peak), distance(focus), ims)


def transfer(ref, scan, shift, mirror=False):
    lo, hi = bounds(ref, scan, shift)
    p, t = scan.native(ref.world(PEAK) + shift), scan.native(ref.world(FOCUS) + shift)
    if mirror:
        width = scan.frames[0].shape[0]
        lo[0], hi[0] = width - hi[0], width - lo[0]
        p[0], t[0] = width - 1 - p[0], width - 1 - t[0]
    return region(scan, lo, hi, p, t)


def threshold(r, fraction=0.6, phase=2, override=None, percent=70):
    pre = r.images[0]
    floor = round(float(np.percentile(pre[r.box], 95)) * fraction) if override is None else override
    ok = (pre >= floor) & (100 * (r.images[phase] - pre) >= percent * pre)
    count = ndi.convolve(ok.astype("uint8"), np.ones((3, 3, 3), "uint8"), mode="constant")
    return (ok & (count >= 5) & (r.images[5] > pre)), floor


def split(r, mask, connectivity=3):
    # Border contact alone is insufficient. Require a positive neighbor outside.
    lab, n = ndi.label(mask, ndi.generate_binary_structure(3, connectivity))
    cross = np.bincount(lab[~r.box], minlength=n + 1) > 0
    inside = mask & r.box
    far = inside & (r.radius > 25)
    return inside, far, far & cross[lab]


def summary(r, mask, floor, connectivity=3):
    inside, far, leaving = split(r, mask, connectivity)
    near = inside & (r.radius <= 15)
    mid = inside & (r.radius > 15) & (r.radius <= 25)

    def cc(m):
        return round(float(m.sum() * r.unit()), 6)

    return {
        "floor": floor,
        "near": cc(near),
        "middle": cc(mid),
        "far": cc(far),
        "cross": cc(leaving),
        "contained": cc(far & ~leaving),
        "share": float(leaving.sum() / far.sum()) if far.any() else None,
    }


def kinetics(r, m):
    pre = r.images[0][m]
    diffs = [r.images[k][m] - pre for k in (1, 2, 5)]
    return {
        "median_pe": [round(float(np.median(x / pre) * 100), 2) for x in diffs],
        "median_ser": round(float(np.median(diffs[1] / diffs[2])), 4),
        "early_gt_late": float((diffs[1] > diffs[2]).mean()),
    }


def describe(r, mask):
    inside, far, cross = split(r, mask)
    lab, n = ndi.label(inside, np.ones((3, 3, 3)))
    counts = np.bincount(lab[far], minlength=n + 1)
    rows = []
    for i in np.argsort(-counts)[:6]:
        if counts[i] == 0:
            break
        m = lab == i
        pts = np.argwhere(m)
        xyz = pts * r.scan.sp
        centroid = pts.mean(0) + r.start
        spans = np.ptp(xyz, 0) + r.scan.sp
        rows.append(
            dict(
                centroid=centroid.round(2).tolist(),
                span=spans.round(2).tolist(),
                crosses=bool(np.any(cross & m)),
                far_cc=float(counts[i] * r.unit()),
                total_cc=float(m.sum() * r.unit()),
                **kinetics(r, m & far),
            )
        )
    return {
        "top": rows,
        "groups": {
            k: dict(cc=float(m.sum() * r.unit()), **kinetics(r, m))
            for k, m in [("cross", cross), ("contained", far & ~cross), ("central", inside & ~far)]
            if m.any()
        },
    }


def candidate(r, mask):
    lab, _ = ndi.label(mask & r.box, np.ones((3, 3, 3)))
    zone = (r.target <= 5) & (lab > 0)
    rows = []
    for idx in np.unique(lab[zone]):
        m = lab == idx
        p = np.argwhere(m)
        peak = np.argmax((r.images[2] - r.images[0])[m])
        pt = p[peak]
        rows.append(
            dict(
                peak=(pt + r.start).tolist(),
                peak_distance=float(r.target[tuple(pt)]),
                slices=len(np.unique(p[:, 2])),
                near_voxels=int((m & zone).sum()),
                cc=float(m.sum() * r.unit()),
                span=((np.ptp(p, 0) + 1) * r.scan.sp).round(2).tolist(),
                nearest_bed_mm=float(r.radius[m].min()),
                **kinetics(r, m),
            )
        )
    return {
        "position": (np.array(np.unravel_index(r.target.argmin(), lab.shape)) + r.start).tolist(),
        "objects": rows,
    }


def early(scan):
    v = scan.visit
    p, t = ([388, 272, 59], [376, 294, 60]) if v == 1 else (PEAK, FOCUS)
    row = json.loads((ROOT / "grounding-summary.json").read_text())[2]["references"][v - 1]
    require(row["visit"] == f"V{v}", "reference mismatch")
    files = sorted((ROOT / row["source"]).parent.glob("*.dcm"))
    ds = [pydicom.dcmread(f) for f in files]
    d = ds[0]
    require(
        all(
            x.SeriesInstanceUID == d.SeriesInstanceUID
            and x.RescaleSlope == 0.001
            and x.RescaleIntercept == 0
            and np.allclose(x.ImageOrientationPatient, [-1, 0, 0, 0, -1, 0])
            and np.allclose(x.PixelSpacing, scan.sp[:2])
            for x in ds
        ),
        "SER geometry",
    )
    pos = scan.native(np.array([x.ImagePositionPatient for x in ds]) * [-1, -1, 1])
    require(
        np.max(abs(pos - pos.round())) < 0.01
        and np.all(np.diff(np.sort(pos[:, 2].round())) == 1)
        and np.ptp(pos, axis=0)[:2].max() < 0.01,
        "SER slice mapping",
    )
    vals = np.stack([ds[k].pixel_array.T for k in np.argsort(pos[:, 2])], axis=2)
    lo = np.array(d[0x011710A1].value)
    hi = np.array(d[0x011710A2].value) + 1
    if d[0x01171097].value[10] < 0:
        lo[2], hi[2] = len(ds) - hi[2], len(ds) - lo[2]
    truth = vals[tuple(map(slice, lo, hi))] > 0
    offset = pos.min(0).round().astype(int)
    r = region(scan, lo + offset, hi + offset, p, t)
    mask, floor = threshold(r)
    require(
        np.array_equal(truth, mask[r.cut]) and abs(truth.sum() * r.unit() - row["ftv_cc"]) < 1e-5,
        "source disagreement",
    )
    lab, _ = ndi.label(mask & r.box, np.ones((3, 3, 3)))
    main = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
    ix = lab[tuple(t - r.start)]
    require(ix > 0 and not np.any((lab == ix) & main), "candidate missing")

    def span(z):
        return float((np.ptp(np.nonzero(z)[1]) + 1) * scan.sp[1])

    return {
        "source": summary(r, mask, floor),
        "source_n": int(truth.sum()),
        "focus_cc": float((lab == ix).sum() * r.unit()),
        "AP_mm": [span(main), span(main | (lab == ix))],
        "details": describe(r, mask),
        "six": summary(r, mask, floor, 1),
        "reference_digest": hashlib.sha256("".join(map(digest, files)).encode()).hexdigest(),
    }


def neighborhoods(ref, r, mask, shift):
    """Disjoint nearest neighborhoods of the two largest distant V2 components."""
    anchor = transfer(ref, ref, np.zeros(3))
    v2, _ = threshold(anchor)
    inside, far, _ = split(anchor, v2)
    lab, n = ndi.label(inside, np.ones((3, 3, 3)))
    ids = np.argsort(-np.bincount(lab[far], minlength=n + 1))[:2]
    ref_points = np.argwhere(far & np.isin(lab, ids))
    labels = lab[tuple(ref_points.T)]
    tree = cKDTree(ref.world(anchor.start + ref_points))
    points = np.argwhere(mask & r.box & (r.radius > 25))
    xyz = r.scan.world(r.start + points) - shift
    distance, index = tree.query(xyz)
    output = {}
    for width in [3, 5, 8]:
        bins = [np.sum((distance <= width) & (labels[index] == idx)) for idx in ids]
        counts = [*bins, np.sum(distance > width)]
        require(sum(counts) == len(points), "neighborhood partition mismatch")
        output[str(width)] = [float(k * r.unit()) for k in counts]
    return output


def evaluate(ref, scan):
    reg = (
        correlate(ref, scan)
        if scan.visit != 2
        else {"mean": [0.0, 0.0, 0.0], "matches": [], "reliable": True}
    )
    r = transfer(ref, scan, reg["mean"])
    mask, floor = threshold(r)
    control = transfer(ref, scan, reg["mean"], True)

    def report(q, *args, **kwargs):
        return summary(q, *threshold(q, *args, **kwargs))

    row = {
        "visit": scan.visit,
        "hashes": scan.hashes,
        "seconds": scan.seconds.tolist(),
        "registration": reg,
        "comparable": compare_times(ref, scan),
        "primary": summary(r, mask, floor),
        "focus": candidate(r, mask),
        "details": describe(r, mask),
        "mirror": report(control),
        "mirror_floor": report(r, override=threshold(control)[1]),
        "low": report(r, 0.5),
        "high": report(r, 0.7),
        "raw": report(r, override=475),
        "phase1": report(r, phase=1),
        "six": summary(r, mask, floor, 1),
        "alternative": [],
    }
    row["neighborhoods"] = neighborhoods(ref, r, mask, reg["mean"])
    row["target_floor_checks"] = [candidate(r, threshold(r, f)[0]) for f in (0.5, 0.7)]
    row["box_shift"] = []
    for delta in np.vstack([np.eye(3), -np.eye(3)]) * 3:
        lo, hi = bounds(ref, scan, reg["mean"] + delta)
        moved = region(
            scan,
            lo,
            hi,
            scan.native(ref.world(PEAK) + reg["mean"]),
            scan.native(ref.world(FOCUS) + reg["mean"]),
        )
        row["box_shift"].append(report(moved))
    if scan.visit <= 2:
        row["original"] = early(scan)
    for match in reg["matches"]:
        alt = transfer(ref, scan, match["shift"])
        row["alternative"].append(
            {"metrics": report(alt), "focus": candidate(alt, threshold(alt)[0])}
        )
    return row, r, mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--through", type=int, choices=(2, 3, 4), default=2)
    args = parser.parse_args()
    require(digest(Path(__file__).with_name("predictions.md")) == LOCK, "prediction lock changed")
    args.out.mkdir(parents=True, exist_ok=True)
    ref = exam(2)
    for v in range(1, args.through + 1):
        scan = ref if v == 2 else exam(v)
        row, r, mask = evaluate(ref, scan)
        (args.out / f"V{v}.json").write_text(json.dumps(row, indent=2, allow_nan=False) + "\n")
        print(v, row["primary"], row["focus"], flush=True)
        del scan, r, mask


if __name__ == "__main__":
    main()
