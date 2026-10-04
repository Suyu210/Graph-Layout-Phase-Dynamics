from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from common.graph_data import GraphData


@dataclass(frozen=True)
class StressMajorizationConfig:
    iterations: int = 180
    convergence_tol: float = 1e-7
    disconnected_distance_factor: float = 2.0
    distance_eps: float = 1e-9
    seed: int = 13
    jitter: float = 1e-4


def shortest_path_distances(adjacency: np.ndarray, *, eps: float = 1e-9) -> np.ndarray:
    matrix = np.asarray(adjacency, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("adjacency must be a square matrix")

    n = matrix.shape[0]
    distances = np.full((n, n), np.inf, dtype=float)
    np.fill_diagonal(distances, 0.0)
    positive = matrix > eps
    distances[positive] = 1.0 / np.maximum(matrix[positive], eps)

    for k in range(n):
        via_k = distances[:, [k]] + distances[[k], :]
        distances = np.minimum(distances, via_k)
    return distances


def desired_distances_from_graph(graph: GraphData, config: StressMajorizationConfig) -> np.ndarray:
    distances = shortest_path_distances(graph.adjacency, eps=config.distance_eps)
    off_diag = distances[~np.eye(graph.node_count, dtype=bool)]
    finite = off_diag[np.isfinite(off_diag) & (off_diag > 0.0)]
    if finite.size == 0:
        return np.ones_like(distances)

    max_finite = float(finite.max())
    distances = distances.copy()
    distances[~np.isfinite(distances)] = max_finite * config.disconnected_distance_factor
    median = float(np.median(finite))
    if median > config.distance_eps:
        distances /= median
    np.fill_diagonal(distances, 0.0)
    return distances


def stress_weights(desired_distances: np.ndarray, *, eps: float = 1e-9) -> np.ndarray:
    distances = np.asarray(desired_distances, dtype=float)
    weights = np.zeros_like(distances)
    mask = distances > eps
    weights[mask] = 1.0 / np.square(distances[mask])
    np.fill_diagonal(weights, 0.0)
    return weights


def classical_mds_initial_layout(desired_distances: np.ndarray, *, seed: int = 13, jitter: float = 1e-4) -> np.ndarray:
    distances = np.asarray(desired_distances, dtype=float)
    n = distances.shape[0]
    if n == 0:
        return np.zeros((0, 2), dtype=float)
    if n == 1:
        return np.zeros((1, 2), dtype=float)

    squared = np.square(distances)
    centering = np.eye(n) - np.ones((n, n), dtype=float) / n
    gram = -0.5 * centering @ squared @ centering
    eigenvalues, eigenvectors = np.linalg.eigh(gram)
    order = np.argsort(eigenvalues)[::-1]
    eigenvalues = eigenvalues[order]
    eigenvectors = eigenvectors[:, order]

    coords = np.zeros((n, 2), dtype=float)
    usable = min(2, n)
    for axis in range(usable):
        value = max(float(eigenvalues[axis]), 0.0)
        coords[:, axis] = eigenvectors[:, axis] * np.sqrt(value)
    if np.linalg.norm(coords) < 1e-12:
        rng = np.random.default_rng(seed)
        coords = rng.normal(0.0, 0.05, size=(n, 2))
    if jitter > 0.0:
        rng = np.random.default_rng(seed)
        coords += rng.normal(0.0, jitter, size=coords.shape)
    return _center(coords)


def stress_value(positions: np.ndarray, desired_distances: np.ndarray, weights: np.ndarray) -> float:
    pos = np.asarray(positions, dtype=float)
    delta = pos[:, None, :] - pos[None, :, :]
    actual = np.linalg.norm(delta, axis=2)
    residual = actual - desired_distances
    return float(0.5 * np.sum(weights * np.square(residual)))


def normalized_stress_value(positions: np.ndarray, desired_distances: np.ndarray, weights: np.ndarray) -> float:
    denom = float(0.5 * np.sum(weights * np.square(desired_distances)))
    if denom <= 1e-12:
        return 0.0
    return stress_value(positions, desired_distances, weights) / denom


def stress_majorization_layout(
    graph: GraphData,
    *,
    initial_positions: np.ndarray | None = None,
    config: StressMajorizationConfig | None = None,
) -> tuple[np.ndarray, list[float]]:
    positions, history, _frames = stress_majorization_layout_trace(
        graph,
        initial_positions=initial_positions,
        config=config,
        capture_every=0,
    )
    return positions, history


def stress_majorization_layout_trace(
    graph: GraphData,
    *,
    initial_positions: np.ndarray | None = None,
    config: StressMajorizationConfig | None = None,
    capture_every: int = 8,
    max_frames: int = 48,
) -> tuple[np.ndarray, list[float], list[np.ndarray]]:
    cfg = config or StressMajorizationConfig()
    n = graph.node_count
    desired = desired_distances_from_graph(graph, cfg)
    weights = stress_weights(desired, eps=cfg.distance_eps)
    if initial_positions is None:
        positions = classical_mds_initial_layout(desired, seed=cfg.seed, jitter=cfg.jitter)
    else:
        positions = np.asarray(initial_positions, dtype=float).copy()
        if positions.shape != (n, 2):
            raise ValueError("initial_positions must have shape (node_count, 2)")
        if cfg.jitter > 0.0:
            rng = np.random.default_rng(cfg.seed)
            positions += rng.normal(0.0, cfg.jitter, size=positions.shape)
        positions = _center(positions)

    if n <= 1:
        return positions, [0.0], [positions.copy()] if capture_every > 0 else []

    v = _laplacian_from_weights(weights)
    v_pinv = np.linalg.pinv(v)
    history: list[float] = [stress_value(positions, desired, weights)]
    frames: list[np.ndarray] = [positions.copy()] if capture_every > 0 else []

    for step in range(cfg.iterations):
        b = _majorization_matrix(positions, desired, weights, eps=cfg.distance_eps)
        updated = v_pinv @ (b @ positions)
        updated = _center(updated)
        current_stress = stress_value(updated, desired, weights)
        history.append(current_stress)
        movement = float(np.mean(np.linalg.norm(updated - positions, axis=1)))
        positions = updated

        if capture_every > 0 and (step + 1) % capture_every == 0 and len(frames) < max_frames:
            frames.append(positions.copy())
        if movement < cfg.convergence_tol:
            break

    if capture_every > 0 and not np.allclose(frames[-1], positions):
        frames.append(positions.copy())
    return positions, history, frames


def _laplacian_from_weights(weights: np.ndarray) -> np.ndarray:
    v = -np.asarray(weights, dtype=float).copy()
    np.fill_diagonal(v, 0.0)
    np.fill_diagonal(v, -v.sum(axis=1))
    return v


def _majorization_matrix(
    positions: np.ndarray,
    desired_distances: np.ndarray,
    weights: np.ndarray,
    *,
    eps: float,
) -> np.ndarray:
    delta = positions[:, None, :] - positions[None, :, :]
    actual = np.maximum(np.linalg.norm(delta, axis=2), eps)
    b = -weights * desired_distances / actual
    np.fill_diagonal(b, 0.0)
    np.fill_diagonal(b, -b.sum(axis=1))
    return b


def _center(positions: np.ndarray) -> np.ndarray:
    if positions.size == 0:
        return positions.copy()
    return np.asarray(positions, dtype=float) - np.asarray(positions, dtype=float).mean(axis=0, keepdims=True)
