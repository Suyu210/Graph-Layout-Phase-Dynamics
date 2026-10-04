from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from common.matrix_io import write_matrix_csv  # noqa: E402
from traditional_high_order.h2_stability_suite.stability import (  # noqa: E402
    StabilityConfig,
    evaluate_traditional_stability,
    rms_layout_distance,
)


def sample_matrix() -> np.ndarray:
    return np.array(
        [
            [0, 1, 1, 0, 0],
            [1, 0, 1, 1, 0],
            [1, 1, 0, 0, 1],
            [0, 1, 0, 0, 1],
            [0, 0, 1, 1, 0],
        ],
        dtype=float,
    )


class StabilityTests(unittest.TestCase):
    def test_rms_layout_distance_is_rotation_invariant(self) -> None:
        positions = np.array([[0, 0], [1, 0], [0, 1], [1, 1]], dtype=float)
        rotation = np.array([[0, -1], [1, 0]], dtype=float)
        rotated = positions @ rotation
        self.assertLess(rms_layout_distance(positions, rotated), 1e-10)

    def test_stability_pipeline_writes_expected_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            write_matrix_csv(matrix_path, sample_matrix())
            result = evaluate_traditional_stability(
                matrix_path,
                tmp_path / "out",
                name="unit_sample",
                config=StabilityConfig(seeds=(3, 5), force_iterations=12, stress_iterations=8),
            )
            for key in ["grid", "force_animation", "stress_animation", "metrics", "summary", "report"]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)
            self.assertEqual(result["runs"], 4)


if __name__ == "__main__":
    unittest.main()
