from __future__ import annotations

from pathlib import Path

import numpy as np

from .graph_data import GraphData


def _normalize_positions(positions: np.ndarray, width: int, height: int, padding: int) -> np.ndarray:
    pos = np.asarray(positions, dtype=float)
    if pos.size == 0:
        return pos.copy()
    mins = pos.min(axis=0)
    maxs = pos.max(axis=0)
    span = np.maximum(maxs - mins, 1e-9)
    scaled = (pos - mins) / span
    x = padding + scaled[:, 0] * (width - 2 * padding)
    y = padding + (1.0 - scaled[:, 1]) * (height - 2 * padding)
    return np.column_stack([x, y])


def _color_from_value(value: float) -> str:
    value = max(0.0, min(1.0, float(value)))
    r = int(45 + 210 * value)
    g = int(85 + 90 * (1.0 - abs(value - 0.5) * 2.0))
    b = int(170 - 110 * value)
    return f"#{r:02x}{g:02x}{b:02x}"


def render_graph_svg(
    path: str | Path,
    graph: GraphData,
    positions: np.ndarray,
    *,
    title: str,
    node_values: np.ndarray | None = None,
    width: int = 900,
    height: int = 700,
) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    coords = _normalize_positions(positions, width, height, 60)
    if node_values is None:
        values = graph.degrees.astype(float)
        values = values / values.max(initial=1.0)
    else:
        values = np.asarray(node_values, dtype=float)
        span = values.max(initial=0.0) - values.min(initial=0.0)
        values = (values - values.min(initial=0.0)) / max(span, 1e-9)

    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        f'<text x="24" y="34" font-family="Arial, sans-serif" font-size="22" fill="#243042">{_escape(title)}</text>',
        f'<text x="24" y="58" font-family="Arial, sans-serif" font-size="13" fill="#59616f">nodes={graph.node_count}, edges={graph.edge_count}, components={len(graph.components)}</text>',
        '<g stroke-linecap="round">',
    ]
    for edge in graph.edges:
        x1, y1 = coords[edge.source]
        x2, y2 = coords[edge.target]
        width_px = 0.7 + 3.2 * (edge.weight / max_weight)
        opacity = 0.20 + 0.55 * (edge.weight / max_weight)
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#38445a" stroke-width="{width_px:.2f}" opacity="{opacity:.3f}"/>'
        )
    parts.append("</g>")
    parts.append('<g stroke="#ffffff" stroke-width="1.4">')
    degree_max = max(float(graph.degrees.max(initial=1)), 1.0)
    for i, (x, y) in enumerate(coords):
        radius = 7.0 + 8.0 * (float(graph.degrees[i]) / degree_max)
        fill = _color_from_value(float(values[i]))
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{fill}"/>')
    parts.append("</g>")
    parts.append('<g font-family="Arial, sans-serif" font-size="10" fill="#222831" text-anchor="middle">')
    if graph.node_count <= 30:
        for i, (x, y) in enumerate(coords):
            parts.append(f'<text x="{x:.2f}" y="{y + 3:.2f}">{i}</text>')
    parts.append("</g>")
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def render_matrix_heatmap_svg(path: str | Path, matrix: np.ndarray, *, title: str, cell: int = 34) -> None:
    arr = np.asarray(matrix, dtype=float)
    n = arr.shape[0]
    width = max(420, 120 + n * cell)
    height = 120 + n * cell
    max_value = float(arr.max(initial=0.0))
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        f'<text x="24" y="34" font-family="Arial, sans-serif" font-size="22" fill="#243042">{_escape(title)}</text>',
        '<g transform="translate(70,70)">',
    ]
    for i in range(n):
        for j in range(n):
            value = float(arr[i, j]) / max(max_value, 1e-9)
            color = _color_from_value(value)
            parts.append(
                f'<rect x="{j * cell}" y="{i * cell}" width="{cell - 1}" height="{cell - 1}" '
                f'fill="{color}" opacity="{0.18 + 0.82 * value:.3f}"/>'
            )
    parts.append("</g>")
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def render_layout_grid_svg(
    path: str | Path, panels: list[tuple[str, GraphData, np.ndarray]], width: int = 1200,
    *, heading: str = "Traditional Parameter Sweep",
) -> None:
    panel_w = 560
    panel_h = 420
    cols = 2
    rows = (len(panels) + cols - 1) // cols
    total_w = width
    total_h = 110 + rows * panel_h
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">',
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        f'<text x="24" y="36" font-family="Arial, sans-serif" font-size="24" fill="#243042">{_escape(heading)}</text>',
    ]
    for idx, (title, graph, positions) in enumerate(panels):
        col = idx % cols
        row = idx // cols
        ox = 40 + col * panel_w
        oy = 100 + row * panel_h
        coords = _normalize_positions(positions, panel_w - 70, panel_h - 70, 35)
        coords[:, 0] += ox
        coords[:, 1] += oy
        parts.append(f'<text x="{ox}" y="{oy - 18}" font-family="Arial, sans-serif" font-size="16" fill="#243042">{_escape(title)}</text>')
        parts.append(f'<rect x="{ox}" y="{oy}" width="{panel_w - 70}" height="{panel_h - 70}" fill="#ffffff" stroke="#dde2ea"/>')
        for edge in graph.edges:
            x1, y1 = coords[edge.source]
            x2, y2 = coords[edge.target]
            parts.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#566070" stroke-width="1.3" opacity="0.42"/>')
        for i, (x, y) in enumerate(coords):
            color = _color_from_value(float(graph.degrees[i]) / max(float(graph.degrees.max(initial=1)), 1.0))
            parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6.5" fill="{color}" stroke="#ffffff" stroke-width="1"/>')
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def render_layout_animation_svg(
    path: str | Path,
    graph: GraphData,
    frames: list[np.ndarray],
    *,
    title: str,
    width: int = 900,
    height: int = 700,
    duration_seconds: float = 7.0,
) -> None:
    if not frames:
        raise ValueError("frames must not be empty")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    coords_frames = _normalize_animation_frames(frames, width, height, 70)
    values = graph.degrees.astype(float)
    values = values / values.max(initial=1.0)
    degree_max = max(float(graph.degrees.max(initial=1)), 1.0)
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    dur = f"{duration_seconds:.2f}s"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        f'<text x="24" y="34" font-family="Arial, sans-serif" font-size="22" fill="#243042">{_escape(title)}</text>',
        f'<text x="24" y="58" font-family="Arial, sans-serif" font-size="13" fill="#59616f">animated force relaxation, frames={len(frames)}, nodes={graph.node_count}, edges={graph.edge_count}</text>',
        '<g stroke-linecap="round">',
    ]

    for edge in graph.edges:
        width_px = 0.7 + 3.2 * (edge.weight / max_weight)
        opacity = 0.20 + 0.55 * (edge.weight / max_weight)
        x1_values = _frame_values(coords_frames, edge.source, 0)
        y1_values = _frame_values(coords_frames, edge.source, 1)
        x2_values = _frame_values(coords_frames, edge.target, 0)
        y2_values = _frame_values(coords_frames, edge.target, 1)
        x1, y1 = coords_frames[0][edge.source]
        x2, y2 = coords_frames[0][edge.target]
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#38445a" stroke-width="{width_px:.2f}" opacity="{opacity:.3f}">'
            f'<animate attributeName="x1" dur="{dur}" repeatCount="indefinite" values="{x1_values}"/>'
            f'<animate attributeName="y1" dur="{dur}" repeatCount="indefinite" values="{y1_values}"/>'
            f'<animate attributeName="x2" dur="{dur}" repeatCount="indefinite" values="{x2_values}"/>'
            f'<animate attributeName="y2" dur="{dur}" repeatCount="indefinite" values="{y2_values}"/>'
            "</line>"
        )
    parts.append("</g>")

    parts.append('<g stroke="#ffffff" stroke-width="1.4">')
    for i, (x, y) in enumerate(coords_frames[0]):
        radius = 7.0 + 8.0 * (float(graph.degrees[i]) / degree_max)
        fill = _color_from_value(float(values[i]))
        x_values = _frame_values(coords_frames, i, 0)
        y_values = _frame_values(coords_frames, i, 1)
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{fill}">'
            f'<animate attributeName="cx" dur="{dur}" repeatCount="indefinite" values="{x_values}"/>'
            f'<animate attributeName="cy" dur="{dur}" repeatCount="indefinite" values="{y_values}"/>'
            "</circle>"
        )
    parts.append("</g>")

    if graph.node_count <= 30:
        parts.append('<g font-family="Arial, sans-serif" font-size="10" fill="#222831" text-anchor="middle">')
        for i, (x, y) in enumerate(coords_frames[0]):
            x_values = _frame_values(coords_frames, i, 0)
            y_values = ";".join(f"{frame[i, 1] + 3:.2f}" for frame in coords_frames)
            parts.append(
                f'<text x="{x:.2f}" y="{y + 3:.2f}">{i}'
                f'<animate attributeName="x" dur="{dur}" repeatCount="indefinite" values="{x_values}"/>'
                f'<animate attributeName="y" dur="{dur}" repeatCount="indefinite" values="{y_values}"/>'
                "</text>"
            )
        parts.append("</g>")

    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def _normalize_animation_frames(frames: list[np.ndarray], width: int, height: int, padding: int) -> list[np.ndarray]:
    stacked = np.vstack([np.asarray(frame, dtype=float) for frame in frames])
    mins = stacked.min(axis=0)
    maxs = stacked.max(axis=0)
    span = np.maximum(maxs - mins, 1e-9)
    normalized = []
    for frame in frames:
        scaled = (np.asarray(frame, dtype=float) - mins) / span
        x = padding + scaled[:, 0] * (width - 2 * padding)
        y = padding + (1.0 - scaled[:, 1]) * (height - 2 * padding)
        normalized.append(np.column_stack([x, y]))
    return normalized


def _frame_values(coords_frames: list[np.ndarray], node: int, axis: int) -> str:
    return ";".join(f"{frame[node, axis]:.2f}" for frame in coords_frames)


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
