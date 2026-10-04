from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from common.initial_positions import diverse_initial_positions  # noqa: E402
from common.sample_matrices import community_32_matrix  # noqa: E402


class InitialConditionTests(unittest.TestCase):
    def test_community_32_matrix_shape_and_symmetry(self) -> None:
        matrix = community_32_matrix()
        self.assertEqual(matrix.shape, (32, 32))
        self.assertTrue(np.allclose(matrix, matrix.T))
        self.assertTrue(np.allclose(np.diag(matrix), 0.0))

    def test_diverse_initial_positions_are_reproducible(self) -> None:
        a = diverse_initial_positions(32, spread=0.018, seed=41)
        b = diverse_initial_positions(32, spread=0.018, seed=41)
        self.assertTrue(np.allclose(a, b))
        self.assertEqual(a.shape, (32, 2))

    def test_diverse_initial_positions_mix_far_cluster_and_overlap(self) -> None:
        pos = diverse_initial_positions(32, spread=0.018, seed=41)
        radii = np.linalg.norm(pos, axis=1)
        distances = np.linalg.norm(pos[:, None, :] - pos[None, :, :], axis=2)
        distances[distances == 0.0] = np.inf
        nearest = distances.min(axis=1)
        self.assertGreater(float(np.quantile(radii, 0.90)), 0.75)
        self.assertLess(float(np.quantile(nearest, 0.20)), 0.015)
        for start in range(0, 32, 8):
            block = radii[start : start + 8]
            self.assertGreater(float(block.max() - block.min()), 0.45)


if __name__ == "__main__":
    unittest.main()
