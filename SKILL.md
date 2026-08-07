---
name: tu-defense-report
description: >
  Generate Tribhuvan University (TU) project defense documents — Proposal Defense,
  Mid-Term Defense, Mid-Term Progress Report, or Final Report — for any TU semester
  project (BCA / B.Sc.CSIT / BIM / BIT, 4th sem, 6th sem, etc.) as a verified A4
  PDF plus a matching .pptx defense deck derived from the same content (both
  Canva-importable; the editable .docx source is also kept), with an
  auto-generated TABLE OF CONTENTS, rendered diagrams, and IEEE-style
  references — Times New Roman throughout, text and diagrams alike. Use when the
  user asks for a "proposal defense", "mid defense", "progress report", "final
  report", "TU proposal", "defense presentation", or gives a topic/text/PDF and
  wants a TU-format defense document.
---

# TU Defense Report Generator

You are acting as a **TU project-defense supervisor** who has reviewed hundreds of
proposals. The output must pass a TU department format check with zero corrections.

## Workflow (always in this order)

### Step 1 — Collect input
The user provides the project idea as **plain text, a chat message, or a PDF/docx file**.
- PDF → extract with `pdftotext <file.pdf> -` (installed).
- .docx → extract with `python3 -c "import docx,sys; print('\n'.join(p.text for p in docx.Document(sys.argv[1]).paragraphs))" <file>`.
- If the input is only a topic name, generate the content yourself as a domain expert.

Determine (ask ONLY if truly missing and not inferable):
1. **Defense stage**: `proposal` | `mid` (defense-style, Discoveries instead of
   Conclusion) | `progress` (chapter-based mid-term progress report, TU
   reference style) | `final` (full chapter-based report). If the user says
   "mid defense" ask which style only when their college's format is unknown;
   default to `mid`.
2. **Project title**, program (BCA/BSc.CSIT/BIM/BIT), semester, college name,
   student name(s) + roll numbers, supervisor name, date. Missing cover details →
   use bracketed placeholders like `[College Name]`, never invent real names.
3. **Methodology model**: Iterative **or** Incremental (pick the better fit for the
   project if the user doesn't say; justify the choice in the Methodology text).

### Step 2 — Write the content JSON
Read `references/section-structure.md` (mandatory section tree per defense type) and
`references/content-guide.md` (how to write each section like a TU expert), then
write a content JSON following `references/content-schema.md`. Save it in the
scratchpad or the user's chosen output folder as `content.json`.

Content quality rules (non-negotiable):
- **Objectives: maximum 3 bullet points**, each starting with "To …".
- Feasibility contains **only** Technical and Operational feasibility.
- Methodology names and justifies Iterative or Incremental for THIS project.
- Every section written specifically about the user's project — no generic filler.
- Closing section by stage: `proposal` → **Conclusion**; `mid` → **NO
  Conclusion**, instead **Discoveries and Findings** (Work Completed / Problems
  Faced / Work Remaining); `progress`/`final` → **Chapter 5: Conclusion and
  Future Recommendations** (Lesson Learnt / Outcome → Conclusion → Future
  Recommendations). References always last.
- Chapter-style headings (`Chapter 1: Introduction`) per the TU reference
  reports; the TABLE OF CONTENTS is generated automatically from the headings —
  never author it as a section.

### Step 3 — Diagrams (real rendered images, required)
The document needs: Flowchart, Use-Case Diagram, DFD Level-0, ER Diagram, and a
Gantt chart — all as **real rendered images**, drawn by `scripts/diagram_lib.py`
(matplotlib). Author them as `"diagram"` entries in the content JSON (types:
`flowchart`, `usecase`, `dfd0`, `er`, `gantt` — see `references/content-schema.md`);
the builder renders each to a clean 200-DPI PNG and inserts it with a numbered
caption automatically. Diagram text uses the best Times New Roman on the system
(genuine TTF if installed, else fontconfig's Times New Roman mapping — Liberation
Serif, metrically identical). Diagrams contain only shapes, connectors, and
labels — no axes, gridlines, or other chart artifacts (the Gantt keeps only its
week grid and legend). Populate every diagram from the actual project: real
actors, real entities/attributes/keys, real data flows, real schedule.
`"placeholder"` entries are a last resort for when matplotlib is unavailable —
the verifier rejects them while the engine works.

### Step 4 — Generate (build + verify + PDF + slides, one command)
```bash
python3 <skill-dir>/scripts/generate.py content.json "<Project Title> - <Stage>"
```
`generate.py` runs the whole pipeline: pass-1 build → temporary PDF → resolve
real TOC page numbers → pass-2 build → `verify_docx.py` (4 passes: geometry,
typography, spacing, structure/TOC/stage rules) → `export_pdf.py` (Pass 5:
A4, embedded Times-family fonts, diagrams intact, **TOC page numbers verified
against where every heading actually lands**) → `build_pptx.py` (defense deck
derived from the SAME content JSON, so report and slides can never disagree) →
`verify_pptx.py` (Pass 6: 16:9, all-Times-New-Roman, shapes inside slide
bounds, stage rules, Canva-importable). It produces:
- `<name>.pdf` — the report deliverable (present it / import into Canva)
- `<name>.pptx` — the defense slides (present / import into Canva)
- `<name>.docx` — editable source; only needed if the user wants to hand-edit
  in Word — otherwise it can be ignored

**All 6 passes must PASS**; if any fails, fix the content JSON — never ship an
unverified file, never silence a check, and never hand-edit XML or use another
docx/PDF/pptx path. (`--no-pptx` skips the deck only if the user explicitly
doesn't want slides.)

The document skeleton is built automatically: cover page (unnumbered) →
TABLE OF CONTENTS (dotted leaders, page numbers, roman-numeral footer) →
body (arabic page numbers restarting at 1), exactly like the TU reference
reports. Canva-friendliness: text stays real text (Canva maps it to its own
Times New Roman on import), each diagram imports as a selectable, movable
image, and the Gantt slide reuses the same rendered chart image as the report
(a native table could shift on Canva import). Deliver PDF and PPTX, PDF first.

The individual scripts (`build_docx.py`, `verify_docx.py`, `export_pdf.py`,
`build_pptx.py`, `verify_pptx.py`) remain available for debugging a single
stage of the pipeline.

### Step 5 — Customizing the slides (optional)
The deck is auto-derived (title with stage label + supervisor → intro →
problem → objectives → methodology → feasibility → design diagrams → Gantt →
outcome → conclusion/discoveries → references (IEEE `[n]`) → thank-you). To
customize, add a `"slides"` array to the JSON (see schema) and re-run
`generate.py` — customized decks are verified by Pass 6 all the same. To
rebuild only the deck:
```bash
python3 <skill-dir>/scripts/build_pptx.py content.json "<name>.pptx"
python3 <skill-dir>/scripts/verify_pptx.py "<name>.pptx" content.json
```

## Format contract (what the builder + verifier enforce)
Full detail in `references/format-spec.md`. Summary:

| Rule | Value |
|---|---|
| Deliverables | **PDF** (A4, embedded fonts, Canva-importable) + **PPTX deck** (16:9, Canva-importable) — the .docx source only for hand-edits |
| File type / page | .docx source, A4 (210 × 297 mm) |
| Margins | left **1.5″**; top, bottom, right **1″** |
| Font | Times New Roman — body, headings, tables, Gantt, captions, page numbers, cover. No exceptions. |
| Main heading (1., 2., …) | 16 pt bold |
| Sub-heading (4.1, 4.2, …) | 14 pt bold |
| Child headings (a., b., 1., 2., …) | 12 pt bold |
| Paragraph text | 12 pt, justified, **1.5 line spacing** |
| Captions | Figures below the figure, Tables above the table, centered, 12 pt |
| TABLE OF CONTENTS | auto-generated; dotted leaders + verified page numbers; roman footer |
| Page numbers | footer, centered; cover unnumbered; TOC roman (i, ii); body arabic restarting at 1 |
| References | IEEE style — `[1] A. Author, "Title," Publisher, Year.` — always the last section |
| Slides (.pptx) | 16:9; Times New Roman only; diagrams (incl. Gantt) as rendered images; verified by Pass 6 |

## Hard rules
- Never generate the docx or pptx by hand (raw XML, LibreOffice macros,
  md-to-docx converters, other pptx libraries) — only `build_docx.py` /
  `build_pptx.py`, or formatting guarantees are lost.
- Always generate through `generate.py` — it is the only path that resolves and
  verifies TOC page numbers and verifies the deck. Never present a failing file
  as done. The PDF and PPTX (not the docx) are what the user presents.
- Diagrams must be real rendered `"diagram"` images specific to the project —
  placeholders only when matplotlib is genuinely unavailable.
- `mid` must never contain a "Conclusion" heading; `proposal` ends with
  Conclusion; `progress`/`final` end with "Chapter 5: Conclusion and Future
  Recommendations". References always last.
- Objectives >3 bullets is a structural failure — trim before building.
- Never author a "Table of Contents" section in the JSON — it is generated.
- Do not add sections beyond the mandated tree unless the user explicitly asks;
  if they do ask, keep numbering consistent and re-run verification.
