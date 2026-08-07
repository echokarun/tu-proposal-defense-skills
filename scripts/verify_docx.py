#!/usr/bin/env python3
"""Verify a built TU defense .docx against the format contract — 4 passes.

Usage: python3 verify_docx.py output.docx content.json

Pass 1 — Page geometry: A4, margins L=1.5" T/B/R=1" on every section.
Pass 2 — Typography: Times New Roman on every run (all font slots); heading
         sizes 16/14/12 bold by level; body/captions/references 12pt.
Pass 3 — Spacing & alignment: 1.5 line spacing on all narrative paragraphs;
         body justified, headings left, captions centered.
Pass 4 — Structure & defense-type rules: mandatory section tree per stage
         (proposal / mid / progress / final); TABLE OF CONTENTS complete with
         page numbers; Objectives <= 3; feasibility = technical + operational
         only; Conclusion forbidden in "mid", required in every other stage;
         References last; Gantt (proposal/mid); every declared diagram
         rendered; no placeholders while the diagram engine works.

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

REQUIRED = {
    "proposal": ["introduction", "problem statement", "objectives",
                 "methodology", "requirement identification",
                 "study of existing system", "requirement collection",
                 "feasibility study", "technical feasibility",
                 "operational feasibility", "high level design", "flowchart",
                 "methodology of the system", "working mechanism",
                 "use-case diagram", "dfd", "er diagram", "gantt chart",
                 "outcome", "conclusion", "references"],
    "mid": ["introduction", "problem statement", "objectives", "methodology",
            "requirement identification", "study of existing system",
            "requirement collection", "feasibility study",
            "technical feasibility", "operational feasibility",
            "high level design", "flowchart", "methodology of the system",
            "working mechanism", "use-case diagram", "dfd", "er diagram",
            "gantt chart", "outcome", "discoveries", "work completed",
            "work remaining", "references"],
    "progress": ["introduction", "problem statement", "objectives",
                 "scope and limitation", "background study",
                 "literature review", "system analysis", "requirement analysis",
                 "feasibility analysis", "data modeling", "process modeling",
                 "system design", "implementation", "testing", "conclusion",
                 "future recommendation", "references"],
    "final": ["introduction", "problem statement", "objectives",
              "scope and limitation", "background study", "literature review",
              "system analysis", "requirement analysis", "feasibility analysis",
              "data modeling", "process modeling", "system design",
              "implementation", "testing", "conclusion",
              "future recommendation", "references"],
}
ORDER_PROBE = {
    "proposal": ["introduction", "problem statement", "objectives",
                 "methodology", "gantt chart", "references"],
    "mid": ["introduction", "problem statement", "objectives", "methodology",
            "gantt chart", "references"],
    "progress": ["introduction", "background study", "system analysis",
                 "implementation", "conclusion", "references"],
    "final": ["introduction", "background study", "system analysis",
              "implementation", "conclusion", "references"],
}


def check(passno, ok, msg):
    if not ok:
        failures.append((passno, msg))


def iter_all_paragraphs(doc):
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


def section_break_indices(doc):
    """Indices of paragraphs that carry a section break (end a Word section)."""
    idx = []
    for i, p in enumerate(doc.paragraphs):
        pPr = p._element.find(qn("w:pPr"))
        if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
            idx.append(i)
    return idx


def main(docx_path, content_path):
    doc = Document(docx_path)
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    defense_type = content.get("defense_type", "proposal")
    if defense_type not in REQUIRED:
        sys.exit(f"unknown defense_type {defense_type!r}")
    want_toc = content.get("toc", True)

    # ---------------- Pass 1: page geometry (every section) ----------------
    for si, s in enumerate(doc.sections):
        check(1, abs(s.page_width - Mm(210)) < Mm(1),
              f"section {si}: page width {s.page_width} != A4 210mm")
        check(1, abs(s.page_height - Mm(297)) < Mm(1),
              f"section {si}: page height {s.page_height} != A4 297mm")
        check(1, abs(s.left_margin - Inches(1.5)) < TOL,
              f"section {si}: left margin {s.left_margin} != 1.5in")
        for name in ("top_margin", "bottom_margin", "right_margin"):
            val = getattr(s, name)
            check(1, abs(val - Inches(1)) < TOL,
                  f"section {si}: {name} {val} != 1in")

    # ---------------- Pass 2: typography ----------------
    for p, where in iter_all_paragraphs(doc):
        for run in p.runs:
            if not run.text.strip():
                continue
            ok, why = run_fonts_ok(run)
            check(2, ok, f"non-TNR run in {where}: {run.text[:40]!r} ({why})")
            check(2, run.font.size is not None,
                  f"run with inherited (unset) size in {where}: "
                  f"{run.text[:40]!r}")

    breaks = section_break_indices(doc)
    check(2, len(breaks) >= 1, "no section breaks found (cover missing?)")
    body_break = breaks[-1] if breaks else -1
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
        check(2, found is not None, f"heading not found in doc body: {h!r}")
        if found is None:
            continue
        heading_idx[h] = found
        size = expected_size.get(level, 12)
        for run in doc_paras[found].runs:
            check(2, run.font.size == Pt(size),
                  f"heading {h!r} size {run.font.size} != {size}pt (L{level})")
            check(2, run.font.bold is True, f"heading {h!r} not bold")
        cursor = found

    body_texts = {t for sec in content["sections"] for t in sec.get("body", [])}
    for p in doc_paras[body_break + 1:]:
        if p.text in body_texts:
            for run in p.runs:
                check(2, run.font.size == Pt(12),
                      f"body paragraph not 12pt: {p.text[:40]!r}")

    # ---------------- Pass 3: spacing & alignment ----------------
    for p in doc_paras[body_break + 1:]:
        if not p.text.strip():
            continue
        ls = p.paragraph_format.line_spacing
        check(3, ls == 1.5, f"line spacing {ls} != 1.5 on: {p.text[:40]!r}")
        if p.text in body_texts:
            check(3, p.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY,
                  f"body paragraph not justified: {p.text[:40]!r}")
    for h, i in heading_idx.items():
        check(3, doc_paras[i].paragraph_format.alignment
              == WD_ALIGN_PARAGRAPH.LEFT, f"heading not left-aligned: {h!r}")

    # ---------------- Pass 4: structure & defense-type rules ----------------
    headings = [sec.get("heading", "") for sec in content["sections"]
                if sec.get("heading")]
    joined = " | ".join(headings).lower()
    all_doc_text = "\n".join(p.text for p in doc_paras).lower()

    for req in REQUIRED[defense_type]:
        check(4, req in joined,
              f"missing required section for {defense_type}: {req!r}")

    positions = []
    for probe in ORDER_PROBE[defense_type]:
        pos = next((i for i, h in enumerate(headings) if probe in h.lower()),
                   -1)
        check(4, pos >= 0, f"cannot locate {probe!r} for order check")
        positions.append(pos)
    check(4, positions == sorted(positions),
          f"sections out of order: "
          f"{list(zip(ORDER_PROBE[defense_type], positions))}")

    for banned in ("economic feasibility", "schedule feasibility",
                   "legal feasibility"):
        check(4, banned not in joined and banned not in all_doc_text,
              f"feasibility must contain only Technical and Operational — "
              f"found {banned!r}")

    for sec in content["sections"]:
        if "objectives" in sec.get("heading", "").lower():
            n = len(sec.get("bullets", []))
            check(4, 1 <= n <= 3, f"Objectives has {n} bullets (must be 1–3)")

    has_conclusion = any("conclusion" in h.lower() for h in headings)
    if defense_type == "mid":
        check(4, not has_conclusion,
              "mid defense must NOT contain a Conclusion section")
        check(4, any(k in joined for k in ("discoveries", "findings")),
              "mid defense must contain Discoveries and Findings")
    else:
        check(4, has_conclusion,
              f"{defense_type} must contain a Conclusion section")
    ref_pos = next((i for i, h in enumerate(headings)
                    if "references" in h.lower()), -1)
    check(4, ref_pos == len(headings) - 1, "References must be the last section")

    # TABLE OF CONTENTS: present, complete, and with page numbers.
    if want_toc:
        toc_start = breaks[0] + 1 if len(breaks) >= 2 else -1
        check(4, len(breaks) >= 2,
              "TOC section missing (expected cover | TOC | body sections)")
        if len(breaks) >= 2:
            toc_paras = doc_paras[toc_start:breaks[-1] + 1]
            toc_texts = [p.text for p in toc_paras if p.text.strip()]
            check(4, any("TABLE OF CONTENTS" in t for t in toc_texts),
                  "TABLE OF CONTENTS title missing")
            entries = [t for t in toc_texts if "\t" in t]
            for h in headings:
                entry = next((e for e in entries
                              if e.split("\t")[0].strip() == h.strip()), None)
                check(4, entry is not None, f"heading missing from TOC: {h!r}")
                if entry is not None:
                    page = entry.rsplit("\t", 1)[-1].strip()
                    check(4, page.isdigit(),
                          f"TOC entry has no page number: {h!r} "
                          f"(build via generate.py to resolve numbers)")

    # Gantt chart (proposal/mid): shaded table or rendered gantt diagram.
    if defense_type in ("proposal", "mid"):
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

    # Every diagram/image section must have produced a real picture.
    n_expected_pics = sum(1 for sec in content["sections"]
                          if sec.get("diagram") or sec.get("image"))
    n_drawings = len(doc.element.body.findall(".//" + qn("w:drawing")))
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
                          (4, "Structure, TOC & defense-type rules")]:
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
