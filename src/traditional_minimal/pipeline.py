from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

from common.graph_data import build_graph
from common.matrix_io import clean_adjacency, load_matrix, matrix_summary
from common.metrics import layout_metrics, metrics_to_markdown
from common.svg_render import render_graph_svg, render_matrix_heatmap_svg
from .force_layout import ForceLayoutConfig, force_directed_layout
from .spectral import spectral_initial_layout


def run_traditional_pipeline(
    matrix_path: str | Path,
    output_root: str | Path,
    *,
    name: str | None = None,
    config: ForceLayoutConfig | None = None,
) -> dict[str, str | float | int]:
    source = Path(matrix_path)
    run_name = name or source.stem
    out = Path(output_root)
    figures = out / "figures"
    reports = out / "reports"
    data = out / "data"
    figures.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)

    raw = load_matrix(source)
    adjacency = clean_adjacency(raw)
    graph = build_graph(adjacency)
    initial = spectral_initial_layout(adjacency)

    start = time.perf_counter()
    positions, history = force_directed_layout(graph, initial_positions=initial, config=config)
    elapsed = time.perf_counter() - start

    metrics = layout_metrics(graph, positions, elapsed_seconds=elapsed)
    result_prefix = f"{run_name}_traditional"
    heatmap_path = figures / f"{run_name}_matrix_heatmap.svg"
    layout_path = figures / f"{result_prefix}.svg"
    coords_path = data / f"{result_prefix}_coordinates.csv"
    metrics_path = reports / f"{result_prefix}_metrics.json"
    report_path = reports / f"{result_prefix}_run_report.md"

    render_matrix_heatmap_svg(heatmap_path, adjacency, title=f"{run_name} cleaned adjacency")
    render_graph_svg(layout_path, graph, positions, title=f"{run_name} traditional force layout")
    _write_coordinates(coords_path, positions)
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(
        _run_report(
            run_name=run_name,
            source=source,
            raw_summary=matrix_summary(raw),
            graph=graph,
            metrics=metrics,
            config=config or ForceLayoutConfig(),
            history=history,
            artifacts={
                "heatmap": str(heatmap_path),
                "layout": str(layout_path),
                "coordinates": str(coords_path),
                "metrics": str(metrics_path),
            },
        ),
        encoding="utf-8",
    )

    return {
        "name": run_name,
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "elapsed_seconds": elapsed,
        "layout": str(layout_path),
        "heatmap": str(heatmap_path),
        "coordinates": str(coords_path),
        "metrics": str(metrics_path),
        "report": str(report_path),
    }


def _write_coordinates(path: Path, positions: np.ndarray) -> None:
    rows = ["node,x,y"]
    for i, (x, y) in enumerate(positions):
        rows.append(f"{i},{x:.8f},{y:.8f}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _run_report(
    *,
    run_name: str,
    source: Path,
    raw_summary: dict[str, float | int],
    graph,
    metrics: dict[str, float | int],
    config: ForceLayoutConfig,
    history: list[float],
    artifacts: dict[str, str],
) -> str:
    config_rows = "\n".join(f"| `{k}` | {v} |" for k, v in asdict(config).items())
    summary_rows = "\n".join(f"| `{k}` | {v} |" for k, v in raw_summary.items())
    artifact_rows = "\n".join(f"| {k} | `{v}` |" for k, v in artifacts.items())
    final_move = history[-1] if history else 0.0
    return f"""# Traditional Run Report: {run_name}

## Input

- Source: `{source}`
- Cleaned graph: {graph.node_count} nodes, {graph.edge_count} edges, {len(graph.components)} components

## Matrix Summary

| Field | Value |
| --- | ---: |
{summary_rows}

## Layout Configuration

| Parameter | Value |
| --- | ---: |
{config_rows}

## Validation Metrics

{metrics_to_markdown(metrics)}

## Convergence

- Iterations executed: {len(history)}
- Final mean displacement: {final_move:.6g}

## Artifacts

| Artifact | Path |
| --- | --- |
{artifact_rows}
"""
