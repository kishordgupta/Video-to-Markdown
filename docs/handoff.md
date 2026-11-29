# Handoff: state of the project on 28 November 2026

This file carries the context of the chat where the project started (27-28 November
2026), so work can continue in Claude Code without that chat.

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

## What exists

| Item | State |
| --- | --- |
| `docs/prior-work.md` | Survey of 33 papers plus tools and provider docs, with a gap table |
| `docs/research-plan.md` | Hypotheses, design, bundle format, evaluation, six phases |
| `docs/report-summary.md` | Two-page summary (also a Claude doc: https://claude.ai/artifact/RxC8yDpBZK7NMfMk3ktkf4) |
| `v2md.py` | Working prototype of the deterministic layer |
| GitHub repository | **Not created.** The chat session could not create repositories |
| Model-written layer | **Not written** |
| Runs on real video | **None** |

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
  layer (descriptions, transcript) stamped with model name and version.
- Browser version or Python version first: asked, not answered. The request to try the
  server suggests Python on the server first.

## Prototype result (smoke test only)

`v2md.py` on a 43-second synthetic clip (five scenes, embedded subtitles):

- 21 frames kept, against 43 at one frame per second.
- 6,279 image tokens against 12,857, using Claude's published formula of one token per
  28x28-pixel patch at 644x364.
- A 10-second still scene became one frame; a slide building in three steps gave one
  frame per step; continuous motion stayed at one frame per second.
- Output was byte-identical across repeated runs and across 1 and 4 decoder threads on
  one machine. `verify` matched.

This is one artificial clip. Thresholds are first guesses. Nothing is benchmarked.

## Next steps

1. **Create the private GitHub repository and push.** Requested by the user on
   27 November and still open. This folder is already a git repository with the
   history from the chat session, so from here:
   `gh repo create agent-video-converter --private --source . --push`.
2. **Try a model on the server the user calls "110".** In an earlier session this was the
   user's GPU server, reached over the VPN. The user says some
   models are already downloaded there. Check what is present (Hugging Face cache,
   Ollama), pick a small vision model, and write the model layer: one short description
   per kept frame, optional speech-to-text, added to `video.md` under a labelled section.
   Use SSH keys the user sets up; never type or store a password.
3. **Run on real videos**: a lecture, a screen recording and a natural-motion clip. Tune
   the thresholds in `v2md.py` and record what changed.
4. **Baselines**: uniform one frame per second, slidegeist, vidwise and claude-real-video
   on the same videos, compared at equal tokens.
5. **Phase 1 of the research plan**: measure real token counts with provider
   token-counting endpoints, and test determinism across two machines.

## Known limits of `v2md.py`

- Continuous motion is capped at one frame per second, so it saves nothing there.
- When the frame limit binds, a slide that builds up may be shown mid-build.
- "Shot" numbers are approximate; a large on-screen change can count as a new shot.
- Frame labels are in file names and the Markdown, not drawn on the images.
- Cross-machine determinism and other ffmpeg builds are untested.

## Open questions for the user

- Browser version or Python version first?
- Is a pinned neural model ever acceptable in the core path, or only in the labelled
  model layer?
- Which models should version 1 target (affects frame sizing and cost profiles)?
- Paper aim: tool paper, evaluation paper, or both?
