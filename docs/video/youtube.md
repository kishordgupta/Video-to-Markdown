# YouTube upload text

Uploaded as private on 18 December: https://youtu.be/iasZofdZq_U

For `docs/video/build/video-to-markdown.mp4` (5:42, 1920x1080, no narration) and its
thumbnail `docs/video/build/thumbnail.png` (1280x720). The numbers below are the ones on
the slides; `render.js` reads them from `bench/results-q2/` and checks them.

## Title

Video to Markdown: how it works, how to use it, and what it saves in tokens

## Description

Exactly as it goes into YouTube (line breaks matter there, so it is not wrapped):

```text
Video to Markdown turns a video into a Markdown file (a text timeline, the captions, and links to a few still frames) so an AI agent can read it for far fewer tokens than looking at one frame every second. The timeline and frames come from plain arithmetic, not an AI model: the same video gives the same file.

Code: https://github.com/kishordgupta/Video-to-Markdown

What it saved, in a pilot on three Creative Commons videos (151 questions, one small local model, gemma4:e4b, tokens as that model counts them):

- Screen recording, 12 min: the app's 60 frames used 8% of the tokens of one frame a second and answered as many questions (35 and 32 of 50).
- Whiteboard lecture, 10 min: 10% of the tokens, as many right answers (24 and 22 of 34). This model did worse with all 622 frames than with 20, so that bar was low.
- Short film, 12 min: fewer right answers (37 against 54 of 67). On moving video the detail is between the frames.

Picking frames by change did no better than spacing them evenly at the same count: the saving comes from sending fewer frames. One model, three videos, 151 questions: a pilot, not a benchmark.

The wait while the server converts the demo video is sped up, and marked on screen.

Chapters
0:00 What it is
0:12 Why video costs so many tokens
1:05 How to use it
2:09 Settings, and handing the file to an agent
2:54 What it saves
4:44 Where it falls short
5:13 In short

Download and install (macOS or Linux)
1. Download: git clone https://github.com/kishordgupta/Video-to-Markdown.git (or Code, then Download ZIP, on the GitHub page)
2. Install Python 3.10 or later and ffmpeg (macOS: brew install ffmpeg; Ubuntu: sudo apt install ffmpeg)
3. Set up: cd Video-to-Markdown, then python3 -m venv .venv, then .venv/bin/pip install numpy pillow
4. Convert a video file: .venv/bin/python v2md.py convert input.mp4 -o out/ (writes out/video.md and the frames it links to in out/frames/)
5. The app shown in the video: .venv/bin/python app.py, then open http://localhost:8765 in your browser
6. Optional, for YouTube links: yt-dlp with a JavaScript runtime: uv tool install --python 3.12 "yt-dlp[default]" --with deno
7. Optional, for frame descriptions: Ollama and the model: ollama pull mistral-small3.2:24b
8. Optional desktop window (Node.js 22.12 or later): cd desktop, npm install, then V2MD_HOST=you@yourserver npm start. It runs the converter on that server over SSH, so the server needs the repository cloned into ~/agent-video-converter, with its .venv.
Only convert videos you own or have permission to download.

Videos shown, all under Creative Commons licences:
- "Pressure in liquids", FuseSchool – Global Education, CC BY: https://www.youtube.com/watch?v=TpHv-sGE_Dk
- "Going Linux Screencast #009: Installing and Using TestDisk", Larry Bushey, 2015, CC BY 4.0: https://archive.org/details/glsc009
- "Math 4 Teens – Induction – Problem 01", Zor Shekhtman, Unizor, 2010, CC BY 3.0: https://archive.org/details/Unizor_Math4Teens_Induction-Problem01
- "Tears of Steel", Blender Foundation, mango.blender.org, CC BY 3.0

Models, run locally with Ollama: gemma4:e4b answered the questions; mistral-small3.2:24b writes the optional frame descriptions.
```

## Tags

video to markdown, AI agents, tokens, multimodal, LLM, video understanding, keyframes

## Before uploading

- The description links to the public repository, renamed Video-to-Markdown on 18
  December (Apache-2.0). The video's title slide still shows the working name
  agent-video-converter.
- The install steps were written from the README and the code; a clean install from
  them has not been tried.
- The chapter times come from `build/chapters.txt`; they change if the slides do.
