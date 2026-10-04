# Provenance, Contributions, and Attribution

GLPD began as a group educational project on matrix-based graph visualization. This repository brings its numerical implementations, visual experiments, and results into a source edition with reproducible examples.

## Contribution Boundaries

The original presentation credits Ji Li, Suyu Hong, and Tengyue Pan.

The contribution summary supplied by the maintainer, Suyu Hong, identifies their work as the central presentation covering the assignment's five technical requirements, together with the first draft and principal preparation of the written report. Other group members revised and polished the report and contributed to the group presentation. Source-file authorship has not yet been fully attributed, so this summary should not be read as a sole-authorship claim for the code.

The model descriptions explain the implemented equations and their assumptions. The standard layout and synchronization methods are credited below; no new convergence theorem is claimed.

Complete source-level team attribution and redistribution licensing still require confirmation. No license grant or institutional endorsement is inferred from the existence of coursework files.

## Method Attribution

Spectral graph methods, force-directed graph drawing, stress majorization, coupled-oscillator synchronization, and short-time Fourier analysis are established techniques. [References](references.md) identifies their sources. The implemented force law uses FR-type distance dependence with a degree-based repulsion modification and centering; it is not the complete ForceAtlas2 algorithm.

## Preparing the Source Edition

- The numerical packages, tests, and visual branches are preserved.
- Finite-value validation is enforced at the common matrix-input boundary.
- Test discovery includes the desktop tests and avoids ambiguous top-level imports.
- Audio defaults use a generated signal and repository-relative paths.
- Public-facing terminology distinguishes phase dynamics from phase-field PDEs.
- Documentation separates historical results, newly rerun evidence, and unverified claims.

Original reports, submitted slides, recordings, private work notes, build products, and earlier local version history are not part of this source edition. Their substantive algorithmic content and results are mapped in [Scope](scope.md); restricted media are represented by synthetic demonstrations and labeled historical numerical observations.
