from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop_app.server import LocalArtifactServer


class LocalArtifactServerTests(unittest.TestCase):
    @patch("desktop_app.server.webbrowser.open")
    def test_serves_only_artifact_under_run_root(self, mocked_open) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "run"
            root.mkdir()
            artifact = root / "player.html"
            artifact.write_text("ok", encoding="utf-8")
            server = LocalArtifactServer()
            try:
                url = server.open(artifact, root)
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                mocked_open.assert_called_once_with(url)
            finally:
                server.stop()

    def test_rejects_artifact_outside_run_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "run"
            root.mkdir()
            outside = base / "outside.html"
            outside.write_text("no", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "run directory"):
                LocalArtifactServer().open(outside, root)


if __name__ == "__main__":
    unittest.main()
