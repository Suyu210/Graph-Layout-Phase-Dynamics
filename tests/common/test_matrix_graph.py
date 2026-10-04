from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from common.graph_data import build_graph  # noqa: E402
from common.matrix_io import clean_adjacency, matrix_summary  # noqa: E402


class MatrixGraphTests(unittest.TestCase):
    def test_clean_adjacency_rejects_nonfinite_inputs(self) -> None:
        for value in (np.nan, np.inf, -np.inf):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "finite"):
                    clean_adjacency(np.array([[0.0, value], [value, 0.0]]))

    def test_clean_adjacency_symmetrizes_removes_loops_and_normalizes(self) -> None:
        raw = np.array(
            [
                [9.0, -2.0, 0.0],
                [1.0, 5.0, 4.0],
                [0.0, 0.0, 7.0],
            ]
        )
        cleaned = clean_adjacency(raw)
        self.assertEqual(cleaned.shape, (3, 3))
        self.assertTrue(np.allclose(np.diag(cleaned), 0.0))
        self.assertTrue(np.allclose(cleaned, cleaned.T))
        self.assertEqual(cleaned[0, 1], 0.5)
        self.assertEqual(cleaned[1, 2], 1.0)

    def test_build_graph_extracts_edges_degrees_and_components(self) -> None:
        adjacency = np.array(
            [
                [0.0, 1.0, 0.0, 0.0],
                [1.0, 0.0, 2.0, 0.0],
                [0.0, 2.0, 0.0, 0.0],
                [0.0, 0.0, 0.0, 0.0],
            ]
        )
        graph = build_graph(adjacency)
        self.assertEqual(graph.node_count, 4)
        self.assertEqual(graph.edge_count, 2)
        self.assertEqual(graph.degrees.tolist(), [1, 2, 1, 0])
        self.assertEqual(graph.weighted_degrees.tolist(), [1.0, 3.0, 2.0, 0.0])
        self.assertEqual(graph.components, ((0, 1, 2), (3,)))

    def test_matrix_summary_reports_basic_fields(self) -> None:
        matrix = np.array([[0.0, 1.0], [1.0, 0.0]])
        summary = matrix_summary(matrix)
        self.assertEqual(summary["n"], 2)
        self.assertEqual(summary["nonzero"], 2)
        self.assertEqual(summary["off_diagonal_nonzero"], 2)
        self.assertEqual(summary["density"], 1.0)


if __name__ == "__main__":
    unittest.main()
