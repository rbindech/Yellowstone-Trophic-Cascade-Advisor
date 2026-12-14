"""Generic SVG rendering of a food web, laid out by trophic level."""
from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Set, Tuple

FILL = {"carnivore": "#E8A838", "herbivore": "#7FD6BF", "producer": "#B7DD7A"}
INK, EDGE, RED, GOLD, GREEN, GREY = "#1F2933", "#44515B", "#B3402A", "#9A6A00", "#1F6F5C", "#DDE1E4"
W, NODE_W, NODE_H, ROW = 1000, 150, 60, 150


def levels(kb) -> Dict[str, int]:
    prey: Dict[str, List[str]] = {n: [] for n in kb.species}
    for a, b in kb.pairs():
        prey[a].append(b)
    memo: Dict[str, int] = {}

    def level(x: str) -> int:
        if x not in memo:
            memo[x] = 1 if not prey[x] else 1 + max(level(y) for y in prey[x])
        return memo[x]

    return {n: level(n) for n in kb.species}


def layout(kb) -> Dict[str, Tuple[float, float]]:
    lv = levels(kb)
    top = max(lv.values())
    rows = {k: sorted((n for n in lv if lv[n] == k), key=lambda n: (kb.species[n].habitat, n)) for k in range(1, top + 1)}
    prey = {n: [b for a, b in kb.pairs() if a == n] for n in kb.species}
    x: Dict[str, float] = {}
    for k in rows:
        for i, n in enumerate(rows[k]):
            x[n] = W * (i + 0.5) / len(rows[k])
    for _ in range(3):  # barycentre sweeps to reduce crossings
        for k in range(top, 0, -1):
            def key(n):
                ps = prey[n]
                return sum(x[p] for p in ps) / len(ps) if ps else x[n]
            rows[k].sort(key=key)
            for i, n in enumerate(rows[k]):
                x[n] = W * (i + 0.5) / len(rows[k])
    return {n: (x[n], 50 + (top - lv[n]) * ROW) for n in kb.species}


def _arrow(x1, y1, x2, y2, color, width=2.5, dash=None, head=12):
    ang = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - head * math.cos(ang), y2 - head * math.sin(ang)
    px, py = -math.sin(ang) * head * 0.45, math.cos(ang) * head * 0.45
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s"%s/>'
            '<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>') % (
        x1, y1, bx, by, color, width, d, x2, y2, bx + px, by + py, bx - px, by - py, color)


def render_svg(kb, removed: Iterable[str] = (), released: Iterable[str] = (), exposed: Iterable[str] = (),
               cut_off: Iterable[str] = (), new_link: Optional[Tuple[str, str]] = None, rejected: bool = False) -> str:
    """Draw the baseline food web with the consequences of a scenario highlighted."""
    removed, released, exposed, cut_off = set(removed), set(released), set(exposed), set(cut_off)
    pos = layout(kb)
    lv = levels(kb)
    top = max(lv.values())
    height = 100 + (top - 1) * ROW + NODE_H
    out = ['<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Food web" '
           'font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">' % (W, height)]
    pairs = kb.pairs() + ([new_link] if new_link and new_link not in kb.pairs() else [])
    outs: Dict[str, List[str]] = {}
    ins: Dict[str, List[str]] = {}
    for a, b in pairs:
        outs.setdefault(a, []).append(b)
        ins.setdefault(b, []).append(a)
    for a, b in pairs:
        i, j = sorted(outs[a], key=lambda n: pos[n][0]).index(b), sorted(ins[b], key=lambda n: pos[n][0]).index(a)
        ox = (i - (len(outs[a]) - 1) / 2) * 30
        ix = (j - (len(ins[b]) - 1) / 2) * 30
        ax, ay = pos[a][0] + ox, pos[a][1] + NODE_H / 2
        bx, by = pos[b][0] + ix, pos[b][1] - NODE_H / 2
        if (a, b) == new_link:
            col, dash, w = (RED, "8 5", 3.5) if rejected else (GREEN, "8 5", 3.5)
        elif a in removed or b in removed:
            col, dash, w = RED, "8 5", 2.5
        elif lv[a] - lv[b] > 1:  # edge skipping a level: lighter, so it reads as passing behind the boxes
            col, dash, w = "#9AA5AD", None, 1.8
        else:
            col, dash, w = EDGE, None, 2.5
        out.append(_arrow(ax, ay, bx, by, col, w, dash))
    for n, (x, y) in pos.items():
        kind = kb.species[n].kind
        fill, stroke, sw, dash, sub = FILL[kind], "none", 0, "", kind
        if n in removed:
            fill, stroke, sw, dash, sub = "#fff", RED, 3, ' stroke-dasharray="8 5"', "removed"
        elif n in released:
            stroke, sw, sub = RED, 4, "released"
        elif n in exposed:
            stroke, sw, sub = RED, 4, "exposed"
        elif n in cut_off:
            fill, sub = GREY, "cut off"
        out.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" rx="12" fill="%s" stroke="%s" stroke-width="%s"%s/>'
                   % (x - NODE_W / 2, y - NODE_H / 2, NODE_W, NODE_H, fill, stroke, sw, dash))
        out.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="22" font-weight="700" fill="%s">%s</text>'
                   % (x, y - 2, RED if n in removed else INK, n.replace("_", " ")))
        out.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="15" fill="%s">%s</text>'
                   % (x, y + 20, RED if n in removed else INK, sub))
    out.append("</svg>")
    return "".join(out)
