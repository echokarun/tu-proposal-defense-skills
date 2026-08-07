# TU Defense Document — Format Specification (authoritative)

Every rule here is enforced programmatically by `scripts/build_docx.py` and checked
by `scripts/verify_docx.py`. This file is the single source of truth.

## Page setup
- Paper: **A4** — 210 mm × 297 mm, portrait.
- Margins: **top = 1″, bottom = 1″, right = 1″, left = 1.5″** (extra left margin
  for binding, standard for all TU report submissions).

## Typography
- **Font: Times New Roman for every character in the file** — body text, all
  heading levels, cover page, tables, the Gantt chart, figure/table captions,
  bullet lists, references, and footer page numbers. This includes the
  `w:eastAsia` and `w:cs` font slots so no renderer substitutes another face.
- Sizes (hierarchy):

| Element | Size | Weight |
|---|---|---|
| Cover: university / college lines | 14 pt | bold |
| Cover: project title | 16 pt | bold |
| Cover: other lines (submitted by/to, date) | 12 pt | normal (labels bold) |
| Level-1 heading — `1. Introduction`, `4. Methodology` | **16 pt** | bold |
| Level-2 heading — `4.1 Requirement Identification` | **14 pt** | bold |
| Level-3+ heading — `a. Flowchart`, `1. Use-Case Diagram` | **12 pt** | bold |
| Paragraph / bullets / references / table text / captions | **12 pt** | normal |

> Note on the size hierarchy: TU's convention is main 16 → sub 14 → sub-sub 12
> (monotonically decreasing). A sub-heading may never render larger than its
> parent or smaller than its children.

## Paragraphs
- **Line spacing 1.5** for all body paragraphs, bullets, and references.
- Body alignment: **justified**. Headings: left. Captions & cover: centered.
- Headings get 12 pt space before (6 pt for level ≥ 2) to breathe; body
  paragraphs 6 pt space after. No first-line indent (TU block style).

## Document skeleton & pagination (three Word sections)
1. **Cover page** — no footer, no page number.
2. **TABLE OF CONTENTS** — footer page numbers in lowercase roman (i, ii, …).
3. **Body** — footer page numbers in arabic, **restarting at 1**.
This matches the TU reference reports exactly.

## Structure elements
- **Cover page**: centered block, in this order (per the TU reference) —
  optional college/TU logo (provided by the user; never fabricate one),
  "Tribhuvan University" (14 bold), faculty line (12), report label
  ("A Project Proposal Report / On", "A Mid-Term Progress Report / On", …,
  14 bold), project title (16 bold), optional italic subtitle,
  **Submitted To:** block (department / college / address), italic
  partial-fulfillment line, **Submitted By:** names (+ roll no.), optional
  supervisor, date.
- **TABLE OF CONTENTS**: auto-generated from the section headings — centered
  bold 16 title, one line per heading, indented 0.35" per level, dotted tab
  leader to a right-aligned page number at the text edge. Page numbers are the
  displayed **body** numbers (arabic, restart at 1) and are resolved by
  generate.py's two-pass build, then verified against the final PDF.
- **Figures**: image (or bordered placeholder frame) centered; caption **below**,
  centered, format `Figure <n>: <caption>`.
- **Tables**: caption **above**, centered, format `Table <n>: <caption>`;
  grid borders; header row bold; every cell Times New Roman 12 pt.
- **Gantt chart**: rendered as a Word table — first column = activity names,
  remaining columns = time periods (weeks/months); planned duration cells shaded
  blue (`4472C4`), completed cells (mid/final defense) shaded green (`70AD47`).
  A caption above (`Table n: Gantt Chart …`) and a legend line below. All text
  Times New Roman.
- **References**: numbered `[1] …` entries, 12 pt, 1.5 spacing (IEEE style).
- **Page numbers**: footer, centered, Times New Roman 12 pt, per the skeleton
  above (cover none / TOC roman / body arabic from 1).

## Diagrams (rendered images)
- Flowchart, Use-Case, DFD Level-0, ER, and Gantt are rendered by
  `scripts/diagram_lib.py` to 200-DPI PNGs: white background, black 1.3 pt
  outlines, and **no chart artifacts** — no axes, ticks, gridlines, or borders
  beyond the diagram's own shapes (the Gantt keeps only its week grid + legend).
- Diagram label font: genuine Times New Roman when installed; otherwise
  fontconfig's Times New Roman mapping (Liberation Serif — metrically and
  visually identical in print). Installing `ttf-mscorefonts-installer` upgrades
  all diagrams to genuine TNR automatically.
- Gantt colors: planned `#4472C4` (blue), completed `#70AD47` (green).

## PDF deliverable
- Exported from the verified .docx by `scripts/export_pdf.py` (LibreOffice,
  `EmbedStandardFonts=true`), then verified: A4 (595.3 × 841.9 pt), Times-family
  fonts only and embedded, diagram images intact.
- Canva-ready: text imports as editable text (mapped to Canva's Times New
  Roman); each diagram imports as a discrete selectable image.

## PPTX deck (Pass 6, enforced by `scripts/verify_pptx.py`)
- Built only by `scripts/build_pptx.py` from the **same content JSON** as the
  report — `generate.py` runs both, so slides and report cannot disagree.
- 16:9 (13.333″ × 7.5″); **Times New Roman with an explicit size on every
  run** — titles, bullets, tables, title-slide lines.
- Title slide: university, college, stage label ("Project Proposal Defense",
  "Mid-Term Defense", …), project title, presenters, supervisor, date.
- Diagrams (flowchart, use-case, DFD, ER **and the Gantt**) appear as the same
  rendered PNG figures as the report — images import into Canva as movable
  objects, whereas native pptx tables can shift on import.
- References slide keeps IEEE `[n]` numbering (no bullet glyphs).
- Stage rules mirror the report: `mid` deck has Work Completed / Work
  Remaining and **no Conclusion slide**; every other stage has a Conclusion
  slide. Objectives slide ≤ 3 bullets. Closing Thank-You slide required.
- Every shape must sit fully inside the slide bounds (off-slide shapes break
  on Canva import).
