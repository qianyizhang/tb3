"""Fixed surface and vascular corrections to the saved CT field. No lesion inputs."""

import hashlib
import json
from pathlib import Path

import anatomy_review as previous
import capsule_slices as slices
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

FIELD = Path(".local/longitudinal-ct-anatomy/fields.npz")
SHA = "0434163cd793182e03c884e5db65769610e12c0ff659fcc3d3333d29854225b3"
BS, FS = (np.array([0.9765625, 0.9765625, z]) for z in (2.0, 2.5))
# Tentative right branch, hilar stem, left turn. Selected from CT stacks.
BL = np.array([[185, 260, 409], [211, 253, 405], [230, 236, 409]], float)
FU = np.array([[170, 225, 530], [194, 224, 527], [215, 201, 531]], float)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Vascular:
    def __init__(self):
        if digest(FIELD) != SHA:
            raise ValueError("Prior deformation changed")
        with np.load(FIELD, allow_pickle=False) as fields:
            self.field = fields["reverse12"]
        self.residual = (BL - np.stack([self.old(p) for p in FU])) * BS

    def old(self, p):
        return previous.project(p, self.field, "FU", "BL", FS, BS)

    def query(self, p, leave=None):
        keep = np.arange(len(FU)) != leave if leave is not None else np.ones(len(FU), bool)
        centers = FU[keep] * FS

        def kernel(q):
            return np.exp(-0.5 * (cdist(q, centers) / 38) ** 2)

        weights = np.linalg.solve(
            kernel(centers) + 0.35 * np.eye(len(centers)), self.residual[keep]
        )
        delta = (kernel((p * FS)[None]) @ weights)[0]
        return self.old(p) + delta / BS * min(1, 6 / max(np.linalg.norm(delta), 1e-8))


class Surface:
    """Interpolate signed axial distances. Only lateral surfaces, no artificial end caps."""

    def __init__(self, root, visit):
        self.spacing = BS if visit == "BL" else FS
        self.planes = np.array(list(slices.BOXES[visit]))
        self.distances = {}
        self.hashes = {}
        for k in self.planes:
            folder = root / f"{visit}-{k}"
            path = folder / "seg/masks.npy"
            receipt = json.loads((folder / "seg/receipt.json").read_text())
            if (
                receipt["boxes"] != [slices.BOXES[visit][k]]
                or receipt["image_sha256"] != digest(folder / "ct.png")
                or receipt["weights_sha256"]
                != "79d8c9dca6db4d69d3f905579e5250af05e859fff9c1f543e89a513c3028ce76"
            ):
                raise ValueError(f"Inconsistent prompt at {folder}")
            self.hashes[str(k)] = digest(path)
            mask = np.load(path, allow_pickle=False)[0].T
            if mask.shape != (512, 512) or mask.dtype != bool or not mask.any():
                raise ValueError(f"Invalid mask at {folder}")
            mask = ndi.binary_fill_holes(mask)
            self.distances[k] = (
                (ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask))
                * self.spacing[0]
            ).astype("f")
        self.cache = {}

    def plane(self, k, leave=None):
        levels = self.planes[self.planes != leave] if leave is not None else self.planes
        if not levels[0] <= k <= levels[-1]:
            raise ValueError("Outside segmented slab")
        a, b = levels[levels <= k][-1], levels[levels >= k][0]
        if a == b:
            return self.distances[a]
        t = (k - a) / (b - a)
        return (1 - t) * self.distances[a] + t * self.distances[b]

    def tree(self, leave):
        if leave not in self.cache:
            pts = []
            for k in range(self.planes[0], self.planes[-1] + 1):
                a = self.plane(k, leave)
                for dim in (0, 1):
                    x, y = np.nonzero(np.diff(a > 0, axis=dim))
                    start = a[x, y]
                    frac = start / (start - a[x + (dim == 0), y + (dim == 1)])
                    pts.append(
                        np.stack(
                            [x + frac * (dim == 0), y + frac * (dim == 1), np.full_like(x, k)], 1
                        )
                    )
            self.cache[leave] = cKDTree(np.vstack(pts) * self.spacing)
        return self.cache[leave]

    def depth(self, p, leave=None):
        tree = self.tree(leave)
        d, index = tree.query(p * self.spacing)
        inside = self.plane(p[2], leave)[tuple(np.rint(p[:2]).astype(int))] > 0
        foot = tree.data[index] / self.spacing
        return d if inside else -d, foot

    def nearest_interior(self, p):
        interior = self.planes[1:-1]
        return int(interior[np.argmin(abs(interior - p[2]))])


def adjust(p, q, baseline, followup, omit=False):
    # Move only in the nearest surface direction. Keep tangential position free.
    a = baseline.nearest_interior(q) if omit else None
    b = followup.nearest_interior(p) if omit else None
    target, _ = followup.depth(p, b)
    actual, foot = baseline.depth(q, a)
    gain = 0.8 * np.exp(-0.5 * (target / 22) ** 2)
    step = np.clip(gain * (target - actual), -6, 6)
    return q + (q - foot) * step / actual if abs(actual) > 0.01 else q
