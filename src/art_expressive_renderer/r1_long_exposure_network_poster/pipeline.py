from __future__ import annotations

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
from .config import LongExposurePosterConfig
from .poster import render_long_exposure_animation_svg, render_long_exposure_poster_svg


def run_long_exposure_poster_pipeline(
    matrix_path: str | Path,
    output_root: str | Path,
    *,
    name: str = "community_32_diverse",
    poster_config: LongExposurePosterConfig | None = None,
    phase_config: PhaseFieldConfig | None = None,
    capture_every: int = 24,
    max_frames: int = 240,
) -> dict[str, str | int | float]:
    poster_cfg = poster_config or LongExposurePosterConfig()
    phase_cfg = phase_config or PhaseFieldConfig()
    source = Path(matrix_path)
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

    baseline_path = figures / f"{name}_scientific_baseline.svg"
    poster_path = posters / f"{name}_long_exposure_network_poster.svg"
    animation_path = animations / f"{name}_long_exposure_build_animation.svg"
    animation_player_path = animations / f"{name}_long_exposure_build_player.html"
    metadata_path = reports / f"{name}_long_exposure_metadata.json"
    report_path = reports / f"{name}_long_exposure_report.md"
    comparison_path = reports / f"{name}_science_art_comparison.html"
    index_path = out / "art_long_exposure_e2e_index.json"

    render_phase_graph_svg(
        baseline_path,
        graph,
        final_positions,
        phase_frames[-1],
        title=f"{name} scientific phase baseline",
        community_size=phase_cfg.community_size,
    )
    poster_metrics = render_long_exposure_poster_svg(
        poster_path,
        graph,
        layout_frames,
        phase_frames,
        title=f"{name} long exposure network poster",
        subtitle="motion trails + matrix-weighted light strands + phase-color resonance",
        config=poster_cfg,
    )
    animation_metrics = render_long_exposure_animation_svg(
        animation_path,
        graph,
        layout_frames,
        phase_frames,
        title=f"{name} long exposure build animation",
        subtitle="the same poster forms over time from motion trails, light strands and final phase state",
        config=poster_cfg,
    )
    _write_svg_player(animation_player_path, animation_path, name)

    dynamics_metrics = phase_metrics(graph, phase_frames, phase_cfg.community_size)
    metadata = {
        "name": name,
        "source_matrix": str(source),
        "base_object": "G_dynamic = {V, E, W, X(t), Theta(t), C(t)}",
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
        "poster_metrics": poster_metrics,
        "animation_metrics": animation_metrics,
        "phase_metrics": dynamics_metrics,
        "visual_mappings": {
            "node_trails": "X_i(t) trajectory with phase-colored stroke",
            "edge_light_strands": "A_ij controls width; cos(theta_i-theta_j) controls clarity",
            "dense_mesh": "superposition of node convergence trajectories and time-sampled edge coupling strands",
            "clear_final_edges": "X_i(T), X_j(T), and A_ij show final stable topology",
            "final_nodes": "weighted degree controls area; theta_i(T) controls fill hue",
            "bridge_edges": "community boundary edges are thinner and visually delayed",
        },
        "artifacts": {
            "scientific_baseline": str(baseline_path),
            "long_exposure_poster": str(poster_path),
            "long_exposure_animation": str(animation_path),
            "long_exposure_animation_player": str(animation_player_path),
            "metadata": str(metadata_path),
            "report": str(report_path),
            "comparison_html": str(comparison_path),
            "index": str(index_path),
        },
    }
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(
        _run_report(
            name=name,
            source=source,
            graph=graph,
            poster_cfg=poster_cfg,
            phase_cfg=phase_cfg,
            poster_metrics=poster_metrics,
            animation_metrics=animation_metrics,
            dynamics_metrics=dynamics_metrics,
            artifacts=metadata["artifacts"],
            layout_history=layout_history,
            omega=omega,
        ),
        encoding="utf-8",
    )
    comparison_path.write_text(
        _comparison_html(name, baseline_path, poster_path, animation_path, report_path),
        encoding="utf-8",
    )
    index = {
        "name": name,
        "poster": str(poster_path),
        "animation": str(animation_path),
        "animation_player": str(animation_player_path),
        "scientific_baseline": str(baseline_path),
        "metadata": str(metadata_path),
        "report": str(report_path),
        "comparison_html": str(comparison_path),
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "sampled_frame_count": poster_metrics["sampled_frame_count"],
        "animation_duration_seconds": animation_metrics["animation_duration_seconds"],
    }
    index_path.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
    return index


def _resample_frames_by_motion(frames: list[np.ndarray], target_count: int) -> list[np.ndarray]:
    if len(frames) < 2 or target_count <= len(frames):
        return frames
    distances = [0.0]
    for i in range(len(frames) - 1):
        distances.append(distances[-1] + float(np.mean(np.linalg.norm(frames[i + 1] - frames[i], axis=1))))
    total = distances[-1]
    if total <= 1e-12:
        return frames
    targets = np.linspace(0.0, total, target_count)
    resampled: list[np.ndarray] = []
    cursor = 0
    for target in targets:
        while cursor < len(distances) - 2 and distances[cursor + 1] < target:
            cursor += 1
        left = distances[cursor]
        right = distances[cursor + 1]
        alpha = 0.0 if right <= left else (target - left) / (right - left)
        resampled.append((1.0 - alpha) * frames[cursor] + alpha * frames[cursor + 1])
    return resampled


def _run_report(
    *,
    name: str,
    source: Path,
    graph,
    poster_cfg: LongExposurePosterConfig,
    phase_cfg: PhaseFieldConfig,
    poster_metrics: dict[str, int | float],
    animation_metrics: dict[str, int | float],
    dynamics_metrics: dict[str, int | float],
    artifacts: dict[str, str],
    layout_history: list[float],
    omega: np.ndarray,
) -> str:
    poster_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(poster_cfg).items())
    phase_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(phase_cfg).items())
    artifact_rows = "\n".join(f"| {key} | `{value}` |" for key, value in artifacts.items())
    poster_metric_rows = "\n".join(f"| `{key}` | {value} |" for key, value in poster_metrics.items())
    animation_metric_rows = "\n".join(f"| `{key}` | {value} |" for key, value in animation_metrics.items())
    return f"""# AEX-R1 Long Exposure Network Poster Report: {name}

## Input

- Source matrix: `{source}`
- Cleaned graph: {graph.node_count} nodes, {graph.edge_count} edges, density={graph.density:.4f}

## Base Object

The poster does not create a new visual object. It observes the existing dynamic graph object:

```text
G_dynamic = {{ V, E, W, X(t), Theta(t), C(t) }}
```

- `V`, `E`, `W` come from `A_clean`.
- `X(t)` comes from the Phase-Dynamics force layout trace.
- `Theta(t)` comes from Kuramoto phase synchronization.
- `C(t)` is observed through edge coherence and community synchronization.

## Initial Conditions

{initial_diversity_note()}

Shared AEX-R1 defaults:

- `initial_seed = 41`
- `layout_seed = {phase_cfg.layout_seed}`
- `phase_seed = {phase_cfg.phase_seed}`
- `omega_std = {float(np.std(omega)):.6f}`

## Visual Mappings

| Visual layer | Data source | Meaning |
| --- | --- | --- |
| Node trails | `X_i(t)` and `theta_i(t)` | Motion history colored by internal phase |
| Edge light strands | `A_ij` and `cos(theta_i - theta_j)` | Matrix weight controls thickness; phase coherence controls clarity |
| Final nodes | weighted degree and `theta_i(T)` | Coupling sum controls area; final phase controls hue |
| Bridge edges | community boundary edges | Lower-opacity cross-community tension lines |
| Long exposure density | sampled frames | Time is accumulated into a static poster |

## How To Read The Dense Mesh

The dense mesh in the poster is a layered representation, not a random texture and not a single line type.

| Visual element | Mathematical source | Interpretation |
| --- | --- | --- |
| Colored continuous trails | `X_i(t) -> X_i(t+1)`, `theta_i(t)` | Node movement from random/overlapping initial positions toward stable positions; color comes from phase at that time |
| Translucent edge strands | `A[i,j]`, `X_i(t)`, `X_j(t)`, `theta_i(t)`, `theta_j(t)` | Matrix edge relation accumulated over time; weight controls thickness and phase coherence controls clarity |
| Clear final edges | `X_i(T)`, `X_j(T)`, `A[i,j]` | Final stable graph topology, drawn over the exposure layer for readability |
| Glowing final nodes | `X_i(T)`, `theta_i(T)`, `sum_j A[i,j]` | Final position, phase color, and weighted connection strength |

In short:

```text
dense mesh = node convergence trajectories + edge coupling light strands + phase-color evolution
```

## Poster Metrics

| Metric | Value |
| --- | ---: |
{poster_metric_rows}

## Build Animation Metrics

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


def _write_svg_player(path: Path, svg_path: Path, name: str) -> None:
    svg_text = svg_path.read_text(encoding="utf-8")
    path.write_text(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_escape(name)} long exposure build player</title>
  <style>
    html, body {{
      margin: 0;
      min-height: 100%;
      background: #12110f;
    }}
    body {{
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    svg {{
      width: min(100vw, 1400px);
      height: auto;
      max-height: 100vh;
    }}
  </style>
</head>
<body>
{svg_text}
</body>
</html>
""",
        encoding="utf-8",
    )


def _comparison_html(name: str, baseline_path: Path, poster_path: Path, animation_path: Path, report_path: Path) -> str:
    baseline_rel = _relative_to(baseline_path, report_path.parent)
    poster_rel = _relative_to(poster_path, report_path.parent)
    animation_rel = _relative_to(animation_path, report_path.parent)
    report_rel = _relative_to(report_path, report_path.parent)
    title = _escape(name)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} science/art comparison</title>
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
    object {{
      width: 100%;
      height: min(78vh, 860px);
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
    <h1>{title}: science/art comparison</h1>
    <p>Same matrix, same dynamic graph object. The animated view shows the long exposure accumulating over time; the still poster freezes the final accumulated artwork. See <a href="{report_rel}">run report</a>.</p>
    <figure class="hero">
      <object data="{animation_rel}" type="image/svg+xml" aria-label="long exposure build animation"></object>
      <figcaption>Animated build-up: the poster is exposed over time, then freezes at the final state. Click inside the SVG to replay.</figcaption>
    </figure>
    <section class="grid">
      <figure>
        <img src="{baseline_rel}" alt="scientific phase baseline">
        <figcaption>Scientific baseline: final layout, phase color, matrix-weighted edges.</figcaption>
      </figure>
      <figure>
        <img src="{poster_rel}" alt="long exposure network poster">
        <figcaption>Long exposure poster: motion trails, matrix-weighted light strands, phase-color resonance.</figcaption>
      </figure>
    </section>
  </main>
</body>
</html>
"""


def _relative_to(path: Path, base: Path) -> str:
    return Path(path).resolve().relative_to(base.resolve()).as_posix() if _is_relative_to(Path(path).resolve(), base.resolve()) else Path(path).resolve().as_posix()


def _is_relative_to(path: Path, base: Path) -> bool:
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
