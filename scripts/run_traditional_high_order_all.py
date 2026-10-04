from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.matrix_io import write_matrix_csv  # noqa: E402
from common.sample_matrices import community_32_matrix  # noqa: E402
from traditional_high_order.h1_stress_majorization.pipeline import run_stress_majorization_pipeline  # noqa: E402
from traditional_high_order.h2_stability_suite.stability import evaluate_traditional_stability  # noqa: E402
from traditional_high_order.h3_visual_report_pack.report_pack import build_traditional_high_order_report_pack  # noqa: E402


def main() -> None:
    sample_root = ROOT / "data" / "samples" / "traditional_high_order" / "shared"
    sample_root.mkdir(parents=True, exist_ok=True)
    community_path = sample_root / "community_32.csv"
    write_matrix_csv(community_path, community_32_matrix())

    output_root = ROOT / "outputs" / "traditional_high_order"
    results = {
        "h1_stress_majorization": run_stress_majorization_pipeline(
            community_path,
            output_root / "h1_stress_majorization",
            name="community_32",
        ),
        "h2_stability_suite": evaluate_traditional_stability(
            community_path,
            output_root / "h2_stability_suite",
            name="community_32",
        ),
        "h3_visual_report_pack": build_traditional_high_order_report_pack(
            output_root / "h3_visual_report_pack",
            sample_root=ROOT / "data" / "samples" / "traditional_high_order" / "h3_visual_report_pack",
        ),
    }
    index_path = output_root / "traditional_high_order_e2e_index.json"
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(index_path)


if __name__ == "__main__":
    main()
