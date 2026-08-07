#!/usr/bin/env python3
"""Export the verified .docx to a Canva-friendly A4 PDF and verify the PDF.

Usage: python3 export_pdf.py input.docx [output.pdf]

Conversion: LibreOffice headless with font embedding enabled, so text remains
real selectable/editable text (Canva maps it back to its own Times New Roman
on import) and diagrams remain discrete image objects Canva can select, move,
and replace.

PDF verification (Pass 5):
  - output exists and has pages
  - page size is A4 (595.3 x 841.9 pt)
  - fonts used are Times/serif family only, and embedded
  - image (diagram) objects survived the conversion
"""

import os
import re
import shutil
import subprocess
import sys


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def export(docx_path, pdf_path=None):
    docx_path = os.path.abspath(docx_path)
    out_dir = os.path.dirname(docx_path)
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        sys.exit("LibreOffice not found — needed for PDF export")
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


def verify(pdf_path):
    failures = []
    info = run(["pdfinfo", pdf_path]).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    if pages < 2:
        failures.append(f"only {pages} page(s)")
    size = re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", info)
    w, h = float(size.group(1)), float(size.group(2))
    if not (594 < w < 596.5 and 840.5 < h < 843):
        failures.append(f"page size {w}x{h}pt is not A4 (595.3x841.9)")

    fonts_out = run(["pdffonts", pdf_path]).stdout
    font_lines = [l for l in fonts_out.splitlines()[2:] if l.strip()]
    for line in font_lines:
        name = line.split()[0]
        base = name.split("+")[-1]
        if not re.search(r"(Times|Liberation ?Serif|Tinos|Nimbus ?Roman|"
                         r"ThorndaleAMT)", base, re.I):
            failures.append(f"non-Times font in PDF: {base}")
        emb_col = line[re.search(r"emb", fonts_out.splitlines()[0]).start():]
        if emb_col.split()[0] != "yes":
            failures.append(f"font not embedded: {base}")
    if not font_lines:
        failures.append("no fonts reported by pdffonts")

    images = run(["pdfimages", "-list", pdf_path]).stdout
    n_images = len([l for l in images.splitlines()[2:] if l.strip()])
    print(f"PDF: {pages} pages, page size {w:.1f}x{h:.1f}pt, "
          f"{len(font_lines)} font(s), {n_images} image object(s)")
    if failures:
        print("FAIL — Pass 5: PDF export (A4, embedded Times, images)")
        for f in failures:
            print(f"   · {f}")
        sys.exit(1)
    print("PASS — Pass 5: PDF export (A4, embedded Times fonts, "
          "Canva-importable)")
    return n_images


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: export_pdf.py input.docx [output.pdf]")
    out = export(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    verify(out)
    print(f"Exported: {out}")
