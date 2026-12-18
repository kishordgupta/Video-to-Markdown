# Handoff: state of the project on 17 December 2026

This file carries the context of the chat where the project started (27-28 November
2026) and of the first Claude Code session that continued it (28 November to 17
December).

## What the user asked for, in order

1. A deterministic video converter that makes video cheap for an AI agent to watch;
   find prior studies, write a research plan, save the work in a private GitHub
   repository, prepare a report summary.
2. "How about software that converts video to a Markdown file?"
3. "Check whether anyone has done it."
4. "Can we build a tiny open-weight LLM that runs in the browser to convert a video to a
   Markdown file?"
5. "Try 110, some of the models are already downloaded."
6. Move the work to Claude Code.
7. In Claude Code: approved creating the private repository, then working on the GPU server, then
   downloading a pinned ffmpeg build to the GPU server, then downloading Tears of Steel as the
   first real test video.
8. Commit, merge into `main` and push (done for `feat/model-layer` and
   `feat/equal-change`, 29 November; each step approved separately).
9. "Try equal-change sampling next."
10. "Question harness" (chosen over adding test videos as the next step).
11. Commit, merge into `main` and push `feat/question-harness` (29 November, each step
    approved separately).
12. "Second model sweep": the same harness runs with `mistral-small3.2:24b` (chosen over
    adding test videos).
13. "Do both": a new video with its own questions and the 1 fps reference with
    `gemma4:31b` (30 November), then "Both" to downloading two archive.org videos, a
    screencast and a lecture.
14. Commit and push the 30 November results (done, 1 December).
15. "Questions that don't leak" (2 December): question sets screened so that models
    cannot answer them blind, then the sweep again on them; "Collect the q2 results
    when done" (3 December).
16. Commit, merge into `main` and push `feat/questions-q2` (3 December, each step
    approved separately).
17. "Do number 1" (3 December): a longer reply budget and a count of refused and
    unanswered replies, so that gemma4:31b's refusals and mistral's cut-off
    explanations stop counting as plain wrong answers (done 4 December, with
    gemma4:31b's own q2 sweep).
18. "Do that" (5 December): the next step on run-to-run noise of the model server
    (done 5 December).
19. "I need to create an app which will take a video or YouTube link as input and provide
    the .md file" (17 December): the web app below. The user approved installing yt-dlp
    on the GPU server and fetching one 19-second test video.
20. "Test a video with only automatic captions" (17 December, done).
21. "Make it an Electron.js app" (18 December): the desktop window below. The user chose
    to keep the conversion on the GPU server, and approved installing Node.js on the Mac with
    Homebrew and fetching Electron and its packager with npm.
22. "Make a YouTube video about how to use it, and how it saves tokens while processing
    videos" (18 December): the explainer below. The user chose text on screen without a
    voice, and approved fetching FuseSchool's "Pressure in liquids" (CC BY) again on
    the GPU server for the demo.
23. "Upload the video in YouTube" (18 December): uploaded as private to the user's own
    channel through Chrome (the built-in browser was signed in to another channel).
24. Then, on 18 December: the GitHub link and install steps in the video's description; a
    check of the repository for exposed keys (none); the GPU server's address and login,
    then every mention of it, removed from all files and the whole history; the repository
    made public under Apache-2.0 and renamed Video-to-Markdown.


## What exists

| Item | State |
| --- | --- |
| `docs/prior-work.md` | Survey of 33 papers plus tools and provider docs, with a gap table |
| `docs/research-plan.md` | Hypotheses, design, bundle format, evaluation, six phases |
| `docs/report-summary.md` | Two-page summary (also a Claude doc: https://claude.ai/artifact/RxC8yDpBZK7NMfMk3ktkf4) |
| `v2md.py` | Deterministic layer, now **0.4.0**: three selection rules (`--rule threshold`, the default; `--rule equal-change`; `--rule uniform`, the clock-based baseline), a time limit on moving stretches, selection reason per frame. Identical output across thread counts on the GPU server, `verify` matches |
| `tools/coverage.py` | Per-frame representation error of one or more bundles of the same video; a pixel-level proxy for how well the kept frames stand for the rest |
| `bench/` | Question harness, now **0.4.0** (`harness.py run`, `extend`, `report` and `compare`; replies that reach the budget without a letter are asked again at 1024 tokens, the report counts abstained, cut-off and unparsed replies and gives a guess-adjusted score, each run records how much of the model the server held in GPU memory, and `compare` counts what differs between a run and its unchanged reruns) and blind screen (`screen.py run` and `select`). First question sets for Tears of Steel (44), the synthetic clip (15), the Going Linux screencast (41) and the Unizor lecture (30), with 127 result files in `bench/results/`: four models on the film (gemma4:e4b, gemma3:12b, mistral-small3.2:24b, gemma4:31b) and three on the screencast and lecture, under three rules at 20, 60 and 150 frames, with no-frames controls, the synthetic clip, and 1 fps references (gemma4:e4b on all three videos, gemma4:31b on the film). Leak-screened q2 sets (`tos-q2` 67, `glsc-q2` 50, `unizor-q2` 34) with their pools, 12 screen files in `bench/screens/`, and 131 result files in `bench/results-q2/` (the same sweep on q2 with three models, and gemma4:31b's own sweep), with the 64-token check runs in `bench/results-q2/reply-budget/` and ten unchanged reruns in `bench/results-q2/rerun/` |
| `model_layer.py` | Model-written layer over a bundle, through Ollama, now **0.1.1** (prompt no longer leaks the index into descriptions). Run on the synthetic clip and on Tears of Steel with two models |
| `app.py`, `app.html` | Web app **0.2.0**: video file or YouTube link in, `video.md` and a ZIP out (see "The app"). 0.2.0 adds `/api/busy` and a shutdown that clears up after itself |
| `docs/video/` | Explainer video for YouTube (see "The explainer video"): `grid.py`, `capture.mjs`, `slides.html`, `render.js`, `assemble.py`, and the upload text in `youtube.md`; the video is generated under the git-ignored `docs/video/build/` |
| `desktop/` | Electron window **0.1.0** for the web app (`main.js`, `status.html`): starts `app.py` on the GPU server over SSH and shows its page; `npm run package` builds the macOS app (see "The desktop app") |
| `tools/make_synthetic_clip.sh` | Reproduces the 43-second synthetic test clip (five scenes, embedded subtitles) |
| GitHub repository | **Public** since 18 December: https://github.com/kishordgupta/Video-to-Markdown, Apache-2.0. The history was rewritten so that nothing names the GPU server, its address or login; GitHub kept serving the old commits by hash, so the old private repository (agent-video-converter) was deleted and the clean history pushed to a new one, named at the user's request. `main` holds thirty commits, the last being the YouTube upload notes |
| Uncommitted | When this was written: nothing; the YouTube upload notes were the last uncommitted work |
| Copy on the GPU server | `~/agent-video-converter` on the GPU server, mirrored by rsync from the Mac; venv at `.venv`; runs under `~/v2md-runs/` |
| Test video | Tears of Steel 720p (CC BY 3.0, Blender Foundation) at `~/v2md-runs/samples/tos/tears_of_steel_720p.mov` on the GPU server: 12:14, 1280x534, 24 fps, H.264 + MP3, no subtitle track, 372,178,639 bytes, SHA-256 `efa9062d9cdb7a338e40ad530dfdf234806743f29ae6a1a136b97ece4e588e8f` |
| Test video 2 | Going Linux Screencast #009, "Installing and Using TestDisk" (Larry Bushey, 2015, CC BY 4.0), archive.org item `glsc009`, at `~/v2md-runs/samples/glsc/glsc009.mp4` on the GPU server: 11:59, 1280x720, 25 fps, H.264 + AAC, 111,524,242 bytes, SHA-256 `0861cb03d9aca2e4eb2e4cb1b679219c79685ddce59277c42f65388a0f9e1523` |
| Test video 3 | Unizor "Math 4 Teens - Induction - Problem 01" (Zor Shekhtman, 2010, CC BY 3.0), archive.org item `Unizor_Math4Teens_Induction-Problem01`, at `~/v2md-runs/samples/unizor/zor_math_teen_induction_p01.mp4` on the GPU server: 10:22, 640x480, 29.97 fps, MPEG-4 part 2 + AAC, 243,367,936 bytes, SHA-256 `b63098e9ece13873ee4300c6d9426f289db377b033f3938a3b140a8eccea6546` |
| Local bundles | On the Mac, git-ignored: `bundle/syn-a/` (synthetic clip, v2md 0.1.0, qwen3.5:2b layer), `bundle/tos-a/` (Tears of Steel, 0.1.0, 42 frames), `bundle/tos2-a/` (Tears of Steel, 0.2.0 threshold rule, 59 frames, qwen3.5:2b layer with the fixed prompt) and `bundle/tos3-60/` (Tears of Steel, 0.3.0 equal-change rule, 60 frames, no model layer) |
| Runs on real video | **Three videos**: a film, a screencast and a lecture, each converted under all three rules at 20, 60 and 150 frames and at 1 fps, questioned with three local models (four on the film) |

## Machines

**Mac (local).** Python 3.9 system, Python 3.12 through `uv`. numpy and Pillow present.
No ffmpeg. Homebrew is at `/opt/homebrew`; Node.js 26.15.1 (npm 11.21.3) was installed
with it on 18 December, user-approved, for the desktop app. `desktop/node_modules`
(git-ignored) holds Electron 45.8.2 and `@electron/packager` 20.3.1; Electron's own
installer fetched its 121 MB binary and checked it against the checksums in the package.

**GPU server** (over the VPN, by SSH key; never type a password; its address and login are
kept out of the repository, in the git-ignored `.v2md-host` at the top of the checkout). Ubuntu 22.04, with NVIDIA GPUs, shared with other users. No sudo, no Docker socket, no conda. System Python 3.10.12;
`~/.local/bin/uv` with Python 3.11 and 3.12 available. Ollama 0.40.14 runs as a system service at localhost:11434.

**ffmpeg on the GPU server** (installed 28 November, user-approved): BtbN static build, GPL,
pinned to the dated release rather than the rolling "latest":

- Version: `n8.1.3-1004-g8524289d26-20261128` (ffmpeg and ffprobe)
- Source: https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-11-28-13-45/ffmpeg-n8.1.3-1004-g8524289d26-linux64-gpl-8.1.tar.xz
- Size 62,416,144 bytes; SHA-256 `5c97758c6de152d80615d47410c8d785f0a0e4f7b7bca8b994d71e471cd14666`,
  which matched the release's own `checksums.sha256`
- Unpacked under `~/.local/src/ffmpeg-btbn-autobuild-2026-11-28-13-45/`, linked from
  `~/.local/bin/ffmpeg` and `~/.local/bin/ffprobe`
- Non-interactive SSH commands do not have `~/.local/bin` on PATH: prefix them with
  `export PATH=$HOME/.local/bin:$PATH`
- Has `drawtext`, `concat`, `subtitles`, `libx264`, `mov_text`; DejaVu fonts are at
  `/usr/share/fonts/truetype/dejavu/`

**yt-dlp on the GPU server** (installed 17 December, user-approved): version 2026.12.12 from PyPI,
with yt-dlp-ejs 0.9.0 and deno 2.9.9 (the JavaScript runtime it needs for YouTube), as a
`uv tool` on Python 3.12 in its own environment; linked from `~/.local/bin/yt-dlp`.

Vision-capable Ollama models present: `qwen3.5:2b` (Q8_0, 3.1 GB loaded), `qwen3.5:4b`,
`qwen3.5:9b`, `qwen3.5:27b`, `gemma4:e4b` (8B, Q4_K_M, 9.5 GB loaded; also accepts
audio), `gemma4:31b`, `gemma3:4b`, `gemma3:12b`, `gemma3:27b`, `mistral-small3.1:24b`,
`mistral-small3.2:24b`, `qwen3-vl:8b` and `qwen3-vl:30b`. The `lfm2` models are text-only. The Hugging Face cache (29 GB)
holds text models and docling layout models only: no vision-language model, no Whisper.

Two things learned the hard way: both model families spend the whole output budget on
hidden reasoning unless the request sets `"think": false`; and the GPUs are so full
that Ollama splits even the 2B model between CPU and GPU, so answers take 1-3.5 s each.

## Findings so far

- Skipping redundant frames is well supported and not new on its own. The open gap is a
  converter that is deterministic, independent of the question, usable in front of any
  closed API model, and measured for accuracy per token.
- Video-to-Markdown tools already exist: vidwise, slidegeist, slidecap, analysis-video,
  Azure Content Understanding (used by MarkItDown for video), vidwit, vid2md. The package
  pages read for vidwise, slidegeist and slidecap mention no token budget, determinism
  guarantee or accuracy benchmark, and all three use Whisper. Only the package pages
  were read; the tools were not run.
- A small open-weight vision model in the browser is feasible with existing models
  (SmolVLM2-500M under Apache 2.0, FastVLM-0.5B, LFM2-VL-450M under Liquid's own licence,
  Whisper base at about 200 MB). Model output can differ across GPUs, so model-written
  text cannot carry the determinism guarantee.
- Question-harness pilot (three videos, four local models of 8B to 31B, 115 questions in
  the first sets and 151 in the leak-screened q2 sets): the threshold, equal-change and
  uniform rules are within noise of each other at equal tokens on every video and
  budget. On the q2 sets 4 of 78 rule comparisons for the three screened models fall
  below p = 0.05, about what chance gives, and none of 26 for gemma4:31b; the sign of
  the differences moves with the question set on the same bundles. On the still
  screencast the change-driven rules stop at 107 and 85 frames of a 150 budget and
  answer as well as uniform at 150 with the three screened models, on both question
  sets, and two or three questions fewer with gemma4:31b on q2 (within noise), so they
  save 29 to 43% of the tokens at little or no cost. The first sets let models answer 39 to 61% blind;
  the q2 sets, screened blind under four option rotations, bring the screened models'
  controls to 18 to 34% (one lucky 50%), and frames then add 24 to 56 points. A held-out
  model, gemma4:31b, still answers the q2 sets 36 to 56% blind: the screen is
  model-relative. H2 depends on video and questions: with gemma4:e4b on q2 the 1 fps
  reference is ahead of every 150-frame bundle on the film (54 against 47 of 67), met
  from 60 frames on the screencast, and on the lecture the reference itself falls below
  20 frames. gemma4:31b answers 42/44 of the first film set at 1 fps and 39 from
  uniform's 150 frames at 20% of the tokens, one question short of H2's 95%. More
  frames do not always help: mistral loses answers as frames are added, and on the
  lecture at 67,000 tokens explains before it answers.
- Refusals and cut-off replies are now counted apart from wrong answers (harness
  0.3.0). Asking the 118 replies that had been cut off again with 1024 tokens gained 52
  answers, most of them gemma4:31b's at 20 frames, and changed no verdict on the
  rules. 13 of the 118 longer replies part from the stored ones, 3 of them at the
  first token.
- The gaps are not server noise: ten unchanged reruns of five runs (three models)
  reproduce every first reply and every answer, 1,005 paired answers with none
  different. What the server does not reproduce is a reply asked again in another
  cache state, which can turn a near-tie; how many answers sit on one is not measured.

## Design position (proposed, not all confirmed by the user)

- Output is one Markdown file that works as an index, with links to keyframes. The agent
  reads the text and opens only the frames it needs. Proposed by the assistant; the user
  has not explicitly confirmed it over the text-only or model-described variants.
- Two layers in the file: a deterministic layer (frames, timeline, hashes) and a model
  layer (descriptions, transcript) stamped with model name and version. Implemented as
  such: `model_layer.py` writes `model.json` and splices one section between
  `<!-- model-layer:start -->` and `<!-- model-layer:end -->` into `video.md`, just
  before the frame list. The bundle hash and `verify` ignore it.
- Browser version or Python version first: asked, not answered. Work so far is Python on
  the server.

## Deterministic layer, v2md 0.1.0 on the synthetic clip (29 November)

The clip comes from `tools/make_synthetic_clip.sh`: 43 s, 1280x720, 30 fps, H.264 with
an embedded `mov_text` subtitle track, SHA-256 `797ec8e80a0418458573f4d4e1887a5a...`
(full value in `bundle/syn-a/manifest.json`). Scenes: a still title slide (10 s), a
slide that builds in three steps (9 s), continuous motion from `testsrc2` (8 s), a
terminal with a small ticking clock (8 s), two slides with a hard cut (4 s + 4 s).
The 43-second clip from the chat session was a different file whose generator was not
saved, so its 21-frame result is not comparable.

Default settings (4 analysed frames per second, limit 60, longest edge 640, Claude profile):

- 15 frames kept of 172 analysed. Title slide 1 frame; building slide 3 frames, one per
  step; `testsrc2` motion 8 frames, one per second (the cap); terminal 1 frame labelled
  "still"; the hard cut at 39 s started a new shot.
- Tokens: 299 per frame at 644x364; 4,485 for all 15 frames against 12,857 at one frame
  per second (35%); the Markdown text is about 828 tokens.
- Determinism: bundle hash identical across 1 and 4 decoder threads; `frames/` and
  `video.md` byte-identical between the two runs; `verify` matched. Convert took 5.1 s
  with one thread and 3.1 s with four.

Observations:

- The motion label is a mean over the whole grid. `testsrc2` has large static colour
  bars and small moving elements, so its stretches alternated between "minor change" and
  "motion" although a viewer would call all of it motion.
- The ticking clock (small text in a corner) stayed under the noise gate: one frame for
  the whole scene, labelled "still". Right for an index; it also means small localised
  changes are invisible to the selector.

## Tears of Steel: what 0.1.0 got wrong and what 0.2.0 changed (29 November)

With v2md 0.1.0 at the default limit of 60, the film gave 42 frames: the threshold
search raises the novelty threshold in 25% steps and stopped at the first value that
fitted, overshooting the budget. Worse, the selection was lopsided: fourteen frames
covered one minute of fast cutting (7:11 to 8:12) while single frames stood for 145 s
(1:10 to 3:35) and 158 s (4:18 to 6:56) of dialogue scenes. The research plan (stage 4)
had already called for a maximum time gap. So v2md 0.2.0 adds:

- `--max-gap-seconds` (default 30): a stretch in which the picture keeps moving is cut
  every 30 s; a stretch whose motion label is "still" is not, so a long still slide stays
  one frame. If the time limit alone makes more frames than the budget, it doubles.
- A bisection after the threshold search, down to the lowest threshold that still fits.
- A `reason` per frame in the manifest (`start`, `change` or `time`), a "Time limit" line
  in `video.md`, and a note from `verify` when the bundle's converter version differs.
  Bundles written by 0.1.0 where the limit bound will not verify under 0.2.0, because
  the selection differs.

Results on Tears of Steel (1 fps baseline at 644x280: 168,820 image tokens):

| Limit | 0.1.0 kept | 0.1.0 longest stretch | 0.2.0 kept | 0.2.0 longest stretch | 0.2.0 time-forced | 0.2.0 image tokens (% of 1 fps) | 0.2.0 text tokens |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | 19 | 245 s | 20 | 60 s (limit doubled itself) | 9 | 4,600 (2.7%) | ~890 |
| 60 | 42 | 158 s | 59 | 30 s | 12 | 13,570 (8.0%) | ~2,180 |
| 150 | 112 | 101 s | 150 | 30 s | 4 | 34,500 (20.4%) | ~5,240 |

- Determinism with 0.2.0 at limit 60: bundle hash, `frames/` and `video.md` identical
  across 1 and 4 decoder threads. The synthetic clip's `frames/` are byte-identical
  between 0.1.0 and 0.2.0; only its hash changed, because settings and version are part
  of it.
- Speed: a 4-thread convert of the 12-minute film takes 57-65 s (about 12x real time).
  The 1-thread 0.2.0 run took 150 s but ran concurrently with another decode, so it is
  not comparable with the 74 s of 0.1.0.
- 527 shots were detected. At limit 60 the motion labels were 56 "motion", 2 "minor
  change", 1 "still".

## Model layer on Tears of Steel (29 November)

The first prompt gave the model the frame label, its time and its stretch ("frame f0008,
taken at 00:51.2 ..."). Both models then reported that time as on-screen text: "The
screen displays 00:51.2 in green text" for a frame that does carry overlay digits, and
qwen3.5:2b's summary cited "07:42.7" and "f0024" as things seen in the video. The fix
(model_layer 0.1.1): the frame prompt carries no label, time or context at all, and the
summary prompt says its times are index positions, not on-screen text. Re-run on the
59-frame 0.2.0 bundle: 0 of 59 descriptions contain a time stamp or label.

| Run | Frames | Wall time | Output tokens | Notes |
| --- | --- | --- | --- | --- |
| qwen3.5:2b, old prompt | 42 | 100 s | 1,897 | time stamps leaked into 2 descriptions and the summary |
| gemma4:e4b, old prompt | 42 | 216 s | 1,483 | same leak; one frame took 28 s under contention; read a bookshelf sign as "DR. JANE", which I could not confirm at 644x280 |
| qwen3.5:2b, fixed prompt | 59 | 121 s | 2,383 | no leaks; summary ran to about eight sentences although asked for three to five |

Checked by eye on five frames: the content descriptions were accurate (an engine test
called "a rocket launch" is defensible; the credits card was read exactly). The model
layer adds about 3,000 tokens of text for 59 frames.

## Equal-change sampling against the threshold rule (29 November)

v2md 0.3.0 adds `--rule equal-change`, the candidate method of research plan stage 4: cap
each analysed frame's change at the cut threshold (20 brightness units per cell, so a hard
cut counts as one unit of novelty rather than minutes' worth of gradual motion), take the
cumulative sum, and start a stretch wherever it crosses k/K of the total. The 30 s time
limit applies as before (pieces in which nothing moved merge back into their neighbour),
and a bisection finds the largest K that fits the budget. The threshold rule stays the
default, so every 0.2.0 result stands: the synthetic clip's frames are byte-identical
between 0.2.0 and 0.3.0, and both rules give the same 15 frames on it.

`tools/coverage.py` gives a pixel-level way to compare bundles of the same video: for
every analysed frame, the gated difference (same grid, same gate as v2md) between it and
the frame that stands for it. Lower means the kept frames look more like the rest.

Tears of Steel, both rules at three budgets (image tokens are the same at equal frame
counts; frames per minute counts the 12 full minutes):

| Budget | Rule | Kept | Time-forced | Stretch median / p90 / max | Frames per minute | Coverage error mean / p90 |
| --- | --- | --- | --- | --- | --- | --- |
| 20 | threshold | 20 | 9 | 53 / 60 / 60 s | 0 to 5 | 47.3 / 71.1 |
| 20 | equal-change | 20 | 1 | 38 / 60 / 61 s | 1 to 2 | 49.0 / 79.5 |
| 60 | threshold | 59 | 12 | 7.8 / 30 / 30 s | 1 to 10 | 38.1 / 61.7 |
| 60 | equal-change | 60 | 0 | 10.2 / 22 / 33 s | 3 to 8 | 41.1 / 70.8 |
| 150 | threshold | 150 | 4 | 2.8 / 12 / 30 s | 2 to 23 | 25.7 / 47.6 |
| 150 | equal-change | 150 | 0 | 3.8 / 9 / 16 s | 7 to 18 | 30.3 / 62.1 |

What this says:

- Equal-change spreads frames far more evenly across the film and needs almost no
  time-forced frames: the change shares do the spreading. The threshold rule hugs the
  biggest changes, which is why ten of its 60 frames land in the first minute and ten in
  the ninth, and its frame count per minute swings from 1 to 10.
- The threshold rule has the lower pixel-level error at every budget, by 4 to 18%. Its
  frames sit where the picture changed most, so more of the surrounding frames look like
  them. Equal-change pays for even coverage with frames that represent their stretch
  less closely, and with one real miss: its first share runs 0:00 to 0:22 and its calmest
  frame, at 0:08.5, is the black opening, so the engine-test shots from 0:10 to 0:22
  have no frame at all. The threshold rule gave them four.
- The "unrepresented" share (frames differing from their representative by at least the
  base novelty, 0.5 per cell) is 92 to 97% for every bundle: a live-action film moves
  all the time, so that criterion is too fine for it. Only the mean and p90 are
  comparable.
- Both rules are deterministic: at budget 60 the equal-change bundle hash, `frames/` and
  `video.md` are identical across 1 and 4 decoder threads, and `verify` matches.
- Speed is the same; the 4-thread converts took 50 to 63 s for either rule.

Which rule helps a model answer questions is exactly hypothesis H1 and cannot be settled
by pixels. It needs the Phase 2 evaluation harness (questions at equal tokens). Until
then the threshold rule remains the default and both stay available.

## Question harness: the selection rules against a uniform baseline (29 November)

The third next step was to choose between the selection rules with questions rather than
pixels. This is the first run of the Phase 2 harness (research plan, section 8), scaled
to what one evening on the GPU server allows: one film, one small model, a hand-written question
set. It is a pilot, not a finding.

**What was built.**

- `bench/questions/tos.json`: 44 four-option questions about Tears of Steel, 31 about
  what is visible and 13 that depend on timing or order (`temporal: true`). Written by
  hand from contact sheets at one frame every 3 s (`ffmpeg fps=1/3`), so they do not
  favour any rule's frames; each records the seconds at which its answer is visible.
  Correct letters are spread 11/10/12/11 over A to D. `bench/questions/synthetic.json`:
  15 questions about the synthetic clip (10 visible, 5 temporal), from the generator
  script.
- `bench/harness.py run`: sends every kept frame of a bundle in time order, a line of
  frame times (the same information as the bundle's timeline), then one question per
  request at temperature 0, seed 0, and parses the letter. `--no-frames` asks the same
  questions with no picture, a control for what the model knows or guesses. Each result
  file records the model name and digest, the bundle hash and every reply. `report`
  prints accuracy with 95% Wilson intervals, temporal and non-temporal separately, and
  McNemar's exact test on pairs of runs at the same frame budget.
- `v2md.py` 0.4.0 adds `--rule uniform`: the middle frame of each of N equal time
  shares, no change analysis, no merging. It is the clock-based baseline at the same
  frame count, so the same image tokens. Threshold and equal-change output is unchanged
  (the 60-frame threshold bundle's frames are identical to the 0.2.0 one; its hash
  differs only through the `rule` setting that 0.3.0 added to the manifest).

**Model and cost.** `gemma4:e4b` (8B, Q4_K_M, digest `c6eb396dbd59`) through Ollama
0.40.14 on the GPU server, loaded 69% on CPU because the GPUs are full. It reuses the prompt cache
across questions, so a run costs one evaluation of all frames (about 94 tokens per
644x280 frame for this model, 14,100 tokens at 150 frames, 5 to 8 minutes on CPU) and
then 1 to 5 s per question. `qwen3.5:9b` does not reuse the cache on this server (every
question re-reads all frames, 33 s each at 15 frames), so it ran only on the synthetic
clip, scoring 14/15 against gemma4's 10/15. `qwen3-vl:8b` spends about 1,100 tokens per
frame at this size and was not used. All nine film runs took 55 minutes.

Cache reuse by model on this server, measured with three questions on the 15-frame
synthetic bundle (seconds for questions 1, 2, 3; prompt tokens): `gemma4:e4b` 41, 0.7,
0.8 (1,887); `gemma3:12b` 113, 1.5, 1.8 (4,348); `mistral-small3.2:24b` 99, 1.5, 1.6
(5,473); `qwen3.5:2b` 24, 15, 15; `qwen3.5:4b` 30, 20, 20; `qwen3.5:9b` 56, 34, 33 (all
about 3,620). The first question includes loading the model. `qwen3.5:2b` also answered
one of three questions with a sentence instead of a letter. A 734-frame request with PNG
frames (171 MB) was refused with HTTP 413; the 1 fps reference run therefore uses a
JPEG bundle (`--image-format jpg`, same frames, same size).

**Results**, gemma4:e4b, Tears of Steel, 44 questions. Image tokens are under the Claude
profile (230 per frame); the 1 fps reference is 168,820 tokens.

| Frames | Threshold | Equal-change | Uniform | Image tokens | Share of 1 fps |
| --- | --- | --- | --- | --- | --- |
| none (control) | 17/44 (39%) | same | same | 0 | 0 |
| 20 | 25 (57%) | 22 (50%) | 24 (55%) | 4,600 | 2.7% |
| 60 | 32 (73%), 59 frames | 29 (66%) | 30 (68%) | 13,800 | 8.2% |
| 150 | 35 (80%) | 36 (82%) | 31 (70%) | 34,500 | 20.4% |
| 734 (1 fps reference) | | | 34 (77%) | 168,820 | 100% |

Temporal questions (13 of the 44): control 6; at 20 frames 8, 6, 6; at 60 frames 8, 8,
9; at 150 frames 9, 8, 9 (threshold, equal-change, uniform); 1 fps 8. Non-temporal
(31): control 11; at 20 frames 17, 16, 18; at 60 frames 24, 21, 21; at 150 frames 26,
28, 22; 1 fps 26.

The 1 fps reference is `--rule uniform --max-frames 734` on the same 644x280 frames,
saved as JPEG because 734 PNGs exceed Ollama's request limit. For gemma4 it is a
69,138-token prompt: 48 minutes for the first question on this CPU-bound server, then 10
to 25 s per question because every request re-sends 734 images, 57 minutes in all.

A 95% interval at n = 44 is about 14 points wide each way. McNemar's test finds no pair
of rules at the same budget significant (p from 0.18 to 1.0); every framed run beats the
control at 60 and 150 frames (p at most 0.01), and at 20 frames only the threshold run
comes close (p = 0.06). Against the 1 fps reference, the 20-frame runs are behind (p
0.01 to 0.05) and nothing from 60 frames up differs from it (p at least 0.30). Full
tables: `bench/harness.py report bench/results/*.json`; per-question grid with
`--matrix`.

**What the per-question record shows** (`bench/results/tos-*-gemma4e4b.json`):

- The control's 39% is well above the 25% of chance: the model knows something about
  this well-known open film, or some distractors are weak. Four questions were wrong
  under every condition: the drink carton (tos07), two ordering questions (tos32, tos34)
  and a before/after question (tos36).
- The equal-change rule's first-share miss predicted last time is real. "What is the
  first thing shown after the opening" (tos30, the engines firing) is wrong under
  equal-change at 20 and 60 frames, where the black fade stands for the opening, and
  right under the threshold rule at every budget; at 150 frames equal-change has a frame
  there and gets it.
- At 150 frames the change-driven rules lead uniform (35 and 36 against 31). Uniform
  misses the organ, the dish antenna, the walking robot, the red car and the embrace:
  short shots that fall between its 4.9 s ticks, where the threshold and equal-change
  rules each keep a frame.
- Questions that need one short moment (the magenta street text tos10, the ERROR panel
  tos37, the red car tos22) were answered only at 150 frames, under any rule.
- Synthetic clip, gemma4: threshold 10/15, equal-change 10/15, uniform 11/15; control
  4/15 (chance). The three bundles share most frames; the misses are slide text and
  durations. qwen3.5:9b: 14/15, missing only the title slide's duration.

**Second model: gemma3:12b** (Q4_K_M, digest `f4031aab637d`, about 290 tokens per
frame, 43,500 at 150 frames; its first question at 150 frames takes about 20 minutes,
which is why the harness's request timeout is now an hour). Same bundles, same
questions:

| Frames | Threshold | Equal-change | Uniform |
| --- | --- | --- | --- |
| none (control) | 19/44 (43%) | same | same |
| 20 | 24 (55%) | 27 (61%) | 25 (57%) |
| 60 | 30 (68%), 59 frames | 29 (66%) | 31 (70%) |
| 150 | 32 (73%) | 37 (84%) | 40 (91%) |

Temporal: control 4; at 20 frames 5, 7, 6; at 60 frames 9, 6, 8; at 150 frames 8, 9,
11. At 20 and 60 frames the rules are again within noise. At 150 frames the order is
the reverse of gemma4's: uniform leads threshold by nine questions to one (p = 0.02),
equal-change sits between (7 to 2 against threshold, p = 0.18; 2 to 5 against uniform,
p = 0.45). The threshold run's extra misses are spread over content and order questions
(the ERROR panel, the sitting man after the credits, the credits' director, the
holograms, the eye colour, the carton order): nothing in the per-question grid singles
out a scene. Synthetic clip: threshold 10/15, equal-change 10/15, uniform 12/15,
control 7/15.

**Third model: mistral-small3.2:24b** (Q4_K_M, digest `5a408ab55df5`, run 30 November).
It spends about 253 tokens per 644x280 frame, 38,600 at 150 frames, and was loaded at a
65,536-token context, 26 GB, 47% on CPU. The first question of a run costs the prefill
(50 s at 20 frames, 190 to 200 s at 60, about 14 minutes at 150) and later questions
1.6, 3.5 and 9.5 s, since every request re-sends the images; the 14 runs took 90
minutes. Same bundles, same questions:

| Frames | Threshold | Equal-change | Uniform |
| --- | --- | --- | --- |
| none (control) | 24/44 (55%) | same | same |
| 20 | 26 (59%) | 26 (59%) | 27 (61%) |
| 60 | 28 (64%), 59 frames | 29 (66%) | 25 (57%) |
| 150 | 32 (73%) | 30 (68%) | 32 (73%) |

Temporal: control 8; at 20 frames 5, 5, 4; at 60 frames 6, 4, 2; at 150 frames 8, 5, 8.
Non-temporal: control 16; at 20 frames 21, 21, 23; at 60 frames 22, 25, 23; at 150
frames 24, 25, 24. Three things differ from the smaller models. The control is 55%, the
highest of the three, and it answers 8 of the 13 temporal questions blind: the 24B model
knows this film. No framed run beats that control significantly (the closest are
uniform at 150 frames, 11 questions gained to 3 lost, p = 0.06, and threshold at 150, 12
to 4, p = 0.08); the net gain of 1 to 8 questions is all on the non-temporal side. And
at 20 and 60 frames the frames make the temporal answers worse than memory: 2 to 6
right against the control's 8. Given a few frames and their times, the model reasons
about order from the pictures and gets it wrong where it had known the story (the first
scene tos30, the holograms after the first conversation tos31, the credits' length
tos35, the bridge walk before or after the hall tos36, the brain-newspaper-organ order
tos39); at 150 frames it is back to 8, with a different set of misses. The rules are
within noise at every budget (p at least 0.29): at 150 frames threshold and uniform tie
at 32 and equal-change has 30; at 60 frames uniform's 25 is below the 20-frame runs,
with 2 of 13 temporal questions right. The equal-change first-share miss (tos30) shows
at all three budgets here, where the threshold rule has the question at all three and
uniform only at 150. Wrong under every condition: the carton (tos07) and the implant's
glow colour (tos27); wrong under all but one: the second readout value (tos33), what is
shown last (tos34) and when the young man first appears alone (tos38). The magenta
street text (tos10) is read only at 150 frames, as with gemma4. Synthetic clip: 12/15
under every rule, control 5/15; all three miss the test-pattern-or-terminal order
(syn11) and the title slide's duration (syn13), the change-driven bundles also miss the
slide at 14 s (syn12) and uniform misses what follows the terminal (syn14).

**Reading.** Three models, one film, 44 questions. What holds for all three: at 20 and
60 frames the threshold, equal-change and uniform rules are within noise of each other;
each model's best score is at 150 frames, 20% of the 1 fps tokens; the threshold rule
answers the first-scene question (tos30) at every budget, and the equal-change rule
misses it at 20 and 60 frames (with mistral at 150 too). What does not hold: the ranking
of the rules at 150 frames. With gemma4 the two change-driven rules lead uniform (35 and
36 to 31, p 0.18 to 0.29); with gemma3 uniform leads threshold (40 to 32, p = 0.02) and
equal-change is between; with mistral threshold and uniform tie at 32 and equal-change
is last at 30, all within noise. One model each way and one tie: H1 is neither confirmed
nor refuted, and the answer may differ by model. A guess worth testing is that the
threshold rule's crowding of busy minutes (ten frames in one minute at 60 frames, more
at 150) gives a model many near-duplicates to tell apart, where uniform's regular
spacing and regular time list are easier to follow. Nor does the gain from frames hold
across models: the two 8B-to-12B models beat their controls from 60 frames up, but the
24B mistral answers 55% blind and no framed run beats that significantly, so on a film
the model knows, the harness measures memory as much as frames. The threshold rule stays
the default only because no rule wins on two models; the equal-change rule's
first-share miss (tos30) is its one consistent defect, and with mistral it is also last
at 150 frames. Deciding needs more questions, a video the models do not know, and at
least one strong model.

H2 (keep 95% of the 1 fps accuracy at 25% of its tokens or fewer) holds on this film
and model: the 150-frame bundles answer 35 and 36 questions against the reference's 34
at 20.4% of its tokens, and the 59-frame threshold bundle answers 32 (94% of 34) at
8.2%. Two cautions. The reference is weaker than it looks: an 8B model reading 734
frames in a 69,000-token prompt misses things it gets from 150 frames (the "40 YEARS
LATER" caption, the candles, the caption-before-title order), so part of the gap is the
model's capacity, not the converter's merit, and a stronger model may gain more from 1
fps. And the reference was asked once, from JPEG frames, on 44 questions. There is no
1 fps reference for the other two models: at 290 and 250 tokens per frame, 734 frames
need about 215,000 and 185,000 tokens, beyond their contexts. `gemma4:31b` is the one
larger model on the GPU server that could take the 69,000-token prompt, if it spends the same 94
tokens per frame as `gemma4:e4b`; it has not been run.

## Two new videos and the gemma4:31b runs (30 November)

The user chose both remaining next steps: a video the models do not know, with its own
questions, and the 1 fps reference with a stronger model. Everything below is collected;
four lecture runs had to be rerun with larger contexts (see "The new videos' runs").

**Two videos from archive.org**, both Creative Commons, one of each missing workload,
downloaded on the GPU server with the user's approval; sizes and MD5 sums match the archive's
listing (details in "What exists"):

- Screencast `glsc009.mp4` (CC BY 4.0, 2015, 11:59, 1280x720): slides, then an Ubuntu
  MATE desktop where TestDisk is installed from the Software Center, a partition is
  deleted in GParted and recovered with TestDisk in a terminal.
- Lecture `zor_math_teen_induction_p01.mp4` (CC BY 3.0, 2010, 10:22, 640x480): one
  instructor at a whiteboard proving 1+3+5+...+(2n-1) = n² by induction.

**Question sets**, written as before by hand from contact sheets at one frame every 3 s
(`~/v2md-runs/sheets/{glsc,unizor}/`, 3x3 tiles): `bench/questions/glsc.json`, 41
questions (27 visible, 14 temporal; letters 11/10/10/10), and
`bench/questions/unizor.json`, 30 questions (18 visible, 12 temporal; letters 7/8/7/8).
Neither video should be known to the models, so the no-frames controls should sit near
25%, where Tears of Steel's were 39 to 55%.

**Bundles**: `~/v2md-runs/{glsc,unizor}-{thr,eq,uni}-{20,60,150}` plus `-uni-1fps`
(uniform, JPEG, one frame per second: 718 and 622 frames). The lecture fills every budget
(149 frames under both change-driven rules at 150, 59 under threshold at 60, as on the
film). The screencast does not: at the 150 budget the threshold rule keeps 107 frames and
equal-change 85, because slides and dialogs stay still for long spans and only moving
stretches are cut by the time limit. The comparison at that tier therefore also uses
uniform bundles at the same counts, `glsc-uni-107` and `glsc-uni-85`
(`~/v2md-runs/match-uni.sh` builds them), beside `glsc-uni-150` for what uniform does
with the full budget. On this kind of video the change-driven rules spend fewer tokens
than the budget allows, which is a result in itself.

**gemma4:31b on Tears of Steel** (31.3B, Q4_K_M, digest `6316f0629137`, 262k context;
`~/v2md-runs/sweep-gemma4-31b.sh`, log `sweep-gemma4-31b.log`, 15 result files
`bench/results/*-gemma4-31b.json`). Loaded at 23 GB with 80% on GPU, it spends the same
94 tokens per frame as `gemma4:e4b` (14,100 at 150 frames, 69,142 at 734) and is the
first model on the GPU server to take the 734-frame 1 fps bundle. Cost: the first question of a
run takes 40 s at 20 frames, 125 s at 60, 7 minutes at 150 and 81 minutes at 734; later
questions 3, 4, 7 and 22 s; the 15 runs took 2 h 40 min.

| Frames | Threshold | Equal-change | Uniform |
| --- | --- | --- | --- |
| none (control) | 27/44 (61%) | same | same |
| 20 | 28 (64%), 2 abstained | 28 (64%), 2 abstained | 29 (66%), 2 abstained |
| 60 | 36 (82%), 59 frames, 1 abstained | 35 (80%) | 35 (80%), 1 abstained |
| 150 | 38 (86%) | 36 (82%) | 39 (89%), 1 abstained |
| 734 (1 fps reference) | | | 42 (95%) |

Scored by harness 0.3.0 after the cut-off replies were asked again at 1024 tokens (4
December; see "Reply budget and abstentions"). At the original 16-token budget the
scores were 23, 27, 26 at 20 frames, 34, 35, 35 at 60, 37, 36, 39 at 150 and 41 at 1
fps. Version 0.1.0 had also scored uniform 150 as 40: it read the refusal "None of the
provided options (A, B, C, or D) appear" on tos03 as answer A, which happened to be
right.

Temporal: control 6; at 20 frames 6, 7, 6; at 60 frames 9, 8, 9; at 150 frames 8, 7,
11; 1 fps 11. Non-temporal: control 21; at 20 frames 22, 21, 23; at 60 frames 27, 27,
26; at 150 frames 30, 29, 28; 1 fps 31. Synthetic clip: 13, 13, 14 of 15, control 6.
What is new with this model:

- It declines or explains instead of guessing. With 16 tokens 5 to 8 replies per run at
  20 frames were cut off after "The provided frames do not show...", and counted wrong.
  Asked again with 1024 tokens, most go on to reason from what the frames show to a
  letter; 2 per run at 20 frames and at most 1 from 60 frames up remain refusals. The
  20-frame scores rise by 1 to 5 questions; the three smaller models always pick a
  letter.
- Its control is 61%, the highest of the four models, and no 20-frame run beats it
  (p 0.77 to 1.0): for a model that knows the film, 20 frames add nothing.
- From 60 frames up the frames pay: 35 to 36 at 60 frames (p 0.05 to 0.10 against the
  control), 36 to 39 at 150 (uniform 150 gains 13 questions and loses 1, p < 0.01).
- The 1 fps reference is at last a reference: 42 of 44, missing only the second
  readout value (tos33) and the time of the first solo bridge shot (tos38). The red car
  (tos22) is answered only here, at one frame per second; the ERROR panel (tos37) only
  from 150 frames up, and not by equal-change.
- H2 against this reference: 95% of 42 is 39.9. Uniform at 150 frames (20.4% of the
  tokens) answers 39 and misses it by one question; threshold (38) and equal-change
  (36) at the same budget miss by two and four, and nothing at 60 frames comes close
  (35 to 36). The gap is within noise for uniform and threshold (1 question to 4, p =
  0.38; 1 to 5, p = 0.22) and not for equal-change (0 to 6, p = 0.03). At the 16-token
  budget uniform 150 had met H2 against a reference of 41; with every reply allowed to
  finish, no 150-frame bundle does on this model.
- Ranking at 150 frames: uniform 39, threshold 38, equal-change 36. Across the four
  models the change-driven rules lead uniform at 150 frames only with `gemma4:e4b` (35
  and 36 to 31); with `gemma3:12b` (32, 37 to 40), `mistral-small3.2:24b` (32, 30 to 32)
  and `gemma4:31b` (38, 36 to 39) uniform is level or ahead.

**The new videos' runs** (`~/v2md-runs/sweep-new.sh`, log `sweep-new.log`, marker
`SWEEP6 DONE`; the reruns in `rerun-new.sh`, log `rerun-new.log`, marker `SWEEP7
DONE`): both videos with `gemma4:e4b`, then `mistral-small3.2:24b`, then `gemma3:12b`,
each unloaded before the next; per video the control, the three rules at 20, 60 and 150
frames, for the screencast the matched uniform bundles, and last the 1 fps references
with `gemma4:e4b`. The 64 runs that completed took 7.1 hours. Four hit the context limit
and were rerun with larger contexts: the videos' frames are bigger than the film's
(644x364 for the screencast, 644x504 for the lecture, against 644x280; 299 and 414
Claude-profile tokens a frame against 230), and the lecture's frames cost `gemma4:e4b`
158 tokens each, `gemma3:12b` 283 and mistral 445 (film: 94, 290, 253), so mistral's
three 150-frame lecture runs needed a 98,304-token context and the lecture's 622-frame
1 fps run with `gemma4:e4b` needed 131,072. The three mistral runs then took 34 to 38
minutes each (the model half on CPU at that context); the lecture reference then took 73
minutes, 66 of them for its first question at a 98,947-token prompt. The 1 fps screencast run is an 86,000-token
prompt for `gemma4:e4b`: 54 minutes for its first question, 61 for the run.

**Screencast** (`glsc`, 41 questions, 27 visible and 14 temporal). Scores are
threshold, equal-change, uniform; the top tier is compared at equal frame counts, since
the change-driven rules stop at 107 and 85 frames of the 150 budget:

| Frames | gemma4:e4b | gemma3:12b | mistral-small3.2:24b |
| --- | --- | --- | --- |
| none (control) | 17 (41%) | 21 (51%) | 18 (44%) |
| 20 (equal-change 19) | 28, 23, 25 | 27, 27, 26 | 36, 31, 30 |
| 60 (equal-change 59) | 28, 30, 31 | 31, 30, 33 | 34, 36, 34 |
| threshold 107 against uniform 107 | 30 and 31 | 30 and 31 | 29 and 30 |
| equal-change 85 against uniform 85 | 30 and 31 | 30 and 30 | 33 and 34 |
| uniform 150 | 30 | 30 | 29 |
| 718 (1 fps reference, JPEG) | 33 (80%) | | |

Temporal, of 14: `gemma4:e4b` control 7; 20 frames 9, 6, 6; 60 frames 7, 8, 8; top tier
8, 8 and uniform 8, 8; uniform 150 7; 1 fps 9. `gemma3:12b` control 6; 5, 7, 4; 5, 4, 7;
5, 5 and 5, 4; 6. mistral control 6; 12, 10, 8; 9, 9, 11; 6, 9 and 5, 9; 6.

What the screencast shows:

- No pair of rules differs beyond noise at any budget (every p at least 0.12). At the
  top tier the matched pairs are ties: threshold 107 against uniform 107 differs on 3 to
  7 questions split evenly, equal-change 85 against uniform 85 on 1 to 9.
- The change-driven rules spend fewer tokens for the same answers. Slides and dialogs
  sit still, so threshold stops at 107 frames (32,000 Claude-profile tokens) and
  equal-change at 85 (25,400), where uniform fills 150 (44,900). Uniform at 150 answers
  30, 30 and 29 (`gemma4:e4b`, `gemma3`, mistral); threshold at 107 answers 30, 30, 29
  and equal-change at 85 answers 30, 30, 33. That is the converter's thesis in its
  smallest form: on still video it stops spending when nothing changes, at no cost in
  answers.
- mistral again does worse with more frames: 36 of 41 from the 20 threshold frames (12
  of 14 temporal), 29 from 107 (6 temporal), 8 questions lost to 1 gained, p = 0.04. The
  20 threshold frames land on the title slides and on each distinct screen, which is
  what the questions ask about.
- The 1 fps reference (`gemma4:e4b`, 718 JPEG frames) answers 33, against 28 to 31 from
  20 to 150 frames: 2 to 5 more, not significant against any tier (p 0.12 to 0.62). 95%
  of 33 is 31.4, so no tier meets H2 for this model, by one question.
- The controls are 41 to 51%, not the 25% hoped for: 9 of the 41 questions are answered
  blind by all three models, and they are TestDisk facts (its author's name and site,
  its log-file prompt, how it lists a drive), the CC licence, and order questions whose
  answer follows from the task (install before delete, the media list before the
  partition-table type). The question writer leaked world knowledge; the next set
  should ask for incidental detail (colours, positions, names on screen), not what the
  software always does.
- gl30, at what time the partition is deleted, is right in 3 of 34 framed runs: the
  models read the frame-time list no better here than on the film.

**Lecture** (`unizor`, 30 questions, 18 visible and 12 temporal; threshold keeps 59 and
149 frames at the 60 and 150 budgets, equal-change 149 at 150):

| Frames | gemma4:e4b | gemma3:12b | mistral-small3.2:24b |
| --- | --- | --- | --- |
| none (control) | 13 (43%), 2 abstained | 16 (53%) | 17 (57%) |
| 20 | 22, 20, 22 | 26, 23, 23 | 26, 27, 26 |
| 60 | 23, 23, 22 | 25, 24, 25 | 27, 25, 26 |
| 150 | 25, 25, 21 | 23, 24, 25 | 25, 25, 25 |
| 622 (1 fps reference, JPEG) | 25 (83%) | | |

Temporal, of 12: `gemma4:e4b` control 8; 8, 7, 8; 8, 8, 7; 9, 9, 8; 1 fps 9. `gemma3:12b`
control 6; 9, 9, 9; 9, 8, 9; 8, 8, 9. mistral control 6; 8, 9, 8; 9, 8, 9; 8, 8, 8.

What the lecture shows:

- Every framed run beats its control (p from below 0.01 to 0.09), and from 20 frames up
  the score is flat: one instructor at one whiteboard whose state changes slowly, so 20
  frames already hold what the questions ask. No pair of rules differs beyond noise (p
  at least 0.12; the change-driven rules lead uniform at 150 frames with `gemma4:e4b`,
  25 and 25 to 21, 4 questions to 0 each, p = 0.12; with mistral all three rules answer
  the same 25 at 150 frames).
- The 1 fps reference (`gemma4:e4b`, 622 JPEG frames, 99,000 tokens for this model)
  answers 25, the same as the two change-driven rules at 150 frames (1 and 2 questions
  discordant each way) and 4 more than uniform at 150 (p = 0.22). 95% of 25 is 23.8: on
  the lecture the change-driven rules meet H2 at 24% of the reference's tokens and
  uniform does not, and nothing meets it at 60 frames (23) by one question. The
  reference's five misses include two that every bundle misses (uz21, uz22) and, oddly,
  how many people appear (uz15).
- Two temporal questions defeat every bundle: what the instructor does right after the
  first equalities (he erases, uz21, wrong in every framed run) and how many times he
  erases (uz22, right in 2 of 24 and not at 1 fps). Counting events is beyond sampled
  frames at these budgets.
- The controls are 43 to 57% here too: 7 of 30 questions are answered blind by all three
  models from the options alone (a title containing "INDUCTION PROBLEM 1", one person,
  "ASSUME" before "PROVE").
- A frame budget is not a token budget across videos of different shape: the lecture's
  150-frame bundles are 62,100 Claude-profile tokens, the film's 34,500.

**Reading across three videos and four models.** The selection rules do not separate.
No pair of threshold, equal-change and uniform differs significantly at equal tokens on
any video or budget, with one exception (gemma3:12b on the film at 150 frames, uniform
ahead of threshold, p = 0.02), and the sign of the difference changes with the model and
the video: H1 is not supported by this harness at these sizes. What does hold: on still
video the change-driven rules stop short of the budget and answer as well as uniform at
the full budget, 29 to 43% fewer tokens on the screencast; more frames are not always
better, since mistral loses answers from 20 to 107 frames on the screencast and from
its control to 60 frames on the film's temporal questions, and every model is flat from
20 frames up on the lecture; H2 comes out both ways: with the strongest model,
gemma4:31b, no 150-frame bundle meets it on the film once every reply may finish
(uniform 39, threshold 38, equal-change 36 against the 1 fps reference's 42; 95% is
39.9; at the 16-token budget uniform's 39 had met a reference of 41); on the lecture
`gemma4:e4b` meets it only with the change-driven rules (25, the reference's own score,
against uniform's 21); on the screencast no tier meets it, by one question; all within
noise except equal-change on the film (p = 0.03); the controls stay
far above chance on every video (39 to 61%) because the models know the film and the
question writer let world knowledge into the other sets; and temporal questions stay
the weak side under every rule and budget, with counting and clock-reading questions
rarely answered. The threshold rule stays the default: it never loses significantly, it
spends the fewest tokens on still video, and it keeps the first-scene question that
equal-change misses.

**Collecting the results**: the files are in `bench/results/` as
`{glsc,unizor}-{condition}-{model}.json`; `bench/harness.py report
bench/results/glsc-*.json` (or `unizor-*`) prints a video's table. The report pairs runs
by frame budget, so for the screencast's top tier use `--all-pairs` and read the
`threshold 107 | uniform 107` and `equal-change 85 | uniform 85` rows.

## Leak-screened question sets, q2 (2 December)

The user chose the first next step: questions a model cannot answer without the video.
The first sets let models answer 39 to 61% blind, so the frames' contribution was
measured against a high floor.

**Method.** `bench/screen.py` asks every question blind four times, with the options
rotated so each option is shown once under each letter, and records which option the
model picks. A model that guesses picks the right option about once in four; one that
knows the answer, or can tell it from the options, picks it three or four times. A
question is dropped when, for at least two of the three screening models
(`gemma4:e4b`, `gemma3:12b`, `mistral-small3.2:24b`), the right option was picked in at
least three of four rotations; for a guessing model the chance of that is under 1%. The
rule was fixed before the screen was run. The kept questions are written with their
options rotated so the right letters run A, B, C, D in turn. Screening is
deterministic: the old questions, screened twice, gave identical picks on all 345
model-question pairs.

**Pools and selection.** Each pool is the first set (ids and wording unchanged) plus
new questions written on 2 December from the same 3-second contact sheets, aimed at
incidental detail: colours, positions, on-screen text, small events. Doubtful details
were checked against the 1 fps frames, which removed two wrong screencast questions
before screening (the terminal does not move after it opens).

| Video | Pool | Kept | Old kept | New kept | Temporal kept |
| --- | --- | --- | --- | --- | --- |
| Film (`tos-q2`) | 97 | 67 | 27 of 44 | 40 of 53 | 17 |
| Screencast (`glsc-q2`) | 78 | 50 | 25 of 41 | 25 of 37 | 13 |
| Lecture (`unizor-q2`) | 53 | 34 | 22 of 30 | 12 of 23 | 11 |

Writing for incidental detail was not enough on its own: the screen dropped 13 of 53
new film questions, 12 of 37 screencast and 11 of 23 lecture ones, against 17 of 44,
16 of 41 and 8 of 30 old ones. On the lecture the new questions leaked more than the
old: a whiteboard proof leaves few details a model cannot reason out. The old
controls confirm the split: on the questions later dropped, the old no-frames runs had
been right 56 to 100% of the time; on the kept ones, 15 to 50%.

**Held-out check, and its limit.** `gemma4:31b` took no part in the screen. On the
kept questions it picks the right option in three or four rotations for 30 of 67 film,
20 of 50 screencast and 18 of 34 lecture questions (on the dropped ones, 27 of 30, 23
of 28 and 15 of 19), and its plain no-frames control on the q2 sets is 49% on the film,
36% on the screencast and 56% on the lecture, against 61% on the old film set. The
screen removes what the screening models know or can infer, and a stronger model knows
or infers more: on the lecture, much of the answer follows from the mathematics. The q2
sets are near chance for the three models that screened them (their kept questions
average 3.2 to 3.7 right of 12 rotations, against 3.0 for guessing) and fit for
comparing selection rules on those models, but they are not leak-free in general. Any
other model, an API model above all, needs its own screen or at least its own control.
Those three models' controls on q2 are also biased low by construction, since the
questions were chosen for their wrong answers; the paired comparisons between rules are
not affected. gemma4:31b's own sweep on the q2 sets is under "Reply budget and
abstentions" below.

**The q2 sweep** (`~/v2md-runs/sweep-q2.sh`, log `sweep-q2.log`, marker `SWEEPQ2
DONE`): the same bundles and harness settings as the first sweep, run on the q2 sets
with `gemma4:e4b`, then `mistral-small3.2:24b`, then `gemma3:12b`; per video the
control, the three rules at 20, 60 and 150 frames, the screencast's matched uniform 85
and 107, and last the three 1 fps references with `gemma4:e4b`. 99 runs in 15.1 hours
(2-3 December), none failed; mistral's 150-frame lecture runs had a 98,304-token context
from the start. The files are in `bench/results-q2/`, named
`{tos,glsc,unizor}-q2-{condition}-{model}.json`.

Every control answer equals the screen's pick under the same option order, on all 604
model-question pairs (the three screening models and `gemma4:31b`): a control is one
draw from the screen, and the screen is repeatable through the harness.

Scores are threshold, equal-change, uniform, as before.

**Film** (`tos-q2`, 67 questions, 50 visible and 17 temporal; threshold keeps 59 frames
at the 60 budget):

| Frames | gemma4:e4b | gemma3:12b | mistral-small3.2:24b |
| --- | --- | --- | --- |
| none (control) | 18 (27%), 4 abstained | 16 (24%) | 22 (33%) |
| 20 | 34, 31, 34 | 28, 30, 36 | 30, 32, 35 |
| 60 | 37, 45, 43 | 34, 42, 46 | 38, 38, 44 |
| 150 | 43, 47, 40 | 41, 53, 44 | 39, 42, 42 |
| 734 (1 fps reference, JPEG) | 54 (81%) | | |

Temporal, of 17: `gemma4:e4b` control 6; 20 frames 10, 10, 7; 60 frames 7, 11, 10; 150
frames 10, 12, 9; 1 fps 11. `gemma3:12b` control 5; 5, 7, 7; 9, 8, 9; 8, 11, 6. mistral
control 5; 6, 6, 5; 9, 5, 9; 6, 8, 8.

**Screencast** (`glsc-q2`, 50 questions, 37 visible and 13 temporal; equal-change keeps
19 and 59 frames at the 20 and 60 budgets):

| Frames | gemma4:e4b | gemma3:12b | mistral-small3.2:24b |
| --- | --- | --- | --- |
| none (control) | 17 (34%) | 15 (30%) | 13 (26%) |
| 20 | 29, 30, 26 | 22, 29, 27 | 37, 34, 34 |
| 60 | 35, 34, 32 | 33, 34, 31 | 35, 41, 39 |
| threshold 107 against uniform 107 | 34 and 31 | 30 and 34 | 36 and 38 |
| equal-change 85 against uniform 85 | 33 and 32 | 31 and 31 | 38 and 38 |
| uniform 150 | 34 | 28 | 32 |
| 718 (1 fps reference, JPEG) | 32 (64%) | | |

Temporal, of 13: `gemma4:e4b` control 3; 20 frames 7, 6, 3; 60 frames 8, 6, 5; top
tier 6 and 5, 5 and 5; uniform 150 6; 1 fps 5. `gemma3:12b` control 4; 4, 5, 4; 5, 5,
4; 2 and 3, 3 and 3; 2. mistral control 1; 9, 5, 6; 7, 8, 7; 5 and 6, 6 and 6; 4.

**Lecture** (`unizor-q2`, 34 questions, 23 visible and 11 temporal; threshold keeps 59
frames at 60, threshold and equal-change 149 at 150):

| Frames | gemma4:e4b | gemma3:12b | mistral-small3.2:24b |
| --- | --- | --- | --- |
| none (control) | 6 (18%), 1 abstained | 8 (24%) | 17 (50%) |
| 20 | 25, 25, 24 | 25, 27, 24 | 24, 25, 22 |
| 60 | 24, 26, 26 | 26, 25, 23 | 23, 21, 24 |
| 150 | 25, 24, 25 | 27, 27, 27 | 20, 20, 20 (16-token budget: 18, 18, 16) |
| 622 (1 fps reference, JPEG) | 22 (65%) | | |

Temporal, of 11: `gemma4:e4b` control 2; 20 frames 5, 4, 4; 60 frames 5, 6, 5; 150
frames 5, 5, 6; 1 fps 5. `gemma3:12b` control 2; 5, 5, 4; 4, 4, 2; 6, 5, 6. mistral
control 5; 5, 5, 4; 4, 3, 4; 2, 2, 3.

What the q2 sets show:

- **The controls are near chance and the frames carry the score.** The screened
  models' controls are 18 to 34% (chance 25%), with one exception: mistral on the
  lecture, 17 of 34, which is the luck of the one option order the set uses (12.5 of 34
  averaged over the four rotations). A framed run now beats its control by 24 to 56
  points on average per model and video (15 for mistral on the lecture, with its lucky
  control and its 150-frame losses), against 10 to 35 on the first sets; on the
  lecture `gemma4:e4b` goes from 32 to 56 points and `gemma3:12b` from 27 to 52.
  Framed scores fell too (mean 56 to 75% per model and video, against 64 to 86%):
  incidental detail is harder to catch than the gist.
- **The rules still do not separate.** Of the 78 rule-against-rule comparisons at equal
  tokens (27 on the film, 24 on the screencast with its matched top tier, 27 on the
  lecture), 4 fall below p = 0.05, about the 3.9 that chance gives: `gemma3:12b` on the
  film at 150 frames, equal-change ahead of threshold (16 questions to 4, p = 0.01) and
  of uniform (11 to 2, p = 0.02); `gemma3:12b` on the film at 60 frames, uniform ahead
  of threshold 59 (16 to 4, p = 0.01); mistral on the screencast at 60 frames,
  equal-change 59 ahead of threshold (6 to 0, p = 0.03). The first sets' one exception,
  `gemma3:12b` on the film at 150 frames with uniform ahead of threshold (p = 0.02),
  does not repeat (9 to 6, p = 0.61). H1 is still not supported.
- **The sign moves with the questions, on the same bundles.** On the film at 60 frames
  threshold now trails uniform with all three models (37, 34, 38 against 43, 46, 44);
  on the first set it was ahead with two (32 and 28 against 30 and 25). Equal-change at
  150 frames now leads or ties uniform with all three (47, 53, 42 against 40, 44, 42);
  on the first set it trailed with `gemma3:12b` (37 against 40) and mistral (30
  against 32). Which rule looks better depends on
  which details the questions ask for, which is what noise around no real difference
  looks like.
- **The screencast saving holds.** Threshold at 107 frames and equal-change at 85
  answer 34 and 33 (`gemma4:e4b`), 30 and 31 (`gemma3:12b`), 36 and 38 (mistral),
  against uniform 150's 34, 28 and 32: as well or better at 29 to 43% fewer tokens, the
  same result as on the first set.
- **More frames still do not always help.** mistral on the lecture falls from 22 to 25
  at 20 frames to 20 at 150 (p 0.12 to 0.73): at a 67,000-token prompt it starts to
  explain before it names a letter. The 16-token budget had cut 2 to 7 of those
  replies off and shown 16 to 18; asked again with 1024 tokens, all 11 name a letter
  and 8 are right.
  mistral on the screencast peaks at 59 frames (41) and gives 32 at uniform 150.
  `gemma3:12b` on the screencast loses temporal answers from 60 frames to the top tier
  (5 to 2 or 3).
- **H2 comes out three ways on `gemma4:e4b`.** On the film the 1 fps reference (54 of
  67, 69,000 tokens for this model) is ahead of every bundle: 95% of 54 is 51.3, and the
  best 150-frame bundle, equal-change at 14,100 tokens, answers 47 (7 questions behind,
  p = 0.14; threshold 150 and uniform 150 at p = 0.01 and below 0.01). On the first film
  set the change-driven 150-frame bundles had matched the reference (35 and 36 against
  34); the q2 questions ask for details that only dense sampling catches. On the screencast (reference 32, 86,000 tokens)
  every rule meets H2 from 60 frames (35, 34, 32 at about 7,300 tokens) and none at 20
  (29, 30, 26). On the lecture the reference (22, 99,000 tokens) falls below every
  bundle from 20 frames up (24 to 26 at 3,300 tokens and more): the small model does
  worse with 622 frames than with 20, so H2 is met there only because the reference is
  weak.
- **Temporal questions stay the weak side.** In framed runs they score 29 to 71% on the
  film, 15 to 69% on the screencast and 18 to 55% on the lecture, against 42 to 86%, 49
  to 89% and 74 to 96% for the visible ones. Four questions are almost never answered:
  what the instructor does after the first equalities (uz21, he erases: 0 of 28 framed
  runs), when 2n-1 is boxed (uz23, 1 of 28), what he writes right after boxing it (uz28,
  2 of 28), and how long the install takes (gn32, 2 of 34). The keys of uz23 and uz28
  were checked again against the 1 fps frames: 2n-1 is boxed at about 3:07 and "nth ODD
  NUMBER" is written from 3:11 to 3:17.

**Reading.** The q2 sets do what they were built for: on the three screened models the
controls sit near chance and the frames are worth 24 to 56 points (15 for mistral on
the lecture). They do not change
the verdict on the selection rules. At equal tokens the rules are within noise on every
video and budget, 4 of 78 comparisons below p = 0.05 as chance would give, and the sign
of the differences moves with the question set on the same bundles. What holds on both
sets: on still video the change-driven rules stop short of the budget and answer as well
as uniform at the full budget; more frames are not always better; temporal questions are
the weak side. H2 depends on the video and on the questions: met on the screencast from
60 frames, met on the lecture only because the 1 fps reference falls short, and not met
on the film, where incidental-detail questions favour dense sampling. The threshold rule
stays the default for the reasons given before; nothing here argues for or against it
beyond noise.

## Reply budget and abstentions (3-4 December)

The user chose the first next step: stop counting a refusal or a cut-off explanation as
a plain wrong answer. Two models needed it. gemma4:31b often begins "The provided frames
do not show..." and then either declines or reasons from what the frames do show to a
letter; the 16-token budget of harness 0.1.0 and the 64 tokens of 0.2.0 cut such
replies off, and they scored as wrong. mistral at the lecture's 67,000-token prompt
explains before it names a letter, and 16 tokens cut off 2 to 7 of its 34 replies.

**Harness 0.3.0.**

- A reply is read in a fixed order: a letter at its start; a lone letter on its last
  line; the last stated answer ("the answer is C"); a closing "option C". A reply with
  none of these is *abstained* if it declines ("cannot be determined", "none of the
  options"), *cut off* if it used its whole budget, and *unparsed* otherwise.
- A reply that uses the run's budget (64 tokens by default) without a letter at its
  start is asked again with 1024 tokens: same prompt, images, temperature 0 and seed 0.
  `harness.py extend` does the same for a stored result file, after checking that the
  questions file, the bundle and the model build are the ones the run used, and records
  which replies it asked again.
- The report adds abstained, cut-off and unparsed counts, a guess-adjusted score
  (correct answers plus a quarter for each reply with no answer, what a guess would
  earn on average) and the reply budget, written "64 → 1024 (k)" when k replies were
  asked again.

**Why asking again stands in for a longer run.** With greedy decoding a larger budget
should only lengthen a reply. Checked in two ways:

- Whole runs at 16 and at 64 tokens: gemma4:31b's three q2 controls give the same 151
  replies; mistral's three 150-frame lecture runs give 102 replies that each begin with
  the 16-token reply, and the 88 that had stopped within 16 tokens are identical. These
  six 64-token runs are kept in `bench/results-q2/reply-budget/`.
- In `extend`: 105 of the 118 replies asked again begin with the stored reply. 13 do
  not, in 11 files, all gemma4:31b. Ten part after 4 to 257 characters, where two
  words were nearly tied ("images" for "frames" in gn24, at character 221). Three part
  at the first token: two stored refusals came back as a bare letter (tn51 at threshold
  20 on the q2 film, tos10 at uniform 20 on the first film set, both wrong) and one as
  a differently worded refusal (tos03). The Ollama build (0.40.14, binary dated 3
  November), the service (up since 23 November) and the model digest did not change
  between the runs, so the server does not reproduce greedy decoding exactly from call
  to call. The first guess was that on the shared GPUs the part of the model Ollama
  places on the CPU varies from load to load; the reruns of 5 December (see "Run-to-run
  noise of the model server") point instead to the state of the prompt cache when the
  question is asked again. `extend` refuses such a file unless `--keep-divergent` is
  given; then it keeps the longer reply, stores the first one and the character where
  they part, and the report lists them. The 11 files were extended that way
(`~/v2md-runs/extend-all.sh` and `extend-retry.sh`, logs of the same names, markers
`EXTEND DONE` and `RETRY DONE`; the files as they were before are in
`~/v2md-runs/pre-extend/`). 8 of the
  13 divergent replies gained a point, so up to 8 of the 52 points gained below rest on
  a reply that may not be the continuation of the stored one.

**What was asked again.** 45 stored files had at least one cut-off reply: 5
`gemma4:e4b` controls (16 tokens), 37 gemma4:31b runs (the first film set at 16 tokens
and the q2 sweep at 64) and mistral's three 150-frame lecture runs (16 tokens). All 118
replies asked again stopped by themselves, the longest after 846 tokens, so 1024 is
enough. A cut-off reply had no answer, so asking again can only gain points: 92 replies
named a letter, 52 of them right, and 26 declined.

- `gemma4:e4b`: all 10 decline, within 41 tokens. No score changes; the "unparsed"
  replies of its controls in earlier tables are refusals.
- mistral: all 11 name a letter after about 100 tokens of explanation, 8 of them right.
  Its 150-frame lecture runs go from 18, 18 and 16 to 20, 20 and 20 (tables updated
  above).
- gemma4:31b: 97 asked again, 81 name a letter (44 right, 54%) and 16 decline. 63 of
  the 81 letters come after the model has said the frames do not show the answer (35
  of those right), and 9 replies say outright that they guess. The gains fall mostly on 20-frame runs,
  where the evidence is thinnest: up to 8 questions (q2 film, threshold 20, 10 asked
  again), 0 to 2 from 60 frames up. What is left are true refusals: on the q2 sets 1 to
  4 per 20-frame run on the film, at most 1 on the screencast, none on the lecture, and
  at most 2 from 60 frames up; on the first film set 2 per 20-frame run and at most 1
  from 60 frames up.

**gemma4:31b on the q2 sets** (`~/v2md-runs/abst-q2.sh`, log `abst-q2.log`, marker
`ABSTQ2 DONE`: 29 framed runs at 64 tokens on 3 December, plus the six 64-token check
runs; extended on 4 December; files `bench/results-q2/*-gemma4-31b.json`). This
model took no part in the screen, so its controls are high (49%, 36%, 56%) and it is not
the population the q2 sets were built for. Scores are threshold, equal-change, uniform;
the screencast's top tier is compared at equal frame counts as before.

| Frames | Film (`tos-q2`, 67) | Screencast (`glsc-q2`, 50) | Lecture (`unizor-q2`, 34) |
| --- | --- | --- | --- |
| none (control) | 33 (49%) | 18 (36%) | 19 (56%) |
| 20 | 33, 35, 36; 4, 1 and 3 abstained | 36, 38, 39; 1, 1 and 0 abstained | 30, 30, 27 |
| 60 | 44, 44, 52; 1, 0 and 2 abstained | 38, 41, 42 | 32, 30, 31 |
| 150 | 49, 54, 54; uniform 1 abstained | | 32, 31, 32 |
| threshold 107 against uniform 107 | | 41 and 44 | |
| equal-change 85 against uniform 85 | | 42 and 43 | |
| uniform 150 | | 44 | |

Temporal: film, of 17, control 7; 20 frames 3, 4, 6; 60 frames 8, 10, 12; 150 frames 6,
10, 9. Screencast, of 13, control 5; 6, 8, 6; 7, 5, 7; top tier 6 and 8, 7 and 8;
uniform 150 7. Lecture, of 11, control 5; 7, 7, 5; 9, 7, 8; 9, 8, 9.

What it shows:

- **The rules do not separate for this model either.** None of its 26 rule-against-rule
  comparisons at equal tokens falls below p = 0.05; the lowest is the film at 60
  frames, uniform ahead of threshold 59 (12 questions to 4, p = 0.08), the same
  direction as for the three screened models there.
- **On the film, 20 frames add nothing** (33 to 36 against a control of 33, p 0.69 to
  1.0), as on the first set: a model that knows the film gains only from 60 frames (p
  0.09 to below 0.01) and most from 150 (49 to 54, p 0.01 and below).
- **The screencast saving holds, within noise.** Threshold at 107 frames and
  equal-change at 85 answer 41 and 42 against uniform 150's 44 (1 question to 4, p =
  0.38; 2 to 4, p = 0.69), at 29 to 43% fewer tokens. On the screened models the
  change-driven rules had matched or beaten uniform 150; here they trail it by two or
  three questions.
- **The lecture is near the ceiling from 20 frames** (27 to 30) and at it from 60 (30
  to 32 of 34): the questions left are temporal.
- No 1 fps reference was run with this model on q2, so H2 is not measured here.

## Run-to-run noise of the model server (5 December)

The user chose the next step on run-to-run noise. The question was whether a gap of a
question or two between two runs, such as uniform 150 against the 1 fps reference with
gemma4:31b, could be the server answering differently from one run to the next, since
`extend` had found 13 of 118 re-asked replies parting from the stored ones.

**Harness 0.4.0.** Each run now records `placement`: the model's size in memory and how
much of it sits in GPU memory (`size` and `size_vram` from Ollama's `/api/ps`), noted
at the first question and again whenever it changes; `extend` records the same for its
re-asks. Each reply records `load_ms`, the time the server spent loading the model for
it, so a mid-run reload shows. `harness.py compare RUN.json RERUN.json ...` refuses
files that differ in questions, bundle, model build or options. For every pair of files
it counts the replies that are identical, that only run longer in one of the two, and
that part (and where), and it lists the answers that differ.

**What was rerun.** Five stored q2 film runs at 60 frames: gemma4:31b threshold and
uniform (44 and 52, the closest pair of rules for that model, p = 0.08), gemma4:e4b
threshold and uniform, and mistral uniform. Each was rerun twice with its stored
settings (bundle, questions, seed 0, `num_ctx` 65536, its own reply budget of 64 or 16
tokens, re-ask at 1024). Before every rerun our models were unloaded, so each started
from a fresh load. Script `~/v2md-runs/noise.sh`, log `noise.log`, marker `NOISE DONE`;
the runs took 09:20 to 10:29 UTC on 5 December. The results are in
`bench/results-q2/rerun/` as `NAME-r1.json` and `NAME-r2.json`.

| Run (q2 film, 60 frames) | Stored | r1 | r2 | Model in GPU memory, both loads | Replies parted from stored | Answers that differ |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4:31b threshold | 44 | 44 | 44 | 19.0 of 23.9 GB (79%) | 2 (tn38, tn39) | 0 |
| gemma4:31b uniform | 52 | 52 | 52 | 19.0 of 23.9 GB (79%) | 4 (tn04, tn31, tn32, tn35) | 0 |
| gemma4:e4b threshold | 37 | 37 | 37 | 3.0 of 10.1 GB (29%) | 0 | 0 |
| gemma4:e4b uniform | 43 | 43 | 43 | 3.0 of 10.1 GB (29%) | 0 | 0 |
| mistral uniform | 44 | 44 | 44 | 14.2 of 26.7 GB (53%) | 0 | 0 |

What it shows:

- **No answer differs.** Across the 15 pairs (stored against r1, stored against r2,
  r1 against r2 for each run), none of the 1,005 paired answers differs. Each r1 and
  r2 are byte-identical in every reply, re-asks included.
- **Every first-pass reply reproduces the original run.** All 670 first replies (16 or
  64 tokens) of the ten reruns equal those of the runs made on 2 and 3 December with
  harness 0.1.0 and 0.2.0. For gemma4:31b this was checked against the files as they
  were before `extend`.
- **What parts is the re-asks, and it depends on when the question is asked again.**
  The six replies that part from the stored files are all ones the stored file got
  from `extend` on 3 and 4 December, days after the run. The reruns ask them again
  inside the run, straight after the first ask, when the server has the whole prompt
  cached. Inside the reruns, 4 of the 7 re-asks part from their own first reply,
  identically in r1 and r2: tn04 at the first token (a bare "B" where the first reply
  had begun "The provided frames do not show..."), tn32, tn35 and tn39 after 125 to 222
  characters. All six read as the same answer as the stored ones.
- **The split between GPU and CPU did not vary**: each model sat at the same share in
  both its loads. The gemma4:e4b and mistral reruns took 8 to 24% longer than the
  stored runs, so the shared GPUs were busier, but the stored runs did not record their
  split. Whether a different split changes answers is therefore still untested.

What it means:

- On this server an unchanged rerun reproduces a run exactly: the same requests in the
  same order give the same replies. A gap between two rules or budgets is not
  run-to-run noise; a rerun repeats it. The uncertainty in these comparisons is the
  sampling of questions, which the intervals and McNemar's test already cover.
- Greedy decoding is still not invariant to how a request is computed. Within a run the
  frames are cached from the previous question and only the new question is evaluated.
  A re-ask straight after the first ask finds the whole prompt cached. `extend`'s first
  re-ask after a load evaluates everything. Different batch shapes give slightly
  different arithmetic, which can turn a near-tie. This points to the cache state, not
  the split between GPU and CPU (the guess in the reply-budget section above), as the
  cause of the 13 divergent `extend` re-asks; neither cause has been tested on its own.
- So a rerun is no measure of how many answers sit on a near-tie, where an incidental
  change (another preceding question, a cold cache, another split) would turn them.
  That has not been measured. Re-asked answers are the exposed ones: 4 of 7 parted here,
  though none changed letter.

## The app (17 December)

`app.py` is a standard-library web server with one page (`app.html`), listening on
127.0.0.1. `tools/open_app.sh` runs it on the GPU server and tunnels it to the Mac; both stop with
Ctrl-C. One job runs at a time: fetch (yt-dlp, picture only, up to 720p, plus captions),
`v2md.py convert` (threshold rule, 20, 60 or 150 frames, JPEG), captions, descriptions
(`model_layer.py`). Jobs live in `~/v2md-app/jobs/`; the video copy is deleted at the end.

- **The layers stay apart.** Captions from the uploader go through `--subs`. Captions from
  YouTube's speech recognition are model output, so `app.py` adds them in a labelled
  section, like the model layer. The bundle hash is the converter's own: `v2md.py verify`
  matches on a bundle the app made from the lecture.
- **Times on the GPU server**, without descriptions: the 10-minute lecture 18 s, the 12-minute film
  62 s, both at 60 frames.
- **Describing model.** On the 19 frames of the test video ("Me at the zoo": a man in front
  of elephants), `gemma4:e4b` named a rhinoceros in 5 or 6 frames and in its summary;
  `gemma4:31b` and `mistral-small3.2:24b` in none. mistral mentioned elephants in all 19
  (gemma4:31b in 18, with a "dinosaur statue" in its summary) at 3.9 s a frame against
  4.9 and 1.4, so it is the app's default. One clip, so a choice, not a finding. Those
  frames are small (336x252); at 644x364 mistral took 5.9 s a frame, plus about 55 s to
  load and to write the summary: 191 s in all for a 20-frame job.
- **Speech-recognition captions only**, tested on FuseSchool's "Pressure in liquids"
  (`TpHv-sGE_Dk`, 205 s, CC BY), which has no uploader captions. All 563 recognised words
  reach the section unchanged and in order, and YouTube's scrolling WebVTT gives the same
  563 words and times as its JSON once repeats are dropped (1,669 with them). How well
  YouTube heard the speech was not checked.
- **Dubbed videos** list one recognised track per dub: one English video had 21, Arabic
  first, and the first version of the app would have taken that one. It now takes the
  track in the video's own language (checked on two dubbed videos' track lists).
- **Not tested:** videos over 12 minutes, and uploads through the tunnel larger than the
  4 MB synthetic clip (the 372 MB film was uploaded on the GPU server itself).
- YouTube changes often, so yt-dlp will need `uv tool upgrade yt-dlp` from time to time.
  If YouTube asks for a sign-in or a bot check, the app says so and suggests a file.

## The desktop app (18 December)

`desktop/` is an Electron window for the app above, not a second converter. `main.js`
runs `ssh -tt` with key login only (`BatchMode`, so it never asks for a password), starts
`app.py` on the GPU server with local port 8775 forwarded to the same port there, waits until that
`app.py` prints that it is listening and `/api/busy` answers, and loads
`http://127.0.0.1:8775/`. Port 8765 is left to `tools/open_app.sh`, so both can run; a
port taken on either machine moves it up by one, at most ten times.
The server is `V2MD_HOST=user@host`, else the first line of `host` in the app's settings
folder (`~/Library/Application Support/Video to Markdown/`, for the packaged app), else
of `.v2md-host` at the top of the repository (git-ignored); with none, the window asks
for one. Nothing is converted on the Mac.

- **What the window allows.** The page runs sandboxed without Node. It cannot leave the
  app's address, a frame opens in a window of its own, any other new window is refused,
  and the only permission granted is copying text. Downloads open the system's save
  dialog, in Downloads.
- **Quitting stops the server program**, because the tunnel and `app.py` live as long as
  the window. So closing asks first when `/api/busy` reports unfinished jobs.
- **`app.py` 0.2.0.** `/api/busy` counts unfinished jobs. On a stop signal the app now
  frees its port, stops every unfinished job and gives the worker up to five seconds to
  clear up, so no copy of a video is left; a job stopped while its frames were being
  described is kept as finished without descriptions, with a note. `job.json` is written
  whole (to a `.part` file, then renamed), and an unreadable record counts as no record.
  The first version of that shutdown deleted the files while the worker was still
  writing: cutting the tunnel mid-job left an empty `job.json` and a truncated ZIP, and
  the page then waited for ever on a reply that never came.
- **Tested on the Mac against the GPU server** with the 4.4 MB synthetic clip: upload and
  conversion through the window (15 frames, 3.6 s without descriptions); the saved `.md`
  has the same SHA-256 as the server's; a frame opens in its own window; a link to
  another site and a new window for one are both refused; camera, location and
  notifications read as denied; the earlier-conversions list survives a restart. With a
  job running: Keep Running keeps it, Quit ends the app, the tunnel and `app.py`. With
  the tunnel cut mid-job: the server stopped within a second, the job was kept without
  descriptions with a complete ZIP, and Try Again came back on port 8775 at the same job.
  A host with no known key gives a plain message and no password prompt. With port 8775
  held by another program, on the Mac or on the GPU server, the window came up on 8776 with its own
  `app.py` and did not attach to the other program. The packaged app, opened as Finder
  would open it, reached the server in 2.4 to 3.7 s. On the GPU server alone, a stop signal with
  the film converting and a second upload waiting ended the app in 0.06 s, with both
  jobs recorded as cancelled and no video or frames left.
- **Not tested:** a YouTube link from the window (that path is on the server and did not
  change), dropping a file onto the window, uploads larger than 4.4 MB, the ZIP's save
  dialog, and the Copy text button (the permission it needs reads as granted). If the
  app is force-quit, its `ssh` process and the server program stay until that `ssh` is
  stopped.
- **The server's address is kept out of the repository** (18 December, at the user's
  request): `tools/open_app.sh` and the desktop app read it from `V2MD_HOST` or the
  git-ignored `.v2md-host`, and `.claude/launch.json` (the preview launcher, which names
  it) is no longer tracked. Before the repository was made public the whole history was
  rewritten (git filter-branch, every commit and message): no version of any file names
  the GPU server, its address or login or its hardware, and the bundle paths in `bench/`
  result files read `~/v2md-runs/...` (scores and replies unchanged). Commit hashes
  changed with it.
- **The GPU server is shared.** `app.py` has no login and listens on the GPU server's loopback address, which
  every user of that machine can reach while the app runs. They cannot read a conversion
  without its 16-character address, but they could start one. This holds for
  `tools/open_app.sh` as well.
- **The packaged app** is `desktop/dist/Video to Markdown-darwin-arm64/Video to
  Markdown.app`: 252 MB, arm64, ad-hoc signed, with Electron's default icon. It is not
  notarised, so it is for this Mac, and it is useless without SSH key access to the GPU server.

## The explainer video (18 December)

A 5:42 video, text on screen without narration, at `docs/video/build/video-to-markdown.mp4`
(1920x1080, 30 fps, H.264 with a silent audio track, 32 MB, SHA-256 `9b199186…0943`), with
`thumbnail.png` and the upload text in `docs/video/youtube.md`. **Uploaded as private** on
18 December to the user's channel through Claude in Chrome (user-approved: private, not
made for kids, AI-use question answered No, text and thumbnail as in `youtube.md`):
https://youtu.be/iasZofdZq_U. Chrome's upload limit is 10 MB, so the file uploaded is a
two-pass 1080p encode of 9.8 MB (`video-to-markdown-1080p-small.mp4`, SSIM 0.993 against
the 32 MB master; fade prediction off, since a first try darkened whole frames for up
to 2 s after each fade). The user made it public the same day, as a Premiere.

- **Content.** What the converter does (the lecture's 622 frames at 1 fps, then the 59 it
  keeps), the demo's `video.md`, the desktop app converting a YouTube link and a file, the
  two settings, then one slide per test video with tokens and right answers for 1 fps,
  the app's 60 frames, 60 evenly spaced and no frames (gemma4:e4b, q2 sets), where it
  falls short, and credits.
- **What it claims**, all from `bench/results-q2/` and checked by `render.js`: the app's
  60 frames used 8% of the 1 fps tokens on the screencast (35 and 32 of 50 right), 10%
  on the lecture (24 and 22 of 34, with the note that this model did worse with 622
  frames than with 20) and 8% on the film, which lost answers (37 against 54 of 67).
  Picking frames by change did no better than spacing them evenly; on the screencast the
  threshold rule stopped at 107 of 150 frames with uniform 150's score at 29% fewer
  tokens; temporal questions stay hard; one model, a pilot, not a benchmark.
- **The demo** was recorded from the desktop app's page only (no window frame, desktop or
  server address) at 1024x576 CSS pixels scaled to 1080p, with a drawn cursor and
  captions. The wait in the link take (14 s) plays in 5 s, marked "SPED UP" on screen.
  FuseSchool's video was fetched four times on the GPU server while the take was redone; the demo
  jobs were removed afterwards.
- **The agent slide** uses the app's own estimates for the demo video: about 3,600 tokens
  of text, 17,900 for all 60 frames by Claude's published image formula, and 61,300 at
  1 fps, so a busy animation saves less than the three test videos.
- The description links to the public repository and gives install steps for macOS and
  Linux. The title slide still shows the working name, agent-video-converter.

## Next steps

1. **An API model with real token counts** (Phase 1 of the research plan), on the q2
   sets. The held-out check shows the screen is model-relative, so the API model needs
   its own blind screen of the q2 pools (`bench/screen.py run`), or at least its own
   control, before its framed scores mean anything. The harness now counts refusals
   apart, should that model decline as gemma4:31b does.
2. **Size, if rule differences still matter.** With 34 to 67 questions the 95%
   intervals reach 11 to 14 points either side, and two rules at the same budget
   disagree on a median 9% (lecture), 16% (screencast) and 25% (film) of questions;
   showing a 5-point difference with a paired test at 80% power would take roughly 300,
   500 and 800 questions per video. The question that matters more for the converter is H2, the
   token-accuracy curve against a dense reference, which these sets already measure.
3. **Baselines beyond uniform**: slidegeist, vidwise and claude-real-video on the same
   three videos at equal tokens.
4. **Near-tie sensitivity**, only if a gap of a question or two must be read. Unchanged
   reruns reproduce exactly (5 December), so they cannot show how many answers sit on a
   near-tie. Asking the same questions in another cache state (each from a cold cache,
   or in another order) or with a forced GPU split (Ollama's `num_gpu`), then counting
   the answers that flip, would. It needs a harness option for the order or the cache.
5. Determinism across two machines (the Mac is arm64 and needs ffmpeg first).
6. Optional speech-to-text in the model layer only.

## Known limits

`v2md.py`:

- Continuous motion is capped at one frame per second, so it saves nothing there.
- When the frame limit binds, a slide that builds up may be shown mid-build.
- "Shot" numbers are approximate; a large on-screen change can count as a new shot.
- The motion label is a whole-frame mean, so localised motion reads as "minor change".
- Changes smaller than the noise gate (about 0.5 brightness units per cell on average,
  such as a small clock) never start a new stretch.
- A frame forced by the time limit is the calmest frame of its window, which need not
  be the most informative one. Under the equal-change rule the same applies to every
  share: on Tears of Steel the first share's calmest frame is the black opening, which
  then stands for the engine-test shots too.
- The bisection assumes the frame count falls as the threshold rises; the merge rule
  can break that locally. The result is still deterministic, just not always the lowest
  fitting threshold.
- Frame labels are in file names and the Markdown, not drawn on the images.
- Identical output was confirmed on the GPU server only. Other machines and ffmpeg builds are
  untested.

`model_layer.py`:

- One request per frame, in sequence; no batching. Fine for tens of frames, slow for
  hundreds on the shared server.
- Descriptions are a model's reading and can be wrong; the small model editorializes a
  little and may read tiny text approximately.
- No speech-to-text yet. Subtitles are not passed to the model as context.
- The summary's length is asked for, not enforced; qwen3.5:2b wrote eight sentences for
  a 59-frame index.
- Tested on the synthetic clip and one film.

`bench/harness.py`:

- One request per question, all frames each time; practical only on a server that
  reuses the prompt cache (gemma4, gemma3 and mistral-small3.2 on the GPU server do, qwen3.5 does
  not). Ollama only.
- Frame times are given as text before the images; the frames themselves carry no label,
  so a model may lose track of which image is which. A 95% context guard aborts a run
  whose prompt would be truncated.
- The questions were written by the same author as the converter, from contact sheets at
  3 s spacing, so events shorter than that are under-represented, and the author knew
  what the rules tend to miss.
- The no-frames control is the only check on prior knowledge in a run. On the first
  sets it is 39 to 61% on the film, rising with model size, and 41 to 57% on the two
  videos the models cannot know, because the questions let world knowledge in
  (TestDisk facts, the shape of a proof). The q2 sets were screened blind on three
  models and bring their controls to 18 to 34% (one 50% by luck of the option order),
  but the screen is model-relative: gemma4:31b, not screened, answers them 36 to 56%
  blind. Screened models' controls are biased low by construction.
- A refusal is counted apart (abstained) but still scores zero; the guess-adjusted
  score is the fairer comparison between a model that declines (gemma4:31b, 1 to 4
  times per 20-frame run) and one that always guesses (the three smaller ones). Replies
  get 64 tokens and are asked again with 1024 when cut off; result files from harness
  0.1.0 and 0.2.0 were brought to that footing with `extend`.
- Greedy decoding on the GPU server's Ollama reproduces an unchanged rerun exactly (ten reruns
  of five runs, 1,005 paired answers, none different), but not a reply asked again in
  another cache state: 13 of the 118 replies `extend` asked again parted from the
  stored ones, 3 at the first token, and 4 of 7 re-asks inside a run part from their
  own first reply. How many answers sit on such a near-tie has not been measured.
- A frame budget is not a token budget across videos: frames are sized to a 644-pixel
  width, so a 4:3 lecture frame costs 414 Claude-profile tokens and a 2.4:1 film frame
  230, and each model's own cost per frame differs again (94 to 445).
- Three videos, four local models (8B to 31B), one seed, 115 first-set and 151 q2
  questions written by one person (q2 shares 74 questions with the first sets). Nothing
  here is a benchmark result.

## Open questions for the user

- Browser version or Python version first?
- Is a pinned neural model ever acceptable in the core path, or only in the labelled
  model layer?
- Which models should version 1 target (affects frame sizing and cost profiles)?
- Default model for the model layer: `qwen3.5:2b` (smaller) or `gemma4:e4b` (more literal)?
- Paper aim: tool paper, evaluation paper, or both?
