# Video to Markdown

Research project: a **deterministic** converter that turns a video into a compact,
agent-readable bundle (labelled images plus a text manifest), so an AI model spends
far fewer tokens to "watch" it than it would at a human frame rate.

**Status:** early prototype. `v2md.py` implements the deterministic layer only (frame
selection, timeline, Markdown, hashes). It has been run on a synthetic test clip and on
one open film (Tears of Steel, 12 minutes), not on any benchmark. `model_layer.py` adds
the model-written layer (scene descriptions through a local Ollama vision model) and has
been run on the same material with two small models. `bench/` holds the first question
harness: hand-written multiple-choice questions about a film, a screencast, a lecture
and the synthetic clip, a runner that scores a local vision model on any bundle, and the
first results, which compare the two selection rules with a uniform-sampling baseline at
equal tokens. There is no
speech-to-text yet. `docs/handoff.md` has the numbers.

## Contents

| File | What it is |
| --- | --- |
| [`v2md.py`](v2md.py) | Prototype converter: video in, `video.md` + `frames/` + `manifest.json` out |
| [`app.py`](app.py), [`app.html`](app.html) | Local web page: give it a video file or a YouTube link, get the `.md` file (and a ZIP with the frames) |
| [`tools/open_app.sh`](tools/open_app.sh) | Runs the app on the GPU server and opens a tunnel to it, for use from the Mac |
| [`desktop/`](desktop/) | The same app as a desktop window (Electron): starts it on the GPU server over SSH and shows its page; `npm run package` builds a double-click macOS app |
| [`model_layer.py`](model_layer.py) | Adds a labelled, model-written section to `video.md` and writes `model.json`, using an Ollama vision model |
| [`tools/make_synthetic_clip.sh`](tools/make_synthetic_clip.sh) | Builds the 43-second synthetic test clip (five scenes, embedded subtitles) with ffmpeg |
| [`tools/coverage.py`](tools/coverage.py) | Pixel-level representation error of one or more bundles of the same video, for comparing selection rules |
| [`bench/harness.py`](bench/harness.py) | Question harness: asks an Ollama vision model multiple-choice questions from a bundle's frames, scores them, and compares paired runs |
| [`bench/screen.py`](bench/screen.py) | Finds questions a model can answer without the video: asks each blind under four option rotations, then keeps only the questions no screening model answers |
| [`bench/questions/`](bench/questions/) | The question sets: 44 for Tears of Steel, 41 for a Linux screencast, 30 for a whiteboard lecture, 15 for the synthetic clip, each marked temporal or not; and the leak-screened `*-q2` sets (67, 50, 34) with the pools they were selected from |
| [`bench/results/`](bench/results/), [`bench/results-q2/`](bench/results-q2/) | Result files from the runs reported in `docs/handoff.md`, with every model reply, on the first and the leak-screened question sets |
| [`docs/video/`](docs/video/) | A 5:42 explainer for YouTube (how to use the app, what it saves): the scripts that make it and its upload text; the video itself is generated, not committed |
| [`docs/handoff.md`](docs/handoff.md) | Current state, machines, results so far and next steps |
| [`docs/report-summary.md`](docs/report-summary.md) | Two-page summary: findings, gap, design, plan, risks |
| [`docs/prior-work.md`](docs/prior-work.md) | Survey of prior studies and tools, with links and a gap analysis |
| [`docs/research-plan.md`](docs/research-plan.md) | Hypotheses, converter design, bundle format, evaluation, phases, risks |

## The app

```
tools/open_app.sh                    # from the Mac: runs the app on the GPU server, then open http://localhost:8765
python3 app.py                       # on a machine that has ffmpeg itself
cd desktop && npm install && npm start    # the same page in a desktop window (first start fetches Electron, 121 MB)
```

Paste a YouTube link or choose a video file. The page gives back `video.md`, named after
the video, and a ZIP that also holds the frames it links to. Ctrl-C stops the app;
finished conversions stay in `~/v2md-app/jobs/` on the machine that ran it, and the copy
of the video is deleted when a job ends or the app stops.

- **Desktop window.** [`desktop/`](desktop/) is an Electron shell, not a second converter:
  it starts `app.py` on the GPU server over SSH (key login only, it never asks for a password),
  forwards local port 8775 to it and shows the page. Nothing is converted on the Mac.
  Quitting the window stops `app.py` on the server, so it asks first when a conversion is
  running. `npm run package` builds `desktop/dist/Video to Markdown-darwin-arm64/Video to
  Markdown.app` (about 250 MB, ad-hoc signed, for this Mac only). It needs Node.js 22.12
  or later.
- **Which server.** `tools/open_app.sh` and the desktop window run the app on the machine
  named by `V2MD_HOST=user@host`, or on the first line of `.v2md-host` at the top of the
  repository (git-ignored, so the address stays out of it); the packaged app reads a
  `host` file in its settings folder. That machine needs this repository in
  `~/agent-video-converter`, with its `.venv`, and SSH key login.

- **Captions.** Captions the uploader provided go through the converter like any
  subtitles. Captions from YouTube's speech recognition go in a section of their own,
  marked as not deterministic. A file without subtitles gets none: there is no
  speech-to-text.
- **Frame descriptions** (on by default, can be switched off or skipped part-way) are the
  model layer below, written by `mistral-small3.2:24b`. On the GPU server they take about 6 seconds
  a frame plus a minute to start, so about 7 minutes for 60 frames, and they can be wrong.
- **YouTube** needs [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) with a JavaScript
  runtime: `uv tool install --python 3.12 "yt-dlp[default]" --with deno`. YouTube changes
  often; if links stop working, run `uv tool upgrade yt-dlp`. Only use videos you own or
  have permission to download.
- **Access.** The app listens on 127.0.0.1 and has no login. Do not put it on a network.

## Using the prototype

Needs Python 3.10+, `numpy`, `Pillow`, and the `ffmpeg` and `ffprobe` programs.

```
python3 v2md.py convert input.mp4 -o out/            # writes out/video.md, out/frames/, out/manifest.json
python3 v2md.py convert input.mp4 -o out/ --max-frames 20
python3 v2md.py convert input.mp4 -o out/ --rule equal-change   # the other selection rule
python3 v2md.py convert input.mp4 -o out/ --rule uniform        # clock-based baseline, same frame count
python3 v2md.py verify input.mp4 out/                # re-runs the analysis and compares hashes
tools/make_synthetic_clip.sh out/synthetic.mp4       # 43-second test clip; needs ffmpeg with drawtext and a TTF font
tools/coverage.py input.mp4 out-a/ out-b/            # compare bundles of the same video
```

The question harness needs the same Ollama server as the model layer:

```
bench/harness.py run out/ bench/questions/tos.json -o bench/results/my-run.json --model gemma4:e4b
bench/harness.py run --no-frames bench/questions/tos.json -o bench/results/control.json --model gemma4:e4b
bench/harness.py extend bench/results/my-run.json --re-ask 1024   # ask cut-off replies of a stored run again
bench/harness.py report bench/results/*.json        # accuracy table and paired McNemar tests
bench/harness.py compare my-run.json my-rerun.json  # answers that differ between unchanged reruns
bench/screen.py run POOL.json -o SCREEN.json --model gemma4:e4b      # blind, four option rotations
bench/screen.py select POOL.json SCREEN-*.json -o QUESTIONS.json     # drop what models answer blind
```

It sends every kept frame with its time, then one question at a time, so a server that
caches the prompt prefix answers each question after the first in about a second. The
result file records the model, its digest, every reply, the bundle's hash, and how much
of the model the server held in GPU memory while it ran.

A reply gets 64 tokens. One that uses them all without a letter at its start (a model
that explains before it answers) is asked again with 1024; `extend` does the same for a
stored result file. The report counts the replies that name no letter as abstained
(the model declines), cut off or unparsed, and gives a guess-adjusted score that credits
each of them with the quarter a guess would have earned.

The optional model layer needs a running [Ollama](https://ollama.com) server with a
vision-capable model (tested with `qwen3.5:2b` and `gemma4:e4b`):

```
python3 model_layer.py out/ --model qwen3.5:2b --summary   # writes out/model.json, adds a section to out/video.md
python3 model_layer.py out/ --model gemma4:e4b --limit 3 --no-markdown   # try three frames, touch nothing but model.json
```

The section it adds is marked `<!-- model-layer:start -->` ... `<!-- model-layer:end -->`,
names the model and its digest, and is not covered by the bundle hash; `verify` ignores it.

How it chooses frames: the video is examined at 4 frames per second on a 64x36
brightness grid. A new stretch starts when the picture differs enough from the first
frame of the current stretch; each stretch keeps its calmest frame. A stretch in which
the picture keeps moving is also cut every `--max-gap-seconds` (default 30), so no moving
minute of video is left without a frame; a static stretch is not cut, so a long still
slide stays one frame. If that gives more frames than `--max-frames`, the threshold is
raised in fixed steps until it fits and then bisected down to the lowest value that
still fits; if the time limit alone makes too many frames, it is doubled. The manifest
records why each frame was kept (`change`, `time` or `start`).

`--rule equal-change` is the alternative: each frame's change is capped at the cut
threshold, summed over the video, and the sum is split into equal shares with one frame
per share, under the same time limit. On a film it spreads frames far more evenly over
time than the threshold rule and needs almost no time-forced frames, at the cost of a
somewhat higher pixel-level representation error. `tools/coverage.py` measures that error
for any bundles of the same video. `--rule uniform` keeps the middle frame of each of
`--max-frames` equal time shares, with no change analysis at all: it is the clock-based
baseline the other two rules are compared with, at the same frame count and so the same
image tokens. The first question-harness results on the two rules and the baseline are in
`docs/handoff.md`; they come from three videos, four local models of 8B to 31B, 115
questions in the first sets and 151 in sets screened so that the models cannot answer
them blind, so they are a pilot, not a finding. On a still screencast the change-driven
rules stop short of the frame budget and answer as well as uniform sampling at the full
budget; otherwise the rules are within noise of each other on both question sets.

Subtitles already in the file (or a `--subs` sidecar) are placed under the stretch they
start in. No speech recognition is run.

Known limits of this version:

- Tested on one synthetic clip, one film, one screencast and one lecture. Thresholds are
  first guesses; only the time limit and the threshold search have been adjusted from
  real video.
- Continuous motion is capped at one frame per second, so it saves nothing there.
- When the frame limit binds, a slide that builds up may be shown mid-build, and a frame
  forced by the time limit is the calmest frame of its window, not the most informative.
- "Shot" numbers are approximate; a large on-screen change can count as a new shot.
- The motion label is a whole-frame mean, so a small moving element on a static
  background reads as "minor change" or "still".
- Identical output across runs and decoder thread counts was confirmed on one machine
  (ffmpeg 8.1.3 static build). Other machines and ffmpeg builds are untested.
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

## Licence

Apache License 2.0: see [`LICENSE`](LICENSE). The test videos and their frames are not part of
the repository; each keeps its own Creative Commons licence, listed in `docs/handoff.md`.

## Name

The project is Video to Markdown, in the repository `Video-to-Markdown`. Its working name,
`agent-video-converter`, survives in older notes and as the folder the desktop app expects on
the GPU server (`~/agent-video-converter`).
