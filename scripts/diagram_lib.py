#!/usr/bin/env python3
"""Clean diagram renderer for TU defense documents.

Renders flowchart, use-case, DFD level-0, ER, software development model, and
Gantt diagrams from JSON specs to high resolution PNGs with Times New Roman
text (genuine TTF when installed, otherwise fontconfig's Times New Roman
mapping, Liberation Serif, which is metrically and visually identical in
print).

Style contract: white background, black 1.3pt outlines, no axes, grid, ticks
or any other chart artifact. Only the diagram shapes, connectors, and labels.
The Gantt keeps its period grid and legend, and the model figure is pure
shapes.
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
GANTT_PLANNED_DARK = "#2F4E85"   # increment span bar
GANTT_DONE_DARK = "#4A7A30"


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
    """Greedy wrap that keeps any line break the caller wrote deliberately."""
    out = []
    for para in str(s).split("\n"):
        words, lines, cur = para.split(), [], ""
        for w in words:
            if len(cur) + len(w) + 1 > width and cur:
                lines.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        lines.append(cur)
        out.extend(lines)
    return "\n".join(out)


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
            # forward edge that skips rows, a straight arrow would cut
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
    # system boundary, actors stay clear of it on both sides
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
    """Project schedule.

    Two shapes are accepted. The preferred one groups the work by increment
    (or iteration), so the chart shows the lifecycle repeating inside each
    delivery rather than running once across the whole project:

        "increments": [{"name": "Increment 1: Login",
                        "tasks": [{"name": "Requirements", ...}, ...]}, ...]

    The legacy flat "tasks" list still renders, but a flat schedule of
    Requirements then Design then Implementation then Testing is a waterfall
    plan whatever the Methodology chapter claims, so check_content.py rejects
    it whenever methodology_model is declared.
    """
    periods = spec.get("periods", 12)
    n_periods = periods if isinstance(periods, int) else len(periods)
    labels = ([str(i) for i in range(1, n_periods + 1)]
              if isinstance(periods, int) else [str(x) for x in periods])
    unit = spec.get("unit", "Weeks")

    groups = spec.get("increments")
    # rows top to bottom: (kind, label, start, end, done_until)
    rows = []
    if groups:
        for grp in groups:
            tasks = grp.get("tasks", [])
            gs = min(int(t["start"]) for t in tasks)
            ge = max(int(t["end"]) for t in tasks)
            gd = max(int(t.get("done_until", 0)) for t in tasks)
            rows.append(("group", grp.get("name", ""), gs, ge, gd))
            for t in tasks:
                rows.append(("task", "    " + t["name"], int(t["start"]),
                             int(t["end"]), int(t.get("done_until", 0))))
    else:
        for t in spec["tasks"]:
            rows.append(("task", t["name"], int(t["start"]), int(t["end"]),
                         int(t.get("done_until", 0))))

    n = len(rows)
    # A schedule laid out for a portrait text column is nearly square, which
    # wastes half of a 16:9 slide. The slide variant is wider and tighter.
    wide = bool(spec.get("_slide"))
    fs = 11 if wide else 9
    fig = plt.figure(
        figsize=(10.6 if wide else 6.6,
                 (0.235 if wide else 0.23) * n + 1.25), dpi=DPI)
    ax = fig.add_subplot(111)
    any_done = False

    # y = 0 at the bottom, so the first authored row must sit at the top
    def y_of(i):
        return n - 1 - i

    # soft banding behind alternate increments, to read the groups apart
    if groups:
        band_start, band_i = None, 0
        for i, (kind, *_rest) in enumerate(rows):
            if kind == "group":
                if band_start is not None and band_i % 2 == 1:
                    ax.axhspan(y_of(i - 1) - 0.5, y_of(band_start) + 0.5,
                               color="#F2F2F2", zorder=0)
                band_start, band_i = i, band_i + 1
        if band_start is not None and band_i % 2 == 1:
            ax.axhspan(y_of(n - 1) - 0.5, y_of(band_start) + 0.5,
                       color="#F2F2F2", zorder=0)

    for i, (kind, _label, start, end, done_until) in enumerate(rows):
        y = y_of(i)
        x0, x1 = start - 1, end
        h = 0.30 if kind == "group" else 0.52
        fc_done, fc_plan = GANTT_DONE, GANTT_PLANNED
        if kind == "group":
            fc_done, fc_plan = GANTT_DONE_DARK, GANTT_PLANNED_DARK
        if done_until >= start:
            any_done = True
            ax.barh(y, done_until - x0, left=x0, height=h, color=fc_done,
                    edgecolor=EDGE, lw=0.7, zorder=3)
            if end > done_until:
                ax.barh(y, end - done_until, left=done_until, height=h,
                        color=fc_plan, edgecolor=EDGE, lw=0.7, zorder=3)
        else:
            ax.barh(y, x1 - x0, left=x0, height=h, color=fc_plan,
                    edgecolor=EDGE, lw=0.7, zorder=3)

    ax.set_yticks(range(n))
    ax.set_yticklabels([rows[n - 1 - i][1] for i in range(n)],
                       fontproperties=FONT, fontsize=fs)
    for tick, (kind, *_r) in zip(reversed(ax.get_yticklabels()), rows):
        if kind == "group":
            tick.set_fontproperties(FONT_BOLD)
            tick.set_fontsize(fs + 0.5)
    ax.set_xticks(range(n_periods + 1))
    ax.set_xticklabels([""] + labels, fontproperties=FONT, fontsize=fs)
    ax.set_xlim(0, n_periods)
    ax.set_ylim(-0.7, n - 0.3)
    ax.set_xlabel(unit, fontproperties=FONT, fontsize=fs + 1)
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
    if groups:
        handles.append(Rectangle((0, 0), 1, 1, fc=GANTT_PLANNED_DARK, ec=EDGE,
                                 lw=0.8))
        names.append(f"{'Increment' if 'ncrement' in rows[0][1] else 'Cycle'} "
                     f"span")
    leg = ax.legend(handles, names, loc="upper center",
                    bbox_to_anchor=(0.5, -0.55 / (0.235 * n + 1.25) - 0.06),
                    ncol=len(names), frameon=False)
    for t in leg.get_texts():
        t.set_fontproperties(FONT)
        t.set_fontsize(fs)
    fig.tight_layout()
    _save(fig, path)


# ------------------------------------------------- software development model

DEFAULT_INC_PHASES = ["Requirements", "Design", "Implementation", "Testing"]
DEFAULT_ITER_PHASES = ["Planning", "Requirements", "Design", "Implementation",
                       "Testing", "Evaluation"]


def _model_incremental(spec, path):
    """Each increment repeats the whole lifecycle and delivers running software.

    This is the figure that stops a reader mistaking the project for a
    waterfall: the phase boxes appear once per increment, not once in total,
    and every column ends in something that runs. Increments read left to
    right, and each delivery adds to the one before it.

    Authored at its printed width (5.9in of a 5.77in text column, so the
    builder scales it by roughly 1.0), which keeps the label point sizes below
    honest instead of shrinking to nothing on the page.
    """
    phases = spec.get("phases") or DEFAULT_INC_PHASES
    incs = spec["increments"]
    n, m = len(incs), len(phases)

    # _save pads the tight bbox by 0.15in on each side, so lay the content
    # out 0.3in narrower than the width the document will insert it at. That
    # keeps the scale factor at ~1.0 and the point sizes below honest.
    W = float(spec.get("width_in", 5.77)) - 0.30
    # Point sizes track the width, but capped: past about 1.35x the figure
    # grows taller as fast as it grows wider and stops filling the slide.
    fs = min(W / 5.47, 1.35)
    col_w = (W - 0.24) / n
    bw = col_w - 0.18
    bh, vgap = 0.40 * fs, 0.17 * fs
    # Wrap widths are measured against the box in *unscaled* inches, because
    # the font grows with fs too. Wrapping on the scaled width would let each
    # line hold more characters at a larger size, and the text would spill.
    bwu = bw / fs
    head_wrap = max(12, int(bwu * 15))
    phase_wrap = max(9, int(bwu * 13))
    del_wrap = max(11, int(bwu * 15))

    heads = [_wrap(inc.get("name", f"Increment {i + 1}"), head_wrap)
             for i, inc in enumerate(incs)]
    dels = [_wrap("Working software\n" + inc["delivers"] if inc.get("delivers")
                  else "Working software", del_wrap) for inc in incs]

    def block_h(texts, pt):
        """Height a wrapped label needs, in figure inches."""
        rows = max(t.count("\n") + 1 for t in texts)
        return rows * pt * fs * 1.30 / 72

    head_h = block_h(heads, 7.5) + 0.10 * fs
    del_h = block_h(dels, 6.5) + 0.18 * fs
    H = (0.30 + head_h + m * bh + (m - 1) * vgap + 0.26 * fs + del_h
         + 0.42) * 1.0

    fig, ax = _fig(W, H)
    _text(ax, W / 2, H - 0.14, spec.get(
        "heading", "Every increment repeats the full lifecycle and delivers a "
                   "working subset of the system"), size=7.5 * fs)

    y_head = H - 0.34 - head_h / 2
    y_first = H - 0.34 - head_h - bh / 2
    y_del = y_first - (m - 1) * (bh + vgap) - bh / 2 - 0.26 * fs - del_h / 2

    for i, inc in enumerate(incs):
        cx = 0.12 + col_w / 2 + i * col_w
        _text(ax, cx, y_head, heads[i], size=7.5 * fs, bold=True)
        for j, phase in enumerate(phases):
            cy = y_first - j * (bh + vgap)
            _rect(ax, cx, cy, bw, bh, _wrap(phase, phase_wrap), size=6.8 * fs)
            if j:
                _arrow(ax, (cx, cy + bh / 2 + vgap), (cx, cy + bh / 2))
        last_y = y_first - (m - 1) * (bh + vgap) - bh / 2
        _arrow(ax, (cx, last_y), (cx, y_del + del_h / 2))
        _rect(ax, cx, y_del, bw, del_h, dels[i], size=6.5 * fs, rounded=True)
        if i:
            _arrow(ax, (cx - col_w + bw / 2, y_del), (cx - bw / 2, y_del))
            _text(ax, cx - col_w / 2, y_del + del_h / 2 + 0.09 * fs,
                  "adds to", size=6.5 * fs)
    _save(fig, path)


def _model_iterative(spec, path):
    """One lifecycle walked repeatedly, each pass refining the whole system."""
    phases = spec.get("phases") or DEFAULT_ITER_PHASES
    m = len(phases)
    W = float(spec.get("width_in", 5.77)) - 0.30
    fs = min(W / 5.47, 1.35)
    bw, bh = 1.34 * fs, 0.46 * fs
    Rx, Ry = (W - bw) / 2 - 0.12, 1.18
    H = 2 * Ry + bh + 0.94
    fig, ax = _fig(W, H)
    cx, cy = W / 2, H / 2 - 0.10

    _text(ax, W / 2, H - 0.14, spec.get(
        "heading", "One lifecycle walked repeatedly, each pass refining the "
                   "whole system"), size=7.5 * fs)

    pos = []
    for j in range(m):
        a = math.pi / 2 - 2 * math.pi * j / m          # clockwise from the top
        px, py = cx + Rx * math.cos(a), cy + Ry * math.sin(a)
        pos.append((px, py))
        _rect(ax, px, py, bw, bh, _wrap(phases[j], 15), size=6.8 * fs)

    for j in range(m):
        (x1, y1), (x2, y2) = pos[j], pos[(j + 1) % m]
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=11, lw=LW,
            color=EDGE, shrinkA=32, shrinkB=32,
            connectionstyle="arc3,rad=-0.20", zorder=1))

    iters = spec.get("iterations")
    center = "Iterations" if not iters else f"Iteration 1\nto {iters}"
    _ellipse(ax, cx, cy, 1.34 * fs, 0.68 * fs, center, size=8 * fs)

    # A box hanging off the ring would either cross the phase boxes or push
    # the whole figure wider than the text column, so the cumulative outcome
    # is stated on its own line under the cycle instead.
    _text(ax, W / 2, 0.16,
          spec.get("outcome", "Every iteration produces a refined version of "
                              "the whole system"), size=7.5 * fs)
    _save(fig, path)


def draw_mockup(spec, path):
    """A wireframe of one screen of the system, for the Work Completed section.

    A mid defense is judged partly on whether anything has actually been
    built, and a panel reads one picture of the interface faster than a page
    describing it. When the screen exists, this is what it looks like; when
    the increment is still in progress, this is the agreed target the code is
    written against, which is why the same figure serves the report, the deck,
    and later the implementation.

    Deliberately line art rather than a colour screenshot: it prints on a
    departmental photocopier, it stays honest about what is a mock and what is
    shipped, and it survives being redrawn as the real screen lands.

    Spec:
      {"type": "mockup", "screen": "Product Catalog",
       "url": "shopnepal.com.np/products", "brand": "ShopNepal",
       "nav": ["Home", "Products", "Cart"],
       "search": "Search products",
       "sidebar": {"title": "Filters", "items": ["Category", "Price"]},
       "section": "All Products",
       "columns": 3,
       "cards": [{"title": "Product name", "lines": ["Rs. 1,200", "Add to Cart"]}],
       "caption": "..."}
    """
    GREY = "#EDEDED"
    LINE_GREY = "#9A9A9A"

    brand = spec.get("brand", "")
    nav = spec.get("nav", [])
    search = spec.get("search")
    sidebar = spec.get("sidebar")
    section = spec.get("section")
    cards = spec.get("cards", [])
    cols = max(1, int(spec.get("columns", 3)))
    rows_n = math.ceil(len(cards) / cols) if cards else 0

    W = float(spec.get("width_in", 6.9))
    pad, chrome_h, header_h = 0.15, 0.30, 0.42
    gap = 0.13
    # The card grows to hold its own lines. Fixing the height instead is what
    # printed "Add to Cart" across the border of the card below it.
    IMG_H, LINE_H, TITLE_GAP = 0.52, 0.185, 0.17
    n_lines = max([len(c.get("lines", [])[:2]) for c in cards] or [0])
    card_h = 0.07 + IMG_H + TITLE_GAP + n_lines * LINE_H + 0.13
    sect_h = 0.28 if section else 0.0
    side_w = 1.32 if sidebar else 0.0

    grid_h = rows_n * card_h + max(0, rows_n - 1) * gap
    side_h = (0.30 + len(sidebar["items"]) * 0.27) if sidebar else 0.0
    body_h = max(sect_h + grid_h, side_h)
    H = chrome_h + header_h + body_h + pad * 3

    fig, ax = _fig(W, H)

    def Y(v):                     # lay the screen out top down, like a screen
        return H - v

    def box(x, y, w, h, fc=FILL, ec=EDGE, lw=LW, z=2):
        ax.add_patch(Rectangle((x, Y(y) - h), w, h, fc=fc, ec=ec, lw=lw,
                               zorder=z))

    # ---- browser window -------------------------------------------------
    box(0, 0, W, H, lw=LW)
    box(0, 0, W, chrome_h, fc=GREY, lw=LW)
    for i in range(3):
        ax.add_patch(Circle((0.20 + i * 0.16, Y(chrome_h / 2)), 0.045,
                            fc=FILL, ec=LINE_GREY, lw=0.9, zorder=3))
    if spec.get("url"):
        box(0.72, 0.06, W - 0.72 - pad, chrome_h - 0.12, fc=FILL,
            ec=LINE_GREY, lw=0.9, z=3)
        _text(ax, 0.82, Y(chrome_h / 2), spec["url"], size=7.4, ha="left")

    # ---- site header ----------------------------------------------------
    top = chrome_h
    _line(ax, (0, Y(top + header_h)), (W, Y(top + header_h)))
    if brand:
        _text(ax, pad, Y(top + header_h / 2), brand, size=10.5, bold=True,
              ha="left")
    if search:
        sw = 1.75
        sx = W - pad - sw - (0.0 if not nav else 0.0)
        # the search field sits between the brand and the nav when both exist
        sx = pad + 1.35 if nav else W - pad - sw
        box(sx, top + 0.09, sw, header_h - 0.18, fc=FILL, ec=LINE_GREY, lw=0.9)
        _text(ax, sx + 0.09, Y(top + header_h / 2), search, size=7.4,
              ha="left")
    if nav:
        x = W - pad
        for item in reversed(nav):
            _text(ax, x, Y(top + header_h / 2), item, size=8.2, ha="right")
            x -= 0.16 + 0.062 * len(item)

    # ---- sidebar --------------------------------------------------------
    body_top = top + header_h + pad
    left = pad
    if sidebar:
        box(pad, body_top, side_w, body_h, fc=FILL, ec=LINE_GREY, lw=0.9)
        _text(ax, pad + 0.11, Y(body_top + 0.20), sidebar.get("title", ""),
              size=8.6, bold=True, ha="left")
        for i, item in enumerate(sidebar["items"]):
            iy = body_top + 0.44 + i * 0.27
            box(pad + 0.11, iy - 0.055, 0.10, 0.10, fc=FILL, ec=LINE_GREY,
                lw=0.9, z=3)
            _text(ax, pad + 0.29, Y(iy), item, size=8.0, ha="left")
        left = pad + side_w + 0.16

    # ---- main column ----------------------------------------------------
    main_w = W - left - pad
    if section:
        _text(ax, left, Y(body_top + 0.16), section, size=9.6, bold=True,
              ha="left")
    grid_top = body_top + sect_h
    card_w = (main_w - (cols - 1) * gap) / cols
    for i, card in enumerate(cards):
        cx = left + (i % cols) * (card_w + gap)
        cy = grid_top + (i // cols) * (card_h + gap)
        box(cx, cy, card_w, card_h, fc=FILL, ec=LINE_GREY, lw=0.9)
        box(cx + 0.07, cy + 0.07, card_w - 0.14, IMG_H, fc=GREY,
            ec=LINE_GREY, lw=0.8, z=3)
        ty = cy + 0.07 + IMG_H + TITLE_GAP
        _text(ax, cx + 0.09, Y(ty), _wrap(card.get("title", ""),
                                          max(10, int(card_w * 15)))
              .split("\n")[0], size=8.2, bold=True, ha="left")
        for k, line in enumerate(card.get("lines", [])[:2]):
            _text(ax, cx + 0.09, Y(ty + (k + 1) * LINE_H), line, size=7.6,
                  ha="left")

    _save(fig, path)


def draw_model(spec, path):
    kind = spec.get("model")
    if kind == "incremental":
        return _model_incremental(spec, path)
    if kind == "iterative":
        return _model_iterative(spec, path)
    raise ValueError('model diagram needs "model": "incremental" or '
                     '"iterative" (got %r)' % (kind,))


RENDERERS = {
    "flowchart": draw_flowchart,
    "usecase": draw_usecase,
    "dfd0": draw_dfd0,
    "er": draw_er,
    "gantt": draw_gantt,
    "model": draw_model,
    "mockup": draw_mockup,
}


def render(spec, path, target="doc"):
    """Render `spec` to `path`.

    target="doc" lays the figure out for the A4 text column; target="slide"
    widens the layout driven figures (the model and the Gantt) so they fill a
    16:9 slide instead of sitting in the middle of it. The shape-driven
    figures have a natural aspect and are rendered the same either way.
    """
    kind = spec["type"]
    if kind not in RENDERERS:
        raise ValueError(f"unknown diagram type {kind!r} "
                         f"(known: {sorted(RENDERERS)})")
    if target == "slide":
        spec = dict(spec)
        spec["_slide"] = True
        if kind == "model":
            spec["width_in"] = float(spec.get("slide_width_in", 10.2))
    RENDERERS[kind](spec, path)
    return path
