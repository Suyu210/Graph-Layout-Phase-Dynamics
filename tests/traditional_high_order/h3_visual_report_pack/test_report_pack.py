from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from traditional_high_order.h3_visual_report_pack.report_pack import build_traditional_high_order_report_pack  # noqa: E402


class ReportPackTests(unittest.TestCase):
    def test_report_pack_writes_expected_artifacts(self) -> None:
        samples = {
            "mini_path": np.array(
                [
                    [0, 1, 0, 0],
                    [1, 0, 1, 0],
                    [0, 1, 0, 1],
                    [0, 0, 1, 0],
                ],
                dtype=float,
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            result = build_traditional_high_order_report_pack(Path(tmp) / "out", samples=samples)
            for key in ["grid", "metrics", "summary", "animation_index", "markdown_report", "html_report"]:
                path = Path(str(result[key]))
                self.assertTrue(path.exists(), key)
                self.assertGreater(path.stat().st_size, 0, key)
            self.assertEqual(result["sample_count"], 1)
            self.assertEqual(result["layout_count"], 2)
            self.assertEqual(result["animation_count"], 2)


if __name__ == "__main__":
    unittest.main()
