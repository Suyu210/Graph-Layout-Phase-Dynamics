from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from common.graph_data import GraphData, build_graph
from common.matrix_io import clean_adjacency, write_matrix_csv
from common.metrics import layout_metrics
from common.sample_matrices import community_32_matrix
from common.svg_render import render_graph_svg, render_layout_animation_svg
from traditional_minimal.force_layout import ForceLayoutConfig, force_directed_layout_trace
from traditional_minimal.spectral import spectral_initial_layout
from traditional_high_order.h1_stress_majorization.stress_majorization import (
    StressMajorizationConfig,
    desired_distances_from_graph,
    normalized_stress_value,
    stress_majorization_layout_trace,
    stress_value,
    stress_weights,
)


def build_traditional_high_order_report_pack(
    output_root: str | Path,
    *,
    sample_root: str | Path | None = None,
    samples: dict[str, np.ndarray] | None = None,
) -> dict[str, str | int]:
    out = Path(output_root)
    figures = out / "figures"
    animations = out / "animations"
    reports = out / "reports"
    data = out / "data"
    for folder in [figures, animations, reports, data]:
        folder.mkdir(parents=True, exist_ok=True)

    sample_dir = Path(sample_root) if sample_root else data / "samples"
    sample_dir.mkdir(parents=True, exist_ok=True)
    matrix_samples = samples or default_report_samples()

    panels: list[tuple[str, GraphData, np.ndarray]] = []
    rows: list[dict[str, object]] = []
    generated_figures: list[str] = []
    generated_animations: list[str] = []

    for sample_name, matrix in matrix_samples.items():
        matrix_path = sample_dir / f"{sample_name}.csv"
        write_matrix_csv(matrix_path, matrix)
        graph = build_graph(clean_adjacency(matrix))

        force_positions, force_history, force_frames = force_directed_layout_trace(
            graph,
            initial_positions=spectral_initial_layout(graph.adjacency),
            config=ForceLayoutConfig(iterations=360, min_iterations=0, seed=19),
            capture_every=8,
            max_frames=48,
            normalize_frames=False,
        )
        stress_positions, stress_history, stress_frames = stress_majorization_layout_trace(
            graph,
            config=StressMajorizationConfig(iterations=140, seed=23),
            capture_every=4,
            max_frames=48,
        )

        force_path = figures / f"{sample_name}_force_baseline.svg"
        stress_path = figures / f"{sample_name}_stress_majorization.svg"
        force_animation_path = animations / f"{sample_name}_force_baseline_evolution.svg"
        stress_animation_path = animations / f"{sample_name}_stress_majorization_evolution.svg"
        render_graph_svg(force_path, graph, force_positions, title=f"{sample_name} force baseline")
        render_graph_svg(stress_path, graph, stress_positions, title=f"{sample_name} stress majorization")
        render_layout_animation_svg(
            force_animation_path,
            graph,
            force_frames,
            title=f"{sample_name} force baseline evolution",
            duration_seconds=18.0,
        )
        render_layout_animation_svg(
            stress_animation_path,
            graph,
            stress_frames,
            title=f"{sample_name} stress majorization evolution",
            duration_seconds=18.0,
        )
        generated_figures.extend([str(force_path), str(stress_path)])
        generated_animations.extend([str(force_animation_path), str(stress_animation_path)])

        panels.append((f"{sample_name} force", graph, force_positions))
        panels.append((f"{sample_name} stress", graph, stress_positions))
        rows.append(_metric_row(sample_name, "force", graph, force_positions, len(force_history)))
        rows.append(_metric_row(sample_name, "stress", graph, stress_positions, len(stress_history)))

    grid_path = figures / "traditional_high_order_comparison_grid.svg"
    metrics_path = reports / "traditional_high_order_metrics.csv"
    summary_path = reports / "traditional_high_order_summary.json"
    markdown_path = reports / "traditional_high_order_report.md"
    html_path = reports / "traditional_high_order_index.html"
    animation_index_path = reports / "traditional_high_order_animation_index.json"

    _render_comparison_grid_svg(grid_path, panels)
    _write_csv(metrics_path, rows)
    summary = _summary(rows)
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    animation_index_path.write_text(json.dumps(generated_animations, indent=2, ensure_ascii=False), encoding="utf-8")
    markdown_path.write_text(
        _markdown_report(
            rows=rows,
            summary=summary,
            grid_path=grid_path,
            figures=generated_figures,
            animations=generated_animations,
        ),
        encoding="utf-8",
    )
    html_path.write_text(
        _html_report(rows=rows, grid_path=grid_path, figures=generated_figures, animations=generated_animations),
        encoding="utf-8",
    )
    return {
        "sample_count": len(matrix_samples),
        "layout_count": len(rows),
        "animation_count": len(generated_animations),
        "grid": str(grid_path),
        "metrics": str(metrics_path),
        "summary": str(summary_path),
        "animation_index": str(animation_index_path),
        "markdown_report": str(markdown_path),
        "html_report": str(html_path),
    }


def default_report_samples() -> dict[str, np.ndarray]:
    return {
        "community_32": community_32_matrix(),
        "grid_16": _grid_matrix(4, 4),
        "two_hub_bridge_14": _two_hub_bridge_matrix(),
    }


def _grid_matrix(rows: int, cols: int) -> np.ndarray:
    n = rows * cols
    matrix = np.zeros((n, n), dtype=float)
    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            if c + 1 < cols:
                nxt = r * cols + c + 1
                matrix[idx, nxt] = matrix[nxt, idx] = 1.0
            if r + 1 < rows:
                nxt = (r + 1) * cols + c
                matrix[idx, nxt] = matrix[nxt, idx] = 1.0
    return matrix


def _two_hub_bridge_matrix() -> np.ndarray:
    n = 14
    matrix = np.zeros((n, n), dtype=float)
    left = range(0, 7)
    right = range(7, 14)
    for group in [left, right]:
        group = list(group)
        hub = group[0]
        for node in group[1:]:
            matrix[hub, node] = matrix[node, hub] = 3.0
        for i, node in enumerate(group[1:]):
            nxt = group[1:][(i + 1) % (len(group) - 1)]
            matrix[node, nxt] = matrix[nxt, node] = 1.0
    matrix[0, 7] = matrix[7, 0] = 1.2
    matrix[3, 10] = matrix[10, 3] = 0.8
    matrix[6, 13] = matrix[13, 6] = 0.6
    return matrix


def _metric_row(sample: str, method: str, graph: GraphData, positions: np.ndarray, iterations: int) -> dict[str, object]:
    desired = desired_distances_from_graph(graph, StressMajorizationConfig())
    weights = stress_weights(desired)
    metrics = layout_metrics(graph, positions, elapsed_seconds=0.0)
    return {
        "sample": sample,
        "method": method,
        "nodes": graph.node_count,
        "edges": graph.edge_count,
        "iterations_recorded": iterations,
        "overlap_count": metrics["overlap_count"],
        "mean_edge_length": metrics["mean_edge_length"],
        "edge_length_std": metrics["edge_length_std"],
        "weighted_stress": metrics["weighted_stress"],
        "raw_graph_stress": stress_value(positions, desired, weights),
        "normalized_graph_stress": normalized_stress_value(positions, desired, weights),
        "bounding_box_area": metrics["bounding_box_area"],
    }


def _summary(rows: list[dict[str, object]]) -> dict[str, object]:
    samples = sorted({str(row["sample"]) for row in rows})
    methods = sorted({str(row["method"]) for row in rows})
    result: dict[str, object] = {"samples": len(samples), "methods": methods, "by_method": {}}
    by_method: dict[str, dict[str, float]] = {}
    for method in methods:
        subset = [row for row in rows if row["method"] == method]
        stress = np.array([float(row["normalized_graph_stress"]) for row in subset], dtype=float)
        overlaps = np.array([float(row["overlap_count"]) for row in subset], dtype=float)
        by_method[method] = {
            "mean_normalized_graph_stress": float(stress.mean()) if stress.size else 0.0,
            "mean_overlap_count": float(overlaps.mean()) if overlaps.size else 0.0,
        }
    result["by_method"] = by_method
    return result


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _render_comparison_grid_svg(path: Path, panels: list[tuple[str, GraphData, np.ndarray]]) -> None:
    panel_w, panel_h = 430, 340
    cols = 2
    rows = (len(panels) + cols - 1) // cols
    width = 960
    height = 82 + rows * panel_h
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        '<text x="26" y="36" font-family="Arial, sans-serif" font-size="24" fill="#243042">Traditional High-Order Layout Comparison</text>',
        '<text x="26" y="58" font-family="Arial, sans-serif" font-size="13" fill="#59616f">force baseline vs stress majorization across representative graph structures</text>',
    ]
    for idx, (title, graph, positions) in enumerate(panels):
        col = idx % cols
        row = idx // cols
        ox = 38 + col * 455
        oy = 88 + row * panel_h
        coords = _normalize_positions(positions, panel_w - 42, panel_h - 62, 28)
        coords[:, 0] += ox
        coords[:, 1] += oy + 24
        parts.append(f'<text x="{ox}" y="{oy}" font-family="Arial, sans-serif" font-size="15" fill="#243042">{_escape(title)}</text>')
        parts.append(f'<rect x="{ox}" y="{oy + 16}" width="{panel_w - 42}" height="{panel_h - 62}" fill="#ffffff" stroke="#dce3ec"/>')
        for edge in graph.edges:
            x1, y1 = coords[edge.source]
            x2, y2 = coords[edge.target]
            parts.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#4b5568" stroke-width="1.2" opacity="0.40"/>')
        degree_max = max(float(graph.degrees.max(initial=1)), 1.0)
        for i, (x, y) in enumerate(coords):
            radius = 5.5 + 6.0 * float(graph.degrees[i]) / degree_max
            parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="#2f6f73" stroke="#ffffff" stroke-width="1.1"/>')
    parts.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")


def _normalize_positions(positions: np.ndarray, width: int, height: int, padding: int) -> np.ndarray:
    pos = np.asarray(positions, dtype=float)
    if pos.size == 0:
        return pos.copy()
    mins = pos.min(axis=0)
    maxs = pos.max(axis=0)
    span = np.maximum(maxs - mins, 1e-9)
    scaled = (pos - mins) / span
    x = padding + scaled[:, 0] * (width - 2 * padding)
    y = padding + (1.0 - scaled[:, 1]) * (height - 2 * padding)
    return np.column_stack([x, y])


def _markdown_report(
    rows: list[dict[str, object]],
    summary: dict[str, object],
    grid_path: Path,
    figures: list[str],
    animations: list[str],
) -> str:
    metric_rows = "\n".join(
        f"| `{row['sample']}` | `{row['method']}` | {row['nodes']} | {row['edges']} | "
        f"{float(row['normalized_graph_stress']):.6g} | {row['overlap_count']} |"
        for row in rows
    )
    figure_lines = "\n".join(f"- `{figure}`" for figure in figures)
    animation_lines = "\n".join(f"- `{animation}`" for animation in animations)
    return f"""# H3 Traditional High-Order Visual Report Pack

## Purpose

This report pack collects advanced traditional graph drawing artifacts in one place. It compares the original force-directed baseline with H1 stress majorization on representative graph structures.

## Summary

```json
{json.dumps(summary, indent=2, ensure_ascii=False)}
```

## Comparison Grid

`{grid_path}`

## Metrics

| Sample | Method | Nodes | Edges | Normalized Graph Stress | Overlaps |
| --- | --- | ---: | ---: | ---: | ---: |
{metric_rows}

## Individual Figures

{figure_lines}

## Animations

{animation_lines}

## Interpretation

- Force-directed layout remains the direct, physically intuitive baseline.
- Stress majorization is better aligned with all-pairs graph-theoretic distances.
- The two methods should be compared by visual readability, overlap count, and normalized graph stress rather than by appearance alone.
"""


def _html_report(rows: list[dict[str, object]], grid_path: Path, figures: list[str], animations: list[str]) -> str:
    table_rows = "\n".join(
        "<tr>"
        f"<td>{_escape(str(row['sample']))}</td>"
        f"<td>{_escape(str(row['method']))}</td>"
        f"<td>{row['nodes']}</td>"
        f"<td>{row['edges']}</td>"
        f"<td>{float(row['normalized_graph_stress']):.6g}</td>"
        f"<td>{row['overlap_count']}</td>"
        "</tr>"
        for row in rows
    )
    figure_items = "\n".join(f"<li><code>{_escape(figure)}</code></li>" for figure in figures)
    animation_items = "\n".join(f"<li><code>{_escape(animation)}</code></li>" for animation in animations)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Traditional High-Order Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; color: #243042; background: #fbfbf8; }}
    table {{ border-collapse: collapse; margin-top: 16px; }}
    th, td {{ border: 1px solid #d8dee8; padding: 7px 10px; text-align: right; }}
    th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) {{ text-align: left; }}
    code {{ background: #eef2f6; padding: 2px 4px; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>Traditional High-Order Report</h1>
  <p>Advanced traditional graph drawing artifacts: force-directed baseline and stress majorization.</p>
  <h2>Comparison Grid</h2>
  <p><code>{_escape(str(grid_path))}</code></p>
  <h2>Metrics</h2>
  <table>
    <thead><tr><th>Sample</th><th>Method</th><th>Nodes</th><th>Edges</th><th>Normalized Graph Stress</th><th>Overlaps</th></tr></thead>
    <tbody>{table_rows}</tbody>
  </table>
  <h2>Figures</h2>
  <ul>{figure_items}</ul>
  <h2>Animations</h2>
  <ul>{animation_items}</ul>
</body>
</html>
"""


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
