from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from audio_sparse_art.r1_time_frequency_sparse_art.audio_io import (  # noqa: E402
    read_wav_mono16,
    synthesize_demo_audio,
    write_wav_mono16,
)
from audio_sparse_art.r1_time_frequency_sparse_art.pipeline import (  # noqa: E402
    AudioSparseArtConfig,
    run_audio_sparse_art_pipeline,
)
from audio_sparse_art.r1_time_frequency_sparse_art.sparsify import sparse_metrics, topk_sparse_matrix  # noqa: E402
from audio_sparse_art.r1_time_frequency_sparse_art.stft import (  # noqa: E402
    log_normalize_spectrogram,
    select_frequency_band,
    stft_magnitude,
)


class AudioSparseArtTests(unittest.TestCase):
    def test_synthetic_audio_round_trip_is_finite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            signal = synthesize_demo_audio(sample_rate=4000, duration_seconds=0.25)
            self.assertEqual(signal.ndim, 1)
            self.assertTrue(np.isfinite(signal).all())
            self.assertLessEqual(float(np.max(np.abs(signal))), 1.0)
            path = Path(tmp) / "sample.wav"
            write_wav_mono16(path, signal, 4000)
            loaded, sample_rate = read_wav_mono16(path)
            self.assertEqual(sample_rate, 4000)
            self.assertGreater(loaded.size, 0)
            self.assertTrue(np.isfinite(loaded).all())

    def test_stft_and_sparse_matrix_have_expected_shape(self) -> None:
        signal = synthesize_demo_audio(sample_rate=4000, duration_seconds=0.5)
        magnitude, frequencies, times = stft_magnitude(signal, sample_rate=4000, frame_size=128, hop_size=64)
        band, band_freqs = select_frequency_band(magnitude, frequencies, min_frequency=80, max_frequency=1500)
        dense = log_normalize_spectrogram(band)
        sparse = topk_sparse_matrix(dense, top_k_per_frame=4, relative_threshold=0.10)
        self.assertEqual(dense.shape, sparse.shape)
        self.assertEqual(dense.shape[0], band_freqs.size)
        self.assertEqual(dense.shape[1], times.size)
        self.assertLessEqual(np.count_nonzero(sparse), 4 * sparse.shape[1])
        metrics = sparse_metrics(dense, sparse)
        self.assertGreater(metrics["sparse_nonzero_entries"], 0)
        self.assertGreater(metrics["sparsity"], 0.0)

    def test_pipeline_writes_expected_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_audio_sparse_art_pipeline(
                Path(tmp) / "out",
                name="unit_audio",
                config=AudioSparseArtConfig(
                    sample_rate=4000,
                    duration_seconds=0.75,
                    frame_size=128,
                    hop_size=64,
                    min_frequency=80,
                    max_frequency=1500,
                    top_k_per_frame=4,
                    animation_frames=12,
                    animation_duration_seconds=4.0,
                ),
            )
            for key in [
                "audio_wav",
                "dense_spectrogram_csv",
                "sparse_matrix_csv",
                "sparse_coo_csv",
                "dense_spectrogram_svg",
                "sparse_matrix_svg",
                "sparse_art_animation",
                "synced_audio_player",
                "metrics",
                "report",
            ]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)
            self.assertGreater(result["sparse_nonzero_entries"], 0)
            animation = Path(str(result["sparse_art_animation"])).read_text(encoding="utf-8")
            self.assertIn("sparse matrix art", animation)
            self.assertNotIn("seeded-random sparse matrix art", animation)

    def test_pipeline_accepts_external_wav_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            signal = synthesize_demo_audio(sample_rate=4000, duration_seconds=0.5)
            external_path = tmp_path / "external.wav"
            write_wav_mono16(external_path, signal, 4000)
            result = run_audio_sparse_art_pipeline(
                tmp_path / "out",
                name="external_unit",
                input_audio_path=external_path,
                config=AudioSparseArtConfig(
                    frame_size=128,
                    hop_size=64,
                    min_frequency=80,
                    max_frequency=1500,
                    top_k_per_frame=4,
                    animation_frames=10,
                    animation_duration_seconds=3.0,
                ),
            )
            self.assertEqual(Path(str(result["source_audio_path"])), external_path)
            self.assertTrue(Path(str(result["sparse_art_animation"])).exists())
            html = Path(str(result["synced_audio_player"])).read_text(encoding="utf-8")
            self.assertIn("<audio", html)
            self.assertIn("setCurrentTime", html)


if __name__ == "__main__":
    unittest.main()
