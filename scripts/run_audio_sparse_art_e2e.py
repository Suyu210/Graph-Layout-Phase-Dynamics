from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from audio_sparse_art.r1_time_frequency_sparse_art import run_audio_sparse_art_pipeline  # noqa: E402


def main() -> None:
    output_root = ROOT / "outputs" / "audio_sparse_art" / "r1_time_frequency_sparse_art"
    result = run_audio_sparse_art_pipeline(output_root)
    index_path = output_root / "audio_sparse_art_e2e_index.json"
    index_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(index_path)


if __name__ == "__main__":
    main()
