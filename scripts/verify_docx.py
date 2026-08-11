#!/usr/bin/env python3
"""Verify a built TU defense .docx against the format contract, 5 passes.

Usage: python3 verify_docx.py output.docx content.json

Pass 1  Page geometry: A4, margins L=1.5" T/B/R=1" on every section.
Pass 2  Typography: Times New Roman on every run (all font slots); heading
        sizes 16/14/12 bold by level; body, captions and references 12pt.
Pass 3  Spacing and alignment: 1.5 line spacing on all narrative paragraphs;
        body justified, chapter headings centered, sub-headings left,
        captions centered.
Pass 4  Structure and defense-type rules: mandatory section tree per stage
        (proposal / mid / progress / final); TABLE OF CONTENTS complete with
        page numbers; Objectives at most 3; feasibility limited to technical
        and operational; Conclusion forbidden in "mid", required in every
        other stage; References last; a software development model figure and
        an increment shaped Gantt; every declared diagram rendered; no
        placeholders while the diagram engine works.
Pass 5  Prose: not one em dash, en dash, double hyphen or ellipsis survived
        into the rendered document (see prose_rules.py for why).

Exit code 0 only if all five passes succeed.
"""

import json
import os
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prose_rules

FONT = "Times New Roman"
TOL = Pt(0.5)

failures = []

REQUIRED = {
    "proposal": ["introduction", "problem statement", "objectives",
                 "methodology", "software development model",
                 "requirement identification",
                 "study of existing system", "requirement collection",
                 "feasibility study", "technical feasibility",
                 "operational feasibility", "high level design", "flowchart",
                 "methodology of the system", "working mechanism",
                 "use-case diagram", "dfd", "er diagram", "gantt chart",
                 "outcome", "conclusion", "references"],
    "mid": ["introduction", "problem statement", "objectives", "methodology",
            "software development model",
            "requirement identification", "study of existing system",
            "requirement collection", "feasibility study",
            "technical feasibility", "operational feasibility",
            "high level design", "flowchart", "methodology of the system",
            "working mechanism", "use-case diagram", "dfd", "er diagram",
            "gantt chart", "outcome", "discoveries", "work completed",
            "work remaining", "references"],
    "progress": ["introduction", "problem statement", "objectives",
                 "scope and limitation", "background study",
                 "literature review", "system analysis",
                 "software development model", "requirement analysis",
                 "feasibility analysis", "data modeling", "process modeling",
                 "system design", "implementation", "testing", "conclusion",
                 "future recommendation", "references"],
    "final": ["introduction", "problem statement", "objectives",
              "scope and limitation", "background study", "literature review",
              "system analysis", "software development model",
              "requirement analysis", "feasibility analysis",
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
    level_of = {sec["heading"]: int(sec.get("level", 1))
                for sec in content["sections"] if sec.get("heading")}
    for h, i in heading_idx.items():
        want = (WD_ALIGN_PARAGRAPH.CENTER if level_of.get(h, 1) == 1
                else WD_ALIGN_PARAGRAPH.LEFT)
        got = doc_paras[i].paragraph_format.alignment
        check(3, got == want,
              f"heading alignment {got} on {h!r}; level "
              f"{level_of.get(h, 1)} headings must be "
              f"{'centered' if want == WD_ALIGN_PARAGRAPH.CENTER else 'left'}")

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
              f"feasibility must contain only Technical and Operational, "
              f"found {banned!r}")

    for sec in content["sections"]:
        if "objectives" in sec.get("heading", "").lower():
            n = len(sec.get("bullets", []))
            check(4, 1 <= n <= 3, f"Objectives has {n} bullets (must be 1 to 3)")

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

    # Gantt chart: shaded table or rendered gantt diagram.
    gantt_table = False
    for t in doc.tables:
        shaded = sum(1 for row in t.rows for cell in row.cells
                     for shd in cell._tc.iter(qn("w:shd"))
                     if shd.get(qn("w:fill")) in ("4472C4", "70AD47"))
        if len(t.columns) >= 4 and shaded >= 3:
            gantt_table = True
    gantt_specs = [sec["diagram"] for sec in content["sections"]
                   if (sec.get("diagram") or {}).get("type") == "gantt"]
    if defense_type in ("proposal", "mid"):
        check(4, gantt_table or gantt_specs,
              "no Gantt chart found (neither shaded table nor gantt diagram)")

    # The declared SDLC model has to be visible in the document and has to
    # match the shape of the schedule. A project that says "incremental" and
    # charts one pass of requirements, design, code, test is describing a
    # waterfall, and a TU examiner will say so.
    model = content.get("methodology_model")
    check(4, model in ("incremental", "iterative"),
          f"methodology_model must be declared as \"incremental\" or "
          f"\"iterative\" (got {model!r})")
    model_specs = [sec["diagram"] for sec in content["sections"]
                   if (sec.get("diagram") or {}).get("type") == "model"]
    check(4, bool(model_specs),
          "no software development model figure; the Methodology chapter must "
          "show the chosen model applied to this project")
    for spec in model_specs:
        check(4, spec.get("model") == model,
              f"model figure draws {spec.get('model')!r} but "
              f"methodology_model is {model!r}")
    check(4, "waterfall" not in all_doc_text,
          "the rendered document mentions the waterfall model")
    for spec in gantt_specs:
        check(4, bool(spec.get("increments")),
              f"the Gantt is a flat phase list, which is a waterfall "
              f"schedule; a {model} plan repeats the build and test "
              f"lifecycle inside each increment")
        for grp in spec.get("increments", []):
            names = " ".join(t.get("name", "").lower()
                             for t in grp.get("tasks", []))
            check(4, any(w in names for w in ("implement", "develop", "cod",
                                              "build", "integration")),
                  f"Gantt group {grp.get('name')!r} has no build activity")
            check(4, any(w in names for w in ("test", "verif", "valid",
                                              "review")),
                  f"Gantt group {grp.get('name')!r} has no test activity")

    # Every diagram/image section must have produced a real picture.
    n_expected_pics = sum(1 for sec in content["sections"]
                          if sec.get("diagram") or sec.get("image"))
    n_drawings = len(doc.element.body.findall(".//" + qn("w:drawing")))
    check(4, n_drawings >= n_expected_pics,
          f"document has {n_drawings} rendered image(s) but content declares "
          f"{n_expected_pics} diagram/image section(s)")

    # Placeholders are a last resort, forbidden while the engine works.
    try:
        import matplotlib  # noqa: F401
        engine = True
    except ImportError:
        engine = False
    if engine:
        for sec in content["sections"]:
            check(4, not sec.get("placeholder"),
                  f"placeholder used for {sec.get('placeholder')!r} although "
                  f"the diagram engine (matplotlib) is available, use a "
                  f"'diagram' spec instead")

    # Numbered references rendered.
    check(4, "[1]" in all_doc_text, "references not rendered with [n] numbering")

    # ---- APA 7 tables ----
    # Head: "Table N" bold on its own line, then the roman title, both flush
    # left. Body: horizontal rules only, no grid, no shading. The legacy
    # shaded Gantt table is a chart rather than a data table and is exempt.
    import re as _re
    n_tables = sum(1 for sec in content["sections"] if sec.get("table"))
    titles = [sec["table"]["caption"] for sec in content["sections"]
              if sec.get("table")]
    heads = [i for i, p in enumerate(doc_paras)
             if _re.fullmatch(r"Table \d+", p.text.strip())]
    check(4, len(heads) >= n_tables,
          f"found {len(heads)} APA table head(s) but the content declares "
          f"{n_tables} table(s); the head must be \"Table N\" on its own line")
    for k, i in enumerate(heads[:n_tables]):
        head_p = doc_paras[i]
        check(4, head_p.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT,
              f"APA table head {head_p.text!r} is not flush left")
        check(4, all(r.font.bold for r in head_p.runs if r.text.strip()),
              f"APA table head {head_p.text!r} must be bold")
        title_p = doc_paras[i + 1] if i + 1 < len(doc_paras) else None
        check(4, title_p is not None and title_p.text.strip() == titles[k],
              f"APA table title line missing under {head_p.text!r} "
              f"(expected {titles[k]!r})")
        if title_p is not None and title_p.text.strip() == titles[k]:
            check(4, not any(r.font.italic
                             for r in title_p.runs if r.text.strip()),
                  f"APA table title {titles[k]!r} must not be italic; no "
                  f"caption in this report is italic, tables included")
            check(4, title_p.paragraph_format.alignment
                  == WD_ALIGN_PARAGRAPH.LEFT,
                  f"APA table title {titles[k]!r} is not flush left")

    for ti, t in enumerate(doc.tables):
        shaded = any(shd.get(qn("w:fill")) in ("4472C4", "70AD47")
                     for row in t.rows for cell in row.cells
                     for shd in cell._tc.iter(qn("w:shd")))
        if shaded:
            continue                       # the legacy Gantt chart table
        borders = t._tbl.tblPr.find(qn("w:tblBorders"))
        check(4, borders is not None,
              f"table {ti} has no explicit borders; APA tables need the rules "
              f"set, not a grid style")
        if borders is None:
            continue
        for edge in ("insideV", "left", "right"):
            el = borders.find(qn("w:" + edge))
            val = el.get(qn("w:val")) if el is not None else None
            check(4, val == "none",
                  f"table {ti} has a {edge} rule ({val!r}); an APA table "
                  f"carries horizontal rules only")
        for edge in ("top", "bottom"):
            el = borders.find(qn("w:" + edge))
            val = el.get(qn("w:val")) if el is not None else None
            check(4, val == "single",
                  f"table {ti} is missing its {edge} rule")
        for cell in t.rows[0].cells:
            has_rule = any(
                b.find(qn("w:bottom")) is not None
                and b.find(qn("w:bottom")).get(qn("w:val")) == "single"
                for b in cell._tc.iter(qn("w:tcBorders")))
            check(4, has_rule,
                  f"table {ti} has no rule under the column headings")
        for row in t.rows:
            for cell in row.cells:
                for shd in cell._tc.iter(qn("w:shd")):
                    fill = shd.get(qn("w:fill"))
                    check(4, fill in (None, "auto", "FFFFFF"),
                          f"table {ti} has a shaded cell ({fill}); APA tables "
                          f"are unshaded")

    # ---------------- Pass 5: prose (the dash ban) ----------------
    heading_texts = {sec["heading"].strip() for sec in content["sections"]
                     if sec.get("heading")}
    for p, where in iter_all_paragraphs(doc):
        text = p.text
        if not text.strip():
            continue
        # headings, TOC entries (heading + tab + page number) and captions
        # may legitimately carry " - ", because the mandated TU section tree
        # contains "DFD Diagram Level - 0" verbatim. Narrative prose may not.
        head = text.split("\t", 1)[0].strip()
        is_prose = (head not in heading_texts
                    and text.strip() not in heading_texts
                    and not text.strip().startswith(("Figure ", "Table ")))
        for needle, reason in prose_rules.scan(text, prose=is_prose):
            check(5, False,
                  f"{where}: {reason} in "
                  f"\"{prose_rules.context(text, needle)}\"")

    # ---------------- Report ----------------
    ok_all = True
    for passno, title in [(1, "Page geometry (A4, margins 1.5/1/1/1)"),
                          (2, "Typography (Times New Roman, 16/14/12)"),
                          (3, "Spacing and alignment (1.5, justified, "
                              "centered chapters)"),
                          (4, "Structure, TOC, model, APA tables, stage rules"),
                          (5, "Prose (no em dash, en dash, -- or ellipsis)")]:
        errs = [m for p_no, m in failures if p_no == passno]
        if errs:
            ok_all = False
            print(f"FAIL  Pass {passno}: {title}")
            for e in errs[:20]:
                print(f"   . {e}")
            if len(errs) > 20:
                print(f"   . and {len(errs) - 20} more")
        else:
            print(f"PASS  Pass {passno}: {title}")
    print("\nRESULT:", "ALL 5 PASSES OK" if ok_all else "VERIFICATION FAILED")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: verify_docx.py output.docx content.json")
    main(sys.argv[1], sys.argv[2])
