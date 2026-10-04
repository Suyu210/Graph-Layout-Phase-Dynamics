# Problem: One Graph, Two Different States

## From Relations to a Readable Drawing

A matrix can contain strong within-group relations and a few weak connections between groups. The entries are exact, but those patterns are difficult to read from a table alone. A drawing can expose them, yet an attractive drawing can also be misleading: distance, area, color, and animation need explicit meanings.

The project asks how to construct a readable graph drawing whose geometry, color, and motion can each be explained from the matrix and the model. The main example contains four predefined groups of eight vertices. It is small enough to inspect individual edges and repeat the numerical calculation.

Three distinct tasks arise:

1. **Geometric organization.** Find planar coordinates that balance local attraction, separation, and compactness, or alternatively approximate graph-theoretic distances.
2. **Circular-state dynamics.** Evolve phases on the graph and measure agreement within and across specified groups.
3. **Visual encoding.** Show the positions and phases, then explore music-modulated exposure without quietly changing the graph model.

The distinction matters. A short edge is a geometric result; a shared hue is a phase result. One does not imply the other.

## Why Keep the Whole Trajectory?

A final image leaves several questions unanswered. How much organization was already present in the initial coordinates? Did the solver reach force balance, or did its step cap simply become small? Did the colors reveal groups, or were those groups supplied? Keeping the trajectories, configurations, and measurements makes those questions answerable.

The drawing needs to show strong and weak connections without burying them under overlap, motion, or glow. That makes tuning a compromise between geometry and presentation: moving vertices changes the layout, while dimming a bridge or slowing playback changes how it is read. The experiments keep those decisions separate.

## The Five Technical Questions

The original project brief asked for an account of matrix-to-graph mapping, physical-model construction, implementation, parameter adjustment, and color injection. These remain the organizing questions of this source edition:

| Question | Where to follow it |
| --- | --- |
| How do matrix entries become a graph? | [Graph and matrix definitions](02_formulation.md#2-graph-and-matrix), plus the worked example in the [project walkthrough](../reports/project_walkthrough.md) |
| How is the physical model constructed? | [Forces, potential, and phase equation](02_formulation.md) |
| How is it implemented? | [Algorithms, interfaces, and computational cost](03_methods.md) |
| How do parameters change the shape and motion? | [Tuning the drawing](03_methods.md#tuning-the-drawing) and [recorded comparisons](../reports/README.md) |
| How are colors and other visual channels assigned? | [Visual mappings and audio experiments](visual_expression.md) |

The [scope map](scope.md) also covers the later stress, stability, audio, tapestry, and desktop work, including earlier results that cannot be reproduced from the redistributed inputs alone.

## Assumptions and Exclusions

- The supported graph model is undirected and nonnegative. The cleaning rule discards signs, directions, and self-loops; it is a modeling choice, not lossless conversion of arbitrary matrices.
- The examples are synthetic. They do not establish performance on a real social, biological, or communication network.
- Community labels in the principal phase demonstration are contiguous index blocks, not the output of a community-detection algorithm.
- Numerical positions and phases are separate branches conditioned on the same adjacency matrix. There is no bidirectional position-phase coupling.
- Audio is a rendering input in the graph-art branch. In the separate sparse-art branch, it is transformed into a time-frequency matrix. Neither branch infers a causal network from music.
- Dense methods and small demonstrations are intentional. GPU acceleration, fast multipole approximation, 3D/VR, and a Graphviz benchmark are not implemented.

## What the Project Adds

The standard ingredients are spectral embedding, force-directed drawing, stress majorization, Kuramoto-type coupling, and STFT analysis. The project-specific work combines these ingredients, records their interfaces and metrics, and develops alternative visual encodings of the same graph states. The long-exposure and synchronized-view experiments are presentation studies; they are not additional optimization algorithms.

The next document defines the mathematical objects needed to keep these claims separate: [Formulation](02_formulation.md).
