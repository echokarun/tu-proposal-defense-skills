#!/usr/bin/env python3
"""Build a TU defense-format .docx from a content JSON.

Usage: python3 build_docx.py content.json output.docx

Enforces (see references/format-spec.md):
  A4; margins L=1.5" T/B/R=1"; Times New Roman on every run (incl. eastAsia/cs);
  headings 16/14/12 bold; body 12pt justified 1.5 line spacing; captions
  (figures below, tables above); native shaded Gantt table; footer page numbers
  suppressed on the cover page.
"""

import json
import os
import sys

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

FONT = "Times New Roman"
SIZE_TITLE = 16       # cover project title + level-1 headings
SIZE_SUBHEAD = 14     # level-2 headings + cover institution lines
SIZE_BODY = 12        # body, level-3+ headings, tables, captions, page numbers
LINE_SPACING = 1.5
GANTT_PLANNED = "4472C4"   # blue
GANTT_DONE = "70AD47"      # green

REPORT_LABELS = {
    "proposal": "A Proposal Defense Report on",
    "mid": "A Mid-Term Defense Report on",
    "final": "A Final Defense Report on",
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
    size = SIZE_TITLE if level == 1 else SIZE_SUBHEAD if level == 2 else SIZE_BODY
    return para(doc, text, size=size, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                space_before=12 if level == 1 else 6, space_after=6)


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
               align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.alignment = align
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(0)
    # Even empty cells get a formatted (empty-text is skipped) run only if text.
    if text != "":
        set_run_font(p.add_run(str(text)), size=size, bold=bold)


class Counters:
    def __init__(self):
        self.figure = 0
        self.table = 0


def add_caption(doc, kind, n, text):
    label = f"{kind} {n}: {text}"
    return para(doc, label, size=SIZE_BODY, align=WD_ALIGN_PARAGRAPH.CENTER,
                space_before=4, space_after=10)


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
    run = p.add_run()
    set_run_font(run)
    run.add_picture(path, width=width)
    counters.figure += 1
    add_caption(doc, "Figure", counters.figure, spec["caption"])


def add_placeholder(doc, caption, counters):
    """Bordered frame the student pastes a diagram into, with a real caption."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(5.5)
    tr = tbl.rows[0]
    tr.height = Inches(2.8)
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(90)
    set_run_font(p.add_run(f"[Insert {caption} here]"), size=SIZE_BODY,
                 italic=True, color="808080")
    counters.figure += 1
    add_caption(doc, "Figure", counters.figure, caption)


def add_table(doc, spec, counters):
    counters.table += 1
    add_caption(doc, "Table", counters.table, spec["caption"])
    header = spec["header"]
    rows = spec["rows"]
    tbl = doc.add_table(rows=1 + len(rows), cols=len(header))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        style_cell(tbl.rows[0].cells[j], h, bold=True)
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            style_cell(tbl.rows[i].cells[j], val,
                       align=WD_ALIGN_PARAGRAPH.LEFT if j == 0
                       else WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "", space_after=6)


def add_gantt(doc, spec, counters):
    counters.table += 1
    add_caption(doc, "Table", counters.table,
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
    # Fixed layout: wide activity column, equal period columns. Usable width on
    # A4 with 1.5"/1" margins is 5.77".
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    name_w = Inches(1.7)
    period_w = Inches(min(0.42, (5.77 - 1.7) / len(labels)))
    # Width must live in tblGrid's gridCol elements (what Word/LibreOffice
    # actually honor for fixed layout), plus tcW on each cell.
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
    legend = "Legend: blue = planned duration"
    if any_done:
        legend += ", green = completed"
    para(doc, legend, size=SIZE_BODY, italic=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=10)


def add_footer_page_numbers(doc):
    section = doc.sections[0]
    section.different_first_page_header_footer = True  # no number on cover
    footer = section.footer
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


def add_cover(doc, cover, defense_type):
    def cline(text, size=SIZE_BODY, bold=False, before=0, after=6):
        return para(doc, text, size=size, bold=bold,
                    align=WD_ALIGN_PARAGRAPH.CENTER,
                    space_before=before, space_after=after)

    cline(cover.get("university", "TRIBHUVAN UNIVERSITY").upper(),
          size=SIZE_SUBHEAD, bold=True, before=24)
    cline(cover.get("college", "[College Name]"), size=SIZE_SUBHEAD, bold=True)
    if cover.get("address"):
        cline(cover["address"], size=SIZE_BODY)
    label = cover.get("report_label") or REPORT_LABELS[defense_type]
    cline(label, size=SIZE_BODY, before=30)
    cline(f"“{cover['title']}”", size=SIZE_TITLE, bold=True, after=12)
    cline(cover.get(
        "fulfillment",
        "In partial fulfillment of the requirements of the degree"),
        size=SIZE_BODY, before=18)
    cline("Submitted By", size=SIZE_BODY, bold=True, before=30)
    for name in cover.get("submitted_by", ["[Student Name]"]):
        cline(name, size=SIZE_BODY)
    cline("Submitted To", size=SIZE_BODY, bold=True, before=18)
    for line in cover.get("submitted_to", "[Department]").split("\n"):
        cline(line, size=SIZE_BODY)
    if cover.get("supervisor"):
        cline("Under the Supervision of", size=SIZE_BODY, bold=True, before=18)
        cline(cover["supervisor"], size=SIZE_BODY)
    cline(cover.get("date", ""), size=SIZE_BODY, before=24)
    doc.add_page_break()


def build(content_path, out_path):
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    base_dir = os.path.dirname(os.path.abspath(content_path))
    defense_type = content.get("defense_type", "proposal")
    if defense_type not in REPORT_LABELS:
        sys.exit(f"defense_type must be one of {list(REPORT_LABELS)}")

    doc = Document()

    # Page geometry — A4, TU margins.
    section = doc.sections[0]
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = Inches(1.5)
    section.right_margin = Inches(1)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)

    # Belt-and-braces: default document styles also to TNR 12.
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

    add_footer_page_numbers(doc)
    add_cover(doc, content.get("cover", {}), defense_type)

    out_dir = os.path.dirname(os.path.abspath(out_path)) or "."
    counters = Counters()
    for idx, sec in enumerate(content["sections"]):
        if sec.get("heading"):
            heading(doc, sec["heading"], int(sec.get("level", 1)))
        for text in sec.get("body", []):
            para(doc, text)
        for b in sec.get("bullets", []):
            bullet(doc, b)
        if sec.get("table"):
            add_table(doc, sec["table"], counters)
        if sec.get("gantt"):
            add_gantt(doc, sec["gantt"], counters)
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
    if len(sys.argv) != 3:
        sys.exit("Usage: build_docx.py content.json output.docx")
    build(sys.argv[1], sys.argv[2])
