"""Check a Windows build after copying it away from the source checkout."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKAGE = ROOT / "outputs/desktop_app/app_r1_windows_portable/GraphVisualization"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=DEFAULT_PACKAGE)
    args = parser.parse_args()
    if os.name != "nt":
        raise SystemExit("This check exercises the Windows executable and requires Windows.")
    package = args.package.resolve()
    checksums = (package / "SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines()
    for row in checksums:
        digest, relative = row.split("  ", 1)
        assert hashlib.sha256((package / relative).read_bytes()).hexdigest() == digest, relative
    work = Path(tempfile.mkdtemp(prefix="glpd_portable_check_"))
    assert not work.is_relative_to(ROOT)
    copied = work / "GraphVisualization"
    shutil.copytree(package, copied)
    assert not (work / "src").exists()
    assert list(copied.rglob("_tkinter.pyd")), "Tkinter was not included in the package."
    executable = copied / "GraphVisualization.exe"
    output = work / "result"
    env = {key: value for key, value in os.environ.items()
           if key.upper() not in {"PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"}}
    start = time.perf_counter()
    run = subprocess.run([str(executable), "--self-test", "--output", str(output)],
                         cwd=work, env=env, creationflags=subprocess.CREATE_NO_WINDOW,
                         timeout=120, check=True)
    result = json.loads((output / "self_test_result.json").read_text(encoding="utf-8"))
    assert result["status"] == "ok" and result["primary_exists"]
    assert Path(result["primary_artifact"]).is_file()
    receipt = {"platform": "Windows", "returncode": run.returncode,
               "wall_seconds": round(time.perf_counter() - start, 3),
               "package_files": len(checksums), "sha256_manifest_verified": True,
               "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
               "working_directory_outside_checkout": True, "python_environment_removed": True,
               "tkinter_included": True, "traditional_self_test_passed": True,
               "manual_gui_checked": False}
    target = ROOT / "outputs/reproduction/windows_package_checks.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    print(f"Independent test copy retained at {work}")


if __name__ == "__main__":
    main()
