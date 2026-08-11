#!/usr/bin/env python3
"""One command pipeline: content JSON to a verified TU defense PDF and deck
(plus the .docx source, kept only for manual editing).

Usage: python3 generate.py content.json "Output Name" [--no-pptx]

Steps, and the pass each one runs:
  0. check_content.py, Pass 0. Prose (the dash ban), structure, SDLC model
     consistency, Gantt shape, slide readability. Runs first because a
     rejected dash costs one second here and ninety after a full build.
  1. Build the pass 1 docx (TOC page numbers blank, layout identical).
  2. Convert to a temporary PDF, locate every heading's physical page, and
     derive its displayed body page number (the body restarts at arabic 1).
  3. Rebuild the docx with the real TOC page numbers.
  4. verify_docx.py, Passes 1 to 5. Geometry, typography, spacing and
     alignment, structure and model rules, prose.
  5. export_pdf.py, Pass 6. Final PDF: A4, embedded Times fonts, diagrams
     intact, TOC page numbers checked against where headings actually land.
  6. build_pptx.py. The defense deck, planned from the SAME content JSON, so
     the slides present the report rather than paraphrasing it (skipped with
     --no-pptx).
  7. verify_pptx.py, Pass 7. 16:9, all Times New Roman, shapes in bounds,
     stage rules, coverage of every chapter and figure, readable bullets,
     no dashes.
  8. export_slides_pdf.py, Pass 8. The deck as a slide-formatted PDF, one
     landscape 16:9 page per slide, then read back with pdftotext -bbox to
     check where every word actually rendered. Pass 7 can only measure the
     height a shape was declared with, so a table whose rows grew to fit
     wrapped text passes Pass 7 and still prints over the footer; this pass
     is the one that sees it.

Outputs: "<Output Name>.pdf" (the report), "<Output Name>.pptx" (the deck),
"<Output Name> Slides.pdf" (the deck as a PDF, for presenting anywhere) and
"<Output Name>.docx" (editable source). Exits non-zero if any pass fails.
"""

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_docx
import export_pdf
import export_slides_pdf
import times_font


def pdf_page_texts(pdf_path):
    n = int(subprocess.run(["pdfinfo", pdf_path], capture_output=True,
                           text=True).stdout.split("Pages:")[1].split()[0])
    pages = []
    for p in range(1, n + 1):
        out = subprocess.run(
            ["pdftotext", "-f", str(p), "-l", str(p), pdf_path, "-"],
            capture_output=True, text=True).stdout
        pages.append(out)
    return pages


def build_toc_map(content, pdf_path):
    """heading → displayed body page (arabic, restarting at 1 after the TOC)."""
    pages = pdf_page_texts(pdf_path)
    headings = [s["heading"] for s in content["sections"] if s.get("heading")]
    # find each heading's physical page, scanning monotonically forward and
    # skipping the front matter (cover + TOC), where headings appear as TOC
    # entry lines
    first_heading = headings[0]
    body_start = None
    for i, text in enumerate(pages):
        if i == 0:
            continue
        # front matter is the cover plus every page carrying dotted leaders,
        # which is one page for a defense report and two for a chapter report
        if "TABLE OF CONTENTS" in text or re.search(r"\.{4,}\s*\d+", text):
            continue
        if first_heading in text:
            body_start = i  # 0-based physical index of body page 1
            break
    if body_start is None:
        sys.exit("could not locate the document body in the pass-1 PDF")
    toc_map, cursor = {}, body_start
    for h in headings:
        for i in range(cursor, len(pages)):
            if h in pages[i]:
                toc_map[h] = i - body_start + 1
                cursor = i
                break
        else:
            sys.exit(f"heading not found in pass-1 PDF: {h!r}")
    return toc_map


def main(content_path, out_base, with_pptx=True):
    with open(content_path, encoding="utf-8") as f:
        content = json.load(f)
    out_docx = out_base + ".docx"
    out_pdf = out_base + ".pdf"
    out_pptx = out_base + ".pptx"
    out_slides_pdf = out_base + " Slides.pdf"
    scripts = os.path.dirname(os.path.abspath(__file__))
    total = 9 if with_pptx else 6

    # Before anything is built: the .docx and .pptx ask for "Times New Roman",
    # but LibreOffice has to have a font by that name to resolve it against or
    # it substitutes Liberation Serif, and the PDF then tells Canva a name
    # Canva does not know. Reported here rather than inside the exporters so
    # the run says once, up front, which faces the output will carry.
    times_font.ensure()

    print(f"[1/{total}] check content (Pass 0)", flush=True)
    r = subprocess.run([sys.executable,
                        os.path.join(scripts, "check_content.py"),
                        content_path])
    if r.returncode != 0:
        sys.exit("content check failed, nothing built. Fix content.json.")

    if content.get("toc", True):
        print(f"[2/{total}] pass-1 build (TOC layout, blank page numbers)", flush=True)
        build_docx.build(content_path, out_docx)
        print(f"[3/{total}] pass-1 PDF, resolve TOC page numbers", flush=True)
        tmp_pdf = export_pdf.export(out_docx)
        toc_map = build_toc_map(content, tmp_pdf)
        os.remove(tmp_pdf)
        map_path = out_base + ".tocmap.json"
        with open(map_path, "w", encoding="utf-8") as f:
            json.dump(toc_map, f, indent=1)
        print(f"[4/{total}] pass-2 build (real TOC page numbers)", flush=True)
        build_docx.build(content_path, out_docx, map_path)
        os.remove(map_path)
    else:
        print(f"[2-4/{total}] build (TOC disabled)", flush=True)
        build_docx.build(content_path, out_docx)

    print(f"[5/{total}] verify docx (Passes 1 to 5)", flush=True)
    r = subprocess.run([sys.executable, os.path.join(scripts, "verify_docx.py"),
                        out_docx, content_path])
    if r.returncode != 0:
        sys.exit("docx verification failed, not exporting a PDF")

    print(f"[6/{total}] export and verify PDF (Pass 6)", flush=True)
    produced = export_pdf.export(out_docx, out_pdf)
    export_pdf.verify(produced, content_path)

    if with_pptx:
        print(f"[7/{total}] build defense deck (plans from the report)", flush=True)
        r = subprocess.run([sys.executable,
                            os.path.join(scripts, "build_pptx.py"),
                            content_path, out_pptx])
        if r.returncode != 0:
            sys.exit("pptx build failed")
        print(f"[8/{total}] verify pptx (Pass 7)", flush=True)
        r = subprocess.run([sys.executable,
                            os.path.join(scripts, "verify_pptx.py"),
                            out_pptx, content_path])
        if r.returncode != 0:
            sys.exit("pptx verification failed, fix the content JSON")

        print(f"[9/{total}] export and verify slide PDF (Pass 8)", flush=True)
        report_size = os.path.getsize(produced)
        slides_pdf = export_slides_pdf.export(out_pptx, out_slides_pdf)
        export_slides_pdf.verify(slides_pdf, out_pptx)
        # A converter names its output after its input, so a deck and a report
        # sharing a basename can end with the deck's PDF sitting where the
        # report's was. Cheap to assert, silent and total if it ever happens.
        if not os.path.exists(produced) \
                or os.path.getsize(produced) != report_size:
            sys.exit(f"the report PDF was overwritten while exporting the "
                     f"slide PDF: {produced}")

    print(f"\nDeliverables:\n  {produced}   (report, present or import into "
          f"Canva)")
    if with_pptx:
        print(f"  {out_pptx}   (defense slides, present or import into Canva)")
        print(f"  {slides_pdf}   (the same deck as a PDF, one slide per page)")
    print(f"  {out_docx}   (editable source, only needed for manual edits)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--no-pptx"]
    if len(args) != 2:
        sys.exit('Usage: generate.py content.json "Output Name (no extension)"'
                 " [--no-pptx]")
    main(args[0], args[1], with_pptx="--no-pptx" not in sys.argv)
