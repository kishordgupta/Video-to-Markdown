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
8. Commit, merge into `main` and push (done for `feat/model-layer`, 29 November).
9. "Try equal-change sampling next."


## What exists

| Item | State |
| --- | --- |
| `docs/prior-work.md` | Survey of 33 papers plus tools and provider docs, with a gap table |
| `docs/research-plan.md` | Hypotheses, design, bundle format, evaluation, six phases |
| `docs/report-summary.md` | Two-page summary (also a Claude doc: https://claude.ai/artifact/RxC8yDpBZK7NMfMk3ktkf4) |
| `v2md.py` | Deterministic layer, now **0.3.0**: two selection rules (`--rule threshold`, the default, or `--rule equal-change`), a time limit on moving stretches, selection reason per frame. Identical output across thread counts on the GPU server for both rules, `verify` matches |
| `tools/coverage.py` | Per-frame representation error of one or more bundles of the same video; a pixel-level proxy for how well the kept frames stand for the rest |
| `model_layer.py` | Model-written layer over a bundle, through Ollama, now **0.1.1** (prompt no longer leaks the index into descriptions). Run on the synthetic clip and on Tears of Steel with two models |
| `tools/make_synthetic_clip.sh` | Reproduces the 43-second synthetic test clip (five scenes, embedded subtitles) |
| GitHub repository | **Created**, private: https://github.com/kishordgupta/agent-video-converter. `main` holds six commits: the three from the chat and the three from `feat/model-layer` (model layer, v2md 0.2.0, docs), pushed 29 November |
| Branch `feat/equal-change` | Local only, **uncommitted**: v2md 0.3.0, `tools/coverage.py`, this file, README and CLAUDE.md changes |
| Copy on the GPU server | `~/agent-video-converter` on the GPU server, mirrored by rsync from the Mac; venv at `.venv`; runs under `~/v2md-runs/` |
| Test video | Tears of Steel 720p (CC BY 3.0, Blender Foundation) at `~/v2md-runs/samples/tos/tears_of_steel_720p.mov` on the GPU server: 12:14, 1280x534, 24 fps, H.264 + MP3, no subtitle track, 372,178,639 bytes, SHA-256 `efa9062d9cdb7a338e40ad530dfdf234806743f29ae6a1a136b97ece4e588e8f` |
| Local bundles | On the Mac, git-ignored: `bundle/syn-a/` (synthetic clip, v2md 0.1.0, qwen3.5:2b layer), `bundle/tos-a/` (Tears of Steel, 0.1.0, 42 frames), `bundle/tos2-a/` (Tears of Steel, 0.2.0 threshold rule, 59 frames, qwen3.5:2b layer with the fixed prompt) and `bundle/tos3-60/` (Tears of Steel, 0.3.0 equal-change rule, 60 frames, no model layer) |
| Runs on real video | **One film** (Tears of Steel). Still wanted: a lecture and a screen recording |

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
audio) and `gemma4:31b`. The `lfm2` models are text-only. The Hugging Face cache (29 GB)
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

## Next steps

1. **Commit `feat/equal-change`** (v2md 0.3.0, `tools/coverage.py`, docs), merge into
   `main` and push. `feat/model-layer` was merged and pushed on 29 November.
2. **More real test videos**: a lecture and a screen recording are still missing. The
   user's own screen recording is the most relevant workload (research plan, section
   8.1); put files in `samples/` (git-ignored), rsync to `~/v2md-runs/samples/` on the GPU server.
3. **Choose between the two selection rules with questions, not pixels**: that is the
   Phase 2 harness (research plan, section 8), run on both rules at equal tokens. Still
   open from Tears of Steel: the motion label is a whole-frame mean; the noise gate hides
   small changes; a time-forced frame is the calmest frame of its window; the equal-change
   rule's first share can swallow a dark opening together with the first real shots.
4. **Baselines**: uniform one frame per second, slidegeist, vidwise and claude-real-video
   on the same videos, compared at equal tokens.
5. **Phase 1 of the research plan**: measure real token counts with provider
   token-counting endpoints; test determinism across two machines. The Mac is arm64 and
   the GPU server is x86_64, a good D3 test, but the Mac needs ffmpeg first (BtbN has no macOS
   builds, so the version will differ, which is itself part of the test).
6. Optional speech-to-text: `gemma4:e4b` accepts audio through Ollama; Whisper is not
   installed anywhere. Either would live in the model layer, never in the core.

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

## Open questions for the user

- Browser version or Python version first?
- Is a pinned neural model ever acceptable in the core path, or only in the labelled
  model layer?
- Which models should version 1 target (affects frame sizing and cost profiles)?
- Default model for the model layer: `qwen3.5:2b` (smaller) or `gemma4:e4b` (more literal)?
- Paper aim: tool paper, evaluation paper, or both?
