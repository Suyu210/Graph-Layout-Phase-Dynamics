# Provenance, Contributions, and Attribution

This repository is a reorganized source edition of a group educational project on matrix-based graph visualization. The numerical implementations and visual experiments predate the public-edition documentation; the repository does not claim that the standard methods originated here.

## Contribution Boundaries

The maintainer, Suyu Hong, reports responsibility for the central presentation covering the assignment's five technical requirements and for the first draft and principal preparation of the written report. Other group members revised and polished the report and contributed to the group presentation. These statements describe the reported division of work; they do not establish sole authorship of every source file.

This edition consolidates the model descriptions, preserves the existing algorithmic branches, removes private path assumptions, and adds explicit reproduction and numerical-consistency checks. Its mathematical explanations should be read as analysis of the implementation, not as newly proved convergence theorems.

Complete source-level team attribution and redistribution licensing still require confirmation. No license grant or institutional endorsement is inferred from the existence of coursework files.

## Method Attribution

Spectral graph methods, force-directed graph drawing, stress majorization, coupled-oscillator synchronization, and short-time Fourier analysis are established techniques. [References](references.md) identifies their sources. The implemented force law uses FR-type distance dependence with a degree-based repulsion modification and centering; it is not the complete ForceAtlas2 algorithm.

## Public-Edition Changes

- Numerical source packages and tests are retained instead of replacing the project with a new demonstration.
- Finite-value validation is enforced at the common matrix-input boundary.
- Test discovery includes the desktop tests and avoids ambiguous top-level imports.
- Audio defaults use a generated signal and repository-relative paths.
- Public-facing terminology distinguishes phase dynamics from phase-field PDEs.
- Documentation separates historical results, newly rerun evidence, and unverified claims.

Original reports, submitted slides, recordings, private work notes, build products, and earlier local version history are not part of this source edition. Their substantive algorithmic content and results are mapped in [Scope](scope.md); restricted media are represented by synthetic demonstrations and labeled historical numerical observations.
