from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class Edge:
    source: int
    target: int
    weight: float


@dataclass(frozen=True)
class GraphData:
    adjacency: np.ndarray
    edges: tuple[Edge, ...]
    degrees: np.ndarray
    weighted_degrees: np.ndarray
    components: tuple[tuple[int, ...], ...]

    @property
    def node_count(self) -> int:
        return int(self.adjacency.shape[0])

    @property
    def edge_count(self) -> int:
        return len(self.edges)

    @property
    def density(self) -> float:
        n = self.node_count
        if n < 2:
            return 0.0
        return (2.0 * self.edge_count) / (n * (n - 1))

    def edge_array(self) -> np.ndarray:
        if not self.edges:
            return np.zeros((0, 3), dtype=float)
        return np.array([(e.source, e.target, e.weight) for e in self.edges], dtype=float)


def connected_components_from_edges(node_count: int, edges: Iterable[Edge]) -> tuple[tuple[int, ...], ...]:
    neighbors: list[list[int]] = [[] for _ in range(node_count)]
    for edge in edges:
        neighbors[edge.source].append(edge.target)
        neighbors[edge.target].append(edge.source)

    seen = [False] * node_count
    components: list[tuple[int, ...]] = []
    for start in range(node_count):
        if seen[start]:
            continue
        stack = [start]
        seen[start] = True
        component: list[int] = []
        while stack:
            node = stack.pop()
            component.append(node)
            for nxt in neighbors[node]:
                if not seen[nxt]:
                    seen[nxt] = True
                    stack.append(nxt)
        components.append(tuple(sorted(component)))
    return tuple(components)


def build_graph(adjacency: np.ndarray) -> GraphData:
    matrix = np.asarray(adjacency, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("adjacency must be a square matrix")

    n = matrix.shape[0]
    edges: list[Edge] = []
    for i in range(n):
        for j in range(i + 1, n):
            weight = float(matrix[i, j])
            if weight > 0.0:
                edges.append(Edge(i, j, weight))

    degrees = np.zeros(n, dtype=int)
    weighted_degrees = matrix.sum(axis=1)
    for edge in edges:
        degrees[edge.source] += 1
        degrees[edge.target] += 1

    components = connected_components_from_edges(n, edges)
    return GraphData(
        adjacency=matrix,
        edges=tuple(edges),
        degrees=degrees,
        weighted_degrees=weighted_degrees,
        components=components,
    )
