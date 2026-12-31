"""Synthetic native-grid controls. No case data or inference."""

import unittest

import nibabel as nib
import numpy as np
from recover import recover
from scipy import ndimage


def image(data, affine=None):
    result = nib.Nifti1Image(data, np.eye(4) if affine is None else affine)
    result.header.set_xyzt_units("mm")
    return result


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.base = np.zeros((7, 7, 7), np.uint8)
        self.base[2, 3, 3] = 2
        self.donor = np.zeros_like(self.base)
        self.donor[3, 3, 3] = 2

    def run_case(self, affine=None, **kwargs):
        native = image(self.base, affine)
        return recover(native, image(self.donor, affine), native, **kwargs)

    def test_one_layer_preserves_existing_calls(self):
        self.base[5, 3, 3] = 38
        self.donor[2, 3, 3] = 7
        self.donor[4:6, 3, 3] = 2
        result = self.run_case(clearance_mm=0)
        np.testing.assert_array_equal(result.labels[:, 3, 3], [0, 0, 2, 2, 0, 38, 0])
        self.assertEqual(result.counts["no_same_face"], 1)
        self.assertEqual(self.base[3, 3, 3], 0)

    def test_physical_distance_including_exact_limit(self):
        self.base[3, 5, 3] = 37
        for spacing in (0.4, 0.5, 0.6):
            affine = np.array([[0, -spacing, 0, 14], [2, 0, 0, 12], [0, 0, 3, 1], [0, 0, 0, 1]])
            result = self.run_case(affine)
            self.assertEqual(result.counts["near_vein"], int(spacing <= 0.5))
            self.assertEqual(result.counts["accepted"], int(spacing > 0.5))

    def test_separate_components(self):
        for position in ((4, 3, 3), (4, 2, 2)):
            self.base[position] = 2
            self.assertEqual(self.run_case().counts["possible_bridge"], 1)
            self.base[position] = 0

    def test_two_edits_cannot_join_components(self):
        self.base[5, 3, 3] = 2
        self.donor[4, 3, 3] = 2
        result = self.run_case()
        self.assertEqual(result.counts["accepted"], 1)
        self.assertEqual(result.counts["possible_bridge"], 1)

    def test_competing_name_or_missing_face(self):
        self.base[4, 4, 4] = 3
        self.assertEqual(self.run_case().counts["competing_label"], 1)
        self.donor[3, 3, 3] = 3
        self.assertEqual(self.run_case().counts["no_same_face"], 1)

    def test_no_wraparound_or_candidates(self):
        self.donor.fill(0)
        self.base[-1, 0, 0] = 2
        self.base[1, 5, 5] = 48
        self.assertEqual(sum(self.run_case().counts.values()), 0)
        self.donor[0, 0, 0] = 2
        self.assertEqual(self.run_case().counts["no_same_face"], 1)

    def test_invalid_inputs(self):
        base = image(self.base)
        unknown = image(self.donor)
        unknown.header.set_xyzt_units("unknown")
        for bad in (
            unknown,
            image(self.donor.astype(float)),
            image(self.donor[:2]),
            image(self.donor, np.diag([1, 2, 1, 1])),
            image(self.donor * 19),
        ):
            with self.assertRaises(ValueError):
                recover(base, bad, base)
        for value in (-1, float("nan")):
            with self.assertRaises(ValueError):
                self.run_case(clearance_mm=value)

    def test_random_components_and_accounting(self):
        rng = np.random.default_rng(170)
        for _ in range(24):
            self.base = rng.choice([0, 1, 2, 37], (9, 7, 8), p=[0.82, 0.1, 0.07, 0.01]).astype(
                np.uint8
            )
            self.donor = rng.integers(0, 3, self.base.shape, dtype=np.uint8)
            result = self.run_case()
            self.assertEqual(
                sum(result.counts.values()), np.count_nonzero((self.base == 0) & (self.donor > 0))
            )
            np.testing.assert_array_equal(result.labels[self.base > 0], self.base[self.base > 0])
            for level in (1, 3):
                structure = ndimage.generate_binary_structure(3, level)
                for ids in ([1], [2], [1, 2]):
                    before, after = [
                        ndimage.label(np.isin(m, ids), structure)[1]
                        for m in (self.base, result.labels)
                    ]
                    self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
