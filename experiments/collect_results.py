"""Export compact, path-free evidence from locally reproduced outputs."""
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import platform
import shutil

import numpy as np

from phase_field_minimal.config import PhaseFieldConfig
from traditional_minimal.force_layout import ForceLayoutConfig
from traditional_high_order.h1_stress_majorization.stress_majorization import StressMajorizationConfig
from reproduce import JOBS

ROOT = Path(__file__).resolve().parents[1]


def numeric_rows(value, prefix=""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from numeric_rows(child, f"{prefix}.{key}" if prefix else key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from numeric_rows(child, f"{prefix}[{index}]")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        yield prefix, value


def main():
    receipt = json.loads((ROOT / "outputs/reproduction/receipt_all.json").read_text(encoding="utf-8"))
    expected_jobs = [name for group in JOBS.values() for name, _ in group]
    if [row["job"] for row in receipt["jobs"]] != expected_jobs or any(row["returncode"] for row in receipt["jobs"]):
        raise RuntimeError("Complete the full successful reproduction before collecting results.")
    tables = ROOT / "reports/tables"
    figures = ROOT / "reports/figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    rows, sources = [], []
    for path in sorted((ROOT / "outputs").rglob("*.json")):
        rel = path.relative_to(ROOT / "outputs").as_posix()
        if "/reports/" not in rel or rel.startswith("reproduction/"):
            continue
        if not any(s in path.name for s in ("metrics", "summary", "metadata")):
            continue
        values = list(numeric_rows(json.loads(path.read_text(encoding="utf-8"))))
        rows.extend(dict(source=rel, metric=k, value=v, status="public_rerun") for k, v in values)
        sources.append(dict(source=rel, numeric_rows=len(values),
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    with (tables / "current_metrics.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["source", "metric", "value", "status"])
        writer.writeheader()
        writer.writerows(rows)
    files = {
        "layout_comparison.csv": "traditional_high_order/h3_visual_report_pack/reports/traditional_high_order_metrics.csv",
        "initialization_sensitivity.csv": "traditional_high_order/h2_stability_suite/reports/community_32_traditional_stability_metrics.csv",
        "parameter_sweep.csv": "traditional_minimal/reports/community_8_traditional_parameter_sweep_metrics.csv",
        "phase_metrics.json": "phase_field_minimal/reports/community_32_diverse_phase_field_metrics.json",
        "stress_history.csv": "traditional_high_order/h1_stress_majorization/data/community_32_stress_majorization_stress_history.csv",
        "dynamics_checks.json": "reproduction/dynamics_checks.json",
        "execution_receipt.json": "reproduction/receipt_all.json",
        "test_receipt.json": "reproduction/receipt_tests.json",
        "artifact_checks.json": "reproduction/artifact_checks.json",
        "desktop_modes_checks.json": "reproduction/desktop_modes_checks.json",
    }
    for name, rel in files.items():
        shutil.copyfile(ROOT / "outputs" / rel, tables / name)
    package_check = ROOT / "outputs/reproduction/windows_package_checks.json"
    if package_check.is_file():
        shutil.copyfile(package_check, tables / package_check.name)
    visuals = {
        "layout_comparison": "traditional_high_order/h3_visual_report_pack/figures/traditional_high_order_comparison_grid.svg",
        "phase_final": "phase_field_minimal/figures/community_32_diverse_phase_field.svg",
        "parameter_sweep": "traditional_minimal/figures/community_8_traditional_parameter_sweep.svg",
        "initialization_sensitivity": "traditional_high_order/h2_stability_suite/figures/community_32_traditional_stability_grid.svg",
        "stress_history": "traditional_high_order/h1_stress_majorization/figures/community_32_stress_majorization_stress_history.svg",
        "sparse_audio": "audio_sparse_art/r1_time_frequency_sparse_art/figures/synthetic_motif_sparse_matrix.svg",
        "long_exposure": "art_expressive_renderer/r1_long_exposure_network_poster/posters/community_32_diverse_long_exposure_network_poster.svg",
        "coherence_poster": "art_expressive_renderer/r1_peak_aware_coherence_breath/posters/community_32_audio_audio_driven_peak_aware_coherence_breath_long_exposure_poster.svg",
        "matrix_tapestry": "art_expressive_renderer/r2_matrix_tapestry_network_fabric/tapestries/community_32_diverse_matrix_tapestry.svg",
    }
    for name, rel in visuals.items():
        shutil.copyfile(ROOT / "outputs" / rel, figures / f"{name}.svg")
    config = {
        "phase_demonstration": asdict(PhaseFieldConfig()),
        "traditional_defaults": asdict(ForceLayoutConfig()),
        "stress_defaults": asdict(StressMajorizationConfig()),
        "display": {"phase_frame_count": 240, "phase_duration_seconds": 90},
        "initial_condition": {"seed": 41, "spread": 0.018},
        "comparison": {"force_iterations": 360, "force_seed": 19,
                       "stress_iterations": 140, "stress_seed": 23},
        "interpretation": "Snapshot of source defaults and entry-point overrides, not a separate configuration engine.",
    }
    config_dir = ROOT / "experiments/configs"
    config_dir.mkdir(exist_ok=True)
    (config_dir / "baseline.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    manifest = dict(python=platform.python_version(), numpy=np.__version__, os=platform.system(),
                    metrics=sources, figures=visuals)
    (tables / "evidence_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Collected {len(rows)} numeric observations, {len(visuals)} figures.")


if __name__ == "__main__":
    main()
