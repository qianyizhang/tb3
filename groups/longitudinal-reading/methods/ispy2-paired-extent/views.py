"""Matched patient-space crops for the P03 follow-up."""

import json
import sys
from pathlib import Path

import numpy as np
from paired import FOCUS, exam, split, threshold, transfer
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi


def text(page, x, y, label, size=20, bold=False, color="#e6edf6"):
    path = "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if bold else "") + ".ttf"
    try:
        font = ImageFont.truetype(path, size)
    except OSError:
        font = ImageFont.load_default(size=size)
    ImageDraw.Draw(page).text((x, y), label, font=font, fill=color)


def tile(page, arr, x, y, w, h, level):
    px = np.clip(arr.astype(float) * 255 / level, 0, 255).astype("uint8")
    page.paste(Image.fromarray(px.T[::-1]).resize((w, h), Image.Resampling.BILINEAR), (x, y))


def render(out, limit):
    ref = exam(2)
    small = Image.new("RGB", (1340, 235 + limit * 201), "#111b28")
    context = Image.new("RGB", (1320, 240 + limit * 282), "#111b28")
    text(small, 28, 16, "Does the separate focus persist?", 32, True)
    text(
        small,
        28,
        66,
        "Right breast   /   Gold ticks mark the transferred target. The baseline and follow-up views use the same physical scale.",
    )
    text(context, 28, 16, "Which distant signals connect beyond the box?", 32, True)
    text(
        context,
        28,
        66,
        "P03   /   Same physical region transferred from visit 2. The last two columns partition signal beyond 25 mm.",
    )
    for j, title in enumerate(
        ["Precontrast", "Early, k - 1", "Early, k", "Early, k + 1", "Late, k", "70% mask ± 1"]
    ):
        text(small, 155 + 196 * j, 107, title, 20, True)
    for j, title in enumerate(
        ["Early minus pre", "Late minus pre", "All selected", "Crossing edge", "Other distant"]
    ):
        text(context, 160 + 229 * j, 111, title, 20, True)
    for v in range(1, limit + 1):
        row = json.loads((out / f"V{v}.json").read_text())
        scan = ref if v == 2 else exam(v)
        shift = row["registration"]["mean"]
        r = transfer(ref, scan, shift)
        mask, floor = threshold(r)
        inside, far, cross = split(r, mask)
        b = r.images[0]
        e = r.images[2] - b
        late = r.images[5] - b
        point = scan.native(ref.world(FOCUS) + shift) - r.start
        k = round(point[2])
        a = np.mgrid[-90:91, -90:91] * 0.2 / scan.sp[:2, None, None] + point[:2, None, None]
        y = 151 + 201 * (v - 1)
        text(small, 25, y + 45, f"V{v}", 30, True)
        text(small, 25, y + 91, f"k = {k + r.start[2]}")
        for j, img in enumerate(
            [
                b[:, :, k],
                e[:, :, k - 1],
                e[:, :, k],
                e[:, :, k + 1],
                late[:, :, k],
                inside[:, :, k - 1 : k + 2].any(axis=2),
            ]
        ):
            x = 155 + 196 * j
            panel = ndi.map_coordinates(img.astype(float), a, order=0 if j == 5 else 1)
            tile(small, panel, x, y, 181, 181, 1 if j == 5 else 3 * floor)
            draw = ImageDraw.Draw(small)
            for dx, dy in [(-1, 0), (0, -1)]:
                draw.line(
                    [x + 90 + dx * 31, y + 90 + dy * 31, x + 90 + dx * 43, y + 90 + dy * 43],
                    fill="#ffd075",
                    width=3,
                )
        y = 151 + 282 * (v - 1)
        text(context, 25, y + 86, f"V{v}", 30, True)
        text(
            context,
            25,
            y + 135,
            ("Matched" if row["registration"]["reliable"] else "Uncertain"),
            17,
        )
        for j, img in enumerate([e, late, inside, cross, far & ~cross]):
            tile(
                context,
                img[r.cut].max(axis=2),
                160 + j * 229,
                y,
                210,
                254,
                3 * floor if j < 2 else 1,
            )
        del r, scan
    for page, first, second, name in [
        (
            small,
            "Early and late show phases 2 and 5 minus precontrast. The mask projects three slices. Each panel spans 36 mm.",
            "Native axial k, anterior up, patient right at right. Signal displayed from zero to 3x the visit floor. No tissue labels.",
            "target",
        ),
        (
            context,
            "Axial maximum projections, anterior up, patient right at right. Subtractions displayed from zero to 3x the visit floor.",
            "White indicates qualifying signal in the last three panels. A connection does not identify tissue. Each panel spans 55 x 67 mm.",
            "distance",
        ),
    ]:
        text(page, 25, page.height - 82, first, 19)
        text(page, 25, page.height - 48, second, 19)
        page.save(out / (name + ".png"))


if __name__ == "__main__":
    render(Path(sys.argv[1]), int(sys.argv[2]))
