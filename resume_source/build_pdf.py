"""Turn resume_source/resume.html into a PDF. Usage: python resume_source/build_pdf.py OUTPUT.pdf"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

src = Path(__file__).resolve().parent / "resume.html"
out = Path(sys.argv[1]).resolve()
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.goto(src.as_uri())
    page.pdf(path=str(out), format="Letter", prefer_css_page_size=True, print_background=True)
    browser.close()
print(out)
