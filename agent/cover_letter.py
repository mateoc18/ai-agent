"""Fill in templates/cover_letter.txt for a specific internship.

Edit the template to sound like you. Available placeholders:
  $company $title $location $first_name $last_name $email $phone
  $school $major $graduation $linkedin $github $website $skills_sentence
"""

import re
from string import Template

from .config import OUTPUT_DIR, ROOT

TEMPLATE_PATH = ROOT / "templates" / "cover_letter.txt"


def _pretty_company(board: str) -> str:
    return board.replace("-", " ").title()


# Keywords that read badly as "a focus on ..." are left out of the sentence.
_SKIP = {"engineer", "intern", "internship"}
# How keywords are written in the letter (anything not listed stays as is).
_DISPLAY = {"ai": "AI", "aws": "AWS", "sql": "SQL", "ctf": "CTF", "java": "Java",
            "python": "Python", "linux": "Linux"}


def _skills_sentence(matched: list[str]) -> str:
    matched = [_DISPLAY.get(m.lower(), m) for m in matched if m.lower() not in _SKIP]
    if not matched:
        return "This role lines up well with the coursework and projects I have been focusing on."
    skills = matched[:4]
    if len(skills) == 1:
        listed = skills[0]
    else:
        listed = ", ".join(skills[:-1]) + " and " + skills[-1]
    return f"The role's focus on {listed} matches what I have been building and studying."


def draft(job, profile: dict) -> str:
    matched = [m.strip() for m in (job["matched"] or "").split(",") if m.strip()]
    values = {k: str(v) for k, v in profile.items() if isinstance(v, (str, int, float))}
    values.update(
        company=_pretty_company(job["company"]),
        title=job["title"],
        location=job["location"] or "",
        skills_sentence=_skills_sentence(matched),
    )
    template = Template(TEMPLATE_PATH.read_text(encoding="utf-8"))
    return template.safe_substitute(values)


def path_for(job):
    """Where this internship's cover letter (.txt) is kept. The PDF sits next to it."""
    folder = OUTPUT_DIR / "cover_letters"
    folder.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9]+", "-", f"{job['num']}-{job['company']}-{job['title']}").strip("-")
    return folder / f"{safe[:80]}.txt"


def save(job, text: str):
    path = path_for(job)
    path.write_text(text, encoding="utf-8")
    return path


def save_pdf(txt_path, profile: dict):
    """Make the PDF version of a saved letter, so edits to the .txt carry over."""
    from .letter_pdf import build  # imported here so other commands don't need Playwright

    return build(txt_path.read_text(encoding="utf-8"), profile, txt_path.with_suffix(".pdf"))
