"""Run all three desktop pipelines and check that relocated audio remains usable."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import shutil
import sys
import time
from urllib.parse import unquote, urlparse
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from audio_sparse_art.r1_time_frequency_sparse_art.audio_io import (
    synthesize_demo_audio, write_wav_mono16,
)
from desktop_app.application import AppRunRequest, RunMode, run_request


def main() -> None:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    output = ROOT / "outputs/reproduction" / f"desktop_modes_{stamp}"
    output.mkdir(parents=True)
    audio = output / "input demo.wav"
    write_wav_mono16(audio, synthesize_demo_audio(sample_rate=8000, duration_seconds=12), 8000)
    rows = []
    for mode in RunMode:
        start = time.perf_counter()
        progress = []
        result = run_request(
            AppRunRequest(mode, output, audio_path=audio if mode == RunMode.AUDIO_POSTER else None),
            run_id="check", progress=progress.append,
        )
        assert result.primary_artifact.is_file(), mode.value
        manifest = json.loads((result.run_root / "app_run_manifest.json").read_text(encoding="utf-8"))
        assert manifest["mode"] == mode.value
        assert progress[-1] == "Run complete; the primary artifact is ready."
        svg_count = 0
        for path in result.run_root.rglob("*.svg"):
            ET.parse(path)
            svg_count += 1
        assert svg_count > 0
        rows.append({"mode": mode.value, "primary_artifact": result.primary_artifact.relative_to(output).as_posix(),
                     "svg_documents_parsed": svg_count, "wall_seconds": round(time.perf_counter() - start, 3)})
        if mode == RunMode.AUDIO_POSTER:
            relocated = output / "relocated audio run"
            shutil.copytree(result.run_root, relocated)
            player = relocated / result.primary_artifact.relative_to(result.run_root)
            page = player.read_text(encoding="utf-8")
            source = unescape(re.search(r'<source src="([^"]+)"', page).group(1))
            assert not urlparse(source).scheme and not source.startswith("/")
            local_audio = (player.parent / unquote(source)).resolve()
            assert local_audio.is_relative_to(relocated.resolve())
            assert local_audio.read_bytes() == audio.read_bytes()
            audio_hash = hashlib.sha256(local_audio.read_bytes()).hexdigest()
    receipt = {"modes": rows, "relocated_audio_sha256": audio_hash,
               "relocated_audio_relative_source": True, "manual_gui_checked": False}
    (ROOT / "outputs/reproduction/desktop_modes_checks.json").write_text(
        json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
