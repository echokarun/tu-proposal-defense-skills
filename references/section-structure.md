# Mandatory section tree per defense type

Heading text must match exactly (numbering included). Levels map to sizes:
L1 = 16 bold, L2 = 14 bold, L3/L4 = 12 bold.

## Proposal Defense

```
1. Introduction                                   (L1)
2. Problem Statement                              (L1)
3. Objectives                                     (L1)  → max 3 bullets, each "To …"
4. Methodology                                    (L1)  → states Iterative OR Incremental
   4.1 Requirement Identification                 (L2)
       a. Study of Existing System                (L3)
       b. Requirement Collection                  (L3)
   4.2 Feasibility Study                          (L2)  → ONLY these two children:
       a. Technical Feasibility                   (L3)
       b. Operational Feasibility                 (L3)
   4.3 High Level Design of the System            (L2)
       a. Flowchart                               (L3)  → figure
       b. Methodology of the System               (L3)
       c. Working Mechanism of Proposed System    (L3)
          1. Use-Case Diagram                     (L4)  → figure
          2. DFD Diagram Level-0                  (L4)  → figure
          3. ER Diagram                           (L4)  → figure
5. Gantt Chart                                    (L1)  → native shaded table
6. Expected Outcome                               (L1)
7. Conclusion                                     (L1)  ← proposal/final ONLY
8. References                                     (L1)
```

## Mid-Term Defense

Sections 1–6 identical to the proposal (Gantt chart additionally marks completed
work in green). Then **instead of Conclusion**:

```
7. Discoveries and Findings                       (L1)  ← replaces Conclusion
   7.1 Work Completed                             (L2)
   7.2 Problems Faced and Solutions               (L2)
   7.3 Work Remaining                             (L2)
8. References                                     (L1)
```

A mid-term defense document must contain **no "Conclusion" heading anywhere** —
the verifier fails the build if one appears.

## Final Defense

Same tree as the proposal (Conclusion included), with these adjustments:
- `6. Expected Outcome` becomes `6. Outcome and Results` describing what was
  actually built (screenshots may be added as figures).
- Gantt chart shows all phases completed (green).
- Conclusion reflects delivered work + future enhancements.

## Numbering rules
- L1 headings: `<n>. <Title>` — sequential integers, no gaps.
- L2: `<parent>.<n> <Title>` (e.g. `4.1`, `4.2`, `4.3`).
- L3: letters `a.`, `b.`, `c.` — L4: digits `1.`, `2.`, `3.`.
- If the user legitimately adds an extra L1 section, renumber everything after it
  and keep References last.
