from __future__ import annotations

import numpy as np


def diverse_initial_positions(node_count: int, *, spread: float = 0.018, seed: int = 41) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if node_count == 0:
        return np.zeros((0, 2), dtype=float)

    counts = _pattern_counts(node_count)
    chunks: list[np.ndarray] = []

    far_count = counts["far"]
    if far_count:
        angles = rng.uniform(0.0, 2.0 * np.pi, size=far_count)
        radii = rng.uniform(0.62, 1.10, size=far_count)
        chunks.append(np.column_stack([np.cos(angles) * radii, np.sin(angles) * radii]))

    tight_count = counts["tight"]
    if tight_count:
        tight_center = rng.uniform([-0.16, 0.02], [-0.04, 0.16])
        chunks.append(tight_center + rng.normal(0.0, max(spread * 1.15, 0.018), size=(tight_count, 2)))

    overlap_count = counts["overlap"]
    if overlap_count:
        split = overlap_count // 2
        overlap_scale = max(spread * 2.8, 0.052)
        first_center = np.array([0.10, -0.045]) + rng.normal(0.0, 0.012, size=2)
        second_center = np.array([0.16, -0.015]) + rng.normal(0.0, 0.012, size=2)
        chunks.append(first_center + rng.normal(0.0, overlap_scale, size=(split, 2)))
        chunks.append(second_center + rng.normal(0.0, overlap_scale, size=(overlap_count - split, 2)))

    broad_count = counts["broad"]
    if broad_count:
        chunks.append(rng.uniform(-0.52, 0.52, size=(broad_count, 2)))

    positions = np.vstack(chunks)
    permutation = rng.permutation(node_count)
    positions = positions[permutation]
    angle = rng.uniform(-np.pi, np.pi)
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    positions = positions @ rotation.T
    positions += rng.normal(0.0, max(spread * 0.35, 0.006), size=positions.shape)
    positions -= positions.mean(axis=0, keepdims=True)
    return positions


def _pattern_counts(node_count: int) -> dict[str, int]:
    far = min(node_count, max(1, int(round(node_count * 0.25))))
    remaining = node_count - far
    tight = min(remaining, max(1, int(round(node_count * 0.25)))) if remaining else 0
    remaining -= tight
    overlap = min(remaining, max(1, int(round(node_count * 0.38)))) if remaining else 0
    remaining -= overlap
    return {"far": far, "tight": tight, "overlap": overlap, "broad": remaining}


def initial_diversity_note() -> str:
    return (
        "- The 32 nodes are seeded from a shuffled pool of far random, compact, overlapping, and broad positions.\n"
        "- Initial position type is not tied to node index or community id, so no family is visually pre-separated.\n"
        "- Some nodes start far away, some begin in a tight knot, and some occupy two overlapping local clouds.\n"
        "- The opening frame is intentionally chaotic while remaining deterministic for fair comparison.\n"
    )
