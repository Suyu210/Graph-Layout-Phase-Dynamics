# Watch the graph evolve

[Open the synchronized player](synchronized.html). On GitHub, use **Download raw file**, save the HTML, and open it in a browser. Both drawings and the 12-second synthesized motif are inside this one file; Python and an internet connection are unnecessary for playback.

The left panel shows force-directed positions and phase-colored vertices. The right panel adds short exposure trails and coherence-aware glow. Play, pause, seek, or select **3x**; both views follow the same audio progress. The full geometric trajectory is mapped to the audio duration. Neither the displayed seconds nor a faster playback rate changes the numerical integration.

![Silent preview of the graph and phase trajectory](../figures/phase_evolution.gif)

This silent preview samples 48 of the 240 recorded display states. All frames use one coordinate scale. Fill is phase, the ring is the supplied group, and dashed links connect different supplied groups. The group and global order values are computed from the same states. For the full animation and audio, use the HTML player above.

The synthesized motif lets this example travel with the repository. It replaces the original musical recording; [historical observations](../project_walkthrough.md#the-longer-audio-experiment) describe that separate run.

## Build the viewing files

After the [full reproduction](../../experiments/README.md), run:

```sh
python experiments/build_viewing_files.py
```

This writes the player and GIF from the generated outputs and the verified baseline trajectory. To package a different WAV already used by an expressive run:

```sh
python scripts/build_synchronized_visual_showcase.py --phase-svg path/to/phase.svg --poster-svg path/to/poster.svg --audio path/to/recording.wav --output outputs/player.html --embed-audio
```

Use the matching audio-driven SVG and a recording you may share. Embedding stores the entire WAV in the HTML. Without `--embed-audio`, the player references the WAV by relative path, so those files must travel together.
