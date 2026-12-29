"""Spot internships you can't apply to: wrong graduation date or wrong degree level.

Postings are free text, so this only reports a problem when the wording is clear.
If a posting says nothing, or says something this doesn't recognize, it counts as a fit.
"""

import re

MONTHS = {m: i for i, m in enumerate(
    "january february march april may june july august september october november december".split(), 1)}
# First and last month each season can mean in a graduation date.
SEASONS = {"spring": (1, 6), "summer": (5, 8), "fall": (8, 12), "autumn": (8, 12), "winter": (1, 12)}

_WHEN = "|".join([*MONTHS, *SEASONS])
DATE_RE = re.compile(rf"\b({_WHEN})(?:\s+of)?,?\s+(20\d\d)\b", re.I)
YEAR_RE = re.compile(r"\b(20\d\d)\b")
GRADUATE_RE = re.compile(r"\bgraduat(?:e|es|ing|ion)\b", re.I)
OPEN_ENDED_RE = re.compile(r"\bor (?:later|after|beyond)\b|\bonwards?\b", re.I)
RISING_SENIOR_RE = re.compile(r"\brising senior\b[^.]{0,30}?\b(20\d\d)\b", re.I)

UNDERGRAD_RE = re.compile(r"(?i:bachelor|undergrad|degree-seeking)|\bB\.S\.|\bBS\b")
ADVANCED_RE = re.compile(
    r"(?i:\bmaster['\u2019]?s\b|\bph\.?\s?d\b|\bdoctorate\b|\bMBA\b|\blaw school\b|\bjuris doctor"
    r"|(?<!under)\bgraduate (?:degree|program|student))|\bM\.S\.|(?<![\w-])MS(?![\w-])|\b[123]L\b")
# The line has to be about what the applicant is studying, not just mention a PhD.
STUDYING_RE = re.compile(
    r"\b(?:pursuing|pursuit of|enrolled|enrollment|working towards?|(?:last|final) year"
    r"|current\b.{0,20}\bstudent|currently an?|seeking phd|graduate (?:in|between)|student at)\b", re.I)
HIGH_SCHOOL_RE = re.compile(r"\b(?:for|enrolled in) (?:current |exceptional )*high school\b", re.I)


def _pretty(when: tuple[int, int]) -> str:
    year, month = when
    return f"{list(MONTHS)[month - 1][:3].title()} {year}"


def _span(when: str, year: str) -> tuple[tuple[int, int], tuple[int, int]]:
    """'spring', '2028' -> ((2028, 1), (2028, 6)): the earliest and latest month it can mean."""
    when = when.lower()
    first, last = SEASONS.get(when) or (MONTHS[when], MONTHS[when])
    return (int(year), first), (int(year), last)


def _graduation_window(line: str):
    """(earliest, latest) graduation the line accepts. latest is None for 'or later'."""
    rising = RISING_SENIOR_RE.search(line)
    if rising:
        year = int(rising.group(1)) + 1
        return (year, 1), (year, 8)
    for word in GRADUATE_RE.finditer(line):
        text = line[word.end():word.end() + 120]
        spans = [_span(*m.groups()) for m in DATE_RE.finditer(text)]
        if not spans:
            spans = [((int(y), 1), (int(y), 12)) for y in YEAR_RE.findall(text)]
        if spans:
            latest = None if OPEN_ENDED_RE.search(text) else max(s[1] for s in spans)
            return min(s[0] for s in spans), latest
    return None


def _your_graduation(profile: dict):
    m = DATE_RE.search(str(profile.get("graduation") or ""))
    return _span(*m.groups()) if m else None


def problems(title: str, description: str, profile: dict) -> list[str]:
    """Reasons this internship isn't open to you. Empty means nothing ruled it out."""
    lines = [line.strip() for line in [title, *(description or "").splitlines()] if line.strip()]
    found = []

    if any(HIGH_SCHOOL_RE.search(line) for line in lines):
        found.append("for high school students")

    yours = _your_graduation(profile)
    windows = [w for w in map(_graduation_window, lines) if w]
    if yours and windows:
        def accepts(window):
            earliest, latest = window
            return yours[1] >= earliest and (latest is None or yours[0] <= latest)

        if not any(accepts(w) for w in windows):
            earliest, latest = windows[0]
            if latest and yours[0] > latest:
                found.append(f"wants graduation by {_pretty(latest)}")
            else:
                found.append(f"wants graduation {_pretty(earliest)} or later")

    if str(profile.get("degree") or "bachelor").lower().startswith("bachelor"):
        studying = [line for line in lines if STUDYING_RE.search(line)]
        if (any(ADVANCED_RE.search(line) for line in studying)
                and not any(UNDERGRAD_RE.search(line) for line in studying)):
            found.append("for graduate students (Master's, PhD, MBA or law)")

    return found
