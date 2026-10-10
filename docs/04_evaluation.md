# Evaluation Design

## Questions and Appropriate Evidence

| Question | Evidence retained | What it does not establish |
| --- | --- | --- |
| Does the cleaned matrix define the intended graph? | Shape/finite-value checks; symmetry, loop removal, edge count, degree/strength and components | Preservation of sign or direction |
| Has the force iteration nearly equilibrated? | Displacement history, temperature, independently reconstructed force residual | Global optimality or absence of unstable stationary points |
| Does a drawing fit graph distances? | Normalized all-pairs shortest-path stress | Objective visual beauty or performance on unseen networks |
| Are supplied groups phase-coherent? | Mean group order, internal and bridge coherence, phase velocity | Unsupervised community discovery or phase stationarity |
| Is the result sensitive to initialization? | Four-seed layouts, stress, overlap, proper-rotation RMS | Statistical generalization over all initial states |
| Is the display faithful to its inputs? | Numeric endpoint checks, edge-weight mappings, SVG checks, static figures | Perceptual effectiveness for every viewer or browser |
| How much structure survives audio sparsification? | Nonzero density and retained squared-magnitude fraction | Audio reconstruction quality or literal acoustic-energy retention |

## Three Geometric Quantities Must Not Be Conflated

1. **Force potential $E(X)$:** the cubic-attraction/log-repulsion/centering expression associated with the force field outside its distance floor.
2. **Graph-distance stress:** the all-pairs objective $\sigma$ and normalized $\sigma_{\mathrm{norm}}$ defined in [Formulation](02_formulation.md), minimized by the stress-majorization branch.
3. **Legacy `weighted_stress` metric:** $\sum_{(i,j)\in E}A_{ij}(d_{ij}-0.55)^2$. This is an equal-edge-length proxy. It is neither $E$ nor all-pairs stress.

Overlap count uses a fixed center-distance threshold of 0.035 in numerical coordinates. It does not test the actual radii of rendered nodes or halos. The figures also fit coordinates to their panels, sometimes with separate horizontal and vertical scaling; numerical distance ratios should be read from the coordinates and metrics, not measured off those images. Screen-space overlap and numerical overlap are different checks.

## Experimental Conditions

### Main force-plus-phase example

The community_32 generator has 32 vertices, 86 edges, four known groups, and one connected component. The crowded initial layout uses seed 41 and spread 0.018. Force parameters and phase parameters are saved in [the configuration snapshot](../experiments/configs/baseline.json). Layout runs for 3,200 iterations; phase trajectories use 240 frames. Clean and annotated players should share their numerical endpoints.

The phase report's large within-group order must be read together with the nonzero anchor gain $h=0.25$ and supplied index blocks. This experiment tests the behavior of that construction, not whether Kuramoto dynamics independently discovers communities.

### Traditional layout alternatives

The three-graph comparison uses community_32, grid_16, and two_hub_bridge_14. The force preset uses spectral initialization, up to 360 iterations, seed 19, and early stopping. The stress preset uses classical MDS initialization, up to 140 updates, and seed 23. The graph input is shared, but initialization and stopping are not.

Thus the table compares *configured pipelines*. The stress solver is being evaluated on its own objective, so a lower value is expected and useful, but not an unbiased ranking of overall drawing quality. Some histories include the initial state; iterations_recorded is not always an equal count of update operations.

### Parameter sweep and multistart study

The four force profiles vary attraction, repulsion, gravity, and cooling on community_8. They are design presets, not a one-factor-at-a-time causal experiment or an exhaustive hyperparameter search.

The identical `balanced` and `slow_cooling` results are retained in the table. Both stop after 92 updates, despite different budgets and cooling rates. The preset names describe intended force settings; coordinate normalization means they do not order the reported bounding-box areas. [Settings and interpretation](03_methods.md#tuning-the-drawing).

The multistart study uses four seeds on community_32. Centering and scale normalization remove translation and uniform scale; the Procrustes step permits proper rotation but not reflection. It is descriptive sensitivity evidence, with no significance test.

### Audio and visual variants

The sparse-audio baseline uses a four-second synthesized motif. The public external-WAV and graph-art workflows use a newly synthesized twelve-second signal. The historical long recording is not redistributed, and those results are separately labeled.

Display presets share their graph and phase configuration. Audio sampling, exposure sampling, and file size differ. Compare the rendering cost and visual meaning, not those effects as if they were new graph solutions.

## Verification and Remaining Experiments

Unit and integration tests check small mathematical properties and output contracts. A full reproduction receipt records wall-clock time for whole commands, which includes rendering and file writing. Several legacy metrics contain elapsed_seconds=0 because no timer was supplied; these zeros are placeholders, not performance measurements.

A stronger study would use real graph families, controlled initial conditions, repeated runs, ablations of phase anchoring, timestep refinement, and a perceptual evaluation. None is claimed here. The original broader three-graph traditional-versus-phase comparison remains incomplete; the force-versus-stress study is not a substitute for it.
