"""Markdown -> HTML -> PDF (headless Edge)."""
from pathlib import Path
import subprocess

import markdown

HERE = Path(__file__).resolve().parent
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
CSS = """
@page { size: A4; margin: 14mm 12mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10pt; line-height: 1.35; color: #222; }
h1 { font-size: 17pt; color: #3E2723; margin: 0 0 6pt; }
h2 { font-size: 12.5pt; color: #4E342E; border-bottom: 1px solid #BCAAA4; padding-bottom: 2pt; margin: 12pt 0 5pt; }
h3 { font-size: 10.5pt; color: #4E342E; margin: 10pt 0 3pt; }
table { border-collapse: collapse; width: 100%; font-size: 8pt; margin: 5pt 0 8pt; }
th, td { border: 1px solid #D7CCC8; padding: 2pt 3.5pt; vertical-align: top; text-align: left; }
th { background: #EFEBE9; }
img { max-width: 100%; display: block; margin: 5pt auto; page-break-inside: avoid; }
code { font-size: 8pt; background: #F5F5F5; padding: 0 2pt; }
"""

body = markdown.markdown(
    (HERE / "raport-koncowy.md").read_text(encoding="utf-8"),
    extensions=["tables", "sane_lists"],
)
html = HERE / "raport-koncowy.html"
html.write_text(
    f'<!doctype html><html lang="pl"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>',
    encoding="utf-8",
)
pdf = HERE / "raport-koncowy.pdf"
pdf.unlink(missing_ok=True)
subprocess.run(
    [str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", html.as_uri()],
    capture_output=True,
    timeout=180,
)
html.unlink(missing_ok=True)
assert pdf.exists(), "Edge did not produce PDF"
print(f"{pdf.name}: {pdf.stat().st_size / 1024:.0f} KB")
