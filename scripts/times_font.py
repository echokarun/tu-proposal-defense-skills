#!/usr/bin/env python3
"""Guarantee a font family literally named "Times New Roman" is installed.

Why this exists
---------------
The .docx and .pptx builders ask for "Times New Roman" in every font slot, and
Passes 2 and 7b confirm they did. That is only half the job. When LibreOffice
converts to PDF it has to resolve that name against an installed font, and on a
stock Linux box Times New Roman is not installed, so fontconfig silently hands
back Liberation Serif. The glyphs are metric compatible so the page still looks
right, but the PDF now advertises its fonts as "LiberationSerif".

That name is what breaks Canva. Canva re-maps a PDF's text to its own font
library by *name*, and it has never heard of Liberation Serif, so it drops back
to its house default, IBM Plex Sans. The import turns sans serif, and printing
from Canva prints the sans serif.

So the PDF must carry a Times New Roman *name*, not merely Times New Roman
metrics. This module makes sure LibreOffice has such a font to resolve to:

  1. If a genuine Times New Roman is already installed (macOS, Windows, or
     Linux with ttf-mscorefonts-installer), do nothing. That is the best case
     and it is what `install_genuine_hint()` points the user at.
  2. Otherwise build a metric compatible stand-in: take Liberation Serif (or
     Tinos, or Nimbus Roman) and rewrite only its `name` table so the family
     reads "Times New Roman" and the PostScript names read TimesNewRomanPSMT /
     TimesNewRomanPS-BoldMT / -ItalicMT / -BoldItalicMT, which are the names
     Word, Acrobat and Canva all recognise. Outlines, metrics, kerning and the
     OFL licence records are untouched, so this is the same typeface it always
     was, filed under the name the toolchain needs to see.

The stand in is generated locally into ~/.local/share/fonts and never shipped
with the skill. Liberation is SIL OFL 1.1, which requires that a modified
version drop the "Liberation" reserved font name, and that is exactly what the
rename does.

Usage:
  python3 times_font.py            # provision, then report what is installed
  python3 times_font.py --check    # report only, exit 1 if no Times New Roman
"""

import os
import re
import shutil
import subprocess
import sys

FAMILY = "Times New Roman"
INSTALL_DIR = os.path.expanduser("~/.local/share/fonts/tu-defense-times")

# Fallback sources, best first. All three are metric compatible with Times New
# Roman by design, and Liberation Serif 2.x is itself derived from Tinos.
SOURCES = ["Liberation Serif", "Tinos", "Nimbus Roman", "Nimbus Roman No9 L"]

# style key -> (subfamily, PostScript name, output filename)
FACES = {
    "regular": ("Regular", "TimesNewRomanPSMT", "TimesNewRoman-Regular.ttf"),
    "bold": ("Bold", "TimesNewRomanPS-BoldMT", "TimesNewRoman-Bold.ttf"),
    "italic": ("Italic", "TimesNewRomanPS-ItalicMT",
               "TimesNewRoman-Italic.ttf"),
    "bolditalic": ("Bold Italic", "TimesNewRomanPS-BoldItalicMT",
                   "TimesNewRoman-BoldItalic.ttf"),
}


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _fc_list(family):
    """[(file, style)] for one family, or [] if fontconfig has no such family."""
    if not shutil.which("fc-list"):
        return []
    out = run(["fc-list", "-f", "%{file}\t%{family}\t%{style}\n",
               f":family={family}"]).stdout
    hits = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        path, fams, styles = parts
        # fc-list :family=X is a loose match, so confirm the exact family name
        if not any(f.strip().casefold() == family.casefold()
                   for f in fams.split(",")):
            continue
        hits.append((path, styles.split(",")[0].strip()))
    return hits


def _style_key(style):
    s = style.replace(" ", "").casefold()
    bold = "bold" in s
    italic = "italic" in s or "oblique" in s
    if bold and italic:
        return "bolditalic"
    if bold:
        return "bold"
    if italic:
        return "italic"
    if s in ("regular", "book", "roman", "normal", ""):
        return "regular"
    return None


def genuine_paths():
    """Times New Roman files installed by someone other than us."""
    return [p for p, _ in _fc_list(FAMILY)
            if os.path.abspath(p).startswith(os.path.abspath(INSTALL_DIR))
            is False]


def synthesized_paths():
    return [p for p, _ in _fc_list(FAMILY)
            if os.path.abspath(p).startswith(os.path.abspath(INSTALL_DIR))]


def _pick_source():
    """First fallback family that offers all four RIBBI faces."""
    for family in SOURCES:
        faces = {}
        for path, style in _fc_list(family):
            key = _style_key(style)
            # .ttf/.otf only; fontTools cannot rewrite Type 1 .pfb/.t1
            if key and key not in faces and \
                    os.path.splitext(path)[1].lower() in (".ttf", ".otf"):
                faces[key] = path
        if len(faces) == 4:
            return family, faces
    return None, None


def _retag(src, dst, subfamily, ps_name):
    """Copy `src` to `dst` with only its name table rewritten to Times New Roman."""
    from fontTools.ttLib import TTFont

    full = FAMILY if subfamily == "Regular" else f"{FAMILY} {subfamily}"
    new = {
        1: FAMILY,
        2: subfamily,
        3: f"{ps_name};tu-defense-report metric-compatible build",
        4: full,
        6: ps_name,
        16: FAMILY,
        17: subfamily,
    }
    font = TTFont(src)
    name = font["name"]
    for rec in list(name.names):
        # nameID 7 is the source project's trademark line; a renamed face must
        # not keep claiming it, and OFL requires dropping the reserved name.
        if rec.nameID == 7:
            name.names.remove(rec)
        elif rec.nameID in new:
            rec.string = new[rec.nameID].encode(
                "utf_16_be" if rec.platformID == 3 else "latin-1")
    # RIBBI sources have no typographic-family records (16/17) to overwrite,
    # and they must not be invented for a plain four-face family.
    for nid in (16, 17):
        for rec in [r for r in name.names if r.nameID == nid]:
            if new[nid] == (FAMILY if nid == 16 else "Regular"):
                name.names.remove(rec)
    font.save(dst)


def ensure(verbose=True):
    """Make `FAMILY` resolvable. Returns "genuine", "synthesized" or "present"."""
    if genuine_paths():
        # Two families both calling themselves Times New Roman is a coin flip
        # over which one fontconfig hands LibreOffice, so the stand-in has to go
        # the moment the real thing shows up.
        if os.path.isdir(INSTALL_DIR):
            shutil.rmtree(INSTALL_DIR, ignore_errors=True)
            if shutil.which("fc-cache"):
                run(["fc-cache", "-f"])
            for cache in (os.path.expanduser("~/.cache/libreoffice"),
                          os.path.expanduser("~/.config/libreoffice/4/cache")):
                shutil.rmtree(cache, ignore_errors=True)
            if verbose:
                print(f"Fonts: genuine {FAMILY} found, removed the "
                      f"metric-compatible stand-in")
        elif verbose:
            print(f"Fonts: genuine {FAMILY} installed, no substitution needed")
        return "genuine"

    existing = synthesized_paths()
    if len(existing) == 4:
        if verbose:
            print(f"Fonts: metric-compatible {FAMILY} already provisioned in "
                  f"{INSTALL_DIR}")
        return "present"

    family, faces = _pick_source()
    if not family:
        sys.exit(
            f"No {FAMILY} installed and no metric-compatible source font "
            f"found (looked for: {', '.join(SOURCES)}).\n"
            f"{install_genuine_hint()}")

    os.makedirs(INSTALL_DIR, exist_ok=True)
    for key, (subfamily, ps_name, filename) in FACES.items():
        _retag(faces[key], os.path.join(INSTALL_DIR, filename),
               subfamily, ps_name)
    if shutil.which("fc-cache"):
        run(["fc-cache", "-f", INSTALL_DIR])
    # LibreOffice memoises the fontconfig set per profile, so a font installed
    # after its first run is invisible until the cache is dropped.
    for cache in (os.path.expanduser("~/.cache/libreoffice"),
                  os.path.expanduser("~/.config/libreoffice/4/cache")):
        shutil.rmtree(cache, ignore_errors=True)

    if not synthesized_paths():
        sys.exit(f"provisioned {INSTALL_DIR} but fontconfig still does not "
                 f"report {FAMILY}")
    if verbose:
        print(f"Fonts: no {FAMILY} on this system, provisioned a metric-"
              f"compatible one from {family} into {INSTALL_DIR}")
    return "synthesized"


def install_genuine_hint():
    if sys.platform.startswith("linux"):
        return ("For the genuine Monotype faces instead of a metric-compatible "
                "stand-in, run:\n"
                "  sudo apt install ttf-mscorefonts-installer && fc-cache -f")
    return f"Install {FAMILY} through the system font manager."


# --- PDF side ---------------------------------------------------------------

# What a PDF is allowed to advertise. The line is drawn at the *name*, not the
# design: anything starting "Times" (TimesNewRomanPSMT from a real or
# provisioned face, or the base-14 Times-Roman) is a name Canva resolves to its
# own Times New Roman. Liberation Serif, Tinos, Nimbus Roman and Thorndale are
# all metrically identical and all render correctly in a PDF viewer, and all of
# them are names Canva has never heard of, so it drops them to IBM Plex Sans.
# That is the bug this module exists to prevent, so they do not get a pass here
# even though the printed page would look fine.
TIMES_PDF_NAME = re.compile(r"^Times", re.I)


def check_pdf_fonts(pdf_path, failures, label="PDF"):
    """Every font in the PDF must be named Times New Roman, and be embedded."""
    fonts_out = run(["pdffonts", pdf_path]).stdout
    lines = fonts_out.splitlines()
    if len(lines) < 2:
        failures.append(f"pdffonts produced no output for {pdf_path}")
        return 0
    emb_at = re.search(r"emb", lines[0]).start()
    font_lines = [l for l in lines[2:] if l.strip()]
    for line in font_lines:
        base = line.split()[0].split("+")[-1]
        if not TIMES_PDF_NAME.match(base.replace(" ", "")):
            failures.append(
                f"{label} font is not Times New Roman: {base}. Canva maps "
                f"imported text by font name and will substitute its own "
                f"default (IBM Plex Sans) for this one. "
                f"Run scripts/times_font.py, then rebuild.")
        if line[emb_at:].split()[0] != "yes":
            failures.append(f"{label} font not embedded: {base}")
    if not font_lines:
        failures.append(f"no fonts reported by pdffonts for {pdf_path}")
    return len(font_lines)


if __name__ == "__main__":
    if "--check" in sys.argv:
        g, s = genuine_paths(), synthesized_paths()
        if g:
            print(f"genuine {FAMILY}: {len(g)} file(s)")
        elif s:
            print(f"metric-compatible {FAMILY}: {len(s)} file(s) in "
                  f"{INSTALL_DIR}")
        else:
            print(f"no {FAMILY} available\n{install_genuine_hint()}")
            sys.exit(1)
    else:
        ensure()
        print(install_genuine_hint())
