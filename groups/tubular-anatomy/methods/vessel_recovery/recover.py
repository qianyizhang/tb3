"""Conservative one-layer arterial contour proposals on a common native grid."""

from dataclasses import dataclass

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

FACES = ndimage.generate_binary_structure(3, 1)


@dataclass(frozen=True)
class Recovery:
    labels: np.ndarray
    # Positive arterial proposals on blanks, partitioned by first exclusion.
    counts: dict[str, int]


def labels_on_grid(image, native, maximum: int) -> np.ndarray:
    """Validate NIfTI label storage and scaled values before narrowing to uint8."""
    if (
        len(native.shape) != 3
        or image.shape != native.shape
        or not np.array_equal(image.affine, native.affine)
    ):
        raise ValueError("Expected identical native 3D grids")
    if native.header.get_xyzt_units()[0] != "mm" or image.header.get_xyzt_units()[0] != "mm":
        raise ValueError("Expected native millimeters")
    if not np.issubdtype(image.get_data_dtype(), np.integer):
        raise ValueError("Expected integer label storage")
    values = np.asanyarray(image.dataobj)
    if not (0 <= values.min() and values.max() <= maximum) or not np.array_equal(
        values, values.astype(np.uint8)
    ):
        raise ValueError("Invalid label IDs")
    return values.astype(np.uint8, copy=False)


def recover(dual, proposal, native, *, clearance_mm: float = 1.0) -> Recovery:
    """Use TB56 IDs 0-48 and an arterial-only 0-36 donor. Never read a reference."""
    if not np.isfinite(clearance_mm) or clearance_mm < 0:
        raise ValueError("Expected a finite nonnegative clearance")
    base = labels_on_grid(dual, native, 48)
    donor = labels_on_grid(proposal, native, 36)
    affine = native.affine
    if not np.isfinite(affine).all() or np.linalg.matrix_rank(affine[:3, :3]) != 3:
        raise ValueError("Invalid native transform")

    points = np.argwhere((base == 0) & (donor > 0))
    total = len(points)
    veins = np.argwhere(base > 36)
    if len(veins):
        # Translation cancels in within-grid distances. Retain rotation and shear.
        def physical(ijk):
            return np.einsum("ij,nj->ni", affine[:3, :3], ijk)

        tree = cKDTree(physical(veins))
        distances, _ = tree.query(physical(points))
        points = points[distances > clearance_mm]
    counts = {
        "near_vein": total - len(points),
        "no_same_face": 0,
        "competing_label": 0,
        "possible_bridge": 0,
        "accepted": 0,
    }
    original = np.pad(base, 1)
    result = original.copy()
    # Native i,j,k lexicographic order makes adjacent proposals deterministic.
    # Support must predate the pass. Check contact again on the evolving output.
    for i, j, k in points:
        label = donor[i, j, k]
        box = np.s_[i : i + 3, j : j + 3, k : k + 3]
        if not np.any(original[box][FACES] == label):
            counts["no_same_face"] += 1
            continue
        local = result[box]
        if np.any((local != 0) & (local != label)):
            counts["competing_label"] += 1
            continue
        # All 26 old neighbors must already belong to a single face-connected
        # piece inside this cube. This sufficient test can reject safe edits.
        if ndimage.label(local, structure=FACES)[1] != 1:
            counts["possible_bridge"] += 1
            continue
        local[1, 1, 1] = label
        counts["accepted"] += 1
    return Recovery(result[1:-1, 1:-1, 1:-1].copy(), counts)
