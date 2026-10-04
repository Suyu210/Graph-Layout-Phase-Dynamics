from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from common.graph_data import GraphData
from .spectral import normalize_layout, spectral_initial_layout


@dataclass(frozen=True)
class ForceLayoutConfig:
    iterations: int = 240
    min_iterations: int = 0
    convergence_tol: float = 1e-5
    ideal_length: float = 0.62
    attraction: float = 0.055
    repulsion: float = 0.045
    gravity: float = 0.025
    cooling: float = 0.965
    initial_temperature: float = 0.18
    seed: int = 7


def force_directed_layout(
    graph: GraphData,
    *,
    initial_positions: np.ndarray | None = None,
    config: ForceLayoutConfig | None = None,
) -> tuple[np.ndarray, list[float]]:
    positions, displacement_history, _frames = _run_force_layout(
        graph,
        initial_positions=initial_positions,
        config=config,
        capture_every=0,
    )
    return positions, displacement_history


def force_directed_layout_trace(
    graph: GraphData,
    *,
    initial_positions: np.ndarray | None = None,
    config: ForceLayoutConfig | None = None,
    capture_every: int = 6,
    max_frames: int = 48,
    normalize_frames: bool = True,
) -> tuple[np.ndarray, list[float], list[np.ndarray]]:
    return _run_force_layout(
        graph,
        initial_positions=initial_positions,
        config=config,
        capture_every=capture_every,
        max_frames=max_frames,
        normalize_frames=normalize_frames,
    )


def _run_force_layout(
    graph: GraphData,
    *,
    initial_positions: np.ndarray | None,
    config: ForceLayoutConfig | None,
    capture_every: int,
    max_frames: int = 48,
    normalize_frames: bool = True,
) -> tuple[np.ndarray, list[float], list[np.ndarray]]:
    cfg = config or ForceLayoutConfig()
    rng = np.random.default_rng(cfg.seed)
    n = graph.node_count
    if initial_positions is None:
        positions = spectral_initial_layout(graph.adjacency)
    else:
        positions = np.asarray(initial_positions, dtype=float).copy()
    if positions.shape != (n, 2):
        raise ValueError("initial_positions must have shape (node_count, 2)")

    positions += rng.normal(0.0, 1e-4, size=positions.shape)
    temperature = cfg.initial_temperature
    displacement_history: list[float] = []
    frames: list[np.ndarray] = [_capture_frame(positions, normalize_frames)] if capture_every > 0 else []

    for step in range(cfg.iterations):
        forces = np.zeros_like(positions)

        for i in range(n):
            for j in range(i + 1, n):
                delta = positions[i] - positions[j]
                dist = max(float(np.linalg.norm(delta)), 1e-6)
                direction = delta / dist
                degree_charge = 1.0 + 0.08 * (graph.degrees[i] + graph.degrees[j])
                magnitude = cfg.repulsion * degree_charge * (cfg.ideal_length**2) / dist
                forces[i] += direction * magnitude
                forces[j] -= direction * magnitude

        for edge in graph.edges:
            i, j = edge.source, edge.target
            delta = positions[i] - positions[j]
            dist = max(float(np.linalg.norm(delta)), 1e-6)
            direction = delta / dist
            magnitude = cfg.attraction * edge.weight * (dist**2) / max(cfg.ideal_length, 1e-6)
            forces[i] -= direction * magnitude
            forces[j] += direction * magnitude

        forces -= cfg.gravity * positions

        norms = np.linalg.norm(forces, axis=1)
        moves = np.zeros_like(positions)
        active = norms > 1e-12
        moves[active] = forces[active] / norms[active, None] * np.minimum(norms[active], temperature)[:, None]
        positions += moves
        displacement_history.append(float(np.mean(np.linalg.norm(moves, axis=1))))
        temperature *= cfg.cooling
        if capture_every > 0 and (step + 1) % capture_every == 0 and len(frames) < max_frames:
            frames.append(_capture_frame(positions, normalize_frames))

        if step + 1 >= cfg.min_iterations and displacement_history[-1] < cfg.convergence_tol:
            break

    final_positions = normalize_layout(positions, scale=1.0)
    if capture_every > 0:
        final_frame = final_positions if normalize_frames else positions.copy()
        if not frames or not np.allclose(frames[-1], final_frame):
            frames.append(final_frame)
    return final_positions, displacement_history, frames


def _capture_frame(positions: np.ndarray, normalize_frames: bool) -> np.ndarray:
    if normalize_frames:
        return normalize_layout(positions, scale=1.0)
    return np.asarray(positions, dtype=float).copy()
