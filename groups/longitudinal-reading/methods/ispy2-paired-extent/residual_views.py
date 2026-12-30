"""Native, private review views of the P03 residual and local matches."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from residual import inputs
from scipy import ndimage as ndi
from views import text, tile

BG = "#101927"
INK = "#edf4fa"
DIM = "#bdcede"
GOLD = "#ffd06e"


def matrix(out, rows):
    page = Image.new("RGB", (1340, 1160), BG)
    text(page, 30, 20, "What makes up the remaining 62%?", 36, True)
    text(
        page,
        30,
        78,
        "P03    /    Right breast, beyond 25 mm and outside both branch neighborhoods. Each voxel is counted once.",
        22,
        color=DIM,
    )
    for j, title in enumerate(
        ["All residual", "Tube-like", "Progressive", "Rapid, then flat or falling", "Mixed"]
    ):
        text(page, 133 + j * 236, 131, title, 18, True)
    for v in range(1, 5):
        d = inputs(out, v)
        key = rows[f"V{v}-right"]
        with np.load(out / f"labels{v}.npz") as masks:
            values = [key["cc"], *key["groups"].values()]
            y = 179 + (v - 1) * 210
            text(page, 27, y + 48, f"V{v}", 29, True)
            text(page, 27, y + 93, ["Day 0", "Day 34", "Day 96", "Day 154"][v - 1], 17, color=DIM)
            for j, m in enumerate([d["mask"] & (d["away"] > 5), *masks.values()]):
                x = 133 + j * 236
                a = m[ndi.find_objects(d["box"].astype(int))[0]].max(axis=2)
                tile(page, a, x, y, 139, 168, 1)
                text(page, x, y + 171, f"{values[j]:.3f} cc", 19, True)
    text(
        page,
        28,
        1026,
        "White marks the selected voxels in each axial projection. The panels show signal patterns, not tissue diagnoses.",
        21,
        color=DIM,
    )
    text(page, 28, 1066, "V2 minus V1", 21, True)
    for j, k in enumerate(["cc", "tube", "progressive", "fast", "mixed"]):
        delta = rows["V2-right"].get(k, rows["V2-right"]["groups"].get(k)) - rows["V1-right"].get(
            k, rows["V1-right"]["groups"].get(k)
        )
        text(page, 183 + j * 229, 1066, f"{delta:+.3f} cc", 22, True, GOLD)
    text(
        page,
        28,
        1117,
        "Anterior up, patient right at right. Each panel covers about 55 x 67 mm. Values use native voxel volumes.",
        19,
        color=DIM,
    )
    page.save(out / "partition.png")


def sites(out, records):
    page = Image.new("RGB", (1360, 1210), BG)
    text(page, 30, 18, "Which bright spots can we find again?", 35, True)
    text(
        page,
        30,
        72,
        "Matched right breast MRI    /    Phase 2 minus precontrast. The gold ticks point to the transferred location.",
        22,
        color=DIM,
    )
    for col, title in enumerate(
        ["V1     Baseline", "V2     Day 34", "V3     Day 96", "V4     Day 154"]
    ):
        text(page, 285 + col * 266, 124, title, 22, True)
    for col in range(4):
        with np.load(out / f"context{col + 1}.npz") as data:
            e = data["2"] - data["0"]
            for j, (idx, label) in enumerate(
                [
                    (22, "Linear structure"),
                    (3, "Progressive patch"),
                    (78, "Rapid, plateau"),
                    (92, "V2-only selection"),
                ]
            ):
                info = records[idx - 1]
                match = info["matches"][col]
                y = 168 + j * 232
                x = 285 + col * 266
                if col == 0:
                    text(page, 24, y + 25, label, 22, True)
                    text(page, 24, y + 65, f"V2 region {idx}", 18, color=DIM)
                    text(
                        page,
                        24,
                        y + 98,
                        "i, j, k  " + ", ".join(str(round(s)) for s in info["native"]),
                        17,
                        color=DIM,
                    )
                    text(page, 24, y + 138, "Volume within 4 mm", 17, color=DIM)
                pt = np.array(match["native"]) - data["start"]
                grid = (
                    np.mgrid[-94:95, -94:95, -4:5]
                    * np.array([0.15, 0.15, 1])[:, None, None, None]
                    / data["sp"][:, None, None, None]
                    + pt[:, None, None, None]
                )
                arr = ndi.map_coordinates(e, grid, order=1).max(axis=2)
                tile(page, arr, x, y, 189, 189, float(data["floor"]) * 1.9)
                draw = ImageDraw.Draw(page)
                draw.line((x + 94, y + 48, x + 94, y + 65), fill=GOLD, width=3)
                draw.line((x + 48, y + 94, x + 65, y + 94), fill=GOLD, width=3)
                text(
                    page,
                    x,
                    y + 193,
                    f"{match['nearby_cc'][1]:.3f} cc" if match["ok"] else "Uncertain match",
                    19,
                    True,
                )
    text(
        page,
        28,
        1100,
        "Axial 8 mm slabs, 28 mm wide. Anterior up, patient right at right. Display maximum is 1.9 times the visit floor.",
        20,
        color=DIM,
    )
    text(
        page,
        28,
        1140,
        "Local volumes include signal outside the original box. They test correspondence and cannot be added to the total.",
        20,
        color=DIM,
    )
    page.save(out / "sites.png")


def anatomy(out, records):
    """V2 acquisition geometry only. No claim of subvoxel DCE to T2 registration."""
    import nibabel as nib
    from paired import PATIENT, ROOT, digest, require

    audit = {
        x["series"]: x["output_sha256"]
        for x in json.loads((ROOT / "P03-conversion-audit.json").read_text())
    }

    def source(series):
        path = PATIENT / f"V2_{series}.nii.gz"
        require(digest(path) == audit[series], "V2 sequence hash changed")
        return nib.load(path)

    frame = source("S115")
    water = source("S113")
    fat = source("S114")
    page = Image.new("RGB", (1340, 960), BG)
    text(page, 28, 20, "Four rapid-enhancement sites at visit 2", 34, True)
    text(
        page,
        28,
        74,
        "Centered axial slices, each 25 mm wide. The first three panels show phase 2 minus precontrast at adjacent depths.",
        21,
        color=DIM,
    )
    for j, title in enumerate(["k - 1", "k", "k + 1", "Phase 5 minus pre", "T2 water", "T2 fat"]):
        text(page, 211 + 182 * j, 120, title, 18, True)
    data = inputs(out, 2)
    early = data["y"][..., 2] - data["y"][..., 0]
    late = data["y"][..., 5] - data["y"][..., 0]
    for j, idx in enumerate([78, 98, 52, 92]):
        pt = np.array(records[idx - 1]["native"])
        y = 158 + 175 * j
        text(page, 23, y + 43, f"Region {idx}", 23, True)
        text(page, 23, y + 83, ", ".join(str(round(p)) for p in pt), 17, color=DIM)
        grid = np.mgrid[-80:81, -80:81] * 25 / 161
        for col in range(6):
            if col < 4:
                p = pt - data["start"]
                p[2] = round(p[2]) + ([-1, 0, 1, 0][col])
                img = late if col == 3 else early
                sp = data["sp"]
            else:
                scan = water if col == 4 else fat
                p = nib.affines.apply_affine(np.linalg.inv(scan.affine) @ frame.affine, pt)
                p[2] = round(p[2])
                img = np.asarray(scan.dataobj)
                sp = np.diag(scan.affine)[:3]
            xy = grid / sp[:2, None, None] + p[:2, None, None]
            panel = ndi.map_coordinates(img[:, :, int(p[2])], xy, order=1)
            tile(
                page,
                panel,
                211 + 182 * col,
                y,
                161,
                161,
                950 if col < 4 else np.percentile(panel, 99.9),
            )
    text(
        page,
        25,
        861,
        "P03    /    Anterior up, patient right at right. Native i, j, k at left. Subtraction window 0-950. T2 uses local display windows.",
        19,
        color=DIM,
    )
    text(
        page,
        25,
        900,
        "T2 slices are 5 mm thick and matched by scanner geometry. Partial volume and motion limit tissue identification.",
        20,
    )
    page.save(out / "anatomy.png")


if __name__ == "__main__":
    out = Path(sys.argv[1])
    matrix(out, json.loads((out / "metrics.json").read_text()))
    sites(out, json.loads((out / "regions.json").read_text()))
    anatomy(out, json.loads((out / "regions.json").read_text()))
