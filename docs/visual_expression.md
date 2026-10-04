# Visual Expression and Audio

## A Defined Visual Vocabulary

Follow one vertex through the animation: its position comes from the force calculation, its fill hue changes with phase, and its ring keeps the color of its supplied group. The ring lets the viewer track group membership even while the phases are mixed. Edge width records weight; opacity changes with phase agreement.

The [phase renderer](../src/phase_field_minimal/render.py) uses the following mappings, where $s_i=\sum_j A_{ij}$, $\widehat s_i=s_i/\max_j s_j$, $\widehat w_{ij}=A_{ij}/\max_{(u,v)\in E}A_{uv}$, and $c_{ij}=(1+\cos(\theta_i-\theta_j))/2$. Zero maxima are handled with a small denominator floor.

| Channel | Implemented mapping | How to read it |
| --- | --- | --- |
| Fill hue | $H_i=(\theta_i\bmod2\pi)/(2\pi)$, HSV saturation 0.72 and value 0.93 | The palette wraps continuously around the phase circle |
| Node radius | $r_i=\sqrt{7^2+(15^2-7^2)\widehat s_i}$ pixels | Area above a nonzero minimum increases linearly with strength |
| Group ring | Fixed palette indexed by the supplied block of eight vertices | Identifies an input label, not a detected community |
| Edge width | $0.85+4.35\widehat w_{ij}^{1.35}$ pixels; multiplied by 0.72 for bridges | Stronger edges are heavier, with an additional bridge styling rule |
| Internal-edge opacity | $0.18+0.80c_{ij}^{1.35}$ | More phase agreement makes an internal edge clearer |
| Bridge-edge opacity | $0.14+0.58c_{ij}^{1.35}$, with a dashed stroke | Bridges remain visible while having lower visual emphasis |

Node area therefore is not exactly proportional to strength, and opacity is not coherence itself. The offsets preserve visibility at small values. The [conventional renderer](../src/common/svg_render.py) uses a different legend: its default fill is a degree color scale, radius is linear in normalized degree, and width and opacity depend on edge weight. The color semantics must be read separately in the two views.

These redundant channels are useful when hue alone is ambiguous. They do not make the representation automatically accessible: color-vision testing and a perceptual study have not been performed.

## Long Exposure

The renderer accumulates sampled node trajectories and edge states. Its static poster is a summary of a path, not a final-state graph drawing. Dense luminous regions may indicate repeated occupancy rather than high graph degree. The no-audio version and its conventional reference drawing are retained.

![Audio-modulated exposure from the public synthetic signal](../reports/figures/coherence_poster.png)

The figure uses the generated twelve-second signal. Its bright trails show where marks accumulated over time; a final-state drawing is needed to see where the vertices ended up.

## Six Audio-Response Presets

| Preset | Purpose and actual mechanism |
| --- | --- |
| scientific | Restrained modulation of exposure, band-dependent brightness, and pulses |
| expressive_live | Adds transient live effects and stronger continuous response; fades toward the base graph at the end |
| peak_aware | Selects prominent local envelope peaks; max-pools events when resampling so brief events are not averaged away |
| peak_aware_soft_pulse | Softens and reduces pulse halos, removes the energy ribbon, and retains transient breathing |
| peak_aware_soft_pulse_lite | Reduces sampled exposure elements to reduce SVG size while keeping the underlying state trajectory |
| peak_aware_coherence_breath | Retains smaller coherence-dependent glow and short node trails during the later synchronized period |

The presets make concrete compromises. `expressive_live` raises the exposure-opacity gain from 0.82 to 2.05 and adds transient flashes. `peak_aware_soft_pulse` reduces pulse-halo radius to 0.46 of the peak-aware setting, lowers halo opacity, and removes the energy ribbon. The lite preset cuts exposure samples from 240 to 120 and draws edge exposures at every sixth retained frame. `peak_aware_coherence_breath` keeps that lighter sampling, then adds three short node trails and restrained coherence glow. These are configurable render settings in the [preset definitions](../src/art_expressive_renderer/r1_long_exposure_network_poster/audio_driven/config.py), not separate graph solutions.

The peak detector uses an envelope-based prominence heuristic and a frame-count separation rule. It is not a full beat tracker or a frequency-by-frequency spectral-flux detector. Labels such as energy denote normalized display features, not energy measured in joules.

Music affects the display, not the matrix or the numerical forces. Continuous breathing during layout evolution therefore means modulation of node appearance, not music changing the force equilibrium.

## Synchronized Two-View Player

The combined page shows a clean force-plus-phase animation beside the audio-driven poster. SVG identifiers are namespaced to avoid collisions. One audio clock drives both animations: audio progress is mapped to each SVG's full duration. Seeking and 3x playback use that common clock; the entire WAV duration is used.

The [portable demonstration](../reports/demos/README.md) embeds its audio and both drawings in one HTML file. Download the raw file from GitHub and open it locally. The default generated player instead references its WAV by relative path; share the output directory together or regenerate with `--embed-audio`.

The public demonstration uses twelve seconds of synthetic audio. Historical coursework used a recording of approximately 335 seconds; the capability for full-length input is preserved, but the original music and video are not redistributed.

Both panels have a common responsive display aspect ratio. The legacy player deliberately stretches the SVG viewports to match panel sizes; this can change screen-space aspect ratios and is a display choice, not a metric transformation. Browser playback remains subject to SVG-animation support and user-gesture audio policies. See [verification limits](../reports/verification.md).

## Separate STFT-to-Sparse-Art Branch

A waveform is framed with a Hann window and transformed by a real FFT, following the short-time Fourier analysis framework of [Allen and Rabiner](references.md). For window length $N$ and hop $H$, the magnitude at frequency bin $k$ and frame $m$ is

```math
M_{k,m}=\left|\sum_{n=0}^{N-1}x[n+mH]w[n]e^{-2\pi\mathrm{i}kn/N}\right|.
```

After selecting a frequency band, the renderer uses $B=\log(1+M)/\max\log(1+M)$, with the all-zero case handled separately. Each column keeps at most $q$ entries whose values meet a threshold $\tau$ times that column's maximum. The default sparse selector uses $q=8$ and $\tau=0.18$; individual workflows can override them.

A longer window resolves nearby frequencies more finely but blends events across more time. A smaller hop creates more columns and a larger output. Raising $q$ or lowering $\tau$ retains weaker components at the cost of a denser picture. The saved dense and sparse matrices expose exactly what these choices remove.

The outputs include the dense matrix, sparse matrix, coordinate-format sparse table, static SVG, and an animated display. Here the matrix axes are time and frequency; they are **not graph adjacency axes**. The retained_energy_fraction metric is the ratio of squared entries in the normalized sparse and dense matrices, not an audio reconstruction score.

## Archived Matrix Tapestry

Matrix Tapestry uses matrix rows and columns as a loom, weighted graph edges as yarn, phase as dye, and cross-group edges as seams. Edge weight controls yarn width and fiber count; sampled state histories build up the weave. It offers a different reading of the same graph, with more emphasis on texture than on tracing individual edges.

An earlier report revision removed this experiment from the principal showcase. Its implementation and results remain part of the project: code, tests, rerun metrics, the static tapestry, the weaving animation, and the comparison view are preserved as an **archived extension**.

![Archived matrix-tapestry experiment](../reports/figures/matrix_tapestry.png)

See [experiment commands](../experiments/README.md) for every branch, including the archived extension.
