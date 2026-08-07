#!/usr/bin/env python3
"""Verify a built TU defense .pptx against the format contract — Pass 6.

Usage: python3 verify_pptx.py deck.pptx content.json

Pass 6a — Slide geometry: 16:9, 13.333" x 7.5".
Pass 6b — Typography: Times New Roman with an explicit size on every
          non-empty run (text boxes and table cells alike).
Pass 6c — Layout: every shape fully inside the slide bounds (shapes hanging
          off-slide shift or clip when the deck is imported into Canva).
Pass 6d — Structure & stage rules: title slide carries the project title;
          required topic slides per stage; Objectives <= 3 bullets;
          Conclusion forbidden in "mid" (Discoveries instead); References
          slide numbered IEEE-style "[1] ..."; closing Thank-You slide;
          every diagram/image declared in the content present as a real
          picture shape.

Exit code 0 only if all checks succeed.
"""

import json
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Inches

FONT = "Times New Roman"

REQUIRED_TITLES = {
    "proposal": ["introduction", "problem statement", "objectives",
                 "methodology", "gantt", "references"],
    "mid": ["introduction", "problem statement", "objectives", "methodology",
            "gantt", "work completed", "work remaining", "references"],
    "progress": ["introduction", "problem statement", "objectives",
                 "references"],
    "final": ["introduction", "problem statement", "objectives",
              "references"],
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
    """First non-empty text shape — build_pptx adds the title box first."""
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


def count_pictures(prs):
    n = 0
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                n += 1
    return n


def main(pptx_path, content_path):
    prs = Presentation(pptx_path)
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    defense_type = content.get("defense_type", "proposal")
    if defense_type not in REQUIRED_TITLES:
        sys.exit(f"unknown defense_type {defense_type!r}")

    # ---- 6a: geometry -----------------------------------------------------
    check("6a", abs(prs.slide_width - Inches(13.333)) < Inches(0.01),
          f"slide width {prs.slide_width} != 13.333in (16:9)")
    check("6a", abs(prs.slide_height - Inches(7.5)) < Inches(0.01),
          f"slide height {prs.slide_height} != 7.5in (16:9)")

    # ---- 6b: typography ---------------------------------------------------
    for si, slide in enumerate(prs.slides, start=1):
        for run, where in iter_runs(slide):
            if not run.text.strip():
                continue
            check("6b", run.font.name == FONT,
                  f"slide {si}: non-TNR {where} run "
                  f"{run.text[:36]!r} (font={run.font.name!r})")
            check("6b", run.font.size is not None,
                  f"slide {si}: run with inherited (unset) size: "
                  f"{run.text[:36]!r}")

    # ---- 6c: layout bounds ------------------------------------------------
    tol = Inches(0.05)
    for si, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            if shape.left is None:
                continue
            check("6c", shape.left >= -tol and shape.top >= -tol
                  and shape.left + shape.width <= prs.slide_width + tol
                  and shape.top + shape.height <= prs.slide_height + tol,
                  f"slide {si}: shape {shape.shape_type} extends beyond the "
                  f"slide bounds (breaks on Canva import)")

    # ---- 6d: structure & stage rules --------------------------------------
    slides = list(prs.slides)
    check("6d", len(slides) >= 6, f"only {len(slides)} slides")

    cover_title = content.get("cover", {}).get("title", "")
    if cover_title:
        check("6d", cover_title in slide_text(slides[0]),
              f"title slide does not carry the project title {cover_title!r}")

    titles = [slide_title(s).lower() for s in slides]
    for req in REQUIRED_TITLES[defense_type]:
        check("6d", any(req in t for t in titles),
              f"missing required slide for {defense_type}: {req!r}")

    has_conclusion = any("conclusion" in t for t in titles)
    if defense_type == "mid":
        check("6d", not has_conclusion,
              "mid defense deck must NOT contain a Conclusion slide")
    else:
        check("6d", has_conclusion,
              f"{defense_type} deck must contain a Conclusion slide")

    for s in slides:
        if slide_title(s).lower() == "objectives":
            bullets = [p for shape in s.shapes if shape.has_text_frame
                       for p in shape.text_frame.text.splitlines()
                       if p.strip().startswith("•")]
            check("6d", 1 <= len(bullets) <= 3,
                  f"Objectives slide has {len(bullets)} bullets (must be 1-3)")

    has_refs = any(sec.get("references") for sec in content["sections"])
    if has_refs:
        ref_slides = [s for s in slides
                      if "references" in slide_title(s).lower()]
        check("6d", bool(ref_slides), "References slide missing")
        if ref_slides:
            check("6d", "[1]" in slide_text(ref_slides[0]),
                  "References slide not numbered IEEE-style ([1] ...)")

    check("6d", "thank you" in slide_text(slides[-1]).lower(),
          "closing Thank-You slide missing")

    # Every declared diagram/image must exist as a real picture. Custom
    # "slides" arrays are measured against their own image/diagram specs;
    # auto-derived decks against the content's diagram/image sections
    # (the Gantt is rendered as an image too).
    custom = content.get("slides")
    if custom:
        n_expected = sum(1 for s in custom if s.get("diagram") or s.get("image"))
    else:
        n_expected = sum(1 for sec in content["sections"]
                         if sec.get("diagram") or sec.get("image"))
    n_pics = count_pictures(prs)
    check("6d", n_pics >= n_expected,
          f"deck has {n_pics} picture(s) but content declares {n_expected} "
          f"diagram/image entries")

    # ---- report -----------------------------------------------------------
    ok_all = True
    for tag, label in [("6a", "Slide geometry (16:9)"),
                       ("6b", "Typography (Times New Roman)"),
                       ("6c", "Layout (shapes within slide bounds)"),
                       ("6d", "Structure & stage rules")]:
        errs = [m for t, m in failures if t == tag]
        if errs:
            ok_all = False
            print(f"FAIL — Pass {tag}: {label}")
            for e in errs[:20]:
                print(f"   · {e}")
            if len(errs) > 20:
                print(f"   · … and {len(errs) - 20} more")
        else:
            print(f"PASS — Pass {tag}: {label}")
    print("RESULT:", "PASS 6 OK (Canva-importable deck)"
          if ok_all else "PPTX VERIFICATION FAILED")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: verify_pptx.py deck.pptx content.json")
    main(sys.argv[1], sys.argv[2])
