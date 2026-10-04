from __future__ import annotations

import base64
import os
from pathlib import Path
from urllib.parse import quote

import numpy as np

from common.graph_data import GraphData
from .audio_features import AudioEnvelope, ResampledAudioEnvelope, resample_audio_envelope
from .config import AudioDrivenLongExposureConfig
from ..poster import (
    _background_grid,
    _community_color,
    _edge_coherence,
    _edge_opacity,
    _escape,
    _is_bridge,
    _mixed_phase_color,
    _normalize_frames,
    _opacity_animation,
    _phase_color,
    _progress,
    _sample_indices,
    _validated_frames,
    _weight_norm,
)


def render_audio_driven_long_exposure_poster_svg(
    path: str | Path,
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    audio_envelope: AudioEnvelope,
    *,
    title: str,
    subtitle: str,
    config: AudioDrivenLongExposureConfig | None = None,
) -> dict[str, int | float]:
    cfg = config or AudioDrivenLongExposureConfig()
    frames, phases = _validated_frames(graph, position_frames, phase_frames)
    sampled_indices = _sample_indices(len(frames), cfg.exposure_sample_count)
    sampled_positions = [frames[index] for index in sampled_indices]
    sampled_phases = [phases[index] for index in sampled_indices]
    coords_frames = _normalize_frames(sampled_positions, cfg)
    audio = _visual_audio(resample_audio_envelope(audio_envelope, len(coords_frames)), cfg)
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    max_strength = max(float(np.max(graph.weighted_degrees)) if graph.node_count else 0.0, 1e-9)

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    parts: list[str] = _svg_header(
        cfg,
        title=title,
        subtitle=subtitle,
        description="audio drives exposure brightness, pulse halo and fine shimmer; graph geometry remains unchanged",
        root_attributes="",
    )
    parts.append('<g id="audio-driven-edge-exposure" stroke-linecap="round" fill="none">')
    edge_segments = 0
    for frame_index in range(0, len(coords_frames), max(cfg.edge_sample_stride, 1)):
        coords = coords_frames[frame_index]
        theta = sampled_phases[frame_index]
        progress = _progress(frame_index, len(coords_frames))
        for edge in graph.edges:
            bridge = _is_bridge(edge.source, edge.target, cfg.community_size)
            coherence = _edge_coherence(theta, edge.source, edge.target)
            weight_norm = _weight_norm(edge.weight, max_weight)
            opacity = _audio_edge_opacity(cfg, audio, frame_index, progress, weight_norm, coherence, bridge)
            if opacity <= 0.002:
                continue
            x1, y1 = coords[edge.source]
            x2, y2 = coords[edge.target]
            width = _audio_edge_width(cfg, weight_norm, audio.high_energy[frame_index])
            color = _mixed_phase_color(theta[edge.source], theta[edge.target], saturation=0.58, value=0.99)
            dash = ' stroke-dasharray="7 10"' if bridge else ""
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width:.3f}" opacity="{opacity:.4f}"{dash}/>'
            )
            edge_segments += 1
    parts.append("</g>")

    parts.append('<g id="audio-driven-node-trails" stroke-linecap="round" fill="none">')
    node_segments = 0
    for node in range(graph.node_count):
        strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        width = cfg.trail_width_min + (cfg.trail_width_max - cfg.trail_width_min) * np.sqrt(strength_norm)
        for index in range(len(coords_frames) - 1):
            progress = _progress(index, len(coords_frames) - 1)
            x1, y1 = coords_frames[index][node]
            x2, y2 = coords_frames[index + 1][node]
            phase = sampled_phases[index][node]
            base = cfg.trail_opacity_min + (cfg.trail_opacity_max - cfg.trail_opacity_min) * (progress**1.45)
            exposure = 0.58 + cfg.audio_overall_opacity_gain * audio.overall_energy[index] + 0.32 * audio.mid_energy[index]
            exposure += 0.34 * audio.pulse[index]
            opacity = float(np.clip(base * exposure, 0.0, 0.42))
            color = _phase_color(phase, saturation=0.78, value=1.0)
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width:.3f}" opacity="{opacity:.4f}"/>'
            )
            node_segments += 1
    parts.append("</g>")

    pulse_halos = 0
    if cfg.show_pulse_halos_in_poster:
        pulse_halos = _append_pulse_halos(parts, graph, coords_frames, sampled_phases, audio, max_strength, cfg, animated=False)
    shimmer_points = _append_shimmer_points(parts, graph, coords_frames, sampled_phases, audio, max_strength, cfg, animated=False)
    coherence_glow_elements = _append_coherence_glow(
        parts, graph, coords_frames, sampled_phases, max_strength, cfg, animated=False
    )
    _append_final_state(parts, graph, coords_frames[-1], sampled_phases[-1], max_weight, max_strength, cfg)
    if cfg.show_energy_ribbon:
        parts.extend(_energy_ribbon(cfg, audio))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")

    return {
        "frame_count": len(frames),
        "sampled_frame_count": len(sampled_indices),
        "node_trail_segments": node_segments,
        "edge_exposure_segments": edge_segments,
        "pulse_halos": pulse_halos,
        "shimmer_points": shimmer_points,
        "coherence_glow_elements": coherence_glow_elements,
        "audio_duration_seconds": audio_envelope.duration_seconds,
        "audio_time_frames": audio_envelope.time_frames,
        "audio_sparse_density": audio_envelope.sparse_density,
        "svg_width": cfg.width,
        "svg_height": cfg.height,
    }


def render_audio_driven_long_exposure_animation_svg(
    path: str | Path,
    graph: GraphData,
    position_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    audio_envelope: AudioEnvelope,
    *,
    title: str,
    subtitle: str,
    config: AudioDrivenLongExposureConfig | None = None,
) -> dict[str, int | float]:
    cfg = config or AudioDrivenLongExposureConfig()
    frames, phases = _validated_frames(graph, position_frames, phase_frames)
    sampled_indices = _sample_indices(len(frames), cfg.exposure_sample_count)
    sampled_positions = [frames[index] for index in sampled_indices]
    sampled_phases = [phases[index] for index in sampled_indices]
    coords_frames = _normalize_frames(sampled_positions, cfg)
    audio = _visual_audio(resample_audio_envelope(audio_envelope, len(coords_frames)), cfg)
    max_weight = max((edge.weight for edge in graph.edges), default=1.0)
    max_strength = max(float(np.max(graph.weighted_degrees)) if graph.node_count else 0.0, 1e-9)
    duration = f"{max(audio_envelope.duration_seconds, 0.001):.3f}s"

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    parts: list[str] = _svg_header(
        cfg,
        title=title,
        subtitle=subtitle,
        description="synced build-up | audio energy brightens exposure; click to replay standalone SVG",
        root_attributes=' onclick="replayAudioDriven(evt)" style="cursor:pointer"',
    )
    parts.insert(1, _replay_script())

    parts.append('<g id="animated-audio-driven-edge-exposure" stroke-linecap="round" fill="none">')
    edge_segments = 0
    for frame_index in range(0, len(coords_frames), max(cfg.edge_sample_stride, 1)):
        coords = coords_frames[frame_index]
        theta = sampled_phases[frame_index]
        progress = _progress(frame_index, len(coords_frames))
        for edge in graph.edges:
            bridge = _is_bridge(edge.source, edge.target, cfg.community_size)
            coherence = _edge_coherence(theta, edge.source, edge.target)
            weight_norm = _weight_norm(edge.weight, max_weight)
            opacity = _audio_edge_opacity(cfg, audio, frame_index, progress, weight_norm, coherence, bridge)
            if opacity <= 0.002:
                continue
            x1, y1 = coords[edge.source]
            x2, y2 = coords[edge.target]
            width = _audio_edge_width(cfg, weight_norm, audio.high_energy[frame_index])
            color = _mixed_phase_color(theta[edge.source], theta[edge.target], saturation=0.58, value=0.99)
            start = 0.02 + progress * 0.80
            dash = ' stroke-dasharray="7 10"' if bridge else ""
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width:.3f}" opacity="0"{dash}>'
                f'{_audio_layer_animation(cfg, opacity, start, cfg.animation_exposure_rise_fraction, duration)}'
                "</line>"
            )
            edge_segments += 1
    parts.append("</g>")

    parts.append('<g id="animated-audio-driven-node-trails" stroke-linecap="round" fill="none">')
    node_segments = 0
    for node in range(graph.node_count):
        strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        width = cfg.trail_width_min + (cfg.trail_width_max - cfg.trail_width_min) * np.sqrt(strength_norm)
        for index in range(len(coords_frames) - 1):
            progress = _progress(index, len(coords_frames) - 1)
            x1, y1 = coords_frames[index][node]
            x2, y2 = coords_frames[index + 1][node]
            phase = sampled_phases[index][node]
            base = cfg.trail_opacity_min + (cfg.trail_opacity_max - cfg.trail_opacity_min) * (progress**1.45)
            exposure = 0.58 + cfg.audio_overall_opacity_gain * audio.overall_energy[index] + 0.32 * audio.mid_energy[index]
            exposure += 0.34 * audio.pulse[index]
            opacity = float(np.clip(base * exposure, 0.0, 0.42))
            color = _phase_color(phase, saturation=0.78, value=1.0)
            start = 0.01 + progress * 0.82
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{width:.3f}" opacity="0">'
                f'{_audio_layer_animation(cfg, opacity, start, cfg.animation_exposure_rise_fraction, duration)}'
                "</line>"
            )
            node_segments += 1
    parts.append("</g>")

    pulse_halos = _append_pulse_halos(parts, graph, coords_frames, sampled_phases, audio, max_strength, cfg, animated=True, duration=duration)
    shimmer_points = _append_shimmer_points(parts, graph, coords_frames, sampled_phases, audio, max_strength, cfg, animated=True, duration=duration)
    live_elements = 0
    if cfg.live_layer_enabled:
        live_elements = _append_live_expressive_layer(
            parts,
            graph,
            coords_frames,
            sampled_phases,
            audio,
            max_weight,
            max_strength,
            cfg,
            duration=duration,
        )
    coherence_glow_elements = _append_coherence_glow(
        parts,
        graph,
        coords_frames,
        sampled_phases,
        max_strength,
        cfg,
        animated=True,
        duration=duration,
    )
    _append_final_state(parts, graph, coords_frames[-1], sampled_phases[-1], max_weight, max_strength, cfg, animated=True, duration=duration)
    if cfg.show_energy_ribbon:
        parts.extend(_energy_ribbon(cfg, audio))
    parts.append("</svg>")
    target.write_text("\n".join(parts), encoding="utf-8")

    return {
        "frame_count": len(frames),
        "sampled_frame_count": len(sampled_indices),
        "node_trail_segments": node_segments,
        "edge_exposure_segments": edge_segments,
        "pulse_halos": pulse_halos,
        "shimmer_points": shimmer_points,
        "live_expressive_elements": live_elements,
        "coherence_glow_elements": coherence_glow_elements,
        "audio_duration_seconds": audio_envelope.duration_seconds,
        "animation_duration_seconds": audio_envelope.duration_seconds,
        "svg_width": cfg.width,
        "svg_height": cfg.height,
    }


def write_audio_synced_player_html(
    path: str | Path,
    svg_path: str | Path,
    audio_path: str | Path,
    *,
    title: str,
    audio_duration_seconds: float,
    mode: str = "scientific",
    audio_none_end_state: bool = False,
    audio_source_mode: str = "absolute",
) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    svg_text = Path(svg_path).read_text(encoding="utf-8")
    audio_uri = _audio_source_uri(audio_path, target, audio_source_mode)
    safe_title = _escape(title)
    safe_mode = _escape(mode)
    end_label = "Audio=None final state" if audio_none_end_state else "full exposure final state"
    target.write_text(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_title}</title>
  <style>
    html, body {{
      margin: 0;
      min-height: 100%;
      background: #12110f;
      color: #f4efe5;
      font-family: "Segoe UI", Arial, sans-serif;
    }}
    body {{
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
      padding: 10px;
      box-sizing: border-box;
    }}
    .stage {{
      width: min(calc(100vw - 20px), 1400px);
      line-height: 0;
    }}
    .stage svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .controls {{
      width: min(100vw - 20px, 1400px);
      display: grid;
      grid-template-columns: auto 1fr auto;
      gap: 12px;
      align-items: center;
      color: #b9b0a3;
      font-size: 13px;
      background: rgba(244, 239, 229, 0.08);
      border: 1px solid rgba(244, 239, 229, 0.18);
      border-radius: 8px;
      padding: 10px 12px;
      box-sizing: border-box;
    }}
    button {{
      appearance: none;
      border: 1px solid rgba(244, 239, 229, 0.28);
      border-radius: 6px;
      background: #f4efe5;
      color: #12110f;
      font-weight: 700;
      min-width: 78px;
      height: 36px;
      cursor: pointer;
    }}
    button:focus-visible,
    input:focus-visible {{
      outline: 2px solid #e9a84f;
      outline-offset: 2px;
    }}
    .scrubber {{
      display: grid;
      grid-template-rows: auto auto;
      gap: 6px;
      min-width: 0;
    }}
    input[type="range"] {{
      width: 100%;
      accent-color: #e9a84f;
      cursor: pointer;
    }}
    .readout {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      line-height: 1.3;
    }}
    .time {{
      color: #f4efe5;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }}
    .status {{
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      text-align: right;
    }}
    .side {{
      display: grid;
      gap: 6px;
      min-width: 170px;
    }}
    .volume {{
      display: grid;
      grid-template-columns: auto 1fr;
      gap: 8px;
      align-items: center;
      white-space: nowrap;
    }}
    .native-audio {{
      width: 100%;
      height: 30px;
    }}
    .hint {{
      width: min(100vw - 20px, 1400px);
      color: #8f887e;
      font-size: 12px;
      line-height: 1.4;
      text-align: left;
    }}
    @media (max-width: 760px) {{
      .controls {{
        grid-template-columns: 1fr;
      }}
      .side {{
        min-width: 0;
      }}
      .status {{
        text-align: left;
      }}
    }}
  </style>
</head>
<body>
  <div class="stage">
{svg_text}
  </div>
  <div class="controls">
    <button id="playPause" type="button">Play</button>
    <div class="scrubber">
      <input id="progress" type="range" min="0" max="{max(float(audio_duration_seconds), 0.001):.6f}" step="0.05" value="0" aria-label="Playback progress">
      <div class="readout">
        <span id="timeLabel" class="time">00:00 / 00:00</span>
        <span id="status" class="status">mode {safe_mode} | {end_label} | duration {audio_duration_seconds:.2f}s</span>
      </div>
    </div>
    <div class="side">
      <label class="volume">Volume <input id="volume" type="range" min="0" max="1" step="0.01" value="1" aria-label="Volume"></label>
      <audio id="audio" class="native-audio" controls preload="auto">
        <source src="{audio_uri}" type="audio/wav">
      </audio>
    </div>
  </div>
  <div class="hint">Open this file in Chrome or Edge. Use Play/Pause or drag the progress bar; the SVG artwork and audio time stay synchronized.</div>
  <script>
    const audio = document.getElementById("audio");
    const svg = document.querySelector("svg");
    const playPause = document.getElementById("playPause");
    const progress = document.getElementById("progress");
    const volume = document.getElementById("volume");
    const timeLabel = document.getElementById("timeLabel");
    const status = document.getElementById("status");
    const visualDuration = {max(float(audio_duration_seconds), 0.001):.6f};
    const audioNoneEndState = {str(bool(audio_none_end_state)).lower()};
    const modeLabel = "{safe_mode}";
    let isSeeking = false;

    function formatTime(seconds) {{
      const total = Math.max(0, Number(seconds) || 0);
      const minutes = Math.floor(total / 60);
      const secs = Math.floor(total % 60);
      return `${{minutes.toString().padStart(2, "0")}}:${{secs.toString().padStart(2, "0")}}`;
    }}

    function setSvgTime(seconds) {{
      if (!svg || typeof svg.setCurrentTime !== "function") return;
      const t = Math.max(0, Math.min(Number(seconds) || 0, visualDuration));
      try {{ svg.setCurrentTime(t); }} catch (error) {{}}
    }}

    function updateUi(seconds) {{
      const current = Math.max(0, Math.min(Number(seconds) || 0, visualDuration));
      if (progress && !isSeeking) {{
        progress.value = current.toFixed(2);
      }}
      if (timeLabel) {{
        timeLabel.textContent = `${{formatTime(current)}} / ${{formatTime(visualDuration)}}`;
      }}
      if (status) {{
        status.textContent = `mode ${{modeLabel}} | ${{current.toFixed(1)}} / ${{visualDuration.toFixed(1)}}s`;
      }}
    }}

    function syncToAudio() {{
      const current = Math.min(audio.currentTime || 0, visualDuration);
      setSvgTime(current);
      updateUi(current);
    }}

    function pauseSvg() {{
      if (svg && typeof svg.pauseAnimations === "function") {{
        try {{ svg.pauseAnimations(); }} catch (error) {{}}
      }}
      if (playPause) playPause.textContent = "Play";
    }}

    function playSvg() {{
      if (svg && typeof svg.unpauseAnimations === "function") {{
        try {{ svg.unpauseAnimations(); }} catch (error) {{}}
      }}
      if (playPause) playPause.textContent = "Pause";
    }}

    window.addEventListener("load", () => {{
      pauseSvg();
      setSvgTime(0);
      updateUi(0);
    }});
    if (playPause) {{
      playPause.addEventListener("click", () => {{
        if (audio.paused) {{
          audio.play().catch(() => {{
            if (status) status.textContent = "Audio could not start. Try the native audio control.";
          }});
        }} else {{
          audio.pause();
        }}
      }});
    }}
    if (progress) {{
      progress.addEventListener("input", () => {{
        isSeeking = true;
        const t = Number(progress.value) || 0;
        audio.currentTime = Math.max(0, Math.min(t, visualDuration));
        setSvgTime(audio.currentTime);
        updateUi(audio.currentTime);
      }});
      progress.addEventListener("change", () => {{
        isSeeking = false;
        syncToAudio();
      }});
      progress.addEventListener("pointerdown", () => {{ isSeeking = true; }});
      progress.addEventListener("pointerup", () => {{
        isSeeking = false;
        syncToAudio();
      }});
    }}
    if (volume) {{
      volume.addEventListener("input", () => {{
        audio.volume = Math.max(0, Math.min(Number(volume.value) || 0, 1));
      }});
    }}
    audio.addEventListener("play", () => {{
      syncToAudio();
      playSvg();
    }});
    audio.addEventListener("pause", pauseSvg);
    audio.addEventListener("timeupdate", syncToAudio);
    audio.addEventListener("seeking", syncToAudio);
    audio.addEventListener("seeked", syncToAudio);
    audio.addEventListener("loadedmetadata", syncToAudio);
    audio.addEventListener("error", () => {{
      if (status) status.textContent = "Audio file was not found or blocked. Keep the media folder next to this HTML file.";
    }});
    audio.addEventListener("ended", () => {{
      setSvgTime(visualDuration);
      updateUi(visualDuration);
      if (status) {{
        status.textContent = audioNoneEndState
          ? `mode ${{modeLabel}} | Audio=None final state`
          : `mode ${{modeLabel}} | full exposure final state`;
      }}
      pauseSvg();
    }});
    if (svg) {{
      svg.addEventListener("click", () => {{
        audio.currentTime = 0;
        syncToAudio();
        audio.play().catch(() => {{}});
      }});
    }}
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )


def _audio_source_uri(audio_path: str | Path, html_path: Path, mode: str) -> str:
    source = Path(audio_path)
    if mode == "absolute":
        return source.resolve().as_uri()
    if mode == "relative":
        relative = os.path.relpath(source.resolve(), html_path.parent.resolve()).replace("\\", "/")
        return quote(relative, safe="/:.")
    if mode == "embedded":
        encoded = base64.b64encode(source.read_bytes()).decode("ascii")
        return f"data:audio/wav;base64,{encoded}"
    raise ValueError(f"unsupported audio source mode: {mode}")


def _visual_audio(audio: ResampledAudioEnvelope, cfg: AudioDrivenLongExposureConfig) -> ResampledAudioEnvelope:
    peak_aware_modes = {"peak_aware", "peak_aware_soft_pulse", "peak_aware_soft_pulse_lite", "peak_aware_coherence_breath"}
    if cfg.audio_visual_mode not in {"expressive_live", *peak_aware_modes}:
        return audio
    peak_source = audio.onset_peak if cfg.audio_visual_mode in peak_aware_modes else audio.pulse
    return ResampledAudioEnvelope(
        times=audio.times,
        overall_energy=_contrast_curve(audio.overall_energy, cfg.audio_contrast_power, cfg.audio_contrast_floor),
        low_energy=_contrast_curve(audio.low_energy, cfg.audio_contrast_power, cfg.audio_contrast_floor),
        mid_energy=_contrast_curve(audio.mid_energy, cfg.audio_contrast_power, cfg.audio_contrast_floor),
        high_energy=_contrast_curve(audio.high_energy, max(cfg.audio_contrast_power * 0.82, 1.0), cfg.audio_contrast_floor),
        pulse=_contrast_curve(peak_source, cfg.pulse_contrast_power, 0.0),
        onset_peak=_contrast_curve(audio.onset_peak, cfg.pulse_contrast_power, 0.0),
    )


def _contrast_curve(values: np.ndarray, power: float, floor: float) -> np.ndarray:
    curve = np.clip(np.asarray(values, dtype=float), 0.0, 1.0)
    if floor > 0.0:
        curve = np.clip((curve - float(floor)) / max(1.0 - float(floor), 1e-9), 0.0, 1.0)
    return np.clip(np.power(curve, max(float(power), 1e-6)), 0.0, 1.0)


def _audio_layer_animation(
    cfg: AudioDrivenLongExposureConfig,
    target_opacity: float,
    start_fraction: float,
    rise_fraction: float,
    duration: str,
) -> str:
    if not cfg.audio_none_end_state:
        return _opacity_animation(target_opacity, start_fraction, rise_fraction, duration)
    return _opacity_animation_to_audio_none(
        target_opacity,
        start_fraction,
        rise_fraction,
        duration,
        fade_fraction=cfg.audio_none_fade_fraction,
    )


def _opacity_animation_to_audio_none(
    target_opacity: float,
    start_fraction: float,
    rise_fraction: float,
    duration: str,
    *,
    fade_fraction: float,
) -> str:
    start = max(0.0, min(float(start_fraction), 0.94))
    end = max(start + 0.001, min(start + max(float(rise_fraction), 0.001), 0.955))
    fade_start = max(end + 0.001, min(1.0 - max(float(fade_fraction), 0.001), 0.985))
    target = max(0.0, min(float(target_opacity), 1.0))
    if start <= 0.001:
        return (
            f'<animate attributeName="opacity" dur="{duration}" repeatCount="1" fill="freeze" '
            f'values="0;{target:.4f};{target:.4f};0;0" keyTimes="0;{end:.5f};{fade_start:.5f};0.999;1"/>'
        )
    return (
        f'<animate attributeName="opacity" dur="{duration}" repeatCount="1" fill="freeze" '
        f'values="0;0;{target:.4f};{target:.4f};0;0" keyTimes="0;{start:.5f};{end:.5f};{fade_start:.5f};0.999;1"/>'
    )


def _transient_opacity_animation(target_opacity: float, center_fraction: float, width_fraction: float, duration: str) -> str:
    center = max(0.0, min(float(center_fraction), 0.995))
    width = max(float(width_fraction), 0.001)
    start = max(0.0, center - width)
    peak = max(start + 0.001, min(center, 0.997))
    end = max(peak + 0.001, min(center + width, 0.999))
    target = max(0.0, min(float(target_opacity), 1.0))
    if start <= 0.001:
        return (
            f'<animate attributeName="opacity" dur="{duration}" repeatCount="1" fill="freeze" '
            f'values="0;{target:.4f};0;0" keyTimes="0;{peak:.5f};{end:.5f};1"/>'
        )
    return (
        f'<animate attributeName="opacity" dur="{duration}" repeatCount="1" fill="freeze" '
        f'values="0;0;{target:.4f};0;0" keyTimes="0;{start:.5f};{peak:.5f};{end:.5f};1"/>'
    )


def _append_live_expressive_layer(
    parts: list[str],
    graph: GraphData,
    coords_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    audio: ResampledAudioEnvelope,
    max_weight: float,
    max_strength: float,
    cfg: AudioDrivenLongExposureConfig,
    *,
    duration: str,
) -> int:
    parts.append('<g id="audio-live-expressive-layer" stroke-linecap="round" fill="none">')
    element_count = 0
    for frame_index in range(0, len(coords_frames), max(cfg.live_layer_sample_stride, 1)):
        coords = coords_frames[frame_index]
        progress = _progress(frame_index, len(coords_frames))
        overall = float(audio.overall_energy[frame_index])
        low = float(audio.low_energy[frame_index])
        mid = float(audio.mid_energy[frame_index])
        high = float(audio.high_energy[frame_index])
        pulse = float(audio.pulse[frame_index])
        peak = float(audio.onset_peak[frame_index])
        continuous = cfg.continuous_node_breath_gain * (0.20 * overall + 0.62 * mid + 0.32 * low)
        drive = max(overall, pulse, peak, low * 0.85, high * 0.70, continuous)
        if drive < 0.08:
            continue

        breath_opacity = cfg.live_breath_gain * (0.18 * overall + 0.45 * low + 1.10 * peak)
        if breath_opacity > 0.008:
            color = "#f5d46a" if low >= high else "#9ee7ff"
            parts.append(
                f'<rect x="0" y="0" width="{cfg.width}" height="{cfg.height}" fill="{color}" stroke="none" opacity="0">'
                f'{_transient_opacity_animation(breath_opacity, progress, cfg.live_flash_window_fraction * 1.35, duration)}'
                "</rect>"
            )
            element_count += 1

        theta = phase_frames[frame_index]
        if cfg.live_edge_flash_gain > 0.0:
            for edge in graph.edges:
                bridge = _is_bridge(edge.source, edge.target, cfg.community_size)
                weight_norm = _weight_norm(edge.weight, max_weight)
                coherence = _edge_coherence(theta, edge.source, edge.target)
                signal = 0.28 * overall + 0.28 * mid + 0.50 * pulse + 1.15 * peak + 0.24 * high
                signal += (0.92 if bridge else 0.36) * low
                target = cfg.live_edge_flash_gain * 0.105 * signal * (0.22 + 0.78 * weight_norm) * (0.35 + 0.65 * coherence)
                if target < 0.025:
                    continue
                x1, y1 = coords[edge.source]
                x2, y2 = coords[edge.target]
                width = 0.75 + 4.8 * (weight_norm**1.10) + 3.2 * peak + 1.2 * low
                color = _mixed_phase_color(theta[edge.source], theta[edge.target], saturation=0.62, value=1.0)
                dash = ' stroke-dasharray="9 8"' if bridge else ""
                parts.append(
                    f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                    f'stroke="{color}" stroke-width="{width:.3f}" opacity="0"{dash}>'
                    f'{_transient_opacity_animation(target, progress, cfg.live_flash_window_fraction, duration)}'
                    "</line>"
                )
                element_count += 1

        if pulse < 0.07 and peak < 0.10 and overall < 0.16 and continuous < 0.06:
            continue
        for node, (x, y) in enumerate(coords):
            strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
            if strength_norm < 0.30 and (node + frame_index) % 2:
                continue
            phase = phase_frames[frame_index][node]
            halo_signal = 0.22 * overall + 0.72 * pulse + 1.30 * peak + 0.30 * high + continuous
            opacity = cfg.live_halo_gain * 0.070 * halo_signal * (0.40 + 0.60 * strength_norm)
            if opacity < 0.018:
                continue
            radius = (12.0 + 32.0 * np.sqrt(strength_norm) + 34.0 * peak + 14.0 * pulse + 8.0 * overall + 7.0 * continuous) * cfg.live_halo_radius_scale
            color = _phase_color(phase, saturation=0.86, value=1.0)
            opacity_animation = _transient_opacity_animation(
                opacity * cfg.live_halo_opacity_scale,
                progress,
                cfg.live_flash_window_fraction * 1.20,
                duration,
            )
            if cfg.live_halo_soft_fill:
                parts.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" '
                    f'filter="url(#soft-haze)" opacity="0">{opacity_animation}</circle>'
                )
            else:
                parts.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" stroke="{color}" '
                    f'stroke-width="{cfg.live_halo_stroke_width:.2f}" opacity="0">{opacity_animation}</circle>'
                )
            element_count += 1
    parts.append("</g>")
    return element_count


def _node_phase_coherence(graph: GraphData, theta: np.ndarray) -> np.ndarray:
    """Weighted local phase agreement in [0, 1] for each graph node."""
    agreement = np.zeros(graph.node_count, dtype=float)
    weight_sum = np.zeros(graph.node_count, dtype=float)
    for edge in graph.edges:
        value = 0.5 + 0.5 * np.cos(float(theta[edge.source] - theta[edge.target]))
        agreement[edge.source] += edge.weight * value
        agreement[edge.target] += edge.weight * value
        weight_sum[edge.source] += edge.weight
        weight_sum[edge.target] += edge.weight
    return agreement / np.maximum(weight_sum, 1e-9)


def _series(values: list[float], digits: int = 4) -> str:
    return ";".join(f"{value:.{digits}f}" for value in values)


def _key_times(count: int) -> str:
    if count <= 1:
        return "0;1"
    return _series([index / (count - 1) for index in range(count)], digits=5)


def _append_coherence_glow(
    parts: list[str],
    graph: GraphData,
    coords_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    max_strength: float,
    cfg: AudioDrivenLongExposureConfig,
    *,
    animated: bool,
    duration: str = "1s",
) -> int:
    """Draw a compact, phase-derived haze with short lagged trails rather than large pulse rings."""
    if not cfg.coherence_glow_enabled or not coords_frames:
        return 0

    coherence_frames = [_node_phase_coherence(graph, theta) for theta in phase_frames]
    parts.append('<g id="phase-coherence-glow" fill="none">')
    count = 0
    frame_count = len(coords_frames)
    key_times = _key_times(frame_count)
    tail_weights = (0.34, 0.19, 0.10)

    for node in range(graph.node_count):
        strength = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        radius = (10.0 + 22.0 * np.sqrt(strength)) * cfg.coherence_glow_radius_scale
        opacities = [
            cfg.coherence_glow_opacity_min
            + (cfg.coherence_glow_opacity_max - cfg.coherence_glow_opacity_min) * float(frame[node])
            for frame in coherence_frames
        ]
        if animated:
            xs = [float(coords[node][0]) for coords in coords_frames]
            ys = [float(coords[node][1]) for coords in coords_frames]
            colors = [_phase_color(theta[node], saturation=0.72, value=1.0) for theta in phase_frames]
            parts.append(
                f'<circle id="phase-coherence-node-{node}" cx="{xs[0]:.2f}" cy="{ys[0]:.2f}" r="{radius:.2f}" '
                f'fill="{colors[0]}" filter="url(#soft-haze)" opacity="{opacities[0]:.4f}">'
                f'<animate attributeName="cx" dur="{duration}" repeatCount="1" fill="freeze" values="{_series(xs, 2)}" keyTimes="{key_times}"/>'
                f'<animate attributeName="cy" dur="{duration}" repeatCount="1" fill="freeze" values="{_series(ys, 2)}" keyTimes="{key_times}"/>'
                f'<animate attributeName="fill" dur="{duration}" repeatCount="1" fill="freeze" values="{";".join(colors)}" keyTimes="{key_times}"/>'
                f'<animate attributeName="opacity" dur="{duration}" repeatCount="1" fill="freeze" values="{_series(opacities)}" keyTimes="{key_times}"/>'
                "</circle>"
            )
            count += 1
            for tail_index in range(min(cfg.coherence_trail_count, len(tail_weights))):
                lag = (tail_index + 1) * max(cfg.coherence_trail_step, 1)
                lagged = [max(0, index - lag) for index in range(frame_count)]
                tail_xs = [xs[index] for index in lagged]
                tail_ys = [ys[index] for index in lagged]
                tail_colors = [colors[index] for index in lagged]
                tail_opacity = [value * tail_weights[tail_index] for value in opacities]
                parts.append(
                    f'<circle id="phase-coherence-tail-{node}-{tail_index}" cx="{tail_xs[0]:.2f}" cy="{tail_ys[0]:.2f}" '
                    f'r="{radius * (0.92 - 0.08 * tail_index):.2f}" fill="{tail_colors[0]}" filter="url(#soft-haze)" opacity="{tail_opacity[0]:.4f}">'
                    f'<animate attributeName="cx" dur="{duration}" repeatCount="1" fill="freeze" values="{_series(tail_xs, 2)}" keyTimes="{key_times}"/>'
                    f'<animate attributeName="cy" dur="{duration}" repeatCount="1" fill="freeze" values="{_series(tail_ys, 2)}" keyTimes="{key_times}"/>'
                    f'<animate attributeName="fill" dur="{duration}" repeatCount="1" fill="freeze" values="{";".join(tail_colors)}" keyTimes="{key_times}"/>'
                    f'<animate attributeName="opacity" dur="{duration}" repeatCount="1" fill="freeze" values="{_series(tail_opacity)}" keyTimes="{key_times}"/>'
                    "</circle>"
                )
                count += 1
        else:
            final_index = frame_count - 1
            final_x, final_y = coords_frames[final_index][node]
            color = _phase_color(phase_frames[final_index][node], saturation=0.72, value=1.0)
            parts.append(
                f'<circle id="phase-coherence-node-{node}" cx="{final_x:.2f}" cy="{final_y:.2f}" r="{radius:.2f}" '
                f'fill="{color}" filter="url(#soft-haze)" opacity="{opacities[final_index]:.4f}"/>'
            )
            count += 1
            for tail_index in range(min(cfg.coherence_trail_count, len(tail_weights))):
                source_index = max(0, final_index - (tail_index + 1) * max(cfg.coherence_trail_step, 1))
                x, y = coords_frames[source_index][node]
                tail_color = _phase_color(phase_frames[source_index][node], saturation=0.72, value=1.0)
                parts.append(
                    f'<circle id="phase-coherence-tail-{node}-{tail_index}" cx="{x:.2f}" cy="{y:.2f}" '
                    f'r="{radius * (0.92 - 0.08 * tail_index):.2f}" fill="{tail_color}" filter="url(#soft-haze)" '
                    f'opacity="{opacities[source_index] * tail_weights[tail_index]:.4f}"/>'
                )
                count += 1
    parts.append("</g>")
    return count


def _svg_header(
    cfg: AudioDrivenLongExposureConfig,
    *,
    title: str,
    subtitle: str,
    description: str,
    root_attributes: str,
) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cfg.width}" height="{cfg.height}" viewBox="0 0 {cfg.width} {cfg.height}" preserveAspectRatio="xMidYMid meet" data-audio-mode="{_escape(cfg.audio_visual_mode)}"{root_attributes}>',
        "<defs>",
        '<filter id="soft-glow" x="-45%" y="-45%" width="190%" height="190%">',
        '<feGaussianBlur stdDeviation="5" result="blur"/>',
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>',
        "</filter>",
        '<filter id="soft-haze" x="-80%" y="-80%" width="260%" height="260%">',
        '<feGaussianBlur stdDeviation="8"/>',
        "</filter>",
        '<filter id="fine-shimmer" x="-80%" y="-80%" width="260%" height="260%">',
        '<feGaussianBlur stdDeviation="2.2" result="blur"/>',
        '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>',
        "</filter>",
        "</defs>",
        f'<rect width="100%" height="100%" fill="{cfg.background_color}"/>',
        _background_grid(cfg),
        f'<text x="{cfg.left_padding}" y="54" font-family="Segoe UI, Arial, sans-serif" font-size="31" font-weight="700" fill="{cfg.title_color}">{_escape(title)}</text>',
        f'<text x="{cfg.left_padding}" y="82" font-family="Segoe UI, Arial, sans-serif" font-size="14" fill="{cfg.muted_text_color}">{_escape(subtitle)}</text>',
        f'<text x="{cfg.left_padding}" y="108" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="{cfg.muted_text_color}">mode={_escape(cfg.audio_visual_mode)} | {_escape(description)}</text>',
    ]


def _audio_edge_opacity(
    cfg: AudioDrivenLongExposureConfig,
    audio: ResampledAudioEnvelope,
    frame_index: int,
    progress: float,
    weight_norm: float,
    coherence: float,
    is_bridge: bool,
) -> float:
    base = _edge_opacity(cfg, progress, weight_norm, coherence, is_bridge)
    overall = float(audio.overall_energy[frame_index])
    low = float(audio.low_energy[frame_index])
    mid = float(audio.mid_energy[frame_index])
    pulse = float(audio.pulse[frame_index])
    scale = 0.58 + cfg.audio_overall_opacity_gain * overall + cfg.audio_mid_flow_gain * mid
    scale += cfg.audio_pulse_gain * pulse
    if is_bridge:
        scale += cfg.audio_low_structural_gain * low
    else:
        scale += 0.22 * low
    return float(np.clip(base * scale, 0.0, 0.52))


def _audio_edge_width(cfg: AudioDrivenLongExposureConfig, weight_norm: float, high_energy: float) -> float:
    base = cfg.edge_width_min + (cfg.edge_width_max - cfg.edge_width_min) * (weight_norm**1.22)
    shimmer = 1.0 + cfg.audio_high_shimmer_gain * float(high_energy)
    return float(base * shimmer)


def _append_pulse_halos(
    parts: list[str],
    graph: GraphData,
    coords_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    audio: ResampledAudioEnvelope,
    max_strength: float,
    cfg: AudioDrivenLongExposureConfig,
    *,
    animated: bool,
    duration: str = "1s",
) -> int:
    parts.append('<g id="audio-pulse-halos" filter="url(#soft-glow)" fill="none">')
    count = 0
    for frame_index in range(0, len(coords_frames), max(cfg.pulse_sample_stride, 1)):
        pulse = float(audio.pulse[frame_index])
        if pulse < cfg.pulse_draw_threshold:
            continue
        progress = _progress(frame_index, len(coords_frames))
        for node in range(graph.node_count):
            strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
            if strength_norm < 0.36 and node % 3 != 0:
                continue
            x, y = coords_frames[frame_index][node]
            phase = phase_frames[frame_index][node]
            radius = (14.0 + 27.0 * np.sqrt(strength_norm) + 18.0 * pulse) * cfg.pulse_halo_radius_scale
            opacity = float(
                np.clip(
                    (0.018 + 0.115 * pulse * (0.45 + strength_norm)) * cfg.pulse_halo_opacity_scale,
                    0.0,
                    0.20,
                )
            )
            color = _phase_color(phase, saturation=0.80, value=1.0)
            if animated:
                start = 0.02 + progress * 0.80
                parts.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" '
                    f'stroke="{color}" stroke-width="{cfg.pulse_halo_stroke_width:.2f}" opacity="0">'
                    f'{_transient_opacity_animation(opacity, progress, cfg.live_flash_window_fraction * 1.45, duration) if cfg.transient_pulse_halos else _audio_layer_animation(cfg, opacity, start, cfg.animation_exposure_rise_fraction, duration)}'
                    "</circle>"
                )
            else:
                parts.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" '
                    f'stroke="{color}" stroke-width="2.2" opacity="{opacity:.4f}"/>'
                )
            count += 1
    parts.append("</g>")
    return count


def _append_shimmer_points(
    parts: list[str],
    graph: GraphData,
    coords_frames: list[np.ndarray],
    phase_frames: list[np.ndarray],
    audio: ResampledAudioEnvelope,
    max_strength: float,
    cfg: AudioDrivenLongExposureConfig,
    *,
    animated: bool,
    duration: str = "1s",
) -> int:
    parts.append('<g id="audio-high-frequency-shimmer" filter="url(#fine-shimmer)">')
    count = 0
    for frame_index in range(0, len(coords_frames), max(cfg.shimmer_sample_stride, 1)):
        high = float(audio.high_energy[frame_index])
        if high < cfg.shimmer_draw_threshold:
            continue
        progress = _progress(frame_index, len(coords_frames))
        for node in range(graph.node_count):
            strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
            if (node + frame_index) % 4 != 0:
                continue
            x, y = coords_frames[frame_index][node]
            phase = phase_frames[frame_index][node]
            radius = 1.6 + 4.4 * high * (0.45 + strength_norm)
            opacity = float(np.clip(0.025 + 0.13 * high, 0.0, 0.20))
            color = _phase_color(phase + 0.22, saturation=0.46, value=1.0)
            if animated:
                start = 0.02 + progress * 0.82
                parts.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" opacity="0">'
                    f'{_audio_layer_animation(cfg, opacity, start, cfg.animation_exposure_rise_fraction, duration)}'
                    "</circle>"
                )
            else:
                parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" opacity="{opacity:.4f}"/>')
            count += 1
    parts.append("</g>")
    return count


def _append_final_state(
    parts: list[str],
    graph: GraphData,
    final_coords: np.ndarray,
    final_theta: np.ndarray,
    max_weight: float,
    max_strength: float,
    cfg: AudioDrivenLongExposureConfig,
    *,
    animated: bool = False,
    duration: str = "1s",
) -> None:
    parts.append('<g id="audio-driven-final-edge-structure" stroke-linecap="round" fill="none">')
    for edge in graph.edges:
        x1, y1 = final_coords[edge.source]
        x2, y2 = final_coords[edge.target]
        weight_norm = _weight_norm(edge.weight, max_weight)
        width = cfg.edge_width_min + (cfg.edge_width_max - cfg.edge_width_min) * (weight_norm**1.12)
        coherence = _edge_coherence(final_theta, edge.source, edge.target)
        opacity = cfg.final_edge_opacity * (0.30 + 0.70 * coherence)
        dash = ' stroke-dasharray="8 9"' if _is_bridge(edge.source, edge.target, cfg.community_size) else ""
        if animated:
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="#efe6d2" stroke-width="{width:.3f}" opacity="0"{dash}>'
                f'{_opacity_animation(opacity, 0.84, 0.08, duration)}'
                "</line>"
            )
        else:
            parts.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="#efe6d2" stroke-width="{width:.3f}" opacity="{opacity:.4f}"{dash}/>'
            )
    parts.append("</g>")

    parts.append('<g id="audio-driven-final-node-state" filter="url(#soft-glow)">')
    for node, (x, y) in enumerate(final_coords):
        strength_norm = _weight_norm(float(graph.weighted_degrees[node]), max_strength)
        radius = cfg.final_node_radius_min + (cfg.final_node_radius_max - cfg.final_node_radius_min) * np.sqrt(strength_norm)
        color = _phase_color(final_theta[node], saturation=0.72, value=0.99)
        ring = _community_color(node, cfg.community_size)
        if animated:
            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius * cfg.final_node_halo_scale:.2f}" fill="{color}" opacity="0">'
                f'{_opacity_animation(0.115, 0.86, 0.08, duration)}'
                "</circle>"
            )
            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" stroke="{ring}" stroke-width="2.2" opacity="0">'
                f'{_opacity_animation(0.96, 0.88, 0.08, duration)}'
                "</circle>"
            )
        else:
            parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius * cfg.final_node_halo_scale:.2f}" fill="{color}" opacity="0.115"/>')
            parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" stroke="{ring}" stroke-width="2.2" opacity="0.96"/>')
    parts.append("</g>")


def _energy_ribbon(cfg: AudioDrivenLongExposureConfig, audio: ResampledAudioEnvelope) -> list[str]:
    left = cfg.left_padding
    right = cfg.width - cfg.right_padding
    bottom = cfg.height - cfg.bottom_padding + 28
    height = cfg.energy_ribbon_height
    top = bottom - height
    count = audio.times.size
    xs = np.linspace(left, right, count)
    overall_y = bottom - audio.overall_energy * (height * 0.72)
    pulse_y = bottom - audio.pulse * (height * 0.48)
    overall_points = " ".join(f"{x:.2f},{y:.2f}" for x, y in zip(xs, overall_y, strict=True))
    pulse_points = " ".join(f"{x:.2f},{y:.2f}" for x, y in zip(xs, pulse_y, strict=True))
    return [
        '<g id="audio-energy-ribbon">',
        f'<rect x="{left:.2f}" y="{top:.2f}" width="{right - left:.2f}" height="{height:.2f}" fill="#0c0b0a" opacity="0.45"/>',
        f'<polyline points="{overall_points}" fill="none" stroke="#f5d46a" stroke-width="2.0" opacity="0.70"/>',
        f'<polyline points="{pulse_points}" fill="none" stroke="#ff8f6a" stroke-width="1.5" opacity="0.55"/>',
        "</g>",
    ]


def _replay_script() -> str:
    return """<script><![CDATA[
function replayAudioDriven(evt) {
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
