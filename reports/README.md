# Results and Limitations

These results come from the separate source edition using deterministic synthetic inputs. [Current metrics](tables/current_metrics.csv), [configuration](../experiments/configs/baseline.json), and [execution receipts](tables/execution_receipt.json) support the observations. [Historical metrics](tables/historical_metrics.csv) remain separately labeled and are not presented as fresh reruns.

## 1. Force Equilibrium and Phase Agreement Are Different

The main example has 32 vertices, 86 edges, and one connected component.

| Measurement | Initial | Final |
| --- | ---: | ---: |
| Mean within-group order | 0.314702 | 0.999445 |
| Internal-edge coherence | 0.498103 | 0.999180 |
| Bridge-edge coherence | 0.555910 | 0.429698 |
| Global order | 0.005673 | 0.081718 |

The four groups are individually coherent while their mean phases remain separated. The low final global order is therefore not a failed local-synchronization result. These groups were supplied and anchored, so the result does not demonstrate automatic community discovery.

![Phase-colored final graph with predefined groups](figures/phase_final.png)

The force solver's recorded final mean displacement is approximately 1.02572e-8. Independently evaluating the unclipped force at the exported, eight-decimal coordinates gives mean norm **1.02441e-8**, with maximum **1.20455e-8**. The final update cap is approximately 0.001466, far larger than these residuals. In this run, tiny motion is consistent with nearly balanced forces rather than merely a tiny cap.

The force-versus-energy finite-difference check has maximum absolute discrepancy **1.66e-10**; an independent one-step comparison agrees to floating-point precision. These are numerical consistency checks for the implemented model away from collisions, not proofs of global convergence.

The phase endpoint's mean absolute velocity is **0.02453 radians per model-time unit**, with maximum **0.06196**. A highly coherent group can still rotate. Neither a final colored image nor R close to one proves phase stationarity.

Source: [phase metrics](tables/phase_metrics.json), [dynamics checks](tables/dynamics_checks.json).

## 2. Alternative Geometric Objectives

| Graph | Force preset: normalized graph stress | Stress preset: normalized graph stress |
| --- | ---: | ---: |
| community_32 | 0.140794 | 0.036688 |
| grid_16 | 0.173337 | 0.023809 |
| two_hub_bridge_14 | 0.228505 | 0.058782 |

All six drawings have zero center overlaps under the numerical threshold. The stress presets fit shortest-path distances better on these examples, as expected from their objective. Initializations and iteration budgets differ. This is a comparison of configured pipelines, not evidence that one algorithm is universally better.

See [the full table](tables/layout_comparison.csv) and [the comparison figure](figures/layout_comparison.png).

## 3. Parameters and Initialization

The four-profile force sweep gives modest changes in normalized edge-length patterns on community_8. The balanced and slow_cooling profiles actually produce the same metrics and stop after 92 iterations in this baseline: a slower temperature schedule does not necessarily change the result when the cap is not controlling the updates. Several parameters change together in the other profiles; a visually preferred profile is a design choice, not an identified optimum. [Sweep figure](figures/parameter_sweep.png), [table](tables/parameter_sweep.csv).

On community_32, the four-seed study has mean normalized graph stress approximately **0.157690** for force and **0.047666** for stress. The respective mean proper-rotation RMS differences are approximately **0.584944** and **0.384040**. Neither method is initialization-invariant. Reflection is excluded, which can increase RMS even for mirrored drawings. [Sensitivity figure](figures/initialization_sensitivity.png), [table](tables/initialization_sensitivity.csv).

The separate stress run retains an objective history, rather than merely a final image: [history figure](figures/stress_history.png) and [CSV](tables/stress_history.csv).

## 4. Audio and Visual Extensions

The four-second sparse-audio example retains 1,974 of 27,170 matrix entries: **92.73% sparsity**, with **87.29%** of the squared log-normalized magnitude retained. This is a matrix statistic, not a waveform-energy or reconstruction guarantee.

The twelve-second external-WAV workflow retains 240 of 24,216 entries and has a retained squared-magnitude fraction of **83.80%**. Its framing and threshold differ from the four-second example, so those percentages should not be ranked as a controlled comparison. [Sparse artwork](figures/sparse_audio.png).

The no-audio exposure, all six audio presets, the synchronized view, and archived Matrix Tapestry were generated successfully. Metrics include exposure-segment and glow-element counts; these verify generated structure, not human-perceived quality. [Visual interpretation](../docs/visual_expression.md) explains the encodings and provides representative figures.

The original full-length soundtrack observations remain in the historical table. The current synthetic signal is a portable replacement input, not a recreation of the same musical experience.

## Conclusion

The project establishes a reproducible connection from cleaned matrix relations to geometric and circular states, then to interpretable visual artifacts. Its strongest evidence is small-scale numerical consistency and inspectable demonstrations. It does not establish optimal aesthetics, unsupervised community recovery, broad graph-family performance, or a new convergence theorem.

The next useful experiments are matched-initialization comparisons, anchor ablations, phase timestep refinement, and screen-space/perceptual evaluation. [Verification](verification.md) distinguishes completed automated checks from GUI and browser surfaces that still need inspection.
