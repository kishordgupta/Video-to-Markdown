#!/usr/bin/env python3
"""bench/harness.py: ask a vision model multiple-choice questions about a video, given a
v2md bundle, and score the answers. This is the Phase 2 question harness of the research
plan (section 8): selection rules are compared at equal tokens by what a model can
answer, not by pixels.

    bench/harness.py run BUNDLE QUESTIONS.json -o RESULT.json --model qwen3.5:9b
    bench/harness.py run --no-frames QUESTIONS.json -o RESULT.json --model qwen3.5:9b
    bench/harness.py extend RESULT.json --re-ask 1024
    bench/harness.py report RESULT.json [RESULT.json ...]
    bench/harness.py compare RESULT.json RERUN.json [RERUN.json ...]

`run` sends every kept frame of the bundle, in time order, with each frame's time, then
one question at a time with four lettered options, and keeps the model's reply. The
frames and their times are the same prefix for every question, so an Ollama server can
reuse its prompt cache after the first question. `--no-frames` asks the same questions
without any picture: that measures what the model knows or guesses without the video.

`report` prints accuracy with a 95% Wilson interval, overall and for temporal and
non-temporal questions, and compares runs that answered the same questions with the same
model by McNemar's exact test (paired, two-sided).

A reply is read in this order: a letter at its start ("C", "(C)", "C. PROBLEM 2"); else
a letter alone on its last line; else the last stated answer ("the answer is C",
"correct option: C"); else a final "option C" at its very end. A reply with none of these
is "cut off" when it reached the reply budget, an abstention when the model stopped by
itself and said the frames do not show the answer ("cannot", "do not show", "none of the
options", ...), and unparsed otherwise. All three score as wrong; the report also gives a
guess-adjusted score that counts each of them as a quarter right.

The reply budget is small (`--num-predict`, default 64), because most replies are one
letter. A reply that reaches it without a letter at its start is asked again at once with
`--re-ask` tokens (default 1024). Decoding is greedy, so the longer reply nearly always
begins with the shorter one, and a reply that starts with a letter keeps that letter
however long it would run: the run reads every reply as a single run with the larger
budget would. Greedy decoding is not bit-exact across calls that meet the server's
prompt cache in different states, though: a near-tie between two tokens can go the other
way, and the result then keeps the first reply and where the two part. (An unchanged
rerun, which meets the cache in the same states, reproduced every reply on the GPU server.) `extend` does the same afterwards for a stored result file.
`report` reads every stored reply again with the current rules, so runs made by older
versions are scored the same way, and says when that changes a stored answer.

`compare` sets side by side runs that should be the same: a run and its unchanged reruns
(same questions, bundle, model build and options). For every pair it counts the replies
that are identical, that only run longer in one of them, and that part, and the answers
that flip. A run records where the server held the model while it ran (`placement`: the
model's size and how much of it sat in GPU memory, from Ollama's /api/ps, noted at the
first question and again whenever it changes), and each reply the time the server spent
loading the model for it (`load_ms`), so a reload in mid-run shows.

Standard library only. Needs an Ollama server with a vision model. Everything a model
writes stays in the result file, with the model's name and digest; nothing here touches
the deterministic bundle.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import itertools
import json
import math
import os
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import model_layer  # noqa: E402

VERSION = "0.4.0"
LETTERS = "ABCD"

PREAMBLE_FRAMES = (
    "Below are {n} still frames from a video that is {dur} long, shown in time order. "
    "{times}\n\n"
    "Answer the question using these frames and their times. "
    "Reply with the letter of the best option and nothing else.\n\n")
PREAMBLE_NONE = (
    "The question is about a video that is {dur} long. You are not shown any of it; answer "
    "from what you know, or guess. Reply with the letter of the best option and nothing "
    "else.\n\n")

# A letter at the very start of the reply, after any punctuation or markup.
START = re.compile(r"^\W*([A-D])(?![A-Za-z])")
# "... so the director of photography is Joris Kerbosch.\n\nB": a letter alone on the last line.
LAST = re.compile(r"\n[ \t]*[(*]*([A-D])[)*.]*\s*$")
# "the answer is C", "correct option: C", "best choice would be (C)": the last one counts.
STATED = re.compile(r"(?i:\b(?:answer|option|choice))\s*(?:(?i:is|would be)\s*:?|:)\s*[(*]*([A-D])(?![A-Za-z])")
# "... which matches option C." at the very end of the reply.
FINAL = re.compile(r"(?i:\b(?:answer|option|choice))\s*[(*]*([A-D])[)*]*\s*[.!]?\s*$")
# A reply that declines: the model says it cannot see or tell the answer.
ABSTAIN = re.compile(
    r"(?i)\b(?:cannot|can't|can not|unable|impossible|not possible|sorry|"
    r"(?:do|does) not (?:have access|contain|show|include|appear)|"
    r"not (?:visible|shown|listed|explicitly listed|enough|clear|determinable)|"
    r"no (?:visual )?(?:evidence|information)|insufficient|"
    r"none of the (?:provided |given |listed )?options)")


def clock(ms: int) -> str:
    tenths = (ms + 50) // 100
    return f"{tenths // 600}:{tenths // 10 % 60:02d}.{tenths % 10}"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_reply(text: str) -> tuple[str | None, str]:
    """The letter a reply chooses, and how it was read: "letter", "last line", "stated",
    "final", "abstain" (no letter, and the reply declines) or "none"."""
    t = text.strip()
    m = START.match(t)
    if m:
        return m.group(1), "letter"
    m = LAST.search(t)
    if m:
        return m.group(1), "last line"
    found = STATED.findall(t)
    if found:
        return found[-1], "stated"
    m = FINAL.search(t)
    if m:
        return m.group(1), "final"
    if ABSTAIN.search(t):
        return None, "abstain"
    return None, "none"


def parse_letter(text: str) -> str | None:
    return parse_reply(text)[0]


def read_reply(text: str, done_reason: str | None) -> tuple[str | None, str]:
    """parse_reply, except that a reply with no answer that reached the reply budget is
    "cut off", whatever it says."""
    pred, how = parse_reply(text)
    if pred is None and done_reason == "length":
        how = "cut off"
    return pred, how


def needs_more(text: str, done_reason: str | None) -> bool:
    """A reply that reached the budget can still change its answer, unless it starts with
    a letter."""
    return done_reason == "length" and parse_reply(text)[1] != "letter"


def question_block(q: dict) -> str:
    lines = [f"Question: {q['q']}"]
    for letter, option in zip(LETTERS, q["options"]):
        lines.append(f"{letter}. {option}")
    lines.append("Answer:")
    return "\n".join(lines)


def chat(host: str, model: str, prompt: str, images: list[str], options: dict,
         timeout: float) -> dict:
    msg = {"role": "user", "content": prompt}
    if images:
        msg["images"] = images
    payload = {"model": model, "messages": [msg], "stream": False, "think": False,
               "keep_alive": "30m", "options": options}
    try:
        r = model_layer.api(host, "/api/chat", payload, timeout)
    except RuntimeError as e:
        if "think" not in str(e):
            raise
        payload.pop("think")          # model without a thinking switch
        r = model_layer.api(host, "/api/chat", payload, timeout)
    m = r.get("message", {})
    return {
        "text": m.get("content", ""),
        "prompt_tokens": r.get("prompt_eval_count"),
        "output_tokens": r.get("eval_count"),
        "prompt_ms": (r.get("prompt_eval_duration") or 0) // 1_000_000,
        "total_ms": (r.get("total_duration") or 0) // 1_000_000,
        "load_ms": (r.get("load_duration") or 0) // 1_000_000,
        "done_reason": r.get("done_reason"),
    }


def placement(host: str, model: str) -> dict:
    """Where the server holds the model now: its size in memory and how much of that is in
    GPU memory (Ollama's /api/ps). The sizes are None when the model is not loaded."""
    try:
        loaded = model_layer.api(host, "/api/ps").get("models", [])
    except RuntimeError:
        loaded = []
    m = next((m for m in loaded if model in (m.get("name"), m.get("model"))), {})
    return {"size": m.get("size"), "size_vram": m.get("size_vram"),
            "context_length": m.get("context_length")}


def note_placement(log: list, host: str, model: str, qid: str) -> None:
    """Add the model's placement to log, from question qid on, if it differs from the last
    one noted."""
    now = placement(host, model)
    if not log or {k: v for k, v in log[-1].items() if k != "from"} != now:
        log.append({"from": qid, **now})


# ---------------------------------------------------------------- run

def load_bundle(bundle: Path) -> tuple[dict, list[str], str]:
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    frames = manifest["frames"]
    images = [base64.b64encode((bundle / f["file"]).read_bytes()).decode() for f in frames]
    times = ", ".join(f"frame {k} at {clock(f['frame_ms'])}" for k, f in enumerate(frames, 1))
    return manifest, images, "Frame times: " + times + "."


def prompt_parts(qset: dict, bundle: Path | None) -> tuple[str, list[str], dict]:
    """The text before each question, the images, and what the result records about the
    bundle."""
    dur = clock(int(qset["duration_s"]) * 1000)
    if bundle is None:
        return PREAMBLE_NONE.format(dur=dur), [], {"bundle": None}
    manifest, images, times = load_bundle(bundle)
    est = manifest.get("token_estimate") or {}
    info = {
        "bundle": str(bundle),
        "bundle_sha256": manifest["bundle_sha256"],
        "converter": manifest["converter"],
        "selection": manifest.get("selection", "threshold"),
        "max_frames": manifest["settings"]["max_frames"],
        "frames": len(images),
        "frame_size": manifest["output_size"],
        "image_tokens_claude": est.get("image_tokens_if_all_opened"),
        "source_sha256": manifest["source"]["sha256"],
    }
    if qset.get("source_sha256") and qset["source_sha256"] != manifest["source"]["sha256"]:
        print("warning: the questions were written for a different video file "
              f"({qset['source_sha256'][:12]} vs {manifest['source']['sha256'][:12]})",
              file=sys.stderr)
    return PREAMBLE_FRAMES.format(n=len(images), dur=dur, times=times), images, info


def ask_again(host: str, model: str, prompt: str, images: list[str], options: dict,
              timeout: float, first: dict, re_ask: int) -> dict:
    """Ask once more with a larger budget a question whose reply reached the first one.
    Returns the new reply and a record of the re-ask."""
    t0 = time.monotonic()
    r = chat(host, model, prompt, images, {**options, "num_predict": re_ask}, timeout)
    same = r["text"].startswith(first["text"])
    r["re_asked"] = {
        "num_predict": re_ask,
        "first_output_tokens": first["output_tokens"],
        "starts_with_first": same,
        "seconds": round(time.monotonic() - t0, 2),
    }
    if not same:
        # Greedy decoding is not bit-exact across calls: a near-tie between two tokens can
        # go the other way. Keep the first reply and where the two part.
        r["re_asked"]["diverges_at_char"] = len(os.path.commonprefix([r["text"], first["text"]]))
        r["re_asked"]["first_reply"] = first["text"]
    return r


def run(args: argparse.Namespace) -> int:
    qpath = Path(args.questions)
    qset = json.loads(qpath.read_text(encoding="utf-8"))
    questions = qset["questions"]
    if args.ids:
        wanted = set(args.ids.split(","))
        questions = [q for q in questions if q["id"] in wanted]
    if args.limit:
        questions = questions[: args.limit]
    preamble, images, bundle_info = prompt_parts(
        qset, None if args.no_frames else Path(args.bundle))

    if args.dry_run:
        print(preamble + question_block(questions[0]))
        return 0

    record = model_layer.model_record(args.host, args.model)
    options = {"temperature": 0, "seed": args.seed, "num_predict": args.num_predict,
               "num_ctx": args.num_ctx}
    started = datetime.now(timezone.utc)
    results, placements = [], []
    for k, q in enumerate(questions, 1):
        prompt = preamble + question_block(q)
        t0 = time.monotonic()
        r = chat(args.host, args.model, prompt, images, options, args.timeout)
        if k == 1 and r["prompt_tokens"] and r["prompt_tokens"] >= args.num_ctx * 95 // 100:
            raise SystemExit(f"prompt used {r['prompt_tokens']} of {args.num_ctx} context "
                             "tokens: the server may have dropped frames. Raise --num-ctx.")
        if args.re_ask > args.num_predict and needs_more(r["text"], r["done_reason"]):
            r = ask_again(args.host, args.model, prompt, images, options, args.timeout,
                          r, args.re_ask)
            if not r["re_asked"]["starts_with_first"]:
                print(f"warning: {q['id']}: the longer reply does not begin with the "
                      "shorter one", file=sys.stderr)
        seconds = round(time.monotonic() - t0, 2)
        note_placement(placements, args.host, args.model, q["id"])
        pred, how = read_reply(r["text"], r["done_reason"])
        ok = pred == q["answer"]
        row = {
            "id": q["id"], "temporal": bool(q["temporal"]), "answer": q["answer"],
            "pred": pred, "read_as": how, "correct": ok, "reply": r["text"],
            "prompt_tokens": r["prompt_tokens"], "output_tokens": r["output_tokens"],
            "prompt_ms": r["prompt_ms"], "total_ms": r["total_ms"], "load_ms": r["load_ms"],
            "seconds": seconds, "done_reason": r["done_reason"],
        }
        if "re_asked" in r:
            row["re_asked"] = r["re_asked"]
        results.append(row)
        if not args.quiet:
            mark = "ok " if ok else ("?? " if pred is None else "x  ")
            print(f"{mark}{q['id']} {pred or '-'}/{q['answer']} {seconds:6.1f}s "
                  f"prompt {r['prompt_tokens']} out {r['output_tokens']} "
                  f"{r['text'].strip()[:60]!r}", file=sys.stderr)
    finished = datetime.now(timezone.utc)

    out = {
        "harness": f"bench/harness.py {VERSION}",
        "started": started.isoformat(timespec="seconds"),
        "finished": finished.isoformat(timespec="seconds"),
        "model": record,
        "options": options,
        "re_ask_num_predict": args.re_ask if args.re_ask > args.num_predict else None,
        "questions_file": str(qpath),
        "questions_sha256": sha256_file(qpath),
        "video": qset.get("video"),
        "n_questions": len(results),
        "placement": placements,
        **bundle_info,
        "summary": summarise(results),
        "results": results,
    }
    write_result(Path(args.out), out)
    return 0


def extend(args: argparse.Namespace) -> int:
    """Ask again, with a larger budget, the questions of a stored run whose reply reached
    the run's budget without a letter at its start. The questions file, the bundle and
    the model build must be the ones the run used. A longer reply that does not begin with
    the stored one stops the run with nothing written, unless --keep-divergent is given;
    then it is kept, with the stored reply and the point where the two part."""
    path = Path(args.result)
    d = json.loads(path.read_text(encoding="utf-8"))
    qpath = Path(args.questions or d["questions_file"])
    if sha256_file(qpath) != d["questions_sha256"]:
        raise SystemExit(f"{qpath} is not the questions file {path} was run on")
    qset = json.loads(qpath.read_text(encoding="utf-8"))
    by_id = {q["id"]: q for q in qset["questions"]}
    bundle = Path(args.bundle or d["bundle"]) if d.get("bundle") else None
    preamble, images, info = prompt_parts(qset, bundle)
    if bundle is not None and info["bundle_sha256"] != d["bundle_sha256"]:
        raise SystemExit(f"{bundle} is not the bundle {path} was run on")
    model = d["model"]["name"]
    if model_layer.model_record(args.host, model).get("digest") != d["model"].get("digest"):
        raise SystemExit(f"the server's {model} is not the build {path} was run with")
    options = d["options"]
    todo = [r for r in d["results"] if needs_more(r["reply"], r.get("done_reason"))
            and r.get("re_asked", {}).get("num_predict", 0) < args.re_ask]
    if args.re_ask <= options["num_predict"]:
        raise SystemExit(f"--re-ask must exceed the run's budget of {options['num_predict']}")
    placements = []
    for r in todo:
        prompt = preamble + question_block(by_id[r["id"]])
        first = {"text": r["reply"], "output_tokens": r["output_tokens"]}
        n = ask_again(args.host, model, prompt, images, options, args.timeout, first,
                      args.re_ask)
        if not n["re_asked"]["starts_with_first"]:
            msg = (f"{path}: {r['id']}: the longer reply does not begin with the stored one "
                   f"(they part at character {n['re_asked']['diverges_at_char']})")
            if not args.keep_divergent:
                raise SystemExit(f"{msg}; nothing written (see --keep-divergent).\n"
                                 f"stored: {r['reply']!r}\nnew:    {n['text']!r}")
            print(f"warning: {msg}; kept", file=sys.stderr)
        r["reply"], r["output_tokens"], r["done_reason"] = (
            n["text"], n["output_tokens"], n["done_reason"])
        r["re_asked"] = n["re_asked"]
        note_placement(placements, args.host, model, r["id"])
        r["pred"], r["read_as"] = read_reply(r["reply"], r["done_reason"])
        r["correct"] = r["pred"] == r["answer"]
        if not args.quiet:
            print(f"{r['id']} {r['pred'] or '-'}/{r['answer']} {r['read_as']} "
                  f"out {n['output_tokens']} {n['re_asked']['seconds']:.1f}s", file=sys.stderr)
    d["re_ask_num_predict"] = args.re_ask
    d["extended"] = {"harness": f"bench/harness.py {VERSION}",
                     "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "re_asked": [r["id"] for r in todo], "placement": placements}
    for r in d["results"]:          # read every reply with the current rules
        r["pred"], r["read_as"] = read_reply(r["reply"], r.get("done_reason"))
        r["correct"] = r["pred"] == r["answer"]
    d["summary"] = summarise(d["results"])
    write_result(Path(args.out) if args.out else path, d)
    return 0


def write_result(path: Path, out: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    s = out["summary"]
    print(f"{path}: {s['correct']}/{s['n']} correct ({s['accuracy']:.0%}); "
          f"temporal {s['temporal']['correct']}/{s['temporal']['n']}, "
          f"non-temporal {s['non_temporal']['correct']}/{s['non_temporal']['n']}; "
          f"{s['abstained']} abstained, {s['cut_off']} cut off, {s['unparsed']} unparsed; "
          f"{s['seconds_total']:.0f} s")


def summarise(results: list[dict]) -> dict:
    def part(rows: list[dict]) -> dict:
        n, k = len(rows), sum(r["correct"] for r in rows)
        lo, hi = wilson(k, n)
        return {"n": n, "correct": k, "accuracy": k / n if n else None,
                "ci95": [round(lo, 3), round(hi, 3)]}
    tokens = [r["prompt_tokens"] for r in results if r["prompt_tokens"]]
    unanswered = sum(r["pred"] is None for r in results)
    return {
        **part(results),
        "temporal": part([r for r in results if r["temporal"]]),
        "non_temporal": part([r for r in results if not r["temporal"]]),
        "abstained": sum(r.get("read_as") == "abstain" for r in results),
        "cut_off": sum(r.get("read_as") == "cut off" for r in results),
        "unparsed": sum(r["pred"] is None and r.get("read_as") not in ("abstain", "cut off")
                        for r in results),
        "guess_adjusted": sum(r["correct"] for r in results) + unanswered / 4,
        "re_asked": sum("re_asked" in r for r in results),
        "prompt_tokens_first": tokens[0] if tokens else None,
        "prompt_tokens_later_median": int(statistics.median(tokens[1:])) if len(tokens) > 1 else None,
        "seconds_total": round(sum(r["seconds"] for r in results), 1),
        "seconds_per_question_median": round(statistics.median(r["seconds"] for r in results), 2) if results else None,
    }


# ---------------------------------------------------------------- statistics

def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson score interval for k successes in n trials."""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - half) / denom, (centre + half) / denom


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar test on the discordant pairs: b questions only the first
    run got right, c only the second. Under the null each discordant pair is a fair coin."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


# ---------------------------------------------------------------- report

def fmt(part: dict) -> str:
    if not part["n"]:
        return "-"
    lo, hi = part["ci95"]
    return f"{part['correct']}/{part['n']} {part['accuracy']:.0%} [{lo:.0%}-{hi:.0%}]"


def rescore(d: dict) -> list[str]:
    """Read every reply of a run again with the current rules; return the ids whose
    stored answer changes."""
    changed = []
    for r in d["results"]:
        pred, how = read_reply(r["reply"], r.get("done_reason"))
        if pred != r["pred"]:
            changed.append(r["id"])
        r["pred"], r["read_as"], r["correct"] = pred, how, pred == r["answer"]
    d["summary"] = summarise(d["results"])
    return changed


def report(args: argparse.Namespace) -> int:
    runs, notes, short, unmatched = [], [], [], []
    for p in args.results:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        d["_file"] = p
        changed = rescore(d)
        if changed:
            notes.append(f"{p}: {', '.join(changed)}")
        open_ = [r["id"] for r in d["results"]
                 if "re_asked" not in r and needs_more(r["reply"], r.get("done_reason"))]
        if open_:
            short.append(f"{p}: {', '.join(open_)}")
        bad = [f"{r['id']} (from character {r['re_asked'].get('diverges_at_char', '?')})"
               for r in d["results"]
               if r.get("re_asked") and not r["re_asked"]["starts_with_first"]]
        if bad:
            unmatched.append(f"{p}: {', '.join(bad)}")
        runs.append(d)
    if notes:
        print("Answers read differently from the stored ones (scored here by the current "
              "rules): " + "; ".join(notes) + "\n")
    if short:
        print("Replies that reached the budget without a letter at their start and were not "
              "asked again, so their answer could still change (see `extend`): "
              + "; ".join(short) + "\n")
    if unmatched:
        print("Re-asked replies that do not begin with the first reply (decoding is not "
              "bit-exact across calls; the longer reply is scored): "
              + "; ".join(unmatched) + "\n")
    runs.sort(key=lambda d: (d["model"]["name"], d.get("questions_file", ""),
                             d.get("frames") or 0, d.get("selection") or ""))
    print("| Model | Questions | Selection | Frames | Image tokens | All | Guess-adjusted | "
          "Temporal | Non-temporal | Abstained | Cut off | Unparsed | Reply budget | s/question |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for d in runs:
        s = d["summary"]
        sel = d.get("selection") or "no frames"
        toks = d.get("image_tokens_claude")
        budget = str(d["options"].get("num_predict"))
        if d.get("re_ask_num_predict"):
            budget += f" → {d['re_ask_num_predict']} ({s['re_asked']})"
        ga = s["guess_adjusted"]
        print(f"| {d['model']['name']} | {Path(d['questions_file']).stem} | {sel} | "
              f"{d.get('frames') or 0} | {toks if toks is not None else 0:,} | "
              f"{fmt(s)} | {ga:g} {ga / s['n']:.0%} | {fmt(s['temporal'])} | "
              f"{fmt(s['non_temporal'])} | {s['abstained']} | {s['cut_off']} | "
              f"{s['unparsed']} | {budget} | {s['seconds_per_question_median']} |")
    print()
    print("Guess-adjusted counts each reply with no answer as a quarter right, what a guess "
          "among four options scores on average. Abstained: the model stopped without "
          "choosing and said the frames do not show the answer. Cut off: the reply reached "
          "the budget without choosing. Reply budget a → b (k): k replies reached a tokens "
          "without a letter at their start and were asked again with b.")

    if args.matrix:
        # One row per question, one column per run: which runs got it right.
        for qfile in sorted({d["questions_file"] for d in runs}):
            cols = [d for d in runs if d["questions_file"] == qfile]
            ids = [r["id"] for r in cols[0]["results"]]
            print()
            print(f"Per question, {Path(qfile).stem}: 1 right, . wrong, - not asked; "
                  "t marks a temporal question.")
            print()
            heads = [f"{d['model']['name']} {d.get('selection') or 'none'} {d.get('frames') or 0}" for d in cols]
            for k, h in enumerate(heads):
                print(f"  column {k + 1}: {h}")
            print()
            for qid in ids:
                first = next(r for r in cols[0]["results"] if r["id"] == qid)
                marks = []
                for d in cols:
                    r = next((r for r in d["results"] if r["id"] == qid), None)
                    marks.append("-" if r is None else ("1" if r["correct"] else "."))
                print(f"{qid} {'t' if first['temporal'] else ' '} {first['answer']}  " + " ".join(marks))

    # Paired comparisons between runs with the same model and question set.
    groups: dict[tuple, list[dict]] = {}
    for d in runs:
        groups.setdefault((d["model"]["name"], d["questions_sha256"]), []).append(d)
    pairs = []
    for (model, _), members in groups.items():
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                same_budget = a.get("max_frames") == b.get("max_frames")
                control = a.get("frames") is None or b.get("frames") is None
                if not (args.all_pairs or same_budget or control):
                    continue
                ra = {r["id"]: r["correct"] for r in a["results"]}
                rb = {r["id"]: r["correct"] for r in b["results"]}
                common = sorted(set(ra) & set(rb))
                if len(common) < 2:
                    continue
                only_a = sum(ra[i] and not rb[i] for i in common)
                only_b = sum(rb[i] and not ra[i] for i in common)
                pairs.append((model, a, b, len(common), only_a, only_b, mcnemar_exact(only_a, only_b)))
    if pairs:
        print()
        scope = "all pairs" if args.all_pairs else "same frame budget, or against the no-frames control"
        print(f"Paired comparisons (same model, same questions; {scope}): questions only the "
              "first run got right, only the second, and McNemar's exact two-sided p.")
        print()
        print("| Model | First | Second | Common | Only first | Only second | p |")
        print("| --- | --- | --- | --- | --- | --- | --- |")
        for model, a, b, n, oa, ob, p in pairs:
            name = lambda d: f"{d.get('selection') or 'no frames'} {d.get('frames') or 0}"
            print(f"| {model} | {name(a)} | {name(b)} | {n} | {oa} | {ob} | "
                  f"{'<0.01' if p < 0.005 else f'{p:.2f}'} |")
    return 0


# ---------------------------------------------------------------- CLI

# ---------------------------------------------------------------- compare

def where(placements: list | None) -> str:
    if placements is None:
        return "placement not recorded"
    parts = []
    for p in placements:
        if not p.get("size"):
            parts.append(f"not loaded at {p['from']}")
        else:
            parts.append(f"{p['size_vram'] / 1e9:.1f} of {p['size'] / 1e9:.1f} GB on GPU "
                         f"({100 * p['size_vram'] // p['size']}%) from {p['from']}")
    return "; ".join(parts) or "placement not recorded"


def compare(args: argparse.Namespace) -> int:
    runs = []
    for p in args.results:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        rescore(d)
        runs.append((Path(p).name, d))
    same_run = lambda d: (d["questions_sha256"], d.get("bundle_sha256"),
                          d["model"]["name"], d["model"].get("digest"),
                          json.dumps(d["options"], sort_keys=True))
    first = same_run(runs[0][1])
    for name, d in runs[1:]:
        if same_run(d) != first:
            raise SystemExit(f"{name} is not a rerun of {runs[0][0]}: the questions, bundle, "
                             "model build or options differ")
    for name, d in runs:
        s = d["summary"]
        print(f"{name}: {s['correct']}/{s['n']} right, started {d['started']}, "
              f"{where(d.get('placement'))}")
    flipped_total = compared_total = 0
    for (na, a), (nb, b) in itertools.combinations(runs, 2):
        ra = {r["id"]: r for r in a["results"]}
        rb = {r["id"]: r for r in b["results"]}
        ids = [i for i in ra if i in rb]
        same = longer = 0
        parted, flips = [], []
        only_a = only_b = 0
        for i in ids:
            x, y = ra[i], rb[i]
            if x["reply"] == y["reply"]:
                same += 1
            elif x["reply"].startswith(y["reply"]) or y["reply"].startswith(x["reply"]):
                longer += 1
            else:
                parted.append((i, len(os.path.commonprefix([x["reply"], y["reply"]]))))
            if x["pred"] != y["pred"]:
                flips.append(f"{i} {x['pred'] or '-'}>{y['pred'] or '-'} "
                             f"(answer {x['answer']}{', temporal' if x['temporal'] else ''})")
            only_a += x["correct"] and not y["correct"]
            only_b += y["correct"] and not x["correct"]
        flipped_total += len(flips)
        compared_total += len(ids)
        at = ", ".join(f"{i} at {c}" for i, c in parted)
        print(f"\n{na} vs {nb}: {len(ids)} questions")
        print(f"  replies identical {same}, one only longer {longer}, parted {len(parted)}"
              + (f" ({at})" if parted else ""))
        print(f"  answers that differ {len(flips)}" + (": " + "; ".join(flips) if flips else ""))
        print(f"  right only in the first {only_a}, only in the second {only_b} "
              f"(McNemar p = {mcnemar_exact(only_a, only_b):.2f})")
    if len(runs) > 2:
        print(f"\nall pairs: {flipped_total} answers differ in {compared_total} "
              "question-pairs")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Question harness for v2md bundles (Ollama)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="ask every question in a set and score the replies")
    r.add_argument("bundle", nargs="?", help="v2md bundle directory (omit with --no-frames)")
    r.add_argument("questions", help="question set (JSON)")
    r.add_argument("-o", "--out", required=True, help="result file to write (JSON)")
    r.add_argument("--model", default="qwen3.5:9b")
    r.add_argument("--host", default="http://localhost:11434")
    r.add_argument("--no-frames", action="store_true", help="ask without any picture (control)")
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--num-ctx", type=int, default=32768, help="context window to request (default 32768)")
    r.add_argument("--num-predict", type=int, default=64,
                   help="reply budget in tokens (default 64; 0.1.0 used 16)")
    r.add_argument("--re-ask", type=int, default=1024,
                   help="ask again with this budget when a reply reaches --num-predict "
                        "without a letter at its start (default 1024; 0 never)")
    r.add_argument("--timeout", type=float, default=3600,
                   help="seconds to wait for one reply; the first one reads every frame "
                        "(default 3600)")
    r.add_argument("--limit", type=int, default=0, help="only the first N questions")
    r.add_argument("--ids", default="", help="comma-separated question ids to ask")
    r.add_argument("--dry-run", action="store_true", help="print the first prompt and stop")
    r.add_argument("-q", "--quiet", action="store_true")
    e = sub.add_parser("extend", help="re-ask, with a larger budget, the stored replies "
                       "that reached the budget without a letter at their start")
    e.add_argument("result", help="result file to extend (rewritten unless -o is given)")
    e.add_argument("-o", "--out", help="write here instead")
    e.add_argument("--re-ask", type=int, default=1024, help="the larger budget (default 1024)")
    e.add_argument("--keep-divergent", action="store_true",
                   help="keep a longer reply that does not begin with the stored one, and "
                        "record where they part, instead of stopping")
    e.add_argument("--bundle", help="bundle directory, if not where the result says")
    e.add_argument("--questions", help="questions file, if not where the result says")
    e.add_argument("--host", default="http://localhost:11434")
    e.add_argument("--timeout", type=float, default=7200)
    e.add_argument("-q", "--quiet", action="store_true")
    p = sub.add_parser("report", help="tabulate result files and compare paired runs")
    p.add_argument("results", nargs="+")
    p.add_argument("--all-pairs", action="store_true",
                   help="compare every pair of runs, not only those at the same frame budget")
    p.add_argument("--matrix", action="store_true",
                   help="also print, per question, which runs got it right")
    c = sub.add_parser("compare", help="count the replies and answers that differ between "
                       "a run and its unchanged reruns")
    c.add_argument("results", nargs="+", help="result files: a run and its reruns")
    args = ap.parse_args(argv)
    if args.cmd == "run":
        if args.no_frames:
            if args.bundle and not Path(args.bundle).is_dir():
                # "run --no-frames QUESTIONS -o OUT": the positional landed in `bundle`
                args.questions, args.bundle = args.bundle, None
        elif not args.bundle:
            ap.error("a bundle directory is required unless --no-frames is given")
        return run(args)
    if args.cmd == "extend":
        return extend(args)
    if args.cmd == "compare":
        if len(args.results) < 2:
            ap.error("compare needs at least two result files")
        return compare(args)
    return report(args)


if __name__ == "__main__":
    sys.exit(main())
