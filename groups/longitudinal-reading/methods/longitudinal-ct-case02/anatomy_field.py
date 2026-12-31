"""Fit CT-only boundary displacements for bcbe3365e6. No label or point inputs."""

import argparse
import hashlib
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage as ndi
from scipy import signal

ROOT = Path(".local/longitudinal-ct-case02/raw/inputsTr")
# Approximate upper abdominal crop centers from the uncued axial survey.
# Coordinates are native indices. Axis directions are identical for the two images.
CENTERS = {"BL": (225, 270, 400), "FU": (205, 240, 520)}
HASHES = {
    "BL": "dde83c51e7813e20126c82561b3ca6ae36ef4414a99ab5d9e9777a6e3ceca511",
    "FU": "2e9bf75a2bae77dfc5a3077b1f74e13ecbcb6d806c4d0051e56563f12e3899f1",
}
STEP = 3
HALF = np.array([50, 48, 43])
GRID = np.indices(tuple(HALF * 2 + 1), dtype=np.float32)


def boundary(visit):
    path = ROOT / f"bcbe3365e6_{visit}_img_00.nii.gz"
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != HASHES[visit]:
            raise ValueError(f"Changed CT: {visit}")
    image = nib.load(path)
    spacing = np.asarray(image.header.get_zooms(), float)
    center = np.array(CENTERS[visit])
    radius = np.ceil((HALF * STEP + 9) / spacing).astype(int)
    low = center - radius
    high = center + radius + 1
    if np.any(low < 0) or np.any(high > image.shape):
        raise ValueError("CT does not cover the abdominal crop")
    box = image.dataobj[tuple(map(slice, low, high))].astype(np.float32)
    # Collapse all soft tissue and bone into one class, deliberately discarding
    # detail within the parenchyma. Keep only the interface with fat or air.
    tissue = ndi.gaussian_filter(box, 1.4 / spacing) > -25
    coords = (GRID - HALF[:, None, None, None]) * STEP / spacing[:, None, None, None]
    inside = ndi.map_coordinates(tissue, coords + radius[:, None, None, None], order=0)
    signed = ndi.distance_transform_edt(inside) - ndi.distance_transform_edt(~inside)
    return ndi.gaussian_filter((signed * STEP).clip(-15, 15).astype(np.float32), 1)


def initialize(fixed, moving):
    # Least squared distance mismatch on the central box. No padding in the search.
    margin = 12
    core = fixed[(slice(margin, -margin),) * 3]
    cost = signal.correlate(moving**2, np.ones_like(core), mode="valid", method="fft")
    cost -= 2 * signal.correlate(moving, core, mode="valid", method="fft")
    best = np.array(np.unravel_index(cost.argmin(), cost.shape))
    return (best - margin).astype(np.float32)


def warp(a, field):
    return ndi.map_coordinates(a, GRID + field, order=1, mode="nearest")


def deform(fixed, moving, initial, smoothing_mm):
    field = np.broadcast_to(initial[:, None, None, None], GRID.shape).copy()
    gradient = np.array(np.gradient(fixed))
    # Regularized optical flow on signed distances. Smooth updates spatially,
    # cap total residual displacement and reject any folded field.
    for _ in range(16):
        warped = warp(moving, field)
        g = (gradient + np.array(np.gradient(warped))) * 0.5
        residual = fixed - warped
        update = g * residual / (np.sum(g * g, axis=0) + residual**2 + 1)
        delta = (
            field
            - initial[:, None, None, None]
            + ndi.gaussian_filter(update, (0,) + (smoothing_mm / STEP,) * 3)
        )
        delta *= np.minimum(1, (18 / STEP) / np.maximum(1e-6, np.linalg.norm(delta, axis=0)))
        field = initial[:, None, None, None] + delta
    jac = np.stack([np.gradient(d) for d in field]).transpose(2, 3, 4, 0, 1)
    det = np.linalg.det(jac + np.eye(3, dtype=np.float32))
    if not np.isfinite(det).all() or det.min() <= 0:
        raise ValueError("Non-positive sampled deformation Jacobian")
    return field, [float(det.min()), float(det.max())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=False)
    images = {v: boundary(v) for v in CENTERS}
    fields = {}
    stats = {
        "method_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "inputs": HASHES,
        "centers": CENTERS,
        "step_mm": STEP,
        "half": HALF.tolist(),
    }
    for name, fixed, moving in [
        ("reverse", images["FU"], images["BL"]),
        ("forward", images["BL"], images["FU"]),
    ]:
        initial = initialize(fixed, moving)
        stats[name] = {"start_mm": (initial * STEP).tolist()}
        for scale in [12, 24] if name == "reverse" else [12]:
            key = f"{name}{scale}"
            field, det = deform(fixed, moving, initial, scale)
            fields[key] = field
            stats[name][key] = {"sampled_jacobian_range": det}
    np.savez(out / "fields.npz", **fields)
    stats["field_sha256"] = hashlib.sha256((out / "fields.npz").read_bytes()).hexdigest()
    (out / "fit.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    main()
