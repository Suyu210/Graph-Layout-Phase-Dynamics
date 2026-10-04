"""Structural artifact checks; does not emulate browser playback."""
import json
from pathlib import Path
import re
from urllib.parse import unquote
from xml.etree import ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    svg_files = list((ROOT / "outputs").rglob("*.svg"))
    assert svg_files, "Run reproduction before artifact verification."
    for path in svg_files:
        ET.parse(path)
    phase = ROOT / "outputs/phase_field_minimal/data"
    clean = ROOT / "outputs/phase_field_minimal_clean_player/data"
    endpoints = list(phase.glob("*.csv"))
    assert len(endpoints) == 2
    for path in endpoints:
        assert path.read_bytes() == (clean / path.name).read_bytes(), path.name
    player = ROOT / "outputs/visual_showcase/r1_force_phase_and_audio_poster/force_phase_and_audio_poster_synchronized_player.html"
    text = player.read_text(encoding="utf-8")
    identifiers = re.findall(r'\bid="([^"]+)"', text)
    assert len(identifiers) == len(set(identifiers)), "Duplicate SVG/HTML identifiers."
    audio_link = re.search(r'<source src="([^"]+)"', text).group(1)
    assert (player.parent / unquote(audio_link)).is_file(), "Relative audio source missing."
    history_path = ROOT / "outputs/traditional_high_order/h1_stress_majorization/data/community_32_stress_majorization_stress_history.csv"
    history = np.loadtxt(history_path, delimiter=",", skiprows=1)[:, 1]
    max_increase = float(np.diff(history).max(initial=0))
    assert max_increase <= 1e-7, "Stress increased beyond numerical tolerance."
    expected_modes = {"scientific", "expressive_live", "peak_aware", "peak_aware_soft_pulse",
                      "peak_aware_soft_pulse_lite", "peak_aware_coherence_breath"}
    modes = {}
    for path in (ROOT / "outputs/art_expressive_renderer").rglob("*_metadata.json"):
        metadata = json.loads(path.read_text(encoding="utf-8"))
        if "audio_visual_mode" not in metadata:
            continue
        mode = metadata["audio_visual_mode"]
        assert mode not in modes, f"Duplicate metadata for {mode}"
        for artifact in metadata["artifacts"].values():
            assert Path(artifact).is_file(), artifact
        assert metadata["node_count"] == 32 and metadata["edge_count"] == 86
        assert metadata["animation_metrics"]["animation_duration_seconds"] == metadata["audio_summary"]["duration_seconds"]
        if mode != "scientific":
            assert metadata["poster_config"]["audio_none_end_state"]
        modes[mode] = {"node_count": metadata["node_count"], "edge_count": metadata["edge_count"],
                       "audio_seconds": metadata["audio_summary"]["duration_seconds"]}
    assert set(modes) == expected_modes, f"Audio presets incomplete: {set(modes)}"
    result = dict(svg_documents_parsed=len(svg_files), clean_phase_endpoints_equal=True,
                  combined_player_unique_ids=True, relative_audio_exists=True,
                  max_stress_increase=max_increase, audio_presets=modes,
                  browser_playback_checked_by_this_script=False)
    (ROOT / "outputs/reproduction/artifact_checks.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
