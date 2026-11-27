# Research plan: a deterministic video converter for AI agents

Version 0.1, 27 November 2026. Companion to [`prior-work.md`](prior-work.md).

## 1. Objective

Build and evaluate a converter that turns any video into a compact bundle an AI model
can read, such that:

- the same input, settings and converter version always give the same output;
- the bundle works with any vision-capable model through its normal API;
- the model answers questions about the video nearly as well as with clock-based
  sampling, at a fraction of the tokens.

### Hypotheses

- **H1 (efficiency).** At equal tokens, change-driven selection beats uniform sampling
  on long-video question answering.
- **H2 (retention).** The converter keeps at least 95% of the accuracy of
  one-frame-per-second input at 25% of its tokens or fewer. This target is a proposal,
  set by analogy with in-model compression results; it may prove too strict or too easy.
- **H3 (motion).** Rendering change as pixels (crops, overlays) recovers part of the
  accuracy that sparse frames lose on motion and timing questions.
- **H4 (determinism).** Output is identical across runs and across at least three
  platforms.

A clear negative result on H1 or H3 is still publishable if the evaluation is sound.

## 2. Definitions

**Deterministic.** Three levels, each stricter than the last:

| Level | Guarantee |
| --- | --- |
| D1 | Same machine, same build: identical output bytes on every run |
| D2 | Any machine, pinned container: identical decoded pixels and manifest |
| D3 | Any machine, native build: identical output bytes |

The project targets D2 first and treats D3 as a stretch goal.

**Bundle.** The converter's output: image sheets, optional detail images, and one text
manifest.

**Token budget.** The maximum tokens the bundle may cost under a given model's
pricing. The converter fills the budget; it does not exceed it.

**Target profile.** A small table describing one model's image pricing and limits
(patch size, maximum edge, per-image cap, per-frame flat cost). Output depends on
input, settings and profile only.

## 3. Scope

In scope: recorded video files; visual track; embedded subtitles; question-independent
conversion; one-shot bundles and a two-level bundle for agents.

Out of scope for version 1: live streams; learned components in the core path;
speech-to-text inside the deterministic core (see section 10); audio events; generating
captions with a second model.

## 4. Converter design

### 4.1 Pipeline

| Stage | What it does | Candidate method | Determinism concern |
| --- | --- | --- | --- |
| 1. Decode | Frames in a fixed colour format | Pinned ffmpeg build, software decoding only, bit-exact flags | Hardware decoders and SIMD paths can differ; older codecs allow decoder drift |
| 2. Change signal | One number (and a coarse map) per frame | Sum of absolute differences on a downscaled luma grid; optionally frame types, motion vectors and residual size read from the bitstream | Integer arithmetic only |
| 3. Segmentation | Shots and events | Threshold on the change signal for cuts; cumulative change for slow drift | Fixed integer thresholds; rational timestamps |
| 4. Selection | Which frames to keep under the budget | Equal-change sampling (inverse of the cumulative change curve) with a maximum time gap; alternative: per-shot representatives by farthest-point on an integer hash | Ties broken by frame index |
| 5. Spatial reduction | Which pixels to keep | Full frame at shot start, then crops of changed regions; resolution raised for text-heavy frames (edge density) | Crop boxes snapped to the patch grid |
| 6. Packing | Layout into images | Sheets tiled row-major, cell sizes aligned to the profile's patch size, frame number and timestamp label on each cell | Labels drawn from a built-in bitmap font, not a system font |
| 7. Manifest | Text the model reads first | Segment table, frame index to timestamp map, selection reason per frame, subtitles, hashes | Canonical JSON (sorted keys, fixed number format) |

Stages 1 to 4, 6 and 7 form version 0. Stage 5 and the motion renderings below are the
experimental part.

### 4.2 Motion renderings to test

Sparse frames lose motion. Each option below is drawn as ordinary pixels so an
unmodified model can read it. None is known to work; that is the experiment.

1. No motion channel (control).
2. Changed-region crops between consecutive kept frames.
3. Difference heat overlay on the later frame.
4. Motion-vector arrows from the bitstream.
5. Strobe composite: one image with the moving object at several instants.

### 4.3 Two-level bundle for agents

- **Level 0, overview:** the whole video in one small budget, always sent.
- **Level 1, detail:** per-segment sheets at higher density, fetched on request by
  segment number.

Both levels are produced once and addressed by content hash. A model that wants a
closer look asks for a segment; it never triggers new, question-dependent processing.
This keeps determinism while narrowing the gap to agentic exploration.

### 4.4 Determinism engineering notes

These are working assumptions to verify in Phase 1, not established facts.

- Modern codecs (H.264, HEVC, AV1) are believed to specify bit-exact decoding; some
  older ones do not. Record the codec and warn on non-exact ones.
- Candidate ffmpeg settings: `-fflags +bitexact -flags +bitexact`, and for scaling
  `-sws_flags bitexact+accurate_rnd+full_chroma_int`.
- Variable-frame-rate files: use presentation timestamps as rationals, never floats.
- Output images: lossless PNG gives identical decoded pixels across libraries even when
  compressed bytes differ. Byte identity (D3) needs a pinned or built-in encoder.
- Hash both decoded pixels and the manifest; ship a `verify` command.

## 5. Bundle format (draft)

```
bundle/
  manifest.json      canonical JSON; read first
  sheet_000.png      overview sheets, row-major, labelled cells
  sheet_001.png
  detail/
    seg_007_000.png  optional level-1 sheets per segment
  subtitles.txt      embedded subtitle text with timestamps, if present
```

`manifest.json` fields (draft): converter version, settings, target profile, source
hash, duration, codec, segment table (index, start, end, change score), frame table
(label, source frame index, timestamp, sheet, cell, selection reason), token estimate,
pixel hash per image.

## 6. Token cost model

| Profile | Rule | Worked example |
| --- | --- | --- |
| Claude (standard tier) | `ceil(w/28) * ceil(h/28)` tokens per image, capped at 1,568 | 640x360 frame = 299 tokens; 1456x819 sheet = 1,560 tokens |
| Gemini static video | Flat cost per sampled frame | 66 tokens (low) or 258 tokens per frame |
| Gemini 3 images | Flat cost per image by resolution setting | 280 (low), 560 (medium), 1,120 (high) |

Sources are listed in `prior-work.md`, section 2. Phase 1 replaces every estimate with
counts from each provider's token-counting endpoint, because documented and billed
figures can differ and change between model versions.

Because Claude's cost follows pixel area, tiling frames into a sheet does not by itself
save tokens; it trades resolution per frame for frame count. The sheet layout is
therefore a tunable, not a fixed choice.

## 7. Research questions

1. How much accuracy survives at 10%, 25% and 50% of the one-frame-per-second token
   cost?
2. Which stages earn their place? (Ablation of selection rule, de-duplication,
   packing, labels, change crops, subtitles.)
3. Where does it fail? (Motion, counting, fast action, small on-screen text.)
4. Does one bundle transfer across models, or must layout be tuned per model?
5. Is output identical across machines, and what does that cost in speed?
6. How does a two-level bundle compare with a provider's agentic mode on cost and
   accuracy?

## 8. Evaluation

### 8.1 Benchmarks

| Benchmark | Why |
| --- | --- |
| Video-MME | Standard; short, medium and long videos; with and without subtitles |
| LongVideoBench, MLVU | Long videos, where token savings matter most |
| EgoSchema | Long-form reasoning over egocentric clips |
| MVBench | Short, motion-heavy clips; stress test for H3 |
| TempCore subsets | Only the questions that depend on frame choice |
| Screen-recording set (to build) | Tutorials, bug reproductions, UI demos: the likely real workload for agents; about 50 videos with hand-written questions |

Report results on full benchmarks and on temporally sensitive subsets separately. A
gain that appears only on frame-agnostic questions is not evidence for the converter.

### 8.2 Baselines

- Uniform sampling at 8, 16, 32 and 64 frames, and at one frame per second.
- Gemini static mode at low resolution, and Gemini agentic mode.
- claude-real-video with default settings.
- A plain image grid in the style of IG-VLM.
- One question-aware selector (mDP3 or FOCUS) as a reference for what knowing the
  question buys.

### 8.3 Models

One model each from Anthropic, Google and OpenAI, plus one open-weights model so that
results can be reproduced without an API. Pin exact model versions and record them.

### 8.4 Metrics

- Accuracy (multiple choice).
- Tokens per video, as billed.
- Accuracy per 1,000 tokens, and area under the accuracy-against-tokens curve.
- Converter speed as a multiple of real time on one CPU core.
- Hash-equality rate across runs and platforms.

### 8.5 Statistics and cost control

- Paired comparisons on identical questions; bootstrap confidence intervals; McNemar's
  test for pairwise differences.
- Temperature 0 and three repeats per condition, because API models are not themselves
  deterministic.
- Pilot every sweep on a fixed random subset of about 300 questions before any full
  run.
- Count tokens before sending; cache bundles by content hash so each video is converted
  once per setting.

## 9. Phases

Durations assume one person and are estimates.

| Phase | Weeks | Work | Gate to continue |
| --- | --- | --- | --- |
| 1 | 1-2 | Token cost profiles measured per provider; determinism harness; decode test on two platforms | Identical decoded frames on both platforms for H.264 input |
| 2 | 2-4 | Evaluation harness; uniform and claude-real-video baselines on the pilot subset | Baseline numbers reproduce within noise across repeats |
| 3 | 4-7 | Converter version 0 (stages 1-4, 6, 7); budget sweep | Beats uniform sampling at equal tokens on the pilot subset |
| 4 | 7-9 | Change crops and motion renderings; ablations | At least one motion rendering helps on MVBench or TempCore subsets, or H3 is recorded as negative |
| 5 | 9-11 | Full benchmark runs; cross-model transfer; failure analysis | None |
| 6 | 11-13 | Two-level bundle; comparison with agentic mode; write-up and release | None |

If the Phase 3 gate fails, stop and reassess before spending on full runs. The likely
fallbacks are a pinned small neural scorer (giving up strict classical-only purity) or
repositioning the work as an evaluation study of existing tools.

## 10. Risks

| Risk | Likelihood | Response |
| --- | --- | --- |
| Question-independent selection misses the one moment a question needs | High on needle-in-haystack questions | Two-level bundle; report this class separately |
| Sparse frames lose motion | Known (MaxInfo reports uniform sampling ahead on fine-grained temporal tasks) | Motion renderings; raise density automatically in high-motion segments |
| Classical change signals are semantically blind (a camera pan scores high, a quiet but important slide change scores low) | Medium | Global-motion compensation before differencing; edge-density signal for text |
| Benchmarks overstate success | Known (TempCore) | Temporally sensitive subsets; own screen-recording set |
| Cross-platform bit-exactness is harder than expected | Medium | Target D2 with a pinned container first |
| A provider ships the same thing natively | Already partly true (Gemini agentic mode) | Position on determinism, portability across models and measured cost; use the provider feature as a baseline |
| Speech-to-text is wanted but not bit-stable | High | Keep it outside the deterministic core; accept embedded subtitles only; offer a pinned transcript as a separate, clearly labelled layer |

## 11. Decisions for the project owner

1. Target models for version 1 (affects profiles and cost).
2. Whether a pinned neural model is ever acceptable in the core path.
3. Implementation language. Suggestion: Python around a pinned ffmpeg for the prototype;
   port the core to Rust or C only if D3 is required.
4. Whether the screen-recording set will be released (affects which videos can be used).
5. Publication aim: tool paper, benchmark paper, or both.
6. Licence and whether the repository stays private after release.

## 12. Deliverables

- Converter with `convert` and `verify` commands and a format specification.
- Evaluation harness with baselines and cached bundles.
- Results tables at three token budgets across four models.
- A short paper or technical report, including negative results.
