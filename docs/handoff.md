# Handoff: state of the project on 29 November 2026

This file carries the context of the chat where the project started (27-28 November
2026) and of the first Claude Code session that continued it (28-29 November).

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


## What exists

| Item | State |
| --- | --- |
| `docs/prior-work.md` | Survey of 33 papers plus tools and provider docs, with a gap table |
| `docs/research-plan.md` | Hypotheses, design, bundle format, evaluation, six phases |
| `docs/report-summary.md` | Two-page summary (also a Claude doc: https://claude.ai/artifact/RxC8yDpBZK7NMfMk3ktkf4) |
| `v2md.py` | Deterministic layer, now **0.4.0**: three selection rules (`--rule threshold`, the default; `--rule equal-change`; `--rule uniform`, the clock-based baseline), a time limit on moving stretches, selection reason per frame. Identical output across thread counts on the GPU server, `verify` matches |
| `tools/coverage.py` | Per-frame representation error of one or more bundles of the same video; a pixel-level proxy for how well the kept frames stand for the rest |
| `bench/` | Question harness (`harness.py run` and `report`), question sets for Tears of Steel (44), the synthetic clip (15), the Going Linux screencast (41) and the Unizor lecture (30), and 44 result files: gemma4:e4b, gemma3:12b and mistral-small3.2:24b on three rules at 20, 60 and 150 frames, no-frames controls, the synthetic clip, and a 1 fps reference run with gemma4 |
| `model_layer.py` | Model-written layer over a bundle, through Ollama, now **0.1.1** (prompt no longer leaks the index into descriptions). Run on the synthetic clip and on Tears of Steel with two models |
| `tools/make_synthetic_clip.sh` | Reproduces the 43-second synthetic test clip (five scenes, embedded subtitles) |
| GitHub repository | **Created**, private: https://github.com/kishordgupta/agent-video-converter. `main` holds twelve commits: three from the chat and three each from `feat/model-layer`, `feat/equal-change` and `feat/question-harness` (v2md 0.4.0, `bench/`, docs), pushed 29 November |
| Branch `feat/mistral-sweep` | Local only, **uncommitted** when this was written: 14 `mistral-small3.2:24b` result files, this file, README and CLAUDE.md changes |
| Copy on the GPU server | `~/agent-video-converter` on the GPU server, mirrored by rsync from the Mac; venv at `.venv`; runs under `~/v2md-runs/` |
| Test video | Tears of Steel 720p (CC BY 3.0, Blender Foundation) at `~/v2md-runs/samples/tos/tears_of_steel_720p.mov` on the GPU server: 12:14, 1280x534, 24 fps, H.264 + MP3, no subtitle track, 372,178,639 bytes, SHA-256 `efa9062d9cdb7a338e40ad530dfdf234806743f29ae6a1a136b97ece4e588e8f` |
| Test video 2 | Going Linux Screencast #009, "Installing and Using TestDisk" (Larry Bushey, 2015, CC BY 4.0), archive.org item `glsc009`, at `~/v2md-runs/samples/glsc/glsc009.mp4` on the GPU server: 11:59, 1280x720, 25 fps, H.264 + AAC, 111,524,242 bytes, SHA-256 `0861cb03d9aca2e4eb2e4cb1b679219c79685ddce59277c42f65388a0f9e1523` |
| Test video 3 | Unizor "Math 4 Teens - Induction - Problem 01" (Zor Shekhtman, 2010, CC BY 3.0), archive.org item `Unizor_Math4Teens_Induction-Problem01`, at `~/v2md-runs/samples/unizor/zor_math_teen_induction_p01.mp4` on the GPU server: 10:22, 640x480, 29.97 fps, MPEG-4 part 2 + AAC, 243,367,936 bytes, SHA-256 `b63098e9ece13873ee4300c6d9426f289db377b033f3938a3b140a8eccea6546` |
| Local bundles | On the Mac, git-ignored: `bundle/syn-a/` (synthetic clip, v2md 0.1.0, qwen3.5:2b layer), `bundle/tos-a/` (Tears of Steel, 0.1.0, 42 frames), `bundle/tos2-a/` (Tears of Steel, 0.2.0 threshold rule, 59 frames, qwen3.5:2b layer with the fixed prompt) and `bundle/tos3-60/` (Tears of Steel, 0.3.0 equal-change rule, 60 frames, no model layer) |
| Runs on real video | **One film** (Tears of Steel), converted under all three rules at 20, 60 and 150 frames and questioned with three models; a screencast and a lecture converted the same way, with their runs queued (section below) |

## Machines

**Mac (local).** Python 3.9 system, Python 3.12 through `uv`. numpy and Pillow present.
No ffmpeg, no Homebrew.

**GPU server** (over the VPN, by SSH key; never type a
password). Ubuntu 22.04, with NVIDIA GPUs, shared with other users. No sudo, no Docker socket, no conda. System Python 3.10.12;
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
- First question-harness pilot (one film, three models of 8B to 24B, 44 questions): at
  20 and 60 frames the threshold, equal-change and uniform rules are within noise of
  each other. At 150 frames (20% of the 1 fps tokens) the ranking depends on the model:
  with gemma4 the change-driven rules answer 35 and 36 questions against uniform's 31
  and match the 1 fps reference (34) at a fifth of its tokens; with gemma3 uniform
  answers 40 against threshold's 32 (p = 0.02) with equal-change at 37; with
  mistral-small3.2 threshold and uniform tie at 32 and equal-change has 30. The two
  smaller models beat their no-frames controls (39% and 43%) from 60 frames up; the 24B
  mistral answers 55% blind and no framed run beats that significantly.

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

## Two new videos and the gemma4:31b runs (30 November, in progress)

The user chose both remaining next steps: a video the models do not know, with its own
questions, and the 1 fps reference with a stronger model. When this was written the model
runs were queued on the GPU server and not yet collected; "Collecting the results" below says how.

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

**Runs queued on the GPU server**, two scripts, the second starting by itself when the first ends:

1. `~/v2md-runs/sweep-gemma4-31b.sh` (log `sweep-gemma4-31b.log`, marker `SWEEP5
   DONE`): `gemma4:31b` (31.3B, Q4_K_M, digest `6316f0629137`, 262k context, loaded at
   23 GB with 80% on GPU) on the Tears of Steel bundles: controls, synthetic, 20/60/150
   under three rules, then the 734-frame 1 fps bundle with the context chosen from the
   tokens per frame measured at 150. Results seen before this was written: synthetic 13,
   13, 14 of 15 (control 6); film at 20 frames 23, 27, 26 (threshold, equal-change,
   uniform) with 5 to 8 unparsed replies each, at 60 frames 34, 35, 35. The unparsed
   replies are refusals: when the frames lack the evidence this model writes "The
   provided frames do not show..." instead of guessing, the 16-token reply budget cuts
   it off, and the harness counts it as wrong. The smaller models always pick a letter.
2. `~/v2md-runs/sweep-new.sh` (log `sweep-new.log`, marker `SWEEP6 DONE`): the two new
   videos with `gemma4:e4b`, then `mistral-small3.2:24b`, then `gemma3:12b`, each
   unloaded before the next: per video the control, the three rules at 20, 60 and 150
   frames, and for the screencast the matched uniform bundles (107, 85); last, the two
   1 fps references with `gemma4:e4b` at a 98,304-token context. Result files
   `~/v2md-runs/results/{glsc,unizor}-{none,thr20,eq20,uni20,thr60,eq60,uni60,thr150,eq150,uni150,uni107,uni85,uni1fps}-{gemma4e4b,mistral24b,gemma3-12b}.json`.
   Expected to take about twelve hours after the first script ends.

**Collecting the results**: copy the new files into `bench/results/` (`scp
user@gpu-server:'~/v2md-runs/results/{glsc,unizor}-*.json' bench/results/`, and the
`tos-*-gemma4-31b.json` files), then `bench/harness.py report bench/results/*.json`,
with `--matrix` for the per-question grid. The report groups runs by model and question
set, so each video is its own block; for the screencast's top tier compare `threshold
107` with `uniform 107` and `equal-change 85` with `uniform 85`.

## Next steps

1. **Commit `feat/mistral-sweep`** (14 result files, docs), merge into `main` and push.
   `feat/question-harness` was merged and pushed on 29 November.
2. **More questions and a video the models do not know.** 44 questions give 14-point
   intervals; about 150 to 300 are needed to see a five-point difference between rules.
   Three models have been run on this film (`gemma4:e4b`, `gemma3:12b`,
   `mistral-small3.2:24b`; harness section). The largest answers 55% of the questions
   blind and gains little from frames, so a fourth model on Tears of Steel would add
   little; the next evidence has to come from a less famous video with its own question
   set, and from more questions.
3. **More real test videos**: a lecture and a screen recording are still missing, with
   questions for each. The user's own screen recording is the most relevant workload
   (research plan, section 8.1); put files in `samples/` (git-ignored), rsync to
   `~/v2md-runs/samples/` on the GPU server.
4. **The 1 fps reference with a stronger model** (H2): gemma4:e4b answered 34/44 from
   734 frames, no better than from 150. Whether that is the converter or the model's
   capacity needs a model that can use 734 frames. On the GPU server `gemma3:12b` and
   `mistral-small3.2:24b` cannot (about 215,000 and 185,000 tokens at their per-frame
   cost, beyond their contexts); `gemma4:31b` probably can, at a 69,000-token prompt if
   it spends the same 94 tokens per frame as `gemma4:e4b`; or an API model with real
   token counts (Phase 1).
5. **Baselines beyond uniform**: slidegeist, vidwise and claude-real-video on the same
   videos at equal tokens.
6. **Phase 1 of the research plan**: real token counts from provider token-counting
   endpoints; determinism across two machines (the Mac is arm64, the GPU server x86_64; the Mac
   needs ffmpeg first).
7. Optional speech-to-text in the model layer only.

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
- The no-frames control is the only check on prior knowledge; it is 39 to 55% on this
  film, rising with model size.
- One film, three models (8B to 24B), one seed. The models rank the rules differently
  at 150 frames, and the largest gains little over its own no-frames control on this
  well-known film. Nothing here is a benchmark result.

## Open questions for the user

- Browser version or Python version first?
- Is a pinned neural model ever acceptable in the core path, or only in the labelled
  model layer?
- Which models should version 1 target (affects frame sizing and cost profiles)?
- Default model for the model layer: `qwen3.5:2b` (smaller) or `gemma4:e4b` (more literal)?
- Paper aim: tool paper, evaluation paper, or both?
