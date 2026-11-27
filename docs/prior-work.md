# Prior work: making video cheap for AI models to read

Survey date: 27 November 2026. Scope: methods and tools that reduce the tokens a
language model spends on video, with attention to anything deterministic,
question-independent, or usable in front of a closed API model.

This is a targeted search, not a systematic review. Entries marked *(abstract only)*
were read at abstract or search-snippet level; their details should be checked before
they are cited in a paper. Numbers are quoted from the linked sources.

## 1. Summary

1. **The premise holds.** Several independent results show most video tokens are
   redundant for a model. Clock-based sampling (for example one frame per second) is a
   convenience, not a requirement.
2. **The idea of skipping redundant frames is not new.** It exists as academic methods,
   as a provider feature (Gemini's agentic mode) and as open-source tools.
3. **The strongest methods are not deterministic black-box converters.** They need
   model internals, extra training, a neural scorer, or the question in advance.
4. **The gap** is a converter that is (a) deterministic, (b) independent of the question,
   (c) placed in front of any API model, and (d) evaluated for accuracy per token on
   standard benchmarks. No source found here does all four.

## 2. How video reaches a model today

| Provider | How video is consumed | Token cost | Source |
| --- | --- | --- | --- |
| Gemini (static mode) | Sampled at 1 frame per second by default; the rate can be changed | 66 tokens per frame at low media resolution, 258 otherwise; audio 32 tokens per second; about 100 or 300 tokens per second in total | [Gemini video docs](https://ai.google.dev/gemini-api/docs/generate-content/video-understanding) |
| Gemini 3 and later | Same sampling; per-item media resolution | 70 tokens per frame at low or medium, 280 at high; audio 25 tokens per second | [Gemini media resolution docs](https://ai.google.dev/gemini-api/docs/media-resolution) |
| Gemini (agentic mode, from 1 Sep 2026) | Model searches transcript, frames and audio, then inspects chosen segments | Up to 88% fewer tokens than static mode on Google's benchmarks | [Google announcement](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-agentic-video-in-gemini/) |
| Claude | Takes images; third-party tool authors report it does not accept video files, so video is supplied as frames | One token per 28x28-pixel patch: `ceil(w/28) * ceil(h/28)`, capped at 1,568 tokens per image (standard tier) or 4,784 (high-resolution tier) | [Claude vision docs](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates) |

The two Gemini pages give slightly different per-frame figures (66/258 against 70/280)
for different model generations. Measure, do not assume.

Worked examples from those formulas (my arithmetic):

- Claude, 640x360 frame: 23 x 13 = 299 tokens. One hour at 1 frame per second:
  1,076,400 tokens.
- Claude, one 1456x819 sheet: 52 x 30 = 1,560 tokens. Tiled 4x4, that is 16 frames at
  about 97.5 tokens each (364x205 pixels per cell).
- Gemini static, one hour: 237,600 frame tokens at 66 per frame, 928,800 at 258 per
  frame, before audio.

Design consequence: Claude's cost follows pixel area, so savings come from fewer
frames, lower resolution where detail is not needed, and not resending unchanged
regions. Gemini's video cost is fixed per frame, so the lever is frame count. A
converter needs a per-model cost profile.

## 3. Evidence that most video tokens are redundant

| Finding | Source |
| --- | --- |
| Dropping 82.8% of video tokens kept 98% of accuracy on StreamingBench, with no question guidance; up to 97.5% could be dropped on long videos | [TimeChat-Online](https://arxiv.org/abs/2504.17343) (2025), [project page](https://timechat-online.github.io) |
| A training-free method kept 100.5% of relative accuracy at 25% token retention and 97.6% at 10% (LLaVA-OneVision, four benchmarks) | [Video Codec-Guided Training-Free Token Compression](https://arxiv.org/abs/2610.12959) (2026) |
| Up to 93% fewer tokens; reports matching or exceeding baselines across 14 benchmarks as keyframe density is varied | [CoPE-VideoLM](https://arxiv.org/abs/2602.13191) (2026) |
| Query-aware selection improved accuracy while processing under 2% of frames | [FOCUS](https://arxiv.org/abs/2510.27280) (ICLR 2026) |
| Going from 8 to 32 frames added over 5 points on Video-MME at 4x the tokens; 4x temporal pooling then cost only a modest drop | [NVILA](https://arxiv.org/abs/2412.04468) (2024) |
| One long-video test fell from 397,600 to 47,700 tokens per query while accuracy moved from 87.5% to 88.5% | Gemini agentic mode, as reported by [PPC Land](https://ppc.land/google-cuts-gemini-video-analysis-tokens-by-up-to-88-in-agentic-mode/) |

## 4. Families of prior work

### 4.1 Token compression inside the model

These methods prune or merge visual tokens after the vision encoder. They establish
how much redundancy exists, but they need access to the model's token stream.

| Work | What it does | Relevance |
| --- | --- | --- |
| [A Survey of Token Compression for Efficient Multimodal LLMs](https://arxiv.org/abs/2507.20198) (Shao et al., TMLR, Jan 2026) | Describes itself as the first structured survey of token compression across image, video and audio | Map of the field; start here |
| [Why Is Video Still So Expensive?](https://huggingface.co/papers/2609.10355) (Steunou et al., Sep 2026) *(abstract only)* | Survey of inference efficiency by pipeline stage: frame sampling, encoding, connector-level reduction, LLM side | Names standardised evaluation as an open gap |
| [TimeChat-Online](https://arxiv.org/abs/2504.17343) (2025) | Differential Token Drop: keeps only tokens that changed between frames | Closest in spirit to "send only what changed", but inside the model |
| [FastVID](https://arxiv.org/abs/2503.11187) (2025) *(abstract only)* | Density-based pruning that preserves temporal and visual context | Shows temporal order must survive compression |
| [VQToken](https://arxiv.org/abs/2503.16980) (2025) *(abstract only)* | Represents a whole video with a minimal set of discrete tokens | Extreme end of the trade-off |
| [NVILA](https://arxiv.org/abs/2412.04468) (2024) | "Scale then compress": more frames, then temporal pooling | Evidence that frames are worth more than tokens per frame |

### 4.2 Frame selection before the model

These choose which frames to send. Most are training-free and model-agnostic, which
makes them the natural baselines. Most are also conditioned on the question and use a
neural scorer such as CLIP, so their output cannot be cached across questions.

| Work | Question-aware? | What it does |
| --- | --- | --- |
| [mDP3](https://arxiv.org/abs/2501.02885) (2025) | Yes | List-wise selection with determinantal point processes and dynamic programming, scored with SigLIP |
| [FOCUS](https://arxiv.org/abs/2510.27280) (ICLR 2026) | Yes | Bandit formulation over clips; under 2% of frames processed |
| [MaxInfo](https://arxiv.org/abs/2502.03183) (2025) | No | Maximum-volume selection on CLIP frame embeddings; uniform sampling kept a slight edge on fine-grained temporal tasks |
| [KTV](https://arxiv.org/abs/2602.03615) (2026) | No (stage 1) | Clusters frame features for question-agnostic keyframes, then prunes tokens; 504 visual tokens for a 60-minute video |
| [Frame-Voyager](https://arxiv.org/abs/2410.03226) (2024) | Yes | Learns to query frames; 8 selected frames beat 16 uniform ones, and the gap narrows as frame count grows |
| [K-frames](https://arxiv.org/abs/2510.13891) (2025) *(abstract only)* | Yes | Scene-driven clip-to-frame prediction |
| [Q-Gate](https://arxiv.org/abs/2604.17422), [DAFS](https://arxiv.org/abs/2607.15689), [HypoKFS](https://arxiv.org/abs/2611.10609), [Evidential keyframe sampling](https://arxiv.org/abs/2604.01002) (all 2026) *(abstract only)* | Yes | Recent query-conditioned selectors; the area is very active |
| [TASKER](https://arxiv.org/abs/2606.29445) (ECCV 2026) *(abstract only)* | Yes | Keyframe extraction for both video QA and video-guided agent tasks |

MaxInfo and KTV are the nearest academic neighbours because they do not use the
question. Both still depend on neural embeddings, and KTV's second stage needs
model-internal token access.

### 4.3 Codec-domain methods

Video codecs already store "what moved" (motion vectors) and "what changed"
(residuals). These works feed those signals to the model instead of full frames. This
is the closest match to the intuition that a model does not need a human frame rate.

| Work | Needs training? | What it does |
| --- | --- | --- |
| [CoPE-VideoLM](https://arxiv.org/abs/2602.13191) (Stanford, Microsoft, ETH; NeurIPS 2026) | Yes | Sparse keyframes through the vision encoder; other frames become compact tokens from motion vectors and residuals. Up to 93% fewer tokens, up to 86% lower time to first token |
| [Video Codec-Guided Training-Free Token Compression](https://arxiv.org/abs/2610.12959) (Sheng, Liu, Chen; 2026) | No | Uses residuals to protect informative tokens and chained motion vectors to merge tokens across frames |
| [AdaCodec](https://arxiv.org/abs/2606.02569) (2026) *(abstract only)* | Yes | Full tokens only when a frame cannot be predicted from context; otherwise compact "P-tokens" |
| [RESUME](https://arxiv.org/abs/2609.39563) (2026) *(abstract only)* | Yes | Recurrent state updates from motion and residual signals |
| [HY-Himmel](https://arxiv.org/abs/2605.08158) (2026) *(abstract only)* | Yes | Separate semantic path (sparse keyframes) and motion path (motion-vector and residual maps) |
| CoViAR (earlier) | Yes | Separate CNNs on motion vectors and residuals, as described in CoPE-VideoLM's related work |

All of these act inside the model. None renders codec signals as ordinary pixels for an
unmodified API model.

### 4.4 Video recast as images or text for a general model

| Work | What it does | Relevance |
| --- | --- | --- |
| [IG-VLM](https://arxiv.org/abs/2403.18406) (IEEE Access, 2024) | Tiles sampled frames into one image grid; beat prior methods on 9 of 10 zero-shot video QA benchmarks | Direct precedent for contact sheets |
| [Grid-LOGAT](https://arxiv.org/abs/2505.24371) (2025) *(abstract only)* | Grid-based transcription; chose a 2x3 layout | Layout matters and should be swept |
| [NumPro](https://arxiv.org/abs/2411.10332) (CVPR 2025) | Overlays a frame number on each frame; improves temporal grounding without training | Direct precedent for burned-in labels |
| [LLoVi](https://arxiv.org/abs/2312.17235) (EMNLP 2024) | Captions short clips, then an LLM reasons over the captions; 50.3% on EgoSchema | Text-only route; loses visual detail and adds a second model |
| [Threading Keyframe with Narratives](https://arxiv.org/abs/2505.24158) (2025) *(abstract only)* | Interleaves keyframes with narrative text | Mixed image and text bundles |

### 4.5 Agentic and iterative exploration

| Work | What it does | Relevance |
| --- | --- | --- |
| [VideoAgent](https://wxh1996.github.io/VideoAgent-Website/) (Stanford, 2024) | An LLM iteratively requests more frames until it can answer | The model, not a fixed rule, decides what to view |
| [DrVideo](https://arxiv.org/abs/2406.12846) (2024) *(abstract only)* | Treats a long video as documents to retrieve from | Retrieval framing |
| [Gemini agentic video understanding](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-agentic-video-in-gemini/) (Sep 2026) | Built-in tool loop over transcript, frames and audio | Strongest commercial baseline. Google's docs recommend static mode for clips under 5 minutes and note agentic mode can add tokens and latency on short clips |

Agentic exploration is complementary. A deterministic converter can provide the fixed,
content-addressed index that an agent drills into.

### 4.6 Coding for machines

MPEG started Video Coding for Machines (VCM) in July 2019, and later Feature Coding
for Machines (FCM). Both aim to lower bitrate while preserving machine-vision task
accuracy such as detection, segmentation and tracking.
Sources: [Gao et al., 2021](https://arxiv.org/abs/2105.12653),
[Eimon et al., 2025](https://arxiv.org/abs/2512.10230).

The motivation is the same as this project's (machines, not people, are the viewers).
The objective differs: bits on a network link for specialised vision models, not tokens
in a language model's context.

### 4.7 Existing practical tools

| Tool | What it does | Limits |
| --- | --- | --- |
| [claude-real-video](https://github.com/HUANGCHIHHUNGLeo/claude-real-video) (MIT) | One ffmpeg pass for scene changes (default sensitivity 0.30) plus a density floor; sliding-window pixel-difference de-duplication; transcript from subtitles or Whisper; manifest; optional 3x3 contact sheets | README reports no answer-quality benchmark and no comparison against uniform sampling beyond single clips; does not state that output is bit-identical across machines |
| [video2ai](https://pypi.org/project/video2ai/) | ffmpeg frames at 1 per second, Whisper transcript, Apple Vision embeddings to pick distinctive frames | Neural embeddings; platform-specific |

claude-real-video is the nearest existing artefact to the proposed converter. It should
be both a baseline and a reference for engineering choices.

## 5. Evaluation caveats from the literature

- **Most benchmark questions do not depend on frame choice.**
  [TempCore](https://arxiv.org/abs/2509.01167) (Ok and Lee) found the temporally
  sensitive share is 5.5% (MVBench) to 31.0% (MLVU) across six benchmarks. In the same
  study an oracle frame choice beat uniform sampling by 20.5 points on LongVideoBench
  and 27.6 on Video-MME, so headroom exists on the questions that do depend on it.
- **Sampling protocol changes rankings.**
  [Frame Sampling Strategies Matter](https://arxiv.org/abs/2509.14769) showed model
  rankings shift once all models receive the same frames.
- **Frame count dominates.** [Meta-Video](https://arxiv.org/abs/2610.18535)
  *(abstract only)* reports the number of input frames has one of the largest effects on
  accuracy, so comparisons must be made at equal tokens.
- **Information-maximising selection can hurt motion questions.**
  [MaxInfo](https://arxiv.org/abs/2502.03183) reports uniform sampling keeps a slight
  advantage on fine-grained temporal reasoning.

## 6. Gap analysis

| Property | Token pruning | Frame selectors | Codec methods | Gemini agentic | claude-real-video | Proposed |
| --- | --- | --- | --- | --- | --- | --- |
| Works with closed API models | No | Yes | No | Gemini only | Yes | Yes |
| No training | Mixed | Mostly | Mostly no | n/a | Yes | Yes |
| Independent of the question | Mixed | Mostly no | Yes | No | Yes | Yes |
| No neural model in the converter | No | Mostly no | No | No | Yes (without Whisper) | Yes |
| Bit-exact output specified | No | No | No | No | No | Yes |
| Accuracy per token published | Yes | Yes | Yes | Yes | No | Planned |
| Motion carried without full frames | Some | No | Yes | n/a | No | To test |

The "Proposed" column is a target, not a result.

## 7. What this search did not cover

- Patents and non-English literature.
- Robotics and autonomous-driving perception stacks.
- Screen-recording and GUI-agent work, which deserves its own pass because screen
  video is highly static and is the most likely input for coding agents.
- Papers published after 27 November 2026.
