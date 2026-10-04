from __future__ import annotations

import argparse
import json
from pathlib import Path

from .application import AppRunRequest, RunMode, run_request


def main() -> None:
    parser = argparse.ArgumentParser(description="Matrix Graph Visualization desktop application")
    parser.add_argument("--self-test", action="store_true", help="run a packaged traditional-mode smoke test")
    parser.add_argument("--output", type=Path, help="output root for self-test")
    args = parser.parse_args()

    if args.self_test:
        output = (args.output or Path.cwd() / "desktop_app_self_test").resolve()
        result = run_request(
            AppRunRequest(mode=RunMode.TRADITIONAL, output_root=output),
            run_id="self_test",
        )
        receipt = {
            "status": "ok",
            "run_root": str(result.run_root),
            "primary_artifact": str(result.primary_artifact),
            "primary_exists": result.primary_artifact.is_file(),
        }
        output.mkdir(parents=True, exist_ok=True)
        (output / "self_test_result.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return

    from .gui import run_gui

    run_gui()


if __name__ == "__main__":
    main()
