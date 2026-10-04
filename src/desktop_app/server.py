from __future__ import annotations

import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format: str, *_args: object) -> None:
        return


class LocalArtifactServer:
    def __init__(self) -> None:
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._root: Path | None = None

    def open(self, artifact: str | Path, root: str | Path) -> str:
        artifact_path = Path(artifact).resolve()
        root_path = Path(root).resolve()
        try:
            relative = artifact_path.relative_to(root_path)
        except ValueError as exc:
            raise ValueError("Artifact must be inside the current run directory.") from exc
        if not artifact_path.is_file():
            raise FileNotFoundError(artifact_path)

        if self._root != root_path or self._server is None:
            self.stop()
            handler = partial(_QuietHandler, directory=str(root_path))
            self._server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            self._root = root_path
            self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
            self._thread.start()

        port = self._server.server_address[1]
        url = f"http://127.0.0.1:{port}/{quote(relative.as_posix())}"
        webbrowser.open(url)
        return url

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._server = None
        self._thread = None
        self._root = None
