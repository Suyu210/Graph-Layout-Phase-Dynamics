from __future__ import annotations

from pathlib import Path

import numpy as np

from common.graph_data import GraphData

TAU = 2.0 * np.pi
MIN_NODE_RADIUS = 7.0
MAX_NODE_RADIUS = 15.0


def render_phase_graph_svg(
    path: str | Path,
    graph: GraphData,
    positions: np.ndarray,
    theta: np.ndarray,
    *,
    title: str,
    width: int = 900,
    height: int = 700,
    community_size: int = 8,
) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    coords = _normalize_positions(positions, width, height, 60)
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        f'<text x="24" y="34" font-family="Arial, sans-serif" font-size="22" fill="#243042">{_escape(title)}</text>',
        f'<text x="24" y="58" font-family="Arial, sans-serif" font-size="13" fill="#59616f">phase color = Kuramoto theta, node area = sum Aij, edge width = Aij, edge clarity = phase coherence</text>',
        '<g stroke-linecap="round">',
    ]
    for edge in graph.edges:
        x1, y1 = coords[edge.source]
        x2, y2 = coords[edge.target]
        is_bridge = _is_bridge_edge(edge.source, edge.target, community_size)
        width_px = _edge_width(edge.weight, max_weight, is_bridge)
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#ffffff" stroke-width="{_edge_halo_width(width_px):.2f}" opacity="{_edge_halo_opacity(is_bridge):.3f}"/>'
        )
    parts.append("</g>")
    parts.append('<g stroke-linecap="round">')
    for edge in graph.edges:
        x1, y1 = coords[edge.source]
        x2, y2 = coords[edge.target]
        is_bridge = _is_bridge_edge(edge.source, edge.target, community_size)
        width_px = _edge_width(edge.weight, max_weight, is_bridge)
        opacity = _edge_opacity(edge.source, edge.target, theta, is_bridge)
        dash = ' stroke-dasharray="5 5"' if is_bridge else ""
        stroke = "#7a8494" if dash else "#38445a"
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{stroke}" stroke-width="{width_px:.2f}" opacity="{opacity:.3f}"{dash}/>'
        )
    parts.append("</g>")
    parts.append('<g stroke-width="2.1">')
    for i, (x, y) in enumerate(coords):
        radius = _node_radius(graph, i)
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" '
            f'fill="{_phase_color(theta[i])}" stroke="{_community_color(i, community_size)}"/>'
        )
    parts.append("</g></svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def render_phase_animation_svg(
    path: str | Path,
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    *,
    title: str,
    width: int = 980,
    height: int = 840,
    duration_seconds: float = 90.0,
    community_size: int = 8,
    minimal_ui: bool = False,
) -> None:
    if not position_frames or not phase_frames:
        raise ValueError("position_frames and phase_frames must not be empty")
    frame_count = min(len(position_frames), len(phase_frames))
    position_frames = position_frames[:frame_count]
    phase_frames = phase_frames[:frame_count]
    coords_frames = _normalize_animation_frames(
        position_frames,
        width,
        height,
        76,
        top_padding=70 if minimal_ui else 205,
        bottom_padding=30 if minimal_ui else 56,
    )
    dur = f"{duration_seconds:.2f}s"
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    order_values = [_phase_order_parameter(theta) for theta in phase_frames]
    community_values = [_mean_community_order(theta, community_size) for theta in phase_frames]
    scoped = [_edge_scope_coherence(graph, theta, community_size) for theta in phase_frames]
    internal_values = [item[0] for item in scoped]
    bridge_values = [item[1] for item in scoped]
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    anim = _anim_attrs(dur)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" onclick="replayPhaseAnimation(evt)" style="cursor:pointer">',
        _replay_script_svg(),
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        '<g stroke-linecap="round">',
    ]
    if not minimal_ui:
        parts[3:3] = [
            f'<text x="24" y="34" font-family="Arial, sans-serif" font-size="22" fill="#243042">{_escape(title)}</text>',
            f'<text x="24" y="58" font-family="Arial, sans-serif" font-size="12" fill="#59616f">phase fill | size=sumA | ring=family | edge width=Aij | clarity=coherence</text>',
            f'<text x="545" y="58" font-family="Arial, sans-serif" font-size="12" fill="#59616f">C: {community_values[0]:.2f} -> {community_values[-1]:.2f}; bridge: {bridge_values[0]:.2f} -> {bridge_values[-1]:.2f}</text>',
            _phase_legend_svg(24, 82),
            _sync_chart_svg(
                [
                    ("community C(t)", community_values, "#148a62"),
                    ("internal strong edges", internal_values, "#f08a24"),
                    ("bridge edges", bridge_values, "#8b95a5"),
                    ("global R(t)", order_values, "#2f6fed"),
                ],
                390,
                88,
                350,
                54,
                anim,
            ),
        ]
    for edge in graph.edges:
        x1_values = _frame_values(coords_frames, edge.source, 0)
        y1_values = _frame_values(coords_frames, edge.source, 1)
        x2_values = _frame_values(coords_frames, edge.target, 0)
        y2_values = _frame_values(coords_frames, edge.target, 1)
        x1, y1 = coords_frames[0][edge.source]
        x2, y2 = coords_frames[0][edge.target]
        is_bridge = _is_bridge_edge(edge.source, edge.target, community_size)
        width_px = _edge_width(edge.weight, max_weight, is_bridge)
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#ffffff" '
            f'stroke-width="{_edge_halo_width(width_px):.2f}" opacity="{_edge_halo_opacity(is_bridge):.3f}">'
            f'<animate attributeName="x1" {anim} values="{x1_values}"/>'
            f'<animate attributeName="y1" {anim} values="{y1_values}"/>'
            f'<animate attributeName="x2" {anim} values="{x2_values}"/>'
            f'<animate attributeName="y2" {anim} values="{y2_values}"/>'
            "</line>"
        )
    parts.append("</g>")
    parts.append('<g stroke-linecap="round">')
    for edge in graph.edges:
        x1_values = _frame_values(coords_frames, edge.source, 0)
        y1_values = _frame_values(coords_frames, edge.source, 1)
        x2_values = _frame_values(coords_frames, edge.target, 0)
        y2_values = _frame_values(coords_frames, edge.target, 1)
        is_bridge = _is_bridge_edge(edge.source, edge.target, community_size)
        opacity_values = ";".join(f"{_edge_opacity(edge.source, edge.target, theta, is_bridge):.3f}" for theta in phase_frames)
        x1, y1 = coords_frames[0][edge.source]
        x2, y2 = coords_frames[0][edge.target]
        width_px = _edge_width(edge.weight, max_weight, is_bridge)
        dash = ' stroke-dasharray="5 5"' if is_bridge else ""
        stroke = "#7a8494" if is_bridge else "#38445a"
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" '
            f'stroke-width="{width_px:.2f}" opacity="{_edge_opacity(edge.source, edge.target, phase_frames[0], is_bridge):.3f}"{dash}>'
            f'<animate attributeName="x1" {anim} values="{x1_values}"/>'
            f'<animate attributeName="y1" {anim} values="{y1_values}"/>'
            f'<animate attributeName="x2" {anim} values="{x2_values}"/>'
            f'<animate attributeName="y2" {anim} values="{y2_values}"/>'
            f'<animate attributeName="opacity" {anim} values="{opacity_values}"/>'
            "</line>"
        )
    parts.append("</g>")
    parts.append('<g stroke="#ffffff" stroke-width="1.4">')
    for i, (x, y) in enumerate(coords_frames[0]):
        radius = _node_radius(graph, i)
        x_values = _frame_values(coords_frames, i, 0)
        y_values = _frame_values(coords_frames, i, 1)
        color_values = ";".join(_phase_color(theta[i]) for theta in phase_frames)
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{_phase_color(phase_frames[0][i])}" '
            f'stroke="{_community_color(i, community_size)}" stroke-width="2.2">'
            f'<animate attributeName="cx" {anim} values="{x_values}"/>'
            f'<animate attributeName="cy" {anim} values="{y_values}"/>'
            f'<animate attributeName="fill" {anim} values="{color_values}"/>'
            "</circle>"
        )
    parts.append("</g>")
    if not minimal_ui:
        parts.append(_stage_labels_svg(community_values, internal_values, bridge_values, 790, 82, anim))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def render_phase_animation_gif(
    path: str | Path,
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    *,
    title: str,
    width: int = 780,
    height: int = 670,
    duration_seconds: float = 90.0,
    community_size: int = 8,
    max_gif_frames: int = 240,
) -> None:
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:  # pragma: no cover - exercised only when Pillow is absent.
        raise RuntimeError("Pillow is required to render animated GIF output") from exc

    if not position_frames or not phase_frames:
        raise ValueError("position_frames and phase_frames must not be empty")

    frame_count = min(len(position_frames), len(phase_frames))
    if frame_count <= 0:
        raise ValueError("position_frames and phase_frames must not be empty")
    indices = np.linspace(0, frame_count - 1, min(frame_count, max_gif_frames), dtype=int)
    sampled_positions = [position_frames[int(index)] for index in indices]
    sampled_phases = [phase_frames[int(index)] for index in indices]
    coords_frames = _normalize_animation_frames(
        sampled_positions,
        width,
        height,
        54,
        top_padding=165,
        bottom_padding=42,
    )
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    order_values = [_phase_order_parameter(theta) for theta in sampled_phases]
    community_values = [_mean_community_order(theta, community_size) for theta in sampled_phases]
    scoped = [_edge_scope_coherence(graph, theta, community_size) for theta in sampled_phases]
    internal_values = [item[0] for item in scoped]
    bridge_values = [item[1] for item in scoped]
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    frames = []
    for frame_index, (coords, theta) in enumerate(zip(coords_frames, sampled_phases, strict=True)):
        image = Image.new("RGBA", (width, height), "#fbfbf8")
        draw = ImageDraw.Draw(image, "RGBA")
        _draw_gif_header(
            draw,
            title,
            width,
            frame_index,
            len(sampled_phases),
            community_values,
            bridge_values,
            order_values,
            internal_values,
        )
        for edge in graph.edges:
            x1, y1 = coords[edge.source]
            x2, y2 = coords[edge.target]
            is_bridge = _is_bridge_edge(edge.source, edge.target, community_size)
            width_px = _edge_width(edge.weight, max_weight, is_bridge)
            halo_alpha = int(round(255 * _edge_halo_opacity(is_bridge)))
            _draw_gif_line(draw, (x1, y1), (x2, y2), (255, 255, 255, halo_alpha), _edge_halo_width(width_px), is_bridge)

        for edge in graph.edges:
            x1, y1 = coords[edge.source]
            x2, y2 = coords[edge.target]
            is_bridge = _is_bridge_edge(edge.source, edge.target, community_size)
            width_px = _edge_width(edge.weight, max_weight, is_bridge)
            opacity = _edge_opacity(edge.source, edge.target, theta, is_bridge)
            color = (122, 132, 148, int(round(255 * opacity))) if is_bridge else (56, 68, 90, int(round(255 * opacity)))
            _draw_gif_line(draw, (x1, y1), (x2, y2), color, width_px, is_bridge)

        for node_index, (x, y) in enumerate(coords):
            radius = _node_radius(graph, node_index)
            fill = _hex_to_rgba(_phase_color(theta[node_index]), 255)
            outline = _hex_to_rgba(_community_color(node_index, community_size), 255)
            draw.ellipse(
                [x - radius, y - radius, x + radius, y + radius],
                fill=fill,
                outline=(255, 255, 255, 255),
                width=4,
            )
            draw.ellipse(
                [x - radius, y - radius, x + radius, y + radius],
                outline=outline,
                width=2,
            )
        frames.append(image.convert("P", palette=Image.Palette.ADAPTIVE))

    frame_duration_ms = max(20, int(round(duration_seconds * 1000 / max(len(frames), 1))))
    frames[0].save(
        target,
        save_all=True,
        append_images=frames[1:],
        duration=frame_duration_ms,
        disposal=2,
    )


def _edge_width(weight: float, max_weight: float, is_bridge: bool) -> float:
    normalized = max(0.0, min(float(weight) / max(float(max_weight), 1e-9), 1.0))
    width = 0.85 + 4.35 * (normalized**1.35)
    return float(width * 0.72 if is_bridge else width)


def _edge_halo_width(width_px: float) -> float:
    return float(width_px + 2.4)


def _edge_halo_opacity(is_bridge: bool) -> float:
    return 0.46 if is_bridge else 0.64


def _edge_opacity(i: int, j: int, theta: np.ndarray, is_bridge: bool = False) -> float:
    coherence = 0.5 + 0.5 * np.cos(float(theta[i] - theta[j]))
    if is_bridge:
        return float(0.14 + 0.58 * (coherence**1.35))
    return float(0.18 + 0.80 * (coherence**1.35))


def _node_radius(graph: GraphData, node_index: int) -> float:
    strengths = np.asarray(graph.weighted_degrees, dtype=float)
    if strengths.size == 0:
        return MIN_NODE_RADIUS
    max_strength = max(float(strengths.max(initial=0.0)), 1e-9)
    normalized = max(0.0, min(float(strengths[node_index]) / max_strength, 1.0))
    radius_squared = MIN_NODE_RADIUS**2 + normalized * (MAX_NODE_RADIUS**2 - MIN_NODE_RADIUS**2)
    return float(np.sqrt(radius_squared))


def _phase_order_parameter(theta: np.ndarray) -> float:
    return float(abs(np.mean(np.exp(1j * theta))))


def _mean_community_order(theta: np.ndarray, community_size: int) -> float:
    values = [_phase_order_parameter(theta[start : min(start + max(community_size, 1), len(theta))]) for start in range(0, len(theta), max(community_size, 1))]
    return float(np.mean(values)) if values else 0.0


def _edge_scope_coherence(graph: GraphData, theta: np.ndarray, community_size: int) -> tuple[float, float]:
    internal_total = 0.0
    internal_weight = 0.0
    bridge_total = 0.0
    bridge_weight = 0.0
    for edge in graph.edges:
        coherence = 0.5 + 0.5 * np.cos(float(theta[edge.source] - theta[edge.target]))
        if _is_bridge_edge(edge.source, edge.target, community_size):
            bridge_total += edge.weight * coherence
            bridge_weight += edge.weight
        else:
            internal_total += edge.weight * coherence
            internal_weight += edge.weight
    internal = internal_total / max(internal_weight, 1e-9)
    bridge = bridge_total / max(bridge_weight, 1e-9)
    return float(internal), float(bridge)


def _is_bridge_edge(i: int, j: int, community_size: int) -> bool:
    size = max(int(community_size), 1)
    return i // size != j // size


def _community_color(node_index: int, community_size: int) -> str:
    palette = ["#3b6fb6", "#c45a4a", "#5f8f4e", "#8d62b8", "#b5862f", "#2f8a88"]
    return palette[(node_index // max(int(community_size), 1)) % len(palette)]


def _phase_color(theta: float) -> str:
    hue = (float(theta) % TAU) / TAU
    r, g, b = _hsv_to_rgb(hue, 0.72, 0.93)
    return f"#{r:02x}{g:02x}{b:02x}"


def _hsv_to_rgb(h: float, s: float, v: float) -> tuple[int, int, int]:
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
    return tuple(int(round(channel * 255)) for channel in rgb)


def _normalize_positions(positions: np.ndarray, width: int, height: int, padding: int) -> np.ndarray:
    pos = np.asarray(positions, dtype=float)
    mins = pos.min(axis=0)
    maxs = pos.max(axis=0)
    span = np.maximum(maxs - mins, 1e-9)
    scaled = (pos - mins) / span
    x = padding + scaled[:, 0] * (width - 2 * padding)
    y = padding + (1.0 - scaled[:, 1]) * (height - 2 * padding)
    return np.column_stack([x, y])


def _normalize_animation_frames(
    frames: list[np.ndarray],
    width: int,
    height: int,
    padding: int,
    *,
    top_padding: int | None = None,
    bottom_padding: int | None = None,
    left_padding: int | None = None,
    right_padding: int | None = None,
) -> list[np.ndarray]:
    stacked = np.vstack([np.asarray(frame, dtype=float) for frame in frames])
    mins = stacked.min(axis=0)
    maxs = stacked.max(axis=0)
    span = np.maximum(maxs - mins, 1e-9)
    left = padding if left_padding is None else left_padding
    right = padding if right_padding is None else right_padding
    top = padding if top_padding is None else top_padding
    bottom = padding if bottom_padding is None else bottom_padding
    normalized = []
    for frame in frames:
        scaled = (np.asarray(frame, dtype=float) - mins) / span
        x = left + scaled[:, 0] * (width - left - right)
        y = top + (1.0 - scaled[:, 1]) * (height - top - bottom)
        normalized.append(np.column_stack([x, y]))
    return normalized


def _frame_values(coords_frames: list[np.ndarray], node: int, axis: int) -> str:
    return ";".join(f"{frame[node, axis]:.2f}" for frame in coords_frames)


def _phase_legend_svg(x: int, y: int) -> str:
    swatches = []
    swatch_count = 36
    swatch_width = 5
    for i in range(swatch_count):
        color = _phase_color(TAU * i / swatch_count)
        swatches.append(
            f'<rect x="{x + i * swatch_width}" y="{y}" width="{swatch_width}" height="12" fill="{color}"/>'
        )
    return "\n".join(
        [
            f'<text x="{x}" y="{y - 7}" font-family="Arial, sans-serif" font-size="11" fill="#59616f">phase hue</text>',
            *swatches,
            f'<text x="{x}" y="{y + 29}" font-family="Arial, sans-serif" font-size="11" fill="#59616f">fill=theta, ring=family</text>',
        ]
    )


def _sync_chart_svg(
    series: list[tuple[str, list[float], str]], x: int, y: int, width: int, height: int, anim: str
) -> str:
    if not series or not series[0][1]:
        return ""
    values = series[0][1]
    if len(values) == 1:
        xs = [x]
    else:
        xs = [x + width * i / (len(values) - 1) for i in range(len(values))]
    cursor_values = ";".join(f"{px:.2f}" for px in xs)
    polylines = [
        f'<polyline points="{_series_points(xs, item_values, y, height)}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>'
        for _label, item_values, color in series
    ]
    legend_items = []
    legend_x = x
    legend_y = y + height + 18
    for label, _item_values, color in series:
        legend_items.append(f'<line x1="{legend_x}" y1="{legend_y}" x2="{legend_x + 16}" y2="{legend_y}" stroke="{color}" stroke-width="2.4"/>')
        legend_items.append(f'<text x="{legend_x + 20}" y="{legend_y + 4}" font-family="Arial, sans-serif" font-size="10" fill="#59616f">{_escape(label)}</text>')
        legend_x += 112
    return "\n".join(
        [
            f'<text x="{x}" y="{y - 7}" font-family="Arial, sans-serif" font-size="11" fill="#59616f">local sync curves</text>',
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="#ffffff" stroke="#c7ced8" stroke-width="1"/>',
            f'<line x1="{x}" y1="{y + height:.2f}" x2="{x + width}" y2="{y + height:.2f}" stroke="#d8dde6" stroke-width="1"/>',
            f'<line x1="{x}" y1="{y:.2f}" x2="{x + width}" y2="{y:.2f}" stroke="#d8dde6" stroke-width="1"/>',
            *polylines,
            f'<line x1="{xs[0]:.2f}" y1="{y}" x2="{xs[0]:.2f}" y2="{y + height}" stroke="#ef476f" stroke-width="2.1" opacity="0.85">'
            f'<animate attributeName="x1" {anim} values="{cursor_values}"/>'
            f'<animate attributeName="x2" {anim} values="{cursor_values}"/>'
            "</line>",
            f'<text x="{x + width + 8}" y="{y + height + 1}" font-family="Arial, sans-serif" font-size="10" fill="#59616f">0</text>',
            f'<text x="{x + width + 8}" y="{y + 4}" font-family="Arial, sans-serif" font-size="10" fill="#59616f">1</text>',
            *legend_items,
        ]
    )


def _series_points(xs: list[float], values: list[float], y: int, height: int) -> str:
    return " ".join(f"{px:.2f},{(y + height - value * height):.2f}" for px, value in zip(xs, values, strict=True))


def _stage_labels_svg(
    community_values: list[float], internal_values: list[float], bridge_values: list[float], x: int, y: int, anim: str
) -> str:
    if not community_values:
        return ""
    t_mid = _threshold_time(community_values, 0.55)
    t_late = _threshold_time(internal_values, 0.76)
    mid_start = max(0.0, t_mid - 0.04)
    mid_end = min(1.0, t_late + 0.08)
    late_start = max(0.0, t_late - 0.04)
    final_gap = internal_values[-1] - bridge_values[-1] if bridge_values else 0.0
    return "\n".join(
        [
            f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="12" fill="#59616f">stage</text>',
            _animated_label(x, y + 22, "random", "1;1;0.18;0.18", f"0;{mid_start:.5f};{t_mid:.5f};1", anim, "#8a4baf"),
            _animated_label(x, y + 43, "family sync", "0.18;1;1;0.18", f"0;{mid_start:.5f};{mid_end:.5f};1", anim, "#f08a24"),
            _animated_label(x, y + 64, "bridge lag", "0.18;0.18;1;1", f"0;{late_start:.5f};{t_late:.5f};1", anim, "#148a62"),
            f'<text x="{x}" y="{y + 86}" font-family="Arial, sans-serif" font-size="11" fill="#59616f">gap={final_gap:.3f}</text>',
        ]
    )


def _animated_label(x: int, y: int, text: str, values: str, key_times: str, anim: str, color: str) -> str:
    return (
        f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="15" font-weight="700" fill="{color}" opacity="1">'
        f'{_escape(text)}'
        f'<animate attributeName="opacity" {anim} values="{values}" keyTimes="{key_times}"/>'
        "</text>"
    )


def _threshold_time(values: list[float], threshold: float) -> float:
    if len(values) <= 1:
        return 1.0
    for index, value in enumerate(values):
        if value >= threshold:
            return index / (len(values) - 1)
    return 1.0


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _anim_attrs(dur: str) -> str:
    return f'dur="{dur}" repeatCount="1" fill="freeze"'


def _replay_script_svg() -> str:
    return """<script><![CDATA[
function replayPhaseAnimation(evt) {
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


def _draw_gif_header(
    draw,
    title: str,
    width: int,
    frame_index: int,
    frame_count: int,
    community_values: list[float],
    bridge_values: list[float],
    order_values: list[float],
    internal_values: list[float],
) -> None:
    title_font = _gif_font(20)
    small_font = _gif_font(12)
    tiny_font = _gif_font(10)
    draw.text((18, 10), title, fill="#243042", font=title_font)
    draw.text((18, 40), "phase fill | size=sumA | ring=family | edge width=Aij | clarity=coherence", fill="#59616f", font=small_font)
    draw.text(
        (width - 250, 40),
        f"C: {community_values[0]:.2f} -> {community_values[-1]:.2f}; bridge: {bridge_values[0]:.2f} -> {bridge_values[-1]:.2f}",
        fill="#59616f",
        font=small_font,
    )
    _draw_gif_phase_legend(draw, 18, 66, tiny_font)
    _draw_gif_sync_chart(
        draw,
        [
            ("C", community_values, "#148a62"),
            ("internal", internal_values, "#f08a24"),
            ("bridge", bridge_values, "#8b95a5"),
            ("R", order_values, "#2f6fed"),
        ],
        x=300,
        y=72,
        width=280,
        height=46,
        frame_index=frame_index,
    )
    stage = _gif_stage_label(frame_index / max(frame_count - 1, 1), community_values, internal_values)
    draw.text((width - 126, 78), "stage", fill="#59616f", font=small_font)
    draw.text((width - 126, 98), stage, fill="#148a62" if stage == "bridge lag" else "#f08a24", font=_gif_font(15))


def _draw_gif_phase_legend(draw, x: int, y: int, font) -> None:
    draw.text((x, y - 15), "phase hue", fill="#59616f", font=font)
    swatch_count = 36
    swatch_width = 5
    for index in range(swatch_count):
        color = _hex_to_rgba(_phase_color(TAU * index / swatch_count), 255)
        draw.rectangle([x + index * swatch_width, y, x + (index + 1) * swatch_width, y + 11], fill=color)
    draw.text((x, y + 20), "fill=theta, ring=family", fill="#59616f", font=font)


def _draw_gif_sync_chart(draw, series, x: int, y: int, width: int, height: int, frame_index: int) -> None:
    draw.rectangle([x, y, x + width, y + height], fill=(255, 255, 255, 255), outline="#c7ced8")
    for _label, values, color in series:
        points = []
        for index, value in enumerate(values):
            px = x + width * index / max(len(values) - 1, 1)
            py = y + height - max(0.0, min(1.0, value)) * height
            points.append((px, py))
        if len(points) > 1:
            draw.line(points, fill=_hex_to_rgba(color, 230), width=2)
    cursor_x = x + width * frame_index / max(len(series[0][1]) - 1, 1)
    draw.line([(cursor_x, y), (cursor_x, y + height)], fill=(239, 71, 111, 220), width=2)


def _gif_stage_label(fraction: float, community_values: list[float], internal_values: list[float]) -> str:
    t_mid = _threshold_time(community_values, 0.55)
    t_late = _threshold_time(internal_values, 0.76)
    if fraction < t_mid:
        return "random"
    if fraction < t_late:
        return "family sync"
    return "bridge lag"


def _draw_gif_line(draw, p1: tuple[float, float], p2: tuple[float, float], fill: tuple[int, int, int, int], width: float, dashed: bool) -> None:
    line_width = max(1, int(round(width)))
    if not dashed:
        draw.line([p1, p2], fill=fill, width=line_width)
        return
    x1, y1 = p1
    x2, y2 = p2
    dx = x2 - x1
    dy = y2 - y1
    distance = float(np.hypot(dx, dy))
    if distance <= 1e-9:
        return
    dash = 8.0
    gap = 7.0
    step = dash + gap
    cursor = 0.0
    while cursor < distance:
        start = cursor / distance
        end = min(cursor + dash, distance) / distance
        draw.line(
            [(x1 + dx * start, y1 + dy * start), (x1 + dx * end, y1 + dy * end)],
            fill=fill,
            width=line_width,
        )
        cursor += step


def _hex_to_rgba(hex_color: str, alpha: int) -> tuple[int, int, int, int]:
    value = hex_color.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), alpha)


def _gif_font(size: int):
    from PIL import ImageFont

    for name in ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size=size)
        except OSError:
            continue
    return ImageFont.load_default()
