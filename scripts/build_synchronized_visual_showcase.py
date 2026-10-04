from __future__ import annotations

import argparse
import base64
import os
import re
from html import escape
from pathlib import Path
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PHASE = ROOT / "outputs" / "phase_field_minimal_clean_player" / "animations" / "community_32_diverse_phase_field_clean_evolution.svg"
DEFAULT_POSTER = (
    ROOT
    / "outputs"
    / "art_expressive_renderer"
    / "r1_peak_aware_coherence_breath"
    / "animations"
    / "community_32_audio_audio_driven_peak_aware_coherence_breath_long_exposure_animation.svg"
)
DEFAULT_AUDIO = ROOT / "data" / "generated" / "demo.wav"
DEFAULT_OUTPUT = (
    ROOT
    / "outputs"
    / "visual_showcase"
    / "r1_force_phase_and_audio_poster"
    / "force_phase_and_audio_poster_synchronized_player.html"
)


def svg_duration_seconds(path: Path) -> float:
    values = re.findall(r'dur="([0-9]+(?:\.[0-9]+)?)s"', path.read_text(encoding="utf-8"))
    if not values:
        raise ValueError(f"no SVG animation duration found in {path}")
    return max(float(value) for value in values)


def relative_url(source: Path, target: Path) -> str:
    relative = Path(os.path.relpath(source.resolve(), target.parent.resolve())).as_posix()
    return quote(relative, safe="/:.")


def inline_svg(
    path: Path,
    prefix: str,
    *,
    remove_text: bool = False,
    crop_top: float = 0.0,
    crop_bottom: float = 0.0,
) -> str:
    """Namespace SVG identifiers so two animated SVGs can safely share one document."""
    source = path.read_text(encoding="utf-8")
    match = re.search(r"(<svg\b.*?</svg>)", source, flags=re.DOTALL)
    if match is None:
        raise ValueError(f"no SVG root found in {path}")
    svg = match.group(1)
    svg = re.sub(r"<script><!\[CDATA\[.*?\]\]></script>", "", svg, flags=re.DOTALL)
    svg = re.sub(r'\s+onclick="[^"]*"', "", svg, count=1)
    svg = re.sub(r'\s+style="cursor:pointer"', "", svg, count=1)
    if remove_text:
        svg = re.sub(r"<text\b[^>]*>.*?</text>", "", svg, flags=re.DOTALL)
    if crop_top > 0.0 or crop_bottom > 0.0:
        def crop_view_box(view_box: re.Match[str]) -> str:
            x, y, width, height = (float(value) for value in view_box.group(1).split())
            top = min(crop_top, max(height - 1.0, 0.0))
            bottom = min(crop_bottom, max(height - top - 1.0, 0.0))
            return f'viewBox="{x:g} {y + top:g} {width:g} {height - top - bottom:g}"'

        svg = re.sub(r'viewBox="([0-9.]+\s+[0-9.]+\s+[0-9.]+\s+[0-9.]+)"', crop_view_box, svg, count=1)
    identifiers = re.findall(r'id="([^"]+)"', svg)
    for identifier in sorted(set(identifiers), key=len, reverse=True):
        replacement = f"{prefix}-{identifier}"
        svg = svg.replace(f'id="{identifier}"', f'id="{replacement}"')
        svg = svg.replace(f"url(#{identifier})", f"url(#{replacement})")
        svg = svg.replace(f'href="#{identifier}"', f'href="#{replacement}"')
        svg = svg.replace(f'xlink:href="#{identifier}"', f'xlink:href="#{replacement}"')
    svg = re.sub(r'\s+preserveAspectRatio="[^"]*"', "", svg, count=1)
    return re.sub(
        r"<svg\b",
        f'<svg id="{prefix}-root" class="inline-svg" preserveAspectRatio="none"',
        svg,
        count=1,
    )


def build_page(phase_svg: Path, poster_svg: Path, audio: Path, output: Path, *, embed_audio: bool = False) -> None:
    phase_duration = svg_duration_seconds(phase_svg)
    poster_duration = svg_duration_seconds(poster_svg)
    output.parent.mkdir(parents=True, exist_ok=True)
    audio_url = ("data:audio/wav;base64," + base64.b64encode(audio.read_bytes()).decode("ascii")
                 if embed_audio else relative_url(audio, output))
    phase_markup = inline_svg(phase_svg, "phase")
    poster_markup = inline_svg(poster_svg, "poster", remove_text=True, crop_top=90.0, crop_bottom=44.0)
    output.write_text(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Force-Phase and Audio Poster: synchronized view</title>
  <style>
    :root {{ color-scheme: dark; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; min-height: 100vh; background: #101110; color: #ede9df; font-family: "Segoe UI", Arial, sans-serif; }}
    main {{ width: min(1660px, calc(100vw - 32px)); margin: 18px auto 22px; }}
    header {{ display: flex; justify-content: space-between; align-items: baseline; gap: 18px; margin: 0 2px 12px; }}
    h1 {{ margin: 0; font-size: 20px; font-weight: 650; letter-spacing: 0; }}
    .state {{ color: #b7b7ac; font-size: 13px; white-space: nowrap; }}
    .stage {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; align-items: stretch; }}
    .panel {{ min-width: 0; border: 1px solid rgba(237, 233, 223, 0.15); background: #171817; overflow: hidden; }}
    .panel h2 {{ margin: 0; padding: 9px 12px; font-size: 13px; font-weight: 600; color: #c8c6bd; border-bottom: 1px solid rgba(237, 233, 223, 0.10); }}
    .visual {{ aspect-ratio: 4 / 3; overflow: hidden; background: #171817; }}
    .inline-svg {{ width: 100%; height: 100%; display: block; border: 0; pointer-events: none; background: #171817; }}
    #poster-root line {{ vector-effect: non-scaling-stroke; }}
    .audio-row {{ display: grid; grid-template-columns: 1fr auto; gap: 10px; align-items: center; margin-top: 12px; padding: 8px 10px; background: #171817; border: 1px solid rgba(237, 233, 223, 0.15); }}
    button {{ width: 42px; height: 30px; padding: 0; border: 1px solid rgba(237, 233, 223, 0.30); color: #ede9df; background: #242624; font-size: 13px; font-weight: 700; cursor: pointer; }}
    button.active {{ border-color: #e7b455; color: #191714; background: #e7b455; }}
    audio {{ width: 100%; height: 34px; }}
    @media (max-width: 850px) {{ main {{ width: min(100vw - 20px, 900px); margin-top: 10px; }} .stage {{ grid-template-columns: 1fr; }} header {{ align-items: flex-start; flex-direction: column; gap: 5px; }} }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>Force-Phase Evolution / Audio-Driven Long Exposure</h1>
      <span class="state" id="state">synchronized view</span>
    </header>
    <section class="stage" aria-label="Synchronized graph visualizations">
      <article class="panel">
        <h2>Force-directed layout + phase synchronization</h2>
        <div class="visual">{phase_markup}</div>
      </article>
      <article class="panel">
        <h2>Audio-driven long-exposure poster</h2>
        <div class="visual">{poster_markup}</div>
      </article>
    </section>
    <section class="audio-row" aria-label="Synchronized audio controls">
      <audio id="audio" controls preload="metadata">
        <source src="{escape(audio_url, quote=True)}" type="audio/wav">
      </audio>
      <button id="speed3x" type="button" aria-label="Toggle 3x playback speed" aria-pressed="false">3x</button>
    </section>
  </main>
  <script>
    const phaseDuration = {phase_duration:.6f};
    const posterDuration = {poster_duration:.6f};
    const phaseSvg = document.getElementById("phase-root");
    const posterSvg = document.getElementById("poster-root");
    const audio = document.getElementById("audio");
    const speed3x = document.getElementById("speed3x");
    const state = document.getElementById("state");

    function setSvgTime(svg, seconds) {{
      if (!svg || typeof svg.setCurrentTime !== "function") return;
      try {{ svg.setCurrentTime(Math.max(0, seconds)); svg.pauseAnimations(); }} catch (error) {{ /* SVG support is browser-dependent. */ }}
    }}

    function syncVisuals() {{
      const duration = Number(audio.duration) || posterDuration;
      const current = Math.min(Number(audio.currentTime) || 0, duration);
      setSvgTime(phaseSvg, current / duration * phaseDuration);
      setSvgTime(posterSvg, current / duration * posterDuration);
    }}

    function initializeSvg(svg) {{
      if (svg && typeof svg.pauseAnimations === "function") svg.pauseAnimations();
      syncVisuals();
    }}

    initializeSvg(phaseSvg);
    initializeSvg(posterSvg);
    audio.addEventListener("loadedmetadata", syncVisuals);
    audio.addEventListener("timeupdate", syncVisuals);
    function describePlayback() {{
      state.textContent = audio.ended ? "target state" : (audio.paused ? "paused" : "synchronized playback") + (audio.playbackRate === 3 ? " | 3x" : "");
    }}
    let animationRequest = null;
    function animatePlayback() {{
      syncVisuals();
      animationRequest = audio.paused || audio.ended ? null : requestAnimationFrame(animatePlayback);
    }}
    function stopPlaybackClock() {{
      if (animationRequest !== null) cancelAnimationFrame(animationRequest);
      animationRequest = null;
      syncVisuals();
      describePlayback();
    }}
    audio.addEventListener("seeking", () => {{ syncVisuals(); describePlayback(); }});
    audio.addEventListener("seeked", () => {{ syncVisuals(); describePlayback(); }});
    audio.addEventListener("play", () => {{
      describePlayback();
      if (animationRequest === null) animatePlayback();
    }});
    audio.addEventListener("pause", stopPlaybackClock);
    audio.addEventListener("ended", () => {{ syncVisuals(); state.textContent = "target state"; }});
    audio.addEventListener("error", () => {{ state.textContent = "audio source unavailable"; }});
    speed3x.addEventListener("click", () => {{
      const enableFastPlayback = audio.playbackRate !== 3;
      audio.playbackRate = enableFastPlayback ? 3 : 1;
      speed3x.classList.toggle("active", enableFastPlayback);
      speed3x.setAttribute("aria-pressed", String(enableFastPlayback));
      describePlayback();
      if (enableFastPlayback && audio.paused) audio.play().catch(() => {{ state.textContent = "select play on the audio control"; }});
    }});
  </script>
</body>
</html>
""",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a synchronized dual-view graph-art player.")
    parser.add_argument("--phase-svg", type=Path, default=DEFAULT_PHASE)
    parser.add_argument("--poster-svg", type=Path, default=DEFAULT_POSTER)
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--embed-audio", action="store_true", help="Include the WAV so the HTML can be opened and shared on its own.")
    args = parser.parse_args()
    for path in (args.phase_svg, args.poster_svg, args.audio):
        if not path.exists():
            raise FileNotFoundError(path)
    build_page(args.phase_svg, args.poster_svg, args.audio, args.output, embed_audio=args.embed_audio)
    print(args.output)


if __name__ == "__main__":
    main()
