#!/usr/bin/env python3
"""Assemble the explainer video from rendered slides and recorded takes (runs on the GPU server).

    python3 assemble.py BUILD_DIR

BUILD_DIR holds slides/ (PNGs and slides.json from render.js) and takes/ (frames and
take.json from capture.mjs). Writes BUILD_DIR/video-to-markdown.mp4 (1920x1080, 30 fps,
H.264, a silent audio track) and BUILD_DIR/chapters.txt. Needs ffmpeg on PATH.

Builds within a slide cross-fade; scenes fade through the page colour. The wait while
the server works in the link take is played faster, and the take itself says so on
screen ("SPED UP").
"""
import json
import subprocess
import sys
from pathlib import Path

FPS, SIZE, PAGE = 30, (1920, 1080), "0xf3f5f6"
XFADE, EDGE = 0.4, 0.35          # cross-fade between builds; fade in and out of a scene
SCENES = ["title", "frames", "file", "how", "take:link", "take:file", "settings", "agent", "saves",
          "method", "r-glsc", "r-unizor", "r-tos", "limits", "short", "credits"]
CHAPTERS = {"title": "What it is", "frames": "Why video costs so many tokens", "how": "How to use it",
            "settings": "Settings, and handing the file to an agent", "saves": "What it saves",
            "limits": "Where it falls short", "short": "In short"}
# Link take: from when the "SPED UP" caption is up until the result appears, squeezed into this many seconds.
SQUEEZE = {"link": ("convert", 2.5, "done", 0.0, 5.0)}
ENCODE = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
          "-g", str(2 * FPS), "-movflags", "+faststart"]


def ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return float(out)


def edges(length: float) -> str:
    return (f"fade=t=in:st=0:d={EDGE}:color={PAGE},"
            f"fade=t=out:st={length - EDGE:.3f}:d={EDGE}:color={PAGE},format=yuv420p")


def slide_clip(build: Path, slide: dict, out: Path) -> None:
    holds = [b["hold"] for b in slide["builds"]]
    args, chain = [], []
    for b, h in zip(slide["builds"], holds):
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{h + XFADE:.3f}", "-i", str(build / "slides" / b["file"])]
    label, offset = "[0:v]", 0.0
    for i in range(1, len(holds)):
        offset += holds[i - 1]
        chain.append(f"{label}[{i}:v]xfade=transition=fade:duration={XFADE}:offset={offset:.3f}[x{i}]")
        label = f"[x{i}]"
    length = sum(holds) + XFADE
    chain.append(f"{label}scale={SIZE[0]}:{SIZE[1]},fps={FPS},{edges(length)}[v]")
    ffmpeg([*args, "-filter_complex", ";".join(chain), "-map", "[v]", "-t", f"{length:.3f}", *ENCODE, str(out)])


def take_clip(build: Path, name: str, out: Path) -> None:
    folder = build / "takes" / name
    take = json.loads((folder / "take.json").read_text())
    marks = {m["label"]: m["t"] for m in take["markers"]}
    start, end = marks["start"] + 0.3, marks["end"]
    # piecewise-linear map from recording time to video time
    points = [(start, 0.0), (end, end - start)]
    if name in SQUEEZE:
        a_mark, a_off, b_mark, b_off, seconds = SQUEEZE[name]
        a, b = marks[a_mark] + a_off, marks[b_mark] + b_off
        points = [(start, 0.0), (a, a - start), (b, a - start + seconds), (end, a - start + seconds + end - b)]
        print(f"  {name}: {b - a:.1f} s of waiting played in {seconds} s ({(b - a) / seconds:.1f}x)")

    def when(t: float) -> float:
        t = min(max(t, start), end)
        for (t0, v0), (t1, v1) in zip(points, points[1:]):
            if t <= t1:
                return v0 + (t - t0) * (v1 - v0) / (t1 - t0)
        return points[-1][1]

    frames = [f for f in take["frames"]]
    # the frame on screen at the start, then every later one
    first = max((i for i, f in enumerate(frames) if f["t"] <= start), default=0)
    frames = frames[first:]
    lines = ["ffconcat version 1.0"]
    for f, nxt in zip(frames, frames[1:] + [None]):
        d = (when(nxt["t"]) if nxt else when(end)) - when(f["t"])
        if d <= 0:
            continue
        lines += [f"file '{folder / f['file']}'", f"duration {d:.6f}"]
    lines.append(f"file '{folder / frames[-1]['file']}'")
    (folder / "concat.txt").write_text("\n".join(lines) + "\n")
    length = when(end)
    ffmpeg(["-f", "concat", "-safe", "0", "-i", str(folder / "concat.txt"),
            "-vf", f"fps={FPS},scale={SIZE[0]}:{SIZE[1]},{edges(length)}", "-t", f"{length:.3f}", *ENCODE, str(out)])


def main() -> None:
    build = Path(sys.argv[1]).expanduser().resolve()     # concat lists need absolute paths
    slides = {s["slide"]: s for s in json.loads((build / "slides" / "slides.json").read_text())}
    clips_dir = build / "clips"
    clips_dir.mkdir(exist_ok=True)
    clips, chapters, at = [], [], 0.0
    for scene in SCENES:
        out = clips_dir / f"{len(clips):02d}-{scene.replace(':', '-')}.mp4"
        if scene.startswith("take:"):
            take_clip(build, scene[5:], out)
        else:
            slide_clip(build, slides[scene], out)
        if scene in CHAPTERS:
            chapters.append(f"{int(at // 60)}:{int(at % 60):02d} {CHAPTERS[scene]}")
        length = duration(out)
        print(f"{scene:12} {length:6.1f} s  from {at:6.1f} s")
        at += length
        clips.append(out)
    (clips_dir / "list.txt").write_text("".join(f"file '{c}'\n" for c in clips))
    joined = clips_dir / "joined.mp4"
    ffmpeg(["-f", "concat", "-safe", "0", "-i", str(clips_dir / "list.txt"), "-c", "copy", str(joined)])
    final = build / "video-to-markdown.mp4"
    ffmpeg(["-i", str(joined), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", str(final)])
    (build / "chapters.txt").write_text("\n".join(chapters) + "\n")
    print(f"total {duration(final):.1f} s -> {final}")
    print("\n".join(chapters))


if __name__ == "__main__":
    main()
