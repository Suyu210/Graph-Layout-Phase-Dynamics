from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PhaseFieldConfig:
    iterations: int = 3200
    min_iterations: int = 3200
    convergence_tol: float = 0.0
    ideal_length: float = 0.48
    attraction: float = 0.018
    repulsion: float = 0.026
    gravity: float = 0.004
    cooling: float = 0.9994
    initial_temperature: float = 0.010
    layout_seed: int = 17
    phase_seed: int = 413
    phase_dt: float = 0.045
    phase_coupling: float = 0.13
    frequency_scale: float = 0.03
    phase_relaxation_steps_per_frame: int = 3
    phase_initial_hold_fraction: float = 0.10
    phase_sync_ramp_power: float = 1.35
    community_phase_anchor_strength: float = 0.25
    community_phase_anchor_offset_degrees: float = 30.0
    community_size: int = 8
