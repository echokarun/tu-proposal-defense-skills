#!/usr/bin/env python3
"""Build the TU defense deck (.pptx) as a presentation *of the report*.

Usage: python3 build_pptx.py content.json output.pptx [--project "Short Name"]

The deck is not a second document. It walks the same content JSON the PDF is
built from, in the same order, and presents it: title, contents, then one or
more slides per chapter, the same rendered figures under the same figure
numbers the report gives them, the same tables, the same IEEE references.
A panel member holding the printed report can follow the slides line by line.

What the previous version got wrong, and what this one does instead:

  Bullets were the first five sentences of a chapter, cut mid-word with an
  ellipsis. Now a slide takes authored "slide_points" when the content has
  them, and otherwise summarises into whole sentences that are never
  truncated. Anything that does not fit moves to a continuation slide.

  Every slide was a bare title and a text box. Now there is a layout: an
  accent rule under the title, a footer with the project name and the slide
  number, figure captions under figures, and a title slide that is composed
  rather than stacked at fixed offsets.

  Tables in the report never reached the deck at all. Now they do.

Times New Roman with an explicit point size on every run, 16:9, every shape
inside the slide bounds, so the deck imports into Canva cleanly. Verified by
verify_pptx.py (Pass 7).
"""

import json
import math
import os
import re
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Emu, Inches, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

FONT = "Times New Roman"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

NAVY = RGBColor(0x1F, 0x38, 0x64)       # titles
ACCENT = RGBColor(0x44, 0x72, 0xC4)     # rules, table header (the Gantt blue)
BODY = RGBColor(0x20, 0x20, 0x20)
MUTED = RGBColor(0x60, 0x60, 0x60)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

MARGIN = Inches(0.7)
CONTENT_W = SLIDE_W - 2 * MARGIN
TITLE_TOP = Inches(0.45)
TITLE_H = Inches(0.72)
RULE_TOP = Inches(1.22)
BODY_TOP = Inches(1.52)
FOOTER_TOP = SLIDE_H - Inches(0.52)
BODY_H = FOOTER_TOP - BODY_TOP - Inches(0.12)

MAX_POINTS = 6
MAX_CHARS = 150

# A table cell is inset from its column edge, and a row is taller than its
# text. Both are measured here rather than guessed, because a table row grows
# to fit wrapped text when PowerPoint renders it and python-pptx can only ever
# report the height the row was *declared* with. See fit_table.
CELL_PAD_IN = 0.09
ROW_PAD_IN = 0.13
CLEARANCE = Inches(0.14)   # body content never touches the footer rule

STAGE_LABELS = {
    "proposal": "Project Proposal Defense",
    "mid": "Mid-Term Defense",
    "progress": "Mid-Term Progress Report",
    "final": "Final Project Defense",
}


# --------------------------------------------------------------- primitives

def style(tf, size, color=BODY, bold=False, align=PP_ALIGN.LEFT,
          space_after=0, line=None):
    for p in tf.paragraphs:
        p.alignment = align
        if space_after:
            p.space_after = Pt(space_after)
        if line:
            p.line_spacing = line
        for run in p.runs:
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = color


def textbox(slide, left, top, width, height, text, size, **kw):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    lines = str(text).split("\n")
    tf.text = lines[0]
    for extra in lines[1:]:
        tf.add_paragraph().text = extra
    style(tf, size, **kw)
    return box


def rule(slide, left, top, width, height=Pt(3), color=ACCENT):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def chrome(slide, title, footer_label, number):
    """Title, accent rule, and footer. Every content slide wears these."""
    textbox(slide, MARGIN, TITLE_TOP, CONTENT_W, TITLE_H, title, 26,
            color=NAVY, bold=True)
    rule(slide, MARGIN, RULE_TOP, Inches(1.9))
    rule(slide, MARGIN, FOOTER_TOP - Inches(0.06), CONTENT_W, Pt(0.75),
         color=RGBColor(0xD0, 0xD6, 0xE2))
    textbox(slide, MARGIN, FOOTER_TOP + Inches(0.04),
            CONTENT_W - Inches(0.8), Inches(0.3), footer_label, 10,
            color=MUTED)
    textbox(slide, SLIDE_W - MARGIN - Inches(0.8), FOOTER_TOP + Inches(0.04),
            Inches(0.8), Inches(0.3), str(number), 10, color=MUTED,
            align=PP_ALIGN.RIGHT)


# ------------------------------------------------------------- text fitting

def est_lines(text, size, width_in):
    """Rough line count for Times New Roman at `size` inside `width_in`."""
    chars_per_line = max(12, int(width_in * 72 / (0.455 * size)))
    return max(1, math.ceil(len(text) / chars_per_line))


def fit_size(points, width_in, height_in):
    """Largest of 20 down to 14 pt at which the points still fit the box.

    A defense slide is read from the back of a room, so a sparse slide takes
    the larger size rather than setting four short bullets in 14 pt and
    leaving two thirds of the slide empty.
    """
    for size in (20, 19, 18, 17, 16, 15, 14):
        total = sum(est_lines(p, size, width_in) * size * 1.22 + 11
                    for p in points)
        if total <= height_in * 72:
            return size
    return 14


def hanging(paragraph, indent_in):
    """Wrapped lines align under the text, never under the bullet marker.

    Without this a two line bullet puts its second line hard against the left
    margin, level with the dot, and the list stops reading as a list. python
    pptx exposes no indent API, so marL/indent go on a:pPr by hand.
    """
    pPr = paragraph._p.get_or_add_pPr()
    emu = int(Inches(indent_in))
    pPr.set("marL", str(emu))
    pPr.set("indent", str(-emu))


def add_points(slide, points, top=BODY_TOP, height=BODY_H, size=None,
               bullet=True):
    width_in = CONTENT_W / Inches(1)
    height_in = height / Inches(1)
    size = size or fit_size(points, width_in, height_in)
    box = slide.shapes.add_textbox(MARGIN, top, CONTENT_W, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    # Centring the block in the body area is what keeps a three bullet slide
    # from sitting in the top third under a wide band of nothing.
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, point in enumerate(points):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        # An IEEE entry carries its own "[n]" marker; nothing else needs two.
        p.text = point if point.startswith(("•", "[")) else \
            ("•  " + point if bullet else point)
        p.space_after = Pt(11)
        p.line_spacing = 1.12
        # "•  " is about one em; "[12] " is about two and a half.
        hanging(p, 0.34 if p.text.startswith("[") else 0.24)
    style(tf, size)
    return box


def add_columns(slide, points, columns=2, top=BODY_TOP, height=BODY_H):
    """A navigation list (the Contents slide) laid out across columns.

    A contents list is read, not spoken, so it is not held to the six point
    limit that governs a talking slide; it is split into columns instead.
    """
    per = math.ceil(len(points) / columns)
    gutter = Inches(0.5)
    col_w = (CONTENT_W - gutter * (columns - 1)) / columns
    width_in = col_w / Inches(1)
    size = min(fit_size(points[:per], width_in, height / Inches(1)), 17)
    for c in range(columns):
        chunk = points[c * per:(c + 1) * per]
        if not chunk:
            continue
        box = slide.shapes.add_textbox(
            Emu(int(MARGIN + c * (col_w + gutter))), top, Emu(int(col_w)),
            height)
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i, point in enumerate(chunk):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.text = f"{c * per + i + 1}.  {point}"
            para.space_after = Pt(10)
            para.line_spacing = 1.12
            hanging(para, 0.28)
        style(tf, size)


def picture(slide, path, top=BODY_TOP, height=BODY_H, caption=None):
    """Fit a rendered figure inside the content area, centered, with caption."""
    cap_h = Inches(0.36) if caption else Inches(0)
    avail_h = height - cap_h
    pic = slide.shapes.add_picture(path, MARGIN, top)
    scale = min(CONTENT_W / pic.width, avail_h / pic.height)
    pic.width = Emu(int(pic.width * scale))
    pic.height = Emu(int(pic.height * scale))
    pic.left = Emu(int((SLIDE_W - pic.width) / 2))
    pic.top = Emu(int(top + (avail_h - pic.height) / 2))
    if caption:
        textbox(slide, MARGIN, top + avail_h, CONTENT_W, cap_h, caption, 13,
                color=MUTED, align=PP_ALIGN.CENTER)
    return pic


def _cell_rules(cell, top=False, bottom=False, pt=1.0):
    """APA rules on one table cell: horizontal only, never vertical.

    python-pptx exposes no border API, so the a:ln* elements go in by hand.
    Deleting the cell's own borders is not enough: the presentation's table
    style still paints vertical rules, so lnL and lnR are written explicitly
    with a:noFill to override it. Their order inside a:tcPr is fixed by the
    schema (lnL, lnR, lnT, lnB, then the fill), so they are inserted at the
    front in reverse.
    """
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        for old in tcPr.findall(qn(tag)):
            tcPr.remove(old)
    line = ('<a:solidFill><a:srgbClr val="000000"/></a:solidFill>'
            '<a:prstDash val="solid"/>')
    none = "<a:noFill/>"
    spec = (("a:lnL", none), ("a:lnR", none),
            ("a:lnT", line if top else none),
            ("a:lnB", line if bottom else none))
    for tag, body in reversed(spec):
        tcPr.insert(0, parse_xml(
            '<{tag} {ns} w="{w}" cap="flat" cmpd="sng" algn="ctr">{body}'
            '</{tag}>'.format(tag=tag, ns=nsdecls("a"),
                              w=int(pt * 12700), body=body)))


def col_widths(header, rows, total):
    """Share the width out by how much text each column actually holds.

    Equal columns squeeze a prose column such as "Module / Deliverable" into
    two wrapped lines while a "Status" column of single words sits half empty,
    and every extra wrapped line is what pushes the last row onto the footer.
    """
    n = len(header)
    longest = [max([len(str(header[j]))]
                   + [len(str(r[j])) for r in rows]) for j in range(n)]
    # floor so a short column stays legible, ceiling so one long cell cannot
    # swallow the table
    weights = [max(9, min(w, 46)) for w in longest]
    s = sum(weights)
    return [int(total * w / s) for w in weights]


def row_height(cells, widths, size):
    """Rendered height of one row: the tallest cell, plus the row inset."""
    lines = 1
    for text, w in zip(cells, widths):
        inner = w / Inches(1) - 2 * CELL_PAD_IN
        lines = max(lines, est_lines(str(text), size, max(0.4, inner)))
    return Emu(int(lines * size * 1.25 * (Inches(1) / 72)
                   + ROW_PAD_IN * Inches(1)))


def fit_table(header, rows, avail):
    """Pick a font size, and how many rows genuinely fit in `avail`.

    Returns (size, widths, n_rows, height). n_rows shorter than len(rows)
    means the table has to run onto a second slide, which is a better answer
    than a table drawn on top of the footer.
    """
    widths = col_widths(header, rows, CONTENT_W)
    best = None
    for size in (14, 13, 12, 11, 10):
        used = row_height(header, widths, size)
        n = 0
        for r in rows:
            rh = row_height(r, widths, size)
            if used + rh > avail:
                break
            used += rh
            n += 1
        if best is None or n > best[2]:
            best = (size, widths, n, used)
        if n == len(rows):
            return size, widths, n, used
    return best


def table(slide, spec, top=BODY_TOP, height=BODY_H):
    """A data table in APA 7 form, matching the report exactly.

    No fill, no banding, no vertical rules, no bold headings. A rule above the
    header, a rule below it, and a rule under the last row.

    Heights are computed from the wrapped text rather than assumed, because a
    row grows when it renders and python-pptx keeps reporting the height the
    row was declared with. Assuming a flat 0.42in per row is what used to draw
    the last row straight over the footer rule.
    """
    header, rows = spec["header"], spec["rows"]
    size, widths, n_fit, total_h = fit_table(header, rows, height)
    rows = rows[:n_fit]
    n_rows = 1 + len(rows)
    shape = slide.shapes.add_table(n_rows, len(header), MARGIN, top,
                                   CONTENT_W, total_h)
    tbl = shape.table
    tbl.first_row = False              # drop PowerPoint's emphasised header
    tbl.horz_banding = False           # and its zebra striping
    for j, w in enumerate(widths):
        tbl.columns[j].width = Emu(w)
    # "No Style, No Grid", so the theme stops contributing borders and fills
    style_id = tbl._tbl.find(qn("a:tableStyleId"))
    if style_id is not None:
        style_id.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"

    def fill_cell(cell, text, sz, j, **rules):
        cell.text = str(text)
        cell.fill.background()
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(CELL_PAD_IN)
        cell.margin_top = cell.margin_bottom = Inches(ROW_PAD_IN / 2)
        style(cell.text_frame, sz,
              align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
        _cell_rules(cell, **rules)

    for j, text in enumerate(header):
        tbl.rows[0].height = row_height(header, widths, size)
        fill_cell(tbl.cell(0, j), text, size, j, top=True, bottom=True)
    last = len(rows)
    for i, row in enumerate(rows, start=1):
        tbl.rows[i].height = row_height(row, widths, size)
        for j, val in enumerate(row):
            fill_cell(tbl.cell(i, j), val, size, j, bottom=(i == last))
    return shape


# ---------------------------------------------------------- content mining

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def clauses(sentence, cap=MAX_CHARS):
    """Break one over-long sentence into readable chunks, never mid-word.

    Splitting happens at punctuation the author already wrote, so each chunk
    is a real clause. Nothing is elided, so no slide ever ends in an ellipsis
    that leaves the panel guessing what came next.
    """
    parts, out, cur = re.split(r"(?<=[;:,])\s+", sentence), [], ""
    for part in parts:
        candidate = f"{cur} {part}".strip()
        if len(candidate) > cap and cur:
            out.append(cur.rstrip(",;: "))
            cur = part
        else:
            cur = candidate
    if cur:
        out.append(cur.rstrip(",;: "))
    # A clause longer than the cap is dropped rather than cut: a bullet that
    # stops mid-thought is worse on a slide than one that is not there.
    return [c for c in out if 20 < len(c) <= cap]


def summarise(paragraphs, limit=MAX_POINTS):
    """Fallback when a section carries no authored slide_points.

    Only sentence-initial text becomes a bullet. A trailing clause lifted out
    of the middle of a sentence reads as a fragment on a slide ("from
    browsing the catalog through cart management to ..."), which is worse
    than not showing it, so the tail is dropped rather than shown. Nothing is
    ever cut mid-word and no ellipsis is ever added.
    """
    whole = [s for p in paragraphs for s in sentences(p)
             if 25 < len(s) <= MAX_CHARS]
    if len(whole) >= 2:
        return whole[:limit]
    heads = []
    for p in paragraphs:
        for s in sentences(p):
            if len(s) <= MAX_CHARS:
                if len(s) > 25:
                    heads.append(s)
            else:
                head = clauses(s)[:1]
                heads.extend(h for h in head
                             if 25 < len(h) <= MAX_CHARS)
    return heads[:limit]


def points_for(sec):
    if sec.get("slide_points"):
        return list(sec["slide_points"])
    if sec.get("bullets"):
        return list(sec["bullets"])[:MAX_POINTS]
    return summarise(sec.get("body", []))


def split_table_caption(caption):
    """"Table 1: Module Status" -> ("Table 1", "Module Status")."""
    if not caption:
        return None, None
    m = re.match(r"^(Table\s+\d+)\s*[:.]\s*(.+)$", caption.strip())
    return (m.group(1), m.group(2)) if m else ("Table", caption.strip())


def short_title(heading):
    """"Chapter 4: Methodology" -> "Methodology"; "4.1 Foo" -> "Foo"."""
    t = re.sub(r"^chapter\s+\d+\s*[:.\-]\s*", "", heading.strip(), flags=re.I)
    t = re.sub(r"^\d+(\.\d+)*\s+", "", t)
    t = re.sub(r"^[a-z]\.\s+", "", t)
    t = re.sub(r"^[ivx]+\.\s+", "", t, flags=re.I)
    return t.strip() or heading.strip()


def paginate(points, per_slide=MAX_POINTS):
    """Split into slides of at most `per_slide`, balanced across them.

    Chunking greedily leaves seven points as six and one, and a slide holding
    a single orphan bullet under an empty half page looks like a mistake. The
    same seven split evenly read as four and three.
    """
    if not points:
        return [[]]
    n_pages = math.ceil(len(points) / per_slide)
    per = math.ceil(len(points) / n_pages)
    return [points[i:i + per] for i in range(0, len(points), per)]


def expand_tables(specs):
    """A table too tall for one slide continues on the next, header repeated.

    The alternative is what the flat row height used to produce: the last rows
    drawn straight over the footer rule.
    """
    out = []
    for spec in specs:
        tbl = spec.get("table")
        if not tbl:
            out.append(spec)
            continue
        header, rows = tbl["header"], list(tbl["rows"])
        avail = BODY_H - CLEARANCE - (Inches(0.72) if spec.get("caption")
                                      else Inches(0))
        parts, first = [], True
        while rows:
            n = max(1, fit_table(header, rows, avail)[2])
            part = dict(spec)
            part["table"] = dict(tbl, rows=rows[:n])
            part["table"].pop("note", None)
            if not first:
                part["title"] = f"{spec['title']} (continued)"
                if spec.get("caption"):
                    part["caption"] = f"{spec['caption']} (continued)"
            parts.append(part)
            rows, first = rows[n:], False
        if tbl.get("note"):        # the note belongs under the final rule
            parts[-1]["table"]["note"] = tbl["note"]
        out.extend(parts)
    return out


# --------------------------------------------------------------- deck plan

def plan_slides(content):
    """Walk the report and emit one slide spec per thing worth showing.

    Coverage is the point: every chapter, every sub-section that carries real
    prose, every figure and every table in the report reaches the deck. A
    sub-section whose prose is only a one line lead-in to a figure is folded
    into that figure's slide instead of getting a slide of its own.

    Figure and table numbers are counted exactly as build_docx.py counts them,
    so a slide caption reading "Figure 3" points at Figure 3 of the PDF.
    """
    slides = []
    fig_n = tbl_n = 0

    for sec in content["sections"]:
        title = short_title(sec.get("heading", ""))
        level = int(sec.get("level", 1))
        diagram, image, tbl = (sec.get("diagram"), sec.get("image"),
                               sec.get("table"))

        if sec.get("references"):
            entries = [f"[{i}] {r}"
                       for i, r in enumerate(sec["references"], start=1)]
            for chunk in paginate(entries, 5):
                slides.append({"title": "References", "points": chunk,
                               "bullet": False})
            continue

        pts = points_for(sec)
        # A section that carries a figure introduces it in one line of prose.
        # That line belongs under the figure, not on a text slide of its own,
        # so unless the author wrote real slide_points the prose rides along.
        if (diagram or image) and not sec.get("slide_points"):
            pts = []
        # level 4 headings are the figure holders; their prose rides along
        if level >= 4 and not sec.get("slide_points"):
            pts = []
        for i, chunk in enumerate(paginate(pts) if pts else []):
            slides.append({
                "title": title if i == 0 else f"{title} (continued)",
                "points": chunk})

        if tbl:
            tbl_n += 1
            slides.append({"title": title, "table": tbl,
                           "caption": f"Table {tbl_n}: {tbl['caption']}"})
        if diagram:
            fig_n += 1
            slides.append({"title": title, "diagram": diagram,
                           "caption": f"Figure {fig_n}: "
                                      f"{diagram.get('caption', title)}"})
        elif image:
            fig_n += 1
            slides.append({"title": title, "image": image["path"],
                           "caption": f"Figure {fig_n}: "
                                      f"{image.get('caption', title)}"})
    return slides


def contents_points(content):
    return [short_title(s["heading"]) for s in content["sections"]
            if s.get("heading") and int(s.get("level", 1)) == 1]


# ------------------------------------------------------------------- build

def college_of(cover):
    """The college line, which is rarely the first or last of submitted_to."""
    if cover.get("college"):
        return cover["college"]
    lines = [l.strip() for l in cover.get("submitted_to", "").split("\n")
             if l.strip()]
    for line in lines:
        if any(w in line.lower() for w in ("college", "campus", "institute",
                                           "school of", "university")):
            return line
    return lines[1] if len(lines) > 1 else ""


def title_slide(prs, content, cover):
    slide = blank(prs)
    stage = STAGE_LABELS.get(content.get("defense_type", "proposal"), "")
    rule(slide, MARGIN, Inches(0.62), CONTENT_W, Pt(2.5))
    rule(slide, MARGIN, SLIDE_H - Inches(0.66), CONTENT_W, Pt(2.5))

    block = [
        (cover.get("university", "Tribhuvan University").upper(), 20, NAVY,
         True, 0.42),
        (college_of(cover), 16, MUTED, False, 0.50),
        (stage, 15, ACCENT, True, 0.66),
        (cover.get("title", "Project Title"), 34, NAVY, True,
         0.50 if cover.get("subtitle") else 0.86),
    ]
    if cover.get("subtitle"):
        block.append((cover["subtitle"], 17, BODY, False, 0.62))
    presenters = cover.get("submitted_by") or []
    if presenters:
        block.append(("Presented by: " + ",  ".join(presenters), 17, BODY,
                      False, 0.40))
    if cover.get("supervisor"):
        block.append((f"Under the supervision of {cover['supervisor']}", 15,
                      BODY, False, 0.36))
    if cover.get("date"):
        block.append((cover["date"], 14, MUTED, False, 0.0))

    total = sum(h for *_r, h in block) + 0.55
    y = (SLIDE_H / Inches(1) - total) / 2 + 0.12
    for text, size, color, bold, gap in block:
        if not text:
            continue
        h = 0.95 if size >= 30 else 0.5
        textbox(slide, MARGIN, Inches(y), CONTENT_W, Inches(h), text, size,
                color=color, bold=bold, align=PP_ALIGN.CENTER)
        y += gap + (0.35 if size >= 30 else 0.0)
    return slide


def closing_slide(prs, cover):
    slide = blank(prs)
    rule(slide, MARGIN, Inches(0.62), CONTENT_W, Pt(2.5))
    rule(slide, MARGIN, SLIDE_H - Inches(0.66), CONTENT_W, Pt(2.5))
    textbox(slide, MARGIN, Inches(2.95), CONTENT_W, Inches(0.95), "Thank You",
            40, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    textbox(slide, MARGIN, Inches(3.95), CONTENT_W, Inches(0.6),
            "Any Questions?", 22, color=MUTED, align=PP_ALIGN.CENTER)
    return slide


def build(content_path, out_path, project=None):
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    base_dir = os.path.dirname(os.path.abspath(content_path))
    out_dir = os.path.dirname(os.path.abspath(out_path)) or "."
    cover = content.get("cover", {})
    label = project or cover.get("short_title") or cover.get("title", "")
    if len(label) > 58:
        label = label[:55].rsplit(" ", 1)[0]

    prs = Presentation()
    prs.slide_width, prs.slide_height = SLIDE_W, SLIDE_H

    title_slide(prs, content, cover)

    specs = content.get("slides")
    if specs:
        # A hand-authored deck is respected verbatim, normalised onto the same
        # spec shape the planner emits.
        specs = [{"title": s.get("title", ""),
                  "points": s.get("bullets") or s.get("points") or [],
                  "diagram": s.get("diagram"), "image": s.get("image"),
                  "table": s.get("table"), "caption": s.get("caption"),
                  "bullet": s.get("bullet", True),
                  "columns": s.get("columns")}
                 for s in specs]
    else:
        specs = plan_slides(content)
        contents = contents_points(content)
        if contents:
            specs.insert(0, {"title": "Contents", "points": contents,
                             "columns": 2 if len(contents) > 6 else 1})

    specs = expand_tables(specs)

    n = 1
    for i, spec in enumerate(specs):
        slide = blank(prs)
        n += 1
        chrome(slide, spec["title"], label, n)
        if spec.get("diagram"):
            import diagram_lib
            assets = os.path.join(out_dir, "assets")
            os.makedirs(assets, exist_ok=True)
            png = os.path.join(
                assets, f"slide-{i:02d}-{spec['diagram']['type']}.png")
            diagram_lib.render(spec["diagram"], png, target="slide")
            picture(slide, png, caption=spec.get("caption"))
        elif spec.get("image"):
            path = spec["image"]
            if not os.path.isabs(path):
                path = os.path.join(base_dir, path)
            picture(slide, path, caption=spec.get("caption"))
        elif spec.get("table"):
            top = BODY_TOP
            num, title = split_table_caption(spec.get("caption"))
            if num:
                # APA head: "Table 1" flush left, then the title. Roman, not
                # APA's italic, matching the report (see add_apa_caption).
                textbox(slide, MARGIN, BODY_TOP, CONTENT_W, Inches(0.30), num,
                        14, bold=True)
                textbox(slide, MARGIN, BODY_TOP + Inches(0.30), CONTENT_W,
                        Inches(0.30), title, 14, color=MUTED)
                top = BODY_TOP + Inches(0.72)
            shape = table(slide, spec["table"], top=top,
                          height=BODY_H - (top - BODY_TOP) - CLEARANCE)
            if spec["table"].get("note"):
                # measured off the table that was actually drawn, not guessed
                note_top = top + shape.height + Inches(0.10)
                if note_top < FOOTER_TOP - Inches(0.34):
                    textbox(slide, MARGIN, note_top, CONTENT_W, Inches(0.3),
                            "Note. " + spec["table"]["note"], 12, color=MUTED)
        elif spec.get("columns"):
            add_columns(slide, spec.get("points", []), spec["columns"])
        else:
            add_points(slide, spec.get("points", []),
                       bullet=spec.get("bullet", True))

    closing_slide(prs, cover)
    prs.save(out_path)
    print(f"Built: {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    args = sys.argv[1:]
    project = None
    if "--project" in args:
        i = args.index("--project")
        project = args[i + 1]
        del args[i:i + 2]
    if len(args) != 2:
        sys.exit('Usage: build_pptx.py content.json output.pptx '
                 '[--project "Short Name"]')
    build(args[0], args[1], project)
