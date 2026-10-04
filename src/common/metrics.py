from __future__ import annotations

import math

import numpy as np

from .graph_data import GraphData


def edge_lengths(graph: GraphData, positions: np.ndarray) -> np.ndarray:
    if not graph.edges:
        return np.zeros(0, dtype=float)
    lengths = []
    for edge in graph.edges:
        delta = positions[edge.source] - positions[edge.target]
        lengths.append(float(np.linalg.norm(delta)))
    return np.array(lengths, dtype=float)


def node_overlap_count(positions: np.ndarray, min_distance: float = 0.035) -> int:
    count = 0
    n = positions.shape[0]
    for i in range(n):
        for j in range(i + 1, n):
            if float(np.linalg.norm(positions[i] - positions[j])) < min_distance:
                count += 1
    return count


def weighted_stress(graph: GraphData, positions: np.ndarray, ideal_length: float = 0.55) -> float:
    stress = 0.0
    for edge in graph.edges:
        dist = float(np.linalg.norm(positions[edge.source] - positions[edge.target]))
        stress += edge.weight * (dist - ideal_length) ** 2
    return float(stress)


def bounding_box_area(positions: np.ndarray) -> float:
    if positions.size == 0:
        return 0.0
    mins = positions.min(axis=0)
    maxs = positions.max(axis=0)
    width, height = maxs - mins
    return float(max(width, 0.0) * max(height, 0.0))


def layout_metrics(graph: GraphData, positions: np.ndarray, elapsed_seconds: float = 0.0) -> dict[str, float | int]:
    lengths = edge_lengths(graph, positions)
    return {
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "component_count": len(graph.components),
        "density": graph.density,
        "overlap_count": node_overlap_count(positions),
        "mean_edge_length": float(lengths.mean()) if lengths.size else 0.0,
        "edge_length_std": float(lengths.std()) if lengths.size else 0.0,
        "weighted_stress": weighted_stress(graph, positions),
        "bounding_box_area": bounding_box_area(positions),
        "elapsed_seconds": float(elapsed_seconds),
    }


def metrics_to_markdown(metrics: dict[str, float | int]) -> str:
    rows = ["| Metric | Value |", "| --- | ---: |"]
    for key, value in metrics.items():
        if isinstance(value, float) and math.isfinite(value):
            rendered = f"{value:.6g}"
        else:
            rendered = str(value)
        rows.append(f"| `{key}` | {rendered} |")
    return "\n".join(rows) + "\n"
