# Video to Markdown (repository `Video-to-Markdown`)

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
- Report results as they are. So far one synthetic clip, one film, one screencast and
  one lecture have been tested, with 115 hand-written questions, 151 leak-screened q2
  questions and four local models (8B to 31B): the selection rules are within noise of a
  uniform baseline at equal tokens on both sets, token savings are shown only on still
  video, and nothing is a benchmark result. The q2 screen is model-relative: a model
  that was not screened needs its own screen or control.
- Compare methods at equal tokens, and report temporally sensitive questions separately
  (research plan, section 8).

## Commands

```
python3 v2md.py convert input.mp4 -o out/                   # threshold rule (default)
python3 v2md.py convert input.mp4 -o out/ --rule equal-change
python3 v2md.py convert input.mp4 -o out/ --rule uniform    # clock-based baseline
python3 v2md.py verify input.mp4 out/
tools/coverage.py input.mp4 out-a/ out-b/                   # compare bundles of one video
python3 model_layer.py out/ --model qwen3.5:2b --summary   # optional model layer
tools/open_app.sh                                          # web app (app.py) on the GPU server, at localhost:8765
cd desktop && npm start                                    # the same app in an Electron window (port 8775)
bench/harness.py run out/ bench/questions/tos.json -o bench/results/NAME.json --model gemma4:e4b
bench/harness.py extend bench/results/NAME.json --re-ask 1024   # re-ask cut-off replies of a stored run
bench/harness.py report bench/results/*.json               # accuracy table, paired tests
bench/harness.py compare NAME.json NAME-r1.json            # what differs between unchanged reruns
bench/screen.py run POOL.json -o SCREEN.json --model gemma4:e4b   # blind screen, 4 rotations
bench/screen.py select POOL.json SCREEN-*.json -o SET.json         # keep what no model knows blind
tools/make_synthetic_clip.sh out/synthetic.mp4             # reproducible 43 s test clip
```

`v2md.py` needs Python 3.10+, `numpy`, `Pillow`, and the `ffmpeg` and `ffprobe` programs.
`app.py` (video file or YouTube link in, `.md` out) calls `v2md.py` and `model_layer.py`,
and `yt-dlp` for links; captions from YouTube's speech recognition are model-written, so
they go in their own labelled section, never through `--subs`.
`desktop/` is an Electron window for that app and converts nothing itself: it starts
`app.py` on the GPU server over SSH and shows its page (`npm run package` builds the macOS app).
After changing `app.py` or `app.html`, copy them to the GPU server, where the app runs.
Keep the GPU server's address and login out of tracked files: they live in the git-ignored
`.v2md-host`, which `tools/open_app.sh` and the desktop app read.
`model_layer.py` and `bench/harness.py` need only the standard library and a running
Ollama server with a vision model. Of the models on the GPU server, `gemma4:e4b`, `gemma3:12b` and
`mistral-small3.2:24b` reuse the prompt cache across questions and the `qwen3.5` models
do not, which makes the harness twenty to thirty times slower with qwen. Ollama refuses a
request over about 170 MB of images (HTTP 413): for hundreds of frames convert with
`--image-format jpg`. Tokens per frame depend on the frame shape and the model (94 to
445 on 644-pixel-wide frames); the 4:3 lecture's 150-frame bundles need `--num-ctx 98304`
for mistral and its 622-frame bundle `--num-ctx 131072` for `gemma4:e4b`. Replies get 64
tokens and one that uses them without a letter at its start is asked again at 1024;
result files from harness 0.1.0 and 0.2.0 (16 and 64 tokens) were brought to the same
footing with `extend`. On the GPU server an unchanged rerun reproduces every reply (`compare`
checks this), but a reply asked again in another prompt-cache state can part from the
stored one; `extend` then needs `--keep-divergent`, which records where. Model inference and ffmpeg work run on the GPU server (see `docs/handoff.md`, "Machines"), never
on the Mac. On the GPU server ffmpeg is in `~/.local/bin`, which non-interactive SSH commands do
not have on PATH: prefix them with `export PATH=$HOME/.local/bin:$PATH`.
