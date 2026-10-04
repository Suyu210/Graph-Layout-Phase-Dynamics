from __future__ import annotations

from pathlib import Path

import numpy as np

from common.graph_data import build_graph
from common.initial_positions import diverse_initial_positions, initial_diversity_note
from common.matrix_io import clean_adjacency, load_matrix
from common.svg_render import render_layout_animation_svg
from .force_layout import ForceLayoutConfig, force_directed_layout_trace
from .spectral import spectral_initial_layout


def run_traditional_animation(
    matrix_path: str | Path,
    output_root: str | Path,
    *,
    name: str | None = None,
    config: ForceLayoutConfig | None = None,
    capture_every: int = 5,
    max_frames: int = 56,
    duration_seconds: float = 7.5,
    stretch_motion: bool = False,
    initial_mode: str = "spectral",
    initial_spread: float = 0.03,
    initial_seed: int = 29,
) -> dict[str, str | int]:
    source = Path(matrix_path)
    run_name = name or source.stem
    out = Path(output_root)
    animations = out / "animations"
    reports = out / "reports"
    animations.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)

    graph = build_graph(clean_adjacency(load_matrix(source)))
    initial = _initial_positions(
        graph.adjacency,
        mode=initial_mode,
        spread=initial_spread,
        seed=initial_seed,
    )
    _positions, history, frames = force_directed_layout_trace(
        graph,
        initial_positions=initial,
        config=config or ForceLayoutConfig(iterations=240),
        capture_every=capture_every,
        max_frames=max_frames,
        normalize_frames=initial_mode not in {"random_overlap", "diverse"},
    )
    render_frames = _resample_frames_by_motion(frames, max_frames) if stretch_motion else frames
    animation_path = animations / f"{run_name}_traditional_evolution.svg"
    render_layout_animation_svg(
        animation_path,
        graph,
        render_frames,
        title=f"{run_name} traditional layout evolution",
        duration_seconds=duration_seconds,
    )
    report_path = reports / f"{run_name}_traditional_animation_report.md"
    report_path.write_text(
        f"""# Traditional Evolution Animation: {run_name}

## Source

`{source}`

## Output

`{animation_path}`

## Trace Summary

- Captured frames: {len(frames)}
- Rendered frames: {len(render_frames)}
- Layout iterations: {len(history)}
- Animation duration: {duration_seconds:.2f} seconds
- Final mean displacement: {history[-1] if history else 0.0:.6g}
- Motion stretched for display: {stretch_motion}
- Initial mode: {initial_mode}
- Initial spread: {initial_spread}

## Initial Diversity

{_initial_diversity_note(initial_mode)}

## Raw Motion Diagnostics

{_motion_diagnostics(frames)}

## Rendered Motion Diagnostics

{_motion_diagnostics(render_frames)}

## How To View

Open the SVG file in a browser. It uses inline SVG animation and does not require external video libraries.
""",
        encoding="utf-8",
    )
    return {
        "animation": str(animation_path),
        "report": str(report_path),
        "frames": len(render_frames),
        "iterations": len(history),
    }


def _initial_positions(adjacency: np.ndarray, *, mode: str, spread: float, seed: int) -> np.ndarray:
    if mode == "spectral":
        return spectral_initial_layout(adjacency)
    if mode == "random_overlap":
        rng = np.random.default_rng(seed)
        positions = rng.normal(0.0, spread, size=(adjacency.shape[0], 2))
        positions -= positions.mean(axis=0, keepdims=True)
        return positions
    if mode == "diverse":
        return diverse_initial_positions(adjacency.shape[0], spread=spread, seed=seed)
    raise ValueError("initial_mode must be 'spectral', 'random_overlap', or 'diverse'")


def _initial_diversity_note(initial_mode: str) -> str:
    if initial_mode != "diverse":
        return f"- Initial diversity mode not enabled; current mode is `{initial_mode}`.\n"
    return initial_diversity_note()


def _motion_diagnostics(frames: list[np.ndarray]) -> str:
    if len(frames) < 2:
        return "- Not enough frames to measure motion.\n"
    deltas = np.array(
        [
            float(np.mean(np.linalg.norm(frames[i + 1] - frames[i], axis=1)))
            for i in range(len(frames) - 1)
        ],
        dtype=float,
    )
    third = max(len(deltas) // 3, 1)
    early = float(deltas[:third].mean())
    middle = float(deltas[third : 2 * third].mean()) if len(deltas) >= 2 * third else float(deltas.mean())
    late = float(deltas[2 * third :].mean()) if len(deltas) > 2 * third else float(deltas[-1])
    return (
        f"- Mean frame motion: {float(deltas.mean()):.6g}\n"
        f"- Early frame motion: {early:.6g}\n"
        f"- Middle frame motion: {middle:.6g}\n"
        f"- Late frame motion: {late:.6g}\n"
    )


def _resample_frames_by_motion(frames: list[np.ndarray], target_count: int) -> list[np.ndarray]:
    if len(frames) < 2 or target_count <= len(frames):
        return frames

    distances = [0.0]
    for i in range(len(frames) - 1):
        step = float(np.mean(np.linalg.norm(frames[i + 1] - frames[i], axis=1)))
        distances.append(distances[-1] + step)

    total = distances[-1]
    if total <= 1e-12:
        return frames

    targets = np.linspace(0.0, total, target_count)
    resampled: list[np.ndarray] = []
    cursor = 0
    for target in targets:
        while cursor < len(distances) - 2 and distances[cursor + 1] < target:
            cursor += 1
        left = distances[cursor]
        right = distances[cursor + 1]
        alpha = 0.0 if right <= left else (target - left) / (right - left)
        frame = (1.0 - alpha) * frames[cursor] + alpha * frames[cursor + 1]
        resampled.append(frame)
    return resampled
