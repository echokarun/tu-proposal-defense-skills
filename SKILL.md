---
name: tu-defense-report
description: >
  Generate Tribhuvan University (TU) project defense documents — Proposal Defense,
  Mid-Term Defense, or Final Defense — for any TU semester project (BCA / B.Sc.CSIT /
  BIM / BIT, 4th sem, 6th sem, etc.) as a strictly formatted A4 .docx, plus an
  optional matching .pptx presentation. Use when the user asks for a "proposal
  defense", "mid defense", "TU proposal", "project proposal report", "defense
  presentation", or gives a topic/text/PDF and wants a TU-format defense document.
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
1. **Defense type**: `proposal` | `mid` | `final` — controls the closing section (see rules).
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
- Feasibility Study contains **only** Technical and Operational feasibility.
- Methodology names and justifies Iterative or Incremental for THIS project.
- Every section written specifically about the user's project — no generic filler.
- `proposal`/`final` → ends with **Conclusion** then References.
  `mid` → **NO Conclusion**; instead **Discoveries and Findings** (with Work
  Completed / Problems Faced / Work Remaining) then References.

### Step 3 — Diagrams (best effort, never blocking)
The document needs: Flowchart, Use-Case Diagram, DFD Level-0, ER Diagram.
- If `dot` (graphviz) or `mmdc` (mermaid-cli) is installed, generate real PNG
  diagrams for the project and reference them in the JSON as `"image"` entries.
- Otherwise use `"placeholder"` entries — the builder renders a properly captioned,
  bordered figure frame the student pastes their diagram into. This is normal and
  accepted at TU defenses; do not fail or stall over missing diagram tools.
- The **Gantt chart is always generated natively** by the builder as a shaded Word
  table from the `"gantt"` entry — never a placeholder, never an image.

### Step 4 — Build the .docx
```bash
python3 <skill-dir>/scripts/build_docx.py content.json "<Project Title> - <Defense Type> Defense.docx"
```
The builder enforces every format rule itself (A4, margins, Times New Roman
everywhere including tables/Gantt/captions/page numbers, sizes 16/14/12, 1.5 line
spacing, justified body). Never hand-edit XML or use another docx path.

### Step 5 — VERIFY (mandatory, 4 passes)
```bash
python3 <skill-dir>/scripts/verify_docx.py "<output>.docx" content.json
```
Runs 4 independent verification passes — Pass 1 page geometry, Pass 2 typography,
Pass 3 spacing/alignment, Pass 4 structure & defense-type rules. **All 4 must print
PASS.** If any pass fails, fix the content JSON or report the builder bug — never
ship an unverified file, and never silence a check.

### Step 6 — Presentation (when asked, or offer it)
```bash
python3 <skill-dir>/scripts/build_pptx.py content.json "<Project Title> - Defense Slides.pptx"
```
Auto-derives TU-appropriate slides (title → intro → problem → objectives →
methodology → design → Gantt → outcome → conclusion/discoveries → references →
thank-you) with Times New Roman throughout. To customize slides, add a `"slides"`
array to the JSON (see schema).

## Format contract (what the builder + verifier enforce)
Full detail in `references/format-spec.md`. Summary:

| Rule | Value |
|---|---|
| File type / page | .docx, A4 (210 × 297 mm) |
| Margins | left **1.5″**; top, bottom, right **1″** |
| Font | Times New Roman — body, headings, tables, Gantt, captions, page numbers, cover. No exceptions. |
| Main heading (1., 2., …) | 16 pt bold |
| Sub-heading (4.1, 4.2, …) | 14 pt bold |
| Child headings (a., b., 1., 2., …) | 12 pt bold |
| Paragraph text | 12 pt, justified, **1.5 line spacing** |
| Captions | Figures below the figure, Tables above the table, centered, 12 pt |
| Page numbers | footer, centered, cover page excluded |

## Hard rules
- Never generate the docx by hand (raw XML, LibreOffice macros, md-to-docx
  converters) — only `build_docx.py`, or formatting guarantees are lost.
- Never skip `verify_docx.py`. Never present a failing file as done.
- Mid defense must never contain a "Conclusion" heading; proposal/final must.
- Objectives >3 bullets is a structural failure — trim before building.
- Do not add sections beyond the mandated tree unless the user explicitly asks;
  if they do ask, keep numbering consistent and re-run verification.
