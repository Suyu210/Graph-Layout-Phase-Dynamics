# From a matrix to a moving graph

This walkthrough follows the project from its smallest useful example to the final display. Allow about fifteen minutes with the figures open. The [results](README.md) give the measurements; the [formulation](../docs/02_formulation.md) gives the complete model; the discussion here explains why each part is needed.

## 1. Start with two strong pairs

Consider a four-vertex graph with adjacency matrix

```math
A=\begin{pmatrix}
0&1&0&0\\
1&0&\varepsilon&0\\
0&\varepsilon&0&1\\
0&0&1&0
\end{pmatrix},\qquad 0\lt \varepsilon\ll1.
```

Vertices 1 and 2 form one strongly connected pair; 3 and 4 form another. A weak edge joins the pairs. There are three edges, not six: the two symmetric matrix entries represent the same undirected relation. All four vertices belong to one connected component.

The matrix tells us which relations exist and how strong they are. It gives no drawing coordinates. A useful drawing should keep each pair recognizable while leaving room around the vertices. A useful animation might also show agreement forming rapidly within each pair and more slowly across the weak connection.

Those are two different questions, so the project assigns each vertex two different states: a position $x_i\in\mathbb R^2$ and a phase $\theta_i\in S^1$. Both read the same adjacency matrix. Neither numerical update reads the other state. The four-vertex matrix is an explanatory example; the main recorded experiment uses 32 vertices, 86 edges, and four supplied groups of eight.

The distinction between input and model matters before either solver runs. The implemented cleaning rule removes loops, takes absolute values, symmetrizes by the maximum, thresholds, and rescales. A signed or directed input therefore produces a different mathematical object. See the [matrix convention](../docs/02_formulation.md#2-graph-and-matrix) before interpreting such an input.

## 2. Why the vertices do not collapse

If adjacent vertices only attracted one another, putting every vertex at the same point would be an easy solution. Pairwise repulsion provides the opposing tendency, and a weak centering force prevents the drawing from drifting outward. The force magnitude along an edge grows with $A_{ij}d_{ij}^2$, while the repulsive magnitude decreases like $1/d_{ij}$ away from the distance floor.

A stronger edge consequently changes the balance, but its weight does not prescribe a final distance. Every vertex participates in several interactions at once. The characteristic length is also a scale parameter rather than a promise that all edges will have that length.

The solver takes capped steps along the total force. Its cap $T_r=T_0\rho^r$ falls with iteration number. This makes large early movement and smaller later adjustments possible. It does not perform random uphill moves or Metropolis acceptance.

There is a useful local calculation behind this rule. Write a step as $\Delta x_i=\eta_iF_i$, with $\eta_i=\min(1,T_r/\lVert F_i\rVert)$ for nonzero force. Where the force equals the negative gradient of the ideal potential,

```math
\langle\nabla E,\Delta X\rangle_F=-\sum_i\eta_i\|F_i\|^2\leq0.
```

The direction is downhill. A finite step can still overshoot, so this calculation does not establish decreasing energy at every recorded iteration. The actual implementation also floors very small distances; the [potential derivation](../docs/02_formulation.md#3-position-state-and-forces) states that boundary.

![The same graph early, midway, and late in the demonstration](figures/readme_trajectory.png)

The 3,200-step demonstration finishes with mean displacement about $1.03\times10^{-8}$. Small motion could have been caused by an excessively small cap. Here the separately computed mean force residual is about $1.02\times10^{-8}$, while the final cap is about $1.47\times10^{-3}$. The residual is far smaller, supporting near force balance in this run. A stationary configuration can still be suboptimal. These quantities are recorded in the [numerical checks](tables/dynamics_checks.json).

## 3. The Laplacian connects geometry and agreement

Let $s_i=\sum_jA_{ij}$ and $L=\operatorname{diag}(s)-A$. Expanding the square gives

```math
y^\top Ly=\sum_{\{i,j\}\in E}A_{ij}(y_i-y_j)^2.
```

Strongly connected vertices pay a larger cost for disagreeing in the scalar state $y$. For two coordinate columns the corresponding cost is $\operatorname{tr}(X^\top LX)$. It again favors collapse unless we require a center and a scale:

```math
\min_X\operatorname{tr}(X^\top LX),\qquad
X^\top X=I_2,\quad X^\top\mathbf1=0.
```

On a connected graph with at least three vertices, the second and third Laplacian eigenvectors solve this constrained problem. This explains the spectral initializer in the traditional pipeline. Repeated eigenvalues allow different bases, and disconnected graphs need additional care. The main animation deliberately uses a crowded, mixed initial arrangement instead, so the viewer can follow its movement toward a readable drawing.

Phase agreement has a related expression. With $z_i=e^{\mathrm i\theta_i}$,

```math
V_{\rm pair}=K\sum_{\{i,j\}\in E}A_{ij}[1-\cos(\theta_i-\theta_j)]
=\frac K2z^*Lz.
```

The shared mathematical object is a weighted difference penalty. The full force model contains additional nonlinear attraction, repulsion, and centering, so it cannot be replaced by this single quadratic form. The [references](../docs/references.md) identify the spectral and oscillator background.

## 4. Read synchronization through two oscillators

For two unanchored vertices joined by weight $w$, hold the coupling ramp at $\alpha=1$ and subtract their phase equations. With $\delta=\theta_1-\theta_2$,

```math
\dot\delta=\Delta\omega-2Kw\sin\delta.
```

When their intrinsic frequencies agree and their phases are close, $\dot\delta\approx-2Kw\delta$, giving $\delta(t)\approx\delta(0)e^{-2Kwt}$. Stronger coupling makes small differences decay faster. With unequal frequencies, a locked phase difference requires $|\Delta\omega|\leq2Kw$; under strict inequality the branch with $\cos\delta^*\gt 0$ is locally stable. This is a two-oscillator calculation, not a synchronization test for the whole demonstration.

A corresponding graph calculation is possible near a common phase, with constant coupling, identical frequencies removed in a rotating frame, and no anchors. The linearized equation is $\dot\eta=-KL\eta$. Each eigenmode decays as $e^{-K\lambda_rt}$; the slowest nonconstant mode of a connected graph has time scale approximately $1/(K\lambda_2)$. This explains why weak connections can introduce a slower scale of agreement.

The actual example adds heterogeneous frequencies, a time-varying coupling ramp, and fixed group targets. Those targets help preserve distinct final hues. They also mean that the final color groups cannot be treated as automatically discovered communities.

Even adding an anchor potential does not make the full driven system a simple descent process. If $V$ includes pairwise and fixed-anchor terms, then $\dot\theta=\omega-\alpha\nabla V$ gives

```math
\frac{dV}{dt}=\nabla V^\top\omega-\alpha\|\nabla V\|^2.
```

The frequency term can have either sign. High agreement, phase locking, and a completely stationary phase vector therefore deserve separate checks.

## 5. What the colors show in this experiment

The cyclic fill maps phase around the hue circle. The outer ring displays the supplied group. Edge width describes adjacency weight; edge visibility describes phase coherence. Node area has a minimum size plus an increment determined by strength. The [visual guide](../docs/visual_expression.md) gives the renderer's mappings.

| Quantity in the 32-vertex example | Initial | Final |
| --- | ---: | ---: |
| Mean within-group order | 0.314702 | 0.999445 |
| Internal-edge coherence | 0.498103 | 0.999180 |
| Across-group edge coherence | 0.555910 | 0.429698 |
| Global order | 0.005673 | 0.081718 |

Source: [phase measurements](tables/phase_metrics.json).

Nearly equal phases within each group coexist with different phases between groups. Their circular means can cancel, explaining the small global order. At the endpoint, mean absolute phase velocity is still about 0.02453 radians per model-time unit. The colors have become locally coherent; the whole phase state has not stopped.

The code calls across-group edges `bridge` edges. That label describes the supplied partition; it does not assert that removing each such edge disconnects the graph. Similarly, a group is not a connected component: the demonstration graph is connected.

## 6. Try a second geometric objective

An attractive force drawing need not reproduce graph-theoretic distances well. The stress branch assigns positive edges length $1/A_{ij}$, computes shortest paths, and fits those distances in two dimensions. Its all-pairs objective is different from the force potential and from the legacy edge-length proxy called `weighted_stress`.

![Force and stress presets on three graphs](figures/layout_comparison.png)

For the community, grid, and two-hub examples, the public stress presets yield normalized graph stresses 0.036688, 0.023809, and 0.058782. The force presets yield 0.140794, 0.173337, and 0.228505. Initializers and iteration budgets differ, and stress is the stress solver's own objective. These are useful comparisons of configured pipelines, not an overall ranking of drawing algorithms. The [full table](tables/layout_comparison.csv) retains both methods.

The four-seed study asks another question: how much does the result change with initialization? Its alignment permits a proper rotation but not reflection. A mirrored drawing can therefore register a substantial RMS difference. Keep that convention beside the [sensitivity results](tables/initialization_sensitivity.csv).

Parameter tuning is similarly concrete. The balanced and slow-cooling presets in the basic sweep finish with identical metrics. A slower cooling schedule cannot change an update if the force is already below the cap. The [tuning discussion](../docs/03_methods.md) follows the observed effects rather than assuming every knob improves the picture.

## 7. Add sound without changing the graph

The project has two audio paths. One converts a waveform into a sparse time-frequency matrix and then a separate artwork. The other uses audio features to illuminate the existing graph trajectories. Time and frequency are the axes of the first matrix; they are not vertex indices. In the second path, sound modulates the display without changing edges, forces, or phase coupling.

Long exposure accumulates a history of movement. A bright region may reflect repeated occupancy, so it should not automatically be read as a high-degree region. This is why the project keeps a conventional drawing beside the poster.

### The longer audio experiment

Earlier full-recording runs are retained as historical observations. They used a 44,100 Hz recording lasting 335.1067 seconds. Different audio branches used different windows and frequency bands:

| Historical branch | Frequency bins | Time frames | Nonzero sparse entries |
| --- | ---: | ---: | ---: |
| External-audio sparse artwork | 230 | 3,609 | 36,026 |
| Coherence-breath graph renderer | 515 | 7,215 | 57,686 |

These values come from the corresponding `audio_sparse_art/r2_...` and `r1_peak_aware_coherence_breath` sources in [historical_metrics.csv](tables/historical_metrics.csv). They are not measurements of the current twelve-second synthetic audio.

The artwork also changed through use. Accumulated pulse rings were removed; transient soft halos retained the response to attacks. A lighter variant reduced display samples from 240 to 120 and removed the large live edge-flash layer. The archived HTML players measured 8,111,209 and 2,152,456 bytes, a 73.5% reduction for that historical pair. This is a file-size observation, not a measured speedup. Its exposure counts fell from 7,648 to 3,808 node segments and from 5,048 to 1,674 edge segments; those counts remain in the historical table.

Later sustained passages revealed a limitation of reacting only to sharp peaks. The coherence-breath preset added quiet continuous response to low and middle bands, alongside a separate glow driven by local phase agreement. Three short, faint position trails keep the effect compact. When audio ends, its breath fades; the subtle coherence glow can remain because it describes the graph state.

Matrix Tapestry explored a different representation: matrix rows and columns become a fabric-like structure, edges become threads, and phase supplies dye. Its [figure](figures/matrix_tapestry.png), implementation, tests, and reproduction command are retained, although it was removed from the principal presentation.

## 8. Follow a result back to its source

The separation in the mathematics appears in the software. `common` owns the cleaned graph; layout and phase modules produce distinct arrays; renderers consume those arrays; metrics describe the corresponding states. The desktop application packages three viewing workflows around the same functions. The synchronized player uses one audio clock to drive both panels; 3x playback changes viewing time without adding solver steps.

There is one important timing exception: phase integration is performed between retained display frames. Changing the frame count when generating an experiment changes the number of phase updates. Changing an existing player's speed does not. The [implementation guide](../docs/03_methods.md) and [reproduction commands](../experiments/README.md) preserve that distinction.

For a short presentation, use the trajectory figure to introduce the two states, the phase table to distinguish local from global order, and the paired artwork to explain the audio layer. For a technical discussion, continue with the force residual, the stress comparison, and the effect of supplied anchors. The natural next measurements are matched-budget layout comparisons, an anchor ablation, and timestep refinement. The broader three-graph traditional-versus-phase study remains incomplete; the force-versus-stress figure above answers a different question.
