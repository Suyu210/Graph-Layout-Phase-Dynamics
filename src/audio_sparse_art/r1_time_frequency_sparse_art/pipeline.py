from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from .audio_io import read_wav_mono16, synthesize_demo_audio, write_wav_mono16
from .render import (
    render_sparse_art_animation_svg,
    render_sparse_matrix_svg,
    render_spectrogram_svg,
    render_synced_audio_art_html,
)
from .sparsify import sparse_coo_rows, sparse_metrics, topk_sparse_matrix, write_coo_csv, write_matrix_csv
from .stft import log_normalize_spectrogram, select_frequency_band, stft_magnitude


@dataclass(frozen=True)
class AudioSparseArtConfig:
    sample_rate: int = 8000
    duration_seconds: float = 4.0
    frame_size: int = 512
    hop_size: int = 128
    min_frequency: float = 80.0
    max_frequency: float = 1800.0
    top_k_per_frame: int = 8
    relative_threshold: float = 0.18
    animation_frames: int = 96
    animation_duration_seconds: float = 18.0
    sync_animation_to_audio_duration: bool = False


def run_audio_sparse_art_pipeline(
    output_root: str | Path,
    *,
    name: str = "synthetic_motif",
    input_audio_path: str | Path | None = None,
    config: AudioSparseArtConfig | None = None,
) -> dict[str, str | int | float]:
    cfg = config or AudioSparseArtConfig()
    out = Path(output_root)
    audio_dir = out / "audio"
    data_dir = out / "data"
    figures_dir = out / "figures"
    animations_dir = out / "animations"
    reports_dir = out / "reports"
    for folder in [audio_dir, data_dir, figures_dir, animations_dir, reports_dir]:
        folder.mkdir(parents=True, exist_ok=True)

    if input_audio_path is None:
        audio = synthesize_demo_audio(sample_rate=cfg.sample_rate, duration_seconds=cfg.duration_seconds)
        wav_path = audio_dir / f"{name}.wav"
        write_wav_mono16(wav_path, audio, cfg.sample_rate)
        loaded_audio, loaded_rate = read_wav_mono16(wav_path)
        source_audio_path = wav_path
        source_mode = "synthetic"
    else:
        source_audio_path = Path(input_audio_path)
        loaded_audio, loaded_rate = read_wav_mono16(source_audio_path)
        wav_path = source_audio_path
        source_mode = "external_wav"

    magnitude, frequencies, times = stft_magnitude(
        loaded_audio,
        sample_rate=loaded_rate,
        frame_size=cfg.frame_size,
        hop_size=cfg.hop_size,
    )
    band_magnitude, band_frequencies = select_frequency_band(
        magnitude,
        frequencies,
        min_frequency=cfg.min_frequency,
        max_frequency=cfg.max_frequency,
    )
    dense = log_normalize_spectrogram(band_magnitude)
    sparse = topk_sparse_matrix(
        dense,
        top_k_per_frame=cfg.top_k_per_frame,
        relative_threshold=cfg.relative_threshold,
    )
    coo_rows = sparse_coo_rows(sparse, frequencies=band_frequencies, times=times)
    metrics = {
        "source_mode": source_mode,
        "sample_rate": loaded_rate,
        "audio_duration_seconds": len(loaded_audio) / max(loaded_rate, 1),
        "frame_size": cfg.frame_size,
        "hop_size": cfg.hop_size,
        "min_frequency": cfg.min_frequency,
        "max_frequency": cfg.max_frequency,
        "top_k_per_frame": cfg.top_k_per_frame,
        "relative_threshold": cfg.relative_threshold,
        **sparse_metrics(dense, sparse),
    }

    dense_path = data_dir / f"{name}_dense_spectrogram.csv"
    sparse_path = data_dir / f"{name}_sparse_matrix.csv"
    coo_path = data_dir / f"{name}_sparse_coo.csv"
    metrics_path = reports_dir / f"{name}_audio_sparse_art_metrics.json"
    report_path = reports_dir / f"{name}_audio_sparse_art_report.md"
    dense_svg_path = figures_dir / f"{name}_dense_spectrogram.svg"
    sparse_svg_path = figures_dir / f"{name}_sparse_matrix.svg"
    animation_path = animations_dir / f"{name}_sparse_art_evolution.svg"
    synced_html_path = animations_dir / f"{name}_sparse_art_synced_player.html"
    effective_animation_duration = (
        float(metrics["audio_duration_seconds"]) if cfg.sync_animation_to_audio_duration else cfg.animation_duration_seconds
    )

    write_matrix_csv(dense_path, dense)
    write_matrix_csv(sparse_path, sparse)
    write_coo_csv(coo_path, coo_rows)
    render_spectrogram_svg(dense_svg_path, dense, title=f"{name} dense time-frequency spectrogram")
    render_sparse_matrix_svg(sparse_svg_path, sparse, title=f"{name} sparse time-frequency matrix")
    render_sparse_art_animation_svg(
        animation_path,
        sparse,
        band_frequencies,
        times,
        title=f"{name} sparse audio art evolution",
        max_frames=cfg.animation_frames,
        duration_seconds=effective_animation_duration,
    )
    render_synced_audio_art_html(
        synced_html_path,
        svg_path=animation_path,
        audio_path=wav_path,
        title=f"{name} synced sparse audio art",
        animation_duration_seconds=effective_animation_duration,
    )
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(
        _report(
            name=name,
            config=cfg,
            metrics=metrics,
            artifacts={
                "audio_wav": str(wav_path),
                "source_audio_path": str(source_audio_path),
                "dense_spectrogram_csv": str(dense_path),
                "sparse_matrix_csv": str(sparse_path),
                "sparse_coo_csv": str(coo_path),
                "dense_spectrogram_svg": str(dense_svg_path),
                "sparse_matrix_svg": str(sparse_svg_path),
                "sparse_art_animation": str(animation_path),
                "synced_audio_player": str(synced_html_path),
                "metrics_json": str(metrics_path),
            },
        ),
        encoding="utf-8",
    )
    return {
        "name": name,
        "audio_wav": str(wav_path),
        "source_audio_path": str(source_audio_path),
        "dense_spectrogram_csv": str(dense_path),
        "sparse_matrix_csv": str(sparse_path),
        "sparse_coo_csv": str(coo_path),
        "dense_spectrogram_svg": str(dense_svg_path),
        "sparse_matrix_svg": str(sparse_svg_path),
        "sparse_art_animation": str(animation_path),
        "synced_audio_player": str(synced_html_path),
        "metrics": str(metrics_path),
        "report": str(report_path),
        "frequency_bins": int(sparse.shape[0]),
        "time_frames": int(sparse.shape[1]),
        "sparse_nonzero_entries": int(metrics["sparse_nonzero_entries"]),
    }


def _report(
    *,
    name: str,
    config: AudioSparseArtConfig,
    metrics: dict[str, str | float | int],
    artifacts: dict[str, str],
) -> str:
    config_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(config).items())
    metric_rows = "\n".join(f"| `{key}` | {value} |" for key, value in metrics.items())
    artifact_rows = "\n".join(f"| {key} | `{value}` |" for key, value in artifacts.items())
    return f"""# Audio Sparse Art Run Report: {name}

## Purpose

This E2E run maps a time-frequency audio signal into a sparse matrix and then maps the sparse matrix into dynamic radial SVG art.

## Pipeline

```text
audio waveform -> STFT magnitude -> log-normalized spectrogram -> Top-K sparse matrix -> sparse COO table -> SVG static figures and animation
```

## Configuration

| Parameter | Value |
| --- | ---: |
{config_rows}

## Metrics

| Metric | Value |
| --- | ---: |
{metric_rows}

## Artifacts

| Artifact | Path |
| --- | --- |
{artifact_rows}

## Interpretation

- Matrix rows are frequency bins.
- Matrix columns are time frames.
- Nonzero sparse entries are the dominant frequency events in each frame.
- In the dynamic artwork, frequency controls angle, time controls animation frame, and sparse magnitude controls radius, glow size, and opacity.
- Sparse-art position and color use the structured frequency/time/magnitude mapping, without event-level randomization.
"""
