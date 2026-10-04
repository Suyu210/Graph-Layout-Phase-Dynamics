from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Callable

import numpy as np

from art_expressive_renderer.r1_long_exposure_network_poster.audio_driven import (
    peak_aware_coherence_breath_audio_config,
    run_audio_driven_long_exposure_pipeline,
)
from common.matrix_io import load_matrix, write_matrix_csv
from common.sample_matrices import community_32_matrix
from phase_field_minimal.pipeline import run_phase_field_pipeline
from traditional_minimal.animation import run_traditional_animation
from traditional_minimal.force_layout import ForceLayoutConfig


ProgressCallback = Callable[[str], None]


class RunMode(str, Enum):
    TRADITIONAL = "traditional"
    PHASE = "phase"
    AUDIO_POSTER = "audio_poster"


@dataclass(frozen=True)
class AppRunRequest:
    mode: RunMode
    output_root: Path
    matrix_path: Path | None = None
    audio_path: Path | None = None


@dataclass(frozen=True)
class AppRunResult:
    mode: RunMode
    run_root: Path
    primary_artifact: Path
    artifacts: dict[str, str | int | float]


def default_output_root() -> Path:
    return Path.home() / "Documents" / "GraphVisualization" / "outputs"


def validate_request(request: AppRunRequest) -> None:
    if request.matrix_path is not None:
        matrix_path = Path(request.matrix_path)
        if not matrix_path.is_file():
            raise FileNotFoundError(f"Matrix file not found: {matrix_path}")
        if matrix_path.suffix.lower() not in {".csv", ".txt", ".npy"}:
            raise ValueError("Matrix input must be CSV, TXT, or NPY.")
        matrix = load_matrix(matrix_path)
        if not np.isfinite(matrix).all():
            raise ValueError("Matrix contains NaN or infinity.")
        if not 2 <= matrix.shape[0] <= 128:
            raise ValueError("The desktop application supports square matrices of order 2 to 128.")

    if request.mode == RunMode.AUDIO_POSTER:
        if request.audio_path is None:
            raise ValueError("Audio mode requires a WAV file.")
        audio_path = Path(request.audio_path)
        if not audio_path.is_file():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        if audio_path.suffix.lower() != ".wav":
            raise ValueError("Audio mode currently supports WAV files only.")


def run_request(
    request: AppRunRequest,
    *,
    progress: ProgressCallback | None = None,
    run_id: str | None = None,
) -> AppRunResult:
    validate_request(request)
    notify = progress or (lambda _message: None)
    output_root = Path(request.output_root).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    matrix_path = _resolve_matrix(request.matrix_path, output_root)
    batch_id = run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
    run_root = output_root / f"{batch_id}_{request.mode.value}"
    run_root.mkdir(parents=True, exist_ok=False)
    run_name = _safe_name(matrix_path.stem)

    notify("Inputs validated; preparing the run directory.")
    if request.mode == RunMode.TRADITIONAL:
        result = _run_traditional(matrix_path, run_root, run_name, notify)
    elif request.mode == RunMode.PHASE:
        result = _run_phase(matrix_path, run_root, run_name, notify)
    else:
        result = _run_audio(request, matrix_path, run_root, run_name, notify)

    manifest = {
        "mode": request.mode.value,
        "matrix_path": str(matrix_path),
        "audio_path": str(request.audio_path) if request.audio_path else None,
        "run_root": str(run_root),
        "primary_artifact": str(result.primary_artifact),
        "artifacts": result.artifacts,
    }
    (run_root / "app_run_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    notify("Run complete; the primary artifact is ready.")
    return result


def _resolve_matrix(matrix_path: Path | None, output_root: Path) -> Path:
    if matrix_path is not None:
        return Path(matrix_path).expanduser().resolve()
    sample_path = output_root / "_inputs" / "community_32.csv"
    if not sample_path.exists():
        write_matrix_csv(sample_path, community_32_matrix())
    return sample_path


def _run_traditional(
    matrix_path: Path,
    run_root: Path,
    run_name: str,
    notify: ProgressCallback,
) -> AppRunResult:
    notify("Computing the weighted layout with a cooling schedule.")
    config = ForceLayoutConfig(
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
    )
    artifacts = run_traditional_animation(
        matrix_path,
        run_root,
        name=run_name,
        config=config,
        capture_every=24,
        max_frames=150,
        duration_seconds=60.0,
        stretch_motion=True,
        initial_mode="diverse",
        initial_spread=0.018,
        initial_seed=41,
    )
    return AppRunResult(
        mode=RunMode.TRADITIONAL,
        run_root=run_root,
        primary_artifact=Path(str(artifacts["animation"])),
        artifacts=artifacts,
    )


def _run_phase(
    matrix_path: Path,
    run_root: Path,
    run_name: str,
    notify: ProgressCallback,
) -> AppRunResult:
    notify("Computing layout and weighted Kuramoto phase dynamics.")
    artifacts = run_phase_field_pipeline(
        matrix_path,
        run_root,
        name=run_name,
        duration_seconds=90.0,
        minimal_ui=True,
        render_gif=False,
    )
    return AppRunResult(
        mode=RunMode.PHASE,
        run_root=run_root,
        primary_artifact=Path(str(artifacts["phase_animation_player"])),
        artifacts=artifacts,
    )


def _run_audio(
    request: AppRunRequest,
    matrix_path: Path,
    run_root: Path,
    run_name: str,
    notify: ProgressCallback,
) -> AppRunResult:
    assert request.audio_path is not None
    media_dir = run_root / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    source_audio = Path(request.audio_path).resolve()
    local_audio = media_dir / _safe_audio_name(source_audio.name)
    shutil.copy2(source_audio, local_audio)
    notify("Extracting audio features and rendering coherence-modulated exposure.")
    artifacts = run_audio_driven_long_exposure_pipeline(
        matrix_path,
        local_audio,
        run_root,
        name=f"{run_name}_audio",
        poster_config=peak_aware_coherence_breath_audio_config(),
        audio_source_mode="relative",
    )
    return AppRunResult(
        mode=RunMode.AUDIO_POSTER,
        run_root=run_root,
        primary_artifact=Path(str(artifacts["audio_synced_player"])),
        artifacts=artifacts,
    )


def _safe_name(value: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in value).strip("_")
    return safe or "matrix_graph"


def _safe_audio_name(value: str) -> str:
    stem = _safe_name(Path(value).stem)
    return f"{stem}.wav"
