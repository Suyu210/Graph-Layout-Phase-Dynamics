from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from art_expressive_renderer.r1_long_exposure_network_poster import (  # noqa: E402
    run_long_exposure_poster_pipeline,
)
from common.matrix_io import write_matrix_csv  # noqa: E402
from common.sample_matrices import community_32_matrix  # noqa: E402


def main() -> None:
    sample_root = ROOT / "data" / "samples" / "art_expressive_renderer"
    sample_path = Path(sys.argv[1]) if len(sys.argv) > 1 else sample_root / "community_32.csv"
    if not sample_path.exists():
        write_matrix_csv(sample_path, community_32_matrix())

    output_root = ROOT / "outputs" / "art_expressive_renderer" / "r1_long_exposure_network_poster"
    result = run_long_exposure_poster_pipeline(
        sample_path,
        output_root,
        name="community_32_diverse",
    )
    print(result["poster"])
    print(result["animation_player"])
    print(result["comparison_html"])
    print(output_root / "art_long_exposure_e2e_index.json")


if __name__ == "__main__":
    main()
