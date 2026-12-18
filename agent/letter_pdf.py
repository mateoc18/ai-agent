"""Turn a plain-text cover letter into a one-page PDF with a resume-style header.

Uses Playwright's Chromium (already installed for `apply`) to print simple HTML.
"""

import html
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

STYLE = """
  @page { size: Letter; margin: 0.9in 1in; }
  body { font-family: "Times New Roman", Times, serif; font-size: 11.5pt; line-height: 1.35; color: #000; margin: 0; }
  h1 { font-size: 20pt; text-align: center; margin: 0; }
  .contact { text-align: center; font-size: 10pt; margin: 2pt 0 0; padding-bottom: 4pt; border-bottom: 1px solid #000; }
  .date { margin: 16pt 0 14pt; }
  p { margin: 0 0 10pt; }
"""


def _short(url: str) -> str:
    return url.replace("https://", "").replace("http://", "").replace("www.", "").rstrip("/")


def _html(text: str, profile: dict) -> str:
    name = f"{profile.get('first_name', '')} {profile.get('last_name', '')}".strip()
    contact = [profile.get("email"), profile.get("phone"),
               _short(profile.get("linkedin") or ""), _short(profile.get("github") or "")]
    contact_line = " | ".join(html.escape(str(c)) for c in contact if c)

    # The header already shows the contact details, so drop the template's contact line at the end.
    lines = text.rstrip().splitlines()
    email = str(profile.get("email") or "")
    if email and lines and email in lines[-1]:
        lines = lines[:-1]

    paragraphs = "\n".join(lines).split("\n\n")
    body = "\n".join(
        "<p>" + "<br>".join(html.escape(line) for line in para.strip().splitlines()) + "</p>"
        for para in paragraphs if para.strip()
    )
    today = date.today()
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{STYLE}</style></head><body>"
            f"<h1>{html.escape(name)}</h1><p class='contact'>{contact_line}</p>"
            f"<p class='date'>{today:%B} {today.day}, {today.year}</p>{body}</body></html>")


def build(text: str, profile: dict, out_path: Path) -> Path:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_content(_html(text, profile), wait_until="load")
        page.pdf(path=str(out_path), format="Letter", prefer_css_page_size=True, print_background=True)
        browser.close()
    return out_path
