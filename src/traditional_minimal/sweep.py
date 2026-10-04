from __future__ import annotations

import csv
from pathlib import Path

from common.graph_data import build_graph
from common.matrix_io import clean_adjacency, load_matrix
from common.metrics import layout_metrics
from common.svg_render import render_layout_grid_svg
from .force_layout import ForceLayoutConfig, force_directed_layout
from .spectral import spectral_initial_layout


def run_parameter_sweep(matrix_path: str | Path, output_root: str | Path, *, name: str | None = None) -> dict[str, str]:
    source = Path(matrix_path)
    run_name = name or source.stem
    out = Path(output_root)
    figures = out / "figures"
    reports = out / "reports"
    figures.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)

    graph = build_graph(clean_adjacency(load_matrix(source)))
    initial = spectral_initial_layout(graph.adjacency)
    configs = {
        "balanced": ForceLayoutConfig(iterations=220, attraction=0.055, repulsion=0.045, gravity=0.025, cooling=0.965),
        "compact": ForceLayoutConfig(iterations=220, attraction=0.075, repulsion=0.030, gravity=0.045, cooling=0.965),
        "expanded": ForceLayoutConfig(iterations=220, attraction=0.040, repulsion=0.075, gravity=0.015, cooling=0.965),
        "slow_cooling": ForceLayoutConfig(iterations=320, attraction=0.055, repulsion=0.045, gravity=0.025, cooling=0.985),
    }

    panels = []
    metrics_rows = []
    for label, cfg in configs.items():
        positions, history = force_directed_layout(graph, initial_positions=initial, config=cfg)
        metrics = layout_metrics(graph, positions, elapsed_seconds=0.0)
        metrics_rows.append({"profile": label, "iterations": len(history), **metrics})
        panels.append((label, graph, positions))

    grid_path = figures / f"{run_name}_traditional_parameter_sweep.svg"
    table_path = reports / f"{run_name}_traditional_parameter_sweep_metrics.csv"
    render_layout_grid_svg(grid_path, panels)
    _write_metrics_csv(table_path, metrics_rows)
    return {"grid": str(grid_path), "metrics": str(table_path)}


def _write_metrics_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
