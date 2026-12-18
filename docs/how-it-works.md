# How it works

[Back to the README](../README.md) · [All docs](README.md)

**The idea in three sentences.** Video models today mostly sample frames on a clock (for
example one frame per second) and pay tokens for every frame, although most of those
tokens repeat what the previous frame already showed. A converter can instead spend
tokens only where the picture changes, and hand the model a small set of labelled images
and a manifest. If the converter uses only fixed, classical signal processing, the same
input always gives the same output, which makes results cacheable, auditable and
reproducible.

**What is and is not established.**

- Established by prior work: most video tokens are redundant, and frame selection,
  token pruning and codec signals can each remove a large share of them.
- Not established: that a fully deterministic, question-independent converter placed in
  front of a closed API model keeps accuracy at a small token budget. That is the
  claim this project tests.

**Choosing frames.** The video is examined at 4 frames per second on a 64x36 brightness
grid. A new stretch starts when the picture differs enough from the first frame of the
current stretch; each stretch keeps its calmest frame. A stretch in which the picture
keeps moving is also cut every `--max-gap-seconds` (default 30), so no moving minute of
video is left without a frame; a static stretch is not cut, so a long still slide stays
one frame. If that gives more frames than `--max-frames`, the threshold is raised in
fixed steps until it fits and then bisected down to the lowest value that still fits; if
the time limit alone makes too many frames, it is doubled. The manifest records why each
frame was kept (`change`, `time` or `start`).

**Other rules.** `--rule equal-change` caps each frame's change at the cut threshold, sums
it over the video, and splits the sum into equal shares with one frame per share, under
the same time limit. On a film it spreads frames far more evenly over time than the
threshold rule and needs almost no time-forced frames, at the cost of a somewhat higher
pixel-level representation error; `tools/coverage.py` measures that error for any bundles
of the same video. `--rule uniform` keeps the middle frame of each of `--max-frames` equal
time shares, with no change analysis at all: it is the clock-based baseline the other two
rules are compared with, at the same frame count and so the same image tokens.

**Same video, same file.** Every step is fixed integer arithmetic on decoded frames, with
ties broken by frame index, so the same input, settings and tool versions give the same
bundle and the same hash; `verify` re-runs the analysis and compares. Anything a model
writes (frame descriptions, YouTube's speech-recognition captions) goes in a labelled
section outside that hash.

**Captions.** Subtitles already in the file (or a `--subs` sidecar) are placed under the
stretch they start in. No speech recognition is run.

## Known limits

- Tested on one synthetic clip, one film, one screencast and one lecture. Thresholds are
  first guesses; only the time limit and the threshold search have been adjusted from
  real video.
- Continuous motion is capped at one frame per second, so it saves nothing there.
- When the frame limit binds, a slide that builds up may be shown mid-build, and a frame
  forced by the time limit is the calmest frame of its window, not the most informative.
- "Shot" numbers are approximate; a large on-screen change can count as a new shot.
- The motion label is a whole-frame mean, so a small moving element on a static
  background reads as "minor change" or "still".
- Identical output across runs and decoder thread counts was confirmed on one machine
  (ffmpeg 8.1.3 static build). Other machines and ffmpeg builds are untested.
- Frame labels are in file names and the Markdown, not drawn on the images.
- There is no speech-to-text: a video without subtitles or YouTube captions gets no
  spoken words.
