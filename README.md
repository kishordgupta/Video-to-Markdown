# Video to Markdown

Turn a video into a Markdown file (a timeline, the captions, and links to a few still
frames) so an AI agent can read it for far fewer tokens than looking at one frame every
second. The frames and the timeline come from plain arithmetic, not an AI model: the same
video always gives the same file.

**[Watch the 5-minute explainer](https://youtu.be/iasZofdZq_U)** · Apache-2.0 · Research
prototype: tested on four videos with local models, not a benchmark.

- [How it saves tokens](#how-it-saves-tokens)
- [Results so far](#results-so-far)
- [Quick start](#quick-start)
- [Using it](#using-it): command line, web app, desktop window, frame descriptions
- [How it works](#how-it-works)
- [Measuring it](#measuring-it)
- [Known limits](#known-limits)
- [Background](#background)
- [Repository contents](#repository-contents)

## How it saves tokens

A model that "watches" a video is usually given frames on a clock, one a second, and
pays for every one, although most of them repeat the frame before. Video to Markdown does
the watching on your own machine: it keeps about 60 frames, one for each stretch where the
picture stays the same, and writes what happens as text. A local model can add a sentence
per frame. The frontier model then reads a few thousand tokens of text and opens a frame
only when it needs to see it.

```mermaid
flowchart TB
    V(["A 10-12 minute video"])

    C1["The usual way:<br/>one frame a second,<br/>620-730 frames"]

    subgraph LOCAL["On your machine"]
        L1["v2md.py, no AI model<br/>keeps about 60 frames,<br/>one per unchanging stretch"]
        L3["Local LLM via Ollama<br/>(optional)<br/>one sentence per frame:<br/>about 65 tokens of text<br/>instead of 230-410<br/>for the image"]
        L2["video.md<br/>timeline, captions,<br/>links to the frames:<br/>about 2,200 tokens"]
        L1 --> L2
        L1 -. frames .-> L3
        L3 -. descriptions .-> L2
    end

    F["Frontier LLM (API)<br/>reads the text first,<br/>opens a frame only<br/>when it needs one"]

    V --> C1
    V --> LOCAL
    C1 -- "169,000-258,000<br/>tokens of images" --> F
    L2 -- "2,200 tokens of text<br/>+ 13,600-24,400 if<br/>every frame is opened" --> F
```

Where the numbers come from:

- Image tokens are Claude's published image formula applied to the three 10-12 minute
  test videos below (frames 644 pixels wide); text tokens are characters divided by four.
  They are estimates, not billed counts.
- The 65 tokens per description come from one 43-second clip converted with
  descriptions on.
- **Not measured yet:** a frontier model answering from these files, and whether the
  descriptions let it open fewer frames. What has been measured is below, with a small
  local model answering.

## Results so far

Three Creative Commons videos of 10 to 12 minutes, 151 multiple-choice questions about
what is on screen (kept only if models could not answer them without the video), and one
small local model, `gemma4:e4b`, answering from the frames. Each cell is questions right,
then tokens as that model counts them.

| Video | One frame a second | The app's default: 60 frames | 60 frames, evenly spaced | No frames |
| --- | --- | --- | --- | --- |
| Screen recording, 11:59, 50 questions | 32 · 86,284 | **35 · 7,258** (8%) | 32 · 7,254 | 17 · 107 |
| Whiteboard lecture, 10:22, 34 questions | 22 · 98,930 | **24 · 9,434** (10%) | 26 · 9,590 | 6 · 111 |
| Short film, 12:14, 67 questions | 54 · 69,142 | **37 · 5,605** (8%) | 43 · 5,701 | 18 · 113 |

- On the screen recording and the lecture, about a tenth of the tokens answered as many
  questions. On the lecture that is partly because this small model did worse with all
  622 frames than with 20.
- On the film, fewer frames lost answers: there the detail is between the frames.
- Picking frames by change did no better than spacing them evenly at the same count; the
  saving comes from sending fewer frames. Where the picture stays still it stops early:
  on the screen recording, 107 frames of a 150 limit scored as well as 150 evenly spaced
  ones, with 29% fewer tokens.
- Questions about order and timing stayed hard on every video.
- One model, three videos, 151 questions: a pilot, not a benchmark. Runs with three more
  local models (12B to 31B) and the first, unscreened question sets are in
  [`docs/handoff.md`](docs/handoff.md).

## Quick start

Needs Python 3.10 or later and `ffmpeg` with `ffprobe` (macOS: `brew install ffmpeg`;
Ubuntu: `sudo apt install ffmpeg`).

```
git clone https://github.com/kishordgupta/Video-to-Markdown.git
cd Video-to-Markdown
python3 -m venv .venv
.venv/bin/pip install numpy pillow
.venv/bin/python v2md.py convert input.mp4 -o out/
```

That writes `out/video.md` (the file to read first), `out/frames/` and
`out/manifest.json`. Give `video.md` to your agent with the `frames` folder next to it:
the file tells it to read the timeline first and open a frame only when it needs one.

## Using it

The commands below call `python3`; with the quick start's `.venv`, run
`source .venv/bin/activate` first, or write `.venv/bin/python` instead.

### Command line

```
python3 v2md.py convert input.mp4 -o out/            # writes out/video.md, out/frames/, out/manifest.json
python3 v2md.py convert input.mp4 -o out/ --max-frames 20
python3 v2md.py convert input.mp4 -o out/ --rule equal-change   # the other selection rule
python3 v2md.py convert input.mp4 -o out/ --rule uniform        # clock-based baseline, same frame count
python3 v2md.py verify input.mp4 out/                # re-runs the analysis and compares hashes
tools/make_synthetic_clip.sh out/synthetic.mp4       # 43-second test clip; needs ffmpeg with drawtext and a TTF font
tools/coverage.py input.mp4 out-a/ out-b/            # compare bundles of the same video
```

### Web app

A local page: paste a YouTube link or choose a video file, and get back `video.md`, named
after the video, and a ZIP that also holds the frames it links to. It runs on macOS or
Linux.

```
python3 app.py                       # then open http://localhost:8765
tools/open_app.sh                    # or run it on a GPU server over SSH and open http://localhost:8765
```

Ctrl-C stops the app. Finished conversions stay in `~/v2md-app/jobs/` on the machine that
ran it, and the copy of the video is deleted when a job ends or the app stops.

- **Captions.** Captions the uploader provided go through the converter like any
  subtitles. Captions from YouTube's speech recognition go in a section of their own,
  marked as not deterministic. A file without subtitles gets none: there is no
  speech-to-text.
- **Frame descriptions** (on by default, can be switched off or skipped part-way) are
  written by a local model, `mistral-small3.2:24b`, as described below. On the GPU server
  they take about 6 seconds a frame plus a minute to start, so about 7 minutes for 60
  frames, and they can be wrong.
- **YouTube** needs [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) with a JavaScript
  runtime: `uv tool install --python 3.12 "yt-dlp[default]" --with deno`. YouTube changes
  often; if links stop working, run `uv tool upgrade yt-dlp`. Only use videos you own or
  have permission to download.
- **Access.** The app listens on 127.0.0.1 and has no login. Do not put it on a network.

### Desktop window

```
cd desktop && npm install && npm start    # first start fetches Electron, 121 MB
```

[`desktop/`](desktop/) is an Electron window onto the same app, not a second converter: it
starts `app.py` on the GPU server over SSH (key login only, it never asks for a password),
forwards local port 8775 to it and shows the page. Nothing is converted on the computer in
front of you. Quitting the window stops `app.py` on the server, so it asks first when a
conversion is running. It needs Node.js 22.12 or later. `npm run package` builds
`desktop/dist/Video to Markdown-darwin-arm64/Video to Markdown.app` (about 250 MB,
ad-hoc signed, for this Mac only).

- **Which server.** `tools/open_app.sh` and the desktop window run the app on the machine
  named by `V2MD_HOST=user@host`, or on the first line of `.v2md-host` at the top of the
  repository (git-ignored, so the address stays out of it); the packaged app reads a
  `host` file in its settings folder. That machine needs this repository in
  `~/agent-video-converter`, with its `.venv`, and SSH key login.

### Frame descriptions by a local model

[`model_layer.py`](model_layer.py) adds a sentence per frame, written by a vision model
on a running [Ollama](https://ollama.com) server (tested with `qwen3.5:2b`, `gemma4:e4b`
and `mistral-small3.2:24b`):

```
python3 model_layer.py out/ --model qwen3.5:2b --summary   # writes out/model.json, adds a section to out/video.md
python3 model_layer.py out/ --model gemma4:e4b --limit 3 --no-markdown   # try three frames, touch nothing but model.json
```

The section it adds is marked `<!-- model-layer:start -->` ... `<!-- model-layer:end -->`,
names the model and its digest, and is not covered by the bundle hash; `verify` ignores
it.

## How it works

**Choosing frames.** The video is examined at 4 frames per second on a 64x36 brightness
grid. A new stretch starts when the picture differs enough from the first frame of the
current stretch; each stretch keeps its calmest frame. A stretch in which the picture
keeps moving is also cut every `--max-gap-seconds` (default 30), so no moving minute of
video is left without a frame; a static stretch is not cut, so a long still slide stays
one frame. If that gives more frames than `--max-frames`, the threshold is raised in
fixed steps until it fits and then bisected down to the lowest value that still fits; if
the time limit alone makes too many frames, it is doubled. The manifest records why each
frame was kept (`change`, `time` or `start`).

**Other rules.** `--rule equal-change` caps each frame's change at the cut threshold, sums
it over the video, and splits the sum into equal shares with one frame per share, under
the same time limit. On a film it spreads frames far more evenly over time than the
threshold rule and needs almost no time-forced frames, at the cost of a somewhat higher
pixel-level representation error; `tools/coverage.py` measures that error for any bundles
of the same video. `--rule uniform` keeps the middle frame of each of `--max-frames` equal
time shares, with no change analysis at all: it is the clock-based baseline the other two
rules are compared with, at the same frame count and so the same image tokens.

**Same video, same file.** Every step is fixed integer arithmetic on decoded frames, with
ties broken by frame index, so the same input, settings and tool versions give the same
bundle and the same hash; `verify` re-runs the analysis and compares. Anything a model
writes (frame descriptions, YouTube's speech-recognition captions) goes in a labelled
section outside that hash.

**Captions.** Subtitles already in the file (or a `--subs` sidecar) are placed under the
stretch they start in. No speech recognition is run.

## Measuring it

[`bench/`](bench/) asks a local vision model multiple-choice questions about a video from
a bundle's frames, scores the answers, and compares runs. It needs an Ollama server, like
the model layer:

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

## Known limits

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
- There is no speech-to-text: a video without subtitles or YouTube captions gets no
  spoken words.

## Background

**The idea in three sentences.** Video models today mostly sample frames on a clock (for
example one frame per second) and pay tokens for every frame, although most of those
tokens repeat what the previous frame already showed. A converter can instead spend
tokens only where the picture changes, and hand the model a small set of labelled images
and a manifest. If the converter uses only fixed, classical signal processing, the same
input always gives the same output, which makes results cacheable, auditable and
reproducible.

**What is and is not established.**

- Established by prior work: most video tokens are redundant, and frame selection,
  token pruning and codec signals can each remove a large share of them.
- Not established: that a fully deterministic, question-independent converter placed in
  front of a closed API model keeps accuracy at a small token budget. That is the
  claim this project tests.

## Repository contents

| File | What it is |
| --- | --- |
| [`v2md.py`](v2md.py) | The converter: video in, `video.md` + `frames/` + `manifest.json` out |
| [`app.py`](app.py), [`app.html`](app.html) | Local web page: give it a video file or a YouTube link, get the `.md` file (and a ZIP with the frames) |
| [`desktop/`](desktop/) | The same app as a desktop window (Electron), running the converter on a GPU server over SSH |
| [`model_layer.py`](model_layer.py) | Adds a labelled, model-written section to `video.md` and writes `model.json`, using an Ollama vision model |
| [`tools/open_app.sh`](tools/open_app.sh) | Runs the app on a GPU server and opens an SSH tunnel to it |
| [`tools/make_synthetic_clip.sh`](tools/make_synthetic_clip.sh) | Builds the 43-second synthetic test clip (five scenes, embedded subtitles) with ffmpeg |
| [`tools/coverage.py`](tools/coverage.py) | Pixel-level representation error of one or more bundles of the same video, for comparing selection rules |
| [`bench/harness.py`](bench/harness.py) | Question harness: asks an Ollama vision model multiple-choice questions from a bundle's frames, scores them, and compares paired runs |
| [`bench/screen.py`](bench/screen.py) | Finds questions a model can answer without the video: asks each blind under four option rotations, then keeps only the questions no screening model answers |
| [`bench/questions/`](bench/questions/) | The question sets: 44 for Tears of Steel, 41 for a Linux screencast, 30 for a whiteboard lecture, 15 for the synthetic clip, each marked temporal or not; and the leak-screened `*-q2` sets (67, 50, 34) with the pools they were selected from |
| [`bench/results/`](bench/results/), [`bench/results-q2/`](bench/results-q2/) | Result files from the runs reported in `docs/handoff.md`, with every model reply, on the first and the leak-screened question sets |
| [`docs/video/`](docs/video/) | The 5:42 explainer for YouTube: the scripts that make it and its upload text; the video itself is generated, not committed |
| [`docs/handoff.md`](docs/handoff.md) | Current state, machines, results so far and next steps |
| [`docs/report-summary.md`](docs/report-summary.md) | Two-page summary: findings, gap, design, plan, risks |
| [`docs/prior-work.md`](docs/prior-work.md) | Survey of prior studies and tools, with links and a gap analysis |
| [`docs/research-plan.md`](docs/research-plan.md) | Hypotheses, converter design, bundle format, evaluation, phases, risks |

## Licence

Apache License 2.0: see [`LICENSE`](LICENSE). The test videos and their frames are not part
of the repository; each keeps its own Creative Commons licence, listed in
[`docs/handoff.md`](docs/handoff.md).

The project's working name, `agent-video-converter`, survives in older notes and as the
folder the desktop app expects on the GPU server (`~/agent-video-converter`).
