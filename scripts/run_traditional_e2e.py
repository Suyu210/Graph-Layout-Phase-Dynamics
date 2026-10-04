from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.matrix_io import write_matrix_csv  # noqa: E402
from traditional_minimal.pipeline import run_traditional_pipeline  # noqa: E402
from traditional_minimal.sweep import run_parameter_sweep  # noqa: E402

import numpy as np  # noqa: E402


def main() -> None:
    samples = {
        "community_8": np.array(
            [
                [0, 3, 2, 0, 0, 0, 0, 1],
                [3, 0, 2, 1, 0, 0, 0, 0],
                [2, 2, 0, 3, 0, 0, 1, 0],
                [0, 1, 3, 0, 1, 0, 0, 0],
                [0, 0, 0, 1, 0, 3, 2, 0],
                [0, 0, 0, 0, 3, 0, 2, 1],
                [0, 0, 1, 0, 2, 2, 0, 3],
                [1, 0, 0, 0, 0, 1, 3, 0],
            ],
            dtype=float,
        ),
        "grid_9": np.array(
            [
                [0, 1, 0, 1, 0, 0, 0, 0, 0],
                [1, 0, 1, 0, 1, 0, 0, 0, 0],
                [0, 1, 0, 0, 0, 1, 0, 0, 0],
                [1, 0, 0, 0, 1, 0, 1, 0, 0],
                [0, 1, 0, 1, 0, 1, 0, 1, 0],
                [0, 0, 1, 0, 1, 0, 0, 0, 1],
                [0, 0, 0, 1, 0, 0, 0, 1, 0],
                [0, 0, 0, 0, 1, 0, 1, 0, 1],
                [0, 0, 0, 0, 0, 1, 0, 1, 0],
            ],
            dtype=float,
        ),
        "hub_bridge_10": np.array(
            [
                [0, 3, 3, 3, 3, 1, 0, 0, 0, 0],
                [3, 0, 1, 0, 0, 0, 0, 0, 0, 0],
                [3, 1, 0, 1, 0, 0, 0, 0, 0, 0],
                [3, 0, 1, 0, 1, 0, 0, 0, 0, 0],
                [3, 0, 0, 1, 0, 1, 0, 0, 0, 0],
                [1, 0, 0, 0, 1, 0, 3, 3, 3, 3],
                [0, 0, 0, 0, 0, 3, 0, 1, 0, 0],
                [0, 0, 0, 0, 0, 3, 1, 0, 1, 0],
                [0, 0, 0, 0, 0, 3, 0, 1, 0, 1],
                [0, 0, 0, 0, 0, 3, 0, 0, 1, 0],
            ],
            dtype=float,
        ),
    }
    output_root = ROOT / "outputs" / "traditional_minimal"
    sample_root = ROOT / "data" / "samples" / "traditional_minimal"
    for name, matrix in samples.items():
        sample_path = sample_root / f"{name}.csv"
        write_matrix_csv(sample_path, matrix)
        run_traditional_pipeline(sample_path, output_root, name=name)
    run_parameter_sweep(sample_root / "community_8.csv", output_root, name="community_8")
    print(f"Traditional E2E complete. Artifacts: {output_root}")


if __name__ == "__main__":
    main()
