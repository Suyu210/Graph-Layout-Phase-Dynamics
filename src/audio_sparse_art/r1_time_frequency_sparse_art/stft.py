from __future__ import annotations

import numpy as np


def frame_signal(signal: np.ndarray, *, frame_size: int, hop_size: int) -> np.ndarray:
    samples = np.asarray(signal, dtype=float)
    if frame_size <= 0 or hop_size <= 0:
        raise ValueError("frame_size and hop_size must be positive")
    if samples.size == 0:
        samples = np.zeros(frame_size, dtype=float)
    if samples.size < frame_size:
        samples = np.pad(samples, (0, frame_size - samples.size))
    remainder = (samples.size - frame_size) % hop_size
    if remainder:
        samples = np.pad(samples, (0, hop_size - remainder))

    frame_count = 1 + (samples.size - frame_size) // hop_size
    frames = np.zeros((frame_count, frame_size), dtype=float)
    for index in range(frame_count):
        start = index * hop_size
        frames[index] = samples[start : start + frame_size]
    return frames


def stft_magnitude(
    signal: np.ndarray,
    *,
    sample_rate: int,
    frame_size: int = 512,
    hop_size: int = 128,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    frames = frame_signal(signal, frame_size=frame_size, hop_size=hop_size)
    window = np.hanning(frame_size)
    spectrum = np.fft.rfft(frames * window[None, :], axis=1)
    magnitude = np.abs(spectrum).T
    frequencies = np.fft.rfftfreq(frame_size, d=1.0 / sample_rate)
    times = (np.arange(frames.shape[0], dtype=float) * hop_size + frame_size * 0.5) / sample_rate
    return magnitude, frequencies, times


def select_frequency_band(
    magnitude: np.ndarray,
    frequencies: np.ndarray,
    *,
    min_frequency: float,
    max_frequency: float,
) -> tuple[np.ndarray, np.ndarray]:
    if min_frequency < 0 or max_frequency <= min_frequency:
        raise ValueError("invalid frequency band")
    freqs = np.asarray(frequencies, dtype=float)
    mask = (freqs >= min_frequency) & (freqs <= max_frequency)
    if not np.any(mask):
        raise ValueError("frequency band selects no bins")
    return np.asarray(magnitude, dtype=float)[mask], freqs[mask]


def log_normalize_spectrogram(magnitude: np.ndarray) -> np.ndarray:
    values = np.log1p(np.asarray(magnitude, dtype=float))
    max_value = float(values.max(initial=0.0))
    if max_value <= 1e-12:
        return np.zeros_like(values)
    return values / max_value
