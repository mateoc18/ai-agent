"""Rank internships by how well they match the keywords in profile.yaml."""

import re

TITLE_WEIGHT = 3
LOCATION_BONUS = 2


def _contains(text: str, phrase: str) -> bool:
    return re.search(r"\b" + re.escape(phrase.lower()) + r"\b", text) is not None


def score_job(title: str, description: str, location: str, profile: dict) -> tuple[int, list[str]]:
    """Return (score, matched keywords). Score -1 means an exclude word matched."""
    title_l = title.lower()
    desc_l = description.lower()

    for word in profile.get("exclude", []):
        if _contains(title_l, word):
            return -1, []

    score = 0
    matched = []
    for keyword, weight in profile.get("keywords", {}).items():
        weight = int(weight)
        if _contains(title_l, keyword):
            score += weight * TITLE_WEIGHT
            matched.append(keyword)
        elif _contains(desc_l, keyword):
            score += weight
            matched.append(keyword)

    loc_l = location.lower()
    if any(_contains(loc_l, place) for place in profile.get("locations", [])):
        score += LOCATION_BONUS

    return score, matched
