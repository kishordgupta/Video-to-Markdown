# Video to Markdown

Turn a video into a Markdown file (a timeline, the captions, and links to a few still
frames) so an AI agent can read it for far fewer tokens than looking at one frame every
second. The frames and the timeline come from plain arithmetic, not an AI model: the same
video always gives the same file.

**[Watch the 5-minute explainer](https://youtu.be/iasZofdZq_U)** ·
**[Documentation](docs/README.md)** · Apache-2.0 · Research prototype: tested on four
videos with local models, not a benchmark.

## How it saves tokens

A model that "watches" a video is usually given one frame a second and pays for every
one. Video to Markdown does the watching on your own machine: it keeps about 60 frames,
writes what happens as text, and can have a local model describe each frame. The
frontier model reads a few thousand tokens of text and opens a frame only when it needs
to see it.

```mermaid
flowchart TB
    V(["A 10-12 minute<br/>video"])

    C1["The usual way:<br/>one frame<br/>a second,<br/>620-730 frames"]

    subgraph LOCAL["On your machine"]
        L1["v2md.py,<br/>no AI model:<br/>keeps about<br/>60 frames,<br/>one for each<br/>steady stretch"]
        L3["Local LLM,<br/>optional:<br/>one sentence<br/>per frame,<br/>about 65 tokens<br/>instead of<br/>230 to 410<br/>for the image"]
        L2["video.md:<br/>timeline,<br/>captions,<br/>frame links,<br/>about 2,200<br/>tokens"]
        L1 --> L2
        L1 -. frames .-> L3
        L3 -. descriptions .-> L2
    end

    F["Frontier LLM<br/>through an API<br/>reads the text<br/>first, opens<br/>a frame only<br/>when needed"]

    V --> C1
    V --> LOCAL
    C1 -- "169,000-258,000<br/>tokens of images" --> F
    L2 -- "2,200 tokens of text<br/>+ 13,600-24,400 if<br/>every frame is opened" --> F
```

Image tokens are estimates from Claude's published image formula on the three test
videos below. A frontier model answering from these files has not been measured yet:
[where the figures come from](docs/results.md#token-figures-in-the-diagram).

## Results so far

151 questions about what is on screen in three Creative Commons videos, answered by a
small local model (`gemma4:e4b`). Each cell is questions right, then tokens.

| Video | One frame a second | The app's 60 frames | 60 evenly spaced | No frames |
| --- | --- | --- | --- | --- |
| Screen recording, 12 min | 32 / 50 · 86,284 | **35 / 50 · 7,258** | 32 / 50 · 7,254 | 17 / 50 · 107 |
| Whiteboard lecture, 10 min | 22 / 34 · 98,930 | **24 / 34 · 9,434** | 26 / 34 · 9,590 | 6 / 34 · 111 |
| Short film, 12 min | 54 / 67 · 69,142 | **37 / 67 · 5,605** | 43 / 67 · 5,701 | 18 / 67 · 113 |

About a tenth of the tokens answered as many questions on the screen recording and the
lecture; on the film, fewer frames lost answers. Picking frames by change did no better
than spacing them evenly. One small model and three videos: a pilot, not a benchmark.
[More in Results](docs/results.md).

## Quick start

Needs Python 3.10 or later and `ffmpeg` with `ffprobe`.

```
git clone https://github.com/kishordgupta/Video-to-Markdown.git
cd Video-to-Markdown
python3 -m venv .venv
.venv/bin/pip install numpy pillow
.venv/bin/python v2md.py convert input.mp4 -o out/
```

Give `out/video.md` to your agent with the `out/frames/` folder next to it. The web app,
the desktop window and frame descriptions are in [Using it](docs/usage.md).

## Documentation

- [Using it](docs/usage.md): install, command line, web app, desktop window, frame descriptions
- [How it works](docs/how-it-works.md): the idea, how frames are chosen, why the same video gives the same file, known limits
- [Results](docs/results.md): what has been measured, where the figures come from, the question harness
- [All documentation](docs/README.md): the research log, plan, prior work, and the repository's contents

## Licence

Apache License 2.0: see [`LICENSE`](LICENSE). The test videos are not part of the
repository; each keeps its own Creative Commons licence.
