"""Case 012 source checks and same-plane CTA controls. No registration in the measurement."""

import hashlib
import json
import sys
import zlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np
from matplotlib.patches import Rectangle
from scipy import ndimage as ndi

ROOT = Path("runs/br033-brain-routing")
TOP = ROOT / "sources" / "TopBrain_Data_Release_Batches1n2nTA36_081726"
PRIOR = Path(__file__).resolve().parents[2] / "findings/evidence/topcow012-native.json"
BG = "#0d1725"
DIM = "#bacde1"
GOLD = "#ffc16a"
CYAN = "#63ded6"


def load_pair_member(mod):
    hashes = json.loads(PRIOR.read_text())["source_sha256"]
    path = next(Path(p) for p in hashes if "imagesTr" in p and f"_{mod}_" in p)
    archive = json.loads((ROOT / "data-inventory.json").read_text())
    inventory = json.loads(Path("runs/br025-vessel-curation/topcow-container.json").read_text())
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != hashes[str(path)]:
        raise ValueError("Changed source volume")
    item = next(v for v in inventory["entries"] if Path(v["key"]).name == path.name)
    src = next(v for v in archive if Path(v["name"]).name == path.name)
    if not (
        zlib.crc32(raw) == src["crc32"] == item["crc"] and len(raw) == src["bytes"] == item["size"]
    ):
        raise ValueError("Training member mismatch")
    image = nib.load(path)
    v = image.get_fdata(dtype=np.float32)
    refs = []
    label_hashes = {}
    for name in (f"labelsTr_topbrain_v1_{mod}", "labelsTr_topbrain_v2_topaneu36class"):
        p = TOP / name / f"topcow_{mod}_012.nii.gz"
        ref = nib.load(p)
        if not np.allclose(ref.affine, image.affine) or ref.shape != image.shape:
            raise ValueError("Grid mismatch")
        data = p.read_bytes()
        meta = next(r for r in archive if r["name"] == p.relative_to(TOP.parent).as_posix())
        if len(data) != meta["bytes"] or zlib.crc32(data) != meta["crc32"]:
            raise ValueError("Changed TopBrain annotation")
        label_hashes[str(p)] = hashlib.sha256(data).hexdigest()
        refs.append(np.asarray(ref.dataobj))
    if not np.array_equal(refs[0] == 1, refs[1] == 1):
        raise ValueError("Basilar labels differ by version")
    lab = refs[1]
    z = np.flatnonzero((lab == 1).any((0, 1)))
    crop = lab[:, :, z.min() : z.max() + 1] == 1
    spans = []
    for conn in [1, 3]:
        parts, _ = ndi.label(crop, ndi.generate_binary_structure(3, conn))
        spans.append(
            sorted(
                [
                    [int(s[2].start + z.min()), int(s[2].stop + z.min() - 1)]
                    for s in ndi.find_objects(parts)
                ]
            )
        )
    assert spans[0] == spans[1]
    return (
        v,
        lab,
        {
            "clock": image.header["descrip"].item().decode().split("Time=")[1],
            "extensions": len(image.header.extensions),
            "shape": v.shape,
            "crc32": zlib.crc32(raw),
            "basilar_k": spans[1],
            "labels_sha256": label_hashes,
        },
    )


def measure(ct, labels):
    # Interpolate between CTA label centroids on opposite banks. Neither MRA nor the fit enters.
    a, b = [np.argwhere(labels[:, :, k] == 1).mean(0) for k in [80, 105]]
    rows = []
    for k in range(70, 108):
        v = ct[:, :, k]
        lab = labels[:, :, k]
        p90 = [
            round(float(np.percentile(v[region], 90))) if region.any() else None
            for region in (lab == 1, np.isin(lab, [4, 35]), np.isin(lab, [6, 36]), lab == 25)
        ]
        if 87 <= k <= 100:
            i, j = map(int, np.rint(a + (b - a) * (k - 80) / 25))
            sample = [
                i,
                j,
                *[round(float(v[i - d : i + d + 1, j - d : j + d + 1].max())) for d in (4, 8)],
            ]
        else:
            sample = [None] * 4
        rows.append([k, *p90, *sample])
    return rows


def draw(ct, rows, destination):
    plt.rcParams.update(
        {
            "font.size": 12,
            "text.color": "#eff5ff",
            "axes.facecolor": BG,
            "figure.facecolor": BG,
            "xtick.color": DIM,
            "ytick.color": DIM,
        }
    )
    fig = plt.figure(figsize=(12, 8), dpi=120)
    fig.text(
        0.053, 0.932, "Basilar signal fades while both carotids stay bright", weight="bold", size=22
    )
    fig.text(
        0.053,
        0.886,
        "TopCoW 012    /    Native axial CTA    /    Patient left on screen right    /    Anterior up",
        color=DIM,
    )
    for n, (k, x, y, title) in enumerate(
        [(80, 140, 175, "Below"), (94, 137, 170, "Inside"), (105, 135, 165, "Above")]
    ):
        ax = fig.add_axes([0.052 + n * 0.304, 0.574, 0.288, 0.245])
        ax.imshow(ct[77:201, 118:189, k].T, cmap="gray", vmin=0, vmax=460, interpolation="nearest")
        ax.add_patch(Rectangle((x - 77 - 8.5, y - 118 - 8.5), 17, 17, fill=False, ec=GOLD, lw=1.6))
        ax.set_title(f"{title} the gap   ·   k {k}", loc="left", size=12, color="white")
        ax.axis("off")
    ax = fig.add_axes([0.09, 0.183, 0.85, 0.309])
    arr = np.asarray(rows, dtype=float)
    k = arr[:, 0]
    ax.axvspan(86.5, 100.5, color=GOLD, alpha=0.10)
    ax.grid(axis="y", color="#435065", alpha=0.5)
    ax.set_xlim(69.5, 107.5)
    ax.set_xticks([70, 75, 80, 86, 90, 95, 101, 105])
    ax.set_ylim(0, 465)
    ax.set_yticks([0, 100, 200, 300, 400])
    ax.set_ylabel("CTA value", color=DIM)
    ax.spines[:].set_visible(False)
    ax.plot(k, arr[:, 2], color=CYAN, lw=2.3, label="Right ICA · p90")
    ax.plot(k, arr[:, 3], color="#b3a6ff", ls="--", lw=2.3, label="Left ICA · p90")
    ax.plot(k, arr[:, 1], color="#f3f6ff", marker=".", lw=2, label="Labeled basilar · p90")
    ax.plot(k, arr[:, 8], color=GOLD, marker="o", ms=4, lw=1.5, label="Gap box · maximum")
    ax.text(93.5, 250, "14 planes", color=GOLD, ha="center", weight="bold")
    ax.legend(
        frameon=False,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=4,
        fontsize=11,
        labelcolor="#ecf3ff",
        columnspacing=1.5,
    )
    fig.text(
        0.09,
        0.103,
        "Native slice index k    /    Gold squares cover 17 x 17 pixels. The graph uses their maxima only at k 87-100.",
        size=11,
        color=DIM,
    )
    fig.text(
        0.09,
        0.05,
        "p90 = 90th percentile within each TopBrain arterial label. CTA display 0-460. Source · Yang et al., TopCoW and TopBrain.",
        size=10,
        color=DIM,
    )
    fig.savefig(destination / "cta.png")
    plt.close(fig)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    ct, labels, c = load_pair_member("ct")
    mr, ml, m = load_pair_member("mr")
    rows = measure(ct, labels)
    gap = rows[17:31]
    assert c["basilar_k"] == [[55, 86], [101, 112]] and m["basilar_k"] == [[50, 98]]
    assert len(gap) == 14 and all(r[1] is None for r in gap)
    unique = len({ct[129:148, 157:180, k].tobytes() for k in range(87, 101)})
    assert unique == 14 and max(r[7] for r in gap) == 65
    assert all(min(r[2:4]) > 390 for r in gap)
    c["unique_patches"] = unique
    # MRA region is sampled on its own grid. Its signal units differ from CTA.
    m["shaft_p90_k76_87"] = [
        round(float(np.percentile(mr[:, :, k][ml[:, :, k] == 1], 90))) for k in range(76, 88)
    ]
    result = {
        "CTA": c,
        "MRA": m,
        "columns": [
            "k",
            "BA_p90",
            "R_ICA_p90",
            "L_ICA_p90",
            "R_SCA_p90",
            "i",
            "j",
            "max_9x9",
            "max_17x17",
        ],
        "profile": rows,
    }
    (out / "interval.json").write_text(json.dumps(result, indent=2) + "\n")
    draw(ct, rows, out)
    print(
        "All 14 gap patches distinct. Maximum in 9x9 and 17x17 windows",
        max(r[7] for r in gap),
        max(r[8] for r in gap),
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
