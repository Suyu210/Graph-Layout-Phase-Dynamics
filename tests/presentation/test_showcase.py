import base64
import re
import tempfile
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

import numpy as np

from common.graph_data import build_graph
from common.svg_render import render_layout_grid_svg
from traditional_high_order.h1_stress_majorization.pipeline import _render_history_svg
from scripts.build_synchronized_visual_showcase import (
    build_page, inline_svg, relative_url, svg_duration_seconds,
)

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 1000">
<defs><linearGradient id="glow"/></defs>
<circle id="node" fill="url(#glow)" cx="100" cy="100" r="8">
<animate attributeName="cx" dur="12s" values="100;200"/></circle>
<text x="10" y="20">Old heading</text></svg>"""


class ShowcaseTests(unittest.TestCase):
    def test_grid_heading_is_specific_and_escaped(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "grid.svg"
            graph = build_graph(np.array([[0., 1.], [1., 0.]]))
            render_layout_grid_svg(path, [("seed 1", graph, np.array([[0., 0.], [1., 1.]]))],
                                   heading="Sensitivity <check>")
            root = ET.parse(path).getroot()
            self.assertIn("Sensitivity <check>", "".join(root.itertext()))

    def test_stress_history_has_labeled_axes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "history.svg"
            _render_history_svg(path, [10., 5., 3.], title="Stress")
            root = ET.parse(path).getroot()
            text = "".join(root.itertext())
            self.assertIn("Iteration", text)
            self.assertIn("Raw graph-distance stress", text)
            self.assertIn("10.00", text)

    def test_inline_namespaces_and_crop(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "source.svg"
            path.write_text(SVG, encoding="utf-8")
            result = inline_svg(path, "right", remove_text=True, crop_top=90, crop_bottom=44)
            tree = ET.fromstring(result)
            self.assertEqual(tree.attrib["viewBox"], "0 90 1400 866")
            self.assertIn('fill="url(#right-glow)"', result)
            self.assertNotIn("Old heading", result)
            self.assertIn('id="right-node"', result)

    def test_relative_audio_url_encodes_spaces(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(relative_url(root / "data" / "demo audio.wav",
                                          root / "view" / "index.html"),
                             "../data/demo%20audio.wav")

    def test_combined_page_has_separate_roots_and_full_duration(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            phase, poster, audio = root / "phase.svg", root / "poster.svg", root / "demo.wav"
            phase.write_text(SVG.replace("12s", "90s"), encoding="utf-8")
            poster.write_text(SVG, encoding="utf-8")
            audio.touch()
            out = root / "view" / "index.html"
            build_page(phase, poster, audio, out)
            page = out.read_text(encoding="utf-8")
            self.assertIn("const phaseDuration = 90.000000;", page)
            self.assertIn("const posterDuration = 12.000000;", page)
            self.assertIn('id="phase-root"', page)
            self.assertIn('id="poster-root"', page)
            self.assertIn('src="../demo.wav"', page)
            self.assertIn("audio.playbackRate = enableFastPlayback ? 3 : 1", page)

    def test_missing_duration_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "static.svg"
            path.write_text("<svg/>", encoding="utf-8")
            with self.assertRaises(ValueError):
                svg_duration_seconds(path)

    def test_embedded_audio_survives_relocation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            svg, audio, output = root / "input.svg", root / "audio.wav", root / "player.html"
            svg.write_text(SVG, encoding="utf-8")
            content = b"RIFF\x00\x01\x02\x03WAVE"
            audio.write_bytes(content)
            build_page(svg, svg, audio, output, embed_audio=True)
            audio.unlink()
            svg.unlink()
            moved = root / "elsewhere" / "player.html"
            moved.parent.mkdir()
            output.rename(moved)
            page = moved.read_text(encoding="utf-8")
            encoded = re.search(r'src="data:audio/wav;base64,([^"]+)"', page).group(1)
            self.assertEqual(base64.b64decode(encoded), content)
            self.assertNotIn('src="audio.wav"', page)
