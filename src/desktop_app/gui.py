from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from .application import AppRunRequest, AppRunResult, RunMode, default_output_root, run_request
from .server import LocalArtifactServer


MODE_LABELS = {
    "Force-directed layout": RunMode.TRADITIONAL,
    "Force layout + phase dynamics": RunMode.PHASE,
    "Audio-driven long exposure": RunMode.AUDIO_POSTER,
}


class GraphVisualizationApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Graph Visualization")
        self.root.geometry("900x620")
        self.root.minsize(780, 560)
        self.root.protocol("WM_DELETE_WINDOW", self._close)

        self.mode_var = tk.StringVar(value="Force layout + phase dynamics")
        self.matrix_var = tk.StringVar()
        self.audio_var = tk.StringVar()
        self.output_var = tk.StringVar(value=str(default_output_root()))
        self.status_var = tk.StringVar(value="Ready")
        self._messages: queue.Queue[tuple[str, object]] = queue.Queue()
        self._result: AppRunResult | None = None
        self._server = LocalArtifactServer()

        self._configure_style()
        self._build_ui()
        self._on_mode_change()
        self.root.after(100, self._drain_messages)

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#17243d")
        style.configure("Section.TLabel", font=("Segoe UI", 10, "bold"), foreground="#2b5d66")
        style.configure("TButton", padding=(10, 7))

    def _build_ui(self) -> None:
        shell = ttk.Frame(self.root, padding=20)
        shell.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        shell.columnconfigure(1, weight=1)
        shell.rowconfigure(8, weight=1)

        ttk.Label(shell, text="Matrix Graph Visualization", style="Title.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 18)
        )

        ttk.Label(shell, text="Mode", style="Section.TLabel").grid(row=1, column=0, sticky="w", pady=6)
        mode_box = ttk.Combobox(
            shell,
            textvariable=self.mode_var,
            values=list(MODE_LABELS),
            state="readonly",
        )
        mode_box.grid(row=1, column=1, columnspan=2, sticky="ew", pady=6)
        mode_box.bind("<<ComboboxSelected>>", lambda _event: self._on_mode_change())

        ttk.Label(shell, text="Matrix file", style="Section.TLabel").grid(row=2, column=0, sticky="w", pady=6)
        ttk.Entry(shell, textvariable=self.matrix_var).grid(row=2, column=1, sticky="ew", padx=(0, 8), pady=6)
        ttk.Button(shell, text="Browse", command=self._select_matrix).grid(row=2, column=2, pady=6)

        ttk.Label(shell, text="WAV audio", style="Section.TLabel").grid(row=3, column=0, sticky="w", pady=6)
        self.audio_entry = ttk.Entry(shell, textvariable=self.audio_var)
        self.audio_entry.grid(row=3, column=1, sticky="ew", padx=(0, 8), pady=6)
        self.audio_button = ttk.Button(shell, text="Browse", command=self._select_audio)
        self.audio_button.grid(row=3, column=2, pady=6)

        ttk.Label(shell, text="Output folder", style="Section.TLabel").grid(row=4, column=0, sticky="w", pady=6)
        ttk.Entry(shell, textvariable=self.output_var).grid(row=4, column=1, sticky="ew", padx=(0, 8), pady=6)
        ttk.Button(shell, text="Browse", command=self._select_output).grid(row=4, column=2, pady=6)

        action_bar = ttk.Frame(shell)
        action_bar.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(14, 8))
        self.run_button = ttk.Button(action_bar, text="Run", command=self._start_run)
        self.run_button.pack(side="left")
        self.open_button = ttk.Button(action_bar, text="Open result", command=self._open_result, state="disabled")
        self.open_button.pack(side="left", padx=8)
        self.folder_button = ttk.Button(action_bar, text="Open output folder", command=self._open_folder, state="disabled")
        self.folder_button.pack(side="left")

        self.progress = ttk.Progressbar(shell, mode="indeterminate")
        self.progress.grid(row=6, column=0, columnspan=3, sticky="ew", pady=6)
        ttk.Label(shell, textvariable=self.status_var).grid(row=7, column=0, columnspan=3, sticky="w", pady=(0, 6))

        self.log = ScrolledText(shell, height=14, wrap="word", font=("Consolas", 9), state="disabled")
        self.log.grid(row=8, column=0, columnspan=3, sticky="nsew")

    def _on_mode_change(self) -> None:
        audio_enabled = MODE_LABELS[self.mode_var.get()] == RunMode.AUDIO_POSTER
        state = "normal" if audio_enabled else "disabled"
        self.audio_entry.configure(state=state)
        self.audio_button.configure(state=state)

    def _select_matrix(self) -> None:
        path = filedialog.askopenfilename(
            title="Select adjacency matrix",
            filetypes=[("Matrix files", "*.csv *.txt *.npy"), ("All files", "*.*")],
        )
        if path:
            self.matrix_var.set(path)

    def _select_audio(self) -> None:
        path = filedialog.askopenfilename(title="Select WAV audio", filetypes=[("WAV audio", "*.wav")])
        if path:
            self.audio_var.set(path)

    def _select_output(self) -> None:
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.output_var.set(path)

    def _start_run(self) -> None:
        request = AppRunRequest(
            mode=MODE_LABELS[self.mode_var.get()],
            matrix_path=Path(self.matrix_var.get()) if self.matrix_var.get().strip() else None,
            audio_path=Path(self.audio_var.get()) if self.audio_var.get().strip() else None,
            output_root=Path(self.output_var.get()),
        )
        self._result = None
        self.run_button.configure(state="disabled")
        self.open_button.configure(state="disabled")
        self.folder_button.configure(state="disabled")
        self.progress.start(12)
        self.status_var.set("Running")
        self._append_log(f"Mode: {request.mode.value}")
        thread = threading.Thread(target=self._run_worker, args=(request,), daemon=True)
        thread.start()

    def _run_worker(self, request: AppRunRequest) -> None:
        try:
            result = run_request(request, progress=lambda message: self._messages.put(("progress", message)))
            self._messages.put(("success", result))
        except Exception as exc:
            self._messages.put(("error", f"{type(exc).__name__}: {exc}"))

    def _drain_messages(self) -> None:
        try:
            while True:
                kind, payload = self._messages.get_nowait()
                if kind == "progress":
                    self.status_var.set(str(payload))
                    self._append_log(str(payload))
                elif kind == "success":
                    self._finish_success(payload)
                else:
                    self._finish_error(str(payload))
        except queue.Empty:
            pass
        self.root.after(100, self._drain_messages)

    def _finish_success(self, payload: object) -> None:
        assert isinstance(payload, AppRunResult)
        self._result = payload
        self.progress.stop()
        self.status_var.set("Complete")
        self.run_button.configure(state="normal")
        self.open_button.configure(state="normal")
        self.folder_button.configure(state="normal")
        self._append_log(f"Primary artifact: {payload.primary_artifact}")

    def _finish_error(self, message: str) -> None:
        self.progress.stop()
        self.status_var.set("Run failed")
        self.run_button.configure(state="normal")
        self._append_log(message)
        messagebox.showerror("Run failed", message)

    def _open_result(self) -> None:
        if self._result is None:
            return
        try:
            self._server.open(self._result.primary_artifact, self._result.run_root)
        except Exception as exc:
            messagebox.showerror("Cannot open result", str(exc))

    def _open_folder(self) -> None:
        if self._result is not None:
            os.startfile(self._result.run_root)  # type: ignore[attr-defined]

    def _append_log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _close(self) -> None:
        self._server.stop()
        self.root.destroy()


def run_gui() -> None:
    root = tk.Tk()
    GraphVisualizationApp(root)
    root.mainloop()
