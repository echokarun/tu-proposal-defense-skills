#!/usr/bin/env python3
"""Build a TU defense presentation (.pptx) from the same content JSON.

Usage: python3 build_pptx.py content.json output.pptx

Times New Roman everywhere (titles, bullets, tables, footers). 16:9 slides.
If the JSON has a "slides" array it is used verbatim; otherwise a standard TU
defense deck is auto-derived from the sections:
  Title → Introduction → Problem Statement → Objectives → Methodology →
  Feasibility → High Level Design (diagrams) → Gantt → Expected Outcome →
  Conclusion (proposal/final) / Discoveries & Findings (mid) → References →
  Thank You / Queries.
"""

import json
import os
import re
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

FONT = "Times New Roman"
TITLE_SIZE = Pt(32)
SUBTITLE_SIZE = Pt(20)
BULLET_SIZE = Pt(18)
DARK = RGBColor(0x1F, 0x38, 0x64)
BODY_COLOR = RGBColor(0x20, 0x20, 0x20)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

STAGE_LABELS = {
    "proposal": "Project Proposal Defense",
    "mid": "Mid-Term Defense",
    "progress": "Mid-Term Progress Report",
    "final": "Final Project Defense",
}


def style_frame(tf, size=BULLET_SIZE, color=BODY_COLOR, bold=False,
                align=PP_ALIGN.LEFT):
    for p in tf.paragraphs:
        p.alignment = align
        for run in p.runs:
            run.font.name = FONT
            run.font.size = size
            run.font.bold = bold
            run.font.color.rgb = color


def add_title(slide, text, size=Pt(28)):
    box = slide.shapes.add_textbox(Inches(0.6), Inches(0.35),
                                   SLIDE_W - Inches(1.2), Inches(1.0))
    tf = box.text_frame
    tf.text = text
    style_frame(tf, size=size, color=DARK, bold=True)
    return box


def add_bullets(slide, bullets, top=1.5, left=0.8, width=None, size=BULLET_SIZE):
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top),
        width or (SLIDE_W - Inches(1.6)), SLIDE_H - Inches(top) - Inches(0.6))
    tf = box.text_frame
    tf.word_wrap = True
    first = True
    for b in bullets:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        # IEEE reference entries ("[1] …") keep their number as the marker.
        p.text = b if b.startswith(("•", "[")) else "• " + b
        p.space_after = Pt(10)
    style_frame(tf, size=size)
    return box


def blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def add_image_slide(prs, title, path):
    slide = blank_slide(prs)
    add_title(slide, title)
    pic = slide.shapes.add_picture(path, Inches(1.5), Inches(1.5),
                                   height=Inches(5.2))
    max_w = SLIDE_W - Inches(1)
    if pic.width > max_w:
        # rescale both dimensions so the diagram keeps its aspect ratio
        scale = max_w / pic.width
        pic.width = Emu(int(pic.width * scale))
        pic.height = Emu(int(pic.height * scale))
        pic.top = Emu(int(Inches(1.5) + (Inches(5.2) - pic.height) / 2))
    pic.left = Emu(int((SLIDE_W - pic.width) / 2))
    return slide


def add_placeholder_slide(prs, title, caption):
    slide = blank_slide(prs)
    add_title(slide, title)
    box = slide.shapes.add_textbox(Inches(2.5), Inches(3.0), Inches(8.3),
                                   Inches(1.5))
    tf = box.text_frame
    tf.text = f"[Insert {caption} here]"
    style_frame(tf, size=Pt(20), color=RGBColor(0x88, 0x88, 0x88),
                align=PP_ALIGN.CENTER)
    return slide


def add_gantt_slide(prs, gantt):
    slide = blank_slide(prs)
    add_title(slide, "Gantt Chart")
    periods = gantt.get("periods", 12)
    if isinstance(periods, int):
        labels = [str(i) for i in range(1, periods + 1)]
        corner = f"Activity / {gantt.get('unit', 'Weeks')}"
    else:
        labels = [str(x) for x in periods]
        corner = "Activity"
    tasks = gantt["tasks"]
    rows, cols = 1 + len(tasks), 1 + len(labels)
    shape = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(1.6),
                                   SLIDE_W - Inches(1.0), Inches(0.42) * rows)
    table = shape.table
    table.columns[0].width = Inches(3.2)
    hdr = [corner] + labels
    for j, text in enumerate(hdr):
        cell = table.cell(0, j)
        cell.text = text
        style_frame(cell.text_frame, size=Pt(12), bold=True,
                    align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
    for i, task in enumerate(tasks, start=1):
        cell = table.cell(i, 0)
        cell.text = task["name"]
        style_frame(cell.text_frame, size=Pt(12))
        start, end = int(task["start"]), int(task["end"])
        done_until = int(task.get("done_until", 0))
        for p_idx in range(start, min(end, len(labels)) + 1):
            c = table.cell(i, p_idx)
            c.fill.solid()
            c.fill.fore_color.rgb = (RGBColor(0x70, 0xAD, 0x47)
                                     if p_idx <= done_until
                                     else RGBColor(0x44, 0x72, 0xC4))
    return slide


def clip(text, n=180):
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def sentences(paras, max_bullets=5):
    out = []
    for para in paras:
        for s in re.split(r"(?<=[.!?])\s+", para):
            s = s.strip()
            if len(s) > 25:
                out.append(clip(s))
            if len(out) >= max_bullets:
                return out
    return out


def find(sections, needle):
    return [s for s in sections if needle in s.get("heading", "").lower()]


def derive_slides(content):
    """Standard TU defense deck derived from the report sections."""
    secs = content["sections"]
    slides = []

    def sec_bullets(needle, max_b=5):
        hits = find(secs, needle)
        return sentences([t for h in hits for t in h.get("body", [])], max_b)

    for needle, title in [("introduction", "Introduction"),
                          ("problem statement", "Problem Statement")]:
        bl = sec_bullets(needle)
        if bl:
            slides.append({"title": title, "bullets": bl})

    for h in find(secs, "objectives"):
        if h.get("bullets"):
            slides.append({"title": "Objectives", "bullets": h["bullets"]})

    meth = sec_bullets("methodology", 4)
    feas = (sec_bullets("technical feasibility", 2)
            + sec_bullets("operational feasibility", 2)) \
        or sec_bullets("feasibility", 4)
    if meth:
        slides.append({"title": "Methodology", "bullets": meth})
    if feas:
        slides.append({"title": "Feasibility Study", "bullets": feas})

    for s in secs:
        head = s.get("heading", "")
        title = re.sub(r"^(chapter\s+\d+:\s*|[0-9a-z.]+\s+)", "", head,
                       flags=re.I) or "System Design"
        diag, img, ph = s.get("diagram"), s.get("image"), s.get("placeholder")
        if diag and diag.get("type") == "gantt":
            # same rendered figure as the report — imports into Canva as one
            # movable image (a native table can shift on import)
            slides.append({"title": "Gantt Chart", "diagram": diag})
        elif diag:
            slides.append({"title": title, "diagram": diag})
        elif img:
            slides.append({"title": title, "image": img["path"],
                           "caption": img.get("caption", title)})
        elif ph:
            slides.append({"title": title, "placeholder": ph})
        elif s.get("gantt"):
            slides.append({"gantt": s["gantt"]})

    if content.get("defense_type") in ("progress", "final"):
        impl = sec_bullets("implementation details", 4) \
            or sec_bullets("implementation", 4)
        test = sec_bullets("testing", 4)
        if impl:
            slides.append({"title": "Implementation", "bullets": impl})
        if test:
            slides.append({"title": "Testing", "bullets": test})

    outcome = sec_bullets("outcome", 4)
    if outcome:
        slides.append({"title": "Expected Outcome"
                       if content.get("defense_type") != "final"
                       else "Outcome and Results", "bullets": outcome})

    if content.get("defense_type") == "mid":
        for needle, title in [("work completed", "Work Completed"),
                              ("problems faced", "Problems Faced and Solutions"),
                              ("work remaining", "Work Remaining")]:
            bl = sec_bullets(needle, 4)
            if bl:
                slides.append({"title": title, "bullets": bl})
    else:
        concl = sec_bullets("conclusion", 4)
        if concl:
            slides.append({"title": "Conclusion", "bullets": concl})

    for s in find(secs, "references"):
        refs = s.get("references", [])
        if refs:
            slides.append({"title": "References",
                           "bullets": [f"[{i}] {clip(r, 120)}"
                                       for i, r in enumerate(refs[:6], 1)],
                           "small": True})
    return slides


def build(content_path, out_path):
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    base_dir = os.path.dirname(os.path.abspath(content_path))
    cover = content.get("cover", {})

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    # Title slide
    slide = blank_slide(prs)
    y = 1.1
    stage_label = STAGE_LABELS.get(content.get("defense_type", "proposal"), "")
    for text, size, bold in [
            (cover.get("university", "TRIBHUVAN UNIVERSITY").upper(), Pt(22), True),
            (cover.get("college", ""), Pt(20), True),
            (stage_label, Pt(16), False),
            (cover.get("title", "Project Title"), TITLE_SIZE, True),
            ("", Pt(8), False),
            (("Presented by: " + ", ".join(cover["submitted_by"]))
             if cover.get("submitted_by") else "", SUBTITLE_SIZE, False),
            (("Supervisor: " + cover["supervisor"])
             if cover.get("supervisor") else "", Pt(16), False),
            (cover.get("date", ""), Pt(16), False)]:
        if not text:
            y += 0.3
            continue
        box = slide.shapes.add_textbox(Inches(0.8), Inches(y),
                                       SLIDE_W - Inches(1.6), Inches(0.9))
        tf = box.text_frame
        tf.word_wrap = True
        tf.text = text
        style_frame(tf, size=size, bold=bold, align=PP_ALIGN.CENTER,
                    color=DARK if bold else BODY_COLOR)
        y += 0.75 if size >= TITLE_SIZE else 0.55

    for si, spec in enumerate(content.get("slides") or derive_slides(content)):
        if "gantt" in spec:
            add_gantt_slide(prs, spec["gantt"])
            continue
        if "diagram" in spec:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import diagram_lib
            assets = os.path.join(
                os.path.dirname(os.path.abspath(out_path)) or ".", "assets")
            os.makedirs(assets, exist_ok=True)
            png = os.path.join(assets,
                               f"slide-{si:02d}-{spec['diagram']['type']}.png")
            diagram_lib.render(spec["diagram"], png)
            add_image_slide(prs, spec["title"], png)
            continue
        if "image" in spec:
            path = spec["image"]
            if not os.path.isabs(path):
                path = os.path.join(base_dir, path)
            add_image_slide(prs, spec["title"], path)
            continue
        if "placeholder" in spec:
            add_placeholder_slide(prs, spec["title"], spec["placeholder"])
            continue
        slide = blank_slide(prs)
        add_title(slide, spec["title"])
        add_bullets(slide, spec.get("bullets", []),
                    size=Pt(14) if spec.get("small") else BULLET_SIZE)

    # Closing slide
    slide = blank_slide(prs)
    box = slide.shapes.add_textbox(Inches(1), Inches(3), SLIDE_W - Inches(2),
                                   Inches(1.5))
    tf = box.text_frame
    tf.text = "Thank You!\nAny Questions?"
    style_frame(tf, size=Pt(32), bold=True, color=DARK, align=PP_ALIGN.CENTER)

    prs.save(out_path)
    print(f"Built: {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: build_pptx.py content.json output.pptx")
    build(sys.argv[1], sys.argv[2])
