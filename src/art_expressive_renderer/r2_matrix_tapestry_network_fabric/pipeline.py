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
from .config import MatrixTapestryConfig
from .tapestry import render_matrix_tapestry_animation_svg, render_matrix_tapestry_svg


def run_matrix_tapestry_pipeline(
    matrix_path: str | Path,
    output_root: str | Path,
    *,
    name: str = "community_32_diverse",
    tapestry_config: MatrixTapestryConfig | None = None,
    phase_config: PhaseFieldConfig | None = None,
    capture_every: int = 24,
    max_frames: int = 240,
) -> dict[str, str | int | float]:
    tapestry_cfg = tapestry_config or MatrixTapestryConfig()
    phase_cfg = phase_config or PhaseFieldConfig()
    source = Path(matrix_path)
    out = Path(output_root)
    figures = out / "figures"
    tapestries = out / "tapestries"
    animations = out / "animations"
    reports = out / "reports"
    data = out / "data"
    for folder in [figures, tapestries, animations, reports, data]:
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
    tapestry_path = tapestries / f"{name}_matrix_tapestry.svg"
    animation_path = animations / f"{name}_matrix_tapestry_weave_animation.svg"
    animation_player_path = animations / f"{name}_matrix_tapestry_weave_player.html"
    metadata_path = reports / f"{name}_matrix_tapestry_metadata.json"
    report_path = reports / f"{name}_matrix_tapestry_report.md"
    comparison_path = reports / f"{name}_tapestry_comparison.html"
    index_path = out / "art_matrix_tapestry_e2e_index.json"

    render_phase_graph_svg(
        baseline_path,
        graph,
        final_positions,
        phase_frames[-1],
        title=f"{name} scientific phase baseline",
        community_size=phase_cfg.community_size,
    )
    tapestry_metrics = render_matrix_tapestry_svg(
        tapestry_path,
        graph,
        layout_frames,
        phase_frames,
        title=f"{name} matrix tapestry",
        subtitle="loom field + matrix-weighted yarns + phase dye + community textile regions",
        config=tapestry_cfg,
    )
    animation_metrics = render_matrix_tapestry_animation_svg(
        animation_path,
        graph,
        layout_frames,
        phase_frames,
        title=f"{name} matrix tapestry weaving animation",
        subtitle="the same static tapestry is woven once from community regions, yarns, stitches and knots",
        config=tapestry_cfg,
    )
    _write_svg_player(animation_player_path, animation_path, name)

    dynamics_metrics = phase_metrics(graph, phase_frames, phase_cfg.community_size)
    metadata = {
        "name": name,
        "source_matrix": str(source),
        "base_object": "G_dynamic = {V, E, W, X(t), Theta(t), C(t)}",
        "art_direction": "AEX-R2 Matrix Tapestry Network Fabric",
        "art_metaphor": "loom observer: rows/columns become loom field, edges become yarns, phase becomes dye",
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
        "tapestry_config": asdict(tapestry_cfg),
        "phase_config": asdict(phase_cfg),
        "tapestry_metrics": tapestry_metrics,
        "animation_metrics": animation_metrics,
        "phase_metrics": dynamics_metrics,
        "visual_mappings": {
            "loom_field": "matrix row/column order rendered as faint warp and weft threads",
            "community_textile_regions": "community blocks use final positions and circular mean phase as woven patches",
            "edge_yarn_network": "nonzero A_ij becomes a yarn path between final node knots",
            "yarn_strength": "A_ij controls yarn width, opacity, and fiber count",
            "phase_dye": "theta_i(T) controls knot color; mixed endpoint phases control yarn dye",
            "coherence_clarity": "cos(theta_i-theta_j) controls yarn clarity",
            "node_knots": "weighted degree controls knot area; final phase controls dye",
            "bridge_stitches": "cross-community edges become dashed lower-opacity stitches",
        },
        "artifacts": {
            "scientific_baseline": str(baseline_path),
            "matrix_tapestry": str(tapestry_path),
            "weaving_animation": str(animation_path),
            "weaving_animation_player": str(animation_player_path),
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
            tapestry_cfg=tapestry_cfg,
            phase_cfg=phase_cfg,
            tapestry_metrics=tapestry_metrics,
            animation_metrics=animation_metrics,
            dynamics_metrics=dynamics_metrics,
            artifacts=metadata["artifacts"],
            layout_history=layout_history,
            omega=omega,
        ),
        encoding="utf-8",
    )
    comparison_path.write_text(
        _comparison_html(name, baseline_path, tapestry_path, animation_path, report_path),
        encoding="utf-8",
    )
    index = {
        "name": name,
        "tapestry": str(tapestry_path),
        "animation": str(animation_path),
        "animation_player": str(animation_player_path),
        "scientific_baseline": str(baseline_path),
        "metadata": str(metadata_path),
        "report": str(report_path),
        "comparison_html": str(comparison_path),
        "node_count": graph.node_count,
        "edge_count": graph.edge_count,
        "sampled_frame_count": tapestry_metrics["sampled_frame_count"],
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
    tapestry_cfg: MatrixTapestryConfig,
    phase_cfg: PhaseFieldConfig,
    tapestry_metrics: dict[str, int | float],
    animation_metrics: dict[str, int | float],
    dynamics_metrics: dict[str, int | float],
    artifacts: dict[str, str],
    layout_history: list[float],
    omega: np.ndarray,
) -> str:
    tapestry_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(tapestry_cfg).items())
    phase_rows = "\n".join(f"| `{key}` | {value} |" for key, value in asdict(phase_cfg).items())
    artifact_rows = "\n".join(f"| {key} | `{value}` |" for key, value in artifacts.items())
    tapestry_metric_rows = "\n".join(f"| `{key}` | {value} |" for key, value in tapestry_metrics.items())
    animation_metric_rows = "\n".join(f"| `{key}` | {value} |" for key, value in animation_metrics.items())
    return f"""# AEX-R2 Matrix Tapestry Network Fabric Report: {name}

## Input

- Source matrix: `{source}`
- Cleaned graph: {graph.node_count} nodes, {graph.edge_count} edges, density={graph.density:.4f}

## Base Object

The tapestry does not create a new decorative fabric. It observes the existing dynamic graph object:

```text
G_dynamic = {{ V, E, W, X(t), Theta(t), C(t) }}
```

- `V`, `E`, `W` come from `A_clean`.
- `X(t)` comes from the Phase-Dynamics force layout trace.
- `Theta(t)` comes from Kuramoto phase synchronization.
- `C(t)` is observed through edge coherence and community synchronization.

## Art Metaphor

```text
AEX-R1 = camera / long exposure
AEX-R2 = loom / tapestry
```

AEX-R2 keeps the same scientific base object but changes the artistic grammar. Matrix rows and columns become a faint loom field; graph edges become yarns; communities become textile regions; phase becomes dye; bridge edges become stitches.

## Initial Conditions

{initial_diversity_note()}

Shared AEX-R2 defaults:

- `initial_seed = 41`
- `layout_seed = {phase_cfg.layout_seed}`
- `phase_seed = {phase_cfg.phase_seed}`
- `omega_std = {float(np.std(omega)):.6f}`

## Visual Mappings

| Visual layer | Data source | Meaning |
| --- | --- | --- |
| Loom field | matrix row/column index | Faint warp and weft order underneath the graph |
| Community textile regions | community blocks, `X_i(T)`, mean phase | Woven fabric patches behind each family |
| Edge yarn network | nonzero `A[i,j]`, `X_i(T)`, `X_j(T)` | Matrix edges become visible yarn paths |
| Yarn strength | `A[i,j]` | Weight controls line width, opacity, and fiber count |
| Phase dye | `theta_i(T)`, mixed endpoint phase | Phase is the internal state; color is the dye |
| Coherence clarity | `cos(theta_i - theta_j)` | Synchronized endpoints produce cleaner/brighter yarns |
| Node knots | weighted degree, final phase | Coupling sum controls knot area; phase controls knot color |
| Bridge stitches | cross-community edges | Bridge edges become dashed lower-opacity stitches |

## How To Read The Tapestry

The Matrix Tapestry is a layered representation, not a random cloth texture.

| Visual element | Mathematical source | Interpretation |
| --- | --- | --- |
| Faint warp/weft field | row/column order of `A_clean` | The original matrix order remains visible as loom structure |
| Colored yarn curves | nonzero `A[i,j]`, `X_i(T)`, `X_j(T)` | Each visible yarn is a graph edge |
| Yarn thickness and fiber count | `A[i,j]` | Stronger matrix entries produce thicker or multi-fiber yarns |
| Yarn clarity | `cos(theta_i - theta_j)` | Phase-synchronized endpoints produce clearer yarns |
| Textile patches | community labels and final positions | Local graph families become woven regions |
| Knots | nodes, weighted degree, final phase | Nodes become dye-colored relation knots |
| Dashed stitches | cross-community edges | Bridge connections sew textile regions together |

In short:

```text
matrix tapestry = matrix order + edge yarns + phase dye + community fabric + bridge stitches
```

## Tapestry Metrics

| Metric | Value |
| --- | ---: |
{tapestry_metric_rows}

## Weaving Animation Metrics

| Metric | Value |
| --- | ---: |
{animation_metric_rows}

## Phase Metrics

{metrics_to_markdown(dynamics_metrics)}

## Tapestry Configuration

| Parameter | Value |
| --- | ---: |
{tapestry_rows}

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
  <title>{_escape(name)} matrix tapestry weaving player</title>
  <style>
    html, body {{
      margin: 0;
      min-height: 100%;
      background: #171411;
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


def _comparison_html(name: str, baseline_path: Path, tapestry_path: Path, animation_path: Path, report_path: Path) -> str:
    baseline_rel = _relative_to(baseline_path, report_path.parent)
    tapestry_rel = _relative_to(tapestry_path, report_path.parent)
    animation_rel = _relative_to(animation_path, report_path.parent)
    report_rel = _relative_to(report_path, report_path.parent)
    title = _escape(name)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} matrix tapestry comparison</title>
  <style>
    body {{
      margin: 0;
      font-family: "Segoe UI", Arial, sans-serif;
      color: #202635;
      background: #f6f0e8;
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
      border: 1px solid #d8d0c4;
      border-radius: 8px;
      padding: 14px;
    }}
    object {{
      width: 100%;
      height: min(78vh, 860px);
      display: block;
      border: 0;
      background: #171411;
    }}
    .grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
    }}
    figure {{
      margin: 0;
      background: #ffffff;
      border: 1px solid #d8d0c4;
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
    <h1>{title}: matrix tapestry comparison</h1>
    <p>Same matrix, same dynamic graph object. AEX-R2 uses a loom metaphor: matrix order becomes warp/weft, edges become yarns, phase becomes dye, communities become textile regions. See <a href="{report_rel}">run report</a>.</p>
    <figure class="hero">
      <object data="{animation_rel}" type="image/svg+xml" aria-label="matrix tapestry weaving animation"></object>
      <figcaption>Auxiliary weaving animation: the static tapestry is assembled once and freezes at the final artwork. Click inside the SVG to replay.</figcaption>
    </figure>
    <section class="grid">
      <figure>
        <img src="{baseline_rel}" alt="scientific phase baseline">
        <figcaption>Scientific baseline: final layout, phase color, matrix-weighted edges.</figcaption>
      </figure>
      <figure>
        <img src="{tapestry_rel}" alt="matrix tapestry network fabric">
        <figcaption>Matrix Tapestry: loom field, yarn edges, phase dye, textile regions and bridge stitches.</figcaption>
      </figure>
    </section>
  </main>
</body>
</html>
"""


def _relative_to(path: Path, base: Path) -> str:
    resolved = Path(path).resolve()
    base_resolved = base.resolve()
    return resolved.relative_to(base_resolved).as_posix() if _is_relative_to(resolved, base_resolved) else resolved.as_posix()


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
