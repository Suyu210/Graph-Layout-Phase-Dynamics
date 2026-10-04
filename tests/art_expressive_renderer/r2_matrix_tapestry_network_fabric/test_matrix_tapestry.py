from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from art_expressive_renderer.r2_matrix_tapestry_network_fabric import (  # noqa: E402
    MatrixTapestryConfig,
    render_matrix_tapestry_animation_svg,
    render_matrix_tapestry_svg,
    run_matrix_tapestry_pipeline,
)
from common.graph_data import build_graph  # noqa: E402
from common.matrix_io import clean_adjacency, write_matrix_csv  # noqa: E402
from phase_field_minimal.config import PhaseFieldConfig  # noqa: E402


def sample_matrix() -> np.ndarray:
    return np.array(
        [
            [0, 2, 1, 0, 0, 0],
            [2, 0, 2, 0, 0, 0],
            [1, 2, 0, 1, 0, 0],
            [0, 0, 1, 0, 2, 1],
            [0, 0, 0, 2, 0, 2],
            [0, 0, 0, 1, 2, 0],
        ],
        dtype=float,
    )


class MatrixTapestryTests(unittest.TestCase):
    def test_renderer_validates_empty_frames(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                render_matrix_tapestry_svg(
                    Path(tmp) / "tapestry.svg",
                    graph,
                    [],
                    [],
                    title="bad",
                    subtitle="bad",
                )

    def test_renderer_writes_layered_tapestry_svg(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        positions = [
            np.column_stack([np.linspace(0, 1, graph.node_count), np.zeros(graph.node_count)]),
            np.column_stack([np.linspace(0.1, 1.1, graph.node_count), np.linspace(0, 1, graph.node_count)]),
            np.column_stack([np.linspace(0.2, 1.2, graph.node_count), np.linspace(0.2, 1.2, graph.node_count)]),
        ]
        phases = [
            np.linspace(0, np.pi, graph.node_count),
            np.linspace(0.2, np.pi + 0.2, graph.node_count),
            np.linspace(0.4, np.pi + 0.4, graph.node_count),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tapestry = Path(tmp) / "tapestry.svg"
            metrics = render_matrix_tapestry_svg(
                tapestry,
                graph,
                positions,
                phases,
                title="unit tapestry",
                subtitle="unit subtitle",
                config=MatrixTapestryConfig(width=560, height=400, weave_sample_count=3, community_size=3),
            )
            text = tapestry.read_text(encoding="utf-8")
            self.assertIn('id="loom-field"', text)
            self.assertIn('id="community-textile-regions"', text)
            self.assertIn('id="edge-yarn-network"', text)
            self.assertIn('id="bridge-stitches"', text)
            self.assertIn('id="node-knot-field"', text)
            self.assertGreater(metrics["loom_threads"], 0)
            self.assertGreater(metrics["yarn_paths"], 0)
            self.assertGreater(metrics["knot_count"], 0)

    def test_animation_svg_exposes_weaving_layers(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        positions = [
            np.column_stack([np.linspace(0, 1, graph.node_count), np.zeros(graph.node_count)]),
            np.column_stack([np.linspace(0.1, 1.1, graph.node_count), np.linspace(0, 1, graph.node_count)]),
            np.column_stack([np.linspace(0.2, 1.2, graph.node_count), np.linspace(0.2, 1.2, graph.node_count)]),
        ]
        phases = [
            np.linspace(0, np.pi, graph.node_count),
            np.linspace(0.2, np.pi + 0.2, graph.node_count),
            np.linspace(0.4, np.pi + 0.4, graph.node_count),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            animation = Path(tmp) / "animation.svg"
            metrics = render_matrix_tapestry_animation_svg(
                animation,
                graph,
                positions,
                phases,
                title="unit weaving",
                subtitle="unit subtitle",
                config=MatrixTapestryConfig(width=560, height=400, weave_sample_count=3, community_size=3),
            )
            text = animation.read_text(encoding="utf-8")
            self.assertIn("replayMatrixTapestry", text)
            self.assertIn("<animate", text)
            self.assertIn('id="edge-yarn-network"', text)
            self.assertIn('id="node-knot-field"', text)
            self.assertGreater(metrics["animation_duration_seconds"], 0)
            self.assertGreater(metrics["bridge_stitches"], 0)

    def test_pipeline_writes_expected_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            write_matrix_csv(matrix_path, sample_matrix())
            result = run_matrix_tapestry_pipeline(
                matrix_path,
                tmp_path / "out",
                name="unit_matrix_tapestry",
                phase_config=PhaseFieldConfig(
                    iterations=36,
                    min_iterations=36,
                    initial_temperature=0.012,
                    phase_relaxation_steps_per_frame=1,
                    community_size=3,
                ),
                tapestry_config=MatrixTapestryConfig(width=560, height=400, weave_sample_count=12, community_size=3),
                capture_every=4,
                max_frames=14,
            )
            for key in ["tapestry", "animation", "animation_player", "scientific_baseline", "metadata", "report", "comparison_html"]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)
            metadata = json.loads(Path(str(result["metadata"])).read_text(encoding="utf-8"))
            self.assertEqual(metadata["art_direction"], "AEX-R2 Matrix Tapestry Network Fabric")
            self.assertIn("edge_yarn_network", metadata["visual_mappings"])
            self.assertGreater(metadata["tapestry_metrics"]["yarn_paths"], 0)
            self.assertGreater(metadata["animation_metrics"]["knot_count"], 0)


if __name__ == "__main__":
    unittest.main()
