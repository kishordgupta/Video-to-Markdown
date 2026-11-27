# agent-video-converter

Research project: a **deterministic** converter that turns a video into a compact,
agent-readable bundle (labelled images plus a text manifest), so an AI model spends
far fewer tokens to "watch" it than it would at a human frame rate.

**Status:** planning. No converter code yet. This repository currently holds the
prior-work survey, the research plan and a report summary (27 November 2026).

## Contents

| File | What it is |
| --- | --- |
| [`docs/report-summary.md`](docs/report-summary.md) | Two-page summary: findings, gap, design, plan, risks |
| [`docs/prior-work.md`](docs/prior-work.md) | Survey of prior studies and tools, with links and a gap analysis |
| [`docs/research-plan.md`](docs/research-plan.md) | Hypotheses, converter design, bundle format, evaluation, phases, risks |

## The idea in three sentences

Video models today mostly sample frames on a clock (for example one frame per second)
and pay tokens for every frame, although most of those tokens repeat what the previous
frame already showed. A converter can instead spend tokens only where the picture
changes, and hand the model a small set of labelled images and a manifest. If the
converter uses only fixed, classical signal processing, the same input always gives the
same output, which makes results cacheable, auditable and reproducible.

## What is and is not established

- Established by prior work: most video tokens are redundant, and frame selection,
  token pruning and codec signals can each remove a large share of them.
- Not established: that a fully deterministic, question-independent converter placed in
  front of a closed API model keeps accuracy at a small token budget. That is the
  claim this project tests.

## Working name

`agent-video-converter` is a placeholder. Rename freely.
