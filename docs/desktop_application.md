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

The source edition has also been built with PyInstaller on Windows. A package
check verifies the build's SHA256SUMS, copies the entire application directory
outside the checkout, removes Python environment overrides, and runs the
packaged executable's self-test:

~~~text
python experiments/check_windows_package.py
~~~

The recorded check passed for all 1,041 packaged files and the executable's
traditional-layout self-test. Separate source runs exercise traditional,
phase-colored, and audio-driven modes, including audio relocation. See the
[package record](../reports/tables/windows_package_checks.json) and
[verification notes](../reports/verification.md). A binary is generated locally
by the build recipe; no GitHub Release asset has been published.

These checks exercise the computation and packaging. Mouse-driven GUI use and
compatibility with a second Windows machine have not been verified.
