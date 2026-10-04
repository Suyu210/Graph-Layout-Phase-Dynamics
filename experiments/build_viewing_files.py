"""Build a standalone audiovisual player and a silent preview of the phase trajectory.

Run after reproduce.py. The GIF samples the verified display states on a fixed
coordinate scale; it is a compact illustration, not the solver's clock.
"""
from __future__ import annotations

from pathlib import Path
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments.render_readme_story import load_baseline_trajectory
from phase_field_minimal.render import _community_color, _node_radius, _phase_color
from phase_field_minimal.phase_dynamics import mean_community_order_parameter, phase_order_parameter
from scripts.build_synchronized_visual_showcase import (
    DEFAULT_AUDIO, DEFAULT_PHASE, DEFAULT_POSTER, build_page,
)


def font(size):
    windows_font = str(Path(os.environ.get("WINDIR", "/")) / "Fonts" / "arial.ttf")
    for name in (windows_font, "Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def main():
    destination = ROOT / "reports/demos"
    destination.mkdir(parents=True, exist_ok=True)
    build_page(DEFAULT_PHASE, DEFAULT_POSTER, DEFAULT_AUDIO,
               destination / "synchronized.html", embed_audio=True)
    config, graph, positions, phases, _ = load_baseline_trajectory()
    low, high = positions.min(axis=(0, 1)), positions.max(axis=(0, 1))
    center = (low + high) / 2
    scale = min(800 / (high[0] - low[0]), 490 / (high[1] - low[1]))
    images = []
    for index in np.linspace(0, len(positions) - 1, 48).round().astype(int):
        picture = Image.new("RGB", (1000, 700), "#fafbf8")
        draw = ImageDraw.Draw(picture)
        draw.text((32, 22), "One graph, four anchored phase groups", font=font(27), fill="#20272d")
        draw.text((32, 61), "32 vertices / 86 edges / fixed coordinate scale", font=font(18), fill="#59636c")
        xy = (positions[index] - center) * np.array([scale, -scale]) + [500, 365]
        theta = phases[index]
        for edge in graph.edges:
            i, j = edge.source, edge.target
            coherence = (1 + np.cos(theta[i] - theta[j])) / 2
            opacity = 0.22 + 0.60 * coherence
            rgb = tuple(round(opacity * c + (1 - opacity) * b)
                        for c, b in zip((78, 89, 101), (250, 251, 248)))
            a, b = xy[i], xy[j]
            width = max(1, round(1 + 2 * edge.weight))
            if i // config.community_size != j // config.community_size:
                for start in np.arange(0, 1, 0.08):
                    p, q = a + (b - a) * start, a + (b - a) * min(1, start + 0.04)
                    draw.line((*p, *q), fill=rgb, width=width)
            else:
                draw.line((*a, *b), fill=rgb, width=width)
        for i, (x, y) in enumerate(xy):
            radius = 0.58 * _node_radius(graph, i)
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=_phase_color(theta[i]),
                         outline=_community_color(i, config.community_size), width=2)
        local = mean_community_order_parameter(theta, config.community_size)
        global_order = phase_order_parameter(theta)
        draw.text((32, 624), f"Group order  {local:.4f}       Global order  {global_order:.4f}",
                  font=font(22), fill="#20272d")
        draw.text((32, 662), f"Display frame {index + 1}/240  |  Silent preview; playback is not solver time",
                  font=font(17), fill="#59636c")
        images.append(picture.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))
    images[0].save(ROOT / "reports/figures/phase_evolution.gif", save_all=True,
                   append_images=images[1:], duration=[160] * 47 + [1400], loop=0,
                   optimize=True, disposal=2)
    print("Wrote reports/demos/synchronized.html and reports/figures/phase_evolution.gif")


if __name__ == "__main__":
    main()
