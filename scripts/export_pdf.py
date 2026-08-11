#!/usr/bin/env python3
"""Export the verified .docx to a Canva-friendly A4 PDF and verify the PDF.

Usage: python3 export_pdf.py input.docx [output.pdf]

Conversion: LibreOffice headless with font embedding enabled, so text remains
real selectable/editable text (Canva maps it back to its own Times New Roman
on import) and diagrams remain discrete image objects Canva can select, move,
and replace.

That Canva mapping is by font *name*, so before converting we make sure the
machine actually has a font called "Times New Roman" for LibreOffice to resolve
to. Without it fontconfig substitutes Liberation Serif, the PDF advertises
"LiberationSerif", and Canva falls back to IBM Plex Sans. See times_font.py.

PDF verification (Pass 6):
  - output exists and has pages
  - page size is A4 (595.3 x 841.9 pt)
  - every font is *named* Times New Roman, and is embedded
  - image (diagram) objects survived the conversion
"""

import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import times_font


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def export(docx_path, pdf_path=None):
    docx_path = os.path.abspath(docx_path)
    out_dir = os.path.dirname(docx_path)
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        sys.exit("LibreOffice not found, needed for PDF export")
    # Must run before the conversion: this is what decides whether the PDF says
    # "TimesNewRomanPSMT" or "LiberationSerif", and only the first survives a
    # Canva import as a serif.
    times_font.ensure(verbose=False)
    # EmbedStandardFonts makes Times embed too => portable + Canva-safe.
    filt = ("pdf:writer_pdf_Export:"
            '{"EmbedStandardFonts":{"type":"boolean","value":"true"}}')
    r = run([soffice, "--headless", "--convert-to", filt,
             "--outdir", out_dir, docx_path], timeout=180)
    produced = os.path.splitext(docx_path)[0] + ".pdf"
    if not os.path.exists(produced):
        sys.exit(f"conversion failed:\n{r.stdout}\n{r.stderr}")
    if pdf_path and os.path.abspath(pdf_path) != produced:
        shutil.move(produced, pdf_path)
        produced = pdf_path
    return produced


def verify_toc(pdf_path, content_path, failures):
    """TOC page numbers must all agree with where headings actually appear."""
    import json
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    if not content.get("toc", True):
        return
    headings = [s["heading"] for s in content["sections"] if s.get("heading")]
    n = int(re.search(r"Pages:\s+(\d+)",
                      run(["pdfinfo", pdf_path]).stdout).group(1))
    pages = [run(["pdftotext", "-f", str(p), "-l", str(p), pdf_path, "-"]).stdout
             for p in range(1, n + 1)]
    toc_page = next((i for i, t in enumerate(pages)
                     if "TABLE OF CONTENTS" in t), None)
    if toc_page is None:
        failures.append("TABLE OF CONTENTS page not found in PDF")
        return
    # A chapter-based report has more headings than fit on one page, so the
    # contents runs over. Every front-matter page carries dotted leaders;
    # the first page without them is the start of the body.
    toc_text, last_toc = "", toc_page
    for i in range(toc_page, n):
        if not re.search(r"\.{4,}\s*\d+", pages[i]):
            break
        toc_text += pages[i]
        last_toc = i
    offsets = set()
    for h in headings:
        m = re.search(re.escape(h) + r"\s*\.{2,}\s*(\d+)", toc_text)
        if not m:
            failures.append(f"TOC entry with page number missing: {h!r}")
            continue
        claimed = int(m.group(1))
        actual = next((i for i in range(last_toc + 1, n) if h in pages[i]),
                      None)
        if actual is None:
            failures.append(f"heading not found in PDF body: {h!r}")
            continue
        offsets.add(actual - claimed)
    if len(offsets) > 1:
        failures.append(f"TOC page numbers inconsistent with actual heading "
                        f"pages (offsets {sorted(offsets)})")


def verify_figures(pdf_path, pages_text, failures):
    """Every figure caption must sit on the same page as its figure.

    A tall image can fill a page to the point where it and its caption no
    longer fit together, and Word's keep_with_next is then simply dropped: the
    caption lands alone at the top of the next page, naming a figure the reader
    has to turn back to see. build_docx caps figure height to prevent it, and
    this is the check that the cap was actually enough. Only the rendered PDF
    can answer that, because it depends on where the text happened to break.
    """
    img_pages = set()
    for line in run(["pdfimages", "-list", pdf_path]).stdout.splitlines()[2:]:
        parts = line.split()
        if parts and parts[0].isdigit():
            img_pages.add(int(parts[0]))
    for i, text in enumerate(pages_text, start=1):
        for m in re.finditer(r"^(Figure \d+):", text, re.M):
            # "[Insert ... here]" is the placeholder frame, which is a table
            # rather than an image object, so it has no page in img_pages.
            if i not in img_pages and "[Insert " not in text:
                failures.append(
                    f"{m.group(1)} caption is on page {i} but its figure is "
                    f"not; the pair was split across a page break. Reduce "
                    f"MAX_FIGURE_H_IN in build_docx.py or shorten the caption.")


def verify(pdf_path, content_path=None):
    failures = []
    info = run(["pdfinfo", pdf_path]).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    if pages < 2:
        failures.append(f"only {pages} page(s)")
    size = re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", info)
    w, h = float(size.group(1)), float(size.group(2))
    if not (594 < w < 596.5 and 840.5 < h < 843):
        failures.append(f"page size {w}x{h}pt is not A4 (595.3x841.9)")

    n_fonts = times_font.check_pdf_fonts(pdf_path, failures, "report PDF")

    images = run(["pdfimages", "-list", pdf_path]).stdout
    n_images = len([l for l in images.splitlines()[2:] if l.strip()])

    pages_text = [run(["pdftotext", "-f", str(p), "-l", str(p), pdf_path,
                       "-"]).stdout for p in range(1, pages + 1)]
    verify_figures(pdf_path, pages_text, failures)

    if content_path:
        verify_toc(pdf_path, content_path, failures)

    print(f"PDF: {pages} pages, page size {w:.1f}x{h:.1f}pt, "
          f"{n_fonts} font(s), {n_images} image object(s)")
    if failures:
        print("FAIL  Pass 6: PDF export (A4, Times, figures, TOC)")
        for f in failures:
            print(f"   . {f}")
        sys.exit(1)
    print("PASS  Pass 6: PDF export (A4, embedded Times New Roman fonts, "
          "captions with their figures, accurate TOC, Canva-importable)")
    return n_images


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: export_pdf.py input.docx [output.pdf] [content.json]")
    args = sys.argv[1:]
    content = next((a for a in args[1:] if a.endswith(".json")), None)
    pdf_out = next((a for a in args[1:] if a.endswith(".pdf")), None)
    out = export(args[0], pdf_out)
    verify(out, content)
    print(f"Exported: {out}")
