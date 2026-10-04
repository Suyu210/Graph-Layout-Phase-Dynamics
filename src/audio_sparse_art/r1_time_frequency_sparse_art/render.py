from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

import numpy as np

TAU = 2.0 * np.pi


def render_spectrogram_svg(
    path: str | Path,
    matrix: np.ndarray,
    *,
    title: str,
    width: int = 1200,
    height: int = 620,
) -> None:
    values = _downsample_max(np.asarray(matrix, dtype=float), max_rows=180, max_cols=360)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rows, cols = values.shape
    pad_left, pad_top, pad_right, pad_bottom = 70, 70, 36, 58
    cell_w = (width - pad_left - pad_right) / max(cols, 1)
    cell_h = (height - pad_top - pad_bottom) / max(rows, 1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#10141f"/>',
        f'<text x="28" y="36" font-family="Arial, sans-serif" font-size="24" fill="#f2f5f7">{_escape(title)}</text>',
        f'<text x="28" y="58" font-family="Arial, sans-serif" font-size="13" fill="#aab4c3">rows={rows}, frames={cols}, normalized log magnitude</text>',
    ]
    for row in range(rows):
        y = pad_top + (rows - 1 - row) * cell_h
        for col in range(cols):
            value = float(values[row, col])
            if value <= 0.002:
                continue
            x = pad_left + col * cell_w
            parts.append(
                f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(cell_w, 0.65):.2f}" height="{max(cell_h, 0.65):.2f}" '
                f'fill="{_color(value, row / max(rows - 1, 1))}" opacity="{0.18 + 0.82 * min(value, 1.0):.3f}"/>'
            )
    parts.extend(_axis_parts(width, height, pad_left, pad_top, pad_right, pad_bottom, "time", "frequency"))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def render_sparse_matrix_svg(
    path: str | Path,
    sparse: np.ndarray,
    *,
    title: str,
    width: int = 1200,
    height: int = 620,
) -> None:
    values = _downsample_max(np.asarray(sparse, dtype=float), max_rows=180, max_cols=420)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rows, cols = values.shape
    pad_left, pad_top, pad_right, pad_bottom = 70, 70, 36, 58
    cell_w = (width - pad_left - pad_right) / max(cols, 1)
    cell_h = (height - pad_top - pad_bottom) / max(rows, 1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfbf8"/>',
        f'<text x="28" y="36" font-family="Arial, sans-serif" font-size="24" fill="#243042">{_escape(title)}</text>',
        f'<text x="28" y="58" font-family="Arial, sans-serif" font-size="13" fill="#59616f">sparse nonzero entries={int(np.count_nonzero(values))}, rows={rows}, frames={cols}</text>',
        f'<rect x="{pad_left}" y="{pad_top}" width="{width - pad_left - pad_right}" height="{height - pad_top - pad_bottom}" fill="#ffffff" stroke="#d7dde8"/>',
    ]
    nonzero_rows, nonzero_cols = np.nonzero(values > 0.0)
    for row, col in zip(nonzero_rows, nonzero_cols, strict=True):
        value = float(values[row, col])
        x = pad_left + col * cell_w
        y = pad_top + (rows - 1 - row) * cell_h
        parts.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(cell_w, 1.2):.2f}" height="{max(cell_h, 1.2):.2f}" '
            f'fill="{_color(value, row / max(rows - 1, 1))}" opacity="{0.35 + 0.65 * min(value, 1.0):.3f}"/>'
        )
    parts.extend(_axis_parts(width, height, pad_left, pad_top, pad_right, pad_bottom, "time frame", "frequency bin"))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def render_sparse_art_animation_svg(
    path: str | Path,
    sparse: np.ndarray,
    frequencies: np.ndarray,
    times: np.ndarray,
    *,
    title: str,
    width: int = 1000,
    height: int = 760,
    max_frames: int = 96,
    duration_seconds: float = 18.0,
) -> None:
    values = np.asarray(sparse, dtype=float)
    freqs = np.asarray(frequencies, dtype=float)
    t = np.asarray(times, dtype=float)
    if values.ndim != 2:
        raise ValueError("sparse matrix must be 2-D")
    if values.shape[0] != freqs.size or values.shape[1] != t.size:
        raise ValueError("matrix shape must match frequencies and times")

    frame_indices = _sample_columns(values.shape[1], max_frames)
    frame_count = len(frame_indices)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    center_x, center_y = width * 0.50, height * 0.53
    dur = f"{duration_seconds:.2f}s"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#0f1320"/>',
        f'<text x="30" y="38" font-family="Arial, sans-serif" font-size="24" fill="#f4f7fb">{_escape(title)}</text>',
        f'<text x="30" y="62" font-family="Arial, sans-serif" font-size="13" fill="#aab5c6">sparse matrix art, frames={frame_count}</text>',
        '<g opacity="0.22">',
    ]
    for radius in [95, 170, 245, 320]:
        parts.append(f'<circle cx="{center_x:.2f}" cy="{center_y:.2f}" r="{radius}" fill="none" stroke="#59657a" stroke-width="1"/>')
    for angle in np.linspace(-2.55, 2.55, 9):
        x2 = center_x + np.cos(angle) * 350
        y2 = center_y + np.sin(angle) * 350
        parts.append(f'<line x1="{center_x:.2f}" y1="{center_y:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#59657a" stroke-width="0.8"/>')
    parts.append("</g>")

    f_min = float(freqs.min(initial=0.0))
    f_max = float(freqs.max(initial=1.0))
    for display_index, col in enumerate(frame_indices):
        opacity_values, key_times = _opacity_timeline(display_index, frame_count)
        parts.append(
            f'<g opacity="0">'
            f'<animate attributeName="opacity" dur="{dur}" repeatCount="indefinite" '
            f'values="{opacity_values}" keyTimes="{key_times}"/>'
        )
        active_rows = np.nonzero(values[:, col] > 0.0)[0]
        time_norm = display_index / max(frame_count - 1, 1)
        for row in active_rows:
            value = float(values[row, col])
            freq_norm = (float(freqs[row]) - f_min) / max(f_max - f_min, 1e-9)
            angle = -2.55 + 5.10 * freq_norm + 0.22 * np.sin(TAU * time_norm + TAU * freq_norm)
            radius = 105.0 + 250.0 * value + 58.0 * time_norm
            x = center_x + np.cos(angle) * radius
            y = center_y + np.sin(angle) * radius
            color = _color(value, freq_norm)
            dot_radius = 4.0 + 16.0 * value
            parts.append(
                f'<line x1="{center_x:.2f}" y1="{center_y:.2f}" x2="{x:.2f}" y2="{y:.2f}" '
                f'stroke="{color}" stroke-width="{0.7 + 2.2 * value:.2f}" opacity="{0.16 + 0.38 * value:.3f}"/>'
            )
            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{dot_radius:.2f}" fill="{color}" '
                f'opacity="{0.46 + 0.50 * value:.3f}" stroke="#f6f8fb" stroke-width="0.45"/>'
            )
        label = f"{float(t[col]):.2f}s"
        parts.append(
            f'<text x="{center_x:.2f}" y="{height - 36}" text-anchor="middle" '
            f'font-family="Arial, sans-serif" font-size="20" fill="#f4f7fb">{label}</text>'
        )
        parts.append("</g>")
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")


def render_synced_audio_art_html(
    path: str | Path,
    *,
    svg_path: str | Path,
    audio_path: str | Path,
    title: str,
    animation_duration_seconds: float,
) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    svg_text = Path(svg_path).read_text(encoding="utf-8")
    audio_uri = _path_to_uri(audio_path)
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_escape(title)}</title>
  <style>
    :root {{
      color-scheme: dark;
      font-family: Arial, sans-serif;
      background: #0f1320;
      color: #f4f7fb;
    }}
    body {{
      margin: 0;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 14px;
      background: #0f1320;
    }}
    header {{
      width: min(1000px, calc(100vw - 32px));
      margin-top: 18px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    h1 {{
      margin: 0;
      font-size: 22px;
      font-weight: 700;
      letter-spacing: 0;
    }}
    audio {{
      width: 100%;
      height: 38px;
    }}
    .status {{
      min-height: 18px;
      color: #aab5c6;
      font-size: 13px;
    }}
    .stage {{
      width: min(1000px, calc(100vw - 32px));
      margin-bottom: 24px;
    }}
    .stage svg {{
      width: 100%;
      height: auto;
      display: block;
      border: 1px solid #263044;
      background: #0f1320;
    }}
  </style>
</head>
<body>
  <header>
    <h1>{_escape(title)}</h1>
    <audio id="audio" controls preload="metadata" src="{_escape(audio_uri)}"></audio>
    <div id="status" class="status">Use the audio controls to play, pause, or seek. The SVG animation follows the audio time.</div>
  </header>
  <main class="stage" id="stage">
{svg_text}
  </main>
  <script>
    const audio = document.getElementById("audio");
    const statusEl = document.getElementById("status");
    const svg = document.querySelector("#stage svg");
    const animationDuration = {float(animation_duration_seconds):.8f};
    let raf = null;

    function clampTime(seconds) {{
      if (!Number.isFinite(seconds)) return 0;
      return Math.max(0, Math.min(seconds, Math.max(animationDuration - 0.001, 0)));
    }}

    function setSvgTime(seconds) {{
      if (!svg || typeof svg.setCurrentTime !== "function") return;
      try {{
        svg.pauseAnimations();
        svg.setCurrentTime(clampTime(seconds));
      }} catch (error) {{
        statusEl.textContent = "This browser does not expose SVG animation time controls.";
      }}
    }}

    function tick() {{
      setSvgTime(audio.currentTime);
      statusEl.textContent = `${{audio.currentTime.toFixed(2)}}s / ${{Number.isFinite(audio.duration) ? audio.duration.toFixed(2) : animationDuration.toFixed(2)}}s`;
      if (!audio.paused && !audio.ended) {{
        raf = window.requestAnimationFrame(tick);
      }}
    }}

    function startSync() {{
      if (raf !== null) window.cancelAnimationFrame(raf);
      tick();
    }}

    audio.addEventListener("loadedmetadata", () => setSvgTime(audio.currentTime));
    audio.addEventListener("play", startSync);
    audio.addEventListener("pause", () => {{
      if (raf !== null) window.cancelAnimationFrame(raf);
      raf = null;
      setSvgTime(audio.currentTime);
    }});
    audio.addEventListener("seeked", () => setSvgTime(audio.currentTime));
    audio.addEventListener("timeupdate", () => {{
      if (audio.paused) setSvgTime(audio.currentTime);
    }});
    audio.addEventListener("ended", () => setSvgTime(animationDuration));
    if (svg && typeof svg.pauseAnimations === "function") {{
      svg.pauseAnimations();
      setSvgTime(0);
    }}
  </script>
</body>
</html>
"""
    target.write_text(html, encoding="utf-8")


def _sample_columns(column_count: int, max_frames: int) -> list[int]:
    if column_count <= 0:
        return [0]
    if column_count <= max_frames:
        return list(range(column_count))
    return sorted(set(int(round(x)) for x in np.linspace(0, column_count - 1, max_frames)))


def _path_to_uri(path: str | Path) -> str:
    target = Path(path)
    try:
        return target.resolve().as_uri()
    except ValueError:
        return quote(str(target), safe="/:\\")


def _downsample_max(matrix: np.ndarray, *, max_rows: int, max_cols: int) -> np.ndarray:
    values = np.asarray(matrix, dtype=float)
    if values.ndim != 2:
        raise ValueError("matrix must be 2-D")
    rows, cols = values.shape
    if rows <= max_rows and cols <= max_cols:
        return values
    row_edges = np.linspace(0, rows, min(rows, max_rows) + 1, dtype=int)
    col_edges = np.linspace(0, cols, min(cols, max_cols) + 1, dtype=int)
    reduced = np.zeros((len(row_edges) - 1, len(col_edges) - 1), dtype=float)
    for r in range(len(row_edges) - 1):
        r0, r1 = row_edges[r], max(row_edges[r + 1], row_edges[r] + 1)
        for c in range(len(col_edges) - 1):
            c0, c1 = col_edges[c], max(col_edges[c + 1], col_edges[c] + 1)
            reduced[r, c] = float(values[r0:r1, c0:c1].max(initial=0.0))
    return reduced


def _opacity_timeline(index: int, total: int) -> tuple[str, str]:
    if total <= 1:
        return "1;1", "0;1"
    center = index / (total - 1)
    half = 0.62 / total
    left = max(center - half, 0.0)
    right = min(center + half, 1.0)
    return "0;0;1;1;0;0", f"0;{left:.5f};{center:.5f};{right:.5f};{min(right + half, 1.0):.5f};1"


def _axis_parts(
    width: int,
    height: int,
    pad_left: int,
    pad_top: int,
    pad_right: int,
    pad_bottom: int,
    x_label: str,
    y_label: str,
) -> list[str]:
    x2 = width - pad_right
    y2 = height - pad_bottom
    return [
        f'<line x1="{pad_left}" y1="{y2}" x2="{x2}" y2="{y2}" stroke="#8b95a5"/>',
        f'<line x1="{pad_left}" y1="{pad_top}" x2="{pad_left}" y2="{y2}" stroke="#8b95a5"/>',
        f'<text x="{(pad_left + x2) / 2:.2f}" y="{height - 18}" font-family="Arial, sans-serif" font-size="13" fill="#8b95a5" text-anchor="middle">{_escape(x_label)}</text>',
        f'<text x="22" y="{(pad_top + y2) / 2:.2f}" font-family="Arial, sans-serif" font-size="13" fill="#8b95a5" transform="rotate(-90 22 {(pad_top + y2) / 2:.2f})" text-anchor="middle">{_escape(y_label)}</text>',
    ]


def _color(value: float, hue_position: float) -> str:
    value = max(0.0, min(1.0, float(value)))
    hue = max(0.0, min(1.0, float(hue_position)))
    r = int(40 + 185 * value + 30 * (1.0 - hue))
    g = int(70 + 130 * (1.0 - abs(hue - 0.42) * 1.8) + 40 * value)
    b = int(105 + 125 * hue + 45 * value)
    return f"#{max(0, min(r, 255)):02x}{max(0, min(g, 255)):02x}{max(0, min(b, 255)):02x}"


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
