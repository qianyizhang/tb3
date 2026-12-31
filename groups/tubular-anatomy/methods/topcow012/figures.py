"""Paired native sections and an oblique view of the frozen skeletons."""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle
from review import PEAKS, load_scan, review

BG = "#0d1725"
TEXT = "#edf5ff"
DIM = "#c0d1e2"
COLORS = ["#59e3d3", "#ef9ad0", "#ffbc65", "#9baeff"]
plt.rcParams.update(
    {"font.size": 12, "text.color": TEXT, "axes.facecolor": "black", "figure.facecolor": BG}
)


def page(title, subtitle):
    fig, ax = plt.subplots(1, 2, figsize=(12, 6), dpi=115)
    fig.subplots_adjust(left=0.034, right=0.966, bottom=0.155, top=0.765, wspace=0.045)
    fig.text(0.035, 0.91, title, size=20, weight="bold")
    fig.text(0.035, 0.846, subtitle, color=DIM)
    for a in ax:
        a.axis("off")
    return fig, ax


def bar(ax, x, y, length):
    ax.plot([x, x + length], [y, y], color="white", lw=2)
    ax.text(x, y + 0.52, f"{length} mm", size=10)


def figures(folder):
    out = folder.parent
    metrics = review(folder)
    f, axes = page(
        "The basilar trunk differs below the old starting point",
        "Native coronal maximum projections  /  Patient left on screen right  /  Superior up",
    )
    g, sections = page(
        "Three small peaks lie above a passing branch on MRA",
        "Native sagittal sections  /  Anterior left  /  Superior up  /  Rings mark post-hoc sampling sites",
    )
    for idx, mod in enumerate(["ct", "mr"]):
        ct = mod == "ct"
        v, sp, _, _ = load_scan(mod)
        name = "CTA" if ct else "MRA"
        x, y, z = (137, 169, 96) if ct else (235, 259, 84)
        w, b, h = np.rint(np.array([16, 5, 11]) / sp).astype(int)
        sub = v[x - w : x + w + 1, y - b : y + b + 1, z - h : z + h + 1].max(1)
        a = axes[idx]
        a.imshow(
            sub.T,
            origin="lower",
            extent=[-(w + 0.5) * sp[0], (w + 0.5) * sp[0], -(h + 0.5) * sp[2], (h + 0.5) * sp[2]],
            cmap="gray",
            vmin=40 if ct else 75,
            vmax=345 if ct else 690,
            interpolation="bilinear",
        )
        a.set_title(
            f"{name}   ·   j {y - b}-{y + b}    /    k {z - h}-{z + h}",
            color=TEXT,
            loc="left",
            size=12,
        )
        if ct:
            a.add_patch(Rectangle((-2.5, -4.75), 5, 7, fill=False, lw=1.8, ec=COLORS[2]))
            a.text(3.3, -1.7, "k 87-100", color=COLORS[2], weight="bold")
        else:
            a.annotate(
                "Continuous\nbright trunk",
                xy=(0.8, 0),
                xytext=(5, -2.7),
                color=COLORS[0],
                arrowprops={"arrowstyle": "->", "color": COLORS[0]},
            )
        bar(a, -14, 8.1, 5)
        a = sections[idx]
        i, j, k = (145, 163, 106) if ct else (249, 251, 92)
        w, h = np.rint([8.3 / sp[1], 5.85 / sp[2]]).astype(int)
        sub = v[i, j - w : j + w + 1, k - h : k + h + 1]
        a.imshow(
            sub.T,
            origin="lower",
            extent=[-(w + 0.5) * sp[1], (w + 0.5) * sp[1], -(h + 0.5) * sp[2], (h + 0.5) * sp[2]],
            cmap="gray",
            vmin=25 if ct else 65,
            vmax=330 if ct else 450,
            interpolation="bilinear",
        )
        a.set_title(
            f"{name}   ·   i {i}    /    j {j - w}-{j + w}    /    k {k - h}-{k + h}",
            color=TEXT,
            loc="left",
            size=12,
        )
        for n, (_, u, t) in enumerate(PEAKS[mod]):
            if ct and n == 3:
                continue
            px, py = (u - j) * sp[1], (t - k) * sp[2]
            a.add_patch(Circle((px, py), 0.87, ec=COLORS[n], fill=False, lw=1.4))
            tx, ty = [(-6, 2.5), (2, 4.15), (4.1, 0.4), (4.1, -3.7)][n]
            a.annotate(
                ["Upper", "Second", "Lower", "Passing"][n],
                xy=(px, py),
                xytext=(tx, ty),
                color=COLORS[n],
                arrowprops={"arrowstyle": "-", "color": COLORS[n], "shrinkB": 18},
            )
        bar(a, -7.5, -4.95, 2)
    f.text(
        0.035,
        0.092,
        "Amber box   ·   14 CTA planes with weak signal near the mapped MRA trunk. The projections can overlap branches.",
        color=DIM,
        size=11,
    )
    g.text(
        0.035,
        0.092,
        "The two upper peaks merge on nearby sections. The passing branch continues laterally below the lower candidate.",
        color=DIM,
        size=11,
    )
    for fig, n in [(f, "shaft"), (g, "peaks")]:
        fig.text(
            0.035,
            0.035,
            "Yang et al.   /   TopCoW 2024   /   012      •      Post-hoc research review",
            color=DIM,
            size=10,
        )
        fig.savefig(out / f"{n}.png")
    assert len(metrics["mr"]["tests"]) == 12


def comparison(folder):
    """Render the frozen 3D graph in one oblique projection after the fit."""
    from matplotlib.collections import LineCollection
    from review import PRIOR, previous, read_graph

    prior = json.loads(PRIOR.read_text())
    fit = np.array(
        json.loads(Path("docs/evidence/br030-adjudication.json").read_text())[
            "mra_to_ct_ras_matrix"
        ]
    )
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), dpi=120)
    fig.subplots_adjust(left=0.035, right=0.965, top=0.82, bottom=0.14, wspace=0.04, hspace=0.24)
    fig.text(0.035, 0.935, "Which branches survive a stricter threshold?", size=20, weight="bold")
    fig.text(
        0.035,
        0.88,
        "Common oblique view   /   Native skeletons after rigid alignment   /   Patient left on screen right",
        color=DIM,
    )
    for col, mod in enumerate(["ct", "mr"]):
        v, sp, _, aff = load_scan(mod)
        ct = mod == "ct"
        if not ct:
            aff = fit @ aff

        def project(p, aff=aff):
            xyz = np.einsum("ij,nj->ni", aff[:3, :3], p) + aff[:3, 3]
            assert np.isfinite(xyz).all()
            x, y, z = (xyz - [-5, 219, -185]).T
            return np.array([-x, 0.49 * y + 0.872 * z, -0.872 * y + 0.49 * z]).T

        for row, level in enumerate([150, 200] if ct else [145, 205]):
            a = axes[row, col]
            p, graph = read_graph(folder / f"{mod}-native-{level}.json")
            points = project(p)
            edges = np.array(list(graph.edges))
            # Common physical crop. Do not connect components across clipped regions.
            roi = (np.abs(points - [0, -1, 0]) < [14, 7, 6]).all(1)
            edges = edges[roi[edges].all(1)]
            a.add_collection(
                LineCollection(
                    points[edges, :2], colors="#88e4ed", linewidths=2.2, capstyle="round"
                )
            )
            tips = np.array([i for i in set(edges.ravel()) if graph.degree(i) == 1], dtype=int)
            a.scatter(*points[tips, :2].T, s=23, color="#ff91b1", zorder=4)
            for key in ["L-P1", "Lower"]:
                trace = project(previous(v, sp, prior["paths"][mod][key]))
                a.plot(*trace[:, :2].T, color="#ffc060", ls="--", lw=1.6)
            a.set_aspect("equal")
            a.set_xlim(-12, 12)
            a.set_ylim(-6.8, 5)
            a.set_xticks([])
            a.set_yticks([])
            a.set_title(
                ("CTA" if ct else "MRA") + f"    /    native threshold {level}",
                color=TEXT,
                loc="left",
                size=12,
            )
            bar(a, 7, -6, 3)
    fig.text(0.035, 0.083, "━━   Frozen branches", color="#88e4ed")
    fig.text(0.29, 0.083, "●   Free ends", color="#ff91b1")
    fig.text(0.5, 0.083, "- -   Earlier guided paths with shared endpoints", color="#ffc060")
    fig.text(
        0.035,
        0.036,
        "Yang et al.   /   TopCoW 2024   /   012     •     Overlap in projection does not establish a junction.",
        color=DIM,
        size=10,
    )
    fig.savefig(folder.parent / "branches.png")


if __name__ == "__main__":
    figures(Path(sys.argv[1]))
    comparison(Path(sys.argv[1]))
