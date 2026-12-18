#!/usr/bin/env python3
"""Pictures for the explainer video, made on the GPU server from bundles already there.

    python3 grid.py RUNS_DIR OUT_DIR

- grid-all.png:  the lecture's 622 frames at one frame a second, as a grid
- grid-kept.png: the same grid, dimmed except the 59 frames the threshold rule keeps at 60
- still-{glsc,unizor,tos}.jpg: one frame of each test video, for the result slides

Needs Pillow. Frames come from the 1 fps bundles (`*-uni-1fps`, `tos4u-734`) and the
threshold bundle `unizor-thr-60`.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

PAGE = (243, 245, 246)          # slide background, as in app.html
ACCENT = (10, 106, 85)
COLS, CELL_W, GAP = 36, 44, 2.67
PAD = 3                         # room for the outline of a frame on the edge
STILLS = {"glsc": ("glsc-uni-1fps", 521_500), "unizor": ("unizor-uni-1fps", 300_500),
          "tos": ("tos4u-734", 90_500)}


def frames(bundle: Path) -> list[dict]:
    return json.loads((bundle / "manifest.json").read_text())["frames"]


def grid(runs: Path, out: Path) -> None:
    ref = frames(runs / "unizor-uni-1fps")
    kept_ms = [f["frame_ms"] for f in frames(runs / "unizor-thr-60")]
    # each kept frame lit on the 1 fps frame nearest in time (those sit at 500, 1500, ... ms)
    lit = {min(range(len(ref)), key=lambda i: abs(ref[i]["frame_ms"] - ms)) for ms in kept_ms}
    w0, h0 = Image.open(runs / "unizor-uni-1fps" / ref[0]["file"]).size
    cell_h = round(CELL_W * h0 / w0)
    rows = -(-len(ref) // COLS)
    size = (round(COLS * (CELL_W + GAP) - GAP) + 2 * PAD, round(rows * (cell_h + GAP) - GAP) + 2 * PAD)
    full, dim = Image.new("RGB", size, PAGE), Image.new("RGB", size, PAGE)
    marks = ImageDraw.Draw(dim)
    for i, f in enumerate(ref):
        x, y = PAD + round((i % COLS) * (CELL_W + GAP)), PAD + round((i // COLS) * (cell_h + GAP))
        thumb = Image.open(runs / "unizor-uni-1fps" / f["file"]).convert("RGB")
        thumb = thumb.resize((CELL_W, cell_h), Image.LANCZOS)
        full.paste(thumb, (x, y))
        if i in lit:
            dim.paste(thumb, (x, y))
        else:
            dim.paste(Image.blend(thumb, Image.new("RGB", thumb.size, PAGE), 0.82), (x, y))
    for i in sorted(lit):
        x, y = PAD + round((i % COLS) * (CELL_W + GAP)), PAD + round((i // COLS) * (cell_h + GAP))
        marks.rectangle((x - 2, y - 2, x + CELL_W + 1, y + cell_h + 1), outline=ACCENT, width=3)
    full.save(out / "grid-all.png")
    dim.save(out / "grid-kept.png")
    print(f"grid {size[0]}x{size[1]}: {len(ref)} frames, {len(lit)} lit of {len(kept_ms)} kept")


def stills(runs: Path, out: Path) -> None:
    for name, (bundle, ms) in STILLS.items():
        f = min(frames(runs / bundle), key=lambda r: abs(r["frame_ms"] - ms))
        Image.open(runs / bundle / f["file"]).convert("RGB").save(out / f"still-{name}.jpg", quality=92)
        print(f"still-{name}.jpg from {bundle} at {f['frame_ms']} ms")


if __name__ == "__main__":
    runs, out = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    grid(runs, out)
    stills(runs, out)
