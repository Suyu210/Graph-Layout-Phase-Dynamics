# Problem: One Graph, Two Different States

## From Relations to a Readable Drawing

A matrix can contain strong within-group relations and a few weak connections between groups. The entries are exact, but those patterns are difficult to read from a table alone. A drawing can expose them, yet an attractive drawing can also be misleading: distance, area, color, and animation need explicit meanings.

The project asks how to construct an inspectable visual representation of a weighted graph while retaining a traceable connection to the matrix. The main example contains four predefined groups of eight vertices. It is deliberately small enough to inspect individual edges and repeat the numerical calculation.

Three distinct tasks arise:

1. **Geometric organization.** Find planar coordinates that balance local attraction, separation, and compactness, or alternatively approximate graph-theoretic distances.
2. **Circular-state dynamics.** Evolve phases on the graph and measure agreement within and across specified groups.
3. **Visual encoding.** Show the positions and phases, then explore music-modulated exposure without quietly changing the graph model.

The distinction matters. A short edge is a geometric result; a shared hue is a phase result. One does not imply the other.

## Gap and Goal

The practical gap is between a matrix, a numerical trajectory, and an interpretable demonstration. A single final image hides initialization, stopping behavior, and sensitivity to parameters. A colorful animation can hide the fact that group labels were supplied. A tiny final displacement can result from a tiny step cap rather than balanced forces.

The goal is therefore not to claim a generally optimal or objectively beautiful layout. It is to connect each visible feature to a defined mathematical quantity, expose alternative objectives, and retain enough numerical outputs to challenge the visual interpretation.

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
