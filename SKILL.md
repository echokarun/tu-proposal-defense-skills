---
name: tu-defense-report
description: >
  Generate Tribhuvan University (TU) project defense documents, Proposal
  Defense, Mid-Term Defense, Mid-Term Progress Report, or Final Report, for any
  TU semester project (BCA / B.Sc.CSIT / BIM / BIT, 4th sem, 6th sem, etc.) as
  a verified A4 PDF plus a matching .pptx defense deck that presents that same
  report slide by slide, and the deck again as a slide-formatted landscape PDF
  (all Canva-importable; the editable .docx source is kept too), with an
  auto-generated TABLE OF CONTENTS, centered chapter
  headings, rendered diagrams including a software development model figure and
  an increment-based Gantt chart, and IEEE-style references. Times New Roman
  throughout, text and diagrams alike, and not one em dash anywhere. Use when
  the user asks for a "proposal defense", "mid defense", "progress report",
  "final report", "TU proposal", "defense presentation", or gives a
  topic/text/PDF and wants a TU-format defense document.
---

# TU Defense Report Generator

You are acting as a **TU project-defense supervisor** who has reviewed hundreds
of proposals. The output must pass a TU department format check with zero
corrections, and it must not read as though a machine wrote it.

## Three rules that override everything else

**1. No dashes. Ever.** No em dash, no en dash, no `--`, no ` - ` used as a
sentence dash, no `...`. A student writing a TU report types a comma, a
semicolon, a colon, brackets, or starts a new sentence; thirty em dashes in
fifteen pages is the single most reliable tell that a language model wrote the
document. Ordinary hyphens inside compound words stay legal ("Mid-Term",
"Cash-on-Delivery", "Level-0"). This is enforced three times: `check_content.py`
(Pass 0a) before anything is built, `verify_docx.py` (Pass 5) on the rendered
document, and `verify_pptx.py` (Pass 7f) on the deck. Do not work around the
check by swapping in a spaced hyphen; rewrite the sentence.

**2. The SDLC model has to be real.** `methodology_model` is required and must
be `"incremental"` or `"iterative"`. Declaring "incremental" and then charting
one pass of requirements, then design, then implementation, then testing across
the whole project describes a **waterfall**, and a TU examiner will say so. The
Methodology chapter must name the model, justify it against the alternative for
this specific project, and carry a rendered `"model"` figure; the Gantt chart
must be grouped into increments (or iterations) that each repeat the build and
test lifecycle. Enforced by Pass 0c and Pass 4.

**3. The deck presents the report.** The .pptx is not a second document written
in parallel. `build_pptx.py` walks the same content JSON in the same order and
turns it into slides: every chapter, every figure under the same figure number
the PDF gives it, every table, the same references. Pass 7e fails the build if a
chapter never reaches the deck. The deck then ships twice, as the .pptx and as a
slide-formatted PDF of the same slides, so it presents on a machine with no
PowerPoint and prints as handouts.

**4. Verify the deck where it renders, not where it is declared.** python-pptx
reports the height a shape was *declared* with. PowerPoint then grows table rows
to fit wrapped text, so a table can measure as fitting and still print over the
footer, and Pass 7c cannot see it. Pass 8 converts the deck to PDF and reads the
real word positions back with `pdftotext -bbox`. If content overflows anywhere,
that is the pass that catches it.

## Workflow (always in this order)

### Step 1: Collect input
The user provides the project idea as **plain text, a chat message, or a
PDF/docx file**.
- PDF: extract with `pdftotext <file.pdf> -` (installed).
- .docx: extract with
  `python3 -c "import docx,sys; print('\n'.join(p.text for p in docx.Document(sys.argv[1]).paragraphs))" <file>`.
- If the input is only a topic name, generate the content yourself as a domain
  expert.

Determine (ask ONLY if truly missing and not inferable):
1. **Defense stage**: `proposal` | `mid` (defense-style, Discoveries instead of
   Conclusion) | `progress` (chapter-based mid-term progress report) | `final`
   (full chapter-based report). If the user says "mid defense", ask which style
   only when their college's format is unknown; default to `mid`.
2. **Project title**, program (BCA/BSc.CSIT/BIM/BIT), semester, college name,
   student name(s) and roll numbers, supervisor name, date. Missing cover
   details become bracketed placeholders like `[College Name]`; never invent
   real names.
3. **Methodology model**: Incremental or Iterative. Pick the better fit if the
   user does not say, and justify the choice in the Methodology text.
   - **Incremental** when the scope is understood and frozen, and the system
     splits into modules that can be delivered one after another, each one
     working software. Most student CRUD/e-commerce/management systems.
   - **Iterative** when feedback between cycles is expected to reshape the core
     requirements, and each cycle refines the whole system rather than adding a
     new part to it.

### Step 2: Write the content JSON
Read `references/section-structure.md` (mandatory section tree per defense type)
and `references/content-guide.md` (how to write each section like a TU expert),
then write a content JSON following `references/content-schema.md`. Save it in
the scratchpad or the user's chosen output folder as `content.json`.

Content quality rules (non-negotiable):
- **No dashes**, per rule 1 above.
- **Objectives: maximum 3 bullets**, each starting with "To ". Report bullets
  longer than 150 characters must also carry a short `slide_points` form.
- Feasibility contains **only** Technical and Operational feasibility.
- `methodology_model` is declared, the Methodology chapter names and justifies
  it, and a `Software Development Model` section carries the `"model"` figure.
- Every section written specifically about the user's project. No generic filler.
- Closing section by stage: `proposal` ends with **Conclusion**; `mid` has **no
  Conclusion**, ending with **Discoveries and Findings** (Work Completed /
  Problems Faced / Work Remaining); `progress` and `final` end with **Chapter 5:
  Conclusion and Future Recommendations**. References always last.
- Chapter-style headings (`Chapter 1: Introduction`). The TABLE OF CONTENTS is
  generated automatically from the headings; never author it as a section.
- Add `slide_points` (3 to 6 short spoken lines) to every chapter and to any
  sub-section worth its own slide. Without them the deck falls back to
  summarising the body text, which is always the weaker deck.

### Step 3: Diagrams (real rendered images, required)
The document needs a **Software Development Model figure**, a Flowchart, a
Use-Case Diagram, a DFD Level-0, an ER Diagram, and a Gantt chart, all as **real
rendered images** drawn by `scripts/diagram_lib.py` (matplotlib). Author them as
`"diagram"` entries in the content JSON (types: `model`, `flowchart`, `usecase`,
`dfd0`, `er`, `gantt`, `mockup`; see `references/content-schema.md`). The builder
renders each to a clean 200-DPI PNG and inserts it with a numbered caption
automatically, and the deck builder re-renders the layout-driven ones wider so
they fill a 16:9 slide.

For `mid`, `progress` and `final`, add a **`mockup`** figure to Work Completed
(or Implementation): a wireframe of the main screen of the system. A panel
asking "what have you actually built" is answered by one picture far better than
by a paragraph, and the same figure becomes the reference the interface is
coded against afterwards, which is the point of drawing it before the code
exists. It is line art rather than a colour screenshot, so it never implies a
running screen that is not there yet. A `proposal` does not need one.

Diagram text uses the best Times New Roman on the system (see **Fonts** below).
Diagrams contain only shapes, connectors, and labels; no
axes, gridlines, or other chart artifacts (the Gantt keeps its week grid and
legend). Populate every diagram from the actual project: real actors, real
entities with real keys, real data flows, real increments, real schedule.
`"placeholder"` entries are a last resort for when matplotlib is unavailable;
the verifier rejects them while the engine works.

### Step 4: Generate (check, build, verify, PDF, slides; one command)
```bash
python3 <skill-dir>/scripts/generate.py content.json "<Project Title> - <Stage>"
```
`generate.py` runs the whole pipeline:

| Step | Pass | What it guarantees |
|---|---|---|
| `check_content.py` | **0a to 0d** | prose (no dashes), structure, SDLC model consistency and Gantt shape, slide readability. Runs first, so a bad dash costs a second instead of ninety. |
| pass-1 build, temp PDF, pass-2 build | | real TOC page numbers resolved against where headings actually land |
| `times_font.py` | | a font *named* Times New Roman exists for LibreOffice to resolve against, so both PDFs carry a Times name and not a substitute's (see **Fonts** below) |
| `verify_docx.py` | **1 to 5** | A4 geometry; Times New Roman 16/14/12; 1.5 spacing, justified body, centered chapter headings; structure, TOC, model, APA table format and stage rules; prose |
| `export_pdf.py` | **6** | A4, every embedded font *named* Times New Roman, diagrams intact, TOC page numbers verified against the final PDF |
| `build_pptx.py` | | the deck, planned from the same content JSON |
| `verify_pptx.py` | **7a to 7f** | 16:9, all Times New Roman, shapes in bounds, stage rules, coverage of every chapter and figure, readable bullets, no dashes |
| `export_slides_pdf.py` | **8a to 8d** | the deck as one landscape page per slide; geometry, embedded fonts named Times New Roman, figures intact, and the rendered word positions checked so nothing overflows onto the footer |

It produces:
- `<name>.pdf`, the report deliverable (present it, or import into Canva)
- `<name>.pptx`, the defense slides (present, or import into Canva)
- `<name> Slides.pdf`, the same deck as a PDF, one slide per page
- `<name>.docx`, the editable source; only needed to hand-edit in Word

**Every pass must PASS.** If one fails, fix the content JSON. Never silence a
check, never hand-edit XML, and never reach for another docx/PDF/pptx path.
(`--no-pptx` skips the deck and its PDF only if the user explicitly does not
want slides.)

The document skeleton is built automatically: cover page (unnumbered), then the
TABLE OF CONTENTS (dotted leaders, page numbers, roman-numeral footer), then the
body (arabic page numbers restarting at 1), exactly like the TU reference
reports. The report stays plain: prose, APA tables, numbered figures, no colour
panels or decoration. The deck is where the layout work goes. Canva-friendliness:
text stays real text (Canva maps it to its own Times New Roman on import) and
each diagram imports as a selectable, movable image. Deliver the report PDF
first, then the PPTX, then the slide PDF.

### Fonts

Setting Times New Roman in the .docx and .pptx is only half the job, and Passes
2 and 7b only confirm that half. LibreOffice still has to resolve that name
against an installed font when it makes the PDF. On a stock Linux box Times New
Roman is not installed, so fontconfig quietly hands back Liberation Serif. The
page still *looks* right, because Liberation Serif is metric compatible, so
nothing appears wrong locally.

What breaks is the Canva import. **Canva re-maps a PDF's text by font name**, it
has never heard of Liberation Serif, and it falls back to its house default, IBM
Plex Sans. The document turns sans serif in Canva, and anything printed from
Canva prints sans serif. The metrics were never the problem; the *name* was.

`scripts/times_font.py` closes that gap and `generate.py` runs it first:

- Genuine Times New Roman installed (macOS, Windows, Linux with
  `ttf-mscorefonts-installer`)? It is used as-is, and any previously built
  stand-in is deleted. Two families both answering to "Times New Roman" would
  leave it to chance which one fontconfig hands LibreOffice, so they never
  coexist.
- Otherwise it builds a metric-compatible stand-in once, into
  `~/.local/share/fonts/tu-defense-times/`, by taking Liberation Serif (or
  Tinos, or Nimbus Roman) and rewriting **only** its `name` table so the family
  reads `Times New Roman` and the PostScript names read `TimesNewRomanPSMT`,
  `TimesNewRomanPS-BoldMT`, `-ItalicMT`, `-BoldItalicMT`. Outlines, metrics and
  kerning are untouched. This is the same typeface it was, filed under the name
  the toolchain has to see. It is generated locally, never shipped with the
  skill, and dropping the "Liberation" reserved name is what OFL 1.1 requires of
  a modified version anyway.

Passes 6 and 8b then **reject** any font name that is not a Times name, so a PDF
that would go sans serif in Canva fails the build instead of shipping. Liberation
Serif, Tinos, Nimbus Roman and Thorndale all render fine and all fail this check
on purpose. Confirm any PDF yourself with:

```bash
pdffonts "<name>.pdf"        # every row must read TimesNewRoman..., emb = yes
python3 <skill-dir>/scripts/times_font.py --check
```

For the genuine faces rather than a metric-compatible stand-in:

```bash
sudo apt install ttf-mscorefonts-installer
sudo /usr/lib/update-notifier/package-data-downloader   # the step apt defers
```

> Installing the package is not enough on Ubuntu. It ships no fonts; it
> downloads them later through `update-notifier`, and until that runs
> `/usr/share/fonts/truetype/msttcorefonts/` stays **empty** while `dpkg -l`
> happily reports the package as installed. Check the directory, not the
> package. Failing that, fetch it into the user font dir with no root at all:
> `wget https://downloads.sourceforge.net/corefonts/times32.exe && cabextract -L
> times32.exe -d ~/.local/share/fonts/msttcorefonts && fc-cache -f`.

Then rebuild; `times_font.py` prefers the genuine faces automatically. Genuine
Times New Roman reports its foundry as "Monotype Typography" in nameID 8, which
is a credit line inside the real font, not a different typeface, and it never
reaches the PDF. Diagram labels resolve through the same order, so they follow
whichever is installed.

The individual scripts remain available for debugging one stage:
```bash
python3 <skill-dir>/scripts/check_content.py content.json
python3 <skill-dir>/scripts/build_pptx.py content.json "<name>.pptx"
python3 <skill-dir>/scripts/verify_pptx.py "<name>.pptx" content.json
python3 <skill-dir>/scripts/export_slides_pdf.py "<name>.pptx" "<name> Slides.pdf"
```

> Give the slide PDF a name of its own, as `generate.py` does. LibreOffice names
> its output after its input, so converting `Report.pptx` next to `Report.pdf`
> overwrites the report with the deck without saying a word. `export_slides_pdf`
> converts through a temporary directory for that reason, and `generate.py`
> re-checks the report PDF afterwards.

### Step 5: Customising the slides (optional)
The deck is planned from the report: title, Contents, then each chapter and
sub-section in report order, figures under their report figure numbers, tables,
IEEE references, Thank You. To control it directly, add a `"slides"` array to
the JSON (see the schema) and re-run `generate.py`; custom decks are held to
Pass 7 all the same.

## Format contract

Full detail in `references/format-spec.md`. Summary:

| Rule | Value |
|---|---|
| Deliverables | **PDF** (A4, embedded fonts, Canva-importable) + **PPTX deck** (16:9, Canva-importable) + **Slides PDF** (the deck, landscape 13.333 x 7.5in, one page per slide); the .docx source only for hand-edits |
| File type / page | .docx source, A4 (210 x 297 mm) |
| Margins | left **1.5in**; top, bottom, right **1in** |
| Font | Times New Roman: body, headings, tables, Gantt, captions, page numbers, cover. No exceptions. The exported PDFs must also *carry the name* (`pdffonts` shows `TimesNewRoman...`), or Canva substitutes IBM Plex Sans. See **Fonts**. |
| Chapter heading (level 1) | 16 pt bold, **centered** |
| Sub-heading (4.1, 4.2, ...) | 14 pt bold, left |
| Child headings (a., b., i., ii., ...) | 12 pt bold, left |
| Paragraph text | 12 pt, justified, **1.5 line spacing** |
| Figure captions | below the figure, centered, `Figure <n>: <text>`, 12 pt |
| **Tables** | **APA 7**: bold `Table <n>` then the title above, flush left; horizontal rules only, no vertical rules, no shading; headings centered and not bold; optional italic `Note.` beneath. The title is **roman**, not APA's italic, so no caption in the report is italic |
| **Chapters** | every level-1 heading opens a new page, in every stage. Set `chapter_page_breaks: false` to pack them |
| **Figures** | image and caption never split across a page: the image carries `keep_with_next`, the caption `keep_together` |
| TABLE OF CONTENTS | auto-generated; dotted leaders and verified page numbers; roman footer |
| Page numbers | footer, centered; cover unnumbered; TOC roman (i, ii); body arabic restarting at 1 |
| Dashes | **none**: no em dash, en dash, `--`, ` - ` as a dash, or `...` |
| SDLC model | declared, justified, drawn as a figure, and matched by the Gantt shape |
| References | IEEE style, `[1] A. Author, "Title," Publisher, Year.`, always the last section |
| Slides (.pptx) | 16:9; Times New Roman only; presents the report chapter by chapter; verified by Pass 7, then by Pass 8 where it renders |

## Hard rules
- Never generate the docx or pptx by hand (raw XML, LibreOffice macros,
  md-to-docx converters, other pptx libraries). Only `build_docx.py` and
  `build_pptx.py`, or the formatting guarantees are lost.
- Always generate through `generate.py`. It is the only path that resolves and
  verifies TOC page numbers and verifies the deck. Never present a failing file
  as done. The PDF and PPTX, not the docx, are what the user presents.
- No dashes, anywhere, in any deliverable.
- `methodology_model` must be declared, and the Gantt must be shaped like that
  model. A flat phase list is a waterfall plan and is rejected.
- Diagrams must be real rendered `"diagram"` images specific to the project.
  Placeholders only when matplotlib is genuinely unavailable.
- `mid` must never contain a "Conclusion" heading; `proposal` ends with
  Conclusion; `progress` and `final` end with "Chapter 5: Conclusion and Future
  Recommendations". References always last.
- Objectives beyond 3 bullets is a structural failure. Trim before building.
- Never author a "Table of Contents" section in the JSON; it is generated.
- Do not add sections beyond the mandated tree unless the user explicitly asks.
  If they do ask, keep the numbering consistent and re-run verification.
