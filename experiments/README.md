# Reproducing the Experiments

Install from the repository root as described in [the README](../README.md). The commands below write only to the public checkout's generated-data and outputs directories. A fresh checkout is the simplest way to ensure unmodified synthetic inputs.

## Complete Run

~~~sh
python experiments/reproduce.py
python experiments/check_dynamics.py
python experiments/verify_artifacts.py
python experiments/reproduce.py --group tests
python experiments/collect_results.py
~~~

The first command executes the existing entry points sequentially and stops at the first failure. It writes per-job logs and a JSON receipt. The diagnostic requires the phase result from that run. Structural checks parse SVGs, compare clean/annotated endpoints, and check stress history. The extra test-only receipt identifies the final test run. The last command refreshes compact numeric tables, SVG figures, an environment manifest, and the effective-default configuration snapshot.

PNG previews are derived from the corresponding SVG figures and committed for convenient viewing; collect_results refreshes the numerical evidence and SVG sources, not the PNG renderings.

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

For V2, the historical option name both means **all six** modes. Select one of scientific, expressive_live, peak_aware, peak_aware_soft_pulse, peak_aware_soft_pulse_lite, or peak_aware_coherence_breath to run only that preset.

A2 and V2 require A0 first unless a WAV path is provided as their positional argument. V4 requires P2, A0, and the coherence-breath mode from V2. The grouped command below automatically includes the clean phase prerequisite:

~~~sh
python experiments/reproduce.py --group visuals
~~~

Other groups are tests, layouts, and desktop. The orchestrator gives each desktop smoke run a fresh output directory. When directly calling the desktop self-test, choose an unused output directory because it deliberately refuses to overwrite an existing run.

## Configuration and Time

[baseline.json](configs/baseline.json) is a captured description of dataclass defaults and entry-point overrides. It is not an alternative configuration loader. Edit the appropriate typed configuration or pass it to the Python pipeline API for a new experiment; preserve the baseline report separately.

The verified environment is Python 3.12.14, NumPy 2.5.3, Pillow 12.3.0, Windows. See [execution_receipt.json](../reports/tables/execution_receipt.json) for actual per-command wall times. The initial full run took about four minutes on the local machine; this is not a hardware-independent runtime promise. Rendering and writing files are included.

SVG/HTML viewers use local relative assets and require no network connection after installation. Some browsers restrict local media or SVG animation. The desktop interface can serve its result directory over loopback; no public web deployment is performed.

## Reproduction Boundaries

- The historical full-length music example is documented numerically, not rerun or redistributed.
- A 3x speed control changes playback timing, not numerical integration.
- The initial-condition seeds, phase update count, anchors, and coordinate normalization matter; changing them produces a new experiment.
- The optional Windows binary-build recipe is retained, but a newly bundled executable has not been built or tested in this edition.
- No claims are made about cross-platform GUI packaging or large-graph performance.
