"""Execute the existing entry points; retain logs and a machine-readable receipt."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
JOBS = {
    "tests": [("tests", ["scripts/run_tests.py"])],
    "layouts": [
        ("traditional", ["scripts/run_traditional_e2e.py"]),
        ("traditional_animation", ["scripts/run_traditional_animation.py"]),
        ("phase", ["scripts/run_phase_field_e2e.py"]),
        ("phase_clean", ["scripts/run_phase_field_clean_player.py"]),
        ("high_order", ["scripts/run_traditional_high_order_all.py"]),
    ],
    "visuals": [
        ("demo_audio", ["scripts/make_demo_audio.py"]),
        ("sparse_audio", ["scripts/run_audio_sparse_art_e2e.py"]),
        ("external_audio", ["scripts/run_audio_sparse_art_music.py"]),
        ("long_exposure", ["scripts/run_art_long_exposure_poster.py"]),
        ("audio_variants", ["scripts/run_art_long_exposure_audio_driven.py", "--mode", "both"]),
        ("tapestry", ["scripts/run_art_matrix_tapestry.py"]),
        ("synchronized", ["scripts/build_synchronized_visual_showcase.py"]),
    ],
    "desktop": [
        ("desktop_smoke", ["scripts/run_desktop_app.py", "--self-test",
                           "--output", "outputs/reproduction/desktop_smoke"]),
        ("desktop_modes", ["experiments/check_desktop_modes.py"]),
    ],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=["all", *JOBS], default="all")
    args = parser.parse_args()
    out = ROOT / "outputs/reproduction"
    out.mkdir(parents=True, exist_ok=True)
    selected = JOBS if args.group == "all" else {args.group: JOBS[args.group]}
    if args.group == "visuals":
        selected = {"prerequisites": [JOBS["layouts"][3]], **selected}
    run_tag = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    rows = []
    for jobs in selected.values():
        for name, command in jobs:
            command = list(command)
            if name == "desktop_smoke":
                command[-1] = f"outputs/reproduction/desktop_smoke_{run_tag}"
            print(f"Running {name}", flush=True)
            start = time.perf_counter()
            with (out / f"{name}.log").open("w", encoding="utf-8") as log:
                run = subprocess.run([sys.executable, *command], cwd=ROOT,
                                     stdout=log, stderr=subprocess.STDOUT)
            rows.append(dict(job=name, command=["python", *command],
                             returncode=run.returncode,
                             wall_seconds=round(time.perf_counter() - start, 3),
                             log=f"outputs/reproduction/{name}.log"))
            receipt = dict(python=platform.python_version(), platform=platform.system(),
                           jobs=rows, group=args.group)
            (out / f"receipt_{args.group}.json").write_text(
                json.dumps(receipt, indent=2), encoding="utf-8")
            if run.returncode:
                raise SystemExit(f"{name} failed; see outputs/reproduction/{name}.log")
    print(f"Completed {len(rows)} commands.", flush=True)


if __name__ == "__main__":
    main()
