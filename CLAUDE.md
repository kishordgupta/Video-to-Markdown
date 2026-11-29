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
python3 v2md.py convert input.mp4 -o out/
python3 v2md.py verify input.mp4 out/
```

Needs Python 3.10+, `numpy`, `Pillow`, and the `ffmpeg` and `ffprobe` programs.
