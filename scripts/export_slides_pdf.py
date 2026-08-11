#!/usr/bin/env python3
"""Export the verified deck to a slide-formatted PDF and verify it (Pass 8).

Usage: python3 export_slides_pdf.py deck.pptx [slides.pdf]

This is the deck itself as a PDF, one slide per page, landscape 13.333 x 7.5in.
It is not the report. The report PDF is A4 portrait prose; this one looks
exactly like what the projector shows, so it can be handed to a panel member,
opened on a machine with no PowerPoint, printed as handouts, or presented
straight from a PDF viewer when the projector laptop is not the author's.

Why this pass exists at all: python-pptx can only report the height a shape was
*declared* with. PowerPoint and LibreOffice then grow table rows to fit wrapped
text, so a table that measures as fitting can still render on top of the footer.
Pass 7c therefore cannot see the most common deck defect there is. This pass
reads the real rendered geometry back out of the PDF with `pdftotext -bbox` and
checks where the words actually landed, which is the only measurement that
cannot be argued with.

  8a  page geometry: 960 x 540 pt (13.333 x 7.5in), one page per slide
  8b  fonts: every one *named* Times New Roman, and embedded. The name matters
      as much as the shapes: a PDF carrying Liberation Serif renders as a serif
      here but re-maps to IBM Plex Sans on a Canva import. times_font.py
      provisions the name before the conversion runs.
  8c  figures survived the conversion as real image objects
  8d  rendered layout: no word outside the page, no word past the side
      margins, and no word straddling the footer rule. A table or a bullet
      list that overflows its box is caught here even though every shape
      measured as in bounds.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import times_font

# Slide geometry in points, matching build_pptx.py.
PT_PER_IN = 72.0
SLIDE_W = 13.333 * PT_PER_IN          # 959.98
SLIDE_H = 7.5 * PT_PER_IN             # 540.0
MARGIN = 0.7 * PT_PER_IN              # 50.4
FOOTER_RULE = (7.5 - 0.52 - 0.06) * PT_PER_IN   # 498.24, the hairline rule

EDGE_TOL = 2.0        # a glyph may sit a hair outside its box
MARGIN_TOL = 6.0      # side margins, generous: italic side bearings overhang


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def export(pptx_path, pdf_path=None):
    pptx_path = os.path.abspath(pptx_path)
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        sys.exit("LibreOffice not found, needed for slide PDF export")
    times_font.ensure(verbose=False)
    # Convert into a scratch directory, never alongside the deck. LibreOffice
    # names its output after the input basename, so converting "Report.pptx"
    # in place writes "Report.pdf" and silently destroys the report PDF that
    # Pass 6 just produced and verified.
    filt = ("pdf:impress_pdf_Export:"
            '{"EmbedStandardFonts":{"type":"boolean","value":"true"}}')
    tmp_dir = tempfile.mkdtemp(prefix="tu-slides-")
    try:
        r = run([soffice, "--headless", "--convert-to", filt,
                 "--outdir", tmp_dir, pptx_path], timeout=300)
        produced = os.path.join(
            tmp_dir,
            os.path.splitext(os.path.basename(pptx_path))[0] + ".pdf")
        if not os.path.exists(produced):
            sys.exit(f"slide PDF conversion failed:\n{r.stdout}\n{r.stderr}")
        target = os.path.abspath(
            pdf_path or os.path.splitext(pptx_path)[0] + " Slides.pdf")
        if os.path.abspath(target) == pptx_path:
            sys.exit("refusing to overwrite the deck with its own PDF")
        shutil.move(produced, target)
        return target
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def words_by_page(pdf_path):
    """[(page_index, xMin, yMin, xMax, yMax, text)] for every rendered word."""
    xml = run(["pdftotext", "-bbox", pdf_path, "-"]).stdout
    pages, page = [], None
    for line in xml.splitlines():
        if "<page " in line:
            if page is not None:
                pages.append(page)
            page = []
        m = re.search(r'<word xMin="([\d.]+)" yMin="([\d.]+)" '
                      r'xMax="([\d.]+)" yMax="([\d.]+)">(.*)</word>', line)
        if m and page is not None:
            page.append((float(m.group(1)), float(m.group(2)),
                         float(m.group(3)), float(m.group(4)), m.group(5)))
    if page is not None:
        pages.append(page)
    return pages


def check_layout(pdf_path, failures):
    """Where the words really landed, which is the only measurement that counts."""
    for pi, page in enumerate(words_by_page(pdf_path), start=1):
        for x0, y0, x1, y1, text in page:
            if (x0 < -EDGE_TOL or y0 < -EDGE_TOL
                    or x1 > SLIDE_W + EDGE_TOL or y1 > SLIDE_H + EDGE_TOL):
                failures.append(f"slide {pi}: {text!r} is rendered off the "
                                f"page (x {x0:.0f} to {x1:.0f}, y {y0:.0f} "
                                f"to {y1:.0f})")
                continue
            if x0 < MARGIN - MARGIN_TOL or x1 > SLIDE_W - MARGIN + MARGIN_TOL:
                failures.append(f"slide {pi}: {text!r} breaks the side margin "
                                f"(x {x0:.0f} to {x1:.0f}, margin {MARGIN:.0f})")
            # A word may sit above the footer rule (body) or entirely below it
            # (the footer label). Straddling it means the content grew past the
            # box it was planned into, which is exactly what Pass 7c cannot see.
            if y0 < FOOTER_RULE < y1:
                failures.append(f"slide {pi}: {text!r} overflows onto the "
                                f"footer rule (y {y0:.0f} to {y1:.0f}, rule "
                                f"at {FOOTER_RULE:.0f}); the content is taller "
                                f"than the body area it was planned into")


def verify(pdf_path, pptx_path=None, expect_figures=0):
    failures = []
    info = run(["pdfinfo", pdf_path]).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    size = re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", info)
    w, h = float(size.group(1)), float(size.group(2))

    # ---- 8a: geometry -----------------------------------------------------
    if not (abs(w - SLIDE_W) < 1.5 and abs(h - SLIDE_H) < 1.5):
        failures.append(f"page size {w:.0f}x{h:.0f}pt is not a 16:9 slide "
                        f"({SLIDE_W:.0f}x{SLIDE_H:.0f})")
    if pptx_path:
        from pptx import Presentation
        n_slides = len(Presentation(pptx_path).slides)
        if pages != n_slides:
            failures.append(f"{pages} PDF page(s) for {n_slides} slide(s); "
                            f"the slide PDF must be one page per slide")

    # ---- 8b: fonts --------------------------------------------------------
    n_fonts = times_font.check_pdf_fonts(pdf_path, failures, "slide PDF")

    # ---- 8c: figures ------------------------------------------------------
    images = run(["pdfimages", "-list", pdf_path]).stdout
    n_images = len([l for l in images.splitlines()[2:] if l.strip()])
    if expect_figures and n_images < expect_figures:
        failures.append(f"{n_images} image object(s) in the slide PDF but the "
                        f"deck carries {expect_figures} figure(s)")

    # ---- 8d: rendered layout ----------------------------------------------
    check_layout(pdf_path, failures)

    print(f"Slide PDF: {pages} page(s), {w:.0f}x{h:.0f}pt (16:9), "
          f"{n_fonts} font(s), {n_images} image object(s)")
    if failures:
        print("FAIL  Pass 8: slide PDF (16:9, embedded Times, rendered layout)")
        for f in failures[:20]:
            print(f"   . {f}")
        if len(failures) > 20:
            print(f"   . and {len(failures) - 20} more")
        sys.exit(1)
    print("PASS  Pass 8: slide PDF (16:9 pages, embedded Times fonts, "
          "figures intact, nothing overflowing where it renders)")
    return pages


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit("Usage: export_slides_pdf.py deck.pptx [slides.pdf]")
    out_pdf = next((a for a in args[1:] if a.endswith(".pdf")), None)
    produced = export(args[0], out_pdf)
    verify(produced, args[0])
    print(f"Exported: {produced}")
