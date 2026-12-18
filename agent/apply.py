"""Open an application in a real browser window and pre-fill the standard fields.

The agent never presses Submit. You check everything, answer the company's own
questions, complete any CAPTCHA, and submit yourself. When you close the window,
the agent asks whether you submitted (or notices the confirmation page on its own).
"""

from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from .config import ROOT

# Words in the URL after a successful submit.
CONFIRMATION_HINTS = ("confirmation", "/thanks", "thank_you", "thank-you")


def _fill(page, selectors: list[str], value: str, filled: list[str], label: str) -> None:
    if not value:
        return
    for sel in selectors:
        loc = page.locator(sel)
        try:
            if loc.count() and loc.first.is_visible():
                loc.first.fill(str(value))
                filled.append(label)
                return
        except PlaywrightError:
            continue


def _upload(page, selectors: list[str], path: Path | None, filled: list[str], label: str) -> None:
    if not path or not path.exists():
        return
    for sel in selectors:
        loc = page.locator(sel)
        try:
            if loc.count():
                loc.first.set_input_files(str(path))
                filled.append(label)
                return
        except PlaywrightError:
            continue


def _fill_greenhouse(page, p: dict, resume: Path | None, letter: Path, filled: list[str]) -> None:
    _fill(page, ["#first_name"], p.get("first_name"), filled, "first name")
    _fill(page, ["#last_name"], p.get("last_name"), filled, "last name")
    _fill(page, ["#email"], p.get("email"), filled, "email")
    _fill(page, ["#phone"], p.get("phone"), filled, "phone")
    _fill(page, ["input[aria-label*='LinkedIn' i]"], p.get("linkedin"), filled, "LinkedIn")
    _fill(page, ["input[aria-label*='GitHub' i]"], p.get("github"), filled, "GitHub")
    _fill(page, ["input[aria-label*='Website' i]"], p.get("website") or p.get("github"), filled, "website")
    _upload(page, ["input[type=file]#resume", "input[type=file][id*='resume']"], resume, filled, "resume")
    _upload(page, ["input[type=file]#cover_letter", "input[type=file][id*='cover']"], letter, filled, "cover letter")


def _fill_lever(page, p: dict, resume: Path | None, letter: Path, filled: list[str]) -> None:
    full_name = f"{p.get('first_name', '')} {p.get('last_name', '')}".strip()
    _upload(page, ["input[type=file][name=resume]"], resume, filled, "resume")
    # Lever reads the resume and may overwrite fields, so give it a moment before typing.
    page.wait_for_timeout(2000)
    _fill(page, ["input[name=name]"], full_name, filled, "name")
    _fill(page, ["input[name=email]"], p.get("email"), filled, "email")
    _fill(page, ["input[name=phone]"], p.get("phone"), filled, "phone")
    _fill(page, ["input[name=org]"], p.get("school"), filled, "school (as current company)")
    _fill(page, ["input[name='urls[LinkedIn]']"], p.get("linkedin"), filled, "LinkedIn")
    _fill(page, ["input[name='urls[GitHub]']"], p.get("github"), filled, "GitHub")
    _fill(page, ["input[name='urls[Portfolio]']"], p.get("website"), filled, "portfolio")
    _fill(page, ["textarea[name=comments]"], letter.read_text(encoding="utf-8"), filled, "cover letter")


def open_application(job, profile: dict, letter_path: Path, letter_pdf: Path | None = None) -> bool:
    """Open the form, pre-fill it, wait for you to close the window. Returns True if submitted.

    Greenhouse gets the PDF cover letter as an upload; Lever gets the text pasted in.
    """
    resume = (ROOT / profile["resume"]) if profile.get("resume") else None
    if resume and not resume.exists():
        print(f"Note: resume not found at {resume} - it won't be attached.")
        resume = None

    print(f"\nOpening #{job['num']}: {job['title']} @ {job['company']}")
    print(f"Cover letter: {letter_pdf or letter_path}")

    seen_urls: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False)
        page = browser.new_page(viewport=None)
        page.on("framenavigated", lambda frame: seen_urls.append(frame.url))
        page.goto(job["apply_url"], wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2500)

        filled: list[str] = []
        if job["source"] == "greenhouse":
            _fill_greenhouse(page, profile, resume, letter_pdf or letter_path, filled)
        elif job["source"] == "lever":
            _fill_lever(page, profile, resume, letter_path, filled)

        if filled:
            print(f"Filled in: {', '.join(filled)}")
        else:
            print("This site isn't one the agent knows how to fill, so fill it in yourself.")
        print("\nNow, in the browser window:\n"
              "  1. Check every filled-in field\n"
              "  2. Answer the company's own questions\n"
              "  3. Press Submit yourself\n"
              "  4. Close the browser window when you're done\n")

        while not page.is_closed() and browser.is_connected():
            try:
                page.wait_for_timeout(500)
            except PlaywrightError:
                break
        try:
            browser.close()
        except PlaywrightError:
            pass

    if any(h in url.lower() for url in seen_urls for h in CONFIRMATION_HINTS):
        print("Saw the confirmation page - looks like it was submitted.")
        return True
    answer = input("Did you submit the application? [y/N] ").strip().lower()
    return answer in ("y", "yes")
