# Visual Expression and Audio

## A Defined Visual Vocabulary

Position comes from layout; node fill hue comes from circular phase. A separate group ring can show supplied group membership. Edge width encodes adjacency weight, while phase coherence can affect edge visibility. Node size uses the configured degree or strength mapping; mappings differ between the conventional and phase renderers and should be read with their legends.

These redundant channels are useful when hue alone is ambiguous. They do not make the representation automatically accessible: color-vision testing and a perceptual study have not been performed.

## Long Exposure

The renderer accumulates sampled node trajectories and edge states. Its static poster is a summary of a path, not a final-state graph drawing. Dense luminous regions may indicate repeated occupancy rather than high graph degree. The no-audio version and its conventional reference drawing are retained.

![Audio-modulated exposure from the public synthetic signal](../reports/figures/coherence_poster.png)

The figure uses the generated twelve-second signal. It is a visual artifact, not a graph-quality benchmark.

## Six Audio-Response Presets

| Preset | Purpose and actual mechanism |
| --- | --- |
| scientific | Restrained modulation of exposure, band-dependent brightness, and pulses |
| expressive_live | Adds transient live effects and stronger continuous response; fades toward the base graph at the end |
| peak_aware | Selects prominent local envelope peaks; max-pools events when resampling so brief events are not averaged away |
| peak_aware_soft_pulse | Softens and reduces pulse halos, removes the energy ribbon, and retains transient breathing |
| peak_aware_soft_pulse_lite | Reduces sampled exposure elements to reduce SVG size while keeping the underlying state trajectory |
| peak_aware_coherence_breath | Retains smaller coherence-dependent glow and short node trails during the later synchronized period |

The peak detector uses an envelope-based prominence heuristic and a frame-count separation rule. It is not a full beat tracker or a frequency-by-frequency spectral-flux detector. Labels such as energy denote normalized display features, not energy measured in joules.

Music affects the display, not the matrix or the numerical forces. Continuous breathing during layout evolution therefore means modulation of node appearance, not music changing the force equilibrium.

## Synchronized Two-View Player

The combined page shows a clean force-plus-phase animation beside the audio-driven poster. SVG identifiers are namespaced to avoid collisions. One audio clock drives both animations: audio progress is mapped to each SVG's full duration. Seeking and 3x playback use that common clock; the entire WAV duration is used.

The public demonstration uses twelve seconds of synthetic audio. Historical coursework used a recording of approximately 335 seconds; the capability for full-length input is preserved, but the original music and video are not redistributed.

Both panels have a common responsive display aspect ratio. The legacy player deliberately stretches the SVG viewports to match panel sizes; this can change screen-space aspect ratios and is a display choice, not a metric transformation. Browser playback remains subject to SVG-animation support and user-gesture audio policies. See [verification limits](../reports/verification.md).

## Separate STFT-to-Sparse-Art Branch

A waveform is framed and windowed, then transformed by a real FFT, following the short-time Fourier analysis framework of [Allen and Rabiner](references.md). A frequency band is selected and magnitudes are log-normalized. In each time frame, values below a relative threshold are removed, and at most k entries are retained.

The outputs include the dense matrix, sparse matrix, coordinate-format sparse table, static SVG, and an animated display. Here the matrix axes are time and frequency; they are **not graph adjacency axes**. The retained_energy_fraction metric is the ratio of squared entries in the normalized sparse and dense matrices, not an audio reconstruction score.

## Archived Matrix Tapestry

Matrix Tapestry represents matrix structure and graph-state histories as a fabric-like visual arrangement. It was implemented but explicitly removed from the final principal showcase in the earlier research-report revision. Its code, tests, rerun metrics, and a figure remain available as an **archived extension**, not a newly restored core requirement.

![Archived matrix-tapestry experiment](../reports/figures/matrix_tapestry.png)

See [experiment commands](../experiments/README.md) for every branch, including the archived extension.
