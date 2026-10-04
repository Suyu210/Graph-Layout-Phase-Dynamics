from __future__ import annotations

import wave
from pathlib import Path

import numpy as np


def synthesize_demo_audio(sample_rate: int = 8000, duration_seconds: float = 4.0) -> np.ndarray:
    if sample_rate <= 0:
        raise ValueError("sample_rate must be positive")
    if duration_seconds <= 0:
        raise ValueError("duration_seconds must be positive")

    count = int(round(sample_rate * duration_seconds))
    time = np.arange(count, dtype=float) / sample_rate
    duration = count / sample_rate

    chirp_freq = 180.0 + 420.0 * (time / max(duration, 1e-9)) ** 1.25
    chirp_phase = 2.0 * np.pi * np.cumsum(chirp_freq) / sample_rate
    chirp = 0.42 * np.sin(chirp_phase)

    section_freqs = np.select(
        [time < duration * 0.33, time < duration * 0.66],
        [330.0, 440.0],
        default=550.0,
    )
    harmonic = 0.25 * np.sin(2.0 * np.pi * section_freqs * time)
    overtone = 0.14 * np.sin(2.0 * np.pi * section_freqs * 1.5 * time + 0.4)

    pulses = np.zeros_like(time)
    for center, freq, width, gain in [
        (0.45, 760.0, 0.040, 0.34),
        (1.15, 920.0, 0.050, 0.30),
        (1.85, 680.0, 0.045, 0.32),
        (2.55, 1180.0, 0.055, 0.36),
        (3.25, 980.0, 0.050, 0.33),
    ]:
        envelope = np.exp(-0.5 * np.square((time - center) / width))
        pulses += gain * envelope * np.sin(2.0 * np.pi * freq * time)

    fade_len = max(int(0.05 * sample_rate), 1)
    fade = np.ones_like(time)
    fade[:fade_len] = np.linspace(0.0, 1.0, fade_len)
    fade[-fade_len:] = np.linspace(1.0, 0.0, fade_len)

    signal = (chirp + harmonic + overtone + pulses) * fade
    peak = float(np.max(np.abs(signal)))
    if peak > 1e-12:
        signal = 0.92 * signal / peak
    return signal.astype(float)


def write_wav_mono16(path: str | Path, signal: np.ndarray, sample_rate: int) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    samples = np.asarray(signal, dtype=float)
    samples = np.clip(samples, -1.0, 1.0)
    pcm = (samples * 32767.0).astype("<i2")
    with wave.open(str(target), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())


def read_wav_mono16(path: str | Path) -> tuple[np.ndarray, int]:
    source = Path(path)
    with wave.open(str(source), "rb") as wav:
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
        sample_rate = wav.getframerate()
        frames = wav.readframes(wav.getnframes())
    if sample_width != 2:
        raise ValueError("only 16-bit PCM WAV is supported")
    data = np.frombuffer(frames, dtype="<i2").astype(float) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data, int(sample_rate)
