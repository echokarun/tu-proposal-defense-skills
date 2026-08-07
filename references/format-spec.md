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

## Structure elements
- **Cover page**: centered block — TRIBHUVAN UNIVERSITY, college name, report
  label ("A Proposal Defense Report on" / "A Mid-Term Defense Report on" /
  "A Final Defense Report on"), project title, partial-fulfillment line with
  program + semester, Submitted By (names + roll no.), Submitted To
  (supervisor/department), date. Page break after. No page number on the cover.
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
- **Page numbers**: footer, centered, Times New Roman 12 pt, suppressed on cover.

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
  Roman); each diagram imports as a discrete selectable image. The .pptx deck
  likewise imports into Canva as editable slides.
