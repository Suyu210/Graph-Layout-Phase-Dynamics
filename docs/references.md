# References and Their Roles

1. Fruchterman, T. M. J., & Reingold, E. M. (1991). Graph drawing by force-directed placement. *Software: Practice and Experience, 21*(11), 1129-1164. [Publisher and DOI](https://doi.org/10.1002/spe.4380211102).
   Basis for the force-directed distance dependence and cooling approach. The degree charge and centering used here are implementation choices; this is not a complete implementation of ForceAtlas2.

2. Chung, F. R. K. (1997). *Spectral graph theory*. CBMS Regional Conference Series in Mathematics, Vol. 92. American Mathematical Society. [Author's book page](https://cseweb.ucsd.edu/~fan/research/spectral_graph.html).
   Background for graph Laplacians and spectral reasoning. The repository uses the combinatorial weighted Laplacian.

3. Gansner, E. R., Koren, Y., & North, S. (2005). Graph drawing by stress majorization. In *Graph Drawing, GD 2004*, Lecture Notes in Computer Science, Vol. 3383, pp. 239-250. Springer. [DOI](https://doi.org/10.1007/978-3-540-31843-9_25), [author manuscript hosted by Graphviz](https://graphviz.org/documentation/GKN04.pdf).
   Source of the stress-majorization formulation. The conference was held in 2004; the cited proceedings volume was published in 2005.

4. Strogatz, S. H. (2000). From Kuramoto to Crawford: Exploring the onset of synchronization in populations of coupled oscillators. *Physica D: Nonlinear Phenomena, 143*(1-4), 1-20. [DOI](https://doi.org/10.1016/S0167-2789(00)00094-4), [paper](https://www.mit.edu/~jadbabai/ESE680/Strogatz_Kuramoto.pdf).
   Background for coupled phase oscillators and the complex order parameter. The supplied group anchors and ramp used here are additional modeling choices.

5. Allen, J. B., & Rabiner, L. R. (1977). A unified approach to short-time Fourier analysis and synthesis. *Proceedings of the IEEE, 65*(11), 1558-1564. [Author-hosted paper](https://web.ece.ucsb.edu/Faculty/Rabiner/ece259/Reprints/122_unified_approach_to_STFT.pdf).
   Background for short-time Fourier analysis. The sparse selection and graphical mappings are specific to this implementation; audio synthesis from the sparse representation is not evaluated.

The project applies and combines established methods. The explanatory potential and Laplacian identities in the documentation are checked against the code; they are not claimed as original theorems. Bibliographic attribution does not by itself resolve the licensing of every project source file; see [Provenance](provenance.md).
