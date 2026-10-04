# Graph Visualization with Geometric Layouts and Coupled Phase Dynamics

**GLPD: Graph Layout and Phase Dynamics**

A weighted adjacency matrix tells us which vertices are related, but does not tell us where to draw them or how to represent evolving agreement. This project separates those questions: a geometric solver produces positions, and a Kuramoto-type model produces circular phase states. Both read the same graph. A renderer combines them without feeding visual effects back into the numerical models.

![Force-directed and stress-majorization drawings of three synthetic graphs](reports/figures/layout_comparison.png)

The figure compares two configured pipelines, not identical-initialization trials. Quantitative results and comparison conditions are in [Results](reports/README.md).

## What Is Implemented

- Matrix validation and conversion to a nonnegative, undirected weighted graph.
- Laplacian spectral initialization, force-directed layout with cooling, and a separate shortest-path stress-majorization solver.
- Initialization-sensitivity checks, a four-profile parameter sweep, and graph-specific layout metrics.
- Weighted phase coupling with optional predefined group anchors; local order and edge-coherence measurements.
- Static drawings, clean animations, long-exposure rendering, six audio-response variants, and synchronized two-view playback with 3x speed.
- A separate STFT-to-sparse-matrix artwork pipeline, an archived Matrix Tapestry experiment, and a Windows desktop interface.

This is an educational computational project, not a new graph-drawing or synchronization theorem. Its contribution is the implementation, integration, parameter choices, controlled demonstrations, and explicit separation of numerical evidence from visual interpretation. See [provenance and contribution boundaries](docs/provenance.md).

## Main Observations

On the deterministic 32-vertex, 86-edge example, mean within-group phase order increases from **0.3147 to 0.9994**, while cross-group edge coherence ends at **0.4297**. The groups and phase anchors are supplied, not discovered. On three small synthetic graphs, the stress-majorization presets achieve lower normalized graph-distance stress than the force presets; neither this metric nor the drawings establish universal visual superiority.

The force solution has a small independently checked residual. The phase endpoint is highly coherent within groups but still has nonzero phase velocity. These are different notions of stability.

## Run Locally

Python 3.10 or later is required. The core uses NumPy; Pillow is optional for GIF previews.

~~~sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[images]"
python scripts/run_tests.py
python experiments/reproduce.py
python experiments/check_dynamics.py
~~~

The full reproduction uses generated matrices and a synthesized audio signal. It does not need the original coursework folder, a music download, or a network service. Installation does require obtaining the listed Python dependencies. A newly built standalone executable is **not** included.

After reproduction, open:

~~~text
outputs/visual_showcase/r1_force_phase_and_audio_poster/force_phase_and_audio_poster_synchronized_player.html
~~~

The page inlines both SVG animations and references the generated WAV by a relative path. Keep that audio file with the output tree when sharing; the HTML alone is not a self-contained audiovisual package. No development server is required.

## Read the Research

| Question | Document |
| --- | --- |
| What problem is being addressed? | [Problem and scope](docs/01_problem.md) |
| What do the states and objectives mean? | [Mathematical formulation](docs/02_formulation.md) |
| How are they computed, and at what cost? | [Methods and implementation](docs/03_methods.md) |
| Which claims can the experiments test? | [Evaluation design](docs/04_evaluation.md) |
| What was actually observed? | [Results and limitations](reports/README.md) |
| How can each experiment be reproduced? | [Experiment guide](experiments/README.md) |
| What happened to the visual extensions? | [Visual expression](docs/visual_expression.md), [scope record](docs/scope.md) |

Current checks, environment, and unverified surfaces are recorded in [Verification](reports/verification.md). Third-party methods are cited in [References](docs/references.md). Redistribution licensing and complete team attribution remain to be confirmed; no open-source license is asserted by this local edition.
