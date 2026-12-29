"""Evaluate the fixed CT-only field after fitting. Run from the repository root."""

import argparse
import hashlib
import json
from pathlib import Path

import anatomy_field as fit
import nibabel as nib
import numpy as np
import prior_visibility as prior
from scipy import ndimage as ndi

OLD = Path(".local/longitudinal-ct-prior-visibility/measurements.json")
OLD_SHA = "7678f87217d385e47e2021648fea5aaeb82a5d2f2894d2dfaa7f76ad9215d662"


def project(point, field, src, dst, spacing, other):
    grid = (point - fit.CENTERS[src]) * spacing / fit.STEP + fit.HALF
    if (grid < 0).any() or (grid > 2 * fit.HALF).any():
        raise ValueError("Point outside registration field")
    delta = np.array([ndi.map_coordinates(a, grid[:, None], order=1)[0] for a in field])
    return fit.CENTERS[dst] + (grid - fit.HALF + delta) * fit.STEP / other


def interface(ct, p, sp):
    # Nearest low-attenuation and dense interfaces, with the same presmoothing as fit.
    pad = np.ceil(52 / sp).astype(int)
    low = np.rint(p).astype(int) - pad
    high = low + 2 * pad + 1
    box = ct[tuple(map(slice, low, high))].astype(np.float32)
    smooth = ndi.gaussian_filter(box, 1.4 / sp)
    result = {}
    for name, mask in [("low", smooth <= -25), ("dense", smooth >= 180)]:
        candidates = np.argwhere(mask) + low
        distances = np.linalg.norm((candidates - p) * sp, axis=1)
        if len(distances) and distances.min() <= 45:
            index = distances.argmin()
            result[name] = [round(float(distances[index]), 2), candidates[index].tolist()]
        else:
            result[name] = None
    return result


def evaluate(fields, old, rows, images, start_mm):
    (bl, bm, bs, aff), (fu, _, fs, _) = images
    result = {}
    for n in prior.LIVER:
        record = old[str(n)]
        f = prior.point(rows[n], "cog_fu")
        base = prior.point(rows[n], "cog_bl" if n < 8 else "cog_backpropagated")
        mapped, sensitivity = [
            project(f, fields[key], "FU", "BL", fs, bs) for key in ("reverse12", "reverse24")
        ]
        cycle = project(mapped, fields["forward12"], "BL", "FU", bs, fs)
        row = {
            "baseline_ijk": prior.rounded(base),
            "followup_ijk": prior.rounded(f),
            "mapped_ijk": prior.rounded(mapped),
            "mapped_RAS_mm": prior.rounded(nib.affines.apply_affine(aff, mapped)),
            "sensitivity_ijk": prior.rounded(sensitivity),
            "scale_mm": prior.distance(mapped, sensitivity, bs),
            "cycle_mm": prior.distance(cycle, f, fs),
            "from_reference_mm" if n < 8 else "from_projection_mm": prior.distance(
                mapped, base, bs
            ),
            "label": int(bm[tuple(np.rint(mapped).astype(int))]),
            "mapped_HU": prior.contrast(bl, mapped, bs),
            "profile": prior.axial_profile(bl, bs, mapped),
            "interfaces": {
                key: interface(ct, p, s)
                for key, ct, p, s in [
                    ("baseline", bl, base, bs),
                    ("mapped", bl, mapped, bs),
                    ("followup", fu, f, fs),
                ]
            },
        }
        if n < 8:
            initial = fit.CENTERS["BL"] + ((f - fit.CENTERS["FU"]) * fs + start_mm) / bs
            for key, location in (("initial", initial), ("stronger_smoothing", sensitivity)):
                row[key] = [
                    prior.distance(location, base, bs),
                    int(bm[tuple(np.rint(location).astype(int))]),
                ]
            for key in ("fit22", "fit36"):
                earlier = record[key]
                p = np.array(earlier["ijk"])
                row[key] = [
                    earlier["distance_to_baseline_mm"],
                    earlier["label"],
                    interface(bl, p, bs),
                ]
            # Distance to the nearest differently labelled voxel, bounded to a local box.
            low = np.rint(mapped).astype(int) - 45
            patch = bm[tuple(map(slice, low, low + 91))]
            opposite = patch != n if row["label"] == n else patch == n
            row["crossing_mm"] = round(
                float(np.linalg.norm((np.argwhere(opposite) + low - mapped) * bs, axis=1).min()), 2
            )
        if n == 10:
            swap = mapped + np.array([0, 16, 0]) / bs
            five = prior.point(rows[5], "cog_bl")
            low = np.rint(five).astype(int) - 24
            voxels = np.argwhere(bm[tuple(map(slice, low, low + 49))] == 5) + low
            row["trap"] = {
                "offset_to_nearest_5_voxel_mm": round(
                    float(np.linalg.norm((voxels - swap) * bs, axis=1).min()), 2
                ),
                "offset_ijk": prior.rounded(swap),
                "offset_label": int(bm[tuple(np.rint(swap).astype(int))]),
                "distance_to_5_mm": prior.distance(mapped, five, bs),
                "offset_to_5_mm": prior.distance(swap, five, bs),
                "offset_HU": prior.contrast(bl, swap, bs),
                "mapped_pair_mm": prior.distance(mapped, np.array(result[5]["mapped_ijk"]), bs),
                "followup_pair_mm": prior.distance(f, prior.point(rows[5], "cog_fu"), fs),
            }
        result[n] = row
    return result


def render(out, data, old, images):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    gold, cyan, green = "#ffc65b", "#50e9ee", "#b9f780"
    for page, ids in enumerate(((3, 4, 2, 5), (8, 10, 11, 13), (9, 12, 14, 15))):
        controls = page == 0
        fig, axes = plt.subplots(4, 5, figsize=(13.6, 11.6), facecolor="#101925")
        fig.subplots_adjust(
            left=0.065, right=0.99, top=0.874, bottom=0.093, wspace=0.055, hspace=0.22
        )
        for row, n in enumerate(ids):
            r = data[n]
            p = np.array(r["baseline_ijk"])
            f = np.array(r["followup_ijk"])
            m = np.array(r["mapped_ijk"])
            half = 72 if n == 4 else 36
            oldrow = old[str(n)]
            positions = [f, p] + (
                [np.array(oldrow[key]["ijk"]) for key in ("fit22", "fit36")] + [m]
                if controls
                else [m + np.array([0, 0, d]) for d in (-2, 0, 2)]
            )
            for col, point in enumerate(positions):
                ax = axes[row, col]
                ct, mask, spacing, _ = images[int(col == 0)]
                i, j = np.rint((f if not col else p)[:2]).astype(int)
                k = round(point[2])
                roi = np.s_[i - half : i + half + 1, j - half : j + half + 1, k]
                a = ndi.gaussian_filter(ct[roi].T.astype(float), 0.95 / spacing[0])
                ax.imshow(a, vmin=-40, vmax=125, cmap="gray", interpolation="nearest")
                labels = mask[roi].T
                contours = [(n, cyan), (5, green)] if n == 10 else [(n, cyan)]
                for lab, color in contours:
                    if (labels == lab).any():
                        ax.contour(labels == lab, levels=[0.5], colors=[color], linewidths=1.35)
                x, y = point[:2] - [i, j] + half
                if col > 0 and (not controls or col > 1):
                    for sign in (-1, 1):
                        for dx, dy in [(sign, 0), (0, sign)]:
                            ax.plot(
                                [x + dx * 3, x + dx * 6],
                                [y + dy * 3, y + dy * 6],
                                color=gold,
                                lw=1.6,
                            )
                ax.axis("off")
                if not row:
                    heads = (
                        ["Follow-up", "Prior reference", "Old 22 mm", "Old 36 mm", "New field"]
                        if controls
                        else [
                            "Follow-up",
                            "Prior projection",
                            "New  /  -4 mm",
                            "New  /  center",
                            "New  /  +4 mm",
                        ]
                    )
                    ax.set_title(heads[col], fontsize=13, color="white", pad=11)
                text = f"k {k}"
                if controls and col >= 2:
                    error = [r["fit22"][0], r["fit36"][0], r["from_reference_mm"]][col - 2]
                    text += f"     {error:.1f} mm"
                ax.text(
                    0.5,
                    -0.085,
                    text,
                    ha="center",
                    transform=ax.transAxes,
                    color="#e2e9ef",
                    fontsize=10,
                )
            axes[row, 0].text(
                -0.11,
                0.5,
                f"{n:02}",
                transform=axes[row, 0].transAxes,
                ha="right",
                va="center",
                color="white",
                fontsize=16,
                weight="bold",
            )
        title = (
            "Which prior point lands in the correct mask?"
            if controls
            else "Can the new location support a prior match?"
        )
        fig.text(0.022, 0.952, title, fontsize=20, color="white", weight="bold")
        subtitle = (
            "Persistent liver controls   /   distances to prior centroid"
            if controls
            else "Source-new liver findings   /   fixed prior crop across columns"
        )
        fig.text(
            0.022,
            0.919,
            subtitle
            + "     •     Axial CT, native k     •     i right, j down     •     HU -40 to 125     •     Gaussian SD 0.95 mm in plane",
            fontsize=11,
            color="#e0ebf6",
        )
        legend = [
            Line2D(
                [],
                [],
                color=gold,
                marker="+",
                ls="none",
                markersize=12,
                label="Open cross · estimated prior i, j",
            ),
            Line2D([], [], color=cyan, lw=2, label="Solid · source identity"),
        ]
        if 10 in ids:
            legend.append(Line2D([], [], color=green, lw=2, label="Solid · persistent 5"))
        fig.legend(
            handles=legend,
            loc="lower left",
            bbox_to_anchor=(0.012, 0.026),
            ncol=3,
            labelcolor="white",
            frameon=False,
            fontsize=11,
        )
        fig.text(
            0.022,
            0.013,
            "Same scale within rows   /   71 mm fields"
            + (" except 142 mm for 4" if controls else "")
            + "                   Longitudinal-CT v3, Tübingen, CC BY-NC 4.0     •     Cued review",
            fontsize=10,
            color="#ccdbea",
        )
        fig.savefig(out / ("controls.png", "sites-a.png", "sites-b.png")[page], dpi=104)
        plt.close(fig)


def sagittal(out, data, images):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    # Keep the same physical y,z frame in both baseline columns.
    fig, axes = plt.subplots(4, 3, figsize=(10, 11.1), facecolor="#101925")
    fig.subplots_adjust(left=0.072, right=0.984, top=0.88, bottom=0.093, wspace=0.055, hspace=0.20)
    gold, cyan, green = "#ffc65b", "#50e9ee", "#b9f780"
    for row, n in enumerate((8, 10, 11, 15)):
        r = data[n]
        for col, key in enumerate(("followup_ijk", "baseline_ijk", "mapped_ijk")):
            ax = axes[row, col]
            ct, mask, spacing, _ = images[int(col == 0)]
            p = np.array(r[key])
            center = np.array(r["baseline_ijk"]) if col else p
            j, k = np.meshgrid(np.linspace(-36, 36, 181), np.linspace(25, -25, 126))
            # Sample one sagittal slice at the nearest i, interpolating only j and k.
            coords = [center[1] + j / spacing[1], center[2] + k / spacing[2]]
            i = int(np.rint(p[0]))
            plane = ndi.map_coordinates(ct[i].astype(float), coords, order=1)
            ax.imshow(plane, cmap="gray", vmin=-40, vmax=125, extent=(-36, 36, -25, 25))
            labels = ndi.map_coordinates(mask[i], coords, order=0)
            for lab, color in [(n, cyan), (5, green)] if n == 10 else [(n, cyan)]:
                if (labels == lab).any():
                    ax.contour(j, k, labels == lab, levels=[0.5], colors=[color], linewidths=1.4)
            if col:
                x, y = ((p - center) * spacing)[1:]
                for sign in (-1, 1):
                    for a, b in [(sign, 0), (0, sign)]:
                        ax.plot([x + 3 * a, x + 6 * a], [y + 3 * b, y + 6 * b], color=gold, lw=1.8)
            ax.axis("off")
            if not row:
                ax.set_title(
                    ["Follow-up", "Prior projection", "Prior deformation"][col],
                    color="white",
                    fontsize=13,
                    pad=10,
                )
            ax.text(
                0.5,
                -0.09,
                f"i {i}",
                transform=ax.transAxes,
                ha="center",
                color="#cbd6e5",
                fontsize=10,
            )
        axes[row, 0].text(
            -0.07,
            0.5,
            str(n).zfill(2),
            transform=axes[row, 0].transAxes,
            ha="right",
            color="white",
            fontsize=15,
            weight="bold",
        )
    fig.text(
        0.025,
        0.952,
        "Does the proposed site stay inside the liver?",
        color="white",
        fontsize=18,
        weight="bold",
    )
    fig.text(
        0.025,
        0.919,
        "Sagittal CT   /   posterior right, superior up   /   72 x 50 mm   /   fixed prior j, k frame   /   HU -40 to 125",
        color="#d4e3ec",
        fontsize=11,
    )
    fig.legend(
        handles=[
            Line2D(
                [],
                [],
                marker="+",
                markersize=12,
                ls="none",
                color=gold,
                label="Open cross · prior estimate",
            ),
            Line2D([], [], color=cyan, lw=2, label="Solid · target"),
            Line2D([], [], color=green, lw=2, label="Solid · persistent 5"),
        ],
        ncol=3,
        loc="lower left",
        bbox_to_anchor=(0.02, 0.03),
        frameon=False,
        labelcolor="white",
        fontsize=11,
    )
    fig.text(
        0.03,
        0.013,
        "Linear CT reformat, nearest mask   /   native i varies by column   /   Longitudinal-CT v3, Tübingen, CC BY-NC 4.0",
        color="#ccdbea",
        fontsize=10,
    )
    fig.savefig(out / "sagittal.png", dpi=110)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    out = root / "review"
    if out.exists():
        parser.error("Review directory already exists")
    stats = json.loads((root / "fit.json").read_text())
    for path, digest in [
        (OLD, OLD_SHA),
        (Path(fit.__file__), stats["method_sha256"]),
        (root / "fields.npz", stats["field_sha256"]),
    ]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Hash mismatch: {path}")
    rows, images = prior.load()
    with np.load(root / "fields.npz", allow_pickle=False) as fields:
        data = evaluate(
            dict(fields), json.loads(OLD.read_text()), rows, images, stats["reverse"]["start_mm"]
        )
    out.mkdir()
    sagittal(out, data, images)
    render(out, data, json.loads(OLD.read_text()), images)
    with (out / "evaluation.json").open("x") as stream:
        stream.write(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
