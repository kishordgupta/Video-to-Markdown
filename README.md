# agent-video-converter

Research project: a **deterministic** converter that turns a video into a compact,
agent-readable bundle (labelled images plus a text manifest), so an AI model spends
far fewer tokens to "watch" it than it would at a human frame rate.

**Status:** early prototype. `v2md.py` implements the deterministic layer only (frame
selection, timeline, Markdown, hashes). It has been run on one synthetic 43-second test
clip, not on real video and not on any benchmark. The model-written layer (scene
descriptions, speech-to-text) does not exist yet.

## Contents

| File | What it is |
| --- | --- |
| [`v2md.py`](v2md.py) | Prototype converter: video in, `video.md` + `frames/` + `manifest.json` out |
| [`docs/report-summary.md`](docs/report-summary.md) | Two-page summary: findings, gap, design, plan, risks |
| [`docs/prior-work.md`](docs/prior-work.md) | Survey of prior studies and tools, with links and a gap analysis |
| [`docs/research-plan.md`](docs/research-plan.md) | Hypotheses, converter design, bundle format, evaluation, phases, risks |

## Using the prototype

Needs Python 3.10+, `numpy`, `Pillow`, and the `ffmpeg` and `ffprobe` programs.

```
python3 v2md.py convert input.mp4 -o out/            # writes out/video.md, out/frames/, out/manifest.json
python3 v2md.py convert input.mp4 -o out/ --max-frames 20
python3 v2md.py verify input.mp4 out/                # re-runs the analysis and compares hashes
```

How it chooses frames: the video is examined at 4 frames per second on a 64x36
brightness grid. A new stretch starts when the picture differs enough from the first
frame of the current stretch; each stretch keeps its calmest frame. If that gives more
frames than `--max-frames`, the threshold is raised in fixed steps until it fits.
Subtitles already in the file (or a `--subs` sidecar) are placed under the stretch they
start in. No speech recognition is run.

Known limits of this version:

- Tested on one synthetic clip. Thresholds are first guesses, not tuned on real video.
- Continuous motion is capped at one frame per second, so it saves nothing there.
- When the frame limit binds, a slide that builds up may be shown mid-build.
- "Shot" numbers are approximate; a large on-screen change can count as a new shot.
- Identical output was confirmed across runs and decoder thread counts on one machine
  only. Other machines and ffmpeg builds are untested.
- Frame labels are in file names and the Markdown, not drawn on the images.

## The idea in three sentences

Video models today mostly sample frames on a clock (for example one frame per second)
and pay tokens for every frame, although most of those tokens repeat what the previous
frame already showed. A converter can instead spend tokens only where the picture
changes, and hand the model a small set of labelled images and a manifest. If the
converter uses only fixed, classical signal processing, the same input always gives the
same output, which makes results cacheable, auditable and reproducible.

## What is and is not established

- Established by prior work: most video tokens are redundant, and frame selection,
  token pruning and codec signals can each remove a large share of them.
- Not established: that a fully deterministic, question-independent converter placed in
  front of a closed API model keeps accuracy at a small token budget. That is the
  claim this project tests.

## Working name

`agent-video-converter` is a placeholder. Rename freely.
