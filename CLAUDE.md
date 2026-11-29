# agent-video-converter

Research project and prototype: a deterministic converter that turns a video into a
Markdown file plus a small set of frames, so an AI agent can "watch" it for far fewer
tokens than clock-based frame sampling.

## Read first

- `docs/handoff.md`: current state, what has been tried, and the next steps. Start here.
- `docs/report-summary.md`: findings and plan in two pages.
- `docs/research-plan.md` and `docs/prior-work.md`: the detail behind them.

## Ground rules

- The deterministic layer (`v2md.py`) uses no neural model and no floating-point
  decisions: integer arithmetic, fixed thresholds, ties broken by frame index. The same
  input, settings and tool versions must give the same bundle hash.
- Anything a model writes (scene descriptions, speech-to-text) goes in a separate,
  clearly labelled layer that records the model name and version. It never enters the
  deterministic bundle hash.
- Report results as they are. So far only one synthetic clip has been tested; token
  savings are not established.
- Compare methods at equal tokens, and report temporally sensitive questions separately
  (research plan, section 8).

## Commands

```
python3 v2md.py convert input.mp4 -o out/                   # threshold rule (default)
python3 v2md.py convert input.mp4 -o out/ --rule equal-change
python3 v2md.py verify input.mp4 out/
tools/coverage.py input.mp4 out-a/ out-b/                   # compare bundles of one video
python3 model_layer.py out/ --model qwen3.5:2b --summary   # optional model layer
tools/make_synthetic_clip.sh out/synthetic.mp4             # reproducible 43 s test clip
```

`v2md.py` needs Python 3.10+, `numpy`, `Pillow`, and the `ffmpeg` and `ffprobe` programs.
`model_layer.py` needs only the standard library and a running Ollama server with a
vision model. Model inference and ffmpeg work run on the GPU server (see `docs/handoff.md`, "Machines"), never
on the Mac. On the GPU server ffmpeg is in `~/.local/bin`, which non-interactive SSH commands do
not have on PATH: prefix them with `export PATH=$HOME/.local/bin:$PATH`.
