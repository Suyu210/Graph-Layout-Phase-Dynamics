from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from common.graph_data import build_graph
from common.matrix_io import clean_adjacency, load_matrix
from common.metrics import layout_metrics, metrics_to_markdown
from common.svg_render import render_graph_svg, render_layout_animation_svg
from .stress_majorization import (
    StressMajorizationConfig,
    desired_distances_from_graph,
    normalized_stress_value,
    stress_majorization_layout_trace,
    stress_value,
    stress_weights,
)


def run_stress_majorization_pipeline(
    matrix_path: str | Path,
    output_root: str | Path,
    *,
    name: str | None = None,
    config: StressMajorizationConfig | None = None,
    capture_every: int = 6,
    max_frames: int = 48,
) -> dict[str, str | int | float]:
    cfg = config or StressMajorizationConfig()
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
    positions, history, frames = stress_majorization_layout_trace(
        graph,
        config=cfg,
        capture_every=capture_every,
        max_frames=max_frames,
    )
    desired = desired_distances_from_graph(graph, cfg)
    weights = stress_weights(desired, eps=cfg.distance_eps)
    metrics = {
        **layout_metrics(graph, positions, elapsed_seconds=0.0),
        "raw_stress": stress_value(positions, desired, weights),
        "normalized_stress": normalized_stress_value(positions, desired, weights),
        "stress_iterations": max(len(history) - 1, 0),
        "initial_raw_stress": history[0] if history else 0.0,
        "final_raw_stress": history[-1] if history else 0.0,
    }

    prefix = f"{run_name}_stress_majorization"
    layout_path = figures / f"{prefix}.svg"
    history_path = figures / f"{prefix}_stress_history.svg"
    animation_path = animations / f"{prefix}_evolution.svg"
    coords_path = data / f"{prefix}_coordinates.csv"
    history_csv_path = data / f"{prefix}_stress_history.csv"
    metrics_path = reports / f"{prefix}_metrics.json"
    report_path = reports / f"{prefix}_run_report.md"

    render_graph_svg(layout_path, graph, positions, title=f"{run_name} stress-majorization layout")
    if frames:
        render_layout_animation_svg(
            animation_path,
            graph,
            frames,
            title=f"{run_name} stress-majorization evolution",
            duration_seconds=18.0,
        )
    _render_history_svg(history_path, history, title=f"{run_name} stress history")
    _write_coordinates(coords_path, positions)
    _write_history(history_csv_path, history)
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(
        _run_report(
            run_name=run_name,
            source=source,
            config=cfg,
            graph=graph,
            metrics=metrics,
            artifacts={
                "layout": str(layout_path),
                "stress_history": str(history_path),
                "animation": str(animation_path),
                "coordinates": str(coords_path),
                "history_csv": str(history_csv_path),
                "metrics": str(metrics_path),
            },
        ),
        encoding="utf-8",
    )
    return {
        "name": run_name,
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "layout": str(layout_path),
        "stress_history": str(history_path),
        "animation": str(animation_path),
        "coordinates": str(coords_path),
        "history_csv": str(history_csv_path),
        "metrics": str(metrics_path),
        "report": str(report_path),
        "iterations": max(len(history) - 1, 0),
        "final_raw_stress": history[-1] if history else 0.0,
    }


def _write_coordinates(path: Path, positions: np.ndarray) -> None:
    rows = ["node,x,y"]
    for i, (x, y) in enumerate(positions):
        rows.append(f"{i},{x:.8f},{y:.8f}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _write_history(path: Path, history: list[float]) -> None:
    rows = ["iteration,raw_stress"]
    for i, value in enumerate(history):
        rows.append(f"{i},{value:.10g}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _render_history_svg(path: Path, history: list[float], *, title: str) -> None:
    width, height = 900, 420
    pad_left, pad_top, pad_right, pad_bottom = 90, 82, 32, 58
    values = np.asarray(history, dtype=float)
    if values.size == 0:
        values = np.zeros(1, dtype=float)
    x_span = max(values.size - 1, 1)
    v_min = float(values.min())
    v_max = float(values.max())
    v_span = max(v_max - v_min, 1e-9)
    points = []
    for idx, value in enumerate(values):
        x = pad_left + idx / x_span * (width - pad_left - pad_right)
        y = pad_top + (1.0 - (float(value) - v_min) / v_span) * (height - pad_top - pad_bottom)
        points.append(f"{x:.2f},{y:.2f}")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        f'<text x="24" y="34" font-family="Arial, sans-serif" font-size="22" fill="#243042">{_escape(title)}</text>',
        f'<text x="24" y="54" font-family="Arial, sans-serif" font-size="13" fill="#59616f">initial={values[0]:.4g}, final={values[-1]:.4g}, iterations={values.size - 1}</text>',
        f'<line x1="{pad_left}" y1="{height - pad_bottom}" x2="{width - pad_right}" y2="{height - pad_bottom}" stroke="#8b95a5"/>',
        f'<line x1="{pad_left}" y1="{pad_top}" x2="{pad_left}" y2="{height - pad_bottom}" stroke="#8b95a5"/>',
        f'<polyline points="{" ".join(points)}" fill="none" stroke="#2f6f73" stroke-width="3"/>',
    ]
    for fraction in np.linspace(0.0, 1.0, 5):
        x = pad_left + fraction * (width - pad_left - pad_right)
        y = pad_top + (1.0 - fraction) * (height - pad_top - pad_bottom)
        value = v_min + fraction * v_span
        parts.append(f'<text x="{x:.2f}" y="{height - pad_bottom + 20}" text-anchor="middle" font-family="Arial" font-size="12" fill="#59616f">{fraction * x_span:.0f}</text>')
        parts.append(f'<text x="{pad_left - 10}" y="{y + 4:.2f}" text-anchor="end" font-family="Arial" font-size="12" fill="#59616f">{value:.2f}</text>')
    parts.extend([
        f'<text x="{width / 2}" y="{height - 12}" text-anchor="middle" font-family="Arial" font-size="13" fill="#243042">Iteration</text>',
        '<text x="20" y="235" text-anchor="middle" transform="rotate(-90 20 235)" font-family="Arial" font-size="13" fill="#243042">Raw graph-distance stress</text>',
        "</svg>",
    ])
    target.write_text("\n".join(parts), encoding="utf-8")


def _run_report(
    *,
    run_name: str,
    source: Path,
    config: StressMajorizationConfig,
    graph,
    metrics: dict[str, float | int],
    artifacts: dict[str, str],
) -> str:
    config_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(config).items())
    artifact_rows = "\n".join(f"| {key} | `{value}` |" for key, value in artifacts.items())
    return f"""# H1 Stress-Majorization Run Report: {run_name}

## Input

- Source: `{source}`
- Cleaned graph: {graph.node_count} nodes, {graph.edge_count} edges, {len(graph.components)} components

## Algorithm

This solver treats graph-theoretic shortest-path distance as the target distance in the drawing. It optimizes classical weighted stress independently of the phase state.

## Configuration

| Parameter | Value |
| --- | ---: |
{config_rows}

## Metrics

{metrics_to_markdown(metrics)}

## Artifacts

| Artifact | Path |
| --- | --- |
{artifact_rows}
"""


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
