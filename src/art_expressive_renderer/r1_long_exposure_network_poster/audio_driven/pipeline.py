from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from common.graph_data import build_graph
from common.initial_positions import diverse_initial_positions, initial_diversity_note
from common.matrix_io import clean_adjacency, load_matrix
from common.metrics import metrics_to_markdown
from phase_field_minimal.config import PhaseFieldConfig
from phase_field_minimal.layout import phase_force_layout_trace
from phase_field_minimal.phase_dynamics import phase_metrics, phase_trace_for_layout_frames
from phase_field_minimal.render import render_phase_graph_svg
from ..pipeline import _resample_frames_by_motion
from .audio_features import audio_envelope_summary, audio_feature_rows, extract_audio_envelope
from .config import AudioDrivenLongExposureConfig
from .renderer import (
    render_audio_driven_long_exposure_animation_svg,
    render_audio_driven_long_exposure_poster_svg,
    write_audio_synced_player_html,
)


def run_audio_driven_long_exposure_pipeline(
    matrix_path: str | Path,
    audio_path: str | Path,
    output_root: str | Path,
    *,
    name: str = "community_32_audio",
    poster_config: AudioDrivenLongExposureConfig | None = None,
    phase_config: PhaseFieldConfig | None = None,
    capture_every: int = 24,
    max_frames: int = 240,
    audio_source_mode: str = "absolute",
) -> dict[str, str | int | float]:
    poster_cfg = poster_config or AudioDrivenLongExposureConfig()
    phase_cfg = phase_config or PhaseFieldConfig()
    source = Path(matrix_path)
    audio_source = Path(audio_path)
    if not audio_source.exists():
        raise FileNotFoundError(f"audio file not found: {audio_source}")

    out = Path(output_root)
    figures = out / "figures"
    posters = out / "posters"
    animations = out / "animations"
    reports = out / "reports"
    data = out / "data"
    for folder in [figures, posters, animations, reports, data]:
        folder.mkdir(parents=True, exist_ok=True)

    graph = build_graph(clean_adjacency(load_matrix(source)))
    initial = diverse_initial_positions(graph.node_count, spread=0.018, seed=41)
    final_positions, layout_history, layout_frames = phase_force_layout_trace(
        graph,
        initial_positions=initial,
        config=phase_cfg,
        capture_every=capture_every,
        max_frames=max_frames,
    )
    layout_frames = _resample_frames_by_motion(layout_frames, max_frames)
    phase_frames, omega = phase_trace_for_layout_frames(graph, layout_frames, phase_cfg)
    audio_envelope = extract_audio_envelope(audio_source, poster_cfg)
    variant_part = _variant_file_part(poster_cfg.audio_visual_mode)

    baseline_path = figures / f"{name}{variant_part}_scientific_baseline.svg"
    poster_path = posters / f"{name}_audio_driven{variant_part}_long_exposure_poster.svg"
    animation_path = animations / f"{name}_audio_driven{variant_part}_long_exposure_animation.svg"
    player_path = animations / f"{name}_audio_driven{variant_part}_long_exposure_player.html"
    feature_csv_path = data / f"{name}_audio_driven{variant_part}_features.csv"
    metadata_path = reports / f"{name}_audio_driven{variant_part}_metadata.json"
    report_path = reports / f"{name}_audio_driven{variant_part}_report.md"
    comparison_path = reports / f"{name}_audio_driven{variant_part}_comparison.html"
    index_path = out / f"art_long_exposure_audio_driven{variant_part}_e2e_index.json"

    render_phase_graph_svg(
        baseline_path,
        graph,
        final_positions,
        phase_frames[-1],
        title=f"{name} scientific phase baseline",
        community_size=phase_cfg.community_size,
    )
    poster_metrics = render_audio_driven_long_exposure_poster_svg(
        poster_path,
        graph,
        layout_frames,
        phase_frames,
        audio_envelope,
        title=f"{name} audio-driven long exposure poster",
        subtitle=f"{poster_cfg.audio_visual_mode}: same graph object; music controls exposure, pulse and shimmer",
        config=poster_cfg,
    )
    animation_metrics = render_audio_driven_long_exposure_animation_svg(
        animation_path,
        graph,
        layout_frames,
        phase_frames,
        audio_envelope,
        title=f"{name} audio-driven {poster_cfg.audio_visual_mode} build",
        subtitle="audio.currentTime drives SVG time; graph geometry remains matrix-derived",
        config=poster_cfg,
    )
    write_audio_synced_player_html(
        player_path,
        animation_path,
        audio_source,
        title=f"{name} audio-synced long exposure player",
        audio_duration_seconds=audio_envelope.duration_seconds,
        mode=poster_cfg.audio_visual_mode,
        audio_none_end_state=poster_cfg.audio_none_end_state,
        audio_source_mode=audio_source_mode,
    )
    _write_feature_csv(feature_csv_path, audio_feature_rows(audio_envelope))

    dynamics_metrics = phase_metrics(graph, phase_frames, phase_cfg.community_size)
    audio_summary = audio_envelope_summary(audio_envelope)
    artifacts = {
        "scientific_baseline": str(baseline_path),
        "audio_driven_poster": str(poster_path),
        "audio_driven_animation": str(animation_path),
        "audio_synced_player": str(player_path),
        "audio_features_csv": str(feature_csv_path),
        "metadata": str(metadata_path),
        "report": str(report_path),
        "comparison_html": str(comparison_path),
        "index": str(index_path),
    }
    metadata = {
        "name": name,
        "source_matrix": str(source),
        "audio_path": str(audio_source),
        "audio_visual_mode": poster_cfg.audio_visual_mode,
        "base_object": "G_dynamic = {V, E, W, X(t), Theta(t), C(t)}",
        "audio_role": "Audio(t) modulates exposure, pulse, shimmer and rhythm; it does not create graph nodes or edges.",
        "audio_end_state": "Audio=None base graph state" if poster_cfg.audio_none_end_state else "full cumulative exposure state",
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "density": graph.density,
        "layout_frame_count": len(layout_frames),
        "phase_frame_count": len(phase_frames),
        "layout_iterations": len(layout_history),
        "initial_condition": {
            "mode": "diverse_initial_positions",
            "spread": 0.018,
            "seed": 41,
        },
        "poster_config": asdict(poster_cfg),
        "phase_config": asdict(phase_cfg),
        "audio_summary": audio_summary,
        "poster_metrics": poster_metrics,
        "animation_metrics": animation_metrics,
        "phase_metrics": dynamics_metrics,
        "visual_mappings": {
            "geometry": "X(t) from matrix-derived phase-dynamics layout",
            "color": "theta_i(t) and phase coherence",
            "thickness": "A_ij matrix weight",
            "overall_energy": "global exposure brightness",
            "low_energy": "structural tension and bridge/strong-edge breathing",
            "mid_energy": "main trail and edge-flow brightness",
            "high_energy": "fine shimmer tied to existing graph nodes",
            "pulse": "node halos and short exposure blooms",
            "sync": "audio.currentTime controls SVG current time in the HTML player",
            "expressive_live_layer": "transient audio flashes are active during music playback and fade out to Audio=None at the end",
        },
        "artifacts": artifacts,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(
        _run_report(
            name=name,
            source=source,
            audio_source=audio_source,
            graph=graph,
            poster_cfg=poster_cfg,
            phase_cfg=phase_cfg,
            poster_metrics=poster_metrics,
            animation_metrics=animation_metrics,
            dynamics_metrics=dynamics_metrics,
            audio_summary=audio_summary,
            artifacts=artifacts,
            layout_history=layout_history,
            omega=omega,
        ),
        encoding="utf-8",
    )
    comparison_path.write_text(
        _comparison_html(name, baseline_path, poster_path, player_path, report_path),
        encoding="utf-8",
    )
    index = {
        "name": name,
        "poster": str(poster_path),
        "animation": str(animation_path),
        "audio_synced_player": str(player_path),
        "scientific_baseline": str(baseline_path),
        "audio_features_csv": str(feature_csv_path),
        "metadata": str(metadata_path),
        "report": str(report_path),
        "comparison_html": str(comparison_path),
        "index": str(index_path),
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "sampled_frame_count": poster_metrics["sampled_frame_count"],
        "audio_duration_seconds": audio_envelope.duration_seconds,
        "audio_visual_mode": poster_cfg.audio_visual_mode,
    }
    index_path.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
    return index


def _safe_file_name(name: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in "._- " else "_" for ch in name).strip()
    return safe or "audio.wav"


def _write_feature_csv(path: Path, rows: list[dict[str, float]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["time_seconds", "overall_energy", "low_energy", "mid_energy", "high_energy", "pulse", "onset_peak"]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _variant_file_part(mode: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in str(mode).strip().lower())
    if not safe or safe == "scientific":
        return ""
    return f"_{safe}"


def _run_report(
    *,
    name: str,
    source: Path,
    audio_source: Path,
    graph,
    poster_cfg: AudioDrivenLongExposureConfig,
    phase_cfg: PhaseFieldConfig,
    poster_metrics: dict[str, int | float],
    animation_metrics: dict[str, int | float],
    dynamics_metrics: dict[str, int | float],
    audio_summary: dict[str, float | int | str],
    artifacts: dict[str, str],
    layout_history: list[float],
    omega: np.ndarray,
) -> str:
    poster_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(poster_cfg).items())
    phase_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(phase_cfg).items())
    artifact_rows = "\n".join(f"| {key} | `{value}` |" for key, value in artifacts.items())
    poster_metric_rows = "\n".join(f"| `{key}` | {value} |" for key, value in poster_metrics.items())
    animation_metric_rows = "\n".join(f"| `{key}` | {value} |" for key, value in animation_metrics.items())
    audio_rows = "\n".join(f"| `{key}` | {value} |" for key, value in audio_summary.items())
    return f"""# AEX-R1-A1 Audio-Driven Long Exposure Report: {name}

## Input

- Source matrix: `{source}`
- Audio file: `{audio_source}`
- Cleaned graph: {graph.node_count} nodes, {graph.edge_count} edges, density={graph.density:.4f}

## Base Object

The audio-driven artwork still observes the same AEX-R1 dynamic graph object:

```text
G_dynamic = {{ V, E, W, X(t), Theta(t), C(t) }}
```

Audio is not a new graph generator. Audio is an external time field:

```text
Audio(t) -> exposure brightness, pulse halo, shimmer, rhythm
```

Audio visual mode:

```text
{poster_cfg.audio_visual_mode}
```

End state:

```text
{"Audio=None base graph state" if poster_cfg.audio_none_end_state else "full cumulative exposure state"}
```

## Initial Conditions

{initial_diversity_note()}

Shared defaults:

- `initial_seed = 41`
- `layout_seed = {phase_cfg.layout_seed}`
- `phase_seed = {phase_cfg.phase_seed}`
- `omega_std = {float(np.std(omega)):.6f}`

## Audio Feature Summary

| Feature | Value |
| --- | ---: |
{audio_rows}

## Audio-To-Visual Mapping

| Audio variable | Visual target | Meaning |
| --- | --- | --- |
| `overall_energy(t)` | Global trail/edge opacity | Loud music creates stronger exposure |
| `low_energy(t)` | Structural edges and bridge breathing | Low frequencies push large-scale tension |
| `mid_energy(t)` | Main node trails and ordinary edge flow | Mid frequencies carry the body of the network motion |
| `high_energy(t)` | Fine shimmer tied to existing nodes | High frequencies create small restrained spark detail |
| `pulse(t)` | Node halos and short edge blooms | Energy onsets make the graph flash without changing topology |
| `onset_peak(t)` | Peak-aware short flashes | Local maxima are max-pooled into visual time bins, preserving piano attacks rather than averaging them away |
| `audio.currentTime` | SVG time | Playback, pause and seeking synchronize the visual state |
| expressive/live layer | Transient edge flashes, node halos and breath overlay | Stronger real-time audio feedback; fades to `Audio=None` if enabled |

## Poster Metrics

| Metric | Value |
| --- | ---: |
{poster_metric_rows}

## Animation Metrics

| Metric | Value |
| --- | ---: |
{animation_metric_rows}

## Phase Metrics

{metrics_to_markdown(dynamics_metrics)}

## Poster Configuration

| Parameter | Value |
| --- | ---: |
{poster_rows}

## Phase Configuration

| Parameter | Value |
| --- | ---: |
{phase_rows}

## Layout Convergence

- Layout iterations executed: {len(layout_history)}
- Final mean displacement: {layout_history[-1] if layout_history else 0.0:.6g}

## Artifacts

| Artifact | Path |
| --- | --- |
{artifact_rows}
"""


def _comparison_html(name: str, baseline_path: Path, poster_path: Path, player_path: Path, report_path: Path) -> str:
    baseline_rel = _relative_to(baseline_path, report_path.parent)
    poster_rel = _relative_to(poster_path, report_path.parent)
    player_rel = _relative_to(player_path, report_path.parent)
    report_rel = _relative_to(report_path, report_path.parent)
    title = _escape(name)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} audio-driven long exposure comparison</title>
  <style>
    body {{
      margin: 0;
      font-family: "Segoe UI", Arial, sans-serif;
      color: #202635;
      background: #f7f4ee;
    }}
    main {{
      max-width: 1320px;
      margin: 0 auto;
      padding: 28px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 30px;
    }}
    p {{
      color: #5c6370;
      margin: 0 0 22px;
    }}
    .hero {{
      margin: 0 0 18px;
      background: #ffffff;
      border: 1px solid #d8d2c8;
      border-radius: 8px;
      padding: 14px;
    }}
    iframe {{
      width: 100%;
      height: min(82vh, 920px);
      display: block;
      border: 0;
      background: #12110f;
    }}
    .grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
    }}
    figure {{
      margin: 0;
      background: #ffffff;
      border: 1px solid #d8d2c8;
      border-radius: 8px;
      padding: 14px;
    }}
    img {{
      width: 100%;
      height: auto;
      display: block;
    }}
    figcaption {{
      margin-top: 10px;
      font-size: 14px;
      color: #4d5563;
    }}
    a {{
      color: #2c62a6;
      font-weight: 650;
    }}
    @media (max-width: 900px) {{
      .grid {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <main>
    <h1>{title}: audio-driven long exposure</h1>
    <p>Same matrix-derived graph object. The player below synchronizes local audio playback with SVG long-exposure build-up. Expressive/live variants emphasize real-time audio flashes and can end at Audio=None. See <a href="{report_rel}">run report</a>.</p>
    <figure class="hero">
      <iframe src="{player_rel}" title="audio-synced long exposure player"></iframe>
      <figcaption>Audio-synced player: music controls exposure, pulse and shimmer while graph geometry remains unchanged.</figcaption>
    </figure>
    <section class="grid">
      <figure>
        <img src="{baseline_rel}" alt="scientific phase baseline">
        <figcaption>Scientific baseline: final layout, phase color, matrix-weighted edges.</figcaption>
      </figure>
      <figure>
        <img src="{poster_rel}" alt="audio-driven long exposure poster">
        <figcaption>Static poster: full-song exposure accumulated into a single image.</figcaption>
      </figure>
    </section>
  </main>
</body>
</html>
"""


def _relative_to(path: Path, base: Path) -> str:
    resolved = Path(path).resolve()
    base_resolved = Path(base).resolve()
    try:
        return resolved.relative_to(base_resolved).as_posix()
    except ValueError:
        return resolved.as_posix()


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
