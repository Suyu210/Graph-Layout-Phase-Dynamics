"""Numerical consistency checks, not a proof of global convergence."""
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from common.graph_data import build_graph
from common.matrix_io import clean_adjacency
from common.sample_matrices import community_32_matrix
from phase_field_minimal.config import PhaseFieldConfig
from phase_field_minimal.layout import phase_force_layout_trace
from phase_field_minimal.phase_dynamics import community_phase_targets

ROOT = Path(__file__).resolve().parents[1]


def energy_and_force(graph, x, cfg):
    """Ideal potential applies only outside the solver's distance floor."""
    f = -cfg.gravity * x.copy()
    energy = cfg.gravity * np.sum(x * x) / 2
    for i in range(graph.node_count):
        for j in range(i + 1, graph.node_count):
            delta = x[i] - x[j]
            d = np.linalg.norm(delta)
            if d <= 1e-6:
                raise ValueError("Diagnostic requires pairwise distances above 1e-6.")
            q = 1 + 0.08 * (graph.degrees[i] + graph.degrees[j])
            energy -= cfg.repulsion * q * cfg.ideal_length**2 * np.log(d)
            repulsion = cfg.repulsion * q * cfg.ideal_length**2 * delta / d**2
            f[i] += repulsion
            f[j] -= repulsion
    for edge in graph.edges:
        i, j, w = edge.source, edge.target, edge.weight
        delta = x[i] - x[j]
        d = np.linalg.norm(delta)
        energy += cfg.attraction * w * d**3 / (3 * cfg.ideal_length)
        attraction = cfg.attraction * w * d * delta / cfg.ideal_length
        f[i] -= attraction
        f[j] += attraction
    return float(energy), f


def main():
    cfg = PhaseFieldConfig()
    graph = build_graph(clean_adjacency(community_32_matrix()))
    folder = ROOT / "outputs/phase_field_minimal/data"
    x = np.loadtxt(folder / "community_32_diverse_phase_field_coordinates.csv", delimiter=",", skiprows=1)[:, 1:]
    phases = np.loadtxt(folder / "community_32_diverse_phase_field_phases.csv", delimiter=",", skiprows=1)
    theta, omega = phases[:, 1], phases[:, 2]
    energy, force = energy_and_force(graph, x, cfg)
    gradient = np.zeros_like(x)
    h = 1e-5
    for i in range(len(x)):
        for j in range(2):
            dx = np.zeros_like(x)
            dx[i, j] = h
            gradient[i, j] = (energy_and_force(graph, x + dx, cfg)[0] -
                              energy_and_force(graph, x - dx, cfg)[0]) / (2 * h)
    probe = np.random.default_rng(300).normal(size=x.shape)
    jittered = probe + np.random.default_rng(cfg.layout_seed).normal(0, 1e-4, size=x.shape)
    updated, _, _ = phase_force_layout_trace(
        graph, initial_positions=probe,
        config=replace(cfg, iterations=1, initial_temperature=1e6))
    _, probe_force = energy_and_force(graph, jittered, cfg)
    solver_error = float(np.max(np.abs(updated - jittered - probe_force)))
    targets = community_phase_targets(len(theta), cfg.community_size, cfg.community_phase_anchor_offset_degrees)
    velocity = omega + cfg.phase_coupling * np.sum(
        graph.adjacency * np.sin(theta[None, :] - theta[:, None]), axis=1
    ) + cfg.community_phase_anchor_strength * np.sin(targets - theta)
    laplacian = np.diag(graph.weighted_degrees) - graph.adjacency
    z = np.exp(1j * theta)
    pair_potential = sum(cfg.phase_coupling * e.weight * (1 - np.cos(theta[e.source] - theta[e.target]))
                         for e in graph.edges)
    spectral_potential = cfg.phase_coupling / 2 * np.real(z.conj() @ laplacian @ z)
    result = {
        "coordinate_precision": "8 decimal places from exported CSV",
        "force_energy": energy,
        "gradient_max_abs_error": float(np.max(np.abs(gradient + force))),
        "one_step_solver_force_max_abs_error": solver_error,
        "mean_force_norm": float(np.linalg.norm(force, axis=1).mean()),
        "max_force_norm": float(np.linalg.norm(force, axis=1).max()),
        "last_update_temperature": cfg.initial_temperature * cfg.cooling ** (cfg.iterations - 1),
        "phase_mean_abs_velocity": float(np.abs(velocity).mean()),
        "phase_max_abs_velocity": float(np.abs(velocity).max()),
        "phase_potential_laplacian_error": float(abs(pair_potential - spectral_potential)),
        "laplacian_second_eigenvalue": float(np.linalg.eigvalsh(laplacian)[1]),
        "scope": "One deterministic graph; no global-optimality or phase-stationarity certificate.",
    }
    assert result["gradient_max_abs_error"] < 1e-7
    assert solver_error < 1e-12
    assert result["phase_potential_laplacian_error"] < 1e-12
    out = ROOT / "outputs/reproduction"
    out.mkdir(parents=True, exist_ok=True)
    (out / "dynamics_checks.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
