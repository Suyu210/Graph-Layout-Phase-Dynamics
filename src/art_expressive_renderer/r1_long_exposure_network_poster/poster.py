from __future__ import annotations

from pathlib import Path

import numpy as np

from common.graph_data import GraphData
from .config import LongExposurePosterConfig

TAU = 2.0 * np.pi


def render_long_exposure_poster_svg(
    path: str | Path,
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    *,
    title: str,
    subtitle: str,
    config: LongExposurePosterConfig | None = None,
) -> dict[str, int | float]:
    cfg = config or LongExposurePosterConfig()
    frames, phases = _validated_frames(graph, position_frames, phase_frames)
    sampled_indices = _sample_indices(len(frames), cfg.exposure_sample_count)
    sampled_positions = [frames[index] for index in sampled_indices]
    sampled_phases = [phases[index] for index in sampled_indices]
    coords_frames = _normalize_frames(sampled_positions, cfg)
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    max_strength = max(float(np.max(graph.weighted_degrees)) if graph.node_count else 0.0, 1e-9)

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cfg.width}" height="{cfg.height}" viewBox="0 0 {cfg.width} {cfg.height}">',
        "<defs>",
        '<filter id="soft-glow" x="-45%" y="-45%" width="190%" height="190%">',
        '<feGaussianBlur stdDeviation="5" result="blur"/>',
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>',
        "</filter>",
        "</defs>",
        f'<rect width="100%" height="100%" fill="{cfg.background_color}"/>',
        _background_grid(cfg),
        f'<text x="{cfg.left_padding}" y="54" font-family="Segoe UI, Arial, sans-serif" font-size="31" font-weight="700" fill="{cfg.title_color}">{_escape(title)}</text>',
        f'<text x="{cfg.left_padding}" y="82" font-family="Segoe UI, Arial, sans-serif" font-size="14" fill="{cfg.muted_text_color}">{_escape(subtitle)}</text>',
        f'<text x="{cfg.left_padding}" y="108" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="{cfg.muted_text_color}">base object: A_clean -> GraphData -> X(t) + theta(t) | long exposure records motion, tension, phase and coherence</text>',
        '<g id="edge-exposure" stroke-linecap="round" fill="none">',
    ]

    edge_segments = 0
    for frame_order, frame_index in enumerate(range(0, len(coords_frames), max(cfg.edge_sample_stride, 1))):
        coords = coords_frames[frame_index]
        theta = sampled_phases[frame_index]
        progress = _progress(frame_index, len(coords_frames))
        for edge in graph.edges:
            coherence = _edge_coherence(theta, edge.source, edge.target)
            weight_norm = _weight_norm(edge.weight, max_weight)
            opacity = _edge_opacity(cfg, progress, weight_norm, coherence, _is_bridge(edge.source, edge.target, cfg.community_size))
            if opacity <= 0.002:
                continue
            x1, y1 = coords[edge.source]
            x2, y2 = coords[edge.target]
            width = cfg.edge_width_min + (cfg.edge_width_max - cfg.edge_width_min) * (weight_norm**1.25)
            color = _mixed_phase_color(theta[edge.source], theta[edge.target], saturation=0.54, value=0.98)
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width:.3f}" opacity="{opacity:.4f}"/>'
            )
            edge_segments += 1
    parts.append("</g>")

    parts.append('<g id="node-trails" stroke-linecap="round" fill="none">')
    node_segments = 0
    for node in range(graph.node_count):
        strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        width = cfg.trail_width_min + (cfg.trail_width_max - cfg.trail_width_min) * np.sqrt(strength_norm)
        for index in range(len(coords_frames) - 1):
            progress = _progress(index, len(coords_frames) - 1)
            x1, y1 = coords_frames[index][node]
            x2, y2 = coords_frames[index + 1][node]
            phase = sampled_phases[index][node]
            opacity = cfg.trail_opacity_min + (cfg.trail_opacity_max - cfg.trail_opacity_min) * (progress**1.45)
            color = _phase_color(phase, saturation=0.76, value=0.98)
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width:.3f}" opacity="{opacity:.4f}"/>'
            )
            node_segments += 1
    parts.append("</g>")

    final_coords = coords_frames[-1]
    final_theta = sampled_phases[-1]
    parts.append('<g id="final-edge-structure" stroke-linecap="round" fill="none">')
    for edge in graph.edges:
        x1, y1 = final_coords[edge.source]
        x2, y2 = final_coords[edge.target]
        weight_norm = _weight_norm(edge.weight, max_weight)
        width = cfg.edge_width_min + (cfg.edge_width_max - cfg.edge_width_min) * (weight_norm**1.15)
        coherence = _edge_coherence(final_theta, edge.source, edge.target)
        opacity = cfg.final_edge_opacity * (0.35 + 0.65 * coherence)
        dash = ' stroke-dasharray="8 9"' if _is_bridge(edge.source, edge.target, cfg.community_size) else ""
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#efe6d2" stroke-width="{width:.3f}" opacity="{opacity:.4f}"{dash}/>'
        )
    parts.append("</g>")

    parts.append('<g id="final-node-state" filter="url(#soft-glow)">')
    for node, (x, y) in enumerate(final_coords):
        strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        radius = cfg.final_node_radius_min + (cfg.final_node_radius_max - cfg.final_node_radius_min) * np.sqrt(strength_norm)
        color = _phase_color(final_theta[node], saturation=0.72, value=0.98)
        ring = _community_color(node, cfg.community_size)
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius * cfg.final_node_halo_scale:.2f}" fill="{color}" opacity="0.105"/>'
        )
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" stroke="{ring}" stroke-width="2.2" opacity="0.96"/>'
        )
    parts.append("</g>")

    parts.extend(_legend(cfg, graph, len(sampled_indices), edge_segments, node_segments))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")

    return {
        "frame_count": len(frames),
        "sampled_frame_count": len(sampled_indices),
        "node_trail_segments": node_segments,
        "edge_exposure_segments": edge_segments,
        "svg_width": cfg.width,
        "svg_height": cfg.height,
    }


def render_long_exposure_animation_svg(
    path: str | Path,
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    *,
    title: str,
    subtitle: str,
    config: LongExposurePosterConfig | None = None,
) -> dict[str, int | float]:
    cfg = config or LongExposurePosterConfig()
    frames, phases = _validated_frames(graph, position_frames, phase_frames)
    sampled_indices = _sample_indices(len(frames), cfg.exposure_sample_count)
    sampled_positions = [frames[index] for index in sampled_indices]
    sampled_phases = [phases[index] for index in sampled_indices]
    coords_frames = _normalize_frames(sampled_positions, cfg)
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    max_strength = max(float(np.max(graph.weighted_degrees)) if graph.node_count else 0.0, 1e-9)
    duration = f"{cfg.animation_duration_seconds:.2f}s"

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cfg.width}" height="{cfg.height}" viewBox="0 0 {cfg.width} {cfg.height}" onclick="replayLongExposure(evt)" style="cursor:pointer">',
        _replay_script(),
        "<defs>",
        '<filter id="soft-glow" x="-45%" y="-45%" width="190%" height="190%">',
        '<feGaussianBlur stdDeviation="5" result="blur"/>',
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>',
        "</filter>",
        "</defs>",
        f'<rect width="100%" height="100%" fill="{cfg.background_color}"/>',
        _background_grid(cfg),
        f'<text x="{cfg.left_padding}" y="54" font-family="Segoe UI, Arial, sans-serif" font-size="31" font-weight="700" fill="{cfg.title_color}">{_escape(title)}</text>',
        f'<text x="{cfg.left_padding}" y="82" font-family="Segoe UI, Arial, sans-serif" font-size="14" fill="{cfg.muted_text_color}">{_escape(subtitle)}</text>',
        f'<text x="{cfg.left_padding}" y="108" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="{cfg.muted_text_color}">animated exposure build-up | plays once, freezes at final poster | click to replay</text>',
        '<g id="animated-edge-exposure" stroke-linecap="round" fill="none">',
    ]

    edge_segments = 0
    for frame_index in range(0, len(coords_frames), max(cfg.edge_sample_stride, 1)):
        coords = coords_frames[frame_index]
        theta = sampled_phases[frame_index]
        progress = _progress(frame_index, len(coords_frames))
        for edge in graph.edges:
            coherence = _edge_coherence(theta, edge.source, edge.target)
            weight_norm = _weight_norm(edge.weight, max_weight)
            opacity = _edge_opacity(cfg, progress, weight_norm, coherence, _is_bridge(edge.source, edge.target, cfg.community_size))
            if opacity <= 0.002:
                continue
            x1, y1 = coords[edge.source]
            x2, y2 = coords[edge.target]
            width = cfg.edge_width_min + (cfg.edge_width_max - cfg.edge_width_min) * (weight_norm**1.25)
            color = _mixed_phase_color(theta[edge.source], theta[edge.target], saturation=0.54, value=0.98)
            start = 0.05 + progress * 0.68
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width:.3f}" opacity="0">'
                f'{_opacity_animation(opacity, start, cfg.animation_exposure_rise_fraction, duration)}'
                "</line>"
            )
            edge_segments += 1
    parts.append("</g>")

    parts.append('<g id="animated-node-trails" stroke-linecap="round" fill="none">')
    node_segments = 0
    for node in range(graph.node_count):
        strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        width = cfg.trail_width_min + (cfg.trail_width_max - cfg.trail_width_min) * np.sqrt(strength_norm)
        for index in range(len(coords_frames) - 1):
            progress = _progress(index, len(coords_frames) - 1)
            x1, y1 = coords_frames[index][node]
            x2, y2 = coords_frames[index + 1][node]
            phase = sampled_phases[index][node]
            opacity = cfg.trail_opacity_min + (cfg.trail_opacity_max - cfg.trail_opacity_min) * (progress**1.45)
            color = _phase_color(phase, saturation=0.76, value=0.98)
            start = 0.02 + progress * 0.74
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width:.3f}" opacity="0">'
                f'{_opacity_animation(opacity, start, cfg.animation_exposure_rise_fraction, duration)}'
                "</line>"
            )
            node_segments += 1
    parts.append("</g>")

    final_coords = coords_frames[-1]
    final_theta = sampled_phases[-1]
    parts.append('<g id="animated-final-edge-structure" stroke-linecap="round" fill="none">')
    for edge in graph.edges:
        x1, y1 = final_coords[edge.source]
        x2, y2 = final_coords[edge.target]
        weight_norm = _weight_norm(edge.weight, max_weight)
        width = cfg.edge_width_min + (cfg.edge_width_max - cfg.edge_width_min) * (weight_norm**1.15)
        coherence = _edge_coherence(final_theta, edge.source, edge.target)
        opacity = cfg.final_edge_opacity * (0.35 + 0.65 * coherence)
        dash = ' stroke-dasharray="8 9"' if _is_bridge(edge.source, edge.target, cfg.community_size) else ""
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#efe6d2" stroke-width="{width:.3f}" opacity="0"{dash}>'
            f'{_opacity_animation(opacity, 0.80, 0.08, duration)}'
            "</line>"
        )
    parts.append("</g>")

    parts.append('<g id="animated-final-node-state" filter="url(#soft-glow)">')
    for node, (x, y) in enumerate(final_coords):
        strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        radius = cfg.final_node_radius_min + (cfg.final_node_radius_max - cfg.final_node_radius_min) * np.sqrt(strength_norm)
        color = _phase_color(final_theta[node], saturation=0.72, value=0.98)
        ring = _community_color(node, cfg.community_size)
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius * cfg.final_node_halo_scale:.2f}" fill="{color}" opacity="0">'
            f'{_opacity_animation(0.105, 0.86, 0.08, duration)}'
            "</circle>"
        )
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" stroke="{ring}" stroke-width="2.2" opacity="0">'
            f'{_opacity_animation(0.96, 0.88, 0.08, duration)}'
            "</circle>"
        )
    parts.append("</g>")

    parts.extend(_legend(cfg, graph, len(sampled_indices), edge_segments, node_segments))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")
    return {
        "frame_count": len(frames),
        "sampled_frame_count": len(sampled_indices),
        "node_trail_segments": node_segments,
        "edge_exposure_segments": edge_segments,
        "svg_width": cfg.width,
        "svg_height": cfg.height,
        "animation_duration_seconds": cfg.animation_duration_seconds,
    }


def _validated_frames(
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    if not position_frames:
        raise ValueError("position_frames must not be empty")
    if not phase_frames:
        raise ValueError("phase_frames must not be empty")
    frame_count = min(len(position_frames), len(phase_frames))
    positions = [np.asarray(frame, dtype=float) for frame in position_frames[:frame_count]]
    phases = [np.asarray(frame, dtype=float) for frame in phase_frames[:frame_count]]
    for frame in positions:
        if frame.shape != (graph.node_count, 2):
            raise ValueError("each position frame must have shape (node_count, 2)")
        if not np.isfinite(frame).all():
            raise ValueError("position frames must be finite")
    for theta in phases:
        if theta.shape != (graph.node_count,):
            raise ValueError("each phase frame must have shape (node_count,)")
        if not np.isfinite(theta).all():
            raise ValueError("phase frames must be finite")
    return positions, phases


def _sample_indices(frame_count: int, sample_count: int) -> list[int]:
    if frame_count <= 0:
        return []
    count = max(2, min(int(sample_count), frame_count))
    return sorted(set(int(round(value)) for value in np.linspace(0, frame_count - 1, count)))


def _normalize_frames(frames: list[np.ndarray], cfg: LongExposurePosterConfig) -> list[np.ndarray]:
    stacked = np.vstack(frames)
    mins = stacked.min(axis=0)
    maxs = stacked.max(axis=0)
    span = np.maximum(maxs - mins, 1e-9)
    normalized: list[np.ndarray] = []
    for frame in frames:
        scaled = (np.asarray(frame, dtype=float) - mins) / span
        x = cfg.left_padding + scaled[:, 0] * (cfg.width - cfg.left_padding - cfg.right_padding)
        y = cfg.top_padding + (1.0 - scaled[:, 1]) * (cfg.height - cfg.top_padding - cfg.bottom_padding)
        normalized.append(np.column_stack([x, y]))
    return normalized


def _background_grid(cfg: LongExposurePosterConfig) -> str:
    lines = ['<g id="background-field" stroke="#2b2924" stroke-width="1" opacity="0.20">']
    for x in np.linspace(cfg.left_padding, cfg.width - cfg.right_padding, 10):
        lines.append(f'<line x1="{x:.2f}" y1="{cfg.top_padding}" x2="{x:.2f}" y2="{cfg.height - cfg.bottom_padding}"/>')
    for y in np.linspace(cfg.top_padding, cfg.height - cfg.bottom_padding, 7):
        lines.append(f'<line x1="{cfg.left_padding}" y1="{y:.2f}" x2="{cfg.width - cfg.right_padding}" y2="{y:.2f}"/>')
    lines.append("</g>")
    return "\n".join(lines)


def _legend(
    cfg: LongExposurePosterConfig,
    graph: GraphData,
    sampled_frames: int,
    edge_segments: int,
    node_segments: int,
) -> list[str]:
    y = cfg.height - 38
    return [
        f'<text x="{cfg.left_padding}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="{cfg.muted_text_color}">'
        f'nodes={graph.node_count} | edges={graph.edge_count} | sampled frames={sampled_frames} | node trail segments={node_segments} | edge light strands={edge_segments}'
        "</text>",
        f'<text x="{cfg.width - cfg.right_padding - 470}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="{cfg.muted_text_color}">'
        "color=phase, thickness=matrix weight, clarity=phase coherence"
        "</text>",
    ]


def _opacity_animation(target_opacity: float, start_fraction: float, rise_fraction: float, duration: str) -> str:
    start = max(0.0, min(float(start_fraction), 0.98))
    end = max(start + 0.001, min(start + max(float(rise_fraction), 0.001), 1.0))
    target = max(0.0, min(float(target_opacity), 1.0))
    if start <= 0.001:
        return (
            f'<animate attributeName="opacity" dur="{duration}" repeatCount="1" fill="freeze" '
            f'values="0;{target:.4f};{target:.4f}" keyTimes="0;{end:.5f};1"/>'
        )
    return (
        f'<animate attributeName="opacity" dur="{duration}" repeatCount="1" fill="freeze" '
        f'values="0;0;{target:.4f};{target:.4f}" keyTimes="0;{start:.5f};{end:.5f};1"/>'
    )


def _replay_script() -> str:
    return """<script><![CDATA[
function replayLongExposure(evt) {
  const svg = evt.currentTarget;
  if (!svg || typeof svg.setCurrentTime !== "function") return;
  try {
    svg.setCurrentTime(0);
    if (typeof svg.unpauseAnimations === "function") svg.unpauseAnimations();
  } catch (error) {
    return;
  }
}
]]></script>"""


def _edge_opacity(
    cfg: LongExposurePosterConfig,
    progress: float,
    weight_norm: float,
    coherence: float,
    is_bridge: bool,
) -> float:
    base = cfg.edge_opacity_min + (cfg.edge_opacity_max - cfg.edge_opacity_min) * (progress**1.25)
    value = base * (0.22 + 0.78 * (weight_norm**0.85)) * (0.20 + 0.80 * (coherence**1.55))
    if is_bridge:
        value *= 0.62
    return float(max(0.0, min(value, 1.0)))


def _edge_coherence(theta: np.ndarray, i: int, j: int) -> float:
    return float(0.5 + 0.5 * np.cos(float(theta[i] - theta[j])))


def _weight_norm(value: float, max_value: float) -> float:
    return float(max(0.0, min(float(value) / max(float(max_value), 1e-9), 1.0)))


def _progress(index: int, count: int) -> float:
    return float(index / max(count - 1, 1))


def _mixed_phase_color(theta_a: float, theta_b: float, *, saturation: float, value: float) -> str:
    vector = np.exp(1j * float(theta_a)) + np.exp(1j * float(theta_b))
    phase = float(np.angle(vector)) if abs(vector) > 1e-9 else float(theta_a)
    return _phase_color(phase, saturation=saturation, value=value)


def _phase_color(theta: float, *, saturation: float, value: float) -> str:
    hue = (float(theta) % TAU) / TAU
    r, g, b = _hsv_to_rgb(hue, saturation, value)
    return f"#{r:02x}{g:02x}{b:02x}"


def _hsv_to_rgb(h: float, s: float, v: float) -> tuple[int, int, int]:
    h = float(h) % 1.0
    i = int(h * 6.0)
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    i %= 6
    if i == 0:
        rgb = (v, t, p)
    elif i == 1:
        rgb = (q, v, p)
    elif i == 2:
        rgb = (p, v, t)
    elif i == 3:
        rgb = (p, q, v)
    elif i == 4:
        rgb = (t, p, v)
    else:
        rgb = (v, p, q)
    return tuple(int(round(max(0.0, min(channel, 1.0)) * 255)) for channel in rgb)


def _community_color(node_index: int, community_size: int) -> str:
    palette = ["#78a9ff", "#ff8c6b", "#8ee39f", "#d49cff", "#ffd36e", "#6ee7e0"]
    return palette[(node_index // max(int(community_size), 1)) % len(palette)]


def _is_bridge(i: int, j: int, community_size: int) -> bool:
    size = max(int(community_size), 1)
    return i // size != j // size


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
