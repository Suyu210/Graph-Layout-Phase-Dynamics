from __future__ import annotations

import numpy as np

from common.graph_data import GraphData
from .config import PhaseFieldConfig


def phase_force_layout_trace(
    graph: GraphData,
    *,
    initial_positions: np.ndarray,
    config: PhaseFieldConfig,
    capture_every: int = 24,
    max_frames: int = 150,
) -> tuple[np.ndarray, list[float], list[np.ndarray]]:
    rng = np.random.default_rng(config.layout_seed)
    positions = np.asarray(initial_positions, dtype=float).copy()
    if positions.shape != (graph.node_count, 2):
        raise ValueError("initial_positions must have shape (node_count, 2)")
    positions += rng.normal(0.0, 1e-4, size=positions.shape)

    temperature = config.initial_temperature
    history: list[float] = []
    frames: list[np.ndarray] = [positions.copy()]
    n = graph.node_count

    for step in range(config.iterations):
        forces = np.zeros_like(positions)

        for i in range(n):
            for j in range(i + 1, n):
                delta = positions[i] - positions[j]
                dist = max(float(np.linalg.norm(delta)), 1e-6)
                direction = delta / dist
                degree_charge = 1.0 + 0.08 * (graph.degrees[i] + graph.degrees[j])
                magnitude = config.repulsion * degree_charge * (config.ideal_length**2) / dist
                forces[i] += direction * magnitude
                forces[j] -= direction * magnitude

        for edge in graph.edges:
            i, j = edge.source, edge.target
            delta = positions[i] - positions[j]
            dist = max(float(np.linalg.norm(delta)), 1e-6)
            direction = delta / dist
            magnitude = config.attraction * edge.weight * (dist**2) / max(config.ideal_length, 1e-6)
            forces[i] -= direction * magnitude
            forces[j] += direction * magnitude

        forces -= config.gravity * positions
        norms = np.linalg.norm(forces, axis=1)
        moves = np.zeros_like(positions)
        active = norms > 1e-12
        moves[active] = forces[active] / norms[active, None] * np.minimum(norms[active], temperature)[:, None]
        positions += moves
        mean_move = float(np.mean(np.linalg.norm(moves, axis=1)))
        history.append(mean_move)
        temperature *= config.cooling

        if (step + 1) % capture_every == 0 and len(frames) < max_frames:
            frames.append(positions.copy())
        if step + 1 >= config.min_iterations and mean_move < config.convergence_tol:
            break

    if not np.allclose(frames[-1], positions):
        frames.append(positions.copy())
    return positions, history, frames
