from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.matrix_io import write_matrix_csv  # noqa: E402
from common.sample_matrices import community_32_matrix  # noqa: E402
from phase_field_minimal.pipeline import run_phase_field_pipeline  # noqa: E402


def main() -> None:
    sample_root = ROOT / "data" / "samples" / "phase_field_minimal"
    sample_path = sample_root / "community_32.csv"
    if not sample_path.exists():
        write_matrix_csv(sample_path, community_32_matrix())
    result = run_phase_field_pipeline(
        sample_path,
        ROOT / "outputs" / "phase_field_minimal",
        name="community_32_diverse",
    )
    print(result["phase_animation"])
    print(result["phase_animation_player"])
    print(result["phase_animation_gif"])


if __name__ == "__main__":
    main()
