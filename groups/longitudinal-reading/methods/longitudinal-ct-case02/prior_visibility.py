"""Post-hoc, private-reference CT review. No inference or source preparation."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage, signal

ROOT = Path(".local/longitudinal-ct-case02/raw")
RECEIPT = Path("groups/longitudinal-reading/examples/longitudinal-ct-case02-selection.json")
LIVER = (2, 3, 4, 5, *range(8, 16))


def point(row, field):
    return np.array(row[field].split(), float) - 0.5


def load():
    receipt = json.loads(RECEIPT.read_text())
    for member in receipt["acquisition"]["files"]:
        path = ROOT / member["member"]
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != member["sha256"]:
                raise ValueError(f"Unexpected source bytes at {path}")
    name = receipt["acquisition"]["patient"]
    with (ROOT / "inputsTr" / f"{name}.csv").open() as stream:
        rows = {int(r["lesion_id"]): r for r in csv.DictReader(stream)}
    images = []
    for visit, folder in [("BL", "inputsTr"), ("FU", "targetsTr")]:
        ct = nib.load(ROOT / "inputsTr" / f"{name}_{visit}_img_00.nii.gz")
        mask = nib.load(ROOT / folder / f"{name}_{visit}_mask_00.nii.gz")
        if ct.shape != mask.shape or not np.array_equal(ct.affine, mask.affine):
            raise ValueError("Mask/CT geometry mismatch")
        images.append(
            (
                np.asarray(ct.dataobj),
                np.asarray(mask.dataobj),
                np.linalg.norm(ct.affine[:3, :3], axis=0),
                ct.affine,
            )
        )
    return rows, images


def distance(a, b, spacing):
    return round(float(np.linalg.norm((a - b) * spacing)), 2)


def sample(data, center, spacing, radius):
    # Smooth in native space before sampling the 2 mm grid.
    extent = np.ceil((radius + 6) / spacing).astype(int)
    low = np.floor(center).astype(int) - extent
    hi = low + 2 * extent + 2
    if np.any(low < 0) or np.any(hi > data.shape):
        raise ValueError("Incomplete patch")
    box = data[tuple(map(slice, low, hi))].astype(float).clip(-50, 200)
    box = ndimage.gaussian_filter(box, 1.25 / spacing)
    axes = [
        np.arange(-radius, radius + 1, 2) / s + c
        for c, s in zip(center - low, spacing, strict=True)
    ]
    return ndimage.map_coordinates(box, np.meshgrid(*axes, indexing="ij"), order=1)


def align(images, seed, fu, radius):
    (bl, _, bs, _), (follow, _, fs, _) = images
    a = sample(bl, seed, bs, radius + 20)
    b = sample(follow, fu, fs, radius)
    r2 = (((np.indices(b.shape) * 2) - radius) ** 2).sum(axis=0)
    shell = ((r2 >= 10**2) & (r2 <= radius**2)).astype(float)
    template = (b - b[shell > 0].mean()) * shell

    def corr(x, y):
        return signal.correlate(x, y, mode="valid", method="fft")

    var = corr(a * a, shell) - corr(a, shell) ** 2 / shell.sum()
    scores = corr(a, template) / np.sqrt(np.maximum(var, 1e-8) * np.sum(template**2))
    index = np.unravel_index(scores.argmax(), scores.shape)
    shift = np.array(index) * 2 - 20
    return seed + shift / bs, round(float(scores[index]), 3), bool((abs(shift) == 20).any())


def contrast(data, c, spacing):
    # Fixed native spheres. Neither shell nor core is a tissue segmentation.
    low = np.floor(c - 10 / spacing).astype(int)
    hi = np.ceil(c + 10 / spacing).astype(int) + 1
    box = data[tuple(map(slice, low, hi))]
    r2 = (((np.indices(box.shape).T + low - c) * spacing) ** 2).sum(axis=-1).T
    inner = box[r2 <= 9]
    outer = box[(r2 >= 36) & (r2 <= 81)]
    return [round(float(np.median(inner)), 1), round(float(np.median(outer)), 1)]


def rounded(p):
    return np.round(p, 3).tolist()


def measure(rows, images):
    (bl, bm, bs, aff), (fu, fm, fs, _) = images
    prior = {n: point(rows[n], "cog_bl") for n in range(1, 8)}
    back = {n: point(rows[n], "cog_backpropagated") for n in range(8, 16)}
    follow = {n: point(r, "cog_fu") for n, r in rows.items()}
    shift = np.median([back[n] * bs - follow[n] * fs for n in back], axis=0)
    results = {}
    for n, r in rows.items():
        f = follow[n]
        p = prior[n] if n in prior else back[n]
        row = {
            "baseline_ijk": rounded(p),
            "baseline_RAS_mm": rounded(nib.affines.apply_affine(aff, p)),
            "followup_ijk": rounded(f),
            "source": r["topology_class"],
            "organ": r["lesion_type"],
            "followup_ml": round(float(r["volume_fu"]) / 1000, 3),
        }
        if n in prior:
            prop = point(r, "cog_propagated")
            row.update(
                forward_error_mm=distance(prop, f, fs),
                forward_hit=bool(fm[tuple(np.rint(prop).astype(int))] == n),
            )
        if n in LIVER:
            seed = (f * fs + shift) / bs
            row["seed_ijk"] = rounded(seed)
            row["baseline_profile"] = axial_profile(bl, bs, p)
            row["followup_profile"] = axial_profile(fu, fs, f)
            row["baseline_HU"] = contrast(bl, p, bs)
            row["followup_HU"] = contrast(fu, f, fs)
            matches = []
            for radius in (22, 36):
                pos, score, edge = align(images, seed, f, radius)
                row[f"fit{radius}"] = {
                    "ijk": rounded(pos),
                    "ncc": score,
                    "boundary": edge,
                    "distance_to_baseline_mm": distance(pos, p, bs),
                    "label": int(bm[tuple(np.rint(pos).astype(int))]),
                    "HU": contrast(bl, pos, bs),
                }
                matches.append(pos)
            row["fit_spread_mm"] = distance(*matches, bs)
            if n in back:
                d, m = min((distance(p, prior[m], bs), m) for m in (2, 3, 4, 5))
                row.update(nearest_persistent=m, nearest_center_mm=d)
                row["offset_labels"] = [
                    int(bm[tuple(np.rint(p + v / bs).astype(int))])
                    for v in np.vstack([np.eye(3), -np.eye(3)]) * 16
                ]
                row["offset_HU"] = [
                    contrast(bl, p + v / bs, bs) for v in np.vstack([np.eye(3), -np.eye(3)]) * 16
                ]
        results[n] = row
    return results


def plate(out, n, row, images):
    from matplotlib import get_data_path
    from PIL import Image, ImageDraw, ImageFont

    def font(size, bold=False):
        return ImageFont.truetype(
            str(
                Path(get_data_path())
                / "fonts"
                / "ttf"
                / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
            ),
            size,
        )

    def label(x, y, t, size=16, color="#ced7e3", bold=False):
        draw.text((x, y), t, font=font(size, bold), fill=color)

    bg = "#101925"
    gold = "#ffc661"
    cyan = "#50e9ee"
    green = "#bcf68d"
    board = Image.new("RGB", (1492, 1172), bg)
    draw = ImageDraw.Draw(board)
    role = "source-new" if n >= 8 else "persistent control"
    label(18, 12, f"Liver {n:02d}    /    {role}", 26, "white", True)
    label(
        595, 17, "Baseline search    •    21 native slices in order    /    follow-up at bottom", 19
    )
    p = np.array(row["baseline_ijk"])
    f = np.array(row["followup_ijk"])
    label(
        18,
        56,
        f"Baseline     i, j, k  {tuple(map(int, np.rint(p)))}     /     "
        + ("automatic projection" if n >= 8 else "source centroid")
        + "      ·      2 mm steps",
        18,
        gold,
        True,
    )
    for band in range(4):
        is_fu = band == 3
        data, mask, _, _ = images[int(is_fu)]
        i, j, k = np.rint(f if is_fu else p).astype(int)
        if is_fu:
            label(
                18,
                842,
                f"Follow-up    +121 days     i, j, k  {(int(i), int(j), int(k))}     /     source centroid     ·     2.5 mm steps",
                18,
                cyan,
                True,
            )
        for col in range(7):
            z = int(k + (col - 3 if is_fu else band * 7 + col - 10))
            region = np.s_[i - 34 : i + 35, j - 34 : j + 35, z]
            plane = data[region].T
            gray = np.uint8(np.clip((plane.astype(float) + 35) * 255 / 160, 0, 255))
            img = Image.fromarray(gray).resize((207, 207), Image.Resampling.NEAREST).convert("RGB")
            labs = mask[region].T
            # Keep the central follow-up slice unmarked.
            if not (is_fu and col == 3):
                for match, color in [(labs == n, cyan), ((labs > 0) & (labs != n), green)]:
                    edge = match & ~ndimage.binary_erosion(match)
                    if edge.any():
                        img.paste(
                            color,
                            (0, 0, 207, 207),
                            Image.fromarray(edge).resize((207, 207), Image.Resampling.NEAREST),
                        )
            x, y = 10 + 211 * col, 91 + band * 248 + int(is_fu) * 39
            board.paste(img, (x, y))
            if not is_fu:
                for offset in (0, 199):
                    draw.line((x + 103, y + offset, x + 103, y + offset + 7), fill=gold, width=3)
                    draw.line((x + offset, y + 103, x + offset + 7, y + 103), fill=gold, width=3)
            label(
                x + 5,
                y + 209,
                f"k {z}" + ("   •   clean" if is_fu and col == 3 else ""),
                16,
                "white" if z == k else "#bbc6d1",
                z == k,
            )
    for x, c, t in [
        (17, gold, "Edge ticks · baseline center line"),
        (375, cyan, "Solid · study label"),
        (620, green, "Solid · other labels"),
    ]:
        draw.line((x, 1121, x + 25, 1121), fill=c, width=3)
        label(x + 34, 1110, t, 16)
    label(880, 1110, "Axial   /   67 mm   /   HU -35 to 125   /   i right, j down", 16)
    label(
        17,
        1140,
        "Private reference review     •     Longitudinal-CT v3, Tübingen, CC BY-NC 4.0     •     Nearest-neighbor display     •     Zero-based slices",
        15,
    )
    board.save(out / f"liver-{n:02d}.png")


def planes(out, results, images):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    for page, ids in enumerate([(8, 9, 10, 11), (12, 13, 14, 15), (2, 3, 4, 5)], 1):
        fig, axes = plt.subplots(4, 6, figsize=(14, 10), facecolor="#101925")
        fig.subplots_adjust(
            left=0.055, right=0.99, top=0.878, bottom=0.083, hspace=0.16, wspace=0.035
        )
        for row, n in enumerate(ids):
            for visit, (data, _, spacing, _) in enumerate(images):
                center = np.array(results[n]["followup_ijk" if visit else "baseline_ijk"])
                low = np.floor(center - 40 / spacing).astype(int)
                hi = np.ceil(center + 40 / spacing).astype(int)
                box = data[tuple(map(slice, low, hi))].astype(float)
                box = ndimage.gaussian_filter(box, 1.25 / spacing)
                for v, (a, b) in enumerate(((0, 1), (0, 2), (1, 2))):
                    ax = axes[row, v + visit * 3]
                    coords = np.broadcast_to((center - low)[:, None, None], (3, 129, 129)).copy()
                    x, y = np.meshgrid(np.linspace(-32, 32, 129), np.linspace(-32, 32, 129))
                    coords[a] += x / spacing[a]
                    coords[b] += y / spacing[b] * (1 if b == 1 else -1)
                    plane = ndimage.map_coordinates(box, coords, order=1)
                    ax.imshow(
                        plane,
                        cmap="gray",
                        vmin=5,
                        vmax=85,
                        interpolation="nearest",
                        extent=(-32, 32, -32, 32),
                    )
                    color = "#50e9ee" if visit else "#ffc661"
                    ax.axis("off")
                    for s in (-1, 1):
                        ax.plot([0, 0], [s * 27, s * 32], color=color, lw=2)
                        ax.plot([s * 27, s * 32], [0, 0], color=color, lw=2)
                    if row == 0:
                        ax.set_title(
                            ("Follow-up" if visit else "Baseline")
                            + "  /  "
                            + ("axial", "coronal", "sagittal")[v],
                            color=color,
                            fontsize=11,
                            pad=8,
                        )
            axes[row, 0].text(
                -0.09,
                0.5,
                str(n).zfill(2),
                transform=axes[row, 0].transAxes,
                ha="right",
                va="center",
                fontsize=15,
                color="white",
            )
        fig.text(
            0.024,
            0.951,
            "Does the focus persist across planes?",
            color="white",
            fontsize=19,
            weight="bold",
        )
        fig.text(
            0.56,
            0.952,
            "Liver    /    "
            + ("source-new" if page < 3 else "persistent")
            + "    /    64 mm fields    /    HU 5 to 85",
            color="white",
            fontsize=12,
        )
        fig.legend(
            handles=[
                Line2D([], [], color=c, lw=2, label=t)
                for c, t in [
                    (
                        "#ffc661",
                        "Baseline ticks · "
                        + ("automatic projection" if page < 3 else "source center"),
                    ),
                    ("#50e9ee", "Follow-up ticks · source center"),
                ]
            ],
            frameon=False,
            loc="lower left",
            bbox_to_anchor=(0.014, 0.028),
            ncol=2,
            labelcolor="white",
            fontsize=11,
        )
        fig.text(
            0.615,
            0.044,
            "Gaussian SD 1.25 mm  ·  linear reformat  ·  review native slices too",
            color="white",
            fontsize=10,
        )
        fig.text(
            0.022,
            0.017,
            "Axial i right, j down    /    Coronal i right, superior up    /    Sagittal j right, superior up                              Longitudinal-CT v3, Tübingen, CC BY-NC 4.0",
            color="#c1ccda",
            fontsize=10,
        )
        fig.savefig(out / f"planes-{page}.png", dpi=105)
        plt.close(fig)


def axial_profile(ct, spacing, p):
    x, y, z = np.rint(p).astype(int)
    a, b = np.ogrid[-10:11, -10:11]
    d = (a * a + b * b) * spacing[0] ** 2
    block = ct[x - 10 : x + 11, y - 10 : y + 11, z - 4 : z + 5]
    core = np.median(block[d <= 9], axis=0)
    ring = np.median(block[(d >= 36) & (d <= 81)], axis=0)
    return (ring - core).tolist()


def featured(out, results, images):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    bg = "#101925"
    fig, axes = plt.subplots(2, 4, figsize=(12, 7.4), facecolor=bg)
    fig.subplots_adjust(left=0.022, right=0.98, top=0.816, bottom=0.125, wspace=0.04, hspace=0.48)
    gold, cyan, green = "#ffc661", "#50e9ee", "#bcf68d"
    fig.text(
        0.023,
        0.93,
        "What would justify changing “new” to “visible in retrospect”?",
        color="white",
        fontsize=18,
        weight="bold",
    )
    fig.text(
        0.023,
        0.87,
        "08    A darker area recurs near the rib. Its position relative to the liver edge remains uncertain.",
        color="white",
        fontsize=13,
    )
    fig.text(
        0.023,
        0.488,
        "10    The nearby dark focus already has a match. Follow-up shows two distinct labels.",
        color="white",
        fontsize=13,
    )
    for j, n in enumerate([8, 10]):
        for col, delta in enumerate([-2, 0, 2, 0] if n == 8 else [0, 1, 0, 3]):
            visit = int(col >= (3 if n == 8 else 2))
            ct, mask, spacing, _ = images[visit]
            i, y, k = np.rint(results[n]["followup_ijk" if visit else "baseline_ijk"]).astype(int)
            z = k + delta
            region = np.s_[i - 36 : i + 37, y - 27 : y + 28, z]
            ax = axes[j, col]
            a = ndimage.gaussian_filter(ct[region].T.astype(float), 1.0 / spacing[0])
            ax.imshow(a, cmap="gray", vmin=-5, vmax=95, interpolation="nearest")
            for m, c in [(n, cyan), (5, green)]:
                inside = mask[region].T == m
                if inside.any():
                    ax.contour(inside, levels=[0.5], colors=[c], linewidths=1.25)
            if not visit:
                for s in (-1, 1):
                    ax.plot([36, 36], [27 + s * 23, 27 + s * 27], color=gold, lw=2)
                    ax.plot([36 + s * 32, 36 + s * 36], [27, 27], color=gold, lw=2)
            ax.axis("off")
            ax.set_title(
                ("Follow-up" if visit else "Baseline") + f"   /   k {z}",
                fontsize=11,
                color=cyan if visit else gold,
                pad=6,
            )
    fig.legend(
        handles=[
            Line2D([], [], color=c, lw=2, label=t)
            for c, t in [
                (gold, "Edge ticks · projected prior site"),
                (cyan, "Solid · follow-up target"),
                (green, "Solid · persistent label 5"),
            ]
        ],
        frameon=False,
        loc="lower left",
        bbox_to_anchor=(0.013, 0.052),
        ncol=3,
        labelcolor="white",
        fontsize=11,
    )
    fig.text(
        0.023,
        0.026,
        "Axial  ·  71 x 54 mm  ·  i right, j down  ·  HU -5 to 95  ·  in-plane Gaussian SD 1 mm  ·  Longitudinal-CT v3, Tübingen, CC BY-NC 4.0",
        fontsize=10,
        color="#ced7e3",
    )
    fig.savefig(out / "two-sites.png", dpi=120)
    plt.close(fig)


def alternatives(out, results, images):
    """Show how moving the center changes the apparent evidence."""
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(4, 6, figsize=(14, 10), facecolor="#101925")
    fig.subplots_adjust(left=0.046, right=0.99, top=0.875, bottom=0.09, hspace=0.25, wspace=0.09)
    ct, _, spacing, _ = images[0]
    for index, n in enumerate(range(8, 16)):
        row = results[n]
        for column, key in enumerate(("baseline_ijk", "fit22", "fit36")):
            ax = axes[index % 4, column + 3 * (index // 4)]
            p = row[key] if not column else row[key]["ijk"]
            i, j, k = np.rint(p).astype(int)
            view = ct[i - 29 : i + 30, j - 29 : j + 30, k].T.astype(float)
            ax.imshow(
                ndimage.gaussian_filter(view, 1 / spacing[0]),
                cmap="gray",
                vmin=-5,
                vmax=95,
                interpolation="nearest",
            )
            for s in (-1, 1):
                ax.plot([29, 29], [29 + s * 25, 29 + s * 29], color="#ffc661", lw=2)
                ax.plot([29 + s * 25, 29 + s * 29], [29, 29], color="#ffc661", lw=2)
            ax.axis("off")
            ax.set_title(f"{n:02}    /    {i}, {j}, {k}", fontsize=10, color="white", pad=4)
            if index % 4 == 0:
                ax.text(
                    0.5,
                    1.19,
                    ("Source projection", "22 mm fit", "36 mm fit")[column],
                    transform=ax.transAxes,
                    ha="center",
                    fontsize=12,
                    color="#ffc661",
                )
    fig.text(
        0.025,
        0.956,
        "How sensitive is the prior site to alignment?",
        color="white",
        fontsize=18,
        weight="bold",
    )
    fig.text(
        0.62,
        0.957,
        "Baseline only   /   native i, j, k   /   58 mm axial fields",
        color="white",
        fontsize=12,
    )
    fig.legend(
        handles=[Line2D([], [], color="#ffc661", lw=2, label="Edge ticks · candidate center")],
        frameon=False,
        loc="lower left",
        bbox_to_anchor=(0.015, 0.028),
        labelcolor="white",
        fontsize=11,
    )
    fig.text(
        0.32,
        0.045,
        "Same scale throughout   /   HU -5 to 95   /   in-plane Gaussian sigma 1 mm   /   i right, j down",
        color="white",
        fontsize=11,
    )
    fig.text(
        0.025,
        0.016,
        "Each column recenters the crop. These are search hypotheses only.                                     Longitudinal-CT v3, Tübingen, CC BY-NC 4.0",
        color="#ced7e3",
        fontsize=10,
    )
    fig.savefig(out / "alignment.png", dpi=105)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    if out.exists():
        parser.error("Choose a fresh output directory")
    rows, images = load()
    out.mkdir(parents=True, exist_ok=False)
    results = measure(rows, images)
    alternatives(out, results, images)
    featured(out, results, images)
    planes(out, results, images)
    for n in LIVER:
        plate(out, n, results[n], images)
    (out / "measurements.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
