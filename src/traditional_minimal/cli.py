from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import run_traditional_pipeline
from .sweep import run_parameter_sweep


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the traditional minimal graph visualization system.")
    parser.add_argument("matrix", type=Path, help="Path to a square .csv or .npy matrix.")
    parser.add_argument("--output-root", type=Path, default=Path("outputs/traditional_minimal"))
    parser.add_argument("--name", default=None)
    parser.add_argument("--sweep", action="store_true", help="Also run the traditional parameter sweep.")
    args = parser.parse_args()

    result = run_traditional_pipeline(args.matrix, args.output_root, name=args.name)
    if args.sweep:
        result["sweep"] = run_parameter_sweep(args.matrix, args.output_root, name=args.name)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
