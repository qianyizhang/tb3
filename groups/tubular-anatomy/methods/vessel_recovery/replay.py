"""Read-only evaluation of sealed 012 maps. Run with the retained BR-030 interpreter."""

import hashlib
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from recover import labels_on_grid, recover
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[4]
DUAL = ROOT / ".local/cow-dual-v1"
SEALS = {
    "cow-scratch-v1": "0011926db7ceb9092907c2c0fb505f15d1a5747796c8bbc7ea05d3969ac62243",
    "cow-dual-v1": "155e364f46a3e1003da51e43651093e07c276ce28cdc69dc873959a6e6b27737",
}


def checked(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Source mismatch: {path}")
    return path


def sealed(study, name):
    folder = ROOT / ".local" / study
    seal = json.loads(checked(folder / "seal.json", SEALS[study]).read_bytes())
    (key,) = [k for k in seal["files"] if k.endswith("/answer/" + name)]
    return nib.load(checked(folder / "sealed" / key, seal["files"][key]["sha256"]))


def previous_model(native):
    receipt = json.loads((ROOT / "docs/evidence/br033-brain-resumption.json").read_bytes())
    (row,) = [r for r in receipt["prediction_provenance"]["rows"] if r["case"] == "012"]
    raw = ROOT / "runs/br033-brain-routing"
    source = (
        raw
        / "sources/TopBrain_Data_Release_Batches1n2nTA36_081726/imagesTr_topbrain/topcow_mr_012_0000.nii.gz"
    )
    original = nib.load(checked(source, row["input_sha256"]))
    if not np.array_equal(original.affine, native.affine) or not np.array_equal(
        np.asarray(original.dataobj), np.asarray(native.dataobj)
    ):
        raise ValueError("Different ResEncM input")
    path = raw / "predictions-resencm-v1/topcow_mr_012.nii.gz"
    return nib.load(checked(path, row["output_sha256"]))


def reference(native, scan):
    evidence = Path(__file__).resolve().parents[2] / "findings/evidence/topcow012-atlas.json"
    atlas = json.loads(evidence.read_bytes())
    inventory = ROOT / "runs/topcow012-atlas/inventory.json"
    rows = json.loads(checked(inventory, atlas["inventory_sha256"]).read_bytes())
    suffix = f"labelsTr_TB56/topcow_{scan}_012.nii.gz"
    (row,) = [r for r in rows if r["id"] == 25041249 and r["member"].endswith("/" + suffix)]
    path = checked(ROOT / row["path"], atlas["sources"]["25041249/" + suffix])
    image = nib.load(path)
    # These two pinned reference headers omit units. The grid equality check
    # below still requires the full native shape and exact affine.
    if image.header.get_xyzt_units()[0] == "unknown":
        image.header.set_xyzt_units("mm")
    return labels_on_grid(image, native, 56)


def artery(values):
    return (values > 0) & (values <= 36)


def score(values, ref, *, cta):
    positive = artery(values)
    target = artery(ref)
    hit = int(target[positive].sum())
    same = int((values[positive] == ref[positive]).sum())
    total = int(positive.sum() + target.sum())
    components = [
        ndimage.label(positive, ndimage.generate_binary_structure(3, i))[1] for i in (1, 3)
    ]
    return {
        "proposed": int(positive.sum()),
        "recovered": hit,
        "same": same,
        "coverage": hit / int(target.sum()),
        "dice": 2 * hit / total,
        "named": 2 * same / total,
        "artery_on_vein": int(np.count_nonzero((ref[positive] >= 37) & (ref[positive] <= 48)))
        if cta
        else None,
        "vein_on_artery": int(np.count_nonzero(values[target] > 36))
        if np.any(values > 36)
        else None,
        "components": components,
    }


def evaluate(scan, name):
    freeze = ROOT / ".local/run-records/cow-dual-v1/freezes/freeze-c5bafa8401b1bd9c3a68c363.json"
    key = "environment/data/" + name
    native = nib.load(
        checked(DUAL / "k8p/task" / key, json.loads(freeze.read_bytes())["files"][key])
    )
    dual = sealed("cow-dual-v1", name)
    base = labels_on_grid(dual, native, 48)
    donors = {"scratch": sealed("cow-scratch-v1", name)}
    if scan == "mr":
        donors["resencm"] = previous_model(native)
    maps = {"dual": base}
    decisions = {}
    for tag, image in donors.items():
        donor = labels_on_grid(image, native, 36)
        maps[tag] = donor
        maps[tag + "_all_blanks"] = np.where(base == 0, donor, base)
        result = recover(dual, image, native)
        maps[tag + "_guarded"] = result.labels
        decisions[tag] = result.counts
        if np.any((result.labels != base) & (base != 0)):
            raise ValueError("Modified a submitted label")

    ref = reference(native, scan)
    scores = {tag: score(values, ref, cta=scan == "ct") for tag, values in maps.items()}
    for tag in donors:
        added = (base == 0) & (maps[tag + "_guarded"] > 0)
        if int(added.sum()) != decisions[tag]["accepted"]:
            raise ValueError("Inconsistent addition count")
        if scores[tag + "_guarded"]["components"] != scores["dual"]["components"]:
            raise ValueError("Changed arterial component count")
    data = {"reference": int(artery(ref).sum()), "scores": scores, "decisions": decisions}
    if scan == "mr":
        # Inspect complementarity before proposing any arbitration over model labels.
        model = maps["resencm"]
        missed = artery(ref) & (model == 0)
        for tag in ("scratch", "dual"):
            proposed = artery(maps[tag]) & (model == 0)
            data[tag + "_outside_model"] = {
                "total": int(proposed.sum()),
                "marked": int(missed[proposed].sum()),
                "same": int((ref[proposed] == maps[tag][proposed]).sum()),
            }
    return data


if __name__ == "__main__":
    print(
        json.dumps({"CTA": evaluate("ct", "A.nii.gz"), "MRA": evaluate("mr", "B.nii.gz")}, indent=2)
    )
