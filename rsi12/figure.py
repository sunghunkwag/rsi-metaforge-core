"""The growth of the chains as a picture:  python -m rsi12.figure DIR/reading.json OUT.svg"""
from __future__ import annotations

import json
import sys
from pathlib import Path

W, H, LEFT, RIGHT, TOP, BOTTOM = 860, 430, 56, 250, 26, 58
PAPER, INK, SOFT, GRID, CHAIN, ONCE = "#ffffff", "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"


def draw(reading: dict, purse: str = "1e+05") -> str:
    rows = [{n: m["found"][purse] for n, m in c["minds"].items()} for c in reading["growth"]["chains"].values()]
    G = max(int(n) for n in rows[0] if n.isdigit())
    own = [[r[str(g)] for g in range(G + 1)] for r in rows]
    once = [[r[f"once{g}"] for g in range(2, G + 1)] for r in rows]
    top = 10 * (int(max(map(max, own)) // 10) + 1)
    x, y = lambda g: LEFT + g * (W - LEFT - RIGHT) / G, lambda v: TOP + (1 - v / top) * (H - TOP - BOTTOM)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif" font-size="13">',
           f'<rect width="{W}" height="{H}" fill="{PAPER}"/>']
    text = lambda a, b, s, anchor="start", fill=SOFT, more="": out.append(f'<text x="{a:.1f}" y="{b:.1f}" text-anchor="{anchor}" fill="{fill}"{more}>{s}</text>')
    line = lambda pts, colour, width, faint=1.0: out.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-opacity="{faint}" stroke-linejoin="round" stroke-linecap="round"/>')
    dot = lambda a, b, colour: out.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4.5" fill="{colour}" stroke="{PAPER}" stroke-width="2"/>')
    for v in range(0, top + 1, 10):
        out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{GRID}" stroke-width="1"/>')
        text(LEFT - 10, y(v) + 4.5, f"{v}%", "end")
    for g in range(G + 1):
        text(x(g), H - BOTTOM + 22, "birth" if g == 0 else str(g), "middle")
    text(x(G / 2), H - 12, "levels: how many times the system has made its successor", "middle")
    for r in once:
        line([(x(g + 2), y(v)) for g, v in enumerate(r)], ONCE, 1, 0.35)
    for r in own:
        line([(x(g), y(v)) for g, v in enumerate(r)], CHAIN, 1, 0.35)
    mean = lambda m: [sum(c) / len(c) for c in zip(*m)]
    for pts, colour, name, first in ((mean(once), ONCE, ("one long generation", "with the same budget"), 2), (mean(own), CHAIN, (f"mean of {len(own)} chains", "each level improves the next"), 0)):
        p = [(x(g + first), y(v)) for g, v in enumerate(pts)]
        line(p, colour, 2.5)
        for a, b in p:
            dot(a, b, colour)
        text(p[-1][0] + 14, p[-1][1] + 1, f"{pts[-1]:.0f}%, {name[0]}", fill=INK, more=' font-weight="600"')
        text(p[-1][0] + 14, p[-1][1] + 18, name[1])
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(draw(json.loads(Path(sys.argv[1]).read_text())))
