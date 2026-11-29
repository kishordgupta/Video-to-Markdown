#!/usr/bin/env python3
"""model_layer.py: add a clearly labelled, model-written layer to a v2md bundle.

Reads `manifest.json` and `frames/*` written by `v2md.py convert`, asks a local vision
model (through Ollama's HTTP API) for one short description per kept frame and,
optionally, one summary of the whole video. It writes:

    out/model.json   full record: model name and digest, Ollama version, host, prompt,
                     sampling options, per-frame text and timings
    out/video.md     gains one section between HTML-comment markers; the deterministic
                     text around it is left as it was

Nothing here enters the deterministic bundle hash, and `v2md.py verify` ignores this
layer. Model output can differ between GPUs, drivers and builds, so the section is
labelled with the model's name and digest and must be read as a model's opinion.

Usage:
    python3 model_layer.py out/ --model qwen3.5:2b
    python3 model_layer.py out/ --model gemma4:e4b --summary
    python3 model_layer.py out/ --model qwen3.5:2b --limit 3 --no-markdown   # dry run

Requires Python 3.10+ and a running Ollama server (default http://localhost:11434).
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import platform
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

VERSION = "0.1.1"
START = "<!-- model-layer:start -->"
END = "<!-- model-layer:end -->"

# The prompt gives no label, time or context: a model told "taken at 00:51" will report
# "00:51" as on-screen text (seen with qwen3.5:2b and gemma4:e4b on Tears of Steel).
FRAME_PROMPT = (
    "This is one frame from a video. In at most two plain sentences, say what it shows. "
    "Quote any readable on-screen text exactly, in double quotes; if there is none, do "
    "not mention text. Do not guess at anything that is not visible, and do not mention "
    "that this is a frame or an image."
)

SUMMARY_PROMPT = (
    "Below is the index of a video: one line per kept frame, giving the span of the video "
    "it stands for (minutes:seconds, from the index, not visible on screen) and a "
    "description of that frame. Write a summary of the whole video in three to five plain "
    "sentences for an assistant that will read it before deciding which frames to open. "
    "Use only the information given; do not present the time spans as on-screen text.\n\n"
    "{timeline}"
)


# ---------------------------------------------------------------- Ollama HTTP API

def api(host: str, path: str, payload: dict | None = None, timeout: float = 600) -> dict:
    url = host.rstrip("/") + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise RuntimeError(f"{path} -> HTTP {e.code}: {body[:300]}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"cannot reach Ollama at {host}: {e.reason}") from None


def model_record(host: str, model: str) -> dict:
    """Name, digest and details of the model, plus the server version."""
    version = api(host, "/api/version").get("version", "unknown")
    tags = api(host, "/api/tags").get("models", [])
    digest = next((m.get("digest", "") for m in tags if m.get("name") == model
                   or m.get("model") == model), "")
    show = api(host, "/api/show", {"model": model})
    caps = show.get("capabilities", [])
    if caps and "vision" not in caps:
        raise RuntimeError(f"{model} has capabilities {caps}; it does not accept images")
    details = show.get("details", {})
    return {
        "name": model,
        "digest": digest,
        "family": details.get("family"),
        "parameter_size": details.get("parameter_size"),
        "quantization": details.get("quantization_level"),
        "capabilities": caps,
        "ollama_version": version,
    }


def chat(host: str, model: str, prompt: str, options: dict, image: bytes | None,
         timeout: float) -> dict:
    msg = {"role": "user", "content": prompt}
    if image is not None:
        msg["images"] = [base64.b64encode(image).decode()]
    payload = {"model": model, "messages": [msg], "stream": False, "think": False,
               "keep_alive": "15m", "options": options}
    try:
        r = api(host, "/api/chat", payload, timeout)
    except RuntimeError as e:
        if "think" not in str(e):
            raise
        payload.pop("think")          # older server or model without a thinking switch
        r = api(host, "/api/chat", payload, timeout)
    m = r.get("message", {})
    return {
        "text": m.get("content", ""),
        "thinking_returned": bool(m.get("thinking")),
        "prompt_tokens": r.get("prompt_eval_count"),
        "output_tokens": r.get("eval_count"),
        "load_ms": (r.get("load_duration") or 0) // 1_000_000,
        "total_ms": (r.get("total_duration") or 0) // 1_000_000,
        "done_reason": r.get("done_reason"),
    }


# ---------------------------------------------------------------- text helpers

def clock(ms: int) -> str:
    s, ms = divmod(ms, 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:d}:{m:02d}:{s:02d}.{ms // 100:d}" if h else f"{m:02d}:{s:02d}.{ms // 100:d}"


def one_line(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^(this|the) (frame|image|picture) (shows|displays|depicts)\s*", "", text, flags=re.I)
    return text[:1].upper() + text[1:] if text else "(no text returned)"


def cell(text: str) -> str:
    return text.replace("|", "\\|")


# ---------------------------------------------------------------- main work

def describe_frames(host: str, model: str, bundle: Path, rows: list[dict], options: dict,
                    timeout: float, verbose: bool) -> list[dict]:
    out = []
    for n, r in enumerate(rows, start=1):
        img_path = bundle / r["file"]
        res = chat(host, model, FRAME_PROMPT, options, img_path.read_bytes(), timeout)
        text = one_line(res.pop("text"))
        out.append({"label": r["label"], "file": r["file"], "frame_ms": r["frame_ms"],
                    "description": text, **res})
        if verbose:
            print(f"[{n}/{len(rows)}] {r['label']} {res['total_ms']} ms: {text[:110]}",
                  file=sys.stderr)
    return out


def summarise(host: str, model: str, rows: list[dict], described: list[dict], options: dict,
              timeout: float) -> dict:
    by_label = {d["label"]: d["description"] for d in described}
    lines = [f"{clock(r['start_ms'])} to {clock(r['end_ms'])}: {by_label[r['label']]}"
             for r in rows if r["label"] in by_label]
    res = chat(host, model, SUMMARY_PROMPT.format(timeline="\n".join(lines)),
               {**options, "num_predict": max(options.get("num_predict", 160), 300)}, None, timeout)
    res["text"] = re.sub(r"\s+", " ", res["text"]).strip()
    return res


def markdown_section(record: dict) -> str:
    m = record["model"]
    detail = ", ".join(x for x in (m.get("family"), m.get("parameter_size"), m.get("quantization")) if x)
    md = [START, "## Model layer (not deterministic)", ""]
    md.append(
        f"Written by `{m['name']}`" + (f" (digest `{m['digest'][:12]}`" + (f", {detail})" if detail else ")")
                                        if m.get("digest") else (f" ({detail})" if detail else ""))
        + f" through Ollama {m['ollama_version']} on {record['host']}, {record['date']}. "
        f"Temperature {record['options']['temperature']}, seed {record['options']['seed']}. "
        "This is a model's reading of the frames listed above. It is not covered by the bundle "
        "hash and can differ between machines; the timeline and frames are the record, this is "
        "a guide to them.")
    md.append("")
    md.append("| Frame | At | Description (model-written) |")
    md.append("| --- | --- | --- |")
    for d in record["frames"]:
        md.append(f"| {d['label']} | {clock(d['frame_ms'])} | {cell(d['description'])} |")
    md.append("")
    if record.get("summary"):
        md.append("### Summary (model-written)")
        md.append("")
        md.append(record["summary"]["text"])
        md.append("")
    md.append(f"About {record['markdown_tokens_rough']:,} tokens of text added (rough, 4 characters per token).")
    md.append(END)
    return "\n".join(md)


def splice(video_md: str, section: str) -> str:
    """Replace an existing model-layer section, else insert before '## Frames', else append."""
    if START in video_md and END in video_md:
        a, b = video_md.index(START), video_md.index(END) + len(END)
        return video_md[:a] + section + video_md[b:]
    marker = "\n## Frames\n"
    if marker in video_md:
        i = video_md.index(marker) + 1
        return video_md[:i] + section + "\n\n" + video_md[i:]
    return video_md.rstrip("\n") + "\n\n" + section + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Add a labelled model-written layer to a v2md bundle")
    ap.add_argument("bundle", type=Path, help="folder written by v2md.py convert")
    ap.add_argument("--model", default="qwen3.5:2b", help="Ollama vision model (default qwen3.5:2b)")
    ap.add_argument("--host", default="http://localhost:11434", help="Ollama server")
    ap.add_argument("--summary", action="store_true", help="also write a whole-video summary")
    ap.add_argument("--limit", type=int, default=0, help="describe only the first N frames (testing)")
    ap.add_argument("--num-predict", type=int, default=160, help="max output tokens per frame")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--timeout", type=float, default=600, help="seconds per request")
    ap.add_argument("--no-markdown", action="store_true", help="write model.json only; leave video.md")
    ap.add_argument("-q", "--quiet", action="store_true")
    args = ap.parse_args(argv)

    bundle = args.bundle
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    rows = manifest["frames"]
    if args.limit:
        rows = rows[: args.limit]
    options = {"temperature": 0, "seed": args.seed, "num_predict": args.num_predict}

    model = model_record(args.host, args.model)
    t0 = time.time()
    described = describe_frames(args.host, args.model, bundle, rows, options, args.timeout,
                                not args.quiet)
    record = {
        "layer": f"model_layer {VERSION}",
        "bundle_sha256": manifest.get("bundle_sha256"),
        "source": manifest.get("source", {}).get("name"),
        "model": model,
        "host": platform.node(),
        "date": dt.date.today().isoformat(),
        "options": options,
        "frame_prompt": FRAME_PROMPT,
        "frames": described,
        "frames_described": len(described),
        "frames_in_bundle": len(manifest["frames"]),
    }
    if args.summary:
        record["summary_prompt"] = SUMMARY_PROMPT
        record["summary"] = summarise(args.host, args.model, rows, described, options, args.timeout)
    record["wall_seconds"] = round(time.time() - t0, 1)
    record["markdown_tokens_rough"] = 0
    section = markdown_section(record)
    record["markdown_tokens_rough"] = len(section) // 4
    section = markdown_section(record)

    (bundle / "model.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    if not args.no_markdown:
        md_path = bundle / "video.md"
        md_path.write_text(splice(md_path.read_text(encoding="utf-8"), section), encoding="utf-8")
    toks = sum(d.get("output_tokens") or 0 for d in described)
    print(f"{len(described)} frames described by {args.model} in {record['wall_seconds']} s "
          f"({toks} output tokens); wrote {bundle / 'model.json'}"
          + ("" if args.no_markdown else f" and updated {bundle / 'video.md'}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
