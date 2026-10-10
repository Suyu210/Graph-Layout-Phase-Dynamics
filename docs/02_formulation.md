# Mathematical Formulation

## 1. Logical Structure

~~~mermaid
flowchart TD
  Q[Readable representation of weighted relations] --> A[Clean adjacency A]
  A --> G[Graph structure: edges, degrees, strengths, components]
  G --> X[Geometry X in R n-by-2]
  G --> P[Phases theta on the n-dimensional torus]
  X --> F[Force balance or graph-distance stress]
  P --> C[Group order and edge coherence]
  F --> V[Drawing and animation]
  C --> V
  U[Audio waveform] --> H[STFT and envelope features]
  H --> V
  H --> S[Separate sparse time-frequency artwork]
~~~

The diagram is a model decomposition, not a claim of feedback between all blocks. In particular, the phase update does not use $X$, and the position update does not use $\theta$.

## 2. Graph and Matrix

For a finite square input $M$, the default cleaning operation constructs

```math
A_{ij}=\max(|M_{ij}|,|M_{ji}|),\qquad A_{ii}=0.
```

Entries below the threshold (default $10^{-12}$) are set to zero, then $A$ is divided by its largest entry when that maximum is positive. An all-zero matrix remains zero. These operations define the represented graph; negative and directed inputs do not retain their original semantics.

Let $G=(V,E,A)$, with

```math
V=\{0,\ldots,n-1\},\qquad
E=\{(i,j):i\lt j,\ A_{ij}\gt 0\}.
```

Define the combinatorial degree $k_i$ as the number of neighbors and the strength $s_i=\sum_j A_{ij}$. They are different quantities. The weighted Laplacian is

```math
L=D-A,\qquad D=\mathrm{diag}(s_0,\ldots,s_{n-1}).
```

For a scalar vector $y$,

```math
y^\top Ly=\sum_{(i,j)\in E}A_{ij}(y_i-y_j)^2.
```

For a connected graph, the second eigenvalue is positive. This supports the spectral initialization and a local interpretation of phase relaxation; it is not a theorem about the final nonlinear drawing. See [Chung](references.md).

## 3. Position State and Forces

Let $x_i\in\mathbb R^2$ be the position of vertex $i$, $d_{ij}=\lVert x_i-x_j\rVert$, and $u_{ij}=(x_i-x_j)/d_{ij}$. Let $\ell\gt 0$ be the characteristic length, $a$ and $b$ the attraction and repulsion coefficients, $g$ the centering coefficient, and $q_{ij}=1+0.08(k_i+k_j)$ the degree-based repulsive charge.

Outside the implementation's distance floor, the phase-demonstration layout uses

```math
F_i =
-\sum_{j:(i,j)\in E} \frac{a A_{ij}d_{ij}^{2}}{\ell}u_{ij}
+\sum_{j\ne i}\frac{b q_{ij}\ell^{2}}{d_{ij}}u_{ij}
-g x_i .
```

The first sum is over neighbors irrespective of the stored edge orientation. Attraction pulls linked vertices together; repulsion separates every pair; centering prevents components from drifting indefinitely. The distance dependence follows the force-directed construction of [Fruchterman and Reingold](references.md), with project-specific degree charge and centering. The distance floor is $10^{-6}$ in code. An edge weight is not a literal spring constant in Hooke's law: the implemented attraction magnitude is quadratic in distance.

An ideal potential consistent with these forces is

```math
E(X)=
\sum_{(i,j)\in E}\frac{a A_{ij}}{3\ell}d_{ij}^{3}
-\sum_{i\lt j}b q_{ij}\ell^{2}\log(d_{ij}/d_0)
+\frac{g}{2}\sum_i\|x_i\|^2 ,
```

where $d_0\gt 0$ sets an arbitrary reference length and changes only the additive constant. For $d_{ij}$ above the floor, $F=-\nabla E$. The diagnostic uses $d_0=1$. The ideal expression is not an exact description of the floored collision regime.

This potential explains the competing terms. The solver does not minimize $E$ by a line search, and $E$ need not decrease at every discrete update. Small displacement alone does not certify a stationary point, a local minimum, or a global optimum.

## 4. Cooling Is an Update Rule

With iteration index $r$, temperature is a maximum displacement, not a measured physical temperature:

```math
T_r=T_0\rho^r,\qquad
\Delta x_i=\frac{F_i}{\|F_i\|}
\min(\|F_i\|,T_r),\qquad x_i\leftarrow x_i+\Delta x_i .
```

Zero-force vertices have zero update. The code also suppresses updates below a small force threshold. The main demonstration fixes 3,200 iterations with $T_0=0.010$ and $\rho=0.9994$. This is deterministic cooling in a force solver. There are no Metropolis acceptance probabilities or random uphill moves, so it should not be presented as classical simulated annealing with a global-convergence guarantee.

## 5. A Different Geometric Objective: Stress

Assign each positive edge length $1/A_{ij}$ and let $\delta_{ij}$ be the resulting shortest-path distance, rescaled by the median finite pair distance. Infinite intercomponent distances are replaced by twice the maximum finite distance; this is an explicit display convention.

With $w_{ij}=\delta_{ij}^{-2}$ for $i\ne j$, the separate stress solver targets

```math
\sigma(X)=\sum_{i\lt j}w_{ij}(\|x_i-x_j\|-\delta_{ij})^2,
\qquad
\sigma_{\rm norm}(X)=
\frac{\sigma(X)}{\sum_{i\lt j}w_{ij}\delta_{ij}^{2}}.
```

These all-pairs graph-distance weights $w_{ij}$ are not adjacency weights $A_{ij}$. Stress majorization and force cooling solve different problems. The legacy metric named `weighted_stress` is yet another quantity, an edge-only equal-length proxy; [Evaluation](04_evaluation.md) defines it.

## 6. Circular Phase State

Each $\theta_i$ lies on the circle, represented modulo $2\pi$. Phase describes an internal oscillator state, not a position or an observed physical attribute of these synthetic vertices. The model uses the coupled-oscillator framework reviewed by [Strogatz](references.md), with additional anchors and a ramp:

```math
\dot\theta_i=\omega_i+
K\alpha\sum_j A_{ij}\sin(\theta_j-\theta_i)
+h\alpha\sin(\phi_i-\theta_i).
```

$K$ is the graph coupling gain; $\omega_i$ is the intrinsic frequency derived from standardized vertex strength; $\alpha$ is the scheduled coupling ramp; $h$ and $\phi_i$ are the group-anchor gain and target phase. Anchors are an explicit modeling input.

For the main example, groups are blocks of eight indices and anchor targets are 30, 120, 210, and 300 degrees. Without those supplied labels, the code would not automatically recover these communities.

For a group $S$, circular order and mean phase are defined by

```math
R_S e^{\mathrm{i}\psi_S}=\frac{1}{|S|}\sum_{i\in S}e^{\mathrm{i}\theta_i},
\qquad
c_{ij}=\frac{1+\cos(\theta_i-\theta_j)}{2}.
```

$R_S$ is the magnitude (0 to 1); $\psi_S$ is the circular mean direction, undefined when the complex average is zero. Edge coherence $c_{ij}$ is 1 for equal phases and 0 for opposite phases. Reported internal and bridge coherences are adjacency-weighted averages over the respective edges.

## 7. A Useful, Conditional Mathematical Connection

For an undriven, unanchored, symmetric-coupling model with identical intrinsic frequencies removed in a rotating frame,

```math
V(\theta)=K\sum_{(i,j)\in E}A_{ij}(1-\cos(\theta_i-\theta_j))
=\frac{K}{2}z^*Lz,\quad z_i=e^{\mathrm{i}\theta_i},
```

and $\dot\theta=-\nabla V$. Close to an equal-phase state, small perturbations approximately satisfy $\dot\eta=-KL\eta$. Thus the same Laplacian used for geometric initialization also describes local phase relaxation in this restricted setting.

The implemented demonstration has heterogeneous $\omega$, anchors, a varying ramp, and explicit time steps. The restricted gradient-flow argument is an explanatory derivation, not a convergence proof for that full demonstration. High group order and nonzero phase velocity can coexist, as the [results](../reports/README.md) show.
