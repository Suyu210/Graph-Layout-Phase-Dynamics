from __future__ import annotations

import csv
from pathlib import Path

import numpy as np


def load_matrix(path: str | Path) -> np.ndarray:
    matrix_path = Path(path)
    if not matrix_path.exists():
        raise FileNotFoundError(matrix_path)

    suffix = matrix_path.suffix.lower()
    if suffix == ".npy":
        matrix = np.load(matrix_path)
    elif suffix in {".csv", ".txt"}:
        matrix = np.loadtxt(matrix_path, delimiter=",")
    else:
        raise ValueError(f"unsupported matrix file type: {suffix}")

    matrix = np.asarray(matrix, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("matrix must be square")
    if not np.isfinite(matrix).all():
        raise ValueError("matrix must contain only finite values (no NaN or infinity)")
    return matrix


def write_matrix_csv(path: str | Path, matrix: np.ndarray) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for row in np.asarray(matrix, dtype=float):
            writer.writerow([f"{value:.8g}" for value in row])


def clean_adjacency(
    matrix: np.ndarray,
    *,
    symmetrize: str = "max",
    remove_self_loops: bool = True,
    absolute_weights: bool = True,
    normalize: bool = True,
    threshold: float = 1e-12,
) -> np.ndarray:
    adjacency = np.asarray(matrix, dtype=float).copy()
    if adjacency.ndim != 2 or adjacency.shape[0] != adjacency.shape[1]:
        raise ValueError("matrix must be square")
    if not np.isfinite(adjacency).all():
        raise ValueError("matrix must contain only finite values (no NaN or infinity)")

    if absolute_weights:
        adjacency = np.abs(adjacency)

    if remove_self_loops:
        np.fill_diagonal(adjacency, 0.0)

    if symmetrize == "max":
        adjacency = np.maximum(adjacency, adjacency.T)
    elif symmetrize == "mean":
        adjacency = 0.5 * (adjacency + adjacency.T)
    elif symmetrize in {"none", None}:
        pass
    else:
        raise ValueError("symmetrize must be 'max', 'mean', or 'none'")

    adjacency[adjacency < threshold] = 0.0
    if normalize:
        max_weight = float(adjacency.max(initial=0.0))
        if max_weight > 0.0:
            adjacency = adjacency / max_weight
    return adjacency


def matrix_summary(matrix: np.ndarray) -> dict[str, float | int]:
    arr = np.asarray(matrix, dtype=float)
    nonzero = np.count_nonzero(arr)
    n = arr.shape[0]
    off_diag = arr.copy()
    np.fill_diagonal(off_diag, 0.0)
    return {
        "n": int(n),
        "nonzero": int(nonzero),
        "off_diagonal_nonzero": int(np.count_nonzero(off_diag)),
        "density": float(np.count_nonzero(off_diag) / max(n * (n - 1), 1)),
        "max_weight": float(arr.max(initial=0.0)),
        "min_weight": float(arr.min(initial=0.0)),
    }
