from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from audio_sparse_art.r1_time_frequency_sparse_art.audio_io import read_wav_mono16
from audio_sparse_art.r1_time_frequency_sparse_art.sparsify import sparse_metrics, topk_sparse_matrix
from audio_sparse_art.r1_time_frequency_sparse_art.stft import (
    log_normalize_spectrogram,
    select_frequency_band,
    stft_magnitude,
)
from .config import AudioDrivenLongExposureConfig


@dataclass(frozen=True)
class AudioEnvelope:
    audio_path: str
    sample_rate: int
    sample_count: int
    duration_seconds: float
    times: np.ndarray
    frequencies: np.ndarray
    overall_energy: np.ndarray
    low_energy: np.ndarray
    mid_energy: np.ndarray
    high_energy: np.ndarray
    pulse: np.ndarray
    onset_peak: np.ndarray
    sparse_density: float
    sparse_nonzero_entries: int
    retained_energy_fraction: float
    frequency_bins: int
    time_frames: int


@dataclass(frozen=True)
class ResampledAudioEnvelope:
    times: np.ndarray
    overall_energy: np.ndarray
    low_energy: np.ndarray
    mid_energy: np.ndarray
    high_energy: np.ndarray
    pulse: np.ndarray
    onset_peak: np.ndarray


def extract_audio_envelope(
    audio_path: str | Path,
    config: AudioDrivenLongExposureConfig | None = None,
) -> AudioEnvelope:
    cfg = config or AudioDrivenLongExposureConfig()
    source = Path(audio_path)
    signal, sample_rate = read_wav_mono16(source)
    duration = float(signal.size / max(sample_rate, 1))
    magnitude, frequencies, times = stft_magnitude(
        signal,
        sample_rate=sample_rate,
        frame_size=cfg.frame_size,
        hop_size=cfg.hop_size,
    )
    band, band_frequencies = select_frequency_band(
        magnitude,
        frequencies,
        min_frequency=cfg.min_frequency_hz,
        max_frequency=cfg.max_frequency_hz,
    )
    dense = log_normalize_spectrogram(band)
    sparse = topk_sparse_matrix(
        dense,
        top_k_per_frame=cfg.top_k_per_frame,
        relative_threshold=cfg.relative_threshold,
    )
    metrics = sparse_metrics(dense, sparse)

    overall = _normalized_energy(dense)
    low = _normalized_band_energy(
        dense,
        band_frequencies,
        min_hz=cfg.min_frequency_hz,
        max_hz=cfg.low_band_max_hz,
    )
    mid = _normalized_band_energy(
        dense,
        band_frequencies,
        min_hz=cfg.low_band_max_hz,
        max_hz=cfg.mid_band_max_hz,
    )
    high = _normalized_band_energy(
        dense,
        band_frequencies,
        min_hz=cfg.mid_band_max_hz,
        max_hz=cfg.max_frequency_hz,
    )
    pulse = _pulse_from_energy(overall)
    onset_peak = _local_peak_gate(pulse)

    return AudioEnvelope(
        audio_path=str(source),
        sample_rate=int(sample_rate),
        sample_count=int(signal.size),
        duration_seconds=duration,
        times=np.asarray(times, dtype=float),
        frequencies=np.asarray(band_frequencies, dtype=float),
        overall_energy=overall,
        low_energy=low,
        mid_energy=mid,
        high_energy=high,
        pulse=pulse,
        onset_peak=onset_peak,
        sparse_density=float(metrics["density"]),
        sparse_nonzero_entries=int(metrics["sparse_nonzero_entries"]),
        retained_energy_fraction=float(metrics["retained_energy_fraction"]),
        frequency_bins=int(metrics["frequency_bins"]),
        time_frames=int(metrics["time_frames"]),
    )


def resample_audio_envelope(envelope: AudioEnvelope, target_count: int) -> ResampledAudioEnvelope:
    if target_count <= 0:
        raise ValueError("target_count must be positive")
    target_times = np.linspace(0.0, max(float(envelope.duration_seconds), 1e-9), target_count)
    return ResampledAudioEnvelope(
        times=target_times,
        overall_energy=_interpolate(envelope.times, envelope.overall_energy, target_times),
        low_energy=_interpolate(envelope.times, envelope.low_energy, target_times),
        mid_energy=_interpolate(envelope.times, envelope.mid_energy, target_times),
        high_energy=_interpolate(envelope.times, envelope.high_energy, target_times),
        pulse=_interpolate(envelope.times, envelope.pulse, target_times),
        onset_peak=_resample_peak_curve(envelope.times, envelope.onset_peak, target_times),
    )


def audio_envelope_summary(envelope: AudioEnvelope) -> dict[str, float | int | str]:
    return {
        "audio_path": envelope.audio_path,
        "sample_rate": envelope.sample_rate,
        "sample_count": envelope.sample_count,
        "duration_seconds": envelope.duration_seconds,
        "frequency_bins": envelope.frequency_bins,
        "time_frames": envelope.time_frames,
        "sparse_density": envelope.sparse_density,
        "sparse_nonzero_entries": envelope.sparse_nonzero_entries,
        "retained_energy_fraction": envelope.retained_energy_fraction,
        "overall_energy_mean": float(np.mean(envelope.overall_energy)),
        "low_energy_mean": float(np.mean(envelope.low_energy)),
        "mid_energy_mean": float(np.mean(envelope.mid_energy)),
        "high_energy_mean": float(np.mean(envelope.high_energy)),
        "pulse_mean": float(np.mean(envelope.pulse)),
        "pulse_peak": float(np.max(envelope.pulse, initial=0.0)),
        "onset_peak_mean": float(np.mean(envelope.onset_peak)),
        "onset_peak_count": int(np.count_nonzero(envelope.onset_peak >= 0.5)),
    }


def audio_feature_rows(envelope: AudioEnvelope, *, max_rows: int = 720) -> list[dict[str, float]]:
    count = min(max(int(max_rows), 1), envelope.times.size)
    sampled = resample_audio_envelope(envelope, count)
    rows: list[dict[str, float]] = []
    for index in range(count):
        rows.append(
            {
                "time_seconds": float(sampled.times[index]),
                "overall_energy": float(sampled.overall_energy[index]),
                "low_energy": float(sampled.low_energy[index]),
                "mid_energy": float(sampled.mid_energy[index]),
                "high_energy": float(sampled.high_energy[index]),
                "pulse": float(sampled.pulse[index]),
                "onset_peak": float(sampled.onset_peak[index]),
            }
        )
    return rows


def _normalized_energy(matrix: np.ndarray) -> np.ndarray:
    if matrix.size == 0:
        return np.zeros(1, dtype=float)
    energy = np.sqrt(np.mean(np.square(np.asarray(matrix, dtype=float)), axis=0))
    return _normalize_curve(energy)


def _normalized_band_energy(matrix: np.ndarray, frequencies: np.ndarray, *, min_hz: float, max_hz: float) -> np.ndarray:
    freqs = np.asarray(frequencies, dtype=float)
    mask = (freqs >= min_hz) & (freqs < max_hz)
    if not np.any(mask):
        return np.zeros(matrix.shape[1], dtype=float)
    return _normalized_energy(np.asarray(matrix, dtype=float)[mask])


def _pulse_from_energy(energy: np.ndarray) -> np.ndarray:
    values = np.asarray(energy, dtype=float)
    if values.size <= 1:
        return np.zeros_like(values)
    window = max(3, min(21, values.size // 18 if values.size >= 54 else 3))
    if window % 2 == 0:
        window += 1
    kernel = np.ones(window, dtype=float) / window
    baseline = np.convolve(values, kernel, mode="same")
    onset = np.maximum(values - baseline, 0.0)
    onset += 0.50 * np.maximum(np.diff(values, prepend=values[0]), 0.0)
    return _normalize_curve(onset)


def _local_peak_gate(values: np.ndarray) -> np.ndarray:
    """Keep only the strongest local onset maxima so a sustained phrase cannot read as a beat."""
    curve = np.asarray(values, dtype=float)
    if curve.size <= 2:
        return np.zeros_like(curve)
    active = curve[curve > 0.0]
    if active.size == 0:
        return np.zeros_like(curve)
    floor = float(np.percentile(active, 80))
    candidates = [
        index
        for index in range(1, curve.size - 1)
        if curve[index] >= floor and curve[index] > curve[index - 1] and curve[index] >= curve[index + 1]
    ]
    # Suppress adjacent peaks using a frame-count heuristic, then retain
    # the strongest 12%. This is not a fixed-duration refractory interval.
    refractory_frames = max(3, int(round(curve.size / 650)))
    spaced: list[int] = []
    for index in sorted(candidates, key=lambda item: float(curve[item]), reverse=True):
        if all(abs(index - chosen) >= refractory_frames for chosen in spaced):
            spaced.append(index)
    keep_count = max(1, int(round(len(spaced) * 0.12))) if spaced else 0
    selected = sorted(spaced[:keep_count])
    gated = np.zeros_like(curve)
    if selected:
        gated[selected] = curve[selected]
    return _normalize_curve(gated)


def _normalize_curve(values: np.ndarray) -> np.ndarray:
    curve = np.asarray(values, dtype=float)
    if curve.size == 0:
        return np.zeros(1, dtype=float)
    curve = np.where(np.isfinite(curve), curve, 0.0)
    curve = np.maximum(curve, 0.0)
    lo = float(np.percentile(curve, 5))
    hi = float(np.percentile(curve, 97))
    if hi <= lo + 1e-12:
        maximum = float(np.max(curve, initial=0.0))
        if maximum <= 1e-12:
            return np.zeros_like(curve)
        return np.clip(curve / maximum, 0.0, 1.0)
    return np.clip((curve - lo) / (hi - lo), 0.0, 1.0)


def _interpolate(source_times: np.ndarray, source_values: np.ndarray, target_times: np.ndarray) -> np.ndarray:
    times = np.asarray(source_times, dtype=float)
    values = np.asarray(source_values, dtype=float)
    targets = np.asarray(target_times, dtype=float)
    if values.size == 0:
        return np.zeros_like(targets)
    if times.size != values.size:
        times = np.linspace(0.0, float(targets[-1]) if targets.size else 1.0, values.size)
    if times.size == 1:
        return np.full_like(targets, float(values[0]))
    order = np.argsort(times)
    sorted_times = times[order]
    sorted_values = values[order]
    return np.clip(
        np.interp(targets, sorted_times, sorted_values, left=sorted_values[0], right=sorted_values[-1]),
        0.0,
        1.0,
    )


def _resample_peak_curve(source_times: np.ndarray, source_values: np.ndarray, target_times: np.ndarray) -> np.ndarray:
    """Max-pool short events into each visual interval instead of averaging them away."""
    times = np.asarray(source_times, dtype=float)
    values = np.asarray(source_values, dtype=float)
    targets = np.asarray(target_times, dtype=float)
    if targets.size == 0 or values.size == 0:
        return np.zeros_like(targets)
    if targets.size == 1:
        return np.full_like(targets, float(np.max(values, initial=0.0)))
    edges = np.empty(targets.size + 1, dtype=float)
    edges[1:-1] = 0.5 * (targets[:-1] + targets[1:])
    edges[0] = targets[0]
    edges[-1] = targets[-1]
    pooled = np.zeros_like(targets)
    for index in range(targets.size):
        mask = (times >= edges[index]) & (times <= edges[index + 1] if index == targets.size - 1 else times < edges[index + 1])
        if np.any(mask):
            pooled[index] = float(np.max(values[mask]))
    return np.clip(pooled, 0.0, 1.0)
