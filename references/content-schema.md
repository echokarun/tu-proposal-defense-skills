# content.json schema

```jsonc
{
  "defense_type": "proposal",        // "proposal" | "mid" | "progress" | "final"  (required)
  "methodology_model": "incremental", // "incremental" | "iterative"  (REQUIRED)
  "toc": true,                        // optional; default true, auto-generated TABLE OF CONTENTS
  "chapter_page_breaks": true,        // optional; default TRUE for every stage. Each level-1
                                      //   heading opens a new page. Set false only to pack
                                      //   chapters onto shared pages.
  "cover": {                          // all strings; use "[Bracketed]" placeholders if unknown
    "university": "Tribhuvan University",
    "faculty": "Faculty of Humanities and Social Science",  // optional line under university
    "college": "VS International College",    // optional; otherwise read out of submitted_to
    "logo": "assets/tu_logo.png",             // optional, a logo the USER provides. Placed
                                              //   centered at the very top of the cover, 1.2in
                                              //   wide (height follows the image's aspect).
                                              //   Relative paths resolve against the content
                                              //   JSON's directory, so "assets/..." is the
                                              //   normal form. A path that does not exist is
                                              //   a hard build error, not a skipped logo.
                                              //   Omit the key entirely for no logo.
    "report_label": "A Project Proposal Report\nOn",  // optional, auto-set from defense_type
    "title": "Smart Attendance Management System",
    "subtitle": "A Web-Based Attendance Management System",  // optional italic line
    "short_title": "Smart Attendance",        // optional, used in the slide footer
    "fulfillment": "In Partial Fulfillment of the requirement for the Bachelor in Computer Application (BCA)",
    "submitted_to": "Department of Computer Application\n[College Name]\n[College Address]",
    "submitted_by": ["[Student Name] (Roll No: [xx])"],   // list, one per student
    "supervisor": "[Supervisor Name]",        // optional
    "date": "August 2026"                     // optional
  },
  "sections": [                       // rendered in order; follow section-structure.md exactly
    {
      "level": 1,                     // 1 -> 16pt bold CENTERED, 2 -> 14pt bold left, 3+ -> 12pt bold left
      "heading": "Chapter 1: Introduction",
      "body": ["Paragraph one...", "Paragraph two..."],  // each string is one paragraph
      "slide_points": ["Short spoken line.", "Another."] // 3 to 6 lines, max 150 chars each
    },
    {
      "level": 1,
      "heading": "Chapter 3: Objectives",
      "body": ["The main objectives of this project are as follows:"],
      "bullets": ["To ...", "To ...", "To ..."],   // max 3 when the heading is Objectives
      "slide_points": ["To ... (short form)", "To ...", "To ..."]
      // a report bullet over 150 chars MUST have a shorter slide_points form
    },
    {
      "level": 2,
      "heading": "4.1 Software Development Model",
      "body": ["..."],
      "diagram": { "type": "model", "model": "incremental", ... }   // REQUIRED section
    },
    {
      "level": 3,
      "heading": "a. Flowchart",
      "body": ["The figure below shows..."],
      "diagram": { "type": "flowchart", "caption": "Flowchart of the Proposed System", "nodes": [], "edges": [] }
      // "diagram" entries are rendered to clean 200-DPI PNGs (Times New Roman
      // labels) by diagram_lib.py and inserted with a numbered caption.
      // Alternatives: "image": {path, caption, width_in} for a pre-made file;
      // "placeholder": "..." ONLY when matplotlib is unavailable (the verifier
      // rejects placeholders while the engine works).
    },
    {
      "level": 2,
      "heading": "7.1 Work Completed",
      "body": ["..."],
      "table": {                              // optional; rendered in APA 7 style
        "caption": "Module Completion Status as of the Mid-Term Defense",
        //          ^ the APA table TITLE, in title case. It renders italic on
        //            its own line under a bold "Table N", both flush left.
        "header": ["Module", "Increment", "Status"],
        "rows": [["Authentication", "1", "Completed"], ["Reports", "3", "Planned"]],
        "note": "Increment numbers refer to the schedule in Chapter 5."
        //          ^ optional; renders as "Note." in italics plus this text
      }
    },
    {
      "level": 1,
      "heading": "Chapter 8: References",
      "references": [
        "I. Sommerville, Software Engineering, 10th ed. Harlow: Pearson, 2016.",
        "..."
      ]                                        // "[n]" numbering added automatically
    }
  ],
  "slides": [                         // OPTIONAL. build_pptx.py plans the deck from the
                                      // sections when this is absent, which is preferred.
    { "title": "Introduction", "bullets": ["...", "..."] },
    { "title": "Use-Case Diagram", "diagram": { "type": "usecase" } },
    { "title": "Screens", "image": "screenshot.png", "caption": "Figure 7: Home screen" },
    { "title": "Contents", "points": ["..."], "columns": 2 }
    // Custom decks are still held to Pass 7: stage rules, all Times New Roman,
    // coverage of every report chapter and figure, at most 6 bullets and 150
    // characters per bullet, a Thank You slide, and no dashes.
  ]
}
```

## Prose rules that apply to every string

No em dash, no en dash, no `--`, no ` - ` used as a sentence dash, no `...` and
no `…`. Ordinary hyphens inside compound words are fine. Number ranges use the word
"to" (for example "1 to 4"), never a dash of any kind. Headings and captions may
contain ` - ` because the mandated TU tree includes "DFD Diagram Level - 0"
verbatim; body prose may not. `check_content.py` reports the offending string
and the sentence around it.

## Diagram specs (`"diagram"` entries, rendered by `diagram_lib.py`)

All types take `"caption"` and optional `"width_in"` (default 5.77, the A4 text
column). The model and Gantt figures are re-rendered wider for slides
automatically.

```jsonc
// type: "model" -- the software development model, REQUIRED, must match
// the top-level "methodology_model"

// incremental: one column per increment, each column repeating the whole
// lifecycle and ending in working software that the next increment adds to
{ "type": "model", "model": "incremental",
  "caption": "Incremental Development Model as Applied to <Project>",
  "phases": ["Requirements", "Design", "Implementation", "Testing"],  // optional, this is the default
  "heading": "Every increment repeats the full lifecycle ...",        // optional caption line inside the figure
  "increments": [                       // 3 to 6
    { "name": "Increment 1: Accounts", "delivers": "Registration, login, roles" },
    { "name": "Increment 2: Catalog",  "delivers": "Browse, search, categories" },
    { "name": "Increment 3: Orders",   "delivers": "Cart and COD checkout" }
  ] }
  // "delivers" is mandatory per increment: an increment that delivers nothing
  // runnable is a waterfall phase wearing a different label.

// iterative: one cycle walked repeatedly, each pass refining the whole system
{ "type": "model", "model": "iterative",
  "caption": "Iterative Model as Applied to <Project>",
  "phases": ["Planning", "Requirements", "Design", "Implementation", "Testing", "Evaluation"],
  "iterations": 4,
  "outcome": "Every iteration produces a refined version of the whole system" }

// type: "gantt" -- grouped by increment (or iteration), NOT a flat phase list
{ "type": "gantt", "caption": "Gantt Chart of the Project Schedule",
  "unit": "Weeks", "periods": 16,        // periods is a count, or a list of labels
  "increments": [                        // 3 to 6 groups, start periods must differ
    { "name": "Increment 1: Accounts", "tasks": [
        { "name": "Requirements",   "start": 1, "end": 2, "done_until": 2 },
        { "name": "Design",         "start": 2, "end": 3, "done_until": 3 },
        { "name": "Implementation", "start": 3, "end": 5, "done_until": 4 },
        { "name": "Testing",        "start": 4, "end": 5 } ] },
    { "name": "Increment 2: Catalog",  "tasks": [ /* ... */ ] },
    { "name": "Increment 3: Orders",   "tasks": [ /* ... */ ] }
  ] }
  // start/end are 1-based inclusive periods. done_until (mid/final) renders the
  // completed span green; omit it entirely for a proposal, where nothing is done.
  // Each group MUST contain a build activity (implementation, development,
  // coding, integration) and a test activity (testing, verification, review).
  // A flat "tasks" list still renders, but check_content.py rejects it: one
  // pass of requirements, design, implementation, testing IS a waterfall plan.

// type: "flowchart" -- vertical flow; node types: start, end, process, decision, io
{ "type": "flowchart", "caption": "...",
  "nodes": [ {"id": "start", "type": "start", "label": "Start"},
             {"id": "valid", "type": "decision", "label": "Valid credentials?"} ],
  "edges": [ {"from": "start", "to": "valid"},
             {"from": "valid", "to": "next", "label": "Yes"},
             {"from": "valid", "to": "earlier", "label": "No", "side": "right"} ] }
             // "side": "right" (or any edge pointing to an earlier node) routes
             // an orthogonal loop-back on the right. Omitting "edges" chains
             // the nodes in listed order.

// type: "usecase" -- actors alternate left and right of the system boundary
{ "type": "usecase", "system": "System Name",
  "actors": ["Teacher", "Administrator", "Student"],
  "usecases": ["Login", "Mark Attendance"],
  "associations": [["Teacher", "Login"]] }

// type: "dfd0" -- context diagram: central process plus up to 4 external entities
{ "type": "dfd0", "process": "0\nSystem Name",
  "entities": [ {"name": "Teacher", "inputs": ["Attendance data"],
                 "outputs": ["Class attendance status"]} ] }
                 // the first input and output of each entity is drawn as a labeled arrow

// type: "er" -- Chen notation: entity rectangles, attribute ovals (key underlined),
//               relationship diamonds with cardinality
{ "type": "er",
  "entities": [ {"name": "Teacher", "key": "teacher_id",
                 "attributes": ["teacher_id", "name", "email"]} ],   // 6 attributes max each
  "relationships": [ {"from": "Teacher", "to": "Class", "label": "takes",
                      "cardinality": "1:N"} ] }   // between adjacent entities

// type: "mockup" -- wireframe of one screen, for Work Completed / Implementation
{ "type": "mockup", "caption": "Product Catalog Wireframe of the Storefront",
  "brand": "ShopNepal",                        // the name in the site header
  "url": "shopnepal.com.np/products",          // shown in the address bar
  "nav": ["Home", "Products", "Cart"],         // right aligned header links
  "search": "Search products",                 // omit for a screen with no search
  "sidebar": {"title": "Filters",              // omit for a full width screen
              "items": ["Category", "Price range", "In stock"]},
  "section": "All Products",                   // heading above the grid
  "columns": 3,                                // 2, 3 or 4
  "cards": [ {"title": "Product name",
              "lines": ["Rs. 1,200", "Add to Cart"]} ] }   // 2 lines max per card
```

A `mockup` is line art, not a screenshot: black and grey on white, so it
photocopies cleanly, and so it stays honest about being a design rather than
claiming a screen that is already running. Use it wherever the report has to
show what is being built. At a mid defense the panel wants evidence the
interface has been thought through, and one wireframe answers that faster than a
paragraph of description does. The same figure is what the code gets written
against afterwards, so draw the screen actually intended: 6 to 8 cards, at most
5 sidebar items, 4 nav links. Beyond that the card text crowds.

Keep diagrams modest: at most 8 flowchart nodes, 7 use cases, 4 DFD entities, 4
ER entities with 6 attributes each, 6 increments with 5 tasks each. Beyond that
the auto-layout crowds.

## Notes
- A section entry may combine `body` + `bullets` + `slide_points` +
  `diagram`/`image`/`placeholder` + `table`. Render order is body, bullets,
  table, then diagram or image.
- Figure and table numbers are assigned automatically in document order, and the
  deck reuses the same numbers so a slide caption reading "Figure 3" points at
  Figure 3 of the PDF.
- **Tables render in APA 7 form**: bold `Table N` then the italic title above,
  flush left; horizontal rules only, never a vertical one; no shading; column
  headings centered and not bold; stub column left aligned. Write `caption` in
  title case, because it is the APA table title. The deck reproduces the same
  table in the same form.
- Headings with no content are fine (a pure container like
  `4.5 High Level Design of the System`).
- A section that carries a figure and no `slide_points` contributes no text
  slide of its own; its one-line lead-in rides under the figure, which is what
  you want. Give it `slide_points` if it deserves a slide.
