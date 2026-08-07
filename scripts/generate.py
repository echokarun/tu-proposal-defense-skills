#!/usr/bin/env python3
"""One-command pipeline: content JSON → verified TU defense PDF + PPTX deck
(+ the .docx source, kept only for manual editing).

Usage: python3 generate.py content.json "Output Name" [--no-pptx]

Steps:
  1. Build pass-1 docx (TOC with blank page numbers — layout is identical).
  2. Convert to a temporary PDF; locate every heading's physical page and
     derive its displayed body page number (body restarts at arabic 1).
  3. Rebuild the docx with the real TOC page numbers.
  4. verify_docx.py — 4 passes (geometry, typography, spacing, structure).
  5. export_pdf.py — final PDF + Pass 5 (A4, embedded Times, images, and
     TOC page-number accuracy).
  6. build_pptx.py — defense deck derived from the SAME content JSON, so the
     slides always match the report (skipped with --no-pptx).
  7. verify_pptx.py — Pass 6 (16:9, all-TNR, in-bounds shapes, stage rules,
     Canva-importable).

Outputs: "<Output Name>.pdf" (present / Canva), "<Output Name>.pptx"
(defense slides / Canva) and "<Output Name>.docx" (editable source).
Exits non-zero if any verification pass fails.
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_docx
import export_pdf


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
        if first_heading in text and "TABLE OF CONTENTS" not in text \
                and i > 0:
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
    scripts = os.path.dirname(os.path.abspath(__file__))
    total = 7 if with_pptx else 5

    if content.get("toc", True):
        print(f"[1/{total}] pass-1 build (TOC layout, blank page numbers)")
        build_docx.build(content_path, out_docx)
        print(f"[2/{total}] pass-1 PDF → resolve TOC page numbers")
        tmp_pdf = export_pdf.export(out_docx)
        toc_map = build_toc_map(content, tmp_pdf)
        os.remove(tmp_pdf)
        map_path = out_base + ".tocmap.json"
        with open(map_path, "w", encoding="utf-8") as f:
            json.dump(toc_map, f, indent=1)
        print(f"[3/{total}] pass-2 build (real TOC page numbers)")
        build_docx.build(content_path, out_docx, map_path)
        os.remove(map_path)
    else:
        print(f"[1-3/{total}] build (TOC disabled)")
        build_docx.build(content_path, out_docx)

    print(f"[4/{total}] verify docx (4 passes)")
    r = subprocess.run([sys.executable, os.path.join(scripts, "verify_docx.py"),
                        out_docx, content_path])
    if r.returncode != 0:
        sys.exit("docx verification failed — not exporting a PDF")

    print(f"[5/{total}] export + verify PDF (Pass 5)")
    produced = export_pdf.export(out_docx, out_pdf)
    export_pdf.verify(produced, content_path)

    if with_pptx:
        print(f"[6/{total}] build defense deck (same content JSON)")
        r = subprocess.run([sys.executable,
                            os.path.join(scripts, "build_pptx.py"),
                            content_path, out_pptx])
        if r.returncode != 0:
            sys.exit("pptx build failed")
        print(f"[7/{total}] verify pptx (Pass 6)")
        r = subprocess.run([sys.executable,
                            os.path.join(scripts, "verify_pptx.py"),
                            out_pptx, content_path])
        if r.returncode != 0:
            sys.exit("pptx verification failed — fix the content JSON")

    print(f"\nDeliverables:\n  {produced}   (report — present / import into Canva)")
    if with_pptx:
        print(f"  {out_pptx}   (defense slides — present / import into Canva)")
    print(f"  {out_docx}   (editable source — only needed for manual edits)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--no-pptx"]
    if len(args) != 2:
        sys.exit('Usage: generate.py content.json "Output Name (no extension)"'
                 " [--no-pptx]")
    main(args[0], args[1], with_pptx="--no-pptx" not in sys.argv)
