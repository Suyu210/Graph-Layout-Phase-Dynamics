from __future__ import annotations

from dataclasses import dataclass

from ..config import LongExposurePosterConfig


@dataclass(frozen=True)
class AudioDrivenLongExposureConfig(LongExposurePosterConfig):
    audio_visual_mode: str = "scientific"
    exposure_sample_count: int = 144
    frame_size: int = 4096
    hop_size: int = 2048
    min_frequency_hz: float = 55.0
    max_frequency_hz: float = 2400.0
    low_band_max_hz: float = 250.0
    mid_band_max_hz: float = 900.0
    top_k_per_frame: int = 8
    relative_threshold: float = 0.18
    audio_overall_opacity_gain: float = 0.82
    audio_low_structural_gain: float = 0.42
    audio_mid_flow_gain: float = 0.36
    audio_high_shimmer_gain: float = 0.26
    audio_pulse_gain: float = 0.58
    pulse_draw_threshold: float = 0.34
    shimmer_draw_threshold: float = 0.42
    shimmer_sample_stride: int = 3
    pulse_sample_stride: int = 2
    energy_ribbon_height: int = 54
    show_energy_ribbon: bool = True
    show_pulse_halos_in_poster: bool = True
    transient_pulse_halos: bool = False
    pulse_halo_radius_scale: float = 1.0
    pulse_halo_opacity_scale: float = 1.0
    pulse_halo_stroke_width: float = 2.2
    audio_contrast_power: float = 1.0
    audio_contrast_floor: float = 0.0
    pulse_contrast_power: float = 1.0
    live_layer_enabled: bool = False
    live_edge_flash_gain: float = 0.0
    live_halo_gain: float = 0.0
    live_halo_radius_scale: float = 1.0
    live_halo_opacity_scale: float = 1.0
    live_halo_stroke_width: float = 3.0
    live_halo_soft_fill: bool = False
    live_layer_sample_stride: int = 1
    live_breath_gain: float = 0.0
    continuous_node_breath_gain: float = 0.0
    coherence_glow_enabled: bool = False
    coherence_glow_opacity_min: float = 0.0
    coherence_glow_opacity_max: float = 0.0
    coherence_glow_radius_scale: float = 1.0
    coherence_trail_count: int = 0
    coherence_trail_step: int = 3
    audio_none_end_state: bool = False
    audio_none_fade_fraction: float = 0.035
    live_flash_window_fraction: float = 0.020


def expressive_live_audio_config(**overrides: object) -> AudioDrivenLongExposureConfig:
    values: dict[str, object] = {
        "audio_visual_mode": "expressive_live",
        "exposure_sample_count": 168,
        "audio_overall_opacity_gain": 2.05,
        "audio_low_structural_gain": 1.35,
        "audio_mid_flow_gain": 1.15,
        "audio_high_shimmer_gain": 1.10,
        "audio_pulse_gain": 2.30,
        "pulse_draw_threshold": 0.10,
        "shimmer_draw_threshold": 0.14,
        "shimmer_sample_stride": 1,
        "pulse_sample_stride": 1,
        "audio_contrast_power": 1.65,
        "audio_contrast_floor": 0.08,
        "pulse_contrast_power": 0.78,
        "live_layer_enabled": True,
        "live_edge_flash_gain": 1.25,
        "live_halo_gain": 1.75,
        "live_breath_gain": 0.095,
        "audio_none_end_state": True,
        "audio_none_fade_fraction": 0.045,
        "live_flash_window_fraction": 0.018,
        "animation_exposure_rise_fraction": 0.028,
    }
    values.update(overrides)
    return AudioDrivenLongExposureConfig(**values)


def peak_aware_audio_config(**overrides: object) -> AudioDrivenLongExposureConfig:
    """A second expressive variant tuned for short, locally prominent musical onsets."""
    values: dict[str, object] = {
        "audio_visual_mode": "peak_aware",
        "exposure_sample_count": 240,
        "max_frequency_hz": 5600.0,
        "audio_overall_opacity_gain": 2.45,
        "audio_low_structural_gain": 1.65,
        "audio_mid_flow_gain": 1.35,
        "audio_high_shimmer_gain": 1.80,
        "audio_pulse_gain": 3.30,
        "pulse_draw_threshold": 0.52,
        "shimmer_draw_threshold": 0.26,
        "shimmer_sample_stride": 1,
        "pulse_sample_stride": 1,
        "audio_contrast_power": 1.80,
        "audio_contrast_floor": 0.12,
        "pulse_contrast_power": 1.70,
        "live_layer_enabled": True,
        "live_edge_flash_gain": 3.00,
        "live_halo_gain": 3.60,
        "live_breath_gain": 0.16,
        "audio_none_end_state": True,
        "audio_none_fade_fraction": 0.045,
        "live_flash_window_fraction": 0.0027,
        "animation_exposure_rise_fraction": 0.016,
    }
    values.update(overrides)
    return AudioDrivenLongExposureConfig(**values)


def peak_aware_soft_pulse_audio_config(**overrides: object) -> AudioDrivenLongExposureConfig:
    """Peak-aware rendering with transient soft pulses and no energy ribbon."""
    values: dict[str, object] = {
        **peak_aware_audio_config().__dict__,
        "audio_visual_mode": "peak_aware_soft_pulse",
        "show_energy_ribbon": False,
        "show_pulse_halos_in_poster": False,
        "transient_pulse_halos": True,
        "pulse_halo_radius_scale": 0.46,
        "pulse_halo_opacity_scale": 0.20,
        "pulse_halo_stroke_width": 0.55,
        "live_halo_gain": 1.65,
        "live_halo_radius_scale": 0.46,
        "live_halo_opacity_scale": 0.50,
        "live_halo_stroke_width": 0.0,
        "live_halo_soft_fill": True,
        "live_flash_window_fraction": 0.0045,
    }
    values.update(overrides)
    return AudioDrivenLongExposureConfig(**values)


def peak_aware_soft_pulse_lite_audio_config(**overrides: object) -> AudioDrivenLongExposureConfig:
    """A compact soft-pulse export that retains node breathing while reducing SVG element count."""
    values: dict[str, object] = {
        **peak_aware_soft_pulse_audio_config().__dict__,
        "audio_visual_mode": "peak_aware_soft_pulse_lite",
        "exposure_sample_count": 120,
        "edge_sample_stride": 6,
        "shimmer_sample_stride": 3,
        "pulse_sample_stride": 2,
        "live_edge_flash_gain": 0.0,
        "live_breath_gain": 0.05,
        "live_layer_sample_stride": 1,
    }
    values.update(overrides)
    return AudioDrivenLongExposureConfig(**values)


def peak_aware_coherence_breath_audio_config(**overrides: object) -> AudioDrivenLongExposureConfig:
    """Compact peak-aware export with phase-coherence glow and restrained long-exposure node tails."""
    values: dict[str, object] = {
        **peak_aware_soft_pulse_lite_audio_config().__dict__,
        "audio_visual_mode": "peak_aware_coherence_breath",
        "live_halo_gain": 1.38,
        "live_halo_radius_scale": 0.41,
        "live_halo_opacity_scale": 0.46,
        "continuous_node_breath_gain": 0.78,
        "coherence_glow_enabled": True,
        "coherence_glow_opacity_min": 0.010,
        "coherence_glow_opacity_max": 0.042,
        "coherence_glow_radius_scale": 1.28,
        "coherence_trail_count": 3,
        "coherence_trail_step": 3,
    }
    values.update(overrides)
    return AudioDrivenLongExposureConfig(**values)
