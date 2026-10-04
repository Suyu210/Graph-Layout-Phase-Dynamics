from __future__ import annotations

from pathlib import Path

import numpy as np

from common.graph_data import Edge, GraphData
from .config import MatrixTapestryConfig

TAU = 2.0 * np.pi


def render_matrix_tapestry_svg(
    path: str | Path,
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    *,
    title: str,
    subtitle: str,
    config: MatrixTapestryConfig | None = None,
) -> dict[str, int | float]:
    cfg = config or MatrixTapestryConfig()
    frames, phases = _validated_frames(graph, position_frames, phase_frames)
    sampled_indices = _sample_indices(len(frames), cfg.weave_sample_count)
    sampled_positions = [frames[index] for index in sampled_indices]
    sampled_phases = [phases[index] for index in sampled_indices]
    coords_frames = _normalize_frames(sampled_positions, cfg)
    final_coords = coords_frames[-1]
    final_theta = sampled_phases[-1]
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    max_strength = max(float(np.max(graph.weighted_degrees)) if graph.node_count else 0.0, 1e-9)

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    parts: list[str] = _svg_header(cfg, title, subtitle)
    loom_threads = _append_loom_field(parts, cfg, graph)
    community_regions = _append_community_regions(parts, cfg, final_coords, final_theta, graph.node_count)
    yarn_count, bridge_count = _append_yarns(
        parts,
        cfg,
        graph,
        final_coords,
        final_theta,
        max_weight,
        animated=False,
    )
    knot_count = _append_knots(parts, cfg, graph, final_coords, final_theta, max_strength, animated=False)
    parts.extend(_legend(cfg, graph, loom_threads, yarn_count, bridge_count, knot_count))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")

    return {
        "frame_count": len(frames),
        "sampled_frame_count": len(sampled_indices),
        "loom_threads": loom_threads,
        "community_regions": community_regions,
        "yarn_paths": yarn_count,
        "bridge_stitches": bridge_count,
        "knot_count": knot_count,
        "svg_width": cfg.width,
        "svg_height": cfg.height,
    }


def render_matrix_tapestry_animation_svg(
    path: str | Path,
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    *,
    title: str,
    subtitle: str,
    config: MatrixTapestryConfig | None = None,
) -> dict[str, int | float]:
    cfg = config or MatrixTapestryConfig()
    frames, phases = _validated_frames(graph, position_frames, phase_frames)
    sampled_indices = _sample_indices(len(frames), cfg.weave_sample_count)
    sampled_positions = [frames[index] for index in sampled_indices]
    sampled_phases = [phases[index] for index in sampled_indices]
    coords_frames = _normalize_frames(sampled_positions, cfg)
    final_coords = coords_frames[-1]
    final_theta = sampled_phases[-1]
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    max_strength = max(float(np.max(graph.weighted_degrees)) if graph.node_count else 0.0, 1e-9)

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    parts: list[str] = _svg_header(
        cfg,
        title,
        subtitle,
        animated=True,
        helper_text="weaving animation | yarns appear once, freeze as final tapestry | click to replay",
    )
    loom_threads = _append_loom_field(parts, cfg, graph)
    community_regions = _append_community_regions(parts, cfg, final_coords, final_theta, graph.node_count, animated=True)
    yarn_count, bridge_count = _append_yarns(
        parts,
        cfg,
        graph,
        final_coords,
        final_theta,
        max_weight,
        animated=True,
    )
    knot_count = _append_knots(parts, cfg, graph, final_coords, final_theta, max_strength, animated=True)
    parts.extend(_legend(cfg, graph, loom_threads, yarn_count, bridge_count, knot_count))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")

    return {
        "frame_count": len(frames),
        "sampled_frame_count": len(sampled_indices),
        "loom_threads": loom_threads,
        "community_regions": community_regions,
        "yarn_paths": yarn_count,
        "bridge_stitches": bridge_count,
        "knot_count": knot_count,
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


def _normalize_frames(frames: list[np.ndarray], cfg: MatrixTapestryConfig) -> list[np.ndarray]:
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


def _svg_header(
    cfg: MatrixTapestryConfig,
    title: str,
    subtitle: str,
    *,
    animated: bool = False,
    helper_text: str | None = None,
) -> list[str]:
    click_attrs = ' onclick="replayMatrixTapestry(evt)" style="cursor:pointer"' if animated else ""
    helper = helper_text or "base object: A_clean -> GraphData -> X(t) + theta(t) | loom observer records relation, dye, knots and stitches"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cfg.width}" height="{cfg.height}" viewBox="0 0 {cfg.width} {cfg.height}"{click_attrs}>',
    ]
    if animated:
        parts.append(_replay_script())
    parts.extend(
        [
            "<defs>",
            '<filter id="tapestry-soft-glow" x="-45%" y="-45%" width="190%" height="190%">',
            '<feGaussianBlur stdDeviation="4" result="blur"/>',
            '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>',
            "</filter>",
            "</defs>",
            f'<rect width="100%" height="100%" fill="{cfg.background_color}"/>',
            f'<text x="{cfg.left_padding}" y="54" font-family="Segoe UI, Arial, sans-serif" font-size="31" font-weight="700" fill="{cfg.title_color}">{_escape(title)}</text>',
            f'<text x="{cfg.left_padding}" y="82" font-family="Segoe UI, Arial, sans-serif" font-size="14" fill="{cfg.muted_text_color}">{_escape(subtitle)}</text>',
            f'<text x="{cfg.left_padding}" y="108" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="{cfg.muted_text_color}">{_escape(helper)}</text>',
        ]
    )
    return parts


def _append_loom_field(parts: list[str], cfg: MatrixTapestryConfig, graph: GraphData) -> int:
    left = cfg.left_padding
    right = cfg.width - cfg.right_padding
    top = cfg.top_padding
    bottom = cfg.height - cfg.bottom_padding
    n = max(graph.node_count, 2)
    parts.append('<g id="loom-field" stroke-linecap="round" fill="none">')
    count = 0
    for index, x in enumerate(np.linspace(left, right, n)):
        opacity = cfg.loom_thread_opacity * (1.55 if index % max(cfg.community_size, 1) == 0 else 1.0)
        parts.append(
            f'<line x1="{x:.2f}" y1="{top}" x2="{x:.2f}" y2="{bottom}" '
            f'stroke="{cfg.loom_thread_color}" stroke-width="0.72" opacity="{opacity:.4f}"/>'
        )
        count += 1
    for index, y in enumerate(np.linspace(top, bottom, n)):
        opacity = cfg.loom_thread_opacity * (1.35 if index % max(cfg.community_size, 1) == 0 else 0.82)
        parts.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" '
            f'stroke="{cfg.loom_thread_color}" stroke-width="0.56" opacity="{opacity:.4f}"/>'
        )
        count += 1
    parts.append("</g>")
    return count


def _append_community_regions(
    parts: list[str],
    cfg: MatrixTapestryConfig,
    coords: np.ndarray,
    theta: np.ndarray,
    node_count: int,
    *,
    animated: bool = False,
) -> int:
    parts.append('<g id="community-textile-regions">')
    count = 0
    for community_index, block in enumerate(_community_blocks(node_count, cfg.community_size)):
        block_coords = coords[block]
        center = block_coords.mean(axis=0)
        spread = np.maximum(block_coords.max(axis=0) - block_coords.min(axis=0), 1.0)
        rx = float(max(70.0, spread[0] * 0.72 + 48.0))
        ry = float(max(54.0, spread[1] * 0.62 + 38.0))
        angle = _principal_angle(block_coords)
        phase = _circular_mean_phase(theta[block])
        fill = _phase_color(phase, saturation=0.48, value=0.95)
        stroke = _community_color(community_index)
        opacity = cfg.community_region_opacity
        opacity_attr = f'{opacity:.4f}' if not animated else "0"
        animation = _opacity_animation(opacity, 0.05 + 0.04 * community_index, 0.10, cfg) if animated else ""
        parts.append(
            f'<ellipse cx="{center[0]:.2f}" cy="{center[1]:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" '
            f'transform="rotate({angle:.2f} {center[0]:.2f} {center[1]:.2f})" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.1" opacity="{opacity_attr}">{animation}</ellipse>'
        )
        _append_hatch_lines(parts, cfg, center, rx, ry, angle, stroke, community_index, animated)
        count += 1
    parts.append("</g>")
    return count


def _append_hatch_lines(
    parts: list[str],
    cfg: MatrixTapestryConfig,
    center: np.ndarray,
    rx: float,
    ry: float,
    angle_degrees: float,
    stroke: str,
    community_index: int,
    animated: bool,
) -> None:
    angle = np.deg2rad(angle_degrees)
    direction = np.array([np.cos(angle), np.sin(angle)])
    normal = np.array([-direction[1], direction[0]])
    line_count = 5
    for offset in np.linspace(-0.55, 0.55, line_count):
        mid = center + normal * offset * ry
        p1 = mid - direction * rx * 0.72
        p2 = mid + direction * rx * 0.72
        opacity = cfg.community_hatch_opacity
        opacity_attr = f'{opacity:.4f}' if not animated else "0"
        animation = _opacity_animation(opacity, 0.11 + 0.04 * community_index, 0.10, cfg) if animated else ""
        parts.append(
            f'<line x1="{p1[0]:.2f}" y1="{p1[1]:.2f}" x2="{p2[0]:.2f}" y2="{p2[1]:.2f}" '
            f'stroke="{stroke}" stroke-width="0.85" opacity="{opacity_attr}">{animation}</line>'
        )


def _append_yarns(
    parts: list[str],
    cfg: MatrixTapestryConfig,
    graph: GraphData,
    coords: np.ndarray,
    theta: np.ndarray,
    max_weight: float,
    *,
    animated: bool,
) -> tuple[int, int]:
    internal_parts: list[str] = ['<g id="edge-yarn-network" stroke-linecap="round" fill="none">']
    bridge_parts: list[str] = ['<g id="bridge-stitches" stroke-linecap="round" fill="none">']
    yarn_count = 0
    bridge_count = 0
    total_edges = max(len(graph.edges), 1)
    for edge_index, edge in enumerate(graph.edges):
        weight_norm = _weight_norm(edge.weight, max_weight)
        coherence = _edge_coherence(theta, edge.source, edge.target)
        is_bridge = _is_bridge(edge.source, edge.target, cfg.community_size)
        fiber_count = _fiber_count(weight_norm, cfg)
        base_width = cfg.yarn_width_min + (cfg.yarn_width_max - cfg.yarn_width_min) * (weight_norm**1.22)
        base_opacity = cfg.yarn_opacity_min + (cfg.yarn_opacity_max - cfg.yarn_opacity_min) * (0.35 * weight_norm + 0.65 * coherence)
        if is_bridge:
            base_opacity *= cfg.bridge_opacity_scale
        color = _mixed_phase_color(theta[edge.source], theta[edge.target], saturation=0.58, value=0.98)
        for fiber_index in range(fiber_count):
            path_d = _yarn_path(edge, edge_index, fiber_index, fiber_count, coords, theta, cfg)
            width = base_width * (0.78 if fiber_count > 1 else 1.0)
            opacity = base_opacity * (0.82 + 0.18 * (fiber_index + 1) / fiber_count)
            dash = ' stroke-dasharray="10 8"' if is_bridge else ""
            start = 0.16 + 0.68 * (edge_index / total_edges)
            opacity_attr = "0" if animated else f"{opacity:.4f}"
            animation = _opacity_animation(opacity, start, cfg.animation_rise_fraction, cfg) if animated else ""
            line = (
                f'<path d="{path_d}" stroke="{color}" stroke-width="{width:.3f}" '
                f'opacity="{opacity_attr}"{dash}>{animation}</path>'
            )
            if is_bridge:
                bridge_parts.append(line)
                bridge_count += 1
            else:
                internal_parts.append(line)
                yarn_count += 1
    internal_parts.append("</g>")
    bridge_parts.append("</g>")
    parts.extend(internal_parts)
    parts.extend(bridge_parts)
    return yarn_count, bridge_count


def _append_knots(
    parts: list[str],
    cfg: MatrixTapestryConfig,
    graph: GraphData,
    coords: np.ndarray,
    theta: np.ndarray,
    max_strength: float,
    *,
    animated: bool,
) -> int:
    parts.append('<g id="node-knot-field" filter="url(#tapestry-soft-glow)">')
    for node, (x, y) in enumerate(coords):
        strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        radius = cfg.knot_radius_min + (cfg.knot_radius_max - cfg.knot_radius_min) * np.sqrt(strength_norm)
        color = _phase_color(theta[node], saturation=0.68, value=0.98)
        ring = _community_color(node // max(cfg.community_size, 1))
        opacity_attr = "0" if animated else "0.94"
        halo_opacity_attr = "0" if animated else "0.105"
        start = 0.82 + 0.10 * node / max(graph.node_count - 1, 1)
        halo_animation = _opacity_animation(0.105, start, 0.06, cfg) if animated else ""
        knot_animation = _opacity_animation(0.94, start, 0.06, cfg) if animated else ""
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius * cfg.knot_halo_scale:.2f}" '
            f'fill="{color}" opacity="{halo_opacity_attr}">{halo_animation}</circle>'
        )
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" '
            f'stroke="{ring}" stroke-width="2.2" opacity="{opacity_attr}">{knot_animation}</circle>'
        )
        stitch_opacity = "0" if animated else "0.72"
        stitch_animation = _opacity_animation(0.72, start, 0.06, cfg) if animated else ""
        parts.append(
            f'<path d="M {x - radius * 0.72:.2f} {y:.2f} Q {x:.2f} {y - radius * 0.34:.2f} {x + radius * 0.72:.2f} {y:.2f}" '
            f'stroke="#fff5e3" stroke-width="1.05" fill="none" opacity="{stitch_opacity}">{stitch_animation}</path>'
        )
        parts.append(
            f'<path d="M {x:.2f} {y - radius * 0.72:.2f} Q {x + radius * 0.34:.2f} {y:.2f} {x:.2f} {y + radius * 0.72:.2f}" '
            f'stroke="#2a2520" stroke-width="0.82" fill="none" opacity="{stitch_opacity}">{stitch_animation}</path>'
        )
    parts.append("</g>")
    return graph.node_count


def _legend(
    cfg: MatrixTapestryConfig,
    graph: GraphData,
    loom_threads: int,
    yarn_count: int,
    bridge_count: int,
    knot_count: int,
) -> list[str]:
    y = cfg.height - 38
    return [
        '<g id="legend">',
        f'<text x="{cfg.left_padding}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="{cfg.muted_text_color}">'
        f'nodes={graph.node_count} | edges={graph.edge_count} | loom threads={loom_threads} | yarn paths={yarn_count} | bridge stitches={bridge_count} | knots={knot_count}'
        "</text>",
        f'<text x="{cfg.width - cfg.right_padding - 540}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="{cfg.muted_text_color}">'
        "row/col=loom, Aij=yarn strength, theta=dye, community=region, bridge=stitch"
        "</text>",
        "</g>",
    ]


def _yarn_path(
    edge: Edge,
    edge_index: int,
    fiber_index: int,
    fiber_count: int,
    coords: np.ndarray,
    theta: np.ndarray,
    cfg: MatrixTapestryConfig,
) -> str:
    p1 = coords[edge.source]
    p2 = coords[edge.target]
    delta = p2 - p1
    dist = max(float(np.linalg.norm(delta)), 1e-9)
    direction = delta / dist
    normal = np.array([-direction[1], direction[0]])
    phase_mid = float(np.angle(np.exp(1j * theta[edge.source]) + np.exp(1j * theta[edge.target])))
    raw = np.sin((edge.source + 1) * 12.9898 + (edge.target + 1) * 78.233 + edge_index * 0.37 + phase_mid)
    bend = raw * cfg.yarn_bend_scale * min(dist, 260.0)
    fiber_offset = (fiber_index - (fiber_count - 1) / 2.0) * cfg.fiber_offset_px
    p1s = p1 + normal * fiber_offset
    p2s = p2 + normal * fiber_offset
    c1 = p1 + direction * dist * 0.34 + normal * (bend + fiber_offset)
    c2 = p1 + direction * dist * 0.68 - normal * (bend * 0.36 - fiber_offset)
    return (
        f"M {p1s[0]:.2f} {p1s[1]:.2f} "
        f"C {c1[0]:.2f} {c1[1]:.2f}, {c2[0]:.2f} {c2[1]:.2f}, {p2s[0]:.2f} {p2s[1]:.2f}"
    )


def _fiber_count(weight_norm: float, cfg: MatrixTapestryConfig) -> int:
    count = 1 + int(np.floor(weight_norm * max(cfg.max_fibers_per_edge - 1, 0) + 0.35))
    return max(1, min(count, max(cfg.max_fibers_per_edge, 1)))


def _community_blocks(node_count: int, community_size: int) -> list[np.ndarray]:
    size = max(int(community_size), 1)
    return [np.arange(start, min(start + size, node_count)) for start in range(0, node_count, size)]


def _principal_angle(coords: np.ndarray) -> float:
    if len(coords) < 2:
        return 0.0
    centered = coords - coords.mean(axis=0)
    cov = centered.T @ centered / max(len(coords) - 1, 1)
    values, vectors = np.linalg.eigh(cov)
    direction = vectors[:, int(np.argmax(values))]
    return float(np.rad2deg(np.arctan2(direction[1], direction[0])))


def _edge_coherence(theta: np.ndarray, i: int, j: int) -> float:
    return float(0.5 + 0.5 * np.cos(float(theta[i] - theta[j])))


def _weight_norm(value: float, max_value: float) -> float:
    return float(max(0.0, min(float(value) / max(float(max_value), 1e-9), 1.0)))


def _is_bridge(i: int, j: int, community_size: int) -> bool:
    size = max(int(community_size), 1)
    return i // size != j // size


def _mixed_phase_color(theta_a: float, theta_b: float, *, saturation: float, value: float) -> str:
    vector = np.exp(1j * float(theta_a)) + np.exp(1j * float(theta_b))
    phase = float(np.angle(vector)) if abs(vector) > 1e-9 else float(theta_a)
    return _phase_color(phase, saturation=saturation, value=value)


def _phase_color(theta: float, *, saturation: float, value: float) -> str:
    hue = (float(theta) % TAU) / TAU
    r, g, b = _hsv_to_rgb(hue, saturation, value)
    return f"#{r:02x}{g:02x}{b:02x}"


def _circular_mean_phase(theta: np.ndarray) -> float:
    if len(theta) == 0:
        return 0.0
    return float(np.mod(np.angle(np.mean(np.exp(1j * theta))), TAU))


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


def _community_color(community_index: int) -> str:
    palette = ["#5f8f4e", "#bc5a46", "#4b7fc0", "#9d68b8", "#b58a35", "#2e8d88"]
    return palette[int(community_index) % len(palette)]


def _opacity_animation(target_opacity: float, start_fraction: float, rise_fraction: float, cfg: MatrixTapestryConfig) -> str:
    duration = f"{cfg.animation_duration_seconds:.2f}s"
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
function replayMatrixTapestry(evt) {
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


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
