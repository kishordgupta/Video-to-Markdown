#!/usr/bin/env python3
"""v2md: deterministic video -> Markdown converter (prototype, deterministic layer only).

Turns a video into a folder an AI agent can read cheaply:

    out/
      video.md        timeline in text; the agent reads this first
      frames/*.png    one image per stretch of video where the picture is stable
      manifest.json   settings, hashes, per-frame records

Every step is fixed integer arithmetic on decoded frames, so the same input,
settings and tool versions give the same output. No neural model is used here.
A model-written layer (scene descriptions, speech-to-text) is a separate, optional
step that is not part of this file.

Requires: Python 3.10+, numpy, Pillow, and the ffmpeg/ffprobe binaries.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image

VERSION = "0.4.0"

# Analysis grid: every analysed frame is reduced to GRID_W x GRID_H brightness cells.
GRID_W, GRID_H = 64, 36
CELLS = GRID_W * GRID_H
# A cell counts as changed when its brightness moves by at least this much (0-255).
CELL_T = 8
# A new shot starts when the mean brightness change across the grid reaches this.
CUT_MEAN = 20
# Smallest change, measured against the last kept reference frame, that starts a new
# stretch: a noise-gated brightness change averaging 0.5 per cell.
TAU_MIN = CELLS // 2
# Labels for how much a stretch of video moves, by mean changed mass per analysed frame.
STILL_MAX = CELLS * 1 // 4      # under 0.25 per cell on average
MINOR_MAX = CELLS * 4           # under 4 per cell on average
# Equal-change rule: one frame's change counts at most this much, so a hard cut is one
# unit of novelty rather than hundreds of seconds' worth of gradual motion.
CHANGE_CAP = CUT_MEAN * CELLS


def ffmpeg_base(threads: int) -> list[str]:
    return ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-threads", str(threads), "-flags", "+bitexact"]


def run(cmd: list[str]) -> bytes:
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(cmd[:6])} ...\n{p.stderr.decode(errors='replace')}")
    return p.stdout


def probe(path: Path) -> dict:
    out = run(["ffprobe", "-v", "error", "-print_format", "json",
               "-show_format", "-show_streams", str(path)])
    info = json.loads(out)
    video = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
    if video is None:
        raise RuntimeError("no video stream found")
    subs = [s for s in info["streams"] if s.get("codec_type") == "subtitle"]
    return {
        "width": int(video["width"]),
        "height": int(video["height"]),
        "codec": video.get("codec_name", "unknown"),
        "frame_rate": video.get("avg_frame_rate", "0/0"),
        "duration": info["format"].get("duration", "0"),
        "subtitle_streams": len(subs),
        "subtitle_codecs": [s.get("codec_name", "unknown") for s in subs],
    }


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- analysis

def read_grid(path: Path, afps: int, threads: int) -> np.ndarray:
    """Decode the video at `afps` frames per second into (N, GRID_H, GRID_W) brightness cells."""
    vf = (f"fps={afps},scale={GRID_W}:{GRID_H}:flags=area+accurate_rnd+bitexact,format=gray")
    raw = run([*ffmpeg_base(threads), "-i", str(path), "-map", "0:v:0", "-an", "-sn",
               "-filter_threads", "1", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"])
    n = len(raw) // CELLS
    if n == 0:
        raise RuntimeError("no frames decoded")
    return np.frombuffer(raw[: n * CELLS], dtype=np.uint8).reshape(n, GRID_H, GRID_W)


def change_signal(grid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per analysed frame: changed mass (noise-gated) and plain summed difference, both int64."""
    g = grid.astype(np.int16)
    diff = np.abs(g[1:] - g[:-1])
    mass = np.where(diff >= CELL_T, diff, 0).sum(axis=(1, 2)).astype(np.int64)
    total = diff.sum(axis=(1, 2)).astype(np.int64)
    zero = np.zeros(1, dtype=np.int64)
    return np.concatenate([zero, mass]), np.concatenate([zero, total])


def gated(a: np.ndarray, b: np.ndarray) -> int:
    """Noise-gated difference between two grids (int16 arrays)."""
    d = np.abs(a - b)
    return int(d[d >= CELL_T].sum())


def pick_stable(mass: np.ndarray, p: int, q: int) -> int:
    """Within stretch [p, q), pick the calmest frame; ties go to the one nearest the middle."""
    best, best_key = p, None
    mid2 = p + q - 1                            # twice the middle, to stay in integers
    for j in range(p, q):
        after = int(mass[j + 1]) if j + 1 < q else 0
        before = int(mass[j]) if j > p else 0
        key = (before + after, abs(2 * j - mid2), j)
        if best_key is None or key < best_key:
            best, best_key = j, key
    return best


def motion_label(mass: np.ndarray, p: int, q: int) -> str:
    if q - p <= 1:
        return "single frame"
    mean = int(mass[p + 1:q].sum()) // (q - p - 1)
    if mean <= STILL_MAX:
        return "still"
    if mean <= MINOR_MAX:
        return "minor change"
    return "motion"


def stretch_starts(g: np.ndarray, tau: int, min_gap: int, max_gap: int) -> list[tuple[int, bool]]:
    """Start a new stretch when a frame differs from the stretch's first frame by tau or more,
    or, if max_gap is set, when the stretch has lasted max_gap analysed frames.
    Returns (start index, started by the time limit) pairs."""
    starts, ref = [(0, False)], g[0]
    for i in range(1, len(g)):
        since = i - starts[-1][0]
        if since >= min_gap and gated(g[i], ref) >= tau:
            starts.append((i, False))
            ref = g[i]
        elif max_gap and since >= max_gap:
            starts.append((i, True))
            ref = g[i]
    return starts


def equal_change_starts(mass: np.ndarray, parts: int, min_gap: int) -> list[tuple[int, bool]]:
    """Start a new stretch where the cumulative change (each frame's change capped at
    CHANGE_CAP) crosses k/parts of its total, for k = 1 .. parts-1. A boundary closer than
    min_gap to the previous one is dropped."""
    cum = np.cumsum(np.minimum(mass, CHANGE_CAP))
    total = int(cum[-1])
    starts = [(0, False)]
    if total == 0:
        return starts
    for k in range(1, parts):
        i = int(np.searchsorted(cum, total * k // parts, side="right"))
        if i >= len(cum):
            break
        if i - starts[-1][0] >= min_gap:
            starts.append((i, False))
    return starts


def time_splits(starts: list[tuple[int, bool]], n: int, min_gap: int,
                max_gap: int) -> list[tuple[int, bool]]:
    """Cut every stretch at max_gap frames. Pieces in which nothing moved merge back into
    their neighbour in rows_from_starts, so a static scene stays one frame while a slow
    drift, whose rate is low but whose total change is large, still gets a frame every
    max_gap. Used by the equal-change rule; the threshold rule does the same inside
    stretch_starts."""
    if not max_gap:
        return starts
    out: list[tuple[int, bool]] = []
    for k, (p, by_time) in enumerate(starts):
        q = starts[k + 1][0] if k + 1 < len(starts) else n
        out.append((p, by_time))
        j = p + max_gap
        while q - j >= min_gap:
            out.append((j, True))
            j += max_gap
    return out


def rows_from_starts(g: np.ndarray, mass: np.ndarray, cuts: np.ndarray,
                     starts: list[tuple[int, bool]], merge_below: int) -> list[dict]:
    rows: list[dict] = []
    for k, (p, by_time) in enumerate(starts):
        q = starts[k + 1][0] if k + 1 < len(starts) else len(g)
        rep = pick_stable(mass, p, q)
        # A stretch whose frame looks like the previous kept frame adds nothing: merge it.
        # One started by the time limit is merged only if nothing moved in it.
        looks_same = bool(rows) and gated(g[rep], g[rows[-1]["frame_index"]]) < merge_below
        if looks_same and (not by_time or motion_label(mass, p, q) == "still"):
            rows[-1]["end_index"] = q
            continue
        rows.append({"start_index": p, "end_index": q, "frame_index": rep,
                     "reason": "start" if p == 0 else ("time" if by_time else "change")})
    for r in rows:
        r["shot"] = 1 + int(np.searchsorted(cuts, r["frame_index"], side="right"))
        r["motion"] = motion_label(mass, r["start_index"], r["end_index"])
    return rows


def build_rows(g: np.ndarray, mass: np.ndarray, cuts: np.ndarray, tau: int, min_gap: int,
               max_gap: int) -> list[dict]:
    """Threshold rule: stretches start where the picture differs from the stretch's first
    frame by tau or more; near-duplicates of the previous kept frame (under tau/2) merge."""
    return rows_from_starts(g, mass, cuts, stretch_starts(g, tau, min_gap, max_gap), tau // 2)


def select_equal_change(g: np.ndarray, mass: np.ndarray, cuts: np.ndarray, max_frames: int,
                        min_gap: int, max_gap: int) -> tuple[list[dict], int, int]:
    """Equal-change rule: one frame per equal share of the cumulative change, plus the time
    limit on moving stretches. Searches for the largest number of shares that fits the
    budget (merges and the minimum gap can free room). If the time limit alone does not
    fit, it doubles. Returns rows, shares used, time limit in frames."""
    n = len(g)

    def build(parts: int) -> list[dict]:
        starts = time_splits(equal_change_starts(mass, parts, min_gap), n, min_gap, max_gap)
        return rows_from_starts(g, mass, cuts, starts, TAU_MIN // 2)

    while True:
        rows = build(1)
        if len(rows) > max_frames:
            if not max_gap:
                return rows, 1, max_gap
            max_gap *= 2
            continue
        lo, hi = 1, 4 * max_frames + 1              # lo fits; hi is taken not to
        while hi - lo > 1:
            mid = (lo + hi) // 2
            cand = build(mid)
            if len(cand) <= max_frames:
                lo, rows = mid, cand
            else:
                hi = mid
        return rows, lo, max_gap


def select_uniform(g: np.ndarray, mass: np.ndarray, cuts: np.ndarray,
                   max_frames: int) -> tuple[list[dict], int, int]:
    """Uniform baseline: the video is cut into max_frames equal time shares and the middle
    analysed frame of each share is kept, whatever the picture does. No merging, no time
    limit, no novelty: this is the clock-based sampling the other rules are compared with.
    Returns rows, shares, 0."""
    n = len(g)
    parts = max(1, min(max_frames, n))
    rows: list[dict] = []
    for k in range(parts):
        p, q = n * k // parts, n * (k + 1) // parts
        rows.append({"start_index": p, "end_index": q, "frame_index": (p + q) // 2,
                     "reason": "uniform"})
    for r in rows:
        r["shot"] = 1 + int(np.searchsorted(cuts, r["frame_index"], side="right"))
        r["motion"] = motion_label(mass, r["start_index"], r["end_index"])
    return rows, parts, 0


def select(grid: np.ndarray, mass: np.ndarray, total: np.ndarray, afps: int,
           max_frames: int, min_gap_s: Fraction, max_gap_s: Fraction,
           rule: str = "threshold") -> tuple[list[dict], int, int]:
    """Keep one frame per stretch. Threshold rule: if that is over the limit, raise the
    novelty threshold in fixed steps until it fits, then bisect down to the lowest threshold
    that still fits. If even the highest threshold does not fit (the time limit alone makes
    too many stretches), double the time limit and start again. Returns rows, threshold (or
    shares for the equal-change rule), time limit in frames."""
    g = grid.astype(np.int16)
    min_gap = max(1, int(min_gap_s * afps))
    max_gap = int(max_gap_s * afps)
    cuts = np.flatnonzero(total >= CUT_MEAN * CELLS)
    if rule == "equal-change":
        return select_equal_change(g, mass, cuts, max_frames, min_gap, max_gap)
    if rule == "uniform":
        return select_uniform(g, mass, cuts, max_frames)
    tau_max = 255 * CELLS
    while True:
        lo, hi = TAU_MIN - 1, TAU_MIN               # lo never fits (or is below the floor); hi is tried
        rows = build_rows(g, mass, cuts, hi, min_gap, max_gap)
        while len(rows) > max_frames and hi < tau_max:
            lo, hi = hi, min(hi * 5 // 4 + 1, tau_max)
            rows = build_rows(g, mass, cuts, hi, min_gap, max_gap)
        if len(rows) > max_frames:
            if not max_gap:
                return rows, hi, max_gap
            max_gap *= 2
            continue
        while hi - lo > 1:
            mid = (lo + hi) // 2
            cand = build_rows(g, mass, cuts, mid, min_gap, max_gap)
            if len(cand) <= max_frames:
                hi, rows = mid, cand
            else:
                lo = mid
        return rows, hi, max_gap


# ---------------------------------------------------------------- frames

def output_size(w: int, h: int, max_edge: int, profile: str) -> tuple[int, int]:
    scale = Fraction(max_edge, max(w, h))
    if scale > 1:
        scale = Fraction(1)
    ow, oh = max(2, int(w * scale)), max(2, int(h * scale))
    if profile == "claude":
        # Claude bills one token per 28x28 patch, rounding up; use every paid pixel.
        ow, oh = -(-ow // 28) * 28, -(-oh // 28) * 28
    else:
        ow, oh = ow - ow % 2, oh - oh % 2
    return ow, oh


def image_tokens(w: int, h: int, profile: str) -> int | None:
    if profile == "claude":
        return -(-w // 28) * -(-h // 28)
    return None


def extract_frames(path: Path, afps: int, wanted: list[int], ow: int, oh: int, threads: int):
    """Yield (analysis index, RGB bytes) for each wanted frame, in order."""
    vf = (f"fps={afps},scale={ow}:{oh}:flags=bicubic+accurate_rnd+full_chroma_int+bitexact,"
          f"format=rgb24")
    cmd = [*ffmpeg_base(threads), "-i", str(path), "-map", "0:v:0", "-an", "-sn",
           "-filter_threads", "1", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    size = ow * oh * 3
    need = set(wanted)
    last = max(wanted)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        i = 0
        while i <= last:
            buf = proc.stdout.read(size)
            if len(buf) < size:
                break
            if i in need:
                yield i, buf
            i += 1
    finally:
        proc.stdout.close()
        proc.kill()
        proc.wait()


# ---------------------------------------------------------------- subtitles

SRT_TIME = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})")


def parse_srt(text: str) -> list[tuple[int, int, str]]:
    cues = []
    for block in re.split(r"\r?\n\s*\r?\n", text.strip()):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        for k, ln in enumerate(lines):
            m = SRT_TIME.search(ln)
            if m:
                g = [int(x) for x in m.groups()]
                start = ((g[0] * 60 + g[1]) * 60 + g[2]) * 1000 + g[3]
                end = ((g[4] * 60 + g[5]) * 60 + g[6]) * 1000 + g[7]
                body = " ".join(re.sub(r"<[^>]+>", "", x).strip() for x in lines[k + 1:])
                if body:
                    cues.append((start, end, body))
                break
    return sorted(cues)


def read_subtitles(path: Path, sidecar: Path | None, info: dict, threads: int):
    """Return (cues, source note). Only text that is already in the file or a sidecar is used."""
    if sidecar is not None:
        return parse_srt(sidecar.read_text(encoding="utf-8", errors="replace")), f"sidecar file {sidecar.name}"
    if info["subtitle_streams"] == 0:
        return [], "none in the file"
    try:
        raw = run([*ffmpeg_base(threads), "-i", str(path), "-map", "0:s:0", "-f", "srt", "-"])
    except RuntimeError:
        return [], f"present but not text ({info['subtitle_codecs'][0]}); skipped"
    return parse_srt(raw.decode("utf-8", errors="replace")), "embedded subtitle stream 0"


# ---------------------------------------------------------------- output

def clock(ms: int) -> str:
    s, ms = divmod(ms, 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:d}:{m:02d}:{s:02d}.{ms // 100:d}" if h else f"{m:02d}:{s:02d}.{ms // 100:d}"


def idx_ms(index: int, afps: int) -> int:
    return index * 1000 // afps


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def analyse(video: Path, settings: dict):
    """Everything up to (but not including) writing files. Returns records plus frame bytes."""
    info = probe(video)
    afps = settings["analysis_fps"]
    grid = read_grid(video, afps, settings["threads"])
    mass, total = change_signal(grid)
    rows, tau, max_gap = select(grid, mass, total, afps, settings["max_frames"],
                                Fraction(settings["min_gap_seconds"]),
                                Fraction(settings.get("max_gap_seconds", "0")),
                                settings.get("rule", "threshold"))
    ow, oh = output_size(info["width"], info["height"], settings["max_edge"], settings["profile"])
    wanted = sorted({r["frame_index"] for r in rows})
    pixels = dict(extract_frames(video, afps, wanted, ow, oh, settings["threads"]))
    missing = [i for i in wanted if i not in pixels]
    if missing:
        raise RuntimeError(f"could not extract frames {missing[:5]}")
    for n, r in enumerate(rows, start=1):
        r["label"] = f"f{n:04d}"
        r["start_ms"] = idx_ms(r["start_index"], afps)
        r["end_ms"] = idx_ms(r["end_index"], afps)
        r["frame_ms"] = idx_ms(r["frame_index"], afps)
        r["pixel_sha256"] = hashlib.sha256(pixels[r["frame_index"]]).hexdigest()
    return info, rows, pixels, (ow, oh), len(grid), tau, max_gap


def bundle_hash(source_sha: str, settings: dict, size, rows: list[dict]) -> str:
    core = {
        "source_sha256": source_sha,
        "settings": {k: v for k, v in settings.items() if k != "threads"},
        "size": list(size),
        "frames": [[r["label"], r["frame_index"], r["start_index"], r["end_index"], r["pixel_sha256"]]
                   for r in rows],
    }
    return hashlib.sha256(canonical(core).encode()).hexdigest()


def convert(video: Path, out: Path, settings: dict, sidecar: Path | None) -> dict:
    info, rows, pixels, (ow, oh), analysed, tau, max_gap = analyse(video, settings)
    source_sha = sha256_file(video)
    cues, sub_note = read_subtitles(video, sidecar, info, settings["threads"])

    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    ext = settings["image_format"]
    for r in rows:
        r["file"] = f"frames/{r['label']}_t{r['frame_ms']:08d}.{ext}"
        img = Image.frombytes("RGB", (ow, oh), pixels[r["frame_index"]])
        if ext == "png":
            img.save(out / r["file"], format="PNG", optimize=False, compress_level=6)
        else:
            img.save(out / r["file"], format="JPEG", quality=90, subsampling=0, optimize=False)

    afps = settings["analysis_fps"]
    duration_ms = idx_ms(analysed, afps)
    per_image = image_tokens(ow, oh, settings["profile"])
    b_hash = bundle_hash(source_sha, settings, (ow, oh), rows)

    # ---- Markdown
    md = []
    md.append(f"# {video.name}")
    md.append("")
    md.append("Deterministic conversion of a video into text plus a small set of still frames. "
              "Read the timeline first; open a frame only when you need to see the picture.")
    md.append("")
    md.append(f"- Duration: {clock(duration_ms)} ({info['width']}x{info['height']}, "
              f"{info['frame_rate']} fps, {info['codec']})")
    md.append(f"- Frames kept: {len(rows)} of {analysed} analysed "
              f"({afps} per second), saved at {ow}x{oh}")
    rule = settings.get("rule", "threshold")
    if rule == "equal-change":
        md.append(f"- Selection: one frame per equal share of the picture's cumulative change, "
                  f"{tau} shares; frame limit {settings['max_frames']}")
    elif rule == "uniform":
        md.append(f"- Selection: the middle frame of each of {tau} equal time shares "
                  f"(uniform baseline, no change analysis); frame limit {settings['max_frames']}")
    else:
        limit_note = ("reached, so smaller changes were skipped" if tau > TAU_MIN else "not reached")
        md.append(f"- Frame limit: {settings['max_frames']} ({limit_note})")
    gap_set = Fraction(settings.get("max_gap_seconds", "0"))
    gap_used = Fraction(max_gap, afps) if max_gap else Fraction(0)
    if max_gap:
        raised = f" (raised from {float(gap_set):g} s to fit the frame limit)" if gap_used != gap_set else ""
        md.append(f"- Time limit: a new frame at least every {float(gap_used):g} s where the picture moves{raised}")
    else:
        md.append("- Time limit: none")
    md.append(f"- Subtitles: {sub_note}")
    md.append(f"- Converter: v2md {VERSION}, bundle hash `{b_hash[:16]}`")
    md.append("")
    md.append("## Timeline")
    md.append("")
    md.append("Each row is a stretch of video that one frame stands for. \"still\" means the "
              "picture did not change; \"motion\" means it kept moving and one frame cannot show "
              f"all of it. Boundaries are accurate to about {settings['min_gap_seconds']} s.")
    md.append("")
    md.append("| Frame | Shot | From | To | Picture | Image |")
    md.append("| --- | --- | --- | --- | --- | --- |")
    for r in rows:
        md.append(f"| {r['label']} | {r['shot']} | {clock(r['start_ms'])} | {clock(r['end_ms'])} | "
                  f"{r['motion']} | [{clock(r['frame_ms'])}]({r['file']}) |")
    md.append("")

    if cues:
        md.append("## Subtitles by stretch")
        md.append("")
        for r in rows:
            mine = [c for c in cues if r["start_ms"] <= c[0] < r["end_ms"]]
            if not mine:
                continue
            md.append(f"**{r['label']}** ({clock(r['start_ms'])} to {clock(r['end_ms'])})")
            md.append("")
            for start, _end, text in mine:
                md.append(f"- {clock(start)} {cell(text)}")
            md.append("")
        before = [c for c in cues if c[0] >= rows[-1]["end_ms"]]
        if before:
            md.append("**After the last stretch**")
            md.append("")
            for start, _end, text in before:
                md.append(f"- {clock(start)} {cell(text)}")
            md.append("")

    md.append("## Frames")
    md.append("")
    for r in rows:
        md.append(f"![{r['label']} at {clock(r['frame_ms'])}]({r['file']})")
        md.append("")
    md_text = "\n".join(md)

    text_tokens = len(md_text) // 4      # rough rule of thumb, not a tokenizer
    estimate = None
    if per_image is not None:
        baseline = (duration_ms // 1000) * per_image
        estimate = {
            "profile": settings["profile"],
            "tokens_per_image": per_image,
            "image_tokens_if_all_opened": per_image * len(rows),
            "markdown_tokens_rough": text_tokens,
            "one_frame_per_second_baseline": baseline,
        }
        md_text += (
            "\n## Token estimate\n\n"
            f"- Markdown text alone: about {text_tokens:,} tokens (rough, 4 characters per token)\n"
            f"- Each frame, if opened: {per_image:,} tokens under Claude's published image formula\n"
            f"- All {len(rows)} frames: {per_image * len(rows):,} tokens\n"
            f"- Same video at one frame per second and this size: {baseline:,} tokens\n"
        )
    (out / "video.md").write_text(md_text + "\n", encoding="utf-8")

    manifest = {
        "converter": f"v2md {VERSION}",
        "source": {"name": video.name, "sha256": source_sha, **info},
        "settings": settings,
        "output_size": [ow, oh],
        "analysed_frames": analysed,
        "selection": rule,
        "novelty_threshold": tau if rule == "threshold" else None,
        "equal_change_shares": tau if rule == "equal-change" else None,
        "uniform_shares": tau if rule == "uniform" else None,
        "max_gap_used_seconds": str(gap_used),
        "subtitles": sub_note,
        "bundle_sha256": b_hash,
        "token_estimate": estimate,
        "frames": rows,
    }
    (out / "manifest.json").write_text(canonical(manifest) + "\n", encoding="utf-8")
    return manifest


def verify(video: Path, out: Path) -> bool:
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    settings = manifest["settings"]
    if manifest.get("converter") != f"v2md {VERSION}":
        print(f"note: bundle was written by {manifest.get('converter')}, this is v2md {VERSION}")
    _info, rows, _pixels, size, _n, _tau, _gap = analyse(video, settings)
    again = bundle_hash(sha256_file(video), settings, size, rows)
    ok = again == manifest["bundle_sha256"]
    print(("MATCH " if ok else "MISMATCH ") + again)
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Deterministic video to Markdown converter (prototype)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("convert", help="write video.md, frames/ and manifest.json")
    c.add_argument("video", type=Path)
    c.add_argument("-o", "--out", type=Path, required=True)
    c.add_argument("--max-frames", type=int, default=60, help="upper limit on frames kept (default 60)")
    c.add_argument("--analysis-fps", type=int, default=4, help="frames per second examined (default 4)")
    c.add_argument("--max-edge", type=int, default=640, help="longest side of saved frames (default 640)")
    c.add_argument("--min-gap-seconds", default="1",
                   help="shortest stretch one frame may stand for (default 1)")
    c.add_argument("--max-gap-seconds", default="30",
                   help="longest stretch one frame may stand for while the picture moves; "
                        "0 turns the limit off (default 30)")
    c.add_argument("--rule", choices=["threshold", "equal-change", "uniform"], default="threshold",
                   help="how stretches are found: a novelty threshold raised until the frames "
                        "fit the limit (default), equal shares of the cumulative change, or "
                        "equal time shares (the clock-based baseline)")
    c.add_argument("--profile", choices=["claude", "none"], default="claude",
                   help="size frames to a model's billing grid (default claude: 28-pixel patches)")
    c.add_argument("--image-format", choices=["png", "jpg"], default="png")
    c.add_argument("--subs", type=Path, default=None, help="use this .srt instead of embedded subtitles")
    c.add_argument("--threads", type=int, default=1, help="decoder threads (default 1)")
    v = sub.add_parser("verify", help="re-run the analysis and compare with an existing bundle")
    v.add_argument("video", type=Path)
    v.add_argument("out", type=Path)
    args = ap.parse_args(argv)

    if args.cmd == "verify":
        return 0 if verify(args.video, args.out) else 1
    settings = {
        "analysis_fps": args.analysis_fps,
        "max_frames": args.max_frames,
        "max_edge": args.max_edge,
        "min_gap_seconds": str(args.min_gap_seconds),
        "max_gap_seconds": str(args.max_gap_seconds),
        "rule": args.rule,
        "profile": args.profile,
        "image_format": args.image_format,
        "threads": args.threads,
    }
    m = convert(args.video, args.out, settings, args.subs)
    print(f"{len(m['frames'])} frames kept of {m['analysed_frames']} analysed; "
          f"bundle {m['bundle_sha256'][:16]}; wrote {args.out / 'video.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
