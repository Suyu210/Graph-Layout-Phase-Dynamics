from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from art_expressive_renderer.r1_long_exposure_network_poster import (  # noqa: E402
    LongExposurePosterConfig,
    render_long_exposure_animation_svg,
    render_long_exposure_poster_svg,
    run_long_exposure_poster_pipeline,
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


class LongExposurePosterTests(unittest.TestCase):
    def test_renderer_validates_empty_frames(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                render_long_exposure_poster_svg(
                    Path(tmp) / "poster.svg",
                    graph,
                    [],
                    [],
                    title="bad",
                    subtitle="bad",
                )

    def test_renderer_writes_layered_svg(self) -> None:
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
            poster = Path(tmp) / "poster.svg"
            metrics = render_long_exposure_poster_svg(
                poster,
                graph,
                positions,
                phases,
                title="unit poster",
                subtitle="unit subtitle",
                config=LongExposurePosterConfig(width=500, height=360, exposure_sample_count=3),
            )
            text = poster.read_text(encoding="utf-8")
            self.assertIn('id="edge-exposure"', text)
            self.assertIn('id="node-trails"', text)
            self.assertIn('id="final-node-state"', text)
            self.assertGreater(metrics["node_trail_segments"], 0)
            self.assertGreater(metrics["edge_exposure_segments"], 0)

    def test_animation_svg_exposes_build_up_layers(self) -> None:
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
            metrics = render_long_exposure_animation_svg(
                animation,
                graph,
                positions,
                phases,
                title="unit animation",
                subtitle="unit subtitle",
                config=LongExposurePosterConfig(width=500, height=360, exposure_sample_count=3),
            )
            text = animation.read_text(encoding="utf-8")
            self.assertIn('id="animated-edge-exposure"', text)
            self.assertIn('id="animated-node-trails"', text)
            self.assertIn("replayLongExposure", text)
            self.assertIn("<animate", text)
            self.assertGreater(metrics["animation_duration_seconds"], 0)

    def test_pipeline_writes_expected_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            write_matrix_csv(matrix_path, sample_matrix())
            result = run_long_exposure_poster_pipeline(
                matrix_path,
                tmp_path / "out",
                name="unit_long_exposure",
                phase_config=PhaseFieldConfig(
                    iterations=36,
                    min_iterations=36,
                    initial_temperature=0.012,
                    phase_relaxation_steps_per_frame=1,
                    community_size=3,
                ),
                poster_config=LongExposurePosterConfig(width=520, height=380, exposure_sample_count=12, community_size=3),
                capture_every=4,
                max_frames=14,
            )
            for key in ["poster", "animation", "animation_player", "scientific_baseline", "metadata", "report", "comparison_html"]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)
            metadata = json.loads(Path(str(result["metadata"])).read_text(encoding="utf-8"))
            self.assertEqual(metadata["base_object"], "G_dynamic = {V, E, W, X(t), Theta(t), C(t)}")
            self.assertGreater(metadata["poster_metrics"]["node_trail_segments"], 0)
            self.assertGreater(metadata["animation_metrics"]["node_trail_segments"], 0)


if __name__ == "__main__":
    unittest.main()
