#!/usr/bin/env python3
"""Verify a built TU defense .pptx against the format contract (Pass 7).

Usage: python3 verify_pptx.py deck.pptx content.json

7a  Slide geometry: 16:9, 13.333in x 7.5in.
7b  Typography: Times New Roman with an explicit size on every non-empty run,
    in text boxes and table cells alike.
7c  Layout: every shape fully inside the slide bounds. A shape hanging off
    the edge shifts or clips when the deck is imported into Canva.
7d  Structure and stage rules: the title slide carries the project title, the
    stage's required topic slides are present, Objectives keeps to 3 bullets,
    "mid" has Discoveries rather than a Conclusion, References are numbered
    IEEE style, and the deck closes on a Thank You slide.
7e  Coverage: the deck presents the report. Every level 1 chapter has a
    slide, and every figure and table declared in the content reaches the
    deck as a real picture or a real table.
7f  Readability and prose: no bullet longer than 150 characters, no more than
    6 bullets on a slide, nothing truncated, and not one em dash, en dash,
    double hyphen or ellipsis anywhere in the deck.

Exit code 0 only if every check succeeds.
"""

import json
import os
import re
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Inches

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prose_rules

FONT = "Times New Roman"
MAX_CHARS = 150
MAX_POINTS = 6

REQUIRED_TITLES = {
    "proposal": ["introduction", "problem statement", "objectives",
                 "methodology", "software development model", "feasibility",
                 "gantt", "outcome", "conclusion", "references"],
    "mid": ["introduction", "problem statement", "objectives", "methodology",
            "software development model", "feasibility", "gantt", "outcome",
            "work completed", "problems faced", "work remaining",
            "references"],
    "progress": ["introduction", "problem statement", "objectives",
                 "software development model", "feasibility",
                 "implementation", "testing", "conclusion", "references"],
    "final": ["introduction", "problem statement", "objectives",
              "software development model", "feasibility", "implementation",
              "testing", "conclusion", "references"],
}

failures = []


def check(tag, ok, msg):
    if not ok:
        failures.append((tag, msg))


def iter_runs(slide):
    for shape in slide.shapes:
        if shape.has_text_frame:
            for p in shape.text_frame.paragraphs:
                for r in p.runs:
                    yield r, "text"
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    for p in cell.text_frame.paragraphs:
                        for r in p.runs:
                            yield r, "table"


def slide_title(slide):
    """First non-empty text shape. build_pptx adds the title box first."""
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip():
            return shape.text_frame.text.strip()
    return ""


def slide_text(slide):
    parts = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            parts.append(shape.text_frame.text)
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    parts.append(cell.text_frame.text)
    return "\n".join(parts)


def bullet_lines(slide):
    out = []
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        for line in shape.text_frame.text.splitlines():
            t = line.strip()
            if t.startswith(("•", "[")):
                out.append(t)
    return out


def count(prs, kind):
    n = 0
    for slide in prs.slides:
        for shape in slide.shapes:
            if kind == "picture" and shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                n += 1
            if kind == "table" and shape.has_table:
                n += 1
    return n


def short_title(heading):
    t = re.sub(r"^chapter\s+\d+\s*[:.\-]\s*", "", heading.strip(), flags=re.I)
    t = re.sub(r"^\d+(\.\d+)*\s+", "", t)
    return t.strip().lower()


def main(pptx_path, content_path):
    prs = Presentation(pptx_path)
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    stage = content.get("defense_type", "proposal")
    if stage not in REQUIRED_TITLES:
        sys.exit(f"unknown defense_type {stage!r}")
    slides = list(prs.slides)
    titles = [slide_title(s).lower() for s in slides]

    # ---- 7a: geometry -----------------------------------------------------
    check("7a", abs(prs.slide_width - Inches(13.333)) < Inches(0.01),
          f"slide width {prs.slide_width} is not 13.333in (16:9)")
    check("7a", abs(prs.slide_height - Inches(7.5)) < Inches(0.01),
          f"slide height {prs.slide_height} is not 7.5in (16:9)")

    # ---- 7b: typography ---------------------------------------------------
    for si, slide in enumerate(slides, start=1):
        for run, where in iter_runs(slide):
            if not run.text.strip():
                continue
            check("7b", run.font.name == FONT,
                  f"slide {si}: non-TNR {where} run {run.text[:36]!r} "
                  f"(font={run.font.name!r})")
            check("7b", run.font.size is not None,
                  f"slide {si}: run with inherited (unset) size: "
                  f"{run.text[:36]!r}")

    # ---- 7c: layout bounds ------------------------------------------------
    tol = Inches(0.05)
    for si, slide in enumerate(slides, start=1):
        for shape in slide.shapes:
            if shape.left is None:
                continue
            check("7c", shape.left >= -tol and shape.top >= -tol
                  and shape.left + shape.width <= prs.slide_width + tol
                  and shape.top + shape.height <= prs.slide_height + tol,
                  f"slide {si}: shape {shape.shape_type} extends beyond the "
                  f"slide bounds (breaks on Canva import)")

    # ---- 7d: structure and stage rules ------------------------------------
    check("7d", len(slides) >= 8, f"only {len(slides)} slides")

    cover_title = content.get("cover", {}).get("title", "")
    if cover_title:
        check("7d", cover_title in slide_text(slides[0]),
              f"title slide does not carry the project title {cover_title!r}")

    for req in REQUIRED_TITLES[stage]:
        check("7d", any(req in t for t in titles),
              f"missing required slide for {stage}: {req!r}")

    has_conclusion = any("conclusion" in t for t in titles)
    if stage == "mid":
        check("7d", not has_conclusion,
              "a mid defense deck must not contain a Conclusion slide")
        check("7d", any("discoveries" in t or "findings" in t for t in titles),
              "a mid defense deck must contain Discoveries and Findings")
    else:
        check("7d", has_conclusion,
              f"a {stage} deck must contain a Conclusion slide")

    for s in slides:
        if slide_title(s).lower().startswith("objectives"):
            n = len(bullet_lines(s))
            check("7d", 1 <= n <= 3,
                  f"Objectives slide has {n} bullets (TU allows at most 3)")

    if any(sec.get("references") for sec in content["sections"]):
        ref = [s for s in slides if "references" in slide_title(s).lower()]
        check("7d", bool(ref), "References slide missing")
        if ref:
            check("7d", "[1]" in slide_text(ref[0]),
                  "References slide is not numbered IEEE style ([1] ...)")

    check("7d", "thank you" in slide_text(slides[-1]).lower(),
          "closing Thank You slide missing")

    # ---- 7e: coverage of the report ---------------------------------------
    custom = content.get("slides")
    chapters = [s["heading"] for s in content["sections"]
                if s.get("heading") and int(s.get("level", 1)) == 1]
    for ch in chapters:
        key = short_title(ch)
        head = key.split()[0] if key else ""
        check("7e", any(head in t for t in titles),
              f"the deck never presents report chapter {ch!r}; the slides "
              f"must cover the report, not a subset of it")

    if custom:
        want_pics = sum(1 for s in custom if s.get("diagram") or s.get("image"))
        want_tables = sum(1 for s in custom if s.get("table"))
    else:
        want_pics = sum(1 for s in content["sections"]
                        if s.get("diagram") or s.get("image"))
        want_tables = sum(1 for s in content["sections"] if s.get("table"))
    check("7e", count(prs, "picture") >= want_pics,
          f"deck has {count(prs, 'picture')} picture(s) but the report "
          f"declares {want_pics} figure(s)")
    check("7e", count(prs, "table") >= want_tables,
          f"deck has {count(prs, 'table')} table(s) but the report declares "
          f"{want_tables}")

    # ---- 7e (cont): APA tables on slides -----------------------------------
    for si, slide in enumerate(slides, start=1):
        for shape in slide.shapes:
            if not shape.has_table:
                continue
            tbl = shape.table
            check("7e", tbl.first_row is False and tbl.horz_banding is False,
                  f"slide {si}: table still uses PowerPoint's banded style; "
                  f"an APA table has no emphasised header and no striping")
            for row in tbl.rows:
                for cell in row.cells:
                    solid = cell._tc.findall(
                        ".//{http://schemas.openxmlformats.org/drawingml/"
                        "2006/main}solidFill")
                    fill_solid = cell._tc.find(
                        "{http://schemas.openxmlformats.org/drawingml/2006/"
                        "main}tcPr/{http://schemas.openxmlformats.org/"
                        "drawingml/2006/main}solidFill")
                    check("7e", fill_solid is None,
                          f"slide {si}: shaded table cell; APA tables are "
                          f"unshaded")
                    del solid

    # ---- 7f: readability and prose ----------------------------------------
    # A Contents list and an IEEE reference list are read off the slide, not
    # spoken from it, so neither is held to the talking-slide limits.
    LIST_SLIDES = ("contents", "references")
    for si, slide in enumerate(slides, start=1):
        title = slide_title(slide).lower()
        bullets = bullet_lines(slide)
        if not any(k in title for k in LIST_SLIDES):
            check("7f", len(bullets) <= MAX_POINTS,
                  f"slide {si} ({slide_title(slide)!r}) has {len(bullets)} "
                  f"bullets (max {MAX_POINTS})")
        for b in bullets:
            if b.startswith("["):          # IEEE entry, quoted in full
                continue
            body = b.lstrip("• ").strip()
            check("7f", len(body) <= MAX_CHARS,
                  f"slide {si}: bullet is {len(body)} chars (max "
                  f"{MAX_CHARS}), a slide is a headline not a paragraph: "
                  f"{body[:70]!r}")
        text = slide_text(slide)
        title = slide_title(slide)
        for line in text.splitlines():
            if not line.strip():
                continue
            is_prose = line.strip() != title.strip() \
                and not line.strip().startswith(("Figure ", "Table "))
            for needle, reason in prose_rules.scan(line, prose=is_prose):
                check("7f", False,
                      f"slide {si}: {reason} in "
                      f"\"{prose_rules.context(line, needle)}\"")

    # ---- report -----------------------------------------------------------
    ok = True
    for tag, label in [("7a", "Slide geometry (16:9)"),
                       ("7b", "Typography (Times New Roman)"),
                       ("7c", "Layout (shapes within slide bounds)"),
                       ("7d", "Structure and stage rules"),
                       ("7e", "Coverage of the report"),
                       ("7f", "Readability and prose (no dashes)")]:
        errs = [m for t, m in failures if t == tag]
        if errs:
            ok = False
            print(f"FAIL  Pass {tag}: {label}")
            for e in errs[:20]:
                print(f"   . {e}")
            if len(errs) > 20:
                print(f"   . and {len(errs) - 20} more")
        else:
            print(f"PASS  Pass {tag}: {label}")
    print("RESULT:", "PASS 7 OK (Canva-importable deck)"
          if ok else "PPTX VERIFICATION FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: verify_pptx.py deck.pptx content.json")
    main(sys.argv[1], sys.argv[2])
