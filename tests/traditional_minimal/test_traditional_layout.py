from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from common.graph_data import build_graph  # noqa: E402
from common.matrix_io import clean_adjacency, write_matrix_csv  # noqa: E402
from common.metrics import layout_metrics  # noqa: E402
from traditional_minimal.force_layout import ForceLayoutConfig, force_directed_layout  # noqa: E402
from traditional_minimal.pipeline import run_traditional_pipeline  # noqa: E402
from traditional_minimal.spectral import spectral_initial_layout  # noqa: E402


def sample_matrix() -> np.ndarray:
    return np.array(
        [
            [0, 2, 1, 0, 0],
            [2, 0, 2, 0, 0],
            [1, 2, 0, 1, 0],
            [0, 0, 1, 0, 2],
            [0, 0, 0, 2, 0],
        ],
        dtype=float,
    )


class TraditionalLayoutTests(unittest.TestCase):
    def test_spectral_initial_layout_is_finite_and_two_dimensional(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        positions = spectral_initial_layout(graph.adjacency)
        self.assertEqual(positions.shape, (5, 2))
        self.assertTrue(np.isfinite(positions).all())

    def test_force_directed_layout_runs_and_produces_metrics(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        positions, history = force_directed_layout(
            graph,
            config=ForceLayoutConfig(iterations=24, initial_temperature=0.1),
        )
        self.assertEqual(positions.shape, (5, 2))
        self.assertTrue(np.isfinite(positions).all())
        self.assertGreater(len(history), 0)
        metrics = layout_metrics(graph, positions)
        self.assertEqual(metrics["node_count"], 5)
        self.assertEqual(metrics["edge_count"], 5)
        self.assertGreaterEqual(metrics["weighted_stress"], 0)

    def test_traditional_pipeline_writes_expected_artifacts(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            write_matrix_csv(matrix_path, sample_matrix())
            result = run_traditional_pipeline(matrix_path, tmp_path / "out", name="unit_sample")
            for key in ["layout", "heatmap", "coordinates", "metrics", "report"]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)


if __name__ == "__main__":
    unittest.main()
