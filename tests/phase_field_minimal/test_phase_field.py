from __future__ import annotations

import sys
import tempfile
import unittest
import re
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from common.graph_data import build_graph  # noqa: E402
from common.initial_positions import diverse_initial_positions  # noqa: E402
from common.matrix_io import clean_adjacency, write_matrix_csv  # noqa: E402
from common.sample_matrices import community_32_matrix  # noqa: E402
from phase_field_minimal.config import PhaseFieldConfig  # noqa: E402
from phase_field_minimal.layout import phase_force_layout_trace  # noqa: E402
from phase_field_minimal.phase_dynamics import (  # noqa: E402
    community_phase_targets,
    initialize_phases,
    phase_metrics,
    phase_trace_for_layout_frames,
)
from phase_field_minimal.pipeline import run_phase_field_pipeline  # noqa: E402
from phase_field_minimal.render import _edge_width, _node_radius  # noqa: E402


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


class PhaseFieldTests(unittest.TestCase):
    def test_initial_phases_cover_color_wheel_before_sync(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        theta, _omega = initialize_phases(graph, PhaseFieldConfig())
        hist, _edges = np.histogram(theta, bins=np.linspace(0.0, 2.0 * np.pi, 7))
        self.assertTrue((hist > 0).all())

    def test_community_phase_anchors_keep_target_hues_distinct(self) -> None:
        graph = build_graph(clean_adjacency(community_32_matrix()))
        cfg = PhaseFieldConfig()
        frames = [np.zeros((graph.node_count, 2), dtype=float) for _ in range(240)]
        phases, _omega = phase_trace_for_layout_frames(graph, frames, cfg)
        metrics = phase_metrics(graph, phases, cfg.community_size)
        self.assertGreaterEqual(metrics["minimum_final_community_order"], 0.98)
        self.assertGreaterEqual(metrics["minimum_final_community_hue_separation_degrees"], 70.0)
        targets = community_phase_targets(graph.node_count, cfg.community_size, cfg.community_phase_anchor_offset_degrees)
        self.assertEqual(targets.shape, (graph.node_count,))

    def test_phase_trace_produces_finite_phases_and_metrics(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        initial = diverse_initial_positions(graph.node_count, spread=0.018, seed=41)
        cfg = PhaseFieldConfig(iterations=20, min_iterations=20)
        _pos, _history, frames = phase_force_layout_trace(
            graph,
            initial_positions=initial,
            config=cfg,
            capture_every=5,
            max_frames=8,
        )
        phases, _omega = phase_trace_for_layout_frames(graph, frames, cfg)
        self.assertEqual(len(phases), len(frames))
        self.assertTrue(np.isfinite(np.array(phases)).all())
        metrics = phase_metrics(graph, phases)
        self.assertGreater(metrics["phase_frame_count"], 0)
        self.assertIn("order_parameter_at_40_pct", metrics)
        self.assertIn("community_order_at_40_pct", metrics)
        self.assertIn("final_internal_edge_coherence", metrics)
        self.assertIn("final_bridge_edge_coherence", metrics)
        self.assertIn("minimum_final_community_order", metrics)
        self.assertGreaterEqual(metrics["final_edge_coherence"], 0.0)
        self.assertLessEqual(metrics["final_edge_coherence"], 1.0)

    def test_visual_encoding_uses_weighted_node_area_and_restrained_edges(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        # Nodes 0 and 1 both have two neighbors, but node 1 has larger total coupling.
        self.assertEqual(graph.degrees[0], graph.degrees[1])
        self.assertGreater(graph.weighted_degrees[1], graph.weighted_degrees[0])
        self.assertGreater(_node_radius(graph, 1), _node_radius(graph, 0))
        self.assertLessEqual(_edge_width(2.0, 2.0, is_bridge=False), 5.2)
        self.assertLess(_edge_width(2.0, 2.0, is_bridge=True), _edge_width(2.0, 2.0, is_bridge=False))

    def test_phase_field_pipeline_writes_expected_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            write_matrix_csv(matrix_path, sample_matrix())
            result = run_phase_field_pipeline(
                matrix_path,
                tmp_path / "out",
                name="unit_phase",
                config=PhaseFieldConfig(iterations=24, min_iterations=24),
                capture_every=6,
                max_frames=8,
                duration_seconds=4.0,
            )
            for key in [
                "static_phase_graph",
                "phase_animation",
                "phase_animation_player",
                "phase_animation_gif",
                "coordinates",
                "phases",
                "metrics",
                "report",
            ]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)
            animation = Path(str(result["phase_animation"])).read_text(encoding="utf-8")
            self.assertIn('height="840"', animation)
            self.assertIn('onclick="replayPhaseAnimation(evt)"', animation)
            self.assertIn('dur="4.00s" repeatCount="1" fill="freeze"', animation)
            self.assertIn('repeatCount="1" fill="freeze"', animation)
            self.assertNotIn('repeatCount="indefinite"', animation)
            self.assertNotIn('begin="indefinite"', animation)
            self.assertIn("phase hue", animation)
            self.assertIn("size=sumA", animation)
            self.assertIn("edge width=Aij", animation)
            self.assertIn("clarity=coherence", animation)
            self.assertIn('stroke="#ffffff"', animation)
            self.assertIn("local sync curves", animation)
            self.assertIn("stage", animation)
            self.assertIn("family sync", animation)
            self.assertIn("bridge lag", animation)
            node_cys = [float(value) for value in re.findall(r'<circle cx="[^"]+" cy="([0-9.]+)"', animation)]
            self.assertTrue(node_cys)
            self.assertGreaterEqual(min(node_cys), 190.0)
            stage_positions = re.findall(r'<text x="790" y="([0-9]+)"[^>]*>(random|family sync|bridge lag)', animation)
            self.assertEqual(len({y for y, _label in stage_positions}), 3)
            player = Path(str(result["phase_animation_player"])).read_text(encoding="utf-8")
            self.assertIn("<!doctype html>", player)
            self.assertIn("<svg", player)
            self.assertIn('onclick="replayPhaseAnimation(evt)"', player)
            with Image.open(str(result["phase_animation_gif"])) as gif:
                self.assertTrue(getattr(gif, "is_animated", False))
                self.assertGreater(gif.n_frames, 1)
                self.assertNotEqual(gif.info.get("loop"), 0)

    def test_clean_phase_animation_omits_dashboard_diagnostics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            write_matrix_csv(matrix_path, sample_matrix())
            result = run_phase_field_pipeline(
                matrix_path,
                tmp_path / "out",
                name="unit_phase_clean",
                config=PhaseFieldConfig(iterations=24, min_iterations=24),
                capture_every=6,
                max_frames=8,
                duration_seconds=4.0,
                minimal_ui=True,
            )
            animation = Path(str(result["phase_animation"])).read_text(encoding="utf-8")
            self.assertIn("clean_evolution", str(result["phase_animation"]))
            self.assertNotIn("local sync curves", animation)
            self.assertNotIn("global R(t)", animation)
            self.assertNotIn("family sync", animation)
            self.assertIn('onclick="replayPhaseAnimation(evt)"', animation)
            player = Path(str(result["phase_animation_player"])).read_text(encoding="utf-8")
            self.assertNotIn("<title>", player)


if __name__ == "__main__":
    unittest.main()
