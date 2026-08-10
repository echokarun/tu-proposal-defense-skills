#!/usr/bin/env python3
"""Prose rules shared by every builder and verifier in this skill.

The single most reliable giveaway that a document was written by a language
model is the em dash. Human students writing a TU report type a comma, a
semicolon, a colon, brackets, or simply start a new sentence. They do not
reach for U+2014 thirty times in fifteen pages. Everything in this module
exists to make that impossible to ship.

Banned outright, anywhere in the document or the deck:

    U+2014  em dash            the classic tell
    U+2013  en dash            including number ranges; write "1 to 4"
    U+2012  figure dash
    U+2015  horizontal bar
    U+2010  typographic hyphen (not the ASCII keyboard hyphen)
    U+2011  non-breaking hyphen
    U+2212  minus sign
    U+2026  horizontal ellipsis
    ASCII double hyphen
    ASCII ellipsis in narrative prose
    spaced ASCII hyphen used as a sentence dash (body prose only)

The ordinary ASCII hyphen inside a compound word stays legal: "Mid-Term",
"Cash-on-Delivery", "server-side", "Level-0". Only the *dash* uses are gone.

Nothing here rewrites text automatically. A machine substitution turns an
em dash into a comma splice as often as it produces a clean sentence, so the
check fails loudly with the offending string and the author fixes the
sentence properly.
"""

import re
import unicodedata

# char -> human name, for the failure message
BANNED_CHARS = {
    "—": "em dash (U+2014)",
    "–": "en dash (U+2013)",
    "‒": "figure dash (U+2012)",
    "―": "horizontal bar (U+2015)",
    "‐": "typographic hyphen (U+2010)",
    "‑": "non-breaking hyphen (U+2011)",
    "−": "minus sign (U+2212)",
    "…": "ellipsis character (U+2026)",
}

# regex -> human name. Applied to every string.
BANNED_ALWAYS = [
    (re.compile(r"--"), "ASCII double hyphen (--)"),
]

# Applied only to narrative prose (body paragraphs, bullets, slide points).
# Headings and captions are exempt because the mandated TU section tree
# contains "DFD Diagram Level - 0" verbatim.
BANNED_IN_PROSE = [
    (re.compile(r"\s-\s"), "spaced hyphen used as a sentence dash ( - )"),
    (re.compile(r"\.\.\."), "ASCII ellipsis (...)"),
]

# Not enforced, but reported by check_content.py so the author can see them.
# These are the other stock language-model constructions that make a TU
# supervisor suspicious.
SLOP_PHRASES = [
    "it is worth noting", "it's worth noting", "it is important to note",
    "delve into", "delving into", "in today's fast-paced", "in the realm of",
    "leverage the power", "seamlessly integrate", "robust and scalable",
    "game-changer", "at the end of the day", "taken together, these",
    "not just a", "not only a", "more than just", "a testament to",
    "navigate the complexities", "unlock the potential", "cutting-edge",
    "ever-evolving", "landscape of", "furthermore, it", "moreover, it",
]


def scan(text, prose=True):
    """Return a list of (matched_text, reason) for every banned construction."""
    if not text:
        return []
    hits = []
    for ch, name in BANNED_CHARS.items():
        if ch in text:
            hits.append((ch, name))
    rules = list(BANNED_ALWAYS) + (list(BANNED_IN_PROSE) if prose else [])
    for rx, name in rules:
        m = rx.search(text)
        if m:
            hits.append((m.group(0), name))
    # anything in the Unicode dash-punctuation category we did not name
    for ch in set(text):
        if unicodedata.category(ch) == "Pd" and ch != "-" \
                and ch not in BANNED_CHARS:
            hits.append((ch, f"dash punctuation U+{ord(ch):04X}"))
    return hits


def context(text, needle, width=48):
    """A short window around the first occurrence, for the failure message."""
    i = text.find(needle)
    if i < 0:
        return text[:width]
    lo = max(0, i - width // 2)
    return text[lo:i + len(needle) + width // 2].replace("\n", " ").strip()


def check_text(text, where, failures, prose=True):
    """Append one failure line per banned construction found in `text`."""
    for needle, reason in scan(text, prose=prose):
        failures.append(f"{where}: {reason} in \"{context(text, needle)}\"")
    return failures


def find_slop(text):
    low = (text or "").lower()
    return [p for p in SLOP_PHRASES if p in low]


def iter_content_strings(content):
    """Yield (path, text, is_prose) for every authored string in a content JSON.

    Covers cover lines, headings, body, bullets, slide points, captions,
    table cells, references, diagram labels, and the optional custom slides,
    so a banned dash cannot hide inside a figure label or a table cell.
    """
    def walk(node, path, prose):
        if isinstance(node, str):
            yield path, node, prose
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from walk(v, f"{path}[{i}]", prose)
        elif isinstance(node, dict):
            for k, v in node.items():
                # headings and captions may contain " - " (the TU section tree
                # mandates "DFD Diagram Level - 0"); prose may not.
                child_prose = prose and k not in ("heading", "caption",
                                                  "report_label")
                yield from walk(v, f"{path}.{k}", child_prose)

    yield from walk(content, "content", True)
