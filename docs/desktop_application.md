# Desktop application

The optional Windows application wraps the same numerical implementations; it
does not introduce another layout algorithm. It supports a traditional layout,
phase-colored layout, and audio-driven exposure. Select a square CSV, TXT, or
NPY matrix of order 2--128, or leave the matrix field empty for the deterministic
32-node example. Audio mode requires a local 16-bit PCM WAV.

From the repository root:

~~~text
python scripts/run_desktop_app.py
python scripts/run_desktop_app.py --self-test --output outputs/desktop_smoke
~~~

Tkinter must be present in the Python installation. The self-test exercises the
application orchestration without opening a window; it is not a manual GUI test.
The artifact server binds only to 127.0.0.1 and rejects files outside its run
directory. Input audio is copied into the generated run folder.

## Windows build

~~~powershell
python -m pip install -e ".[desktop-build]"
powershell -ExecutionPolicy Bypass -File scripts/build_desktop_app.ps1 -Python python
~~~

The resulting onedir folder is under
outputs/desktop_app/app_r1_windows_portable/GraphVisualization. Distribute the
whole folder, not the executable alone. Python and its required libraries are
bundled; the target still needs a compatible Windows system and a browser.
No commercial recording is bundled.

The original project contained a portable executable and a packaged self-test
record. Those binaries are not redistributed here. Source tests and a
headless application run are tracked separately from a fresh binary build;
see the current [verification record](../reports/verification.md).
