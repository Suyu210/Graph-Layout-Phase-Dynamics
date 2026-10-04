GRAPH VISUALIZATION

Start

Keep this entire folder together, including GraphVisualization.exe and the
_internal folder. Double-click GraphVisualization.exe to open the application.
Python does not need to be installed. A web browser is used to view results.

Make a visualization

1. Choose a mode:
   - Force-directed layout: a 60-second view of the graph settling into place.
   - Force layout + phase dynamics: a 90-second animation of positions and phases.
   - Audio-driven long exposure: an animated network poster timed to a WAV file.
2. Choose a Matrix file, or leave it blank to use the built-in 32-node example.
   Accepted files are CSV, TXT, and NPY square matrices with 2 to 128 rows.
3. For audio-driven mode, choose a local 16-bit PCM WAV in the WAV audio field.
4. Choose an Output folder and click Run. Progress appears in the window.
5. When the run finishes, click Open result to view it in your browser.
   Open output folder shows the animation, data, and report files for that run.

Results

The default output location is Documents/GraphVisualization/outputs in your
Windows user account. Each run gets its own folder. Audio mode copies the WAV
into that run's media folder; keep the whole run folder together when sharing
or moving the result. No recording is supplied with this application.

The visualizations use generated SVG and HTML files. Audio playback is controlled
in the browser. Keep the application running while viewing a result opened with
Open result, which serves the files locally on this computer.

If a run fails, read the error message and the window's log. Check that the
selected matrix is square, contains finite numbers, and uses an accepted format.
Audio mode requires an existing WAV file. The Run button becomes available again
after an error, so inputs can be corrected and retried.

Package contents

- GraphVisualization.exe: application launcher.
- _internal: required application libraries; keep this folder unchanged.
- README.txt: these instructions.
- BUILD_INFO.json: build version and date.
- SHA256SUMS.txt: file checksums for this build.
