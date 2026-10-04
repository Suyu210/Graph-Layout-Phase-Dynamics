from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from art_expressive_renderer.r1_long_exposure_network_poster.audio_driven import (  # noqa: E402
    expressive_live_audio_config,
    peak_aware_audio_config,
    peak_aware_soft_pulse_audio_config,
    peak_aware_soft_pulse_lite_audio_config,
    peak_aware_coherence_breath_audio_config,
    run_audio_driven_long_exposure_pipeline,
)
from common.matrix_io import write_matrix_csv  # noqa: E402
from common.sample_matrices import community_32_matrix  # noqa: E402


DEFAULT_AUDIO = ROOT / "data" / "generated" / "demo.wav"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AEX-R1-A1 audio-driven long exposure rendering.")
    parser.add_argument("audio_path", nargs="?", default=str(DEFAULT_AUDIO), help="WAV file used as audio driver.")
    parser.add_argument(
        "--mode",
        choices=["scientific", "expressive_live", "peak_aware", "peak_aware_soft_pulse", "peak_aware_soft_pulse_lite", "peak_aware_coherence_breath", "both"],
        default="scientific",
        help="scientific preserves the restrained variant; expressive_live adds continuous response; peak_aware uses stronger onset events; peak_aware_soft_pulse uses transient soft pulses; peak_aware_soft_pulse_lite is compact; peak_aware_coherence_breath adds phase-coherence glow and short node tails.",
    )
    args = parser.parse_args()

    sample_root = ROOT / "data" / "samples" / "art_expressive_renderer"
    sample_path = sample_root / "community_32.csv"
    if not sample_path.exists():
        write_matrix_csv(sample_path, community_32_matrix())

    audio_path = Path(args.audio_path)
    modes = ["scientific", "expressive_live", "peak_aware", "peak_aware_soft_pulse", "peak_aware_soft_pulse_lite", "peak_aware_coherence_breath"] if args.mode == "both" else [args.mode]
    last_result = None
    for mode in modes:
        config = (
            expressive_live_audio_config()
            if mode == "expressive_live"
            else peak_aware_audio_config()
            if mode == "peak_aware"
            else peak_aware_soft_pulse_audio_config()
            if mode == "peak_aware_soft_pulse"
            else peak_aware_soft_pulse_lite_audio_config()
            if mode == "peak_aware_soft_pulse_lite"
            else peak_aware_coherence_breath_audio_config()
            if mode == "peak_aware_coherence_breath"
            else None
        )
        output_name = (
            "r1_peak_aware_coherence_breath"
            if mode == "peak_aware_coherence_breath"
            else
            "r1_peak_aware_soft_pulse_lite"
            if mode == "peak_aware_soft_pulse_lite"
            else "r1_peak_aware_soft_pulse"
            if mode == "peak_aware_soft_pulse"
            else "r1_long_exposure_network_poster_peak_aware"
            if mode == "peak_aware"
            else "r1_long_exposure_network_poster_audio_driven"
        )
        output_root = ROOT / "outputs" / "art_expressive_renderer" / output_name
        result = run_audio_driven_long_exposure_pipeline(
            sample_path,
            audio_path,
            output_root,
            name="community_32_audio",
            poster_config=config,
        )
        last_result = result
        print(result["poster"])
        print(result["audio_synced_player"])
        print(result["comparison_html"])
    if last_result is None:
        raise RuntimeError("no rendering mode was executed")
    print(last_result["index"])


if __name__ == "__main__":
    main()
