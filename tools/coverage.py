#!/usr/bin/env python3
"""coverage.py: how well a bundle's kept frames stand for the video they index.

For every analysed frame, measure the noise-gated difference between it and the kept frame
of the stretch it falls in, on the same 64x36 brightness grid and with the same gate that
v2md uses. Lower is better. Report, per bundle:

  mean / median / p90 / max   per-frame error in brightness units per cell
  unrepresented               share of analysed frames whose error is at least TAU_MIN
                              (the smallest change v2md itself treats as "something new")
  worst stretch               the stretch with the highest mean error, and its length

This is a proxy for visual coverage at equal frame counts. It says nothing about what a
model can read from a frame or about answer accuracy; a stretch of fast cutting will always
score badly, whichever frame stands for it.

Usage:
    tools/coverage.py VIDEO BUNDLE [BUNDLE ...]

All bundles must come from VIDEO at the same analysis rate. The video is decoded once.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import v2md  # noqa: E402


def clock(ms: int) -> str:
    return v2md.clock(ms)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    video, bundles = Path(argv[0]), [Path(b) for b in argv[1:]]
    manifests = [json.loads((b / "manifest.json").read_text(encoding="utf-8")) for b in bundles]
    afps = manifests[0]["settings"]["analysis_fps"]
    if any(m["settings"]["analysis_fps"] != afps for m in manifests):
        print("bundles use different analysis rates", file=sys.stderr)
        return 1
    grid = v2md.read_grid(video, afps, 1).astype(np.int16)
    n = len(grid)
    print(f"{n} analysed frames at {afps}/s; error in brightness units per cell (0-255); "
          f"unrepresented = error >= {v2md.TAU_MIN / v2md.CELLS:.2f}")
    print(f"{'bundle':12s} {'rule':12s} {'kept':>4s} {'mean':>6s} {'median':>6s} {'p90':>6s} {'max':>6s} "
          f"{'unrepr.':>7s}  worst stretch")
    for b, m in zip(bundles, manifests):
        err = np.zeros(n, dtype=np.int64)
        worst = (-1, None)
        for r in m["frames"]:
            rep = grid[r["frame_index"]]
            p, q = r["start_index"], min(r["end_index"], n)
            for i in range(p, q):
                err[i] = v2md.gated(grid[i], rep)
            s = int(err[p:q].sum() // (q - p)) if q > p else 0
            if s > worst[0]:
                worst = (s, r)
        per_cell = err / v2md.CELLS
        unrep = int((err >= v2md.TAU_MIN).sum())
        w = worst[1]
        rule = m.get("selection", m["settings"].get("rule", "threshold"))
        print(f"{b.name:12s} {rule:12s} {len(m['frames']):4d} {per_cell.mean():6.2f} "
              f"{np.median(per_cell):6.2f} {np.percentile(per_cell, 90):6.2f} {per_cell.max():6.2f} "
              f"{100 * unrep / n:6.1f}%  {w['label']} {clock(w['start_ms'])}-{clock(w['end_ms'])} "
              f"({(w['end_ms'] - w['start_ms']) / 1000:.0f} s, mean {worst[0] / v2md.CELLS:.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
