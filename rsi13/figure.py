"""The growth of the chains as a picture:  python -m rsi13.figure DIR/reading.json OUT.svg"""
from __future__ import annotations

import json
import sys
from pathlib import Path

W, H, LEFT, RIGHT, TOP, BOTTOM = 900, 470, 56, 290, 26, 58
PAPER, INK, SOFT, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
LINES = (("open", "#257de0", "it remembers what it finds out"), ("closed", "#f47230", "the same system, but it does not"))
BEFORE = 62.3                                                    # where RSI-12 came to rest, on the same quantities (rsi12/README.md)


def draw(reading: dict, purse: str = "1e+05") -> str:
    G = len(reading["plan"]["units"])
    rows = {kind: [[c["minds"][str(g)]["found"][purse] for g in range(G + 1)] for k, c in reading["growth"]["chains"].items() if k.split(" ")[0] == kind] for kind, *_ in LINES}
    top = 10 * (int(max(max(map(max, r)) for r in rows.values() if r) // 10) + 1)
    x, y = lambda g: LEFT + g * (W - LEFT - RIGHT) / G, lambda v: TOP + (1 - v / top) * (H - TOP - BOTTOM)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif" font-size="13">',
           f'<rect width="{W}" height="{H}" fill="{PAPER}"/>']
    text = lambda a, b, s, anchor="start", fill=SOFT, more="": out.append(f'<text x="{a:.1f}" y="{b:.1f}" text-anchor="{anchor}" fill="{fill}"{more}>{s}</text>')
    line = lambda pts, colour, width, faint=1.0: out.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-opacity="{faint}" stroke-linejoin="round" stroke-linecap="round"/>')
    for v in range(0, top + 1, 10):
        out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{GRID}" stroke-width="1"/>')
        text(LEFT - 10, y(v) + 4.5, f"{v}%", "end")
    for g in range(G + 1):
        text(x(g), H - BOTTOM + 22, "birth" if g == 0 else str(g), "middle")
    text(x(G / 2), H - 12, "levels: how many times the system has made its successor", "middle")
    out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(BEFORE):.1f}" y2="{y(BEFORE):.1f}" stroke="{SOFT}" stroke-width="1.5" stroke-dasharray="5 5"/>')
    labels = [(y(BEFORE), f"{BEFORE:.0f}%, where RSI-12 came to rest", "", SOFT)]
    for kind, colour, name in LINES:
        if not rows[kind]:
            continue
        for r in rows[kind]:
            line([(x(g), y(v)) for g, v in enumerate(r)], colour, 1, 0.35)
        mean = [sum(c) / len(c) for c in zip(*rows[kind])]
        line([(x(g), y(v)) for g, v in enumerate(mean)], colour, 2.5)
        for g, v in enumerate(mean):
            out.append(f'<circle cx="{x(g):.1f}" cy="{y(v):.1f}" r="4.5" fill="{colour}" stroke="{PAPER}" stroke-width="2"/>')
        labels.append((y(mean[-1]), f"{mean[-1]:.0f}%, {kind}", name, INK))
    at = -1e9
    for b, head, more, fill in sorted(labels):                   # labels keep clear of each other
        b = max(b, at)
        text(W - RIGHT + 14, b + 4.5, head, fill=fill, more=' font-weight="600"' if more else "")
        if more:
            text(W - RIGHT + 14, b + 21, more)
        at = b + (42 if more else 24)
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(draw(json.loads(Path(sys.argv[1]).read_text())))
