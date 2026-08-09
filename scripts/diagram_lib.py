#!/usr/bin/env python3
"""Clean diagram renderer for TU defense documents.

Renders flowchart, use-case, DFD level-0, ER, and Gantt diagrams from JSON
specs to high-resolution PNGs with Times New Roman text (genuine TTF when
installed; otherwise fontconfig's Times New Roman mapping — Liberation Serif,
which is metrically and visually identical in print).

Style contract: white background, black 1.3pt outlines, no axes/grid/ticks or
any other chart artifact — only the diagram shapes, connectors, and labels.
"""

import math
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.patches import (Circle, Ellipse, FancyArrowPatch,
                                FancyBboxPatch, Polygon, Rectangle)

DPI = 200
EDGE = "black"
LW = 1.3
FILL = "white"
GANTT_PLANNED = "#4472C4"
GANTT_DONE = "#70AD47"


def _resolve_font():
    """Prefer a real Times New Roman file; fall back to fc-match's mapping."""
    for f in fm.fontManager.ttflist:
        if f.name.lower() == "times new roman":
            return fm.FontProperties(fname=f.fname)
    try:
        out = subprocess.run(
            ["fc-match", "-f", "%{file}", "Times New Roman"],
            capture_output=True, text=True, timeout=10).stdout.strip()
        if out:
            return fm.FontProperties(fname=out)
    except Exception:
        pass
    return fm.FontProperties(family="serif")


FONT = _resolve_font()
FONT_BOLD = fm.FontProperties(fname=FONT.get_file()) if FONT.get_file() else FONT


def _bold():
    try:
        out = subprocess.run(
            ["fc-match", "-f", "%{file}", "Times New Roman:bold"],
            capture_output=True, text=True, timeout=10).stdout.strip()
        if out:
            return fm.FontProperties(fname=out)
    except Exception:
        pass
    return FONT


FONT_BOLD = _bold()


def _fig(w, h):
    fig = plt.figure(figsize=(w, h), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    ax.set_aspect("equal")
    return fig, ax


def _save(fig, path):
    fig.savefig(path, dpi=DPI, facecolor="white", bbox_inches="tight",
                pad_inches=0.15)
    plt.close(fig)
    print(f"  rendered: {path}")


def _text(ax, x, y, s, size=10, bold=False, ha="center", va="center",
          underline=False):
    t = ax.text(x, y, s, fontproperties=FONT_BOLD if bold else FONT,
                fontsize=size, ha=ha, va=va, color="black")
    if underline:
        t.set_text(s)
        # matplotlib has no underline: draw a thin line under the text extent
        # after layout using annotation of approximate width.
        w = 0.011 * size * len(s) / 2
        ax.plot([x - w, x + w], [y - size * 0.011, y - size * 0.011],
                color="black", lw=0.8)
    return t


def _wrap(s, width=18):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    lines.append(cur)
    return "\n".join(lines)


def _arrow(ax, p1, p2, label=None, lsize=8.5, style="-|>", shrink=0,
           connectionstyle="arc3,rad=0", label_off=(0, 0.09)):
    ax.add_patch(FancyArrowPatch(
        p1, p2, arrowstyle=style, mutation_scale=14, lw=LW, color=EDGE,
        shrinkA=shrink, shrinkB=shrink, connectionstyle=connectionstyle))
    if label:
        mx, my = (p1[0] + p2[0]) / 2 + label_off[0], (p1[1] + p2[1]) / 2 + label_off[1]
        _text(ax, mx, my, label, size=lsize)


def _line(ax, p1, p2):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=EDGE, lw=LW,
            solid_capstyle="round", zorder=1)


# ---------------------------------------------------------------- shapes

def _rect(ax, cx, cy, w, h, label=None, size=10, bold=False, rounded=False):
    if rounded:
        ax.add_patch(FancyBboxPatch(
            (cx - w / 2, cy - h / 2), w, h,
            boxstyle=f"round,pad=0,rounding_size={h / 2.2}",
            fc=FILL, ec=EDGE, lw=LW, zorder=2))
    else:
        ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h, fc=FILL,
                               ec=EDGE, lw=LW, zorder=2))
    if label:
        _text(ax, cx, cy, label, size=size, bold=bold)


def _diamond(ax, cx, cy, w, h, label=None, size=9.5):
    ax.add_patch(Polygon([(cx, cy + h / 2), (cx + w / 2, cy),
                          (cx, cy - h / 2), (cx - w / 2, cy)],
                         closed=True, fc=FILL, ec=EDGE, lw=LW, zorder=2))
    if label:
        _text(ax, cx, cy, label, size=size)


def _parallelogram(ax, cx, cy, w, h, label=None, size=10):
    o = w * 0.12
    ax.add_patch(Polygon([(cx - w / 2 + o, cy + h / 2),
                          (cx + w / 2 + o, cy + h / 2),
                          (cx + w / 2 - o, cy - h / 2),
                          (cx - w / 2 - o, cy - h / 2)],
                         closed=True, fc=FILL, ec=EDGE, lw=LW, zorder=2))
    if label:
        _text(ax, cx, cy, label, size=size)


def _ellipse(ax, cx, cy, w, h, label=None, size=9.5, underline=False):
    ax.add_patch(Ellipse((cx, cy), w, h, fc=FILL, ec=EDGE, lw=LW, zorder=2))
    if label:
        _text(ax, cx, cy, label, size=size, underline=underline)


def _actor(ax, cx, cy, label, scale=1.0):
    """Stick figure actor."""
    s = scale
    ax.add_patch(Circle((cx, cy + 0.42 * s), 0.13 * s, fc=FILL, ec=EDGE,
                        lw=LW, zorder=2))
    _line(ax, (cx, cy + 0.29 * s), (cx, cy - 0.05 * s))          # torso
    _line(ax, (cx - 0.2 * s, cy + 0.18 * s), (cx + 0.2 * s, cy + 0.18 * s))
    _line(ax, (cx, cy - 0.05 * s), (cx - 0.16 * s, cy - 0.33 * s))
    _line(ax, (cx, cy - 0.05 * s), (cx + 0.16 * s, cy - 0.33 * s))
    _text(ax, cx, cy - 0.5 * s, label, size=10, bold=True)


# ---------------------------------------------------------------- diagrams

def draw_flowchart(spec, path):
    nodes = spec["nodes"]
    edges = spec.get("edges")
    n = len(nodes)
    W, ROW = 5.2, 1.05
    H = n * ROW + 0.4
    fig, ax = _fig(W, H)
    pos = {}
    cx = W / 2
    for i, node in enumerate(nodes):
        cy = H - 0.5 - i * ROW
        pos[node["id"]] = (cx, cy)
        label = _wrap(node["label"], 22)
        kind = node.get("type", "process")
        if kind in ("start", "end"):
            _rect(ax, cx, cy, 1.7, 0.52, label, rounded=True, size=10)
        elif kind == "decision":
            _diamond(ax, cx, cy, 2.5, 0.95, label, size=9)
        elif kind == "io":
            _parallelogram(ax, cx, cy, 2.4, 0.55, label, size=9.5)
        else:
            _rect(ax, cx, cy, 2.5, 0.6, label, size=9.5)
    # half-height and half-width of each shape, measured at its centre line
    half = {"start": 0.26, "end": 0.26, "decision": 0.48, "io": 0.28,
            "process": 0.3}
    halfw = {"start": 0.85, "end": 0.85, "decision": 1.25, "io": 1.2,
             "process": 1.25}
    kind_of = {nd["id"]: nd.get("type", "process") for nd in nodes}
    row_of = {nd["id"]: i for i, nd in enumerate(nodes)}
    if edges is None:
        edges = [{"from": nodes[i]["id"], "to": nodes[i + 1]["id"]}
                 for i in range(n - 1)]

    def _channel(e, xc, sign):
        """Orthogonal detour down a side channel: out of the source's side
        vertex, along the channel, back into the target's side vertex."""
        (x1, y1), (x2, y2) = pos[e["from"]], pos[e["to"]]
        w1, w2 = halfw[kind_of[e["from"]]], halfw[kind_of[e["to"]]]
        _line(ax, (x1 + sign * w1, y1), (xc, y1))
        _line(ax, (xc, y1), (xc, y2))
        _arrow(ax, (xc, y2), (x2 + sign * w2, y2), label=None)
        if e.get("label"):
            _text(ax, xc + sign * 0.12, (y1 + y2) / 2, e["label"], size=8.5,
                  ha="left" if sign > 0 else "right")

    for e in edges:
        (x1, y1), (x2, y2) = pos[e["from"]], pos[e["to"]]
        h1, h2 = half[kind_of[e["from"]]], half[kind_of[e["to"]]]
        side = e.get("side")
        rows = row_of[e["to"]] - row_of[e["from"]]
        if side == "right" or (rows <= 0 and not side):  # loop back
            _channel(e, cx + 1.9, +1)
        elif side == "left" or rows > 1:
            # forward edge that skips rows — a straight arrow would cut
            # through every node stacked between them (and drop its label
            # inside one), so detour down the left channel
            _channel(e, cx - 1.9, -1)
        else:
            _arrow(ax, (x1, y1 - h1), (x2, y2 + h2), label=e.get("label"),
                   label_off=(0.35, 0))
    _save(fig, path)


def draw_usecase(spec, path):
    actors = spec["actors"]
    usecases = spec["usecases"]
    assoc = spec.get("associations", [])
    system = spec.get("system", "System")
    n_uc = len(usecases)
    H = max(n_uc * 0.75 + 1.2, len(actors) * 1.6 + 0.8, 4.0)
    W = 8.6
    fig, ax = _fig(W, H)
    # system boundary — actors stay clear of it on both sides
    bx, bw = 2.9, 3.4
    ax.add_patch(Rectangle((bx, 0.3), bw, H - 0.85, fc="none", ec=EDGE,
                           lw=LW, zorder=1))
    _text(ax, bx + bw / 2, H - 0.3, system, size=11, bold=True)
    uc_pos = {}
    first_y, last_y = H - 1.05, 0.85
    for i, uc in enumerate(usecases):
        cy = first_y - i * ((first_y - last_y) / max(n_uc - 1, 1)
                            if n_uc > 1 else 0)
        cx = bx + bw / 2
        uc_pos[uc] = (cx, cy)
        _ellipse(ax, cx, cy, 2.6, 0.58, _wrap(uc, 24), size=9)
    act_pos = {}
    left = [a for i, a in enumerate(actors) if i % 2 == 0]
    right = [a for i, a in enumerate(actors) if i % 2 == 1]
    for group, ax_x in ((left, 1.2), (right, W - 1.0)):
        for i, a in enumerate(group):
            cy = H / 2 + (len(group) - 1) * 0.95 - i * 1.9 if len(group) > 1 \
                else H / 2
            act_pos[a] = (ax_x, cy)
            _actor(ax, ax_x, cy, a)
    for a, uc in assoc:
        (axx, ay), (ux, uy) = act_pos[a], uc_pos[uc]
        if axx < ux:
            _line(ax, (axx + 0.3, ay), (ux - 1.28, uy))
        else:
            _line(ax, (axx - 0.35, ay), (ux + 1.28, uy))
    _save(fig, path)


def draw_dfd0(spec, path):
    process = spec.get("process", "0\nSystem")
    entities = spec["entities"]
    W, H = 8.0, 4.6
    fig, ax = _fig(W, H)
    cx, cy, r = W / 2, H / 2, 0.95
    ax.add_patch(Circle((cx, cy), r, fc=FILL, ec=EDGE, lw=LW, zorder=2))
    _text(ax, cx, cy, _wrap(process.replace("\\n", "\n"), 14), size=10,
          bold=True)
    n = len(entities)
    slots = []
    if n == 1:
        slots = [(1.3, cy)]
    elif n == 2:
        slots = [(1.3, cy), (W - 1.3, cy)]
    elif n == 3:
        slots = [(1.3, cy), (W - 1.3, H - 0.9), (W - 1.3, 0.9)]
    else:
        slots = [(1.3, H - 0.9), (1.3, 0.9), (W - 1.3, H - 0.9),
                 (W - 1.3, 0.9)][:n]
    for (ex, ey), ent in zip(slots, entities):
        _rect(ax, ex, ey, 1.75, 0.62, _wrap(ent["name"], 16), size=10,
              bold=True)
        # unit vector entity -> process
        dx, dy = cx - ex, cy - ey
        d = math.hypot(dx, dy)
        ux, uy = dx / d, dy / d
        # perpendicular offset so in/out arrows don't overlap
        px, py = -uy * 0.16, ux * 0.16
        start = (ex + ux * 1.0 + px, ey + uy * 0.5 + py)
        end = (cx - ux * (r + 0.06) + px, cy - uy * (r + 0.06) + py)
        for flow in ent.get("inputs", [])[:1]:
            _arrow(ax, start, end, connectionstyle="arc3,rad=0.12")
            mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
            _text(ax, mx + px * 3.2, my + py * 3.2 + 0.14,
                  _wrap(flow, 20), size=8.5)
        start2 = (cx - ux * (r + 0.06) - px, cy - uy * (r + 0.06) - py)
        end2 = (ex + ux * 1.0 - px, ey + uy * 0.5 - py)
        for flow in ent.get("outputs", [])[:1]:
            _arrow(ax, start2, end2, connectionstyle="arc3,rad=0.12")
            mx, my = (start2[0] + end2[0]) / 2, (start2[1] + end2[1]) / 2
            _text(ax, mx - px * 3.2, my - py * 3.2 - 0.14,
                  _wrap(flow, 20), size=8.5)
    _save(fig, path)


def draw_er(spec, path):
    entities = spec["entities"]
    rels = spec.get("relationships", [])
    n = len(entities)
    COL = 3.3
    W = max(n * COL + 0.8, 6.0)
    H = 4.9
    fig, ax = _fig(W, H)
    mid_y = H / 2
    pos = {}
    for i, ent in enumerate(entities):
        cx = 0.4 + COL / 2 + i * COL
        pos[ent["name"]] = cx
        _rect(ax, cx, mid_y, 1.65, 0.6, ent["name"], size=10.5, bold=True)
        attrs = ent.get("attributes", [])[:6]
        key = ent.get("key")
        above = i % 2 == 0
        base_y = mid_y + 1.15 if above else mid_y - 1.15
        row2_y = mid_y + 2.0 if above else mid_y - 2.0
        for j, a in enumerate(attrs):
            row = j // 3
            k = j % 3
            count_in_row = min(3, len(attrs) - row * 3)
            axx = cx + (k - (count_in_row - 1) / 2) * 1.35
            ayy = base_y if row == 0 else row2_y
            _ellipse(ax, axx, ayy, 1.2, 0.46, a, size=8,
                     underline=(a == key))
            _line(ax, (cx, mid_y + (0.3 if above else -0.3)),
                  (axx, ayy - (0.23 if above else -0.23)))
    for rel in rels:
        x1, x2 = pos[rel["from"]], pos[rel["to"]]
        if x1 > x2:
            x1, x2 = x2, x1
        dx_ = (x1 + x2) / 2
        _diamond(ax, dx_, mid_y, 1.45, 0.75, _wrap(rel["label"], 10), size=8.5)
        _line(ax, (x1 + 0.83, mid_y), (dx_ - 0.73, mid_y))
        _line(ax, (dx_ + 0.73, mid_y), (x2 - 0.83, mid_y))
        card = rel.get("cardinality", "1:N").split(":")
        _text(ax, x1 + 1.0, mid_y + 0.18, card[0], size=9)
        _text(ax, x2 - 1.0, mid_y + 0.18, card[-1], size=9)
    _save(fig, path)


def draw_gantt(spec, path):
    tasks = spec["tasks"]
    periods = spec.get("periods", 12)
    n_periods = periods if isinstance(periods, int) else len(periods)
    labels = ([str(i) for i in range(1, n_periods + 1)]
              if isinstance(periods, int) else [str(x) for x in periods])
    unit = spec.get("unit", "Weeks")
    fig = plt.figure(figsize=(7.6, 0.55 * len(tasks) + 1.3), dpi=DPI)
    ax = fig.add_subplot(111)
    any_done = False
    for i, task in enumerate(reversed(tasks)):
        start, end = task["start"] - 1, task["end"]
        done_until = task.get("done_until", 0)
        if done_until >= task["start"]:
            any_done = True
            ax.barh(i, done_until - start, left=start, height=0.55,
                    color=GANTT_DONE, edgecolor=EDGE, lw=0.8)
            if end > done_until:
                ax.barh(i, end - done_until, left=done_until, height=0.55,
                        color=GANTT_PLANNED, edgecolor=EDGE, lw=0.8)
        else:
            ax.barh(i, end - start, left=start, height=0.55,
                    color=GANTT_PLANNED, edgecolor=EDGE, lw=0.8)
    ax.set_yticks(range(len(tasks)))
    ax.set_yticklabels([t["name"] for t in reversed(tasks)],
                       fontproperties=FONT, fontsize=10)
    ax.set_xticks(range(n_periods + 1))
    ax.set_xticklabels([""] + labels, fontproperties=FONT, fontsize=9)
    ax.set_xlim(0, n_periods)
    ax.set_ylim(-0.6, len(tasks) - 0.4)
    ax.set_xlabel(unit, fontproperties=FONT, fontsize=10)
    ax.grid(axis="x", color="#BBBBBB", lw=0.6)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(EDGE)
    ax.tick_params(length=0)
    handles = [Rectangle((0, 0), 1, 1, fc=GANTT_PLANNED, ec=EDGE, lw=0.8)]
    names = ["Planned"]
    if any_done:
        handles.insert(0, Rectangle((0, 0), 1, 1, fc=GANTT_DONE, ec=EDGE,
                                    lw=0.8))
        names.insert(0, "Completed")
    leg = ax.legend(handles, names, loc="upper center",
                    bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False)
    for t in leg.get_texts():
        t.set_fontproperties(FONT)
        t.set_fontsize(9)
    fig.tight_layout()
    _save(fig, path)


RENDERERS = {
    "flowchart": draw_flowchart,
    "usecase": draw_usecase,
    "dfd0": draw_dfd0,
    "er": draw_er,
    "gantt": draw_gantt,
}


def render(spec, path):
    kind = spec["type"]
    if kind not in RENDERERS:
        raise ValueError(f"unknown diagram type {kind!r} "
                         f"(known: {sorted(RENDERERS)})")
    RENDERERS[kind](spec, path)
    return path
