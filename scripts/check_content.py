#!/usr/bin/env python3
"""Lint a content JSON before anything is built (Pass 0).

Usage: python3 check_content.py content.json

Catching a banned dash or a waterfall-shaped schedule here costs one second.
Catching it after a two pass docx build, a LibreOffice PDF export, and a deck
build costs a minute and a half, so generate.py runs this first and refuses
to build if it fails.

Pass 0a  Prose        no em dash, en dash, double hyphen, or ellipsis
                      anywhere in the authored content (see prose_rules.py)
Pass 0b  Structure    required top level keys; Objectives at most 3 bullets;
                      feasibility limited to technical and operational;
                      References last; stage specific closing section
Pass 0c  SDLC model   methodology_model declared and consistent: the
                      Methodology text names it, a rendered model figure
                      exists, no waterfall vocabulary, and the Gantt is
                      organised as increments that each repeat the build and
                      test lifecycle rather than one single pass
Pass 0d  Slides       every level 1 chapter is covered by the deck and no
                      slide point is too long to read from the back of a room
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prose_rules

MAX_POINT_CHARS = 150
MAX_POINTS_PER_SLIDE = 6
MIN_INCREMENTS = 3
MAX_INCREMENTS = 6

BUILD_WORDS = ("implement", "develop", "coding", "code", "build",
               "construct", "integration")
TEST_WORDS = ("test", "verif", "valid", "review", "qa", "debug")

WATERFALL_WORDS = ("waterfall", "v-model", "v model", "big bang", "big-bang")

failures = []
notes = []


def fail(tag, msg):
    failures.append((tag, msg))


def sections_of(content):
    return content.get("sections", [])


def heading_of(sec):
    return (sec.get("heading") or "").strip()


def find_sections(content, needle):
    return [s for s in sections_of(content)
            if needle in heading_of(s).lower()]


def text_of(sec):
    return " ".join(sec.get("body", []) + sec.get("bullets", []))


# ------------------------------------------------------------ Pass 0a: prose

def check_prose(content):
    for path, text, prose in prose_rules.iter_content_strings(content):
        for needle, reason in prose_rules.scan(text, prose=prose):
            fail("0a", f"{path}: {reason} in "
                       f"\"{prose_rules.context(text, needle)}\"")
    seen = set()
    for _, text, _ in prose_rules.iter_content_strings(content):
        for phrase in prose_rules.find_slop(text):
            if phrase not in seen:
                seen.add(phrase)
                notes.append(f"stock phrasing worth rewriting: \"{phrase}\"")


# -------------------------------------------------------- Pass 0b: structure

def check_structure(content):
    for key in ("defense_type", "cover", "sections", "methodology_model"):
        if key not in content:
            fail("0b", f"missing required top level key: {key!r}")
    stage = content.get("defense_type")
    if stage not in ("proposal", "mid", "progress", "final"):
        fail("0b", f"defense_type must be proposal, mid, progress or final "
                   f"(got {stage!r})")
        return
    headings = [heading_of(s) for s in sections_of(content) if heading_of(s)]
    if not headings:
        fail("0b", "content has no headings")
        return
    joined = " | ".join(headings).lower()

    for sec in find_sections(content, "objectives"):
        n = len(sec.get("bullets", []))
        if not 1 <= n <= 3:
            fail("0b", f"Objectives has {n} bullets (TU allows at most 3)")
        for b in sec.get("bullets", []):
            if not b.strip().lower().startswith("to "):
                fail("0b", f"objective does not start with \"To \": {b[:60]!r}")

    for banned in ("economic feasibility", "schedule feasibility",
                   "legal feasibility", "financial feasibility"):
        if banned in joined:
            fail("0b", f"feasibility must be technical and operational only, "
                       f"found {banned!r}")

    if "references" not in headings[-1].lower():
        fail("0b", f"References must be the last section (last is "
                   f"{headings[-1]!r})")
    if not any(s.get("references") for s in sections_of(content)):
        fail("0b", "no reference entries found")

    has_conclusion = "conclusion" in joined
    if stage == "mid":
        if has_conclusion:
            fail("0b", "a mid defense must not contain a Conclusion section; "
                       "it ends with Discoveries and Findings")
        if "discoveries" not in joined:
            fail("0b", "a mid defense must contain Discoveries and Findings")
    elif not has_conclusion:
        fail("0b", f"a {stage} report must contain a Conclusion section")

    if content.get("toc", True) and "table of contents" in joined:
        fail("0b", "do not author a Table of Contents section; it is generated")


# ------------------------------------------------------- Pass 0c: SDLC model

def gantt_spec(content):
    for sec in sections_of(content):
        d = sec.get("diagram") or {}
        if d.get("type") == "gantt":
            return d
    return None


def model_spec(content):
    for sec in sections_of(content):
        d = sec.get("diagram") or {}
        if d.get("type") == "model":
            return d
    return None


def check_model(content):
    model = content.get("methodology_model")
    if model not in ("incremental", "iterative"):
        fail("0c", f"methodology_model must be \"incremental\" or "
                   f"\"iterative\" (got {model!r})")
        return
    other = "iterative" if model == "incremental" else "incremental"

    meth = find_sections(content, "methodology") \
        + find_sections(content, "software development model")
    meth_text = " ".join(text_of(s) for s in meth).lower()
    if not meth_text:
        fail("0c", "no Methodology section text found")
    elif model not in meth_text:
        fail("0c", f"the Methodology text never names the {model} model that "
                   f"methodology_model declares")

    all_text = " ".join(t for _, t, _ in
                        prose_rules.iter_content_strings(content)).lower()
    for w in WATERFALL_WORDS:
        if w in all_text:
            fail("0c", f"the report describes the project with {w!r}; the "
                       f"declared model is {model}")
    # naming the rejected alternative once to justify the choice is correct;
    # describing the project as following it is not
    for phrase in (f"follows the {other}", f"following the {other}",
                   f"uses the {other}", f"using the {other}",
                   f"developed using the {other}"):
        if phrase in all_text:
            fail("0c", f"text says the project is {phrase!r} but "
                       f"methodology_model is {model!r}")

    spec = model_spec(content)
    if spec is None:
        fail("0c", "no rendered model figure; add a section carrying "
                   f"{{\"diagram\": {{\"type\": \"model\", \"model\": "
                   f"\"{model}\", ...}}}} so the reader can see how the "
                   f"{model} model is applied to this project")
    elif spec.get("model") != model:
        fail("0c", f"the model figure draws {spec.get('model')!r} but "
                   f"methodology_model is {model!r}")
    elif model == "incremental":
        incs = spec.get("increments", [])
        if not MIN_INCREMENTS <= len(incs) <= MAX_INCREMENTS:
            fail("0c", f"the model figure has {len(incs)} increments "
                       f"(use {MIN_INCREMENTS} to {MAX_INCREMENTS})")
        for inc in incs:
            if not inc.get("delivers"):
                fail("0c", f"increment {inc.get('name', '?')!r} does not say "
                           f"what working software it delivers; an increment "
                           f"that delivers nothing runnable is a waterfall "
                           f"phase wearing a different label")

    check_gantt_shape(content, model)


def check_gantt_shape(content, model):
    g = gantt_spec(content)
    if g is None:
        if content.get("defense_type") in ("proposal", "mid"):
            fail("0c", "no Gantt chart diagram found")
        return
    groups = g.get("increments")
    unit = "increment" if model == "incremental" else "iteration"
    if not groups:
        flat = [t.get("name", "") for t in g.get("tasks", [])]
        fail("0c",
             f"the Gantt is a flat list of phases {flat[:5]}, which is the "
             f"shape of a waterfall schedule: one pass of requirements, then "
             f"design, then implementation, then testing across the whole "
             f"project. A {model} schedule repeats that lifecycle inside "
             f"every {unit}. Replace \"tasks\" with \"increments\", each "
             f"carrying its own tasks.")
        return
    if not MIN_INCREMENTS <= len(groups) <= MAX_INCREMENTS:
        fail("0c", f"the Gantt has {len(groups)} {unit}s "
                   f"(use {MIN_INCREMENTS} to {MAX_INCREMENTS})")
    for gi, grp in enumerate(groups, start=1):
        name = grp.get("name", f"group {gi}")
        tasks = grp.get("tasks", [])
        if len(tasks) < 2:
            fail("0c", f"{name!r} has {len(tasks)} task(s); each {unit} needs "
                       f"its own short lifecycle")
            continue
        low = " ".join(t.get("name", "").lower() for t in tasks)
        if not any(w in low for w in BUILD_WORDS):
            fail("0c", f"{name!r} has no build activity "
                       f"(implementation, development, coding)")
        if not any(w in low for w in TEST_WORDS):
            fail("0c", f"{name!r} has no test activity; an {unit} that is "
                       f"never tested is not delivered")
        for t in tasks:
            if int(t.get("end", 0)) < int(t.get("start", 0)):
                fail("0c", f"{name!r} task {t.get('name')!r} ends before it "
                           f"starts")
    # increments must actually be staggered in time, not all one block
    starts = [min((int(t["start"]) for t in grp.get("tasks", [])), default=0)
              for grp in groups]
    if len(set(starts)) == 1 and len(starts) > 1:
        fail("0c", "every increment starts in the same period; increments are "
                   "delivered one after another, so their start periods must "
                   "differ")


# ----------------------------------------------------------- Pass 0d: slides

def check_slides(content):
    chapters = [heading_of(s) for s in sections_of(content)
                if int(s.get("level", 1)) == 1 and heading_of(s)]
    custom = content.get("slides")
    if custom:
        titles = " | ".join((s.get("title") or "").lower() for s in custom)
        for ch in chapters:
            key = re.sub(r"^chapter\s+\d+:\s*", "", ch, flags=re.I).lower()
            if key.split()[0] not in titles:
                fail("0d", f"custom slides never cover the report chapter "
                           f"{ch!r}; the deck must present the report")
        for s in custom:
            for p in s.get("bullets", []):
                if len(p) > MAX_POINT_CHARS:
                    fail("0d", f"slide {s.get('title')!r} bullet is "
                               f"{len(p)} chars (max {MAX_POINT_CHARS}): "
                               f"{p[:70]!r}")
            if len(s.get("bullets", [])) > MAX_POINTS_PER_SLIDE:
                fail("0d", f"slide {s.get('title')!r} has "
                           f"{len(s['bullets'])} bullets "
                           f"(max {MAX_POINTS_PER_SLIDE})")
        return
    for sec in sections_of(content):
        h = heading_of(sec)
        long_bullets = [b for b in sec.get("bullets", [])
                        if len(b) > MAX_POINT_CHARS]
        if long_bullets and not sec.get("slide_points"):
            fail("0d", f"{h!r} has report bullets too long to read from a "
                       f"slide ({len(long_bullets)} over {MAX_POINT_CHARS} "
                       f"chars). Add \"slide_points\" with the short spoken "
                       f"form: {long_bullets[0][:70]!r}")
        pts = sec.get("slide_points")
        if pts is None:
            continue
        if len(pts) > MAX_POINTS_PER_SLIDE:
            fail("0d", f"{h!r} has {len(pts)} slide_points "
                       f"(max {MAX_POINTS_PER_SLIDE} per slide)")
        for p in pts:
            if len(p) > MAX_POINT_CHARS:
                fail("0d", f"{h!r} slide point is {len(p)} chars "
                           f"(max {MAX_POINT_CHARS}); a slide is a headline, "
                           f"not a paragraph: {p[:70]!r}")
    missing = [heading_of(s) for s in sections_of(content)
               if int(s.get("level", 1)) == 1 and heading_of(s)
               and not s.get("slide_points") and not s.get("diagram")
               and not s.get("bullets") and not s.get("references")
               and not any(c.get("slide_points") or c.get("diagram")
                           for c in child_sections(content, s))]
    for h in missing:
        notes.append(f"chapter {h!r} has no slide_points, so its deck slide "
                     f"will be summarised automatically from the body text; "
                     f"authored points read far better")

    # A chapter written entirely in long sentences summarises to nothing,
    # because the deck builder drops anything it cannot show whole. Catch it
    # here rather than at Pass 7e, where it surfaces as a missing slide.
    try:
        import build_pptx
    except ImportError:
        return
    for sec in sections_of(content):
        h = heading_of(sec)
        if int(sec.get("level", 1)) != 1 or not h:
            continue
        if sec.get("slide_points") or sec.get("bullets") \
                or sec.get("diagram") or sec.get("references"):
            continue
        if sec.get("body") and not build_pptx.summarise(sec["body"]):
            fail("0d", f"chapter {h!r} is written in sentences too long to "
                       f"put on a slide, so the deck would have nothing to "
                       f"show for it. Add \"slide_points\" with the short "
                       f"spoken form.")


def child_sections(content, parent):
    secs = sections_of(content)
    i = secs.index(parent)
    out = []
    for s in secs[i + 1:]:
        if int(s.get("level", 1)) <= int(parent.get("level", 1)):
            break
        out.append(s)
    return out


# ------------------------------------------------------------------- report

def main(path):
    with open(path, encoding="utf-8") as f:
        content = json.load(f)
    check_prose(content)
    check_structure(content)
    check_model(content)
    check_slides(content)

    ok = True
    for tag, label in [("0a", "Prose (no em dash, en dash, -- or ellipsis)"),
                       ("0b", "Structure and stage rules"),
                       ("0c", "SDLC model consistency and Gantt shape"),
                       ("0d", "Slide coverage and readability")]:
        errs = [m for t, m in failures if t == tag]
        if errs:
            ok = False
            print(f"FAIL  Pass {tag}: {label}")
            for e in errs[:25]:
                print(f"   . {e}")
            if len(errs) > 25:
                print(f"   . and {len(errs) - 25} more")
        else:
            print(f"PASS  Pass {tag}: {label}")
    for n in notes:
        print(f"NOTE  {n}")
    print("RESULT:", "PASS 0 OK" if ok else "CONTENT CHECK FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: check_content.py content.json")
    main(sys.argv[1])
