from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from common.graph_data import build_graph
from common.initial_positions import diverse_initial_positions, initial_diversity_note
from common.matrix_io import clean_adjacency, load_matrix
from common.metrics import layout_metrics, metrics_to_markdown
from .config import PhaseFieldConfig
from .layout import phase_force_layout_trace
from .phase_dynamics import phase_metrics, phase_trace_for_layout_frames
from .render import render_phase_animation_gif, render_phase_animation_svg, render_phase_graph_svg


def run_phase_field_pipeline(
    matrix_path: str | Path,
    output_root: str | Path,
    *,
    name: str | None = None,
    config: PhaseFieldConfig | None = None,
    capture_every: int = 24,
    max_frames: int = 240,
    duration_seconds: float = 90.0,
    minimal_ui: bool = False,
    render_gif: bool = True,
) -> dict[str, str | int | float]:
    cfg = config or PhaseFieldConfig()
    source = Path(matrix_path)
    run_name = name or source.stem
    out = Path(output_root)
    figures = out / "figures"
    animations = out / "animations"
    reports = out / "reports"
    data = out / "data"
    for folder in [figures, animations, reports, data]:
        folder.mkdir(parents=True, exist_ok=True)

    graph = build_graph(clean_adjacency(load_matrix(source)))
    initial = diverse_initial_positions(graph.node_count, spread=0.018, seed=41)
    positions, layout_history, layout_frames = phase_force_layout_trace(
        graph,
        initial_positions=initial,
        config=cfg,
        capture_every=capture_every,
        max_frames=max_frames,
    )
    layout_frames = _resample_frames_by_motion(layout_frames, max_frames)
    phase_frames, omega = phase_trace_for_layout_frames(graph, layout_frames, cfg)

    final_theta = phase_frames[-1]
    static_path = figures / f"{run_name}_phase_field.svg"
    animation_suffix = "_phase_field_clean_evolution" if minimal_ui else "_phase_field_evolution"
    animation_path = animations / f"{run_name}{animation_suffix}.svg"
    player_path = animations / f"{run_name}{animation_suffix}_player.html"
    gif_path = animations / f"{run_name}_phase_field_evolution.gif"
    coords_path = data / f"{run_name}_phase_field_coordinates.csv"
    phase_path = data / f"{run_name}_phase_field_phases.csv"
    metrics_path = reports / f"{run_name}_phase_field_metrics.json"
    report_path = reports / f"{run_name}_phase_field_run_report.md"

    render_phase_graph_svg(
        static_path,
        graph,
        positions,
        final_theta,
        title=f"{run_name} phase-dynamics graph",
        community_size=cfg.community_size,
    )
    render_phase_animation_svg(
        animation_path,
        graph,
        layout_frames,
        phase_frames,
        title=f"{run_name} phase-dynamics evolution",
        duration_seconds=duration_seconds,
        community_size=cfg.community_size,
        minimal_ui=minimal_ui,
    )
    _write_svg_player(player_path, animation_path, run_name, minimal_ui=minimal_ui)
    if render_gif:
        render_phase_animation_gif(
            gif_path,
            graph,
            layout_frames,
            phase_frames,
            title=f"{run_name} phase-dynamics evolution",
            duration_seconds=duration_seconds,
            community_size=cfg.community_size,
        )
    _write_coordinates(coords_path, positions)
    _write_phases(phase_path, final_theta, omega)

    metrics = {
        **layout_metrics(graph, positions, elapsed_seconds=0.0),
        **phase_metrics(graph, phase_frames, cfg.community_size),
    }
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(
        _run_report(
            run_name=run_name,
            source=source,
            graph=graph,
            config=cfg,
            layout_history=layout_history,
            metrics=metrics,
            frame_count=len(layout_frames),
            duration_seconds=duration_seconds,
            artifacts={
                "static_phase_graph": str(static_path),
                "phase_animation": str(animation_path),
                "phase_animation_player": str(player_path),
                "phase_animation_gif": str(gif_path),
                "coordinates": str(coords_path),
                "phases": str(phase_path),
                "metrics": str(metrics_path),
            },
        ),
        encoding="utf-8",
    )
    return {
        "name": run_name,
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "static_phase_graph": str(static_path),
        "phase_animation": str(animation_path),
        "phase_animation_player": str(player_path),
        "phase_animation_gif": str(gif_path) if render_gif else "",
        "coordinates": str(coords_path),
        "phases": str(phase_path),
        "metrics": str(metrics_path),
        "report": str(report_path),
        "frames": len(layout_frames),
        "iterations": len(layout_history),
    }


def _write_svg_player(path: Path, svg_path: Path, run_name: str, *, minimal_ui: bool = False) -> None:
    svg_text = svg_path.read_text(encoding="utf-8")
    path.write_text(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  {"" if minimal_ui else f"<title>{run_name} phase-dynamics SVG player</title>"}
  <style>
    html, body {{
      margin: 0;
      min-height: 100%;
      background: #fbfbf8;
    }}
    body {{
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    svg {{
      width: min(100vw, 1180px);
      height: auto;
      max-height: 100vh;
    }}
  </style>
</head>
<body>
{svg_text}
</body>
</html>
""",
        encoding="utf-8",
    )


def _resample_frames_by_motion(frames: list[np.ndarray], target_count: int) -> list[np.ndarray]:
    if len(frames) < 2 or target_count <= len(frames):
        return frames
    distances = [0.0]
    for i in range(len(frames) - 1):
        distances.append(distances[-1] + float(np.mean(np.linalg.norm(frames[i + 1] - frames[i], axis=1))))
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
        resampled.append((1.0 - alpha) * frames[cursor] + alpha * frames[cursor + 1])
    return resampled


def _write_coordinates(path: Path, positions: np.ndarray) -> None:
    rows = ["node,x,y"]
    for i, (x, y) in enumerate(positions):
        rows.append(f"{i},{x:.8f},{y:.8f}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _write_phases(path: Path, theta: np.ndarray, omega: np.ndarray) -> None:
    rows = ["node,theta,omega"]
    for i, (phase, freq) in enumerate(zip(theta, omega, strict=True)):
        rows.append(f"{i},{phase:.8f},{freq:.8f}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _run_report(
    *,
    run_name: str,
    source: Path,
    graph,
    config: PhaseFieldConfig,
    layout_history: list[float],
    metrics: dict[str, float | int],
    frame_count: int,
    duration_seconds: float,
    artifacts: dict[str, str],
) -> str:
    config_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(config).items())
    artifact_rows = "\n".join(f"| {key} | `{value}` |" for key, value in artifacts.items())
    return f"""# Phase-Dynamics Run Report: {run_name}

## Input

- Source: `{source}`
- Cleaned graph: {graph.node_count} nodes, {graph.edge_count} edges, {len(graph.components)} components

## Comparison-Controlled Initial Conditions

This phase-dynamics run intentionally uses the same comparison baseline as the traditional animation:

{initial_diversity_note()}

Shared settings:

- `community_32.csv`
- `initial_mode = diverse`
- `initial_spread = 0.018`
- `initial_seed = 41`
- 3200 layout iterations
- {frame_count} rendered frames
- {duration_seconds:.0f} second animation duration

## Phase-Dynamics Mechanism

The shared matrix weight `A_ij` scales attraction in the layout branch and coupling in the phase branch. Node color is driven by phase `theta_i`, node circle area by vertex strength `sum_j A_ij`, edge width by adjacency weight, and edge clarity by phase coherence. The two numerical branches share the graph but do not feed their states into each other.

## Playback Behavior

- The SVG animation starts automatically and plays the full timeline once.
- It does not loop; the final frame is frozen as the target state.
- Clicking the SVG rewinds to the beginning and replays the full timeline.
- The header text is intentionally minimal so the graph remains the visual focus.

## Configuration

| Parameter | Value |
| --- | ---: |
{config_rows}

## Metrics

{metrics_to_markdown(metrics)}

## Convergence

- Layout iterations executed: {len(layout_history)}
- Final mean displacement: {layout_history[-1] if layout_history else 0.0:.6g}

## Artifacts

| Artifact | Path |
| --- | --- |
{artifact_rows}
"""
