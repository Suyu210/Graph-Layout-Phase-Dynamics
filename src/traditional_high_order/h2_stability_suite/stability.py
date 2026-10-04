from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from common.graph_data import GraphData, build_graph
from common.initial_positions import diverse_initial_positions
from common.matrix_io import clean_adjacency, load_matrix
from common.metrics import layout_metrics
from common.svg_render import render_layout_animation_svg, render_layout_grid_svg
from traditional_minimal.force_layout import ForceLayoutConfig, force_directed_layout, force_directed_layout_trace
from traditional_high_order.h1_stress_majorization.stress_majorization import (
    StressMajorizationConfig,
    desired_distances_from_graph,
    normalized_stress_value,
    stress_majorization_layout,
    stress_majorization_layout_trace,
    stress_value,
    stress_weights,
)


@dataclass(frozen=True)
class StabilityConfig:
    seeds: tuple[int, ...] = (17, 29, 41, 53)
    force_iterations: int = 700
    stress_iterations: int = 120
    initial_spread: float = 0.018


def procrustes_align(reference: np.ndarray, positions: np.ndarray) -> np.ndarray:
    ref = _center_scale(reference)
    pos = _center_scale(positions)
    if ref.shape != pos.shape:
        raise ValueError("reference and positions must have the same shape")
    covariance = pos.T @ ref
    u, _s, vt = np.linalg.svd(covariance)
    rotation = u @ vt
    if np.linalg.det(rotation) < 0.0:
        u[:, -1] *= -1.0
        rotation = u @ vt
    return pos @ rotation


def rms_layout_distance(reference: np.ndarray, positions: np.ndarray) -> float:
    aligned = procrustes_align(reference, positions)
    ref = _center_scale(reference)
    return float(np.sqrt(np.mean(np.sum(np.square(aligned - ref), axis=1))))


def evaluate_traditional_stability(
    matrix_path: str | Path,
    output_root: str | Path,
    *,
    name: str | None = None,
    config: StabilityConfig | None = None,
) -> dict[str, str | int | float]:
    cfg = config or StabilityConfig()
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
    force_results = _run_method_family(graph, method="force", seeds=cfg.seeds, cfg=cfg)
    stress_results = _run_method_family(graph, method="stress", seeds=cfg.seeds, cfg=cfg)
    all_results = force_results + stress_results

    rows = _metric_rows(graph, all_results)
    summary = _summary(rows)

    grid_path = figures / f"{run_name}_traditional_stability_grid.svg"
    metrics_path = reports / f"{run_name}_traditional_stability_metrics.csv"
    summary_path = reports / f"{run_name}_traditional_stability_summary.json"
    report_path = reports / f"{run_name}_traditional_stability_report.md"
    animation_paths = _write_reference_animations(graph, animations=animations, run_name=run_name, cfg=cfg)

    panels = [(f"{item['method']} seed={item['seed']}", graph, item["positions"]) for item in all_results]
    render_layout_grid_svg(grid_path, panels, width=1200, heading="Initialization Sensitivity")
    _write_csv(metrics_path, rows)
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(
        _report(run_name=run_name, source=source, graph=graph, cfg=cfg, summary=summary, artifacts={
            "stability_grid": str(grid_path),
            "force_reference_animation": str(animation_paths["force"]),
            "stress_reference_animation": str(animation_paths["stress"]),
            "metrics_csv": str(metrics_path),
            "summary_json": str(summary_path),
        }),
        encoding="utf-8",
    )
    return {
        "name": run_name,
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "grid": str(grid_path),
        "force_animation": str(animation_paths["force"]),
        "stress_animation": str(animation_paths["stress"]),
        "metrics": str(metrics_path),
        "summary": str(summary_path),
        "report": str(report_path),
        "runs": len(all_results),
        "force_mean_rms": float(summary.get("force", {}).get("mean_rms_to_reference", 0.0)),
        "stress_mean_rms": float(summary.get("stress", {}).get("mean_rms_to_reference", 0.0)),
    }


def _run_method_family(
    graph: GraphData,
    *,
    method: str,
    seeds: tuple[int, ...],
    cfg: StabilityConfig,
) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for seed in seeds:
        initial = diverse_initial_positions(graph.node_count, spread=cfg.initial_spread, seed=seed)
        if method == "force":
            positions, history = force_directed_layout(
                graph,
                initial_positions=initial,
                config=_force_config(cfg, seed),
            )
        elif method == "stress":
            positions, history = stress_majorization_layout(
                graph,
                initial_positions=initial,
                config=StressMajorizationConfig(iterations=cfg.stress_iterations, seed=seed),
            )
        else:
            raise ValueError(f"unknown method: {method}")
        results.append({"method": method, "seed": seed, "positions": positions, "history_len": len(history)})
    return results


def _force_config(cfg: StabilityConfig, seed: int) -> ForceLayoutConfig:
    return ForceLayoutConfig(
        iterations=cfg.force_iterations,
        min_iterations=cfg.force_iterations,
        convergence_tol=0.0,
        ideal_length=0.48,
        attraction=0.018,
        repulsion=0.026,
        gravity=0.004,
        cooling=0.9994,
        initial_temperature=0.010,
        seed=seed,
    )


def _write_reference_animations(
    graph: GraphData,
    *,
    animations: Path,
    run_name: str,
    cfg: StabilityConfig,
) -> dict[str, Path]:
    seed = cfg.seeds[0] if cfg.seeds else 17
    initial = diverse_initial_positions(graph.node_count, spread=cfg.initial_spread, seed=seed)
    force_capture = max(cfg.force_iterations // 42, 1)
    stress_capture = max(cfg.stress_iterations // 42, 1)

    _force_positions, _force_history, force_frames = force_directed_layout_trace(
        graph,
        initial_positions=initial,
        config=_force_config(cfg, seed),
        capture_every=force_capture,
        max_frames=48,
        normalize_frames=False,
    )
    _stress_positions, _stress_history, stress_frames = stress_majorization_layout_trace(
        graph,
        initial_positions=initial,
        config=StressMajorizationConfig(iterations=cfg.stress_iterations, seed=seed),
        capture_every=stress_capture,
        max_frames=48,
    )

    force_path = animations / f"{run_name}_force_reference_stability_evolution.svg"
    stress_path = animations / f"{run_name}_stress_reference_stability_evolution.svg"
    render_layout_animation_svg(
        force_path,
        graph,
        force_frames,
        title=f"{run_name} force reference stability evolution",
        duration_seconds=24.0,
    )
    render_layout_animation_svg(
        stress_path,
        graph,
        stress_frames,
        title=f"{run_name} stress reference stability evolution",
        duration_seconds=24.0,
    )
    return {"force": force_path, "stress": stress_path}


def _metric_rows(graph: GraphData, results: list[dict[str, object]]) -> list[dict[str, object]]:
    desired = desired_distances_from_graph(graph, StressMajorizationConfig())
    weights = stress_weights(desired)
    references: dict[str, np.ndarray] = {}
    for item in results:
        method = str(item["method"])
        references.setdefault(method, np.asarray(item["positions"], dtype=float))

    rows: list[dict[str, object]] = []
    for item in results:
        method = str(item["method"])
        positions = np.asarray(item["positions"], dtype=float)
        metrics = layout_metrics(graph, positions, elapsed_seconds=0.0)
        rows.append(
            {
                "method": method,
                "seed": int(item["seed"]),
                "iterations_recorded": int(item["history_len"]),
                "rms_to_reference": rms_layout_distance(references[method], positions),
                "raw_stress": stress_value(positions, desired, weights),
                "normalized_stress": normalized_stress_value(positions, desired, weights),
                "overlap_count": metrics["overlap_count"],
                "mean_edge_length": metrics["mean_edge_length"],
                "edge_length_std": metrics["edge_length_std"],
                "weighted_stress": metrics["weighted_stress"],
                "bounding_box_area": metrics["bounding_box_area"],
            }
        )
    return rows


def _summary(rows: list[dict[str, object]]) -> dict[str, dict[str, float | int]]:
    methods = sorted({str(row["method"]) for row in rows})
    summary: dict[str, dict[str, float | int]] = {}
    for method in methods:
        subset = [row for row in rows if row["method"] == method]
        rms = np.array([float(row["rms_to_reference"]) for row in subset], dtype=float)
        stress = np.array([float(row["normalized_stress"]) for row in subset], dtype=float)
        overlaps = np.array([float(row["overlap_count"]) for row in subset], dtype=float)
        summary[method] = {
            "runs": len(subset),
            "mean_rms_to_reference": float(rms.mean()) if rms.size else 0.0,
            "max_rms_to_reference": float(rms.max()) if rms.size else 0.0,
            "mean_normalized_stress": float(stress.mean()) if stress.size else 0.0,
            "mean_overlap_count": float(overlaps.mean()) if overlaps.size else 0.0,
        }
    return summary


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _report(
    *,
    run_name: str,
    source: Path,
    graph: GraphData,
    cfg: StabilityConfig,
    summary: dict[str, dict[str, float | int]],
    artifacts: dict[str, str],
) -> str:
    summary_rows = []
    for method, values in summary.items():
        summary_rows.append(
            f"| `{method}` | {values['runs']} | {values['mean_rms_to_reference']:.6g} | "
            f"{values['max_rms_to_reference']:.6g} | {values['mean_normalized_stress']:.6g} | "
            f"{values['mean_overlap_count']:.6g} |"
        )
    artifact_rows = "\n".join(f"| {key} | `{value}` |" for key, value in artifacts.items())
    return f"""# H2 Traditional Stability Report: {run_name}

## Input

- Source: `{source}`
- Cleaned graph: {graph.node_count} nodes, {graph.edge_count} edges, {len(graph.components)} components
- Seeds: `{cfg.seeds}`

## Purpose

This high-order traditional increment tests whether classical layout results remain stable under different initial positions. It compares the existing force-directed baseline with H1 stress majorization, without using any phase-dynamics phase state.

## Summary

| Method | Runs | Mean RMS to Reference | Max RMS to Reference | Mean Normalized Stress | Mean Overlap Count |
| --- | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(summary_rows)}

## Artifacts

| Artifact | Path |
| --- | --- |
{artifact_rows}
"""


def _center_scale(positions: np.ndarray) -> np.ndarray:
    pos = np.asarray(positions, dtype=float).copy()
    if pos.size == 0:
        return pos
    pos -= pos.mean(axis=0, keepdims=True)
    scale = float(np.sqrt(np.mean(np.sum(np.square(pos), axis=1))))
    if scale <= 1e-12:
        return pos
    return pos / scale
