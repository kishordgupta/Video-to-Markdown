# Deterministic video converter for AI agents: report summary

27 November 2026

## Bottom line

The core idea is well supported, but it is not new on its own. The open space is a
converter that is deterministic, works in front of any closed API model, and is
measured for accuracy per token.

- **Redundancy is real.** [TimeChat-Online](https://arxiv.org/abs/2504.17343) dropped
  82.8% of video tokens and kept 98% of accuracy on StreamingBench.
- **Others are already cutting tokens.** Google's
  [agentic video mode](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-agentic-video-in-gemini/)
  (September 2026) reports up to 88% fewer tokens. An open-source tool,
  [claude-real-video](https://github.com/HUANGCHIHHUNGLeo/claude-real-video), already
  sends scene-change frames plus a transcript.
- **Not found in this search:** a fully deterministic, question-independent converter
  with published accuracy-per-token results on standard benchmarks.

## What prior work shows

Seven lines of work bear on the idea. Each removes a large share of video tokens, and
each leaves part of the question open.

| Approach | Key example and result | Limit for this project |
| --- | --- | --- |
| Token pruning inside the model | [TimeChat-Online](https://arxiv.org/abs/2504.17343): 82.8% of tokens dropped, 98% of accuracy kept | Needs access to model internals, so it cannot sit in front of a closed API |
| Frame selection before the model | [FOCUS](https://arxiv.org/abs/2510.27280): accuracy gains while processing under 2% of frames | Picks frames per question with a neural scorer, so output is not reusable |
| Codec signals (motion vectors, residuals) | [CoPE-VideoLM](https://arxiv.org/abs/2602.13191): up to 93% fewer tokens; evaluated on 14 benchmarks | Requires training new encoders into the model |
| Video recast as images or text | [IG-VLM](https://arxiv.org/abs/2403.18406) (frame grid), [NumPro](https://arxiv.org/abs/2411.10332) (numbered frames), [LLoVi](https://arxiv.org/abs/2312.17235) (captions) | Fixed layouts with no token-budget optimisation |
| Provider features | [Gemini agentic video](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-agentic-video-in-gemini/): up to 88% fewer tokens | The model chooses what to view per question; one vendor; extra round trips on short clips |
| Codecs for machines | [MPEG Video Coding for Machines](https://arxiv.org/abs/2512.10230) | Targets bitrate for detection-type tasks, not LLM tokens |
| Practical tools | [claude-real-video](https://github.com/HUANGCHIHHUNGLeo/claude-real-video): scene detection, de-duplication, transcript | No accuracy benchmark; determinism not specified |

One caution for evaluation: [TempCore](https://arxiv.org/abs/2509.01167) found only
5.5% to 31% of questions in six common benchmarks are temporally sensitive. A converter
can look good simply because most questions do not depend on which frames are shown.

## The gap

Three things did not turn up in this search, and together they define the project.

1. **Black-box and deterministic together.** The strongest methods need model
   internals, training, or a neural scorer. A converter built only on classical signals
   can sit in front of any API model and give identical output every run.
2. **Measured accuracy per token.** claude-real-video reports estimated tokens for
   single clips, but no answer-quality benchmark.
3. **Motion without retraining.** Codec methods use motion vectors inside the model,
   through trained encoders or token-level access. Drawing motion or changed regions as
   plain pixels for an unmodified model appears untested.

Determinism also pays off in practice. Identical output can be cached once per video
and reused for every question, and results can be audited and reproduced.

## Proposed design

The converter turns a video into a small bundle of labelled images plus a text
manifest, sized to a token budget. Every stage is fixed arithmetic, so the same input
and settings always give the same bundle.

1. **Canonical decode.** Pinned software decoder, bit-exact flags, integer-only maths.
2. **Change signal.** Per-frame difference on a coarse brightness grid, plus codec
   frame types and motion vectors where available.
3. **Segment.** Cut at shot changes and wherever accumulated change passes a threshold.
4. **Select under a budget.** Sample at equal steps of accumulated change, not equal
   steps of time, with a maximum gap. Break ties by frame index.
5. **Send only what changed.** One full frame per shot, then crops of the regions that
   changed.
6. **Pack and label.** Tile frames into sheets aligned to the model's patch grid, with
   frame numbers burned in.
7. **Manifest.** Timestamps, segment table, embedded subtitles and an output hash.

Token pricing differs by provider, so the converter takes a target profile. Claude
charges one token per 28x28-pixel patch
([vision docs](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates)).
A 640x360 frame costs 299 tokens, so an hour at one frame per second is about 1.08
million tokens. Gemini's static mode charges a fixed 66 tokens per frame at low
resolution
([video docs](https://ai.google.dev/gemini-api/docs/generate-content/video-understanding)),
about 238,000 an hour before audio.

Stages 5 and 6 are hypotheses. Whether an unmodified model reads change crops and dense
sheets well is one of the things the plan measures.

## Research plan

The plan tests one claim: a deterministic converter keeps most of the accuracy of
one-frame-per-second input at a fraction of the tokens. The proposed target is 95% of
accuracy at 25% of tokens or fewer.

**Questions**

- How much accuracy survives at 10%, 25% and 50% of the baseline token cost?
- Which stages earn their place?
- Where does it fail, especially on motion and timing questions?
- Does one bundle work across models from Anthropic, Google and OpenAI, and one open
  model?
- Is output identical across machines?

**Evaluation**

- Benchmarks: Video-MME, LongVideoBench, MLVU, EgoSchema and MVBench, plus the
  temporally sensitive TempCore subsets and a small set of screen recordings to build.
- Baselines: uniform sampling at several frame counts, Gemini static and agentic modes,
  claude-real-video, a plain image grid, and one question-aware selector.
- Metrics: accuracy, tokens as billed, accuracy per 1,000 tokens, converter speed, and
  hash-equality rate.

**Phases, about 13 weeks for one person (estimate)**

1. Weeks 1-2: measured token costs per provider and a determinism harness. Gate:
   identical decoded frames on two platforms.
2. Weeks 2-4: evaluation harness and baselines on a 300-question pilot.
3. Weeks 4-7: converter version 0 (stages 1-4, 6, 7). Gate: beats uniform sampling at
   equal tokens on the pilot.
4. Weeks 7-9: change crops, motion renderings and ablations.
5. Weeks 9-11: full benchmark runs, cross-model tests, failure analysis.
6. Weeks 11-13: two-level bundle for agents, write-up, release.

If the phase 3 gate fails, stop before paying for full runs and reassess.

## Risks and open questions

The main risk is that a question-independent converter has a ceiling that
question-aware methods do not.

- **Missed moments.** A fixed budget can skip the one moment a question needs. The
  planned answer is a two-level bundle: a small overview, then per-segment detail on
  request.
- **Motion loss.** [MaxInfo](https://arxiv.org/abs/2502.03183) found uniform sampling
  keeps a slight edge on fine-grained temporal tasks.
- **Weak signals.** Classical change measures cannot tell an important slide change
  from a camera pan. Dropping neural scorers buys determinism and may cost accuracy.
- **Crowded field.** Novelty has to come from determinism, portability across models
  and measurement, not from skipping redundant frames.
- **Open decision:** speech-to-text is not reliably bit-identical across hardware, so
  the plan keeps it outside the deterministic core and accepts embedded subtitles only.

## Full material and sources

Two companion files hold the detail: [`prior-work.md`](prior-work.md) (the full survey
with a gap table) and [`research-plan.md`](research-plan.md) (hypotheses, bundle
format, evaluation design, risks). This was a targeted search, not a systematic review,
and it did not cover screen-recording or GUI-agent work.

Further sources behind this summary:

- [A Survey of Token Compression for Efficient Multimodal LLMs](https://arxiv.org/abs/2507.20198), Shao et al., TMLR, January 2026
- [Why Is Video Still So Expensive?](https://huggingface.co/papers/2609.10355), Steunou et al., September 2026
- [Video Codec-Guided Training-Free Token Compression](https://arxiv.org/abs/2610.12959), Sheng, Liu and Chen, 2026
- [KTV: Keyframes and Key Tokens Selection](https://arxiv.org/abs/2602.03615), 2026
- [Gemini media resolution documentation](https://ai.google.dev/gemini-api/docs/media-resolution)
- [Recent Standard Development Activities on Video Coding for Machines](https://arxiv.org/abs/2105.12653), Gao et al., 2021
