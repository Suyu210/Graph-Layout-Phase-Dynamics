from __future__ import annotations

import csv
from pathlib import Path

import numpy as np


def topk_sparse_matrix(
    matrix: np.ndarray,
    *,
    top_k_per_frame: int = 8,
    relative_threshold: float = 0.18,
) -> np.ndarray:
    values = np.asarray(matrix, dtype=float)
    if values.ndim != 2:
        raise ValueError("matrix must be 2-D")
    if top_k_per_frame <= 0:
        raise ValueError("top_k_per_frame must be positive")
    sparse = np.zeros_like(values)
    for col in range(values.shape[1]):
        column = values[:, col]
        if not np.any(column > 0.0):
            continue
        threshold = float(column.max()) * relative_threshold
        candidates = np.where(column >= threshold)[0]
        if candidates.size == 0:
            continue
        order = candidates[np.argsort(column[candidates])[::-1]]
        selected = order[:top_k_per_frame]
        sparse[selected, col] = column[selected]
    return sparse


def sparse_coo_rows(
    sparse: np.ndarray,
    *,
    frequencies: np.ndarray,
    times: np.ndarray,
) -> list[dict[str, float | int]]:
    matrix = np.asarray(sparse, dtype=float)
    rows, cols = np.nonzero(matrix > 0.0)
    result: list[dict[str, float | int]] = []
    for row, col in zip(rows, cols, strict=True):
        result.append(
            {
                "frequency_bin": int(row),
                "time_frame": int(col),
                "frequency_hz": float(frequencies[row]),
                "time_seconds": float(times[col]),
                "value": float(matrix[row, col]),
            }
        )
    return result


def sparse_metrics(dense: np.ndarray, sparse: np.ndarray) -> dict[str, float | int]:
    dense_values = np.asarray(dense, dtype=float)
    sparse_values = np.asarray(sparse, dtype=float)
    total = int(sparse_values.size)
    nonzero = int(np.count_nonzero(sparse_values))
    dense_energy = float(np.sum(np.square(dense_values)))
    sparse_energy = float(np.sum(np.square(sparse_values)))
    return {
        "frequency_bins": int(sparse_values.shape[0]),
        "time_frames": int(sparse_values.shape[1]),
        "dense_entries": total,
        "sparse_nonzero_entries": nonzero,
        "sparsity": float(1.0 - nonzero / max(total, 1)),
        "density": float(nonzero / max(total, 1)),
        "compression_ratio_dense_to_sparse": float(total / max(nonzero, 1)),
        "retained_energy_fraction": float(sparse_energy / max(dense_energy, 1e-12)),
    }


def write_matrix_csv(path: str | Path, matrix: np.ndarray) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savetxt(target, np.asarray(matrix, dtype=float), delimiter=",", fmt="%.8g")


def write_coo_csv(path: str | Path, rows: list[dict[str, float | int]]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["frequency_bin", "time_frame", "frequency_hz", "time_seconds", "value"]
    with target.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
