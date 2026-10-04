# Reproducing the Experiments

Install from the repository root as described in [the README](../README.md). Reproduction writes to the public checkout's generated-data and outputs directories; collection and figure commands refresh files under reports. A fresh checkout is the simplest way to ensure unmodified synthetic inputs.

## Complete Run

~~~sh
python experiments/reproduce.py
python experiments/check_dynamics.py
python experiments/verify_artifacts.py
python experiments/reproduce.py --group tests
python experiments/collect_results.py
python experiments/build_viewing_files.py
~~~

The first command executes 15 workflow commands sequentially and stops at the first failure. It writes per-job logs and a JSON receipt. The diagnostic requires the phase result from that run. Structural checks parse SVGs, compare clean/annotated endpoints, check stress history, and require all six audio presets and their exported files. The extra test-only receipt identifies the final test run. Collection refreshes compact numeric tables, SVG figures, an environment manifest, and the effective-default configuration snapshot. The viewing-file command writes a standalone HTML player with embedded synthetic audio and a silent 48-frame GIF preview.

PNG previews are derived from the corresponding SVG figures and committed for convenient viewing; collect_results refreshes the numerical evidence and SVG sources, not the PNG renderings.

## README Trajectory Figure

~~~sh
python experiments/render_readme_story.py
~~~

This standalone figure command reruns the documented 32-vertex, 240-frame demonstration through the existing numerical APIs. It checks all 31 phase metrics against the recorded baseline before writing [the SVG](../reports/figures/readme_trajectory.svg) and [the per-frame CSV](../reports/tables/readme_trajectory.csv). It requires the installed package but not the full output tree. The committed PNG is a raster preview of that SVG.

All three snapshots use one coordinate transform. The curves plot mean within-group order and global order against normalized display progress, not solver time. Cyclic fill colors encode phase; outer rings encode the supplied groups. The different line styles also distinguish the curves without relying on color.

## Individual Workflows

| ID | Command after python | Main output below outputs |
| --- | --- | --- |
| G1 | scripts/run_traditional_e2e.py | traditional_minimal: three basic graphs and four-profile sweep |
| G2 | scripts/run_traditional_animation.py | traditional_minimal: crowded-initial-state evolution |
| P1 | scripts/run_phase_field_e2e.py | phase_field_minimal: graph, phase/position CSVs, metrics, 90-second animation |
| P2 | scripts/run_phase_field_clean_player.py | phase_field_minimal_clean_player: title-free animation |
| H1-H3 | scripts/run_traditional_high_order_all.py | traditional_high_order: stress solver, four-seed study, six-layout comparison |
| A0 | scripts/make_demo_audio.py | data/generated/demo.wav, not outputs |
| A1 | scripts/run_audio_sparse_art_e2e.py | audio_sparse_art/r1_time_frequency_sparse_art |
| A2 | scripts/run_audio_sparse_art_music.py | audio_sparse_art/external_audio |
| V1 | scripts/run_art_long_exposure_poster.py | art_expressive_renderer/r1_long_exposure_network_poster |
| V2 | scripts/run_art_long_exposure_audio_driven.py --mode both | All six audio-response presets |
| V3 | scripts/run_art_matrix_tapestry.py | Archived Matrix Tapestry extension |
| V4 | scripts/build_synchronized_visual_showcase.py | visual_showcase/r1_force_phase_and_audio_poster |
| D1 | scripts/run_desktop_app.py --self-test --output outputs/my_desktop_check | Headless application smoke test |
| D2 | experiments/check_desktop_modes.py | Actual runs of all three application modes, including an audio folder relocation check |

For V2, the historical option name both means **all six** modes. Select one of scientific, expressive_live, peak_aware, peak_aware_soft_pulse, peak_aware_soft_pulse_lite, or peak_aware_coherence_breath to run only that preset.

A2 and V2 require A0 first unless a WAV path is provided as their positional argument. V4 requires P2, A0, and the coherence-breath mode from V2. The grouped command below automatically includes the clean phase prerequisite:

~~~sh
python experiments/reproduce.py --group visuals
~~~

Other groups are tests, layouts, and desktop. The orchestrator gives each desktop smoke run a fresh output directory. When directly calling the desktop self-test, choose an unused output directory because it deliberately refuses to overwrite an existing run.

## Configuration and Time

[baseline.json](configs/baseline.json) is a captured description of dataclass defaults and entry-point overrides. It is not an alternative configuration loader. Edit the appropriate typed configuration or pass it to the Python pipeline API for a new experiment; preserve the baseline report separately.

The verified environment is Python 3.12.14, NumPy 2.5.3, Pillow 12.3.0, Windows. See [execution_receipt.json](../reports/tables/execution_receipt.json) for actual per-command wall times. Rendering and writing files are included; timings depend on the machine.

SVG/HTML viewers use local relative assets and require no network connection after installation. Some browsers restrict local media or SVG animation. The desktop interface can serve its result directory over loopback; no public web deployment is performed.

## Windows Package Check

After installing the `desktop-build` extra and running [the build command](../docs/desktop_application.md), run:

~~~sh
python experiments/check_windows_package.py
~~~

The build includes `README.txt`, `BUILD_INFO.json`, and `SHA256SUMS.txt`. The check verifies every listed hash, copies the entire application into a new system temporary directory outside the checkout, removes Python environment overrides, and runs the copied executable's traditional self-test. Its temporary copy is retained for inspection. This tests a fresh bundled executable without source imports; it does not exercise visible GUI controls or prove compatibility with another Windows machine. The three source-level application modes are checked separately by D2.

## Documentation Math Check

For Markdown edits, run this separate offline check from the repository root:

~~~sh
python scripts/check_markdown_math.py
~~~

It checks known source hazards and blocked commands; it does not render mathematics or contact GitHub. Follow the [GitHub math conventions](../docs/markdown_math.md) for display fences, inequalities, norms, and upright operator names. Math changes also need a browser check using GitHub's page or current rendering component. A successful Markdown API response or ordinary MathJax preview does not verify GitHub's frontend restrictions. After publication, confirm that the remote files match the checked revision. This documentation check is separate from the numerical reproduction and its recorded test counts.

## Reproduction Boundaries

- The historical full-length music example is documented numerically, not rerun or redistributed.
- A 3x speed control changes playback timing, not numerical integration.
- The initial-condition seeds, phase update count, anchors, and coordinate normalization matter; changing them produces a new experiment.
- The optional Windows build and independent executable self-test have a separate [receipt](../reports/tables/windows_package_checks.json); they are not part of the cross-platform reproduction command.
- No claims are made about cross-platform GUI packaging or large-graph performance.
