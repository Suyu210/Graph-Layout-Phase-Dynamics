from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))

from art_expressive_renderer.r1_long_exposure_network_poster.audio_driven import (  # noqa: E402
    AudioDrivenLongExposureConfig,
    expressive_live_audio_config,
    peak_aware_audio_config,
    peak_aware_soft_pulse_audio_config,
    peak_aware_soft_pulse_lite_audio_config,
    peak_aware_coherence_breath_audio_config,
    extract_audio_envelope,
    render_audio_driven_long_exposure_animation_svg,
    render_audio_driven_long_exposure_poster_svg,
    resample_audio_envelope,
    run_audio_driven_long_exposure_pipeline,
    write_audio_synced_player_html,
)
from audio_sparse_art.r1_time_frequency_sparse_art.audio_io import synthesize_demo_audio, write_wav_mono16  # noqa: E402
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


def small_config() -> AudioDrivenLongExposureConfig:
    return AudioDrivenLongExposureConfig(
        width=560,
        height=420,
        exposure_sample_count=8,
        edge_sample_stride=1,
        community_size=3,
        frame_size=256,
        hop_size=128,
        max_frequency_hz=1800.0,
        low_band_max_hz=260.0,
        mid_band_max_hz=900.0,
        pulse_draw_threshold=0.12,
        shimmer_draw_threshold=0.12,
    )


def small_expressive_config() -> AudioDrivenLongExposureConfig:
    return expressive_live_audio_config(
        width=560,
        height=420,
        exposure_sample_count=8,
        edge_sample_stride=1,
        community_size=3,
        frame_size=256,
        hop_size=128,
        max_frequency_hz=1800.0,
        low_band_max_hz=260.0,
        mid_band_max_hz=900.0,
        pulse_draw_threshold=0.06,
        shimmer_draw_threshold=0.06,
        live_flash_window_fraction=0.06,
    )


def write_temp_audio(path: Path) -> None:
    signal = synthesize_demo_audio(sample_rate=8000, duration_seconds=1.4)
    write_wav_mono16(path, signal, 8000)


class AudioDrivenLongExposureTests(unittest.TestCase):
    def test_audio_envelope_is_finite_and_normalized(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "demo.wav"
            write_temp_audio(wav_path)
            envelope = extract_audio_envelope(wav_path, small_config())
            self.assertGreater(envelope.duration_seconds, 0.0)
            self.assertGreater(envelope.time_frames, 0)
            for curve in [
                envelope.overall_energy,
                envelope.low_energy,
                envelope.mid_energy,
                envelope.high_energy,
                envelope.pulse,
                envelope.onset_peak,
            ]:
                self.assertTrue(np.isfinite(curve).all())
                self.assertGreaterEqual(float(curve.min(initial=0.0)), 0.0)
                self.assertLessEqual(float(curve.max(initial=0.0)), 1.0)
            sampled = resample_audio_envelope(envelope, 11)
            self.assertEqual(sampled.times.size, 11)
            self.assertEqual(sampled.overall_energy.size, 11)
            self.assertEqual(sampled.onset_peak.size, 11)

    def test_peak_aware_config_is_short_event_variant(self) -> None:
        cfg = peak_aware_audio_config()
        self.assertEqual(cfg.audio_visual_mode, "peak_aware")
        self.assertTrue(cfg.live_layer_enabled)
        self.assertGreater(cfg.max_frequency_hz, 2400.0)
        self.assertGreater(cfg.pulse_contrast_power, 1.0)
        self.assertLess(cfg.live_flash_window_fraction, 0.01)
        self.assertGreater(cfg.pulse_draw_threshold, 0.4)

    def test_peak_aware_soft_pulse_config_removes_static_ring_and_ribbon(self) -> None:
        cfg = peak_aware_soft_pulse_audio_config()
        self.assertEqual(cfg.audio_visual_mode, "peak_aware_soft_pulse")
        self.assertFalse(cfg.show_energy_ribbon)
        self.assertFalse(cfg.show_pulse_halos_in_poster)
        self.assertTrue(cfg.transient_pulse_halos)
        self.assertLess(cfg.pulse_halo_radius_scale, 1.0)
        self.assertLess(cfg.pulse_halo_stroke_width, 2.2)
        self.assertTrue(cfg.live_halo_soft_fill)
        self.assertGreater(cfg.live_halo_gain, 1.0)

    def test_peak_aware_soft_pulse_lite_reduces_sampling_without_removing_breathing(self) -> None:
        full = peak_aware_soft_pulse_audio_config()
        lite = peak_aware_soft_pulse_lite_audio_config()
        self.assertEqual(lite.audio_visual_mode, "peak_aware_soft_pulse_lite")
        self.assertLess(lite.exposure_sample_count, full.exposure_sample_count)
        self.assertGreater(lite.live_halo_gain, 0.0)
        self.assertTrue(lite.live_halo_soft_fill)
        self.assertEqual(lite.live_edge_flash_gain, 0.0)

    def test_coherence_breath_adds_small_phase_glow_without_restoring_ribbon(self) -> None:
        lite = peak_aware_soft_pulse_lite_audio_config()
        cfg = peak_aware_coherence_breath_audio_config()
        self.assertEqual(cfg.audio_visual_mode, "peak_aware_coherence_breath")
        self.assertFalse(cfg.show_energy_ribbon)
        self.assertTrue(cfg.coherence_glow_enabled)
        self.assertGreater(cfg.continuous_node_breath_gain, 0.0)
        self.assertGreater(cfg.coherence_trail_count, 0)
        self.assertLessEqual(cfg.live_halo_radius_scale, lite.live_halo_radius_scale)

    def test_renderer_writes_audio_driven_layers(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        positions = [
            np.column_stack([np.linspace(0, 1, graph.node_count), np.zeros(graph.node_count)]),
            np.column_stack([np.linspace(0.1, 1.1, graph.node_count), np.linspace(0, 1, graph.node_count)]),
            np.column_stack([np.linspace(0.2, 1.2, graph.node_count), np.linspace(0.2, 1.2, graph.node_count)]),
            np.column_stack([np.linspace(0.3, 1.3, graph.node_count), np.linspace(0.3, 1.3, graph.node_count)]),
        ]
        phases = [
            np.linspace(0, np.pi, graph.node_count),
            np.linspace(0.2, np.pi + 0.2, graph.node_count),
            np.linspace(0.4, np.pi + 0.4, graph.node_count),
            np.linspace(0.6, np.pi + 0.6, graph.node_count),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            wav_path = tmp_path / "demo.wav"
            write_temp_audio(wav_path)
            envelope = extract_audio_envelope(wav_path, small_config())
            poster = tmp_path / "poster.svg"
            animation = tmp_path / "animation.svg"
            poster_metrics = render_audio_driven_long_exposure_poster_svg(
                poster,
                graph,
                positions,
                phases,
                envelope,
                title="unit audio poster",
                subtitle="unit subtitle",
                config=small_config(),
            )
            animation_metrics = render_audio_driven_long_exposure_animation_svg(
                animation,
                graph,
                positions,
                phases,
                envelope,
                title="unit audio animation",
                subtitle="unit subtitle",
                config=small_config(),
            )
            poster_text = poster.read_text(encoding="utf-8")
            animation_text = animation.read_text(encoding="utf-8")
            self.assertIn('id="audio-driven-edge-exposure"', poster_text)
            self.assertIn('id="audio-pulse-halos"', poster_text)
            self.assertIn('id="audio-energy-ribbon"', poster_text)
            self.assertIn('id="animated-audio-driven-edge-exposure"', animation_text)
            self.assertIn("replayAudioDriven", animation_text)
            self.assertIn('preserveAspectRatio="xMidYMid meet"', animation_text)
            self.assertNotIn("audio envelope controls SVG time field", animation_text)
            self.assertNotIn("exposure edges=", animation_text)
            self.assertGreater(poster_metrics["edge_exposure_segments"], 0)
            self.assertGreater(animation_metrics["node_trail_segments"], 0)

    def test_synced_player_contains_audio_and_svg_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            wav_path = tmp_path / "demo.wav"
            svg_path = tmp_path / "animation.svg"
            player_path = tmp_path / "player.html"
            write_temp_audio(wav_path)
            svg_path.write_text('<svg xmlns="http://www.w3.org/2000/svg"></svg>', encoding="utf-8")
            write_audio_synced_player_html(
                player_path,
                svg_path,
                wav_path,
                title="unit player",
                audio_duration_seconds=1.4,
                mode="expressive_live",
                audio_none_end_state=True,
            )
            text = player_path.read_text(encoding="utf-8")
            self.assertIn("<audio", text)
            self.assertIn('id="playPause"', text)
            self.assertIn('id="progress"', text)
            self.assertIn("setCurrentTime", text)
            self.assertIn("timeupdate", text)
            self.assertIn("Audio=None final state", text)
            self.assertIn(wav_path.resolve().as_uri(), text)
            self.assertIn("width: min(calc(100vw - 20px), 1400px);", text)
            self.assertNotIn("max-height:", text)

    def test_synced_player_can_use_relative_audio_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            media = tmp_path / "media"
            media.mkdir()
            wav_path = media / "demo audio.wav"
            svg_path = tmp_path / "animation.svg"
            player_path = tmp_path / "player.html"
            write_temp_audio(wav_path)
            svg_path.write_text('<svg xmlns="http://www.w3.org/2000/svg"></svg>', encoding="utf-8")
            write_audio_synced_player_html(
                player_path,
                svg_path,
                wav_path,
                title="unit relative player",
                audio_duration_seconds=1.4,
                mode="expressive_live",
                audio_none_end_state=True,
                audio_source_mode="relative",
            )
            text = player_path.read_text(encoding="utf-8")
            self.assertIn("media/demo%20audio.wav", text)
            self.assertNotIn(wav_path.resolve().as_uri(), text)

    def test_expressive_live_animation_contains_live_layer_and_none_end(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        positions = [
            np.column_stack([np.linspace(0, 1, graph.node_count), np.zeros(graph.node_count)]),
            np.column_stack([np.linspace(0.1, 1.1, graph.node_count), np.linspace(0, 1, graph.node_count)]),
            np.column_stack([np.linspace(0.2, 1.2, graph.node_count), np.linspace(0.2, 1.2, graph.node_count)]),
            np.column_stack([np.linspace(0.3, 1.3, graph.node_count), np.linspace(0.3, 1.3, graph.node_count)]),
        ]
        phases = [
            np.linspace(0, np.pi, graph.node_count),
            np.linspace(0.2, np.pi + 0.2, graph.node_count),
            np.linspace(0.4, np.pi + 0.4, graph.node_count),
            np.linspace(0.6, np.pi + 0.6, graph.node_count),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            wav_path = tmp_path / "demo.wav"
            write_temp_audio(wav_path)
            cfg = small_expressive_config()
            envelope = extract_audio_envelope(wav_path, cfg)
            animation = tmp_path / "expressive.svg"
            metrics = render_audio_driven_long_exposure_animation_svg(
                animation,
                graph,
                positions,
                phases,
                envelope,
                title="unit expressive animation",
                subtitle="unit subtitle",
                config=cfg,
            )
            text = animation.read_text(encoding="utf-8")
            self.assertIn('data-audio-mode="expressive_live"', text)
            self.assertIn('id="audio-live-expressive-layer"', text)
            self.assertIn("keyTimes", text)
            self.assertGreater(metrics["live_expressive_elements"], 0)

    def test_coherence_breath_animation_contains_phase_glow_and_short_tails(self) -> None:
        graph = build_graph(clean_adjacency(sample_matrix()))
        positions = [
            np.column_stack([np.linspace(0.1 * step, 1.0 + 0.1 * step, graph.node_count), np.linspace(0, 0.7, graph.node_count)])
            for step in range(4)
        ]
        phases = [np.linspace(0.2 * step, np.pi + 0.2 * step, graph.node_count) for step in range(4)]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            wav_path = tmp_path / "demo.wav"
            write_temp_audio(wav_path)
            cfg = peak_aware_coherence_breath_audio_config(
                width=560,
                height=420,
                exposure_sample_count=8,
                edge_sample_stride=2,
                community_size=3,
                frame_size=256,
                hop_size=128,
                max_frequency_hz=1800.0,
                coherence_trail_count=2,
            )
            envelope = extract_audio_envelope(wav_path, cfg)
            animation = tmp_path / "coherence.svg"
            metrics = render_audio_driven_long_exposure_animation_svg(
                animation,
                graph,
                positions,
                phases,
                envelope,
                title="unit coherence animation",
                subtitle="unit subtitle",
                config=cfg,
            )
            text = animation.read_text(encoding="utf-8")
            self.assertIn('id="phase-coherence-glow"', text)
            self.assertIn('id="phase-coherence-tail-0-0"', text)
            self.assertIn('filter="url(#soft-haze)"', text)
            self.assertNotIn('id="audio-energy-ribbon"', text)
            self.assertGreater(metrics["coherence_glow_elements"], graph.node_count)

    def test_pipeline_writes_expected_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            wav_path = tmp_path / "demo.wav"
            write_matrix_csv(matrix_path, sample_matrix())
            write_temp_audio(wav_path)
            result = run_audio_driven_long_exposure_pipeline(
                matrix_path,
                wav_path,
                tmp_path / "out",
                name="unit_audio_driven",
                phase_config=PhaseFieldConfig(
                    iterations=32,
                    min_iterations=32,
                    initial_temperature=0.012,
                    phase_relaxation_steps_per_frame=1,
                    community_size=3,
                ),
                poster_config=small_config(),
                capture_every=4,
                max_frames=10,
            )
            for key in [
                "poster",
                "animation",
                "audio_synced_player",
                "scientific_baseline",
                "audio_features_csv",
                "metadata",
                "report",
                "comparison_html",
            ]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)
            metadata = json.loads(Path(str(result["metadata"])).read_text(encoding="utf-8"))
            self.assertEqual(metadata["base_object"], "G_dynamic = {V, E, W, X(t), Theta(t), C(t)}")
            self.assertIn("overall_energy", metadata["visual_mappings"])
            self.assertGreater(metadata["poster_metrics"]["edge_exposure_segments"], 0)
            player_text = Path(str(result["audio_synced_player"])).read_text(encoding="utf-8")
            self.assertIn('id="progress"', player_text)
            self.assertNotIn("share_zip", result)

    def test_pipeline_writes_expressive_live_without_overwriting_scientific_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            matrix_path = tmp_path / "sample.csv"
            wav_path = tmp_path / "demo.wav"
            write_matrix_csv(matrix_path, sample_matrix())
            write_temp_audio(wav_path)
            result = run_audio_driven_long_exposure_pipeline(
                matrix_path,
                wav_path,
                tmp_path / "out",
                name="unit_audio_driven",
                phase_config=PhaseFieldConfig(
                    iterations=32,
                    min_iterations=32,
                    initial_temperature=0.012,
                    phase_relaxation_steps_per_frame=1,
                    community_size=3,
                ),
                poster_config=small_expressive_config(),
                capture_every=4,
                max_frames=10,
            )
            self.assertIn("expressive_live", str(result["audio_synced_player"]))
            self.assertIn("expressive_live", str(result["poster"]))
            metadata = json.loads(Path(str(result["metadata"])).read_text(encoding="utf-8"))
            self.assertEqual(metadata["audio_visual_mode"], "expressive_live")
            self.assertEqual(metadata["audio_end_state"], "Audio=None base graph state")
            self.assertGreater(metadata["animation_metrics"]["live_expressive_elements"], 0)


if __name__ == "__main__":
    unittest.main()
