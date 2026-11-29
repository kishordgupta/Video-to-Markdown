#!/usr/bin/env python3
"""bench/harness.py: ask a vision model multiple-choice questions about a video, given a
v2md bundle, and score the answers. This is the Phase 2 question harness of the research
plan (section 8): selection rules are compared at equal tokens by what a model can
answer, not by pixels.

    bench/harness.py run BUNDLE QUESTIONS.json -o RESULT.json --model qwen3.5:9b
    bench/harness.py run --no-frames QUESTIONS.json -o RESULT.json --model qwen3.5:9b
    bench/harness.py report RESULT.json [RESULT.json ...]

`run` sends every kept frame of the bundle, in time order, with each frame's time, then
one question at a time with four lettered options, and keeps the model's reply. The
frames and their times are the same prefix for every question, so an Ollama server can
reuse its prompt cache after the first question. `--no-frames` asks the same questions
without any picture: that measures what the model knows or guesses without the video.

`report` prints accuracy with a 95% Wilson interval, overall and for temporal and
non-temporal questions, and compares runs that answered the same questions with the same
model by McNemar's exact test (paired, two-sided).

Standard library only. Needs an Ollama server with a vision model. Everything a model
writes stays in the result file, with the model's name and digest; nothing here touches
the deterministic bundle.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import model_layer  # noqa: E402

VERSION = "0.1.0"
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

LETTER = re.compile(r"(?<![A-Za-z])([A-D])(?![A-Za-z])")


def clock(ms: int) -> str:
    tenths = (ms + 50) // 100
    return f"{tenths // 600}:{tenths // 10 % 60:02d}.{tenths % 10}"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_letter(text: str) -> str | None:
    m = LETTER.search(text.strip())
    return m.group(1) if m else None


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
        "done_reason": r.get("done_reason"),
    }


# ---------------------------------------------------------------- run

def load_bundle(bundle: Path) -> tuple[dict, list[str], str]:
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    frames = manifest["frames"]
    images = [base64.b64encode((bundle / f["file"]).read_bytes()).decode() for f in frames]
    times = ", ".join(f"frame {k} at {clock(f['frame_ms'])}" for k, f in enumerate(frames, 1))
    return manifest, images, "Frame times: " + times + "."


def run(args: argparse.Namespace) -> int:
    qpath = Path(args.questions)
    qset = json.loads(qpath.read_text(encoding="utf-8"))
    questions = qset["questions"]
    if args.ids:
        wanted = set(args.ids.split(","))
        questions = [q for q in questions if q["id"] in wanted]
    if args.limit:
        questions = questions[: args.limit]
    dur = clock(int(qset["duration_s"]) * 1000)

    bundle_info: dict = {"bundle": None}
    images: list[str] = []
    if args.no_frames:
        preamble = PREAMBLE_NONE.format(dur=dur)
    else:
        bundle = Path(args.bundle)
        manifest, images, times = load_bundle(bundle)
        preamble = PREAMBLE_FRAMES.format(n=len(images), dur=dur, times=times)
        est = manifest.get("token_estimate") or {}
        bundle_info = {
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

    if args.dry_run:
        print(preamble + question_block(questions[0]))
        return 0

    record = model_layer.model_record(args.host, args.model)
    options = {"temperature": 0, "seed": args.seed, "num_predict": args.num_predict,
               "num_ctx": args.num_ctx}
    started = datetime.now(timezone.utc)
    results = []
    for k, q in enumerate(questions, 1):
        prompt = preamble + question_block(q)
        t0 = time.monotonic()
        r = chat(args.host, args.model, prompt, images, options, args.timeout)
        seconds = round(time.monotonic() - t0, 2)
        pred = parse_letter(r["text"])
        ok = pred == q["answer"]
        if k == 1 and r["prompt_tokens"] and r["prompt_tokens"] >= args.num_ctx * 95 // 100:
            raise SystemExit(f"prompt used {r['prompt_tokens']} of {args.num_ctx} context "
                             "tokens: the server may have dropped frames. Raise --num-ctx.")
        results.append({
            "id": q["id"], "temporal": bool(q["temporal"]), "answer": q["answer"],
            "pred": pred, "correct": ok, "reply": r["text"],
            "prompt_tokens": r["prompt_tokens"], "output_tokens": r["output_tokens"],
            "prompt_ms": r["prompt_ms"], "total_ms": r["total_ms"], "seconds": seconds,
            "done_reason": r["done_reason"],
        })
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
        "questions_file": str(qpath),
        "questions_sha256": sha256_file(qpath),
        "video": qset.get("video"),
        "n_questions": len(results),
        **bundle_info,
        "summary": summarise(results),
        "results": results,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                              encoding="utf-8")
    s = out["summary"]
    print(f"{args.out}: {s['correct']}/{s['n']} correct ({s['accuracy']:.0%}); "
          f"temporal {s['temporal']['correct']}/{s['temporal']['n']}, "
          f"non-temporal {s['non_temporal']['correct']}/{s['non_temporal']['n']}; "
          f"{s['unparsed']} unparsed; {s['seconds_total']:.0f} s")
    return 0


def summarise(results: list[dict]) -> dict:
    def part(rows: list[dict]) -> dict:
        n, k = len(rows), sum(r["correct"] for r in rows)
        lo, hi = wilson(k, n)
        return {"n": n, "correct": k, "accuracy": k / n if n else None,
                "ci95": [round(lo, 3), round(hi, 3)]}
    tokens = [r["prompt_tokens"] for r in results if r["prompt_tokens"]]
    return {
        **part(results),
        "temporal": part([r for r in results if r["temporal"]]),
        "non_temporal": part([r for r in results if not r["temporal"]]),
        "unparsed": sum(r["pred"] is None for r in results),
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


def report(args: argparse.Namespace) -> int:
    runs = []
    for p in args.results:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        d["_file"] = p
        runs.append(d)
    runs.sort(key=lambda d: (d["model"]["name"], d.get("questions_file", ""),
                             d.get("frames") or 0, d.get("selection") or ""))
    print("| Model | Questions | Selection | Frames | Image tokens | All | Temporal | Non-temporal | Unparsed | s/question |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for d in runs:
        s = d["summary"]
        sel = d.get("selection") or "no frames"
        toks = d.get("image_tokens_claude")
        print(f"| {d['model']['name']} | {Path(d['questions_file']).stem} | {sel} | "
              f"{d.get('frames') or 0} | {toks if toks is not None else 0:,} | "
              f"{fmt(s)} | {fmt(s['temporal'])} | {fmt(s['non_temporal'])} | "
              f"{s['unparsed']} | {s['seconds_per_question_median']} |")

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
    r.add_argument("--num-predict", type=int, default=16)
    r.add_argument("--timeout", type=float, default=3600,
                   help="seconds to wait for one reply; the first one reads every frame "
                        "(default 3600)")
    r.add_argument("--limit", type=int, default=0, help="only the first N questions")
    r.add_argument("--ids", default="", help="comma-separated question ids to ask")
    r.add_argument("--dry-run", action="store_true", help="print the first prompt and stop")
    r.add_argument("-q", "--quiet", action="store_true")
    p = sub.add_parser("report", help="tabulate result files and compare paired runs")
    p.add_argument("results", nargs="+")
    p.add_argument("--all-pairs", action="store_true",
                   help="compare every pair of runs, not only those at the same frame budget")
    p.add_argument("--matrix", action="store_true",
                   help="also print, per question, which runs got it right")
    args = ap.parse_args(argv)
    if args.cmd == "run":
        if args.no_frames:
            if args.bundle and not Path(args.bundle).is_dir():
                # "run --no-frames QUESTIONS -o OUT": the positional landed in `bundle`
                args.questions, args.bundle = args.bundle, None
        elif not args.bundle:
            ap.error("a bundle directory is required unless --no-frames is given")
        return run(args)
    return report(args)


if __name__ == "__main__":
    sys.exit(main())
