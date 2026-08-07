# How to write each section (TU supervisor standard)

Write in formal academic English, third person ("the proposed system", never "I"/
"we" except in Work Completed). 2–4 paragraphs per major section, each paragraph
3–6 sentences. Everything must be specific to the user's project — a reader must
be able to tell which project this is from any single section.

## 1. Introduction
What the project is, the domain context in Nepal where relevant, what the system
will do at a high level, and who its users are. End by orienting the reader to
what the document covers. Do NOT list objectives here.

## 2. Problem Statement
The current pain: what is manual/slow/error-prone/unavailable today, its concrete
consequences, and why existing alternatives fall short. One tight narrative —
this section justifies the project's existence. No solutions here.

## 3. Objectives
**Maximum 3 bullets.** Each starts with "To " + a measurable verb phrase
("To develop…", "To implement…", "To provide…"). Objectives must be achievable
within the semester and collectively cover the system's core promise. One short
lead-in sentence ("The main objectives of this project are as follows:") before
the bullets is standard.

## 4. Methodology
Open by naming the chosen SDLC model — **Iterative or Incremental** — and justify
it for THIS project (evolving requirements → iterative; feature-by-feature
delivery → incremental). Briefly walk its phases as applied to the project.

- **4.1.a Study of Existing System** — how the task is done today (manual
  registers, spreadsheets, an existing app) and its specific weaknesses.
- **4.1.b Requirement Collection** — techniques actually usable by a student
  team: observation, interviews with stakeholders, questionnaires, studying
  similar systems; then list a few key functional requirements gathered.
- **4.2 Feasibility Study** — ONLY:
  - **a. Technical Feasibility** — the stack (name real technologies), team
    skills, tooling availability; conclude technically feasible.
  - **b. Operational Feasibility** — will the intended users actually use it;
    ease of use, fit with current workflow; conclude operationally feasible.
- **4.3.a Flowchart** — one sentence introducing the figure, then the figure.
- **4.3.b Methodology of the System** — how the system processes data end to end
  (inputs → processing → storage → outputs) in prose.
- **4.3.c Working Mechanism** — one intro sentence, then the three figures
  (Use-Case, DFD Level-0, ER), each with a one-sentence lead-in naming what the
  diagram shows for this project.

## 5. Gantt Chart
One lead-in sentence, then the chart. Typical activity rows: Requirement
Analysis, System Design, Implementation/Coding, Testing, Documentation — with
realistic overlapping week ranges summing to the semester timeline. For mid
defense mark completed spans; the remaining spans stay planned.

## 6. Expected Outcome
What will exist when the project completes: the working system + its headline
capabilities, mapped 1-to-1 against the objectives. For final defense, describe
actual results instead.

## 7a. Conclusion (proposal / final only)
Summarize the problem, the proposed solution, and the expected significance in
one confident closing section. No new information.

## 7b. Discoveries and Findings (mid defense only)
- **7.1 Work Completed** — concretely what is done (modules, screens, DB schema,
  % estimates), tied to the Gantt chart's green cells.
- **7.2 Problems Faced and Solutions** — real obstacles (technical or
  organizational) and how each was resolved or worked around.
- **7.3 Work Remaining** — what's left, in what order, and the plan to finish
  on schedule.

## 8. References
IEEE-numbered `[1] …` entries: books, papers, official docs of the technologies
named in Technical Feasibility, and studied similar systems. 4–8 entries.
Never cite anything the document doesn't actually rely on.
