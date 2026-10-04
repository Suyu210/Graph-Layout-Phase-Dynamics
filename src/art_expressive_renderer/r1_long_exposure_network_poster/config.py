from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LongExposurePosterConfig:
    width: int = 1400
    height: int = 1000
    left_padding: int = 92
    right_padding: int = 92
    top_padding: int = 142
    bottom_padding: int = 86
    exposure_sample_count: int = 132
    edge_sample_stride: int = 4
    background_color: str = "#12110f"
    title_color: str = "#f4efe5"
    muted_text_color: str = "#b9b0a3"
    trail_opacity_min: float = 0.030
    trail_opacity_max: float = 0.165
    edge_opacity_min: float = 0.014
    edge_opacity_max: float = 0.115
    trail_width_min: float = 0.70
    trail_width_max: float = 2.80
    edge_width_min: float = 0.32
    edge_width_max: float = 3.60
    final_edge_opacity: float = 0.38
    final_node_radius_min: float = 6.0
    final_node_radius_max: float = 17.0
    final_node_halo_scale: float = 2.4
    community_size: int = 8
    animation_duration_seconds: float = 36.0
    animation_exposure_rise_fraction: float = 0.035
