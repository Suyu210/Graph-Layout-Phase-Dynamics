# Algorithms and Implementation

## Strategy

| Choice | Mathematical role | Tradeoff |
| --- | --- | --- |
| Spectral initialization | Low-Laplacian-energy coordinates before local refinement | Dense eigendecomposition; repeated zero eigenvalues complicate disconnected graphs |
| Force solver with cooling | Balance attraction, repulsion, and centering | Intuitive parameters, but no global-optimality certificate |
| Stress majorization | Fit all-pairs graph-theoretic distances | A stated objective and descent construction, at higher preprocessing cost |
| Anchored phase dynamics | Demonstrate agreement within supplied groups while retaining between-group hue separation | Interpretable demonstration, not unsupervised discovery |
| Shared read-only rendering | Keep display choices separate from numerical states | Visual clarity still needs inspection beyond scalar metrics |

## Algorithm 1: Matrix to Graph and Initial Coordinates

1. Load comma-delimited CSV/TXT or NPY; reject nonsquare or nonfinite input.
2. Clean into $A$ as specified in [Formulation](02_formulation.md), recording the loss of sign, direction, and loops.
3. Build one edge per positive upper-triangular entry; compute degree, strength, and connected components.
4. Form $L=D-A$. For the traditional spectral path, take eigenvector columns 1 and 2 after sorting eigenvalues, then center and scale the coordinates.

~~~text
A <- clean(load(M))
G <- adjacency, edge list, degree, strength, connected components
if n < 3 or A is zero:
    X0 <- circular layout
else:
    eigenvalues, U <- symmetric_eigensolver(diag(A*1) - A)
    X0 <- center_and_scale(U[:, 1:3])
~~~

Only the first zero mode is skipped. On disconnected graphs, additional zero modes may enter the embedding; the implementation is not a component-aware spectral embedding. The main animation instead uses a deliberately crowded, diverse initial state with fixed seed 41, spread 0.018, and solver jitter.

## Algorithm 2: Force-Directed Refinement

~~~text
X <- X0 + small seeded jitter
T <- initial_temperature
for r in 0 .. iterations-1:
    F <- pairwise repulsion + edge attraction - gravity * X
    move_i <- normalize(F_i) * min(norm(F_i), T)
    X <- X + move
    record mean norm(move_i)
    capture selected frames
    T <- cooling * T
    stop only if the configured minimum iteration count and tolerance allow it
return X, displacement history, captured positions
~~~

The slow demonstration fixes the iteration count. The traditional default and parameter-sweep configurations have different stopping rules and output normalization. A displacement trace from one preset should not be compared with another without checking these choices.

For diagnostics, inspect both mean displacement and the *unclipped* force residual. If temperature is tiny, small moves can hide a large residual. The public consistency check also compares one solver update with the analytically computed force and checks $F=-\nabla E$ numerically away from collisions.

## Algorithm 3: Weighted Phase Evolution

The phases start in stratified random angular bins, permuted with seed 413. Intrinsic frequencies are 0.03 times standardized strengths (using a safe scale when strengths are constant).

~~~text
theta, omega <- initialize from graph and phase seed
targets <- equally spaced angles for supplied index-block groups
hold initial phases for the first 10% of frame transitions
for each remaining transition:
    alpha <- progress ^ 1.35
    repeat 3 times:
        drift_i <- omega_i
                   + 0.13 * alpha * sum_j A_ij * sin(theta_j - theta_i)
                   + 0.25 * alpha * sin(target_i - theta_i)
        theta <- (theta + 0.045 * drift) modulo 2*pi
    record theta and group/edge metrics
~~~

The implementation advances phase dynamics per retained display-frame transition. Changing playback speed after generation only changes viewing time; changing the number of frames used to *generate* the phase trajectory changes the number of phase updates. This is a real discretization dependency, not a purely cosmetic parameter.

## Stress Majorization and Stability

The stress branch computes weighted shortest paths, obtains an initial embedding with classical multidimensional scaling, and iterates a standard majorization update [Gansner et al.](references.md):

```math
X_{\rm new}=V^\dagger B(X)X,
```

where $V$ is the Laplacian of the all-pairs stress weights. The off-diagonal entries of $B$ are

```math
B_{ij}(X)=-\frac{w_{ij}\delta_{ij}}{\max(d_{ij},\varepsilon)},\qquad i\ne j,
```

where $\varepsilon$ is the distance floor; each diagonal is minus its row sum. Centering removes the translation ambiguity; $V^\dagger$ is the pseudoinverse. The classical exact majorization construction gives nonincreasing stress, but numerical tolerances and distance regularization must still be checked. The objective is nonconvex; this is not a global-minimum guarantee.

The initialization study uses four seeds and compares centered, scale-normalized layouts after a proper rotation. Reflection is deliberately excluded by the implementation. Consequently, mirror-equivalent drawings may still have a large reported RMS difference.

## Display Time and Audio

Layout animation can resample a recorded path approximately uniformly in cumulative vertex motion. This spreads rapid early changes over more viewing time while preserving the sampled endpoints; interpolation does not add numerical optimization steps.

The audio branch computes windowed Fourier magnitudes and band/envelope features. Per-frame thresholding plus top-k selection produces a sparse time-frequency matrix. Graph-art rendering uses those features to modulate exposure, flashes, and halos. It does not change $A$, force parameters, or phase coupling. [Visual expression](visual_expression.md) records each variant and its limits.

## Tuning the Drawing

Start with the symptom in the drawing, then identify the relevant model term. The directions below follow the implemented equations; they are starting points for comparison, not guarantees about the final nonconvex layout.

| Symptom | Parameters to inspect | Tradeoff to check |
| --- | --- | --- |
| Vertices crowd together | Increase `repulsion` relative to `attraction`; inspect the force residual | More separation can stretch edges and enlarge the raw layout |
| Linked groups pull apart | Increase `attraction` or `gravity` | Strong attraction can crowd a group; gravity also compresses distances between components |
| Early motion jumps too far | Reduce `initial_temperature` | Smaller steps can require more updates |
| Motion stops before the forces balance | Compare force magnitudes with the temperature; adjust `cooling`, budget, and stopping tolerance | A larger budget has no effect if early stopping triggers first |
| Group colors align too quickly | Reduce `phase_coupling` or delay the ramp | Weaker coupling can leave larger phase differences at the end |
| Distinct groups converge toward similar hues | Inspect anchor targets and `community_phase_anchor_strength` | Stronger anchors make the supplied labels more influential |
| The initial color mixture is hard to see | Increase `phase_initial_hold_fraction` | Holding longer leaves fewer phase-update transitions at a fixed frame count |
| Bright halos obscure vertices | Reduce rendering gains or choose a soft-pulse preset | Less glow makes weak musical events less visible; the numerical states are unchanged |

The [four-profile sweep](../src/traditional_minimal/sweep.py) uses the same `community_8` matrix, spectral initialization, and solver seed. It changes several settings together:

| Preset | Attraction | Repulsion | Gravity | Cooling | Maximum updates | Actual updates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `balanced` | 0.055 | 0.045 | 0.025 | 0.965 | 220 | 92 |
| `compact` | 0.075 | 0.030 | 0.045 | 0.965 | 220 | 73 |
| `expanded` | 0.040 | 0.075 | 0.015 | 0.965 | 220 | 107 |
| `slow_cooling` | 0.055 | 0.045 | 0.025 | 0.985 | 320 | 92 |

`balanced` and `slow_cooling` return identical recorded metrics: mean edge length 0.740618 and the edge-length proxy 0.331474. Both reach the displacement stopping condition before their budgets. The slower schedule therefore buys no measured improvement in this run.

The names also need care. The reported bounding-box area is 2.650501 for `compact` and 2.389511 for `expanded`. The solver recenters and rescales each final drawing so its largest absolute coordinate is one before those metrics are computed. These areas describe shape in normalized coordinates; they cannot establish that the raw compact layout occupies more space. [Complete sweep table](../reports/tables/parameter_sweep.csv).

For a new matrix, keep its cleaning settings and initial coordinates fixed, change one parameter family, and inspect both the saved coordinates and the rendered drawing. Record the final force residual, the appropriate distance metric, and any visible overlap. For phase changes, also record the anchor strength, integration step, and number of updates: changing the frame count currently changes the numerical phase trajectory.

## Implementation Map and Interfaces

| Component | Source | Main interface |
| --- | --- | --- |
| Graph data | common | finite n-by-n matrix -> GraphData(A, edges, degrees, strengths, components) |
| Spectral and force methods | traditional_minimal | GraphData + X0 + configuration -> X, displacement history, frames |
| Stress and sensitivity | traditional_high_order | GraphData + configuration -> X, stress history, comparison tables |
| Phase dynamics | phase_field_minimal | GraphData + frame count + configuration -> phase frames and frequencies |
| Audio features | audio_sparse_art | mono waveform + sample rate -> time/frequency axes, dense and sparse matrices |
| Rendering | common, phase_field_minimal, art_expressive_renderer | graph + numerical states + display configuration -> SVG/HTML and optional GIF |
| Desktop application | desktop_app | validated request -> result directory, primary artifact, manifest |

GraphData is shared; geometric and phase arrays are distinct. Rendering consumes states rather than altering them. The old internal package name phase_field_minimal is retained for compatibility; it implements graph phase dynamics, not a phase-field partial differential equation.

## Computational Cost and Hardware

For $n$ vertices, $m$ edges, $r$ iterations, and $f$ stored frames:

- Matrix storage and cleaning cost $O(n^2)$; the dense spectral solve costs $O(n^3)$.
- One force update costs $O(n^2+m)$; storing trajectories costs $O(fn)$. Python pair loops limit scaling.
- One dense phase update costs $O(n^2)$, even when many $A$ entries are zero.
- Floyd-Warshall shortest paths and the stress pseudoinverse each cost $O(n^3)$; a planar majorization update uses $O(n^2)$ work and memory.
- STFT work is approximately $O(N_{\mathrm{frames}}W\log W)$ for window size $W$. The current per-column sparse selector sorts candidates; worst case $O(N_{\mathrm{frames}}N_{\mathrm{bins}}\log N_{\mathrm{bins}})$.
- Long-exposure output can grow with sampled edges and vertices across frames. Lite presets reduce display sampling and SVG complexity, not the underlying graph size.

These are implementation-level operation counts, not measured speedups. NumPy delegates dense linear algebra to CPU libraries, while the force loop and SVG construction run on the CPU. There is no GPU implementation or CPU-versus-GPU benchmark. A sparse phase kernel or accelerated repulsion would be a future change requiring fresh verification.
