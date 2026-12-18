# Documentation

[Back to the README](../README.md)

| Page | What it covers |
| --- | --- |
| [Using it](usage.md) | Install; the command line, the web app, the desktop window, frame descriptions by a local model |
| [How it works](how-it-works.md) | The idea, how frames are chosen, the other selection rules, why the same video gives the same file, known limits |
| [Results](results.md) | What has been measured so far, where the token figures come from, and the question harness |
| [Handoff](handoff.md) | The full research log: every run, result and decision, and the next steps |
| [Report summary](report-summary.md) | Two-page summary: findings, gap, design, plan, risks |
| [Research plan](research-plan.md) | Hypotheses, converter design, bundle format, evaluation, phases, risks |
| [Prior work](prior-work.md) | Survey of prior studies and tools, with links and a gap analysis |
| [Explainer video](video/README.md) | How the 5:42 YouTube explainer is made, and its upload text |

## Repository contents

| File | What it is |
| --- | --- |
| [`v2md.py`](../v2md.py) | The converter: video in, `video.md` + `frames/` + `manifest.json` out |
| [`app.py`](../app.py), [`app.html`](../app.html) | Local web page: give it a video file or a YouTube link, get the `.md` file (and a ZIP with the frames) |
| [`desktop/`](../desktop/) | The same app as a desktop window (Electron), running the converter on a GPU server over SSH |
| [`model_layer.py`](../model_layer.py) | Adds a labelled, model-written section to `video.md` and writes `model.json`, using an Ollama vision model |
| [`tools/open_app.sh`](../tools/open_app.sh) | Runs the app on a GPU server and opens an SSH tunnel to it |
| [`tools/make_synthetic_clip.sh`](../tools/make_synthetic_clip.sh) | Builds the 43-second synthetic test clip (five scenes, embedded subtitles) with ffmpeg |
| [`tools/coverage.py`](../tools/coverage.py) | Pixel-level representation error of one or more bundles of the same video, for comparing selection rules |
| [`bench/harness.py`](../bench/harness.py) | Question harness: asks an Ollama vision model multiple-choice questions from a bundle's frames, scores them, and compares paired runs |
| [`bench/screen.py`](../bench/screen.py) | Finds questions a model can answer without the video: asks each blind under four option rotations, then keeps only the questions no screening model answers |
| [`bench/questions/`](../bench/questions/) | The question sets: 44 for Tears of Steel, 41 for a Linux screencast, 30 for a whiteboard lecture, 15 for the synthetic clip, each marked temporal or not; and the leak-screened `*-q2` sets (67, 50, 34) with the pools they were selected from |
| [`bench/results/`](../bench/results/), [`bench/results-q2/`](../bench/results-q2/) | Result files from the runs reported in `docs/handoff.md`, with every model reply, on the first and the leak-screened question sets |
| [`docs/video/`](video/) | The 5:42 explainer for YouTube: the scripts that make it and its upload text; the video itself is generated, not committed |
| [`docs/handoff.md`](handoff.md) | Current state, machines, results so far and next steps |
| [`docs/report-summary.md`](report-summary.md) | Two-page summary: findings, gap, design, plan, risks |
| [`docs/prior-work.md`](prior-work.md) | Survey of prior studies and tools, with links and a gap analysis |
| [`docs/research-plan.md`](research-plan.md) | Hypotheses, converter design, bundle format, evaluation, phases, risks |

## Name

The project's working name, `agent-video-converter`, survives in older notes and as the
folder the desktop app expects on the GPU server (`~/agent-video-converter`).
