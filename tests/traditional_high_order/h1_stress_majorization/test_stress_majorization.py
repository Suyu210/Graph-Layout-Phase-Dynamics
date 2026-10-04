from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from common.graph_data import build_graph  # noqa: E402
from common.matrix_io import clean_adjacency, write_matrix_csv  # noqa: E402
from traditional_high_order.h1_stress_majorization.pipeline import run_stress_majorization_pipeline  # noqa: E402
from traditional_high_order.h1_stress_majorization.stress_majorization import (  # noqa: E402
    StressMajorizationConfig,
    desired_distances_from_graph,
    shortest_path_distances,
    stress_majorization_layout,
)


def sample_matrix() -> np.ndarray:
    return np.array(
        [
            [0, 1, 0, 0],
            [1, 0, 2, 0],
            [0, 2, 0, 1],
            [0, 0, 1, 0],
        ],
        dtype=float,
    )


class StressMajorizationTests(unittest.TestCase):
    def test_shortest_path_distances_are_finite_for_connected_graph(self) -> None:
        distances = shortest_path_distances(clean_adjacency(sample_matrix()))
        self.assertEqual(distances.shape, (4, 4))
        self.assertTrue(np.isfinite(distances).all())
        self.assertAlmostEqual(float(distances[0, 0]), 0.0)

    def test_layout_is_finite_and_reduces_stress_history(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        positions, history = stress_majorization_layout(
            graph,
            config=StressMajorizationConfig(iterations=24, convergence_tol=0.0),
        )
        self.assertEqual(positions.shape, (4, 2))
        self.assertTrue(np.isfinite(positions).all())
        self.assertGreater(len(history), 1)
        self.assertLessEqual(history[-1], history[0] + 1e-8)
        desired = desired_distances_from_graph(graph, StressMajorizationConfig())
        self.assertEqual(desired.shape, (4, 4))

    def test_pipeline_writes_expected_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            write_matrix_csv(matrix_path, sample_matrix())
            result = run_stress_majorization_pipeline(
                matrix_path,
                tmp_path / "out",
                name="unit_sample",
                config=StressMajorizationConfig(iterations=16),
                max_frames=8,
            )
            for key in ["layout", "stress_history", "animation", "coordinates", "history_csv", "metrics", "report"]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)


if __name__ == "__main__":
    unittest.main()
