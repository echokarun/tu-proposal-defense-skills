#!/usr/bin/env python3
"""Build a TU defense-format .docx from a content JSON.

Usage: build_docx.py content.json output.docx [toc_map.json]

Document skeleton (three Word sections, per the TU reference reports):
  section 1  cover page           no footer, no page number
  section 2  TABLE OF CONTENTS    roman page numbers (i, ii, ...)
  section 3  body                 arabic page numbers restarting at 1

The TOC is generated automatically from the section headings with dotted
leaders and right-aligned page numbers. Page numbers come from toc_map.json
(heading to displayed body page), produced by generate.py's first pass; without
a map the numbers are left blank (pass-1 layout is identical either way).

Everything else per references/format-spec.md: A4; margins L=1.5" T/B/R=1";
Times New Roman on every run (incl. eastAsia/cs); headings 16/14/12 bold;
body 12pt justified 1.5 line spacing; figure captions below / table captions
above; diagrams rendered via diagram_lib.
"""

import json
import os
import sys

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

FONT = "Times New Roman"
SIZE_TITLE = 16       # cover project title + level-1 headings
SIZE_SUBHEAD = 14     # level-2 headings + cover institution lines
SIZE_BODY = 12        # body, level-3+ headings, tables, captions, page numbers
LINE_SPACING = 1.5
USABLE_WIDTH_IN = 5.77   # A4 width 8.27" minus 1.5" + 1" margins

# A4 height 11.69" minus 1" top + 1" bottom leaves a 9.69" text column. A figure
# is allowed most of it but not all: keep_with_next can only hold an image and
# its caption together if the pair actually fits on one page, and a taller
# figure silently defeats it, which is how a caption ends up orphaned at the top
# of the next page. The 1.29" held back covers a two-line caption at 12pt/1.5
# (0.5") plus the paragraph spacing around the pair, with room to spare.
MAX_FIGURE_H_IN = 8.4
GANTT_PLANNED = "4472C4"   # blue
GANTT_DONE = "70AD47"      # green

REPORT_LABELS = {
    "proposal": "A Project Proposal Report\nOn",
    "mid": "A Mid-Term Defense Report\nOn",
    "progress": "A Mid-Term Progress Report\nOn",
    "final": "A Final Project Report\nOn",
}


def set_run_font(run, size=SIZE_BODY, bold=False, italic=False, color=None):
    """Force Times New Roman on every font slot so no renderer substitutes."""
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for slot in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rFonts.set(qn(slot), FONT)


def para(doc, text="", size=SIZE_BODY, bold=False, italic=False,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=0, space_after=6,
         line_spacing=LINE_SPACING, style=None):
    p = doc.add_paragraph(style=style)
    pf = p.paragraph_format
    pf.alignment = align
    pf.line_spacing = line_spacing
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if text:
        set_run_font(p.add_run(text), size=size, bold=bold, italic=italic)
    return p


def heading(doc, text, level):
    """Chapter headings sit centered; every level below them stays left.

    Centering the chapter titles (Chapter 1, Chapter 2, ...) is the TU
    reference layout and it is what makes the page read as a report rather
    than as a run of notes. Sub-headings stay flush left so the hierarchy is
    still obvious at a glance.
    """
    size = SIZE_TITLE if level == 1 else SIZE_SUBHEAD if level == 2 else SIZE_BODY
    align = (WD_ALIGN_PARAGRAPH.CENTER if level == 1
             else WD_ALIGN_PARAGRAPH.LEFT)
    p = para(doc, text, size=size, bold=True, align=align,
             space_before=12 if level == 1 else 6,
             space_after=10 if level == 1 else 6)
    # A heading stranded alone at the foot of a page, with the section it names
    # starting overleaf, is the same defect as an orphaned figure caption and
    # reads just as badly. Bind it to the paragraph that follows.
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    return p


def page_break(doc):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = LINE_SPACING
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run()
    set_run_font(run)
    br = OxmlElement("w:br")
    br.set(qn("w:type"), "page")
    run._element.append(br)


def bullet(doc, text):
    # A literal "•" run instead of the List Bullet style: list styles render
    # their glyph in OpenSymbol/Symbol, which would break the all-TNR rule.
    p = para(doc)
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    set_run_font(p.add_run("•\t" + text), size=SIZE_BODY)
    return p


def shade_cell(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def style_cell(cell, text="", bold=False, size=SIZE_BODY,
               align=WD_ALIGN_PARAGRAPH.CENTER, pad=0):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.alignment = align
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(pad)
    p.paragraph_format.space_after = Pt(pad)
    if text != "":
        set_run_font(p.add_run(str(text)), size=size, bold=bold)


class Counters:
    def __init__(self):
        self.figure = 0
        self.table = 0


def add_caption(doc, kind, n, text):
    label = f"{kind} {n}: {text}"
    p = para(doc, label, size=SIZE_BODY, align=WD_ALIGN_PARAGRAPH.CENTER,
             space_before=4, space_after=10)
    # A caption must not be the one line that wraps to the next page, and it
    # must not be split down the middle either. Its figure carries
    # keep_with_next (see add_image); this is the other half of the pair.
    p.paragraph_format.keep_together = True
    return p


# ------------------------------------------------------------- APA 7 tables

def _border(tag, val, sz=6):
    el = OxmlElement(tag)
    el.set(qn("w:val"), val)
    if val != "none":
        el.set(qn("w:sz"), str(sz))          # eighths of a point, 6 = 0.75pt
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
    return el


def apa_table_borders(tbl):
    """APA 7: horizontal rules only, and never a vertical one.

    One rule above the header, one below it, one under the last body row.
    Nothing else. The table-level borders give the outer top and bottom; the
    rule under the header is set per header cell in apa_header_rule().
    """
    tblPr = tbl._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for tag, val in (("w:top", "single"), ("w:left", "none"),
                     ("w:bottom", "single"), ("w:right", "none"),
                     ("w:insideH", "none"), ("w:insideV", "none")):
        borders.append(_border(tag, val))
    tblPr.append(borders)


def apa_header_rule(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcBorders")):
        tcPr.remove(old)
    borders = OxmlElement("w:tcBorders")
    borders.append(_border("w:bottom", "single"))
    tcPr.append(borders)


def add_apa_caption(doc, n, title):
    """APA 7 table head: the number on its own line, then the title.

        Table 1
        Module Completion Status as of the Mid-Term Defense

    Both flush left, above the table. This replaces the centered
    "Table 1: ..." single line, which is not an APA form.

    The title is roman, not the italic APA 7 asks for, so that no caption
    anywhere in the report is italic and tables match the figure captions.
    That is a deliberate house deviation from APA toward the IEEE look.
    """
    # keep_with_next on both lines, or Word happily leaves "Table 1" alone at
    # the foot of a page with its table overleaf
    head = para(doc, f"Table {n}", size=SIZE_BODY, bold=True,
                align=WD_ALIGN_PARAGRAPH.LEFT, space_before=10, space_after=0)
    head.paragraph_format.keep_with_next = True
    sub = para(doc, title, size=SIZE_BODY,
               align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=6)
    sub.paragraph_format.keep_with_next = True


def add_apa_note(doc, note):
    """APA 7 table note: "Note." in italics, then the note, flush left."""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.line_spacing = LINE_SPACING
    pf.space_before = Pt(4)
    pf.space_after = Pt(10)
    set_run_font(p.add_run("Note. "), size=SIZE_BODY, italic=True)
    set_run_font(p.add_run(note), size=SIZE_BODY)
    return p


def add_diagram(doc, sec, counters, base_dir, out_dir, index):
    """Render a diagram spec to PNG via diagram_lib and insert it as a figure."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import diagram_lib
    spec = sec["diagram"]
    caption = spec.get("caption") or spec["type"].title() + " Diagram"
    assets = os.path.join(out_dir, "assets")
    os.makedirs(assets, exist_ok=True)
    png = os.path.join(assets, f"{index:02d}-{spec['type']}.png")
    diagram_lib.render(spec, png)
    add_image(doc, {"path": png, "caption": caption,
                    "width_in": spec.get("width_in", 5.7)},
              counters, base_dir)


def add_image(doc, spec, counters, base_dir):
    path = spec["path"]
    if not os.path.isabs(path):
        path = os.path.join(base_dir, path)
    width = Inches(float(spec.get("width_in", 5.5)))
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    # Without this the image fills the foot of a page and its caption is pushed
    # alone to the top of the next one, orphaned from the figure it names.
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    set_run_font(run)
    pic = run.add_picture(path, width=width)
    # A tall figure scaled purely on width can outgrow the text column, and then
    # no amount of keep_with_next will hold its caption beside it. Scale on
    # height instead when that happens; the aspect ratio is preserved.
    max_h = Inches(MAX_FIGURE_H_IN)
    if pic.height > max_h:
        pic.width = int(pic.width * max_h / pic.height)
        pic.height = max_h
    counters.figure += 1
    add_caption(doc, "Figure", counters.figure, spec["caption"])


def add_placeholder(doc, caption, counters):
    """Bordered frame the student pastes a diagram into, with a real caption."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(5.5)
    tbl.rows[0].height = Inches(2.8)
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(90)
    set_run_font(p.add_run(f"[Insert {caption} here]"), size=SIZE_BODY,
                 italic=True, color="808080")
    # Same orphan risk as a real figure: hold the frame and its caption together.
    p.paragraph_format.keep_with_next = True
    counters.figure += 1
    add_caption(doc, "Figure", counters.figure, caption)


def add_table(doc, spec, counters):
    """A data table in APA 7 form.

    Number and italic title above, flush left. Horizontal rules only: above
    the header, below the header, and under the last body row. No vertical
    rules, no grid, no shading, no bold in the column headings. The stub (the
    first column) is left aligned and every other column is centered. An
    optional "note" renders as the APA note line underneath.
    """
    counters.table += 1
    add_apa_caption(doc, counters.table, spec["caption"])
    header = spec["header"]
    rows = spec["rows"]
    tbl = doc.add_table(rows=1 + len(rows), cols=len(header))
    tbl.style = "Table Grid"
    apa_table_borders(tbl)
    # flush left, so the table lines up with its own "Table N" head
    tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
    # The stub column holds the labels a reader scans, so give it the room it
    # needs instead of letting Word share the width evenly and wrap every row.
    n_cols = len(header)
    if n_cols > 1:
        stub_w = min(3.0, max(1.8, USABLE_WIDTH_IN * 0.46))
        rest_w = (USABLE_WIDTH_IN - stub_w) / (n_cols - 1)
        widths = [Inches(stub_w)] + [Inches(rest_w)] * (n_cols - 1)
        tbl.autofit = False
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tbl._tbl.tblPr.append(layout)
        for col, w in zip(tbl._tbl.tblGrid.findall(qn("w:gridCol")), widths):
            col.set(qn("w:w"), str(int(w.twips)))
        for row in tbl.rows:
            for cell, w in zip(row.cells, widths):
                cell.width = w
    for j, h in enumerate(header):
        cell = tbl.rows[0].cells[j]
        # APA column headings are centered and NOT bold; the rule under them
        # carries the separation that a bold row would otherwise be doing.
        style_cell(cell, h, bold=False, pad=3)
        apa_header_rule(cell)
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            style_cell(tbl.rows[i].cells[j], val, pad=3,
                       align=WD_ALIGN_PARAGRAPH.LEFT if j == 0
                       else WD_ALIGN_PARAGRAPH.CENTER)
    if spec.get("note"):
        add_apa_note(doc, spec["note"])
    else:
        para(doc, "", space_after=6)


def add_gantt_table(doc, spec, counters):
    """Legacy shaded-table Gantt (the image form via diagram_lib is preferred).

    This one keeps its grid and its shaded bars, because the shading IS the
    chart. It takes the APA number-and-title head, but it is not an APA data
    table and the APA border check exempts it.
    """
    counters.table += 1
    add_apa_caption(doc, counters.table,
                    spec.get("caption", "Gantt Chart of the Project"))
    periods = spec.get("periods", 12)
    if isinstance(periods, int):
        unit = spec.get("unit", "Weeks")
        labels = [str(i) for i in range(1, periods + 1)]
        corner = f"Activity / {unit}"
    else:
        labels = [str(x) for x in periods]
        corner = "Activity"
    tasks = spec["tasks"]
    tbl = doc.add_table(rows=1 + len(tasks), cols=1 + len(labels))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    name_w = Inches(1.7)
    period_w = Inches(min(0.42, (USABLE_WIDTH_IN - 1.7) / len(labels)))
    grid_cols = tbl._tbl.tblGrid.findall(qn("w:gridCol"))
    widths = [name_w] + [period_w] * len(labels)
    for col, w in zip(grid_cols, widths):
        col.set(qn("w:w"), str(int(w.twips)))
    for row in tbl.rows:
        for cell, w in zip(row.cells, widths):
            cell.width = w
    style_cell(tbl.rows[0].cells[0], corner, bold=True, size=10,
               align=WD_ALIGN_PARAGRAPH.LEFT)
    for j, lab in enumerate(labels, start=1):
        style_cell(tbl.rows[0].cells[j], lab, bold=True, size=10)
    any_done = False
    for i, task in enumerate(tasks, start=1):
        style_cell(tbl.rows[i].cells[0], task["name"], size=11,
                   align=WD_ALIGN_PARAGRAPH.LEFT)
        start, end = int(task["start"]), int(task["end"])
        done_until = int(task.get("done_until", 0))
        for p_idx in range(start, end + 1):
            cell = tbl.rows[i].cells[p_idx]
            style_cell(cell, "")
            if p_idx <= done_until:
                shade_cell(cell, GANTT_DONE)
                any_done = True
            else:
                shade_cell(cell, GANTT_PLANNED)
    legend = "Blue marks planned duration"
    if any_done:
        legend += " and green marks completed work"
    add_apa_note(doc, legend + ".")


# ------------------------------------------------------------- page plumbing

def set_geometry(section):
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = Inches(1.5)
    section.right_margin = Inches(1)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)


def set_page_number_format(section, fmt, start=None):
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    pgNumType.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))


def add_page_field(footer):
    p = footer.paragraphs[0]
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    set_run_font(run, size=SIZE_BODY)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._element.append(fld_begin)
    run._element.append(instr)
    run._element.append(fld_end)


# --------------------------------------------------------------- cover & TOC

def add_cover(doc, cover, defense_type, base_dir):
    def cline(text, size=SIZE_BODY, bold=False, italic=False, before=0,
              after=6):
        return para(doc, text, size=size, bold=bold, italic=italic,
                    align=WD_ALIGN_PARAGRAPH.CENTER,
                    space_before=before, space_after=after)

    logo = cover.get("logo")
    if logo:
        path = logo if os.path.isabs(logo) else os.path.join(base_dir, logo)
        # Asking for a logo and getting none is always a mistake, and a cover
        # page with a silently missing crest looks merely plain rather than
        # broken, so nobody notices until it is printed. Fail instead.
        if not os.path.exists(path):
            raise SystemExit(
                f"cover.logo points at {logo!r}, which does not exist "
                f"(resolved to {path}). Relative paths resolve against the "
                f"content JSON's directory.")
        p = doc.add_paragraph()
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(12)
        run = p.add_run()
        set_run_font(run)
        run.add_picture(path, width=Inches(1.2))
    cline(cover.get("university", "Tribhuvan University"),
          size=SIZE_SUBHEAD, bold=True, before=0 if logo else 30)
    if cover.get("faculty"):
        cline(cover["faculty"], size=SIZE_BODY)
    label = cover.get("report_label") or REPORT_LABELS[defense_type]
    first = True
    for line in label.split("\n"):
        cline(line, size=SIZE_SUBHEAD, bold=True, before=24 if first else 0)
        first = False
    cline(cover["title"], size=SIZE_TITLE, bold=True)
    if cover.get("subtitle"):
        cline(cover["subtitle"], size=SIZE_BODY, italic=True)
    cline("Submitted To:", size=SIZE_BODY, bold=True, before=24)
    for line in cover.get("submitted_to", "[Department]").split("\n"):
        cline(line, size=SIZE_BODY)
    cline(cover.get(
        "fulfillment",
        "In partial fulfillment of the requirements of the degree"),
        size=SIZE_BODY, italic=True, before=18)
    cline("Submitted By:", size=SIZE_BODY, bold=True, before=24)
    for name in cover.get("submitted_by", ["[Student Name]"]):
        cline(name, size=SIZE_BODY)
    if cover.get("supervisor"):
        cline("Under the Supervision of", size=SIZE_BODY, bold=True, before=12)
        cline(cover["supervisor"], size=SIZE_BODY)
    if cover.get("date"):
        cline(cover["date"], size=SIZE_BODY, before=12)


def add_toc(doc, sections, toc_map):
    para(doc, "TABLE OF CONTENTS", size=SIZE_TITLE, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=12)
    for sec in sections:
        h = sec.get("heading")
        if not h:
            continue
        level = int(sec.get("level", 1))
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.line_spacing = LINE_SPACING
        pf.space_after = Pt(0)
        pf.left_indent = Inches(0.35 * (level - 1))
        pf.tab_stops.add_tab_stop(Inches(USABLE_WIDTH_IN),
                                  WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        page_no = str(toc_map.get(h, "")) if toc_map else ""
        set_run_font(p.add_run(h + "\t" + page_no), size=SIZE_BODY)


# --------------------------------------------------------------------- build

def build(content_path, out_path, toc_map_path=None):
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    toc_map = {}
    if toc_map_path:
        with open(toc_map_path, encoding="utf-8") as f:
            toc_map = json.load(f)
    base_dir = os.path.dirname(os.path.abspath(content_path))
    out_dir = os.path.dirname(os.path.abspath(out_path)) or "."
    defense_type = content.get("defense_type", "proposal")
    if defense_type not in REPORT_LABELS:
        sys.exit(f"defense_type must be one of {list(REPORT_LABELS)}")
    want_toc = content.get("toc", True)

    doc = Document()

    # Belt-and-braces: default document style also TNR 12.
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(SIZE_BODY)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for slot in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(slot), FONT)

    # Section 1: cover, no footer.
    sec1 = doc.sections[0]
    set_geometry(sec1)
    add_cover(doc, content.get("cover", {}), defense_type, base_dir)

    # Section 2: TABLE OF CONTENTS, roman numerals starting at i.
    if want_toc:
        sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
        set_geometry(sec2)
        set_page_number_format(sec2, "lowerRoman", start=1)
        sec2.footer.is_linked_to_previous = False
        add_page_field(sec2.footer)
        add_toc(doc, content["sections"], toc_map)

    # Section 3: body, arabic numerals restarting at 1.
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_geometry(sec3)
    set_page_number_format(sec3, "decimal", start=1)
    if not want_toc:
        sec3.footer.is_linked_to_previous = False
        add_page_field(sec3.footer)
    # (with a TOC, sec3's footer stays linked to sec2's PAGE field and only
    # the number format changes)

    counters = Counters()
    # Every chapter opens on a fresh page, in every stage. A level-1 heading
    # landing two thirds down a page, with three lines of the previous chapter
    # above it, is the single most obvious way a report reads as unformatted,
    # and it is what both the TU reference reports and IEEE-style submissions
    # avoid. The trailing white space at the foot of the previous page is the
    # intended cost, not a defect. Set false explicitly to pack the pages.
    chapter_breaks = content.get("chapter_page_breaks", True)
    first_chapter = True
    for idx, sec in enumerate(content["sections"]):
        if sec.get("heading"):
            if chapter_breaks and int(sec.get("level", 1)) == 1:
                if not first_chapter:
                    page_break(doc)
                first_chapter = False
            heading(doc, sec["heading"], int(sec.get("level", 1)))
        for text in sec.get("body", []):
            para(doc, text)
        for b in sec.get("bullets", []):
            bullet(doc, b)
        if sec.get("table"):
            add_table(doc, sec["table"], counters)
        if sec.get("gantt"):
            add_gantt_table(doc, sec["gantt"], counters)
        if sec.get("diagram"):
            add_diagram(doc, sec, counters, base_dir, out_dir, idx)
        elif sec.get("image"):
            add_image(doc, sec["image"], counters, base_dir)
        elif sec.get("placeholder"):
            add_placeholder(doc, sec["placeholder"], counters)
        for ref_i, ref in enumerate(sec.get("references", []), start=1):
            para(doc, f"[{ref_i}] {ref}", align=WD_ALIGN_PARAGRAPH.LEFT)

    doc.save(out_path)
    print(f"Built: {out_path}")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit("Usage: build_docx.py content.json output.docx [toc_map.json]")
    build(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) == 4 else None)
