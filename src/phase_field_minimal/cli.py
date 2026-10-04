from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import run_phase_field_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the phase-dynamics graph visualization system.")
    parser.add_argument("matrix", type=Path)
    parser.add_argument("--output-root", type=Path, default=Path("outputs/phase_field_minimal"))
    parser.add_argument("--name", default=None)
    args = parser.parse_args()
    result = run_phase_field_pipeline(args.matrix, args.output_root, name=args.name)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
