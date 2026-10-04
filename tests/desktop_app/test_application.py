from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from common.matrix_io import write_matrix_csv
from desktop_app.application import AppRunRequest, RunMode, run_request, validate_request


class DesktopApplicationTests(unittest.TestCase):
    def test_rejects_non_finite_matrix(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            matrix_path = Path(temp) / "bad.csv"
            write_matrix_csv(matrix_path, np.array([[0.0, np.nan], [1.0, 0.0]]))
            request = AppRunRequest(RunMode.TRADITIONAL, Path(temp) / "out", matrix_path=matrix_path)
            with self.assertRaisesRegex(ValueError, "NaN"):
                validate_request(request)

    def test_audio_mode_requires_wav(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            request = AppRunRequest(RunMode.AUDIO_POSTER, Path(temp) / "out")
            with self.assertRaisesRegex(ValueError, "WAV"):
                validate_request(request)

    @patch("desktop_app.application.run_traditional_animation")
    def test_traditional_request_creates_manifest(self, mocked_run) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "out"
            animation = output / "batch_traditional" / "animations" / "result.svg"

            def fake_run(_matrix, run_root, **_kwargs):
                animation.parent.mkdir(parents=True, exist_ok=True)
                animation.write_text("<svg/>", encoding="utf-8")
                return {"animation": str(animation), "report": str(Path(run_root) / "report.md"), "frames": 1, "iterations": 1}

            mocked_run.side_effect = fake_run
            result = run_request(
                AppRunRequest(RunMode.TRADITIONAL, output),
                run_id="batch",
            )
            self.assertTrue(result.primary_artifact.is_file())
            self.assertTrue((result.run_root / "app_run_manifest.json").is_file())
            self.assertTrue((output / "_inputs" / "community_32.csv").is_file())


if __name__ == "__main__":
    unittest.main()
