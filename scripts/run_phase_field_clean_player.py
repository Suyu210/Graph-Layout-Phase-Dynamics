from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.matrix_io import write_matrix_csv  # noqa: E402
from common.sample_matrices import community_32_matrix  # noqa: E402
from phase_field_minimal.pipeline import run_phase_field_pipeline  # noqa: E402


def main() -> None:
    sample_path = ROOT / "data" / "samples" / "art_expressive_renderer" / "community_32.csv"
    if not sample_path.exists():
        write_matrix_csv(sample_path, community_32_matrix())
    output_root = ROOT / "outputs" / "phase_field_minimal_clean_player"
    result = run_phase_field_pipeline(
        sample_path,
        output_root,
        name="community_32_diverse",
        duration_seconds=90.0,
        minimal_ui=True,
    )
    print(result["phase_animation"])
    print(result["phase_animation_player"])


if __name__ == "__main__":
    main()
