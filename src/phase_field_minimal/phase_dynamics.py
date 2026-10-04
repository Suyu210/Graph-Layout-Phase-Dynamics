from __future__ import annotations

import numpy as np

from common.graph_data import GraphData
from .config import PhaseFieldConfig

TAU = 2.0 * np.pi


def initialize_phases(graph: GraphData, config: PhaseFieldConfig) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(config.phase_seed)
    if graph.node_count:
        phase_bins = (np.arange(graph.node_count, dtype=float) + rng.random(graph.node_count)) * TAU / graph.node_count
        theta = phase_bins[rng.permutation(graph.node_count)]
    else:
        theta = np.zeros(0, dtype=float)
    weighted_degree = graph.weighted_degrees.astype(float)
    centered = weighted_degree - weighted_degree.mean()
    scale = weighted_degree.std() if weighted_degree.std() > 1e-9 else 1.0
    omega = config.frequency_scale * centered / scale
    return theta, omega


def phase_trace_for_layout_frames(
    graph: GraphData,
    layout_frames: list[np.ndarray],
    config: PhaseFieldConfig,
) -> tuple[list[np.ndarray], np.ndarray]:
    theta, omega = initialize_phases(graph, config)
    phase_targets = community_phase_targets(
        graph.node_count,
        config.community_size,
        config.community_phase_anchor_offset_degrees,
    )
    phases: list[np.ndarray] = [theta.copy()]
    transition_count = max(len(layout_frames) - 1, 0)
    hold_count = int(round(transition_count * min(max(config.phase_initial_hold_fraction, 0.0), 0.45)))
    active_count = max(transition_count - hold_count, 1)
    for frame_index in range(transition_count):
        if frame_index < hold_count:
            phases.append(theta.copy())
            continue
        ramp_progress = (frame_index - hold_count + 1) / active_count
        coupling_scale = float(ramp_progress ** max(config.phase_sync_ramp_power, 0.0))
        for _substep in range(config.phase_relaxation_steps_per_frame):
            theta = step_kuramoto(
                graph.adjacency,
                theta,
                omega,
                config,
                coupling_scale=coupling_scale,
                phase_targets=phase_targets,
            )
        phases.append(theta.copy())
    return phases, omega


def step_kuramoto(
    adjacency: np.ndarray,
    theta: np.ndarray,
    omega: np.ndarray,
    config: PhaseFieldConfig,
    *,
    coupling_scale: float = 1.0,
    phase_targets: np.ndarray | None = None,
) -> np.ndarray:
    phase_diff = theta[None, :] - theta[:, None]
    coupling = config.phase_coupling * coupling_scale * np.sum(adjacency * np.sin(phase_diff), axis=1)
    anchor = 0.0
    if phase_targets is not None and config.community_phase_anchor_strength > 0.0:
        anchor = (
            config.community_phase_anchor_strength
            * coupling_scale
            * np.sin(phase_targets - theta)
        )
    theta = theta + config.phase_dt * (omega + coupling + anchor)
    return np.mod(theta, TAU)


def phase_order_parameter(theta: np.ndarray) -> float:
    return float(abs(np.mean(np.exp(1j * theta))))


def community_phase_targets(node_count: int, community_size: int = 8, offset_degrees: float = 30.0) -> np.ndarray:
    if node_count <= 0:
        return np.zeros(0, dtype=float)
    size = max(int(community_size), 1)
    community_count = max(int(np.ceil(node_count / size)), 1)
    community_ids = np.arange(node_count, dtype=int) // size
    offset = np.deg2rad(float(offset_degrees))
    return np.mod(offset + TAU * community_ids / community_count, TAU)


def weighted_edge_coherence(graph: GraphData, theta: np.ndarray) -> float:
    total_weight = 0.0
    total = 0.0
    for edge in graph.edges:
        delta = float(theta[edge.source] - theta[edge.target])
        total += edge.weight * (0.5 + 0.5 * np.cos(delta))
        total_weight += edge.weight
    return float(total / max(total_weight, 1e-9))


def mean_community_order_parameter(theta: np.ndarray, community_size: int = 8) -> float:
    values = [phase_order_parameter(theta[block]) for block in _community_blocks(len(theta), community_size)]
    return float(np.mean(values)) if values else 0.0


def weighted_edge_coherence_by_scope(
    graph: GraphData, theta: np.ndarray, community_size: int = 8
) -> tuple[float, float]:
    internal_total = 0.0
    internal_weight = 0.0
    bridge_total = 0.0
    bridge_weight = 0.0
    for edge in graph.edges:
        delta = float(theta[edge.source] - theta[edge.target])
        coherence = edge.weight * (0.5 + 0.5 * np.cos(delta))
        if edge.source // max(community_size, 1) == edge.target // max(community_size, 1):
            internal_total += coherence
            internal_weight += edge.weight
        else:
            bridge_total += coherence
            bridge_weight += edge.weight
    internal = internal_total / max(internal_weight, 1e-9)
    bridge = bridge_total / max(bridge_weight, 1e-9)
    return float(internal), float(bridge)


def phase_metrics(graph: GraphData, phases: list[np.ndarray], community_size: int = 8) -> dict[str, float | int]:
    if not phases:
        return {"phase_frame_count": 0, "final_order_parameter": 0.0, "final_edge_coherence": 0.0}
    order_values = np.array([phase_order_parameter(theta) for theta in phases], dtype=float)
    community_values = np.array([mean_community_order_parameter(theta, community_size) for theta in phases], dtype=float)
    scoped = np.array([weighted_edge_coherence_by_scope(graph, theta, community_size) for theta in phases], dtype=float)
    internal_values = scoped[:, 0]
    bridge_values = scoped[:, 1]
    final = phases[-1]
    final_community_orders = [
        phase_order_parameter(final[block]) for block in _community_blocks(len(final), community_size)
    ]
    final_community_phases = [
        _circular_mean_phase(final[block]) for block in _community_blocks(len(final), community_size)
    ]
    final_community_hues = [phase * 360.0 / TAU for phase in final_community_phases]
    last_index = max(len(order_values) - 1, 0)

    def at_fraction(values: np.ndarray, fraction: float) -> float:
        return float(values[int(round(last_index * fraction))])

    return {
        "phase_frame_count": len(phases),
        "initial_order_parameter": float(order_values[0]),
        "order_parameter_at_20_pct": at_fraction(order_values, 0.2),
        "order_parameter_at_40_pct": at_fraction(order_values, 0.4),
        "order_parameter_at_60_pct": at_fraction(order_values, 0.6),
        "order_parameter_at_80_pct": at_fraction(order_values, 0.8),
        "final_order_parameter": float(order_values[-1]),
        "mean_order_parameter": float(order_values.mean()),
        "initial_mean_community_order": float(community_values[0]),
        "community_order_at_20_pct": at_fraction(community_values, 0.2),
        "community_order_at_40_pct": at_fraction(community_values, 0.4),
        "community_order_at_60_pct": at_fraction(community_values, 0.6),
        "community_order_at_80_pct": at_fraction(community_values, 0.8),
        "final_mean_community_order": float(community_values[-1]),
        "minimum_final_community_order": float(min(final_community_orders)) if final_community_orders else 0.0,
        "initial_internal_edge_coherence": float(internal_values[0]),
        "internal_edge_coherence_at_40_pct": at_fraction(internal_values, 0.4),
        "final_internal_edge_coherence": float(internal_values[-1]),
        "initial_bridge_edge_coherence": float(bridge_values[0]),
        "bridge_edge_coherence_at_40_pct": at_fraction(bridge_values, 0.4),
        "final_bridge_edge_coherence": float(bridge_values[-1]),
        "final_edge_coherence": weighted_edge_coherence(graph, final),
        "minimum_final_community_hue_separation_degrees": _minimum_circular_separation(final_community_hues),
        **{
            f"final_community_{index}_order": float(value)
            for index, value in enumerate(final_community_orders)
        },
        **{
            f"final_community_{index}_hue_degrees": float(value)
            for index, value in enumerate(final_community_hues)
        },
    }


def _community_blocks(node_count: int, community_size: int) -> list[np.ndarray]:
    size = max(int(community_size), 1)
    return [np.arange(start, min(start + size, node_count)) for start in range(0, node_count, size)]


def _circular_mean_phase(theta: np.ndarray) -> float:
    if len(theta) == 0:
        return 0.0
    return float(np.mod(np.angle(np.mean(np.exp(1j * theta))), TAU))


def _minimum_circular_separation(hues: list[float]) -> float:
    if len(hues) < 2:
        return 0.0
    minimum = 180.0
    for i, left in enumerate(hues):
        for right in hues[i + 1 :]:
            delta = abs(float(left) - float(right)) % 360.0
            minimum = min(minimum, delta, 360.0 - delta)
    return float(minimum)
