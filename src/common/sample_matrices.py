from __future__ import annotations

import numpy as np


def community_32_matrix() -> np.ndarray:
    n = 32
    group_size = 8
    matrix = np.zeros((n, n), dtype=float)
    for group in range(4):
        start = group * group_size
        nodes = list(range(start, start + group_size))
        for offset, node in enumerate(nodes):
            nxt = nodes[(offset + 1) % group_size]
            skip = nodes[(offset + 2) % group_size]
            matrix[node, nxt] = matrix[nxt, node] = 3.0
            matrix[node, skip] = matrix[skip, node] = 1.5
        hub = start
        for node in nodes[1:]:
            matrix[hub, node] = matrix[node, hub] = max(matrix[hub, node], 2.2)

    bridges = [
        (0, 8, 1.2),
        (7, 15, 0.9),
        (8, 16, 1.2),
        (15, 23, 0.9),
        (16, 24, 1.2),
        (23, 31, 0.9),
        (24, 0, 1.0),
        (31, 7, 0.8),
        (3, 19, 0.65),
        (11, 27, 0.65),
    ]
    for i, j, weight in bridges:
        matrix[i, j] = matrix[j, i] = weight
    return matrix
