"""Generate the deterministic synthetic signal used by the public examples."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from audio_sparse_art.r1_time_frequency_sparse_art.audio_io import (
    synthesize_demo_audio, write_wav_mono16,
)

if __name__ == "__main__":
    sample_rate = 8000
    signal = synthesize_demo_audio(sample_rate=sample_rate, duration_seconds=12.0)
    target = ROOT / "data/generated/demo.wav"
    target.parent.mkdir(parents=True, exist_ok=True)
    write_wav_mono16(target, signal, sample_rate)
    print(target)
