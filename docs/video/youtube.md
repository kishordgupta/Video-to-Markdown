# YouTube upload text

For `docs/video/build/video-to-markdown.mp4` (5:42, 1920x1080, no narration) and its
thumbnail `docs/video/build/thumbnail.png` (1280x720). The numbers below are the ones on
the slides; `render.js` reads them from `bench/results-q2/` and checks them.

## Title

Video to Markdown: how it works, how to use it, and what it saves in tokens

## Description

Video to Markdown turns a video into a Markdown file (a text timeline, the captions, and
links to a few still frames) so an AI agent can read it for far fewer tokens than
looking at one frame every second. The timeline and frames come from plain arithmetic,
not an AI model: the same video gives the same file.

What it saved, in a pilot on three Creative Commons videos (151 questions, one small
local model, gemma4:e4b, tokens as that model counts them):

- Screen recording, 12 min: the app's 60 frames used 8% of the tokens of one frame a
  second and answered as many questions (35 and 32 of 50).
- Whiteboard lecture, 10 min: 10% of the tokens, as many right answers (24 and 22 of
  34). This model did worse with all 622 frames than with 20, so that bar was low.
- Short film, 12 min: fewer right answers (37 against 54 of 67). On moving video the
  detail is between the frames.

Picking frames by change did no better than spacing them evenly at the same count: the
saving comes from sending fewer frames. One model, three videos, 151 questions: a pilot,
not a benchmark.

The wait while the server converts the demo video is sped up, and marked on screen.

Chapters
0:00 What it is
0:12 Why video costs so many tokens
1:05 How to use it
2:09 Settings, and handing the file to an agent
2:54 What it saves
4:44 Where it falls short
5:13 In short

Videos shown, all under Creative Commons licences:
- "Pressure in liquids", FuseSchool – Global Education, CC BY:
  https://www.youtube.com/watch?v=TpHv-sGE_Dk
- "Going Linux Screencast #009: Installing and Using TestDisk", Larry Bushey, 2015,
  CC BY 4.0: https://archive.org/details/glsc009
- "Math 4 Teens – Induction – Problem 01", Zor Shekhtman, Unizor, 2010, CC BY 3.0:
  https://archive.org/details/Unizor_Math4Teens_Induction-Problem01
- "Tears of Steel", Blender Foundation, mango.blender.org, CC BY 3.0

Models, run locally with Ollama: gemma4:e4b answered the questions; mistral-small3.2:24b
writes the optional frame descriptions.

## Tags

video to markdown, AI agents, tokens, multimodal, LLM, video understanding, keyframes

## Before uploading

- The repository is private, so the description links to no code. Add a link if it
  becomes public.
- The chapter times come from `build/chapters.txt`; they change if the slides do.
