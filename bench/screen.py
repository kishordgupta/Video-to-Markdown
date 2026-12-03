#!/usr/bin/env python3
"""bench/screen.py: find questions a model can answer without seeing the video.

    bench/screen.py run QUESTIONS.json -o SCREEN.json --model gemma4:e4b
    bench/screen.py select POOL.json SCREEN.json [SCREEN.json ...] -o FINAL.json

`run` asks every question with no frames, as the harness's no-frames control does, but
four times, with the options rotated so that each option is shown once under each letter.
A model that guesses, or that favours a letter, picks the right option about once in
four; a model that knows the answer, or can tell it from the options alone, picks it
three or four times. The result records, for each question and rotation, which option
the model chose.

`select` keeps the questions that are not "leaked": a question leaks when, in at least
`--models` of the screens given (default 2), the right option was picked in at least
`--rotations` of the 4 rotations (default 3). For a model that guesses at random the
chance of 3 or 4 right of 4 is 5%, and of that happening for 2 of 3 models under 1%,
so few honest questions are dropped by chance. The kept questions are written in pool
order with their options rotated so that the right letters run A, B, C, D, A, ...; the
order of the options is otherwise unchanged.

Screening uses the same models as the control runs, so their controls on a selected set
are biased low by construction. Check the selection on a model that was not screened.

Standard library only; uses the harness's prompt and the model layer's Ollama client.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import harness  # noqa: E402
import model_layer  # noqa: E402

VERSION = "0.1.0"
ROTATIONS = 4


def rotated(q: dict, r: int) -> tuple[list[str], str]:
    """Options rotated left by r, and the letter the right option lands on."""
    opts = q["options"][r:] + q["options"][:r]
    right = harness.LETTERS.index(q["answer"])
    return opts, harness.LETTERS[(right - r) % 4]


def run(args: argparse.Namespace) -> int:
    qpath = Path(args.questions)
    qset = json.loads(qpath.read_text(encoding="utf-8"))
    questions = qset["questions"]
    if args.limit:
        questions = questions[: args.limit]
    preamble = harness.PREAMBLE_NONE.format(dur=harness.clock(int(qset["duration_s"]) * 1000))
    record = model_layer.model_record(args.host, args.model)
    options = {"temperature": 0, "seed": args.seed, "num_predict": args.num_predict,
               "num_ctx": args.num_ctx}
    started = datetime.now(timezone.utc)
    out_q = []
    for q in questions:
        picks, replies = [], []
        for r in range(ROTATIONS):
            opts, _ = rotated(q, r)
            prompt = preamble + harness.question_block({"q": q["q"], "options": opts})
            reply = harness.chat(args.host, args.model, prompt, [], options, args.timeout)
            letter = harness.parse_letter(reply["text"])
            # the original index of the option the model chose, or None
            picks.append(None if letter is None else (harness.LETTERS.index(letter) + r) % 4)
            replies.append(reply["text"])
        right_idx = harness.LETTERS.index(q["answer"])
        right = sum(1 for p in picks if p == right_idx)
        out_q.append({"id": q["id"], "temporal": bool(q["temporal"]), "answer": q["answer"],
                      "picks": picks, "right": right, "replies": replies})
        if not args.quiet:
            print(f"{q['id']} {'t' if q['temporal'] else ' '} right {right}/4 picks {picks}",
                  file=sys.stderr)
    out = {
        "screen": f"bench/screen.py {VERSION}",
        "started": started.isoformat(timespec="seconds"),
        "finished": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": record,
        "options": options,
        "questions_file": str(qpath),
        "questions_sha256": harness.sha256_file(qpath),
        "rotations": ROTATIONS,
        "results": out_q,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                              encoding="utf-8")
    dist = [sum(1 for x in out_q if x["right"] == k) for k in range(ROTATIONS + 1)]
    print(f"{args.out}: {len(out_q)} questions; right in 0..4 rotations: {dist}")
    return 0


def select(args: argparse.Namespace) -> int:
    ppath = Path(args.pool)
    pool = json.loads(ppath.read_text(encoding="utf-8"))
    pool_sha = harness.sha256_file(ppath)
    screens = []
    for s in args.screens:
        d = json.loads(Path(s).read_text(encoding="utf-8"))
        if d["questions_sha256"] != pool_sha:
            raise SystemExit(f"{s} screened a different version of {ppath}")
        screens.append(d)
    by_model = {d["model"]["name"]: {x["id"]: x for x in d["results"]} for d in screens}
    kept, dropped = [], []
    for q in pool["questions"]:
        hits = [m for m, res in by_model.items() if res[q["id"]]["right"] >= args.rotations]
        (dropped if len(hits) >= args.models else kept).append((q, hits))
    final = []
    for k, (q, _) in enumerate(kept):
        want = k % 4
        r = (harness.LETTERS.index(q["answer"]) - want) % 4
        opts, letter = rotated(q, r)
        assert letter == harness.LETTERS[want]
        final.append({**q, "options": opts, "answer": letter})
    out = {k: v for k, v in pool.items() if k != "questions"}
    out["selection"] = {
        "tool": f"bench/screen.py {VERSION}",
        "pool": str(ppath), "pool_sha256": pool_sha, "pool_questions": len(pool["questions"]),
        "screens": [{"file": s, "model": d["model"]["name"], "digest": d["model"].get("digest")}
                    for s, d in zip(args.screens, screens)],
        "rule": (f"dropped when, in at least {args.models} screens, the right option was "
                 f"picked in at least {args.rotations} of {ROTATIONS} rotations"),
        "dropped": [{"id": q["id"], "models": hits} for q, hits in dropped],
    }
    out["questions"] = final
    Path(args.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                              encoding="utf-8")
    nt = sum(1 for q in final if q["temporal"])
    print(f"{args.out}: kept {len(final)} of {len(pool['questions'])} "
          f"({nt} temporal), dropped {len(dropped)}: "
          + ", ".join(q["id"] for q, _ in dropped))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="ask every question blind, under four option rotations")
    r.add_argument("questions")
    r.add_argument("-o", "--out", required=True)
    r.add_argument("--model", default="gemma4:e4b")
    r.add_argument("--host", default="http://localhost:11434")
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--num-ctx", type=int, default=4096)
    r.add_argument("--num-predict", type=int, default=16)
    r.add_argument("--timeout", type=float, default=600)
    r.add_argument("--limit", type=int, default=0)
    r.add_argument("-q", "--quiet", action="store_true")
    s = sub.add_parser("select", help="keep the questions no screened model answers blind")
    s.add_argument("pool")
    s.add_argument("screens", nargs="+")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--models", type=int, default=2,
                   help="screens that must flag a question to drop it (default 2)")
    s.add_argument("--rotations", type=int, default=3,
                   help="rotations of 4 right for a screen to flag a question (default 3)")
    args = ap.parse_args(argv)
    return run(args) if args.cmd == "run" else select(args)


if __name__ == "__main__":
    sys.exit(main())
