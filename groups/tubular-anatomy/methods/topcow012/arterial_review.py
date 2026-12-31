"""TopCoW 012 review revision. Preserve sources and keep measurement exclusions explicit."""

import argparse
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from connectivity import arterial, audit, verified
from networks import GEOMETRY, V2, network
from refine import save, transform
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from tributaries import MANIFEST, SCANS, V3

PUBLISHED_MR = "d5559c2a2e0bfad44e27a01856674a1e21590136414c32ea58d43a6e2cef45a0"
VEINS = "8e5993a34e5124756feab451c407dbd5e6d37d0b1fe08498323a053c6d53df35"
STEPS = "4f9d35b91968f1113bfd2e865ef476748ce883475454b13b2581b40bc289e07c"
EDGE = (310, 343, 2)
# Local class, scaled CTA minimum, radius (mm) from published MRA, native CTA seed.
SITES = (
    (22, 81, 0.65, (143, 262, 134)),
    (20, 95, 0.65, (229, 210, 150)),
    (20, 95, 0.65, (230, 230, 170)),
    (19, 85, 0.55, (212, 164, 124)),
)


def extend(site, ct, image, veins, mr, grid):
    k, threshold, radius, seed = site
    target = transform(grid["mr"]["mat"], np.argwhere(mr == k))
    voxels = transform(grid["ct"]["inv"], target)
    lo = np.maximum(0, np.floor(voxels.min(0)).astype(int) - 8)
    box = tuple(map(slice, lo, np.ceil(voxels.max(0)).astype(int) + 9))
    local = ct[box]
    valid = (local == 0) & (image[box] >= threshold) & (image[box] <= 300)
    valid &= ~ndi.binary_dilation(veins[box] > 0)
    p = np.argwhere(valid)
    w = transform(grid["ct"]["mat"], p + lo)
    nearest = ndi.map_coordinates(mr, transform(grid["mr"]["inv"], w).T, order=0, cval=255)
    valid[tuple(p.T)] = (cKDTree(target).query(w)[0] <= radius) & np.isin(nearest, [0, k])
    parts, _ = ndi.label(valid)
    component = parts[tuple(np.array(seed) - lo)]
    if not component:
        raise ValueError("Seed outside supported CTA corridor")
    grow = parts == component
    contacts = set(np.unique(local[ndi.binary_dilation(grow)])) - {0}
    if contacts != {k}:
        raise ValueError(f"Unexpected contact at {seed}: {contacts}")
    return np.argwhere(grow) + lo


def exclusions(ct, mr, image, original_mr):
    flags = {"ct": np.zeros_like(ct), "mr": np.zeros_like(mr)}
    flags["ct"][(ct != 0) & (image > 600)] = 1
    ledger = verified(Path(__file__).with_name("attachments.json"), STEPS)
    for edit in json.loads(ledger.read_text()):
        if edit["kind"] == "step":
            points = np.array(edit["route"][1:-1])
            flags[edit["scan"]][tuple(points.T)] = 2
    parts, _ = ndi.label((mr == 20) & (original_mr == 0) & (flags["mr"] == 0))
    join = parts[370, 324, 135]
    if not join or (parts == join).sum() != 22:
        raise ValueError("Unexpected MRA M3 join")
    flags["mr"][parts == join] = 3
    return flags


def build(out):
    if out.exists():
        raise FileExistsError(out)
    grid = json.loads(verified(V2 / "geometry.json", GEOMETRY).read_text())
    files = json.loads(verified(V3 / "manifest.json", MANIFEST).read_text())["files"]
    src = {m: nib.load(verified(V3 / f"{m}-v3.nii.gz", files[m + "-v3"])) for m in SCANS}
    ct, mr = (np.asarray(src[m].dataobj).copy() for m in SCANS)
    image = np.asarray(nib.load(verified(Path(grid["ct"]["scan"]), SCANS["ct"])).dataobj)
    published = np.asarray(nib.load(verified(Path(grid["mr"]["mask"]), PUBLISHED_MR)).dataobj)
    venfile = V2.parent / "cow-refine-v4/reference/ct-veins-with-proposals.nii.gz"
    veins = np.asarray(nib.load(verified(venfile, VEINS)).dataobj)
    if mr[EDGE] != 24 or published[EDGE] != 0:
        raise ValueError("Unexpected vertebral edge")
    mr[EDGE] = 0
    flags = exclusions(ct, mr, image, published)
    delta = np.zeros_like(ct)
    report = {
        "base": MANIFEST,
        "status": "Provisional. Exclude flagged voxels from measurements.",
        "removed_mr": EDGE,
        "flags": {"1": "Above 600 HU", "2": "Face step", "3": "MRA M3 join"},
        "extensions": [],
        "files": {},
    }
    for site in SITES:
        k, h, r, seed = site
        p = extend(site, ct, image, veins, published, grid)
        if delta[tuple(p.T)].any():
            raise ValueError("Overlapping additions")
        delta[tuple(p.T)] = k
        report["extensions"].append(
            {"label": k, "min_hu": h, "radius_mm": r, "seed": seed, "count": len(p)}
        )
    ct += delta
    nets = {}
    for m, labels in [("ct", ct), ("mr", mr)]:
        spacing = src[m].header.get_zooms()
        nets[m] = network(labels, "arterial", spacing)
        stats = {str(rank): audit(labels, rank) for rank in (1, 3)}
        if any(x["rootless"] or x["components"] != 2 for x in stats.values()):
            raise ValueError("Unexpected arterial connectivity")
        report[m] = {"face": stats["1"], "including_diagonals": stats["3"]}
    out.mkdir(parents=True)
    report["files"]["ct-extensions"] = save(out, "ct-extensions", src["ct"], delta)
    for m, labels in [("ct", ct), ("mr", mr)]:
        for key, values in [
            ("v5", labels),
            ("flags", flags[m]),
            ("arteries", np.where(arterial(labels), labels, 0)),
        ]:
            name = f"{m}-{key}"
            report["files"][name] = save(out, name, src[m], values)
    (out / "arterial-networks.json").write_text(json.dumps(nets, separators=(",", ":")) + "\n")
    (out / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
