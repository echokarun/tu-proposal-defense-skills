#!/usr/bin/env python3
"""Verify a built TU defense .docx against the format contract — 4 passes.

Usage: python3 verify_docx.py output.docx content.json

Pass 1 — Page geometry: A4, margins L=1.5" T/B/R=1".
Pass 2 — Typography: Times New Roman on every run (all font slots); heading
         sizes 16/14/12 bold by level; body/captions/references 12pt.
Pass 3 — Spacing & alignment: 1.5 line spacing on all narrative paragraphs;
         body justified, headings left, captions centered.
Pass 4 — Structure & defense-type rules: mandatory section tree present in
         order; Objectives <= 3 bullets; feasibility = technical+operational
         only; Conclusion present for proposal/final and ABSENT for mid (mid
         requires Discoveries + Work Completed/Remaining); Gantt table with
         shaded cells; numbered references.

Exit code 0 only if all four passes succeed.
"""

import json
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt

FONT = "Times New Roman"
TOL = Pt(0.5)

failures = []


def check(passno, ok, msg):
    if not ok:
        failures.append((passno, msg))


def iter_all_paragraphs(doc):
    """Document-body paragraphs plus every table-cell paragraph, plus footers."""
    for p in doc.paragraphs:
        yield p, "body"
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    yield p, "table"
    for section in doc.sections:
        for container in (section.footer, section.header,
                          section.first_page_footer, section.first_page_header):
            for p in container.paragraphs:
                yield p, "footer"


def run_fonts_ok(run):
    if run.font.name != FONT:
        return False, f"font.name={run.font.name!r}"
    rPr = run._element.find(qn("w:rPr"))
    rFonts = rPr.find(qn("w:rFonts")) if rPr is not None else None
    if rFonts is None:
        return False, "missing w:rFonts"
    for slot in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        if rFonts.get(qn(slot)) != FONT:
            return False, f"{slot}={rFonts.get(qn(slot))!r}"
    return True, ""


def split_cover(doc):
    """Paragraph index of the cover's page break; cover = paragraphs before it."""
    for i, p in enumerate(doc.paragraphs):
        for br in p._element.iter(qn("w:br")):
            if br.get(qn("w:type")) == "page":
                return i
    return -1


def main(docx_path, content_path):
    doc = Document(docx_path)
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    defense_type = content.get("defense_type", "proposal")

    # ---------------- Pass 1: page geometry ----------------
    s = doc.sections[0]
    check(1, abs(s.page_width - Mm(210)) < Mm(1),
          f"page width {s.page_width} != A4 210mm")
    check(1, abs(s.page_height - Mm(297)) < Mm(1),
          f"page height {s.page_height} != A4 297mm")
    check(1, abs(s.left_margin - Inches(1.5)) < TOL,
          f"left margin {s.left_margin} != 1.5in")
    for name in ("top_margin", "bottom_margin", "right_margin"):
        val = getattr(s, name)
        check(1, abs(val - Inches(1)) < TOL, f"{name} {val} != 1in")

    # ---------------- Pass 2: typography ----------------
    for p, where in iter_all_paragraphs(doc):
        for run in p.runs:
            if not run.text.strip():
                continue
            ok, why = run_fonts_ok(run)
            check(2, ok, f"non-TNR run in {where}: {run.text[:40]!r} ({why})")
            check(2, run.font.size is not None,
                  f"run with inherited (unset) size in {where}: {run.text[:40]!r}")

    # Heading sizes by level, matched against the content JSON.
    body_break = split_cover(doc)
    check(2, body_break >= 0, "no cover page break found")
    doc_paras = doc.paragraphs
    expected_size = {1: 16, 2: 14}
    heading_idx = {}
    cursor = body_break
    for sec in content["sections"]:
        h = sec.get("heading")
        if not h:
            continue
        level = int(sec.get("level", 1))
        found = None
        for i in range(cursor + 1, len(doc_paras)):
            if doc_paras[i].text.strip() == h.strip():
                found = i
                break
        check(2, found is not None, f"heading not found in doc: {h!r}")
        if found is None:
            continue
        heading_idx[h] = found
        cursor_size = expected_size.get(level, 12)
        for run in doc_paras[found].runs:
            check(2, run.font.size == Pt(cursor_size),
                  f"heading {h!r} size {run.font.size} != {cursor_size}pt (L{level})")
            check(2, run.font.bold is True, f"heading {h!r} not bold")
        cursor = found

    # Body paragraphs from JSON must be 12pt.
    body_texts = {t for sec in content["sections"] for t in sec.get("body", [])}
    for p in doc_paras[body_break + 1:]:
        if p.text in body_texts:
            for run in p.runs:
                check(2, run.font.size == Pt(12),
                      f"body paragraph not 12pt: {p.text[:40]!r}")

    # ---------------- Pass 3: spacing & alignment ----------------
    for i, p in enumerate(doc_paras[body_break + 1:], start=body_break + 1):
        if not p.text.strip():
            continue
        ls = p.paragraph_format.line_spacing
        check(3, ls == 1.5,
              f"line spacing {ls} != 1.5 on: {p.text[:40]!r}")
        if p.text in body_texts:
            check(3, p.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY,
                  f"body paragraph not justified: {p.text[:40]!r}")
    for h, i in heading_idx.items():
        check(3, doc_paras[i].paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT,
              f"heading not left-aligned: {h!r}")

    # ---------------- Pass 4: structure & defense-type rules ----------------
    headings = [sec.get("heading", "") for sec in content["sections"]
                if sec.get("heading")]
    joined = " | ".join(headings).lower()
    all_doc_text = "\n".join(p.text for p in doc_paras).lower()

    required = ["introduction", "problem statement", "objectives", "methodology",
                "requirement identification", "study of existing system",
                "requirement collection", "feasibility study",
                "technical feasibility", "operational feasibility",
                "high level design", "flowchart", "methodology of the system",
                "working mechanism", "use-case diagram", "dfd", "er diagram",
                "gantt chart", "references"]
    required.append("outcome")
    for req in required:
        check(4, req in joined, f"missing required section: {req!r}")

    # Section order (by first occurrence in the heading sequence).
    order_probe = ["introduction", "problem statement", "objectives",
                   "methodology", "gantt chart", "references"]
    positions = []
    for probe in order_probe:
        pos = next((i for i, h in enumerate(headings) if probe in h.lower()), -1)
        check(4, pos >= 0, f"cannot locate {probe!r} for order check")
        positions.append(pos)
    check(4, positions == sorted(positions),
          f"sections out of order: {list(zip(order_probe, positions))}")

    # Feasibility must be ONLY technical + operational.
    for banned in ("economic feasibility", "schedule feasibility",
                   "legal feasibility"):
        check(4, banned not in joined and banned not in all_doc_text,
              f"feasibility study must contain only Technical and Operational — "
              f"found {banned!r}")

    # Objectives: max 3 bullets.
    for sec in content["sections"]:
        if "objectives" in sec.get("heading", "").lower():
            n = len(sec.get("bullets", []))
            check(4, 1 <= n <= 3, f"Objectives has {n} bullets (must be 1–3)")

    # Closing section by defense type.
    has_conclusion = any("conclusion" in h.lower() for h in headings)
    if defense_type == "mid":
        check(4, not has_conclusion,
              "mid defense must NOT contain a Conclusion section")
        check(4, any(k in joined for k in ("discoveries", "findings")),
              "mid defense must contain Discoveries and Findings")
        check(4, "work completed" in joined,
              "mid defense must contain Work Completed")
        check(4, "work remaining" in joined,
              "mid defense must contain Work Remaining")
    else:
        check(4, has_conclusion,
              f"{defense_type} defense must contain a Conclusion section")
    ref_pos = next((i for i, h in enumerate(headings)
                    if "references" in h.lower()), -1)
    check(4, ref_pos == len(headings) - 1, "References must be the last section")

    # Gantt chart: either a native shaded table or a rendered gantt diagram.
    gantt_table = False
    for t in doc.tables:
        shaded = sum(1 for row in t.rows for cell in row.cells
                     for shd in cell._tc.iter(qn("w:shd"))
                     if shd.get(qn("w:fill")) in ("4472C4", "70AD47"))
        if len(t.columns) >= 4 and shaded >= 3:
            gantt_table = True
    gantt_diagram = any(
        (sec.get("diagram", {}).get("type") == "gantt" or "gantt" in sec)
        for sec in content["sections"]
        if "gantt chart" in sec.get("heading", "").lower())
    check(4, gantt_table or gantt_diagram,
          "no Gantt chart found (neither shaded table nor gantt diagram)")

    # Every diagram/image section must have produced a real picture in the doc.
    n_expected_pics = sum(1 for sec in content["sections"]
                          if sec.get("diagram") or sec.get("image"))
    n_drawings = len(doc.element.body.findall(
        ".//" + qn("w:drawing")))
    check(4, n_drawings >= n_expected_pics,
          f"document has {n_drawings} rendered image(s) but content declares "
          f"{n_expected_pics} diagram/image section(s)")

    # Placeholders are a last resort — forbidden while the diagram engine works.
    try:
        import matplotlib  # noqa: F401
        engine = True
    except ImportError:
        engine = False
    if engine:
        for sec in content["sections"]:
            check(4, not sec.get("placeholder"),
                  f"placeholder used for {sec.get('placeholder')!r} although "
                  f"the diagram engine (matplotlib) is available — use a "
                  f"'diagram' spec instead")

    # Numbered references rendered.
    check(4, "[1]" in all_doc_text, "references not rendered with [n] numbering")

    # ---------------- Report ----------------
    ok_all = True
    for passno, title in [(1, "Page geometry (A4, margins 1.5/1/1/1)"),
                          (2, "Typography (Times New Roman, 16/14/12)"),
                          (3, "Spacing & alignment (1.5, justified)"),
                          (4, "Structure & defense-type rules")]:
        errs = [m for p_no, m in failures if p_no == passno]
        if errs:
            ok_all = False
            print(f"FAIL — Pass {passno}: {title}")
            for e in errs[:20]:
                print(f"   · {e}")
            if len(errs) > 20:
                print(f"   · … and {len(errs) - 20} more")
        else:
            print(f"PASS — Pass {passno}: {title}")
    print("\nRESULT:", "ALL 4 PASSES OK" if ok_all else "VERIFICATION FAILED")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: verify_docx.py output.docx content.json")
    main(sys.argv[1], sys.argv[2])
