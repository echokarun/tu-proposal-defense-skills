# content.json schema

```jsonc
{
  "defense_type": "proposal",        // "proposal" | "mid" | "progress" | "final"  (required)
  "toc": true,                        // optional; default true — auto-generated TABLE OF CONTENTS
  "cover": {                          // all strings; use "[Bracketed]" placeholders if unknown
    "university": "Tribhuvan University",
    "faculty": "Faculty of Humanities & Social Science",  // optional line under university
    "logo": "tu-logo.png",                    // optional — path to a logo the USER provides
    "report_label": "A Project Proposal Report\nOn",  // optional — auto-set from defense_type
    "title": "Smart Attendance Management System",
    "subtitle": "A Web-Based Attendance Management System",  // optional italic line
    "fulfillment": "In Partial Fulfillment of the requirement for the Bachelor in Computer Application (BCA)",
    "submitted_to": "Department of Computer Application\n[College Name]\n[College Address]",
    "submitted_by": ["[Student Name] (Roll No: [xx])"],   // list, one per student
    "supervisor": "[Supervisor Name]",        // optional
    "date": "August 2026"                     // optional
  },
  "sections": [                       // rendered in order — follow section-structure.md exactly
    {
      "level": 1,                     // 1 → 16pt bold, 2 → 14pt bold, 3+ → 12pt bold
      "heading": "1. Introduction",
      "body": ["Paragraph one…", "Paragraph two…"]   // each string = one paragraph
    },
    {
      "level": 1,
      "heading": "3. Objectives",
      "body": ["The main objectives of this project are as follows:"],
      "bullets": ["To …", "To …", "To …"]   // max 3 when heading is Objectives
    },
    {
      "level": 3,
      "heading": "a. Flowchart",
      "body": ["The figure below shows…"],
      "diagram": { "type": "flowchart", "caption": "Flowchart of the Proposed System", "nodes": [...], "edges": [...] }
      // "diagram" entries are rendered to clean 200-DPI PNGs (Times New Roman
      // labels) by diagram_lib.py and inserted with a numbered caption.
      // Alternatives: "image": {path, caption, width_in} for a pre-made file;
      // "placeholder": "…" ONLY when matplotlib is unavailable (verifier
      // rejects placeholders while the engine works).
    },
    {
      "level": 1,
      "heading": "5. Gantt Chart",
      "body": ["The following Gantt chart shows the project schedule:"],
      "diagram": {
        "type": "gantt",
        "caption": "Gantt Chart of the Project",
        "unit": "Weeks",                        // x-axis label
        "periods": 12,                           // number of periods (or a list of labels)
        "tasks": [
          { "name": "Requirement Analysis", "start": 1, "end": 2, "done_until": 2 },
          { "name": "System Design",        "start": 2, "end": 4, "done_until": 3 },
          { "name": "Implementation",       "start": 4, "end": 9 },
          { "name": "Testing",              "start": 8, "end": 11 },
          { "name": "Documentation",        "start": 1, "end": 12 }
        ]
        // start/end are 1-based inclusive periods. done_until (optional; mid/final)
        // renders the completed span green. Omit for proposal (all blue).
        // (A legacy "gantt": {…} entry without "type" renders a shaded Word
        // table instead — the image form above is preferred.)
      }
    },
    {
      "level": 2,
      "heading": "7.1 Work Completed",
      "body": ["…"],
      "table": {                              // optional generic table
        "caption": "Module completion status",
        "header": ["Module", "Status"],
        "rows": [["Authentication", "Completed"], ["Reports", "In progress"]]
      }
    },
    {
      "level": 1,
      "heading": "8. References",
      "references": [
        "I. Sommerville, Software Engineering, 10th ed. Pearson, 2016.",
        "…"
      ]                                        // "[n]" numbering added automatically
    }
  ],
  "slides": [                         // OPTIONAL — build_pptx.py auto-derives if omitted
    { "title": "Introduction", "bullets": ["…", "…"] },
    { "title": "Use-Case Diagram", "diagram": { "type": "usecase", … } },  // rendered PNG
    { "title": "Screens", "image": "screenshot.png" }
    // Custom decks are still verified by Pass 6 (verify_pptx.py): stage rules,
    // all-TNR, Thank-You slide, Objectives ≤ 3 bullets. Prefer "diagram" over
    // native tables — images import into Canva without shifting; the
    // auto-derived deck renders the Gantt as an image for the same reason.
  ]
}
```

## Diagram specs (`"diagram"` entries, rendered by `diagram_lib.py`)

All types take `"caption"` and optional `"width_in"` (default 5.7).

```jsonc
// type: "flowchart" — vertical flow; node types: start, end, process, decision, io
{ "type": "flowchart", "caption": "…",
  "nodes": [ {"id": "start", "type": "start", "label": "Start"},
             {"id": "valid", "type": "decision", "label": "Valid credentials?"}, … ],
  "edges": [ {"from": "start", "to": "valid"},
             {"from": "valid", "to": "next", "label": "Yes"},
             {"from": "valid", "to": "earlier", "label": "No", "side": "right"} ] }
             // "side": "right" (or any edge pointing to an earlier node) routes
             // an orthogonal loop-back on the right side. Omitting "edges"
             // chains the nodes in listed order.

// type: "usecase" — actors alternate left/right of the system boundary
{ "type": "usecase", "system": "System Name",
  "actors": ["Teacher", "Administrator", "Student"],
  "usecases": ["Login", "Mark Attendance", …],
  "associations": [["Teacher", "Login"], …] }

// type: "dfd0" — context diagram: central process + up to 4 external entities
{ "type": "dfd0", "process": "0\nSystem Name",
  "entities": [ {"name": "Teacher", "inputs": ["Attendance data"],
                 "outputs": ["Class attendance status"]}, … ] }
                 // first input/output of each entity is drawn as a labeled arrow

// type: "er" — Chen notation: entity rects, attribute ovals (key underlined),
//              relationship diamonds with cardinality
{ "type": "er",
  "entities": [ {"name": "Teacher", "key": "teacher_id",
                 "attributes": ["teacher_id", "name", "email"]}, … ],   // ≤6 attrs each
  "relationships": [ {"from": "Teacher", "to": "Class", "label": "takes",
                      "cardinality": "1:N"}, … ] }   // between adjacent entities

// type: "gantt" — see the section example above
```

Keep diagrams modest: ≤8 flowchart nodes, ≤7 use cases, ≤4 DFD entities,
≤4 ER entities with ≤6 attributes each — beyond that the auto-layout crowds.

Notes
- A section entry may combine `body` + `bullets` + `diagram`/`image`/`placeholder` +
  `table`/`gantt`; render order is body → bullets → table/gantt → diagram/image.
- Figure and table numbers are assigned automatically in document order.
- Headings with no content (pure containers like `4. Methodology` intro is
  recommended but `4.3 High Level Design of the System` may carry none) are fine.
