from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from audio_sparse_art.r1_time_frequency_sparse_art import AudioSparseArtConfig, run_audio_sparse_art_pipeline  # noqa: E402


DEFAULT_AUDIO = ROOT / "data" / "generated" / "demo.wav"


def main() -> None:
    audio_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_AUDIO
    output_root = ROOT / "outputs" / "audio_sparse_art" / "external_audio"
    result = run_audio_sparse_art_pipeline(
        output_root,
        name="external_audio",
        input_audio_path=audio_path,
        config=AudioSparseArtConfig(
            frame_size=2048,
            hop_size=4096,
            min_frequency=60.0,
            max_frequency=5000.0,
            top_k_per_frame=10,
            relative_threshold=0.12,
            animation_frames=144,
            animation_duration_seconds=36.0,
            sync_animation_to_audio_duration=True,
        ),
    )
    index_path = output_root / "audio_sparse_art_music_e2e_index.json"
    index_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(index_path)


if __name__ == "__main__":
    main()
