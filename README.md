# GLPD: Graph Layout and Phase Dynamics

*Graph Visualization with Geometric Layouts and Coupled Phase Dynamics*

**What should a graph drawing preserve, and what should its motion mean?**

A weighted adjacency matrix specifies relationships, but neither coordinates nor colors. GLPD builds these representations from two mathematical models: force-directed motion in the plane and coupled phase dynamics on the circle. Geometry makes the network's structure visible; phase supplies an evolving state that can be measured and mapped to color.

[Watch the synchronized demo](reports/demos/README.md) · [Read the project walkthrough](reports/project_walkthrough.md) · [Run the experiments](experiments/README.md)

The central example tells a specific story: **four groups become internally coherent without the whole graph becoming phase-aligned.** Mean within-group order rises from **0.3147 to 0.9994**, while final global order is only **0.0817**. Those statements are compatible, and explaining why is central to the project.

![Three actual trajectory snapshots and curves showing increasing within-group order but low final global order](reports/figures/readme_trajectory.png)

*A deterministic example with 32 vertices and 86 edges. All snapshots share one coordinate scale; curves use all 240 display frames. The four groups and phase anchors are supplied inputs, not communities discovered by the algorithm. Display progress is not solver time. [Trajectory data](reports/tables/readme_trajectory.csv); [figure generator](experiments/render_readme_story.py).*

## 1. One Graph, Two State Spaces

The starting point is a nonnegative, symmetric adjacency matrix $A$, with $A_{ii}=0$. An edge exists when $A_{ij}\gt 0$, and its weight controls interaction strength. The input-cleaning policy is explicit: absolute values, maximum symmetrization, thresholding, and normalization. Consequently, this representation does not preserve the semantics of signed or directed inputs.

The missing information is added in two separate branches:

| State | Mathematical space | Question answered | Numerical model |
| --- | --- | --- | --- |
| Positions $X=(x_1,\ldots,x_n)^\top$ | $\mathbb{R}^{n\times2}$ | Where should vertices lie? | Force balance; alternatively, graph-distance stress |
| Phases $\theta=(\theta_1,\ldots,\theta_n)$ | $(\mathbb{S}^1)^n$ | How aligned are their internal states? | Weighted Kuramoto-type dynamics |

**The branches share $A$, not a feedback loop.** Position does not drive phase, and phase does not move vertices. Their trajectories meet in the renderer, where position, hue, edge weight, and coherence retain distinct meanings. Phase here is a modeled oscillator state, not a measured property of a real network.

## 2. Geometry: Competing Forces, Then a Residual Check

Attraction alone would collapse connected vertices together. Repulsion alone would scatter them. The force model balances weighted attraction, pairwise repulsion, and weak centering. Away from the numerical distance floor, its force is $F=-\nabla E$, with

```math
\begin{aligned}
E(X)={}&\underbrace{\sum_{(i,j)\in E}\frac{aA_{ij}}{3\ell}d_{ij}^{3}}_{\text{attraction}}
-\underbrace{\sum_{i\lt j}bq_{ij}\ell^2\log(d_{ij}/d_0)}_{\text{repulsion}}\\
&+\underbrace{\frac{g}{2}\sum_i\|x_i\|^2}_{\text{centering}}.
\end{aligned}
```

Here $d_{ij}=\lVert x_i-x_j\rVert$, $\ell$ sets a characteristic length, $a,b,g$ set the three force strengths, and $q_{ij}=1+0.08(\deg i+\deg j)$ adjusts repulsion by vertex degree. The reference length $d_0$ changes only an additive constant.

The force specifies **direction**; cooling limits **step size**:

```math
\Delta x_i=\frac{F_i}{\|F_i\|}\min(\|F_i\|,T_r),
\qquad T_r=T_0\rho^r.
```

Zero force gives zero displacement. Larger early steps allow rearrangement; smaller later steps permit refinement. This is deterministic cooling, not Metropolis simulated annealing, and the discrete updates need not decrease energy monotonically.

**Has the layout balanced its forces, or merely stopped because its steps became tiny?** After 3,200 iterations, the mean displacement is about $1.03\times10^{-8}$. Independently evaluated mean force magnitude is also about $1.02\times10^{-8}$, whereas the final cap is $1.47\times10^{-3}$. This supports near force balance in this run, not just temperature-limited motion. A finite-difference check agrees with the potential gradient to $1.66\times10^{-10}$ maximum absolute discrepancy. Neither check proves a local minimum or a global optimum. [Numerical evidence](reports/tables/dynamics_checks.json)

## 3. Phase: Local Coherence Without Global Alignment

Spatial proximity cannot by itself describe an internal dynamical state. Each vertex therefore carries an angle $\theta_i$ modulo $2\pi$, updated by

```math
\dot\theta_i=\omega_i
+K\alpha(t)\sum_j A_{ij}\sin(\theta_j-\theta_i)
+h\alpha(t)\sin(\phi_i-\theta_i).
```

The intrinsic frequency $\omega_i$ is derived from vertex strength. Weighted coupling encourages neighboring phases to align; $K$ sets its gain. The ramp $\alpha(t)$ introduces coupling gradually. The anchor term, with gain $h$ and target $\phi_i$, maintains distinctions between the four supplied groups. Explicit Euler steps advance the phases.

Two measurements separate group agreement from individual edge agreement:

```math
R_S=\left|\frac{1}{|S|}\sum_{i\in S}e^{\mathrm{i}\theta_i}\right|,
\qquad c_{ij}=\frac{1+\cos(\theta_i-\theta_j)}{2}.
```

$R_S$ measures concentration of phases in a set $S$; $c_{ij}$ measures agreement across one edge. Both lie in $[0,1]$. Global order uses all vertices, whereas mean group order averages $R_S$ over the four groups.

| Measurement | Initial | Final | Interpretation |
| --- | ---: | ---: | --- |
| Mean within-group order | 0.3147 | **0.9994** | Each supplied group becomes highly coherent |
| Internal-edge coherence | 0.4981 | **0.9992** | Strong within-group relationships are nearly in phase |
| Bridge-edge coherence | 0.5559 | **0.4297** | Cross-group edges retain substantial phase differences |
| Global order | 0.0057 | **0.0817** | Distinct group directions largely cancel in the circular mean |

Thus, **low global order need not mean local disorder**. Nor does high group order imply stationary phases: the final mean absolute phase velocity remains 0.02453 radians per model-time unit. These are results of an anchored demonstration, not evidence of unsupervised community recovery or complete frequency locking. [Full results](reports/README.md)

## 4. The Mathematical Connection: The Graph Laplacian

The two state spaces are different, but the same weighted Laplacian $L=D-A$, with $D_{ii}=\sum_j A_{ij}$, measures variation over their shared graph:

```math
\begin{aligned}
\operatorname{tr}(X^\top LX)
&=\sum_{(i,j)\in E}A_{ij}\|x_i-x_j\|^2,\\
\frac{K}{2}z^*Lz
&=K\sum_{(i,j)\in E}A_{ij}\bigl(1-\cos(\theta_i-\theta_j)\bigr),
\quad z_i=e^{\mathrm{i}\theta_i}.
\end{aligned}
```

The first expression penalizes geometric disagreement across weighted edges and motivates spectral initialization in the comparison pipelines. The second measures circular disagreement.

In the **unanchored, constant-coupling, identical-frequency** case, after removing the common rotation, the phase model is gradient descent on the second expression. Near equal phases, perturbations satisfy $\dot\eta\approx-KL\eta$. This explains how graph connectivity enters local synchronization. It is a conditional connection, not a convergence theorem for the full anchored, heterogeneous-frequency experiment. The quadratic geometric expression is also **not** the force potential above. [Derivation and assumptions](docs/02_formulation.md)

## 5. A Readable Layout Is Not a Single Objective

Force balance does not necessarily preserve graph distances. To test a different geometric criterion, a separate stress-majorization solver fits Euclidean distances to shortest-path distances $\delta_{ij}$, using edge lengths $1/A_{ij}$ and weights $w_{ij}=\delta_{ij}^{-2}$:

```math
\sigma(X)=\sum_{i\lt j}w_{ij}\bigl(\|x_i-x_j\|-\delta_{ij}\bigr)^2.
```

| Synthetic graph | Force preset: normalized stress | Stress preset: normalized stress |
| --- | ---: | ---: |
| Four-group graph, 32 vertices | 0.1408 | **0.0367** |
| Grid, 16 vertices | 0.1733 | **0.0238** |
| Two-hub bridge, 14 vertices | 0.2285 | **0.0588** |

Normalization divides by $\sum_{i\lt j}w_{ij}\delta_{ij}^2$. The stress presets better satisfy their target criterion on these examples. Initializations and iteration budgets differ, so this is a configured-pipeline comparison, not a controlled ranking of algorithms or visual quality. [Comparison drawings](reports/figures/layout_comparison.png); [evaluation design](docs/04_evaluation.md).

The smaller parameter study also has a useful non-result: `balanced` and `slow_cooling` both stop after 92 updates and return the same metrics. More iterations in the configuration do not force the solver to use them. Likewise, the `compact` preset has a larger reported bounding box than `expanded` after coordinate normalization. These details make the saved configurations and coordinates as useful as the profile names. [Tuning examples](docs/03_methods.md#tuning-the-drawing).

## 6. From Measured States to Visual Expression

![Silent preview of the evolving graph with phase color and measured group order](reports/figures/phase_evolution.gif)

*A silent, nine-second preview sampling 48 of the 240 recorded display states. The coordinate scale stays fixed. [Download the synchronized player](reports/demos/synchronized.html) for both views and audio: on GitHub, save the raw HTML and open it in a browser. The player includes the synthesized WAV and needs no Python installation.*

![Long-exposure rendering of the phase-colored graph using the synthetic-audio workflow](reports/figures/coherence_poster.png)

*A second rendering of the graph trajectories: phase controls hue, adjacency weight controls edge width, and audio modulates exposure and glow. This is an artistic representation, not an additional numerical validation.*

The scientific and expressive views preserve the same numerical states. Long exposure accumulates trajectory marks; coherence-aware glow and audio-responsive pulses change their appearance. A synchronized player places both views on one timeline with 3x playback. Playback speed changes viewing time, not the stored trajectories; changing the phase integration schedule would be a different numerical experiment.

Six audio-response presets explore different compromises: stronger flashes make short attacks visible, soft pulses reduce halo clutter, and the lightest exports sample fewer exposure marks. A separate STFT-to-sparse-matrix artwork pipeline, the archived Matrix Tapestry experiment, and a Windows desktop interface are also included. The examples use synthesized audio; the original commercial soundtrack is excluded. [Visual methods and examples](docs/visual_expression.md); [complete scope](docs/scope.md).

## Contribution and Next Questions

GLPD connects **matrix relations to geometric and circular states, then to measured and expressive views**. Its contribution is the working implementation, the comparisons between different layout objectives, and the visual experiments built around those states. The layout and synchronization methods are established; individual and team contributions are described in [provenance](docs/provenance.md).

The next informative tests are anchor ablations, phase-timestep refinement, and matched-initialization layout comparisons. Larger real networks and perceptual evaluation would be needed before making broader performance or aesthetic claims.

## Reproduce the Results

Python 3.10+; NumPy is the core dependency, with optional Pillow for GIF previews.

~~~sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[images]"
python scripts/run_tests.py
python experiments/reproduce.py
python experiments/check_dynamics.py
python experiments/verify_artifacts.py
# Regenerate the opening figure's SVG and its 240-row data table:
python experiments/render_readme_story.py
# Package the portable player and animated preview:
python experiments/build_viewing_files.py
~~~

After reproduction, open the synchronized player directly; no development server is needed:

~~~text
outputs/visual_showcase/r1_force_phase_and_audio_poster/force_phase_and_audio_poster_synchronized_player.html
~~~

The default generated player references its WAV by relative path, so keep that output tree together. The [portable player](reports/demos/synchronized.html) embeds the same WAV for sharing as one file. Once dependencies are installed, the experiments need neither private coursework files nor a network service. Windows application setup and packaging are described in the [desktop guide](docs/desktop_application.md).

Validation covers automated tests, full reproduction, numerical force checks, generated-file checks, and visual inspection. The [verification record](reports/verification.md) gives the latest results and distinguishes browser, source, and packaged-application checks.

## Explore the Repository

| Follow the argument | Follow the implementation |
| --- | --- |
| [Problem and scope](docs/01_problem.md) | [Matrix and graph data](src/common) |
| [Project walkthrough](reports/project_walkthrough.md) | [Parameter presets](src/traditional_minimal/sweep.py) |
| [Mathematical formulation](docs/02_formulation.md) | [Force layout](src/traditional_minimal), [phase dynamics](src/phase_field_minimal) |
| [Algorithms and complexity](docs/03_methods.md) | [Stress and layout studies](src/traditional_high_order) |
| [Results and limitations](reports/README.md) | [Reproduction guide](experiments/README.md), [evidence tables](reports/tables) |
| [Visual expression](docs/visual_expression.md) | [Expressive renderer](src/art_expressive_renderer), [desktop interface](docs/desktop_application.md) |

Foundational sources: Fruchterman and Reingold on force-directed drawing; Chung on spectral graph theory; Gansner, Koren, and North on stress majorization; Strogatz on coupled oscillators; Allen and Rabiner on the STFT. [Full references](docs/references.md)

Redistribution licensing and complete team attribution remain to be confirmed; no open-source license is currently granted.
