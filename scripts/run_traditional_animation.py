from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.matrix_io import write_matrix_csv  # noqa: E402
from common.sample_matrices import community_32_matrix  # noqa: E402
from traditional_minimal.force_layout import ForceLayoutConfig  # noqa: E402
from traditional_minimal.animation import run_traditional_animation  # noqa: E402


def main() -> None:
    sample_root = ROOT / "data" / "samples" / "traditional_minimal"
    sample_path = sample_root / "community_32.csv"
    if not sample_path.exists():
        write_matrix_csv(sample_path, community_32_matrix())
    result = run_traditional_animation(
        sample_path,
        ROOT / "outputs" / "traditional_minimal",
        name="community_32_diverse_slow",
        config=ForceLayoutConfig(
            iterations=3200,
            min_iterations=3200,
            convergence_tol=0.0,
            ideal_length=0.48,
            attraction=0.018,
            repulsion=0.026,
            gravity=0.004,
            cooling=0.9994,
            initial_temperature=0.010,
            seed=17,
        ),
        capture_every=24,
        max_frames=150,
        duration_seconds=60.0,
        stretch_motion=True,
        initial_mode="diverse",
        initial_spread=0.018,
        initial_seed=41,
    )
    print(result["animation"])
if __name__ == "__main__":
    main()
