"""Build docs/Sweep_Planner_Guide.pdf from docs/guide_source.html.

Run from the project folder:  .venv/bin/python docs/build_guide.py
Needs Google Chrome installed, plus pypdf and reportlab (pip install pypdf reportlab).
Chrome prints the HTML to PDF; then a page number is stamped on every page but the cover.
"""
import io
import os
import subprocess
import sys

from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "guide_source.html")
OUT = os.path.join(HERE, "Sweep_Planner_Guide.pdf")
CHROME = {
    "darwin": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "win32": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
}.get(sys.platform, "google-chrome")

raw = OUT + ".tmp.pdf"
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={raw}", "file://" + SRC], check=True, capture_output=True)

writer = PdfWriter(clone_from=raw)
total = len(writer.pages)
for i, page in enumerate(writer.pages):
    if i > 0:  # no number on the cover
        buf = io.BytesIO()
        w, h = float(page.mediabox.width), float(page.mediabox.height)
        c = canvas.Canvas(buf, pagesize=(w, h))
        c.setFont("Helvetica", 8)
        c.setFillGray(0.45)
        c.drawString(48, 26, "Sweep Planner guide · github.com/han-z-yan/evacuation-sweep-planner")
        c.drawRightString(w - 48, 26, f"{i + 1} / {total}")
        c.save()
        page.merge_page(PdfReader(buf).pages[0])
writer.add_metadata({"/Title": "Sweep Planner: how to use it, and the math behind it",
                     "/Subject": "MAT690 HiMCM 2025 Problem A"})
with open(OUT, "wb") as f:
    writer.write(f)
os.remove(raw)
print(f"Wrote {OUT} ({total} pages)")
