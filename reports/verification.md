# Verification Record

## Environment and Automated Checks

- Rerun on 4 October 2026 with Windows, Python 3.12.14, NumPy 2.5.3, Pillow 12.3.0, and an editable package installation.
- **58 unit/integration tests pass**, including matrix validation, force and phase behavior, stress, initialization sensitivity, audio presets, desktop requests, loopback-server path confinement, figure labels, and combined-player output contracts.
- **15 workflow commands complete successfully** in the full reproduction, taking 299.2 seconds on this machine. The [receipt](tables/execution_receipt.json) records commands, return codes, and whole-command wall times.
- The analytic force matches one actual solver step and the finite-difference gradient of the ideal potential away from collisions. [Numerical record](tables/dynamics_checks.json).
- Current compact tables and SVG figures are extracted from those outputs, not copied from earlier reports. [Evidence manifest](tables/evidence_manifest.json).
- The clean and annotated phase workflows have equal exported numerical endpoints. All six audio presets retain the 32-vertex, 86-edge graph and match the synthetic recording's 12-second duration. Generated SVGs are checked for XML validity, stress history for monotonicity within tolerance, and the combined page for distinct identifiers and a resolvable relative audio source. [Structural checks](tables/artifact_checks.json).
- All three desktop application modes run through the application layer. The audio output was copied into another directory and its relative audio link still resolved to an identical WAV. [Application checks](tables/desktop_modes_checks.json).
- A fresh Windows portable application was built with PyInstaller 6.22.3. All 1,041 listed file hashes passed; the whole folder was copied outside the source checkout and its executable self-test passed with Python environment overrides removed. Tkinter is included. [Package check](tables/windows_package_checks.json).

## Visual Inspection

Nine static figures were rasterized from their generated SVGs and inspected for visible content, readable labels, clipping, and obvious overlap. This caught and corrected a misleading sensitivity-grid heading and missing stress-history axis labels. The PNG files are previews; their SVG counterparts are the authoritative vector outputs.

The additional README trajectory figure was generated directly from the baseline model APIs and visually inspected as a 1600-by-1080 PNG. All 31 phase metrics match the recorded baseline within the generator's numerical tolerances. Its [240-row source table](tables/readme_trajectory.csv) includes both plotted order parameters and the internal/bridge coherence series; snapshots share a single coordinate scale. This is a static presentation check, not an additional independent experiment.

The standalone [synchronized player](demos/synchronized.html) was opened through a local HTTP server and checked in a browser at normal and 3x speed. Both drawings reached their final states without a reported audio error. Pause and seeking were also exercised: both views return to the selected point, and the state label reflects the paused state. The player now follows the audio clock on each display refresh; its stored model states are unchanged. Wide and mobile views were inspected; the mobile layout showed both panels and controls without horizontal overflow. This checks browser behavior and visible output; physical audio audibility was not assessed. [Browser observations](tables/browser_checks.json) are separate from the automated structural checker, which does not open a browser.

The 48-frame GIF preview was checked at the beginning, middle, and end. It uses the verified phase trajectory and one coordinate scale throughout. The standalone HTML embeds its synthesized WAV; an automated relocation test verifies that its audio bytes do not depend on the original input path.

## GitHub Mathematics

On 4 October 2026, a browser fixture running the unmodified GitHub math-renderer component, its bundled MathJax 3.2.0, and its safe extension successfully rendered **109 expressions in five documents**, with zero reported errors. A retained operatorname counterexample produced GitHub's expected blocked-macro message. The corrected README, formulation, and walkthrough file blobs were confirmed on the remote at commit `319a5b0`.

The fixture adapted registration, error templates, telemetry, and final DOM sanitizer/Trusted Types helpers. It exercised the component's actual restrictions and conversion, but did not constitute a complete authenticated GitHub page or DOM security test. This is a dated regression check, separate from the 58 research and application tests above. The new documentation checker has 15 regression tests; the combined suite passes all 73 tests. The offline checker is only static lint; the Markdown API converts source to HTML without executing the frontend restrictions. Neither an API success nor an ordinary MathJax preview proves that the GitHub page renders correctly. [Math conventions and validation steps](../docs/markdown_math.md) explain the required checks and the component snapshot.

## What Remains Unverified

- Visible operation of the native desktop GUI and compatibility with another Windows machine. The application pipelines and packaged self-test do not cover those interactions.
- Reproduction of the original approximately 335-second commercial soundtrack. Only historical scalar observations are retained.
- Controlled phase-anchor ablations, timestep-convergence analysis, large real networks, perceptual evaluation, GPU acceleration, and cross-platform packaging.
- Complete team source attribution and licensing for redistribution.
