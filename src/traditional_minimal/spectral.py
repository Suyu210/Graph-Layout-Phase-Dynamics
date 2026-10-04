from __future__ import annotations

import math

import numpy as np


def circular_layout(node_count: int, radius: float = 1.0) -> np.ndarray:
    if node_count <= 0:
        return np.zeros((0, 2), dtype=float)
    angles = np.linspace(0.0, 2.0 * math.pi, node_count, endpoint=False)
    return np.column_stack([radius * np.cos(angles), radius * np.sin(angles)])


def spectral_initial_layout(adjacency: np.ndarray, scale: float = 1.0) -> np.ndarray:
    matrix = np.asarray(adjacency, dtype=float)
    n = matrix.shape[0]
    if n == 0:
        return np.zeros((0, 2), dtype=float)
    if n < 3 or np.count_nonzero(matrix) == 0:
        return circular_layout(n, scale)

    degree = np.diag(matrix.sum(axis=1))
    laplacian = degree - matrix
    eigenvalues, eigenvectors = np.linalg.eigh(laplacian)
    order = np.argsort(eigenvalues)
    eigenvectors = eigenvectors[:, order]

    coords = eigenvectors[:, 1:3]
    if coords.shape[1] < 2:
        return circular_layout(n, scale)
    if np.linalg.norm(coords[:, 0]) < 1e-9 or np.linalg.norm(coords[:, 1]) < 1e-9:
        return circular_layout(n, scale)
    return normalize_layout(coords, scale=scale)


def normalize_layout(positions: np.ndarray, scale: float = 1.0) -> np.ndarray:
    pos = np.asarray(positions, dtype=float).copy()
    if pos.size == 0:
        return pos
    pos -= pos.mean(axis=0, keepdims=True)
    max_abs = float(np.max(np.abs(pos)))
    if max_abs < 1e-9:
        return circular_layout(pos.shape[0], scale)
    return (pos / max_abs) * scale
