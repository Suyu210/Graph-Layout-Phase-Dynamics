# Data and Generation

No private graph, original coursework document, commercial music recording, or recorded presentation is needed to run this edition.

## Graph Matrices

The generators in [sample_matrices.py](../src/common/sample_matrices.py) create small deterministic undirected graphs. The basic pipeline uses community_8, grid_9, and hub_bridge_10. The main dynamic example uses community_32: four blocks of eight vertices with strong internal edges and weaker interblock connections.

The high-order report additionally constructs grid_16 and two_hub_bridge_14 in [report_pack.py](../src/traditional_high_order/h3_visual_report_pack/report_pack.py).

Generated matrices are written under data/samples and are ignored by Git. Re-running a script uses an existing sample file if present; remove or move *your own modified generated sample* before requesting a clean baseline, or run in a fresh checkout. The reports assume the unmodified generators.

## Input Contract

- CSV: a square numeric matrix without a header.
- TXT: a square comma-delimited numeric matrix, read by the same loader as CSV.
- NPY: a NumPy numeric matrix.
- Entries must be finite. The default interpretation uses absolute weights, maximum symmetrization, zero diagonal, thresholding, and maximum-weight normalization.

Vertex indices are zero-based. Edges are stored once, with source < target. A CSV of final positions has columns node,x,y; a phase CSV has node,theta,omega. Angles are in radians.

## Audio

~~~sh
python scripts/make_demo_audio.py
~~~

This produces data/generated/demo.wav, a deterministic twelve-second, 8 kHz, 16-bit mono synthesized signal. The sparse-art baseline generates its own four-second motif. WAV files are generated locally; the [standalone player](../reports/demos/README.md) embeds the twelve-second synthesized signal for offline viewing.

The external-audio entry points accept a user-provided WAV. The implementation supports PCM WAV through the standard-library reader; it is not a general MP3 decoder. Use audio that you are entitled to process and redistribute. Frequencies above the input Nyquist frequency cannot be analyzed even if a preset's maximum frequency is higher.

Sparse coordinate tables contain frequency_bin,time_frame,frequency_hz,time_seconds,value. Their values are transformed magnitudes, not raw signed waveform samples.

## Historical Numerical Observations

[historical_metrics.csv](../reports/tables/historical_metrics.csv) retains scalar values from earlier local experiment reports without copying their input recordings, absolute paths, office files, or rendered media. Each row explicitly says historical_not_rerun. Source labels identify prior experiment families; they are provenance labels, not links to redistributed files.

The separate current metrics table contains only observations obtained in the new local reproduction. Different input audio and sampling configurations must not be treated as repeated measurements of the same experiment.
