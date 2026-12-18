# Using Video to Markdown

[Back to the README](../README.md) · [All docs](README.md)

## Install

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

The commands below call `python3`; with the quick start's `.venv`, run
`source .venv/bin/activate` first, or write `.venv/bin/python` instead.

## Command line

```
python3 v2md.py convert input.mp4 -o out/            # writes out/video.md, out/frames/, out/manifest.json
python3 v2md.py convert input.mp4 -o out/ --max-frames 20
python3 v2md.py convert input.mp4 -o out/ --rule equal-change   # the other selection rule
python3 v2md.py convert input.mp4 -o out/ --rule uniform        # clock-based baseline, same frame count
python3 v2md.py verify input.mp4 out/                # re-runs the analysis and compares hashes
tools/make_synthetic_clip.sh out/synthetic.mp4       # 43-second test clip; needs ffmpeg with drawtext and a TTF font
tools/coverage.py input.mp4 out-a/ out-b/            # compare bundles of the same video
```

## Web app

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

## Desktop window

```
cd desktop && npm install && npm start    # first start fetches Electron, 121 MB
```

[`desktop/`](../desktop/) is an Electron window onto the same app, not a second converter: it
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

## Frame descriptions by a local model

[`model_layer.py`](../model_layer.py) adds a sentence per frame, written by a vision model
on a running [Ollama](https://ollama.com) server (tested with `qwen3.5:2b`, `gemma4:e4b`
and `mistral-small3.2:24b`):

```
python3 model_layer.py out/ --model qwen3.5:2b --summary   # writes out/model.json, adds a section to out/video.md
python3 model_layer.py out/ --model gemma4:e4b --limit 3 --no-markdown   # try three frames, touch nothing but model.json
```

The section it adds is marked `<!-- model-layer:start -->` ... `<!-- model-layer:end -->`,
names the model and its digest, and is not covered by the bundle hash; `verify` ignores
it.
