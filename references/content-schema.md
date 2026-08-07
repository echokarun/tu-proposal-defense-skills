# content.json schema

```jsonc
{
  "defense_type": "proposal",        // "proposal" | "mid" | "final"  (required)
  "cover": {                          // all strings; use "[Bracketed]" placeholders if unknown
    "university": "TRIBHUVAN UNIVERSITY",
    "college": "[College Name]",
    "address": "[College Address]",           // optional
    "report_label": "A Proposal Defense Report on",  // optional — auto-set from defense_type if omitted
    "title": "Smart Attendance Management System",
    "fulfillment": "In partial fulfillment of the requirements for the degree of Bachelor of Computer Application (BCA), 6th Semester",
    "submitted_by": ["[Student Name] (Roll No: [xx])"],   // list, one per student
    "submitted_to": "Department of Computer Application\n[College Name]",
    "supervisor": "[Supervisor Name]",        // optional
    "date": "August 2026"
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
      "image": { "path": "flowchart.png", "caption": "Flowchart of the Proposed System", "width_in": 5.5 }
      // OR, when no diagram file exists:
      // "placeholder": "Flowchart of the Proposed System"   → bordered frame + numbered caption
    },
    {
      "level": 1,
      "heading": "5. Gantt Chart",
      "body": ["The following Gantt chart shows the project schedule:"],
      "gantt": {
        "caption": "Gantt Chart of the Project",
        "unit": "Weeks",                       // column header prefix
        "periods": 12,                          // number of period columns (or a list of labels)
        "tasks": [
          { "name": "Requirement Analysis", "start": 1, "end": 2, "done_until": 2 },
          { "name": "System Design",        "start": 2, "end": 4, "done_until": 3 },
          { "name": "Implementation",       "start": 4, "end": 9 },
          { "name": "Testing",              "start": 8, "end": 11 },
          { "name": "Documentation",        "start": 1, "end": 12 }
        ]
        // start/end are 1-based inclusive periods. done_until (optional; mid/final)
        // shades cells ≤ that period green. Omit for proposal (all blue).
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
    { "title": "Introduction", "bullets": ["…", "…"], "image": "flowchart.png" }
  ]
}
```

Notes
- A section entry may combine `body` + `bullets` + `image`/`placeholder` +
  `table`/`gantt`; render order is body → bullets → table/gantt → image.
- Figure and table numbers are assigned automatically in document order.
- Headings with no content (pure containers like `4. Methodology` intro is
  recommended but `4.3 High Level Design of the System` may carry none) are fine.
