# Mandatory section tree per defense stage

Heading text must match exactly, numbering included. Levels map to sizes and
alignment: **L1 = 16 bold and centered**, L2 = 14 bold left, L3/L4 = 12 bold
left. Every document gets a cover page and an auto-generated TABLE OF CONTENTS
(dotted leaders, page numbers, roman footer, body pages restarting at arabic 1).
The TOC is built from these headings and is never authored by hand.

Four stages are supported: `proposal`, `mid` (defense-style), `progress`
(chapter-based mid-term progress report), `final` (full report).

## 1. Proposal Defense (`proposal`)

```
Chapter 1: Introduction                           (L1)
Chapter 2: Problem Statement                      (L1)
Chapter 3: Objectives                             (L1)  -> max 3 bullets, each "To ..."
Chapter 4: Methodology                            (L1)
   4.1 Software Development Model                 (L2)  -> "model" figure, REQUIRED
   4.2 Literature Review                          (L2)  <- optional but recommended
   4.3 Requirement Identification                 (L2)
       a. Study of Existing System                (L3)
       b. Requirement Collection                  (L3)
   4.4 Feasibility Study                          (L2)  -> ONLY these two children:
       a. Technical Feasibility                   (L3)
       b. Operational Feasibility                 (L3)
   4.5 High Level Design of the System            (L2)
       a. Flowchart                               (L3)  -> figure
       b. Methodology of the System               (L3)
       c. Working Mechanism of Proposed System    (L3)
          i. Use-Case Diagram                     (L4)  -> figure
          ii. DFD Diagram Level - 0               (L4)  -> figure
          iii. ER Diagram                         (L4)  -> figure
Chapter 5: Gantt Chart                            (L1)  -> "gantt" figure, increment grouped
Chapter 6: Expected Outcome                       (L1)
Chapter 7: Conclusion                             (L1)  <- required
Chapter 8: References                             (L1)
```
(If Literature Review is omitted, renumber 4.2 onward accordingly. Software
Development Model stays at 4.1: it is the first thing the Methodology chapter
has to establish.)

## 2. Mid-Term Defense (`mid`), defense-style

Chapters 1 to 6 identical to the proposal, except that the Gantt additionally
marks completed work in green via `done_until`. Then **instead of Conclusion**:

```
Chapter 7: Discoveries and Findings               (L1)  <- replaces Conclusion
   7.1 Work Completed                             (L2)
   7.2 Problems Faced and Solutions               (L2)
   7.3 Work Remaining                             (L2)
Chapter 8: References                             (L1)
```

A `mid` document must contain **no "Conclusion" heading anywhere**; the verifier
fails the build if one appears. If the college expects a chapter-based progress
report instead, use `progress` below, which does have a Conclusion chapter,
matching the TU reference reports.

## 3. Mid-Term Progress Report (`progress`) and 4. Final Report (`final`)

Both use the full TU chapter-based report structure. `progress` describes work
to date (statuses like "Pending" in test tables, a remaining-work plan in
Chapter 5); `final` describes the delivered system.

```
Chapter 1: Introduction                           (L1)
   1.1 Introduction                               (L2)
   1.2 Problem Statement                          (L2)
   1.3 Objectives                                 (L2)  -> max 3 bullets
   1.4 Scope and Limitation                       (L2)
   1.5 Report Organization                        (L2)
Chapter 2: Background Study and Literature Review (L1)
   2.1 Background Study                           (L2)
   2.2 Literature Review                          (L2)
Chapter 3: System Analysis and Design             (L1)
   3.1 System Analysis                            (L2)
       3.1.1 Software Development Model           (L3)  -> "model" figure, REQUIRED
       3.1.2 Requirement Analysis                 (L3)  -> use-case figure
       3.1.3 Feasibility Analysis                 (L3)  -> technical + operational only
       3.1.4 Data Modeling (ER-Diagram)           (L3)  -> ER figure
       3.1.5 Process Modeling (DFD)               (L3)  -> DFD figure
   3.2 System Design                              (L2)
       3.2.1 Architectural Design                 (L3)  -> flowchart/architecture figure
       3.2.2 Database Schema Design               (L3)  -> table
       3.2.3 Interface Design                     (L3)
Chapter 4: Implementation and Testing             (L1)
   4.1 Implementation                             (L2)
       4.1.1 Tools Used                           (L3)  -> table
       4.1.2 Implementation Details of Modules    (L3)
   4.2 Testing                                    (L2)
       4.2.1 Test Cases for Unit Testing          (L3)  -> table
       4.2.2 Test Cases for System Testing        (L3)  -> table
Chapter 5: Conclusion and Future Recommendations  (L1)
   5.1 Lesson Learnt / Outcome                    (L2)
   5.2 Conclusion                                 (L2)
   5.3 Future Recommendations                     (L2)
References                                        (L1)
```

A Gantt chart is required for `proposal` and `mid`. It is optional for
`progress` and `final`, but if one is included it must still be increment
shaped.

## Numbering rules
- L1 chapters: `Chapter <n>: <Title>`, sequential integers, no gaps.
  `References` stands alone without a chapter number in progress and final.
- L2: `<chapter>.<n> <Title>`. L3: `<chapter>.<n>.<m> <Title>`, or the letters
  `a.`, `b.` in proposal and mid style. L4: roman `i.`, `ii.`, `iii.`.
- If a legitimate extra section is added, renumber everything after it and keep
  References last.
