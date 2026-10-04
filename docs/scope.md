# Experiments and deliverables

The project began with five questions: how a matrix becomes a graph, how a physical layout model works, how to implement it, what parameter changes do, and how color carries information. Later experiments extend those questions to phase dynamics, graph-distance stress, sound, and animated rendering.

This index includes the original experiments and delivery formats. A historical result is distinguished from a run reproduced with the current inputs. Earlier document versions and private recordings are represented by the relevant methods, observations, and viewing files.

## Numerical work

| Question or experiment | Where to read or run it | What has been checked |
| --- | --- | --- |
| Matrix validation, cleaning, graph statistics, and heatmaps | [Input contract](../data/README.md); [common code](../src/common); [basic pipeline](../scripts/run_traditional_e2e.py) | Three deterministic small graphs; finite-value and graph-construction tests |
| Spectral initialization and force-directed placement | [Formulation](02_formulation.md); [methods](03_methods.md); [force solver](../src/traditional_minimal/force_layout.py) | Static drawings, energy-gradient consistency, and a separate force residual |
| Cooling, full trajectories, and parameter tuning | [Parameter study](../reports/README.md#3-parameters-and-initialization); [animation](../scripts/run_traditional_animation.py) | Four parameter presets; 3,200-step dynamic example; actual displacement and force are distinguished |
| Phase coupling, node hue, group rings, and edge coherence | [Phase model](02_formulation.md); [phase workflow](../scripts/run_phase_field_e2e.py) | Anchored 240-frame example, local/global order, internal/bridge coherence, and final phase velocity |
| Title-free animation | [Clean player workflow](../scripts/run_phase_field_clean_player.py) | Numerical endpoints match the annotated version |
| Shortest-path stress majorization | [Stress implementation](../src/traditional_high_order/h1_stress_majorization); [objective history](../reports/figures/stress_history.png) | Coordinates, recorded stress history, numerical tests |
| Initialization sensitivity | [Four-seed study](../src/traditional_high_order/h2_stability_suite); [results](../reports/tables/initialization_sensitivity.csv) | Both solvers, stress variation, and proper-rotation RMS; reflection is excluded |
| Three-graph force/stress comparison | [Comparison drawings](../reports/figures/layout_comparison.png); [all metrics](../reports/tables/layout_comparison.csv) | Six configured runs; their initializations and budgets differ |
| Complexity and hardware | [Algorithmic costs](03_methods.md#computational-cost-and-hardware) | Costs of the implemented loops and dense linear algebra; command wall times in the [run record](../reports/tables/execution_receipt.json) |

## Sound and visual experiments

| Experiment | Where it appears | Interpretation |
| --- | --- | --- |
| Synthetic STFT and sparse-matrix artwork | [Audio method](visual_expression.md); [artwork](../reports/figures/sparse_audio.png); [source](../src/audio_sparse_art) | Four-second motif, dense/sparse matrices, coordinate list, and animation |
| External full-length recording | [Longer-audio observations](../reports/project_walkthrough.md#the-longer-audio-experiment); [historical table](../reports/tables/historical_metrics.csv) | The original approximately 335-second run is retained as historical results. The WAV workflow is rerun with a twelve-second synthesized input |
| Long exposure without audio | [Poster](../reports/figures/long_exposure.png); [renderer](../src/art_expressive_renderer/r1_long_exposure_network_poster) | Accumulated marks from the stored graph trajectories |
| Scientific and expressive-live audio modes | [Visual presets](visual_expression.md); [entry point](../scripts/run_art_long_exposure_audio_driven.py) | Audio features modulate exposure; they do not change adjacency or the solvers |
| Peak-aware, soft-pulse, lightweight, and coherence-breath variants | [Preset details and tradeoffs](visual_expression.md); [results](../reports/README.md#4-audio-and-visual-extensions) | All six audio presets are generated; element counts check structure, not perceptual quality |
| Matrix Tapestry | [Retained experiment](visual_expression.md); [figure](../reports/figures/matrix_tapestry.png); [source](../src/art_expressive_renderer/r2_matrix_tapestry_network_fabric) | Implemented and rerun; omitted from the final main showcase by the original scope decision |

## Reading, viewing, and running

| Original form | Available here | Current status |
| --- | --- | --- |
| Research report and mathematical guide | [Worked project walkthrough](../reports/project_walkthrough.md), [model](02_formulation.md), [algorithms](03_methods.md), [evaluation](04_evaluation.md), [results](../reports/README.md) | Covers the five starting questions, derivations, comparisons, extensions, and remaining research questions |
| Slides and speaker explanations | [Walkthrough](../reports/project_walkthrough.md) with worked examples, figures, and questions for discussion | Reorganized as a readable illustrated account; original slides, team edits, and speaker files stay outside this repository |
| Full two-panel demonstration and 1x/3x video | [Standalone audiovisual player](../reports/demos/README.md); [silent animated preview](../reports/figures/phase_evolution.gif) | Full trajectory, embedded synthetic audio, play/pause/seek and 3x controls. Browser playback checked; this is a replacement viewing format, not a reissue of the original soundtrack video |
| Desktop matrix/audio selection and local viewing | [Desktop guide](desktop_application.md); [application source](../src/desktop_app) | All three numerical modes run; local-server confinement and relocated audio are checked. Interactive GUI use remains unverified |
| Portable Windows executable | [Build and package check](desktop_application.md#windows-build) | Fresh build and relocated executable self-test pass. The build is available locally; no remote release or cross-machine compatibility claim |

## Requirements still open

The original plan included a traditional-versus-phase comparison across at least three matrix families. That broader experiment remains incomplete. The force-versus-stress study above answers a different question and does not satisfy it. [Evaluation](04_evaluation.md) explains the comparison conditions needed.

Graphviz was an optional baseline, not a completed experiment. GPU/FMM acceleration, larger real networks, anchor ablations, phase-timestep refinement, and perceptual evaluation remain unimplemented or untested.

The final group presentation also proposed sparse or multilevel layouts for larger networks, robustness checks across network sizes, live controls for layout and color parameters, and accessible exploration with color-vision-safe palettes and 3D views. These remain future directions. The current desktop interface selects among existing workflows; it does not provide that proposed live parameter editor. Color-vision testing and 3D/VR exploration have not been completed.

[Verification](../reports/verification.md) records the current checks. [Provenance](provenance.md) describes the team contribution and licensing questions that still require confirmation before distribution.
