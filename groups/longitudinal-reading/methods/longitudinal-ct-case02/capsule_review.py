"""Post-hoc checks for fixed surface and portal-region correspondence."""

import argparse
import json
from pathlib import Path

import capsule_map as model
import numpy as np
import prior_visibility as prior

BS, FS = model.BS, model.FS
LOCK = "9f73115c312598e95bad3694b938c3e206009848dfcbdbda1e5f9a4ca7ae15e8"


def metric(p, q):
    return prior.distance(p, q, BS)


def bounded(d):
    return round(float(d), 2)


def audit(root):
    if model.digest(Path(model.__file__)) != LOCK:
        raise ValueError("Changed mapping recipe")
    vascular = model.Vascular()
    bl, fu = (model.Surface(root / "slices", v) for v in ("BL", "FU"))
    results = {
        "mapping_sha256": LOCK,
        "mask_hashes": [bl.hashes, fu.hashes],
        "anchors": [],
        "sites": {},
    }
    for i, (p, q) in enumerate(zip(model.FU, model.BL, strict=True)):
        positions = (vascular.old(p), vascular.query(p), vascular.query(p, i))
        results["anchors"].append(
            {"FU": p.tolist(), "BL": q.tolist(), "errors_mm": [metric(x, q) for x in positions]}
        )
    rows, images = prior.load()
    (ct, mask, _, aff), (_, _, _, _) = images
    for n in prior.LIVER:
        p = prior.point(rows[n], "cog_fu")
        reference = prior.point(rows[n], "cog_bl" if n < 8 else "cog_backpropagated")
        old = vascular.old(p)
        vessel = vascular.query(p)
        cap = model.adjust(p, old, bl, fu)
        both = model.adjust(p, vessel, bl, fu)
        cases = {"previous": old, "surface": cap, "vascular": vessel, "combined": both}
        variants = [model.adjust(p, vascular.query(p, i), bl, fu) for i in range(3)]
        variants.append(model.adjust(p, vessel, bl, fu, omit=True))
        d, foot = fu.depth(p)
        record = {
            "followup": prior.rounded(p),
            "prior": prior.rounded(reference),
            "fu_depth": bounded(d),
            "fu_foot": prior.rounded(foot),
            "prior_depth": bounded(bl.depth(reference)[0]),
            "nearest_anchor_mm": bounded(min(np.linalg.norm((model.FU - p) * FS, axis=1))),
            "omitted_k": [bl.nearest_interior(vessel), fu.nearest_interior(p)],
            "sensitivity": [
                [metric(x, both), int(mask[tuple(np.rint(x).astype(int))])] for x in variants
            ],
            "methods": {},
        }
        for name, x in cases.items():
            depth, near = bl.depth(x)
            record["methods"][name] = {
                "ijk": prior.rounded(x),
                "RAS_mm": prior.rounded(aff[:3, :3] @ x + aff[:3, 3]),
                "error_mm" if n < 8 else "to_projection_mm": metric(x, reference),
                "motion_mm": metric(x, old),
                "depth": bounded(depth),
                "foot": prior.rounded(near),
                "label": int(mask[tuple(np.rint(x).astype(int))]),
                "HU": prior.contrast(ct, x, BS),
            }
        if n == 10:
            shifted = both + np.array([0, 16, 0]) / BS
            record["swap_label"] = int(mask[tuple(np.rint(shifted).astype(int))])
            record["shift_to_5_mm"] = metric(shifted, prior.point(rows[5], "cog_bl"))
        if n == 8:
            record["combined_profile"] = prior.axial_profile(ct, BS, both)
            record["projection_profile"] = prior.axial_profile(ct, BS, reference)
            record["drop_depths"] = [
                bounded(bl.depth(x, bl.nearest_interior(x))[0]) for x in [reference, both]
            ]
            record["drop_fu"] = bounded(fu.depth(p, fu.nearest_interior(p))[0])
        results["sites"][n] = record
    return results, images, (bl, fu)


def render(out, results, images, surfaces):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from scipy import ndimage as ndi

    cyan, orange, green, pink = "#44e2f1", "#ffbd58", "#b5f583", "#fc98d5"
    bg = "#101925"

    def base(n, m, title, description, h):
        fig, axes = plt.subplots(n, m, figsize=(13, h), facecolor=bg)
        fig.subplots_adjust(
            left=0.065, right=0.983, top=1 - 1.15 / h, bottom=0.95 / h, hspace=0.2, wspace=0.05
        )
        fig.text(0.026, 1 - 0.38 / h, title, fontsize=19, weight="bold", color="white")
        fig.text(0.026, 1 - 0.68 / h, description, fontsize=11, color="#d8e5ed")
        return fig, axes

    def finish(fig, name, legend, caption):
        h = fig.get_figheight()
        lines = [
            Line2D([], [], color=c, ls=style, marker=mark, lw=1.7, markersize=11, label=lab)
            for c, style, mark, lab in legend
        ]
        fig.legend(
            handles=lines,
            ncol=len(lines),
            frameon=False,
            loc="lower left",
            bbox_to_anchor=(0.015, 0.32 / h),
            labelcolor="white",
            fontsize=10,
        )
        fig.text(
            0.025,
            0.15 / h,
            caption + "    /    Longitudinal-CT v3, Tübingen, CC BY-NC 4.0",
            color="#c2d3df",
            fontsize=10,
        )
        fig.savefig(out / name, dpi=108)
        plt.close(fig)

    def rowlabel(ax, text):
        ax.text(
            -0.09,
            0.5,
            text,
            ha="right",
            va="center",
            transform=ax.transAxes,
            color="white",
            weight="bold",
            fontsize=14,
        )

    def axial(ax, visit, center, point, k, n, half=35, omit=False, soft=False):
        i, j = np.rint(center[:2]).astype(int)
        region = np.s_[i - half : i + half + 1, j - half : j + half + 1]
        ct, labels, spacing, _ = images[visit]
        raw = ct[(*region, k)].T.astype(float)
        a = ndi.gaussian_filter(raw, 1.15 / spacing[0])
        ax.imshow(
            a,
            vmin=0 if soft else -35,
            vmax=80 if soft else 125,
            cmap="gray",
            interpolation="nearest",
        )
        if not soft:
            surf = surfaces[visit]
            for drop, color, style in [(None, cyan, "-")] + (
                [(surf.nearest_interior(point), pink, "--")] if omit else []
            ):
                plane = surf.plane(k, drop)[region].T
                if plane.min() < 0 < plane.max():
                    ax.contour(
                        plane, levels=[0], colors=[color], linewidths=1.3, linestyles=[style]
                    )
            mask = labels[(*region, k)].T == n
            if mask.any() and not mask.all():
                ax.contour(mask, levels=[0.5], colors=[green], linewidths=1.5)
        if point is not None:
            x, y = point[:2] - np.array([i, j]) + half
            for a, b in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                ax.plot([x + 3 * a, x + 6 * a], [y + 3 * b, y + 6 * b], color=orange, lw=1.6)
        ax.axis("off")
        ax.text(
            0.5, -0.078, f"k {k}", transform=ax.transAxes, ha="center", fontsize=10, color="#e3e9ef"
        )

    legend = [
        (cyan, "-", None, "Liver estimate"),
        (green, "-", None, "Source lesion"),
        (orange, "none", "+", "Open cross · prior location"),
    ]
    fig, axes = base(
        3,
        4,
        "Does the liver surface resolve the match?",
        "Axial CT   /   fixed prior crop in each row   /   2 and 3 have prior labels   /   8 has only a projected location",
        10.8,
    )
    for i, n in enumerate([2, 3, 8]):
        r = results["sites"][n]
        p, q = np.array(r["followup"]), np.array(r["prior"])
        rowlabel(axes[i, 0], f"{n:02}")
        for j, x in enumerate(
            [
                p,
                q,
                np.array(r["methods"]["previous"]["ijk"]),
                np.array(r["methods"]["combined"]["ijk"]),
            ]
        ):
            ax = axes[i, j]
            axial(
                ax,
                int(j == 0),
                p if not j else q,
                None if not j or (j == 1 and n != 8) else x,
                int(np.rint(x[2])),
                n,
            )
            if not i:
                ax.set_title(
                    [
                        "Follow-up",
                        "Prior label or projection",
                        "Previous field",
                        "Surface + landmarks",
                    ][j],
                    color="white",
                    fontsize=12,
                    pad=9,
                )
    finish(
        fig,
        "focus.png",
        legend,
        "69 mm fields   /   i right, j down   /   HU -35 to 125   /   Gaussian SD 1.15 mm",
    )
    fig, axes = base(
        3,
        4,
        "Finding 8   /   Two locations at similar depth",
        "Dashed contours omit the nearest prompted plane per row. Each cross keeps the same i, j across adjacent slices.",
        10.8,
    )
    r = results["sites"][8]
    for i, x in enumerate([r["followup"], r["prior"], r["methods"]["combined"]["ijk"]]):
        rowlabel(axes[i, 0], ["FU", "P", "C"][i])
        for j, offset in enumerate([-2, -1, 0, 1]):
            p = np.array(x)
            axial(
                axes[i, j],
                int(i == 0),
                p if i == 0 else np.array(r["prior"]),
                p,
                round(p[2]) + offset,
                8,
                32,
                True,
            )
            if not i:
                axes[i, j].set_title(
                    ["Two below", "One below", "Center", "One above"][j], color="white", fontsize=12
                )
    finish(
        fig,
        "surface.png",
        [
            *legend[:2],
            (pink, "--", None, "Omit nearest slice"),
            (orange, "none", "+", "Open cross · query"),
        ],
        "FU follow-up   /   P projection   /   C combined   /   axial HU -35 to 125   /   i right, j down",
    )
    fig, axes = base(
        3,
        6,
        "Can we trace the same portal-region landmarks?",
        "A  Right branch candidate      B  Hilar stem candidate      C  Left turn candidate      /      follow each across adjacent slices",
        8.2,
    )
    for i in range(3):
        rowlabel(axes[i, 0], "ABC"[i])
        for j in range(6):
            visit = int(j >= 3)
            p = [model.BL, model.FU][visit][i]
            axial(axes[i, j], visit, p, p, int(p[2]) + j % 3 - 1, 0, 31, False, True)
            if not i:
                axes[i, j].set_title(["Prior", "Follow-up"][visit], color="white", fontsize=11)
    finish(
        fig,
        "vascular.png",
        [
            (
                orange,
                "none",
                "+",
                "Open cross · manually selected i, j   /   center slice of each triplet is the landmark",
            )
        ],
        "Axial 62 mm fields   /   i right, j down   /   HU 0 to 80   /   Gaussian SD 1.15 mm",
    )
    for idx, ids in enumerate(((9, 10, 11, 12), (13, 14, 15, 5))):
        fig, axes = base(
            4,
            5,
            "Local check   /   Is there a distinct prior focus?",
            "Each row uses a fixed prior field around the combined estimate. The three right columns span 8 mm.",
            12,
        )
        for i, n in enumerate(ids):
            r = results["sites"][n]
            f, p, q = (
                np.array(r["followup"]),
                np.array(r["methods"]["previous"]["ijk"]),
                np.array(r["methods"]["combined"]["ijk"]),
            )
            rowlabel(axes[i, 0], f"{n:02}")
            for j, x in enumerate([f, p, q, q, q]):
                axial(
                    axes[i, j],
                    int(j == 0),
                    q if j else f,
                    x if j else None,
                    round(x[2]) + [0, 0, -2, 0, 2][j],
                    n,
                )
                if not i:
                    axes[i, j].set_title(
                        ["Follow-up", "Previous", "Combined -4 mm", "Combined", "Combined +4 mm"][
                            j
                        ],
                        color="white",
                        fontsize=11,
                    )
        finish(
            fig,
            f"others-{idx}.png",
            legend,
            "Axial 69 mm fields   /   i right, j down   /   HU -35 to 125   /   Gaussian SD 1.15 mm",
        )


def margin_check(surf, ct, p, spacing, leave=None):
    # Post-hoc edge contamination test at fixed locations, never a new search.
    low = np.floor(p - 10 / spacing).astype(int)
    high = np.ceil(p + 10 / spacing).astype(int) + 1
    region = tuple(map(slice, low, high))
    voxels = ct[region]
    pts = np.moveaxis(np.indices(voxels.shape), 0, -1) + low
    radius = np.linalg.norm((pts - p) * spacing, axis=-1)
    inside = np.stack(
        [surf.plane(k, leave)[region[:2]] > 0 for k in range(low[2], high[2])], axis=2
    )
    d = surf.tree(leave).query(pts * spacing)[0]
    valid = inside & (d >= 2)
    core = radius <= 3
    shell = (radius >= 6) & (radius <= 9)

    def summary(area):
        keep = area & valid
        return [
            int(keep.sum()),
            int(area.sum()),
            float(np.median(voxels[keep])) if keep.any() else None,
        ]

    return {"core": summary(core), "shell": summary(shell)}


def checks(images, bl, fu, results):
    answer = {}
    for v, (_ct, mask, _spacing, _), surf, points in zip(
        ("BL", "FU"), images, (bl, fu), (model.BL, model.FU), strict=True
    ):
        counts = {}
        for k in range(int(surf.planes[0]), int(surf.planes[-1]) + 1):
            labels = mask[:, :, k]
            if not labels.any():
                continue
            liver = surf.plane(k) > 0
            for n in np.unique(labels):
                if int(n) not in prior.LIVER:
                    continue
                pair = counts.setdefault(str(n), [0, 0])
                pair[0] += int(((labels == n) & liver).sum())
                pair[1] += int((labels == n).sum())
        answer[v] = {
            "within_slab": counts,
            "landmark_labels": [int(mask[tuple(p.astype(int))]) for p in points],
        }
    r = results["sites"][8]
    for key, v, x in [
        ("projection", 0, r["prior"]),
        ("combined", 0, r["methods"]["combined"]["ijk"]),
        ("followup", 1, r["followup"]),
    ]:
        p = np.array(x)
        surf = (bl, fu)[v]
        ct, _, spacing, _ = images[v]
        answer[key] = [
            margin_check(surf, ct, p, spacing, drop) for drop in [None, surf.nearest_interior(p)]
        ]
    return answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output")
    results, images, surfaces = audit(args.root)
    args.output.mkdir(parents=True)
    results["checks"] = checks(images, *surfaces, results)
    render(args.output, results, images, surfaces)
    (args.output / "measurements.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
