# Results and how they are measured

[Back to the README](../README.md) · [All docs](README.md)

## Results so far

Three Creative Commons videos of 10 to 12 minutes, 151 multiple-choice questions about
what is on screen (kept only if models could not answer them without the video), and one
small local model, `gemma4:e4b`, answering from the frames. Each cell is questions right,
then tokens as that model counts them.

| Video | One frame a second | The app's default: 60 frames | 60 frames, evenly spaced | No frames |
| --- | --- | --- | --- | --- |
| Screen recording, 11:59, 50 questions | 32 · 86,284 | **35 · 7,258** (8%) | 32 · 7,254 | 17 · 107 |
| Whiteboard lecture, 10:22, 34 questions | 22 · 98,930 | **24 · 9,434** (10%) | 26 · 9,590 | 6 · 111 |
| Short film, 12:14, 67 questions | 54 · 69,142 | **37 · 5,605** (8%) | 43 · 5,701 | 18 · 113 |

- On the screen recording and the lecture, about a tenth of the tokens answered as many
  questions. On the lecture that is partly because this small model did worse with all
  622 frames than with 20.
- On the film, fewer frames lost answers: there the detail is between the frames.
- Picking frames by change did no better than spacing them evenly at the same count; the
  saving comes from sending fewer frames. Where the picture stays still it stops early:
  on the screen recording, 107 frames of a 150 limit scored as well as 150 evenly spaced
  ones, with 29% fewer tokens.
- Questions about order and timing stayed hard on every video.
- One model, three videos, 151 questions: a pilot, not a benchmark. Runs with three more
  local models (12B to 31B) and the first, unscreened question sets are in
  [`docs/handoff.md`](handoff.md).

## Token figures in the diagram

The diagram in the README uses these figures:

- Image tokens are Claude's published image formula applied to the three 10-12 minute
  test videos below (frames 644 pixels wide); text tokens are characters divided by four.
  They are estimates, not billed counts.
- The 65 tokens per description come from one 43-second clip converted with
  descriptions on.
- **Not measured yet:** a frontier model answering from these files, and whether the
  descriptions let it open fewer frames. What has been measured is below, with a small
  local model answering.

## Measuring it

[`bench/`](../bench/) asks a local vision model multiple-choice questions about a video from
a bundle's frames, scores the answers, and compares runs. It needs an Ollama server, like
the model layer:

```
bench/harness.py run out/ bench/questions/tos.json -o bench/results/my-run.json --model gemma4:e4b
bench/harness.py run --no-frames bench/questions/tos.json -o bench/results/control.json --model gemma4:e4b
bench/harness.py extend bench/results/my-run.json --re-ask 1024   # ask cut-off replies of a stored run again
bench/harness.py report bench/results/*.json        # accuracy table and paired McNemar tests
bench/harness.py compare my-run.json my-rerun.json  # answers that differ between unchanged reruns
bench/screen.py run POOL.json -o SCREEN.json --model gemma4:e4b      # blind, four option rotations
bench/screen.py select POOL.json SCREEN-*.json -o QUESTIONS.json     # drop what models answer blind
```

It sends every kept frame with its time, then one question at a time, so a server that
caches the prompt prefix answers each question after the first in about a second. The
result file records the model, its digest, every reply, the bundle's hash, and how much
of the model the server held in GPU memory while it ran.

A reply gets 64 tokens. One that uses them all without a letter at its start (a model
that explains before it answers) is asked again with 1024; `extend` does the same for a
stored result file. The report counts the replies that name no letter as abstained
(the model declines), cut off or unparsed, and gives a guess-adjusted score that credits
each of them with the quarter a guess would have earned.
