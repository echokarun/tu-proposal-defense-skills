# How to write each section (TU supervisor standard)

Write in formal academic English, third person ("the proposed system", never "I"
or "we" except in Work Completed). Two to four paragraphs per major section,
each paragraph three to six sentences. Everything must be specific to the user's
project: a reader should be able to tell which project this is from any single
section.

## Before anything else: how the prose must read

**No dashes.** No em dash, no en dash, no `--`, no ` - ` standing in for one, no
`...`. This is checked before the build and again on the rendered document and
deck. When you reach for a dash, one of these is what you actually wanted:

| Instead of a dash | Write |
|---|---|
| appositive: `X, a deliberate denormalization, ...` | a pair of commas |
| a full second clause: `X. This is ...` | a full stop, or a semicolon |
| a list gloss: `seven entities (User, Product, Order)` | brackets |
| a definition: `The gap identified, namely the absence of ...` | "namely", "that is" |
| a range: `Increments 1 to 4`, `pp. 45 to 52` | the word "to" |

Other constructions that mark text as machine-written, and are worth avoiding
even though they are not blocked: "it is worth noting", "delve into", "in
today's fast-paced", "not just X but Y", "a testament to", "taken together,
these", "leverage the power of", "robust and scalable", "ever-evolving".
`check_content.py` lists any it finds as a note.

## 1. Introduction
What the project is, the domain context in Nepal where relevant, what the system
will do at a high level, and who its users are. End by orienting the reader to
what the document covers. Do NOT list the objectives here.

## 2. Problem Statement
The current pain: what is manual, slow, error-prone or unavailable today, its
concrete consequences, and why existing alternatives fall short. One tight
narrative; this section justifies the project's existence. No solutions here.

## 3. Objectives
**Maximum 3 bullets.** Each starts with "To " and a measurable verb phrase ("To
develop...", "To implement...", "To provide..."). Objectives must be achievable
within the semester and collectively cover the system's core promise. One short
lead-in sentence ("The main objectives of this project are as follows:") before
the bullets is standard. If a bullet runs past 150 characters, add a shorter
`slide_points` version; the deck cannot show a paragraph as a bullet.

## 4. Methodology

### 4.1 Software Development Model (the section examiners actually probe)

Name the model, **Incremental or Iterative**, justify it against the one you did
not choose, walk it as applied to this project, and show the rendered `"model"`
figure.

The failure this skill exists to prevent: writing "the project follows the
Incremental Development Model" and then describing (and charting) requirements
for the whole system, then design for the whole system, then implementation,
then testing. That sequence is the **waterfall model**. Naming a different model
above it does not change what it is, and an examiner who reads the Gantt chart
will see it immediately.

**Incremental, done properly.** The system is cut into 3 to 6 increments. Each
increment runs its own full lifecycle (requirements, design, implementation,
testing) and ends in **working software**, a subset a user could actually
operate. Increment 2 adds to what Increment 1 delivered. Write:
- what each increment delivers, in user-visible terms ("a customer can register
  and log in", not "the auth layer is coded");
- why the increments are in that order, which is almost always dependency
  ("a cart has to belong to a user, so accounts come first");
- that requirements for an increment are fixed before it begins, which is
  exactly what distinguishes it from the iterative model.

Choose Incremental when the scope is understood and frozen and the system splits
cleanly into modules delivered one after another. That is most student
management, e-commerce, and booking systems.

**Iterative, done properly.** One lifecycle is walked repeatedly, and each pass
produces a refined version of **the whole system**, not a new part of it. The
review at the end of a cycle is allowed to change what the next cycle builds.
Write:
- how many cycles and roughly how long each is;
- what the first cycle's usable core is;
- what feedback is expected to reshape, and from whom, because that expectation
  is the entire justification for choosing Iterative over Incremental.

Choose Iterative when feedback between cycles is genuinely expected to change
core requirements.

Whichever you choose, the **Gantt chart must have the same shape as the
prose**: groups of increments or iterations, each carrying its own build and
test activities, with staggered start periods. `check_content.py` rejects a flat
phase list.

- **4.2 Literature Review** (optional but recommended) - cite each reference
  where it actually shaped a decision: the model choice, the schema design, the
  stack selection, the analysis of similar systems.
- **4.3.a Study of Existing System** - how the task is done today (manual
  registers, spreadsheets, an existing app) and its specific weaknesses.
- **4.3.b Requirement Collection** - techniques a student team can really use:
  observation, interviews with stakeholders, questionnaires, studying similar
  systems. Then list the key functional and non-functional requirements gathered.
- **4.4 Feasibility Study** - ONLY two children:
  - **a. Technical Feasibility** - the stack (name real technologies), team
    skills, tooling availability; conclude technically feasible.
  - **b. Operational Feasibility** - will the intended users actually use it;
    ease of use, fit with the current workflow; conclude operationally feasible.
  - Never add economic, schedule, legal or financial feasibility. The verifier
    rejects them.
- **4.5.a Flowchart** - one sentence introducing the figure, then the figure.
- **4.5.b Methodology of the System** - how the system processes data end to end
  (inputs, processing, storage, outputs) in prose.
- **4.5.c Working Mechanism** - one intro sentence, then the three figures
  (Use-Case, DFD Level-0, ER), each with a one-sentence lead-in naming what the
  diagram shows for this project.

## 5. Gantt Chart
One lead-in sentence, then the chart. Rows are grouped by increment or
iteration, and each group carries its own short lifecycle. Realistic overlapping
period ranges summing to the semester timeline. For a mid defense, mark the
completed spans with `done_until`; the rest stay planned. For a proposal, omit
`done_until` entirely.

Say in the prose which increment the project is currently inside, and make sure
that claim matches the green in the chart and the statuses in any module table.

## 6. Expected Outcome
What will exist when the project completes: the working system and its headline
capabilities, mapped one to one against the objectives. For a final defense,
describe the actual results instead.

## 7a. Conclusion (proposal and final only)
Summarise the problem, the proposed solution, and the expected significance in
one confident closing section. No new information.

## 7b. Discoveries and Findings (mid defense only)
- **7.1 Work Completed** - concretely what is done (modules, screens, DB schema,
  percentage estimates), tied to the green spans in the Gantt chart and to the
  increment numbering. A module status table belongs here.
- **7.2 Problems Faced and Solutions** - real obstacles, technical or
  organisational, and how each was resolved or worked around.
- **7.3 Work Remaining** - what is left, in what order, and the plan to finish on
  schedule. Refer to the remaining increments by number.

## 8. References
**IEEE citation style** (TU standard), numbered `[1] ...`: books, papers,
official docs of the technologies named in Technical Feasibility, and the
similar systems studied. Four to eight entries. Never cite anything the document
does not actually rely on. Write each entry in proper IEEE form; the builder adds
the `[n]` prefix, so do not include it in the JSON strings:

- Book: `I. Sommerville, Software Engineering, 10th ed. Harlow: Pearson, 2016.`
- Paper: `A. Sharma and B. Thapa, "Digital attendance systems in Nepalese
  schools," Journal of Institute of Science and Technology, vol. 25, no. 2,
  pp. 45 to 52, 2020.`
- Web or docs: `Django Software Foundation, "Django documentation," 2026.
  [Online]. Available: https://docs.djangoproject.com. [Accessed: Aug. 2026].`

## Writing tables (APA 7)

Tables are rendered in APA form, so write them to suit it:

- `caption` is the **table title**, in title case and stated as a noun phrase:
  "Module Completion Status as of the Mid-Term Defense", not "This table shows
  the module completion status". It renders italic under a bold "Table N".
- Keep the **stub column** (the first one) to short labels; it is the only
  left-aligned column and it is what the reader scans.
- Every other column is centered, so put short values there: counts, statuses,
  increment numbers, data types. A column of long sentences belongs in the
  prose, not in a table.
- Column headings are not bold in APA, and the builder will not make them bold.
  Do not try to fake emphasis with capitals.
- Add a `note` when the table needs a key, an abbreviation expanded, or a
  source. It renders as "Note." in italics followed by your text. Leave it out
  when the table speaks for itself.
- Do not draw your own separators or add a "S.N." column of row numbers; APA
  tables carry neither.

## Writing the slide points

Every chapter, and every sub-section worth its own slide, should carry
`slide_points`: 3 to 6 lines, each **at most 150 characters**, each a complete
thought a presenter can say out loud. They are not the body text shortened; they
are what you would say while the panel reads the report.

A good point states a fact and its consequence: "Product prices change, so
Order_Item stores a unit_price snapshot taken at purchase." A bad one is the
opening clause of a paragraph. Without `slide_points` the deck summarises the
body automatically, keeping only whole sentences that fit and dropping the rest,
which is always weaker than points you wrote on purpose.

---

# Chapter-report stages (`progress` and `final`): additional sections

These stages use the full TU chapter structure (see section-structure.md).
Guidance for the sections not covered above:

- **1.4 Scope and Limitation** - what the delivered system covers (a concrete
  feature list) and, honestly, what it does not. Name explicit exclusions (for
  example biometrics, payments) and known constraints.
- **1.5 Report Organization** - one paragraph walking Chapter 1 to References.
- **2.1 Background Study** - the domain context and the existing workflow the
  system replaces (this absorbs the proposal's Study of Existing System).
- **3.1.1 Software Development Model** - as above; in these stages it opens the
  System Analysis chapter, and it should describe what actually happened, not
  only what was planned.
- **3.x Analysis and Design** - reuse the proposal's diagrams: use-case under
  Requirement Analysis, ER under Data Modeling, DFD under Process Modeling,
  flowchart or architecture under Architectural Design. Add a database schema
  table and an Interface Design description of the actual screens.
- **4.1.1 Tools Used** - a two-column table (tool, purpose), real tools only.
- **4.1.2 Implementation Details** - module by module, what exists and how it
  works. In `progress`, state completion honestly (percentages, pilot status).
- **4.2 Testing** - test-case tables (ID, case, expected, result). In
  `progress`, unfinished cases are marked "Pending". Never fabricate passes.
- **5.1 Lesson Learnt / Outcome** - outcomes against the Chapter 1 objectives
  plus genuine lessons. In `progress`, this carries the discoveries and
  problems-faced material.
- **5.2 Conclusion** - delivered value (`final`) or an on-schedule assessment
  (`progress`).
- **5.3 Future Recommendations** - `final`: enhancements beyond scope;
  `progress`: the ordered plan for the remaining work.
