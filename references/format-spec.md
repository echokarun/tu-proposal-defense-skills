# TU Defense Document: Format Specification (authoritative)

Every rule here is enforced programmatically by `scripts/build_docx.py` and
`scripts/build_pptx.py`, and checked by `scripts/check_content.py` (Pass 0),
`scripts/verify_docx.py` (Passes 1 to 5), `scripts/export_pdf.py` (Pass 6) and
`scripts/verify_pptx.py` (Pass 7). This file is the single source of truth.

## Prose

- **No dashes anywhere.** No em dash (U+2014), en dash (U+2013), figure dash,
  horizontal bar, typographic hyphen, minus sign, ellipsis character, ASCII
  `--`, ASCII `...`, or a spaced ASCII hyphen used as a sentence dash. The
  ordinary hyphen inside a compound word ("Mid-Term", "Level-0") is legal.
  Headings and captions may carry ` - `, because the mandated TU section tree
  contains "DFD Diagram Level - 0" verbatim; body prose may not.
- Nothing is auto-corrected. A machine substitution turns an em dash into a
  comma splice about as often as it produces a clean sentence, so the check
  fails with the offending sentence and the author rewrites it.
- `scripts/prose_rules.py` holds the list and is shared by all three verifiers.

## Page setup
- Paper: **A4**, 210 mm x 297 mm, portrait.
- Margins: **top 1in, bottom 1in, right 1in, left 1.5in** (the extra left margin
  is for binding, standard for all TU report submissions).

## Typography
- **Times New Roman for every character in the file**: body text, all heading
  levels, cover page, tables, the Gantt chart, figure and table captions, bullet
  lists, references, and footer page numbers. This includes the `w:eastAsia` and
  `w:cs` font slots so that no renderer substitutes another face.
- Naming the font in the file is necessary but not sufficient. LibreOffice has to
  resolve that name against an *installed* font when it exports the PDF, and if
  none exists fontconfig substitutes Liberation Serif, which is metrically
  identical but exports under its own name. Canva maps imported PDF text by font
  name and falls back to IBM Plex Sans for names it does not know, so the export
  turns sans serif. `scripts/times_font.py` guarantees an installed family named
  Times New Roman before either conversion runs; Passes 6 and 8b reject any PDF
  whose fonts are named anything else.
- Sizes and alignment:

| Element | Size | Weight | Alignment |
|---|---|---|---|
| Cover: university / college lines | 14 pt | bold | centered |
| Cover: project title | 16 pt | bold | centered |
| Cover: other lines (submitted by/to, date) | 12 pt | normal (labels bold) | centered |
| Level-1 heading, `Chapter 1: Introduction` | **16 pt** | bold | **centered** |
| Level-2 heading, `4.3 Requirement Identification` | **14 pt** | bold | left |
| Level-3+ heading, `a. Flowchart`, `i. Use-Case Diagram` | **12 pt** | bold | left |
| Paragraph / bullets / references / table text / captions | **12 pt** | normal | justified (captions centered) |

> Chapter headings are centered because that is the TU reference layout, and
> because it is what makes the page read as a report rather than as a run of
> notes. Everything below chapter level stays flush left so the hierarchy is
> still legible at a glance. The size hierarchy is monotonically decreasing
> (16, 14, 12): a sub-heading may never render larger than its parent.

## Paragraphs
- **Line spacing 1.5** for all body paragraphs, bullets, and references.
- Body alignment justified. Chapter headings centered, sub-headings left,
  captions and cover centered.
- Level-1 headings get 12 pt space before and 10 pt after; level 2 and below get
  6 pt each side. Body paragraphs get 6 pt after. No first-line indent (TU block
  style).
- `chapter_page_breaks` starts each chapter on a fresh page. Default: on for
  `progress` and `final`, off for `proposal` and `mid`, whose chapters are short
  enough that forcing breaks would hand in a stack of half-empty pages.

## Document skeleton and pagination (three Word sections)
1. **Cover page**: no footer, no page number.
2. **TABLE OF CONTENTS**: footer page numbers in lowercase roman (i, ii, ...).
   It runs to a second page in chapter-based reports, which the TOC verifier
   accounts for.
3. **Body**: footer page numbers in arabic, **restarting at 1**.

## Structure elements
- **Cover page**: centered block, in this order, per the TU reference: optional
  college or TU logo (provided by the user, never fabricated), "Tribhuvan
  University" (14 bold), faculty line (12), report label ("A Project Proposal
  Report / On", "A Mid-Term Progress Report / On", 14 bold), project title (16
  bold), optional italic subtitle, **Submitted To:** block (department, college,
  address), italic partial-fulfillment line, **Submitted By:** names with roll
  numbers, optional supervisor, date.
- **TABLE OF CONTENTS**: auto-generated from the section headings. Centered bold
  16 title, one line per heading, indented 0.35in per level, dotted tab leader
  to a right-aligned page number at the text edge. The numbers are the displayed
  **body** numbers (arabic, restarting at 1), resolved by generate.py's two-pass
  build and then verified against the final PDF.
- **Figures**: image centered, caption **below**, centered,
  `Figure <n>: <text>`. Figures stay in the TU form rather than the APA one,
  because the TU reference reports put the figure caption underneath.
- **Tables: APA 7 style.** This is the one place the document departs from
  the plain TU grid, because APA is what the department asks for on tables:
  - Head above the table, flush left, on two lines: `Table <n>` in **bold**,
    then the title in **roman** title case. Not the old centered
    `Table 1: ...` single line.
  - The roman title is a deliberate deviation from APA 7, which italicises it.
    **No caption anywhere in the report is italic**, tables included, so table
    heads match the figure captions and the whole document reads one way.
    Pass 4 fails an italic table title.
  - **Horizontal rules only**: one above the column headings, one below them,
    one under the last body row. **No vertical rules anywhere**, no full grid,
    no shading, no zebra banding.
  - Column headings are **centered and not bold**; the rule beneath them does
    the separating that a bold row would otherwise do.
  - The stub (first) column is left aligned; every other column is centered.
  - The table itself is flush left, so it lines up with its own head.
  - An optional `"note"` renders underneath as `Note.` in italics followed by
    the note text, flush left.
  - The head and title carry `keep_with_next`, so Word can never strand
    "Table 1" at the foot of a page with its table overleaf.
  - Every cell is Times New Roman 12 pt, single spaced.
  - The legacy shaded-table Gantt keeps its grid and coloured bars, because
    the shading is the chart. It takes the APA head but is exempt from the
    border and shading checks.
- **References**: numbered `[1] ...` entries, 12 pt, 1.5 spacing, IEEE style.
- **Page numbers**: footer, centered, Times New Roman 12 pt, per the skeleton
  above.

## Software development model (enforced)
- `methodology_model` is required at the top level: `"incremental"` or
  `"iterative"`.
- The Methodology chapter must name that model and must not describe the project
  as following the other one. The word "waterfall" is rejected outright.
- A `"model"` diagram must exist and must draw the declared model.
- An incremental model figure needs 3 to 6 increments, and each one must state
  what working software it `delivers`.
- The Gantt chart must be grouped (`"increments"`), 3 to 6 groups, each group
  containing at least one build activity (implementation, development, coding,
  integration) and one test activity (testing, verification, validation,
  review), with start periods that differ between groups. A flat phase list is a
  waterfall schedule and is rejected regardless of what the prose claims.

## Diagrams (rendered images)
- Model, Flowchart, Use-Case, DFD Level-0, ER and Gantt are rendered by
  `scripts/diagram_lib.py` to 200-DPI PNGs: white background, black 1.3 pt
  outlines, and **no chart artifacts**, meaning no axes, ticks, gridlines or
  borders beyond the diagram's own shapes. The Gantt keeps its period grid and
  legend.
- Figures are laid out at their **printed size**, so the label point sizes in
  the code are the point sizes on the page rather than something that shrinks to
  nothing after scaling.
- `render(spec, path, target="slide")` re-lays the model and Gantt figures wider
  for the deck, because a figure shaped for a portrait text column wastes half
  of a 16:9 slide. The shape-driven diagrams have a natural aspect and render
  the same either way.
- Diagram label font: genuine Times New Roman when installed, otherwise the
  metric-compatible family `scripts/times_font.py` provisions under that name.
  Labels are rasterised into the PNG, so unlike the PDF text layer they carry no
  font name into Canva and are safe either way. Installing
  `ttf-mscorefonts-installer` upgrades every diagram to genuine TNR
  automatically.
- Gantt colors: planned `#4472C4` (blue), completed `#70AD47` (green), with
  darker variants for the increment span bar.

## PDF deliverable
- Exported from the verified .docx by `scripts/export_pdf.py` (LibreOffice,
  `EmbedStandardFonts=true`), then verified: A4 (595.3 x 841.9 pt), every font
  embedded **and named `TimesNewRoman...`**, diagram images intact, and every TOC
  page number agreeing with where its heading actually lands.
- Canva-ready: text imports as editable text and maps to Canva's own Times New
  Roman, which is what the font-name check exists to guarantee; each diagram
  imports as a discrete selectable image.

## PPTX deck (Pass 7, enforced by `scripts/verify_pptx.py`)
- Built only by `scripts/build_pptx.py`, from the **same content JSON** as the
  report. `generate.py` runs both, so the slides and the report cannot disagree.
- **The deck presents the report.** It walks the sections in order: title,
  Contents, then each chapter and each sub-section that carries real prose, each
  figure under the figure number the report gives it, each table, the IEEE
  references, and a Thank You slide. Pass 7e fails the build if a chapter never
  reaches the deck.
- 16:9 (13.333in x 7.5in). **Times New Roman with an explicit size on every
  run**: titles, bullets, tables, footers, title-slide lines.
- Slide layout: title at 26 pt navy, an accent rule beneath it, the content
  area, and a footer carrying the project short title and the slide number.
- Title slide: university, college, stage label ("Project Proposal Defense",
  "Mid-Term Defense", ...), project title, subtitle, presenters, supervisor,
  date, between two accent rules.
- **Readability**: at most 6 bullets per slide and at most 150 characters per
  bullet, with body size chosen from 18/17/16/15/14 pt to fit. Overflow moves to
  a "(continued)" slide. Nothing is ever cut mid-thought; a clause too long to
  show whole is dropped rather than truncated, and no ellipsis is ever added.
  Contents and References lists are read rather than spoken, so they are exempt
  from the bullet limits and paginate instead.
- Figures appear as the same rendered PNGs as the report, re-rendered wide,
  centered in the content area with the report's figure caption below. Tables
  appear as real pptx tables in the **same APA form as the report**: the bold
  `Table N` head and roman title flush left, horizontal rules only, no fill
  and no banding (PowerPoint's default table style is replaced with "No Style,
  No Grid" so the theme stops contributing borders).
- Stage rules mirror the report: a `mid` deck has Work Completed, Problems
  Faced, Work Remaining and **no Conclusion slide**; every other stage has a
  Conclusion slide. The Objectives slide keeps to 3 bullets.
- Every shape must sit fully inside the slide bounds, because an off-slide shape
  shifts or clips on Canva import.
