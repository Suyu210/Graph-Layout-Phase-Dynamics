from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MatrixTapestryConfig:
    width: int = 1400
    height: int = 1000
    left_padding: int = 92
    right_padding: int = 92
    top_padding: int = 142
    bottom_padding: int = 86
    weave_sample_count: int = 132
    background_color: str = "#171411"
    title_color: str = "#f4efe8"
    muted_text_color: str = "#c2b8aa"
    loom_thread_color: str = "#d7c3a5"
    loom_thread_opacity: float = 0.075
    community_region_opacity: float = 0.145
    community_hatch_opacity: float = 0.19
    yarn_opacity_min: float = 0.18
    yarn_opacity_max: float = 0.78
    bridge_opacity_scale: float = 0.56
    yarn_width_min: float = 0.58
    yarn_width_max: float = 4.20
    max_fibers_per_edge: int = 3
    fiber_offset_px: float = 2.10
    yarn_bend_scale: float = 0.22
    knot_radius_min: float = 6.2
    knot_radius_max: float = 17.5
    knot_halo_scale: float = 2.15
    community_size: int = 8
    animation_duration_seconds: float = 38.0
    animation_rise_fraction: float = 0.045
