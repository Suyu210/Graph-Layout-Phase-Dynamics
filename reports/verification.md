# Verification Record

## Environment and Automated Checks

- Windows, Python 3.12.14, NumPy 2.5.3, Pillow 12.3.0, installed in a new environment with editable package installation.
- **57 unit/integration tests pass**, including matrix validation, force and phase behavior, stress, initialization sensitivity, audio presets, desktop requests, loopback-server path confinement, figure labels, and combined-player output contracts.
- **14 workflow commands complete successfully** in the full reproduction. The [receipt](tables/execution_receipt.json) records commands, return codes, and whole-command wall times.
- The analytic force matches one actual solver step and the finite-difference gradient of the ideal potential away from collisions. [Numerical record](tables/dynamics_checks.json).
- Current compact tables and SVG figures are extracted from those outputs, not copied from earlier reports. [Evidence manifest](tables/evidence_manifest.json).
- The clean and annotated phase workflows have equal exported numerical endpoints. Generated SVGs are checked for XML validity, the stress history for monotonicity within tolerance, and the combined page for distinct identifiers and a resolvable relative audio source. [Structural checks](tables/artifact_checks.json).

## Visual Inspection

Nine static figures were rasterized from their generated SVGs and inspected for visible content, readable labels, clipping, and obvious overlap. This caught and corrected a misleading sensitivity-grid heading and missing stress-history axis labels. The PNG files are previews; their SVG counterparts are the authoritative vector outputs.

The animated HTML was generated, and its timing logic was checked without a browser. However, the available browser surface blocked local file navigation. **Live browser playback, audio audibility, autoplay behavior, and desktop/mobile viewport behavior have not been visually revalidated in this edition.** Static SVG inspection is not a substitute for those checks.

## What Remains Unverified

- Interactive desktop GUI operation and a new standalone Windows binary build. The headless application self-test is narrower.
- Reproduction of the original approximately 335-second commercial soundtrack. Only historical scalar observations are retained.
- Controlled phase-anchor ablations, timestep-convergence analysis, large real networks, perceptual evaluation, GPU acceleration, and cross-platform packaging.
- Complete team source attribution and licensing for redistribution.

The evidence supports a reviewable local source edition. It does not constitute a claim that every historical delivery format, platform, or visual interaction has passed current acceptance testing.
