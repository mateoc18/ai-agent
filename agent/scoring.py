"""Rank internships by how well they match the keywords in profile.yaml."""

import re

TITLE_WEIGHT = 3
DEFAULT_LOCATION_BONUS = 2

US_STATE_CODES = (
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND "
    "OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC"
).split()
US_STATE_CODE_RE = re.compile(r",\s*(" + "|".join(US_STATE_CODES) + r")\b")

US_TERMS = [
    "united states", "usa", "u.s.", "us", "d.c.",
    # states
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut", "delaware",
    "florida", "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky",
    "louisiana", "maine", "maryland", "massachusetts", "michigan", "minnesota", "mississippi", "missouri",
    "montana", "nebraska", "nevada", "new hampshire", "new jersey", "new mexico", "north carolina",
    "north dakota", "ohio", "oklahoma", "oregon", "pennsylvania", "rhode island", "south carolina",
    "south dakota", "tennessee", "texas", "utah", "vermont", "virginia", "washington", "west virginia",
    "wisconsin", "wyoming",
    # big tech cities that often appear without a state
    "new york", "nyc", "san francisco", "seattle", "chicago", "boston", "austin", "los angeles", "denver",
    "atlanta", "pittsburgh", "palo alto", "menlo park", "mountain view", "san jose", "sunnyvale",
    "san mateo", "bellevue", "philadelphia", "miami", "dallas", "houston", "san diego", "portland",
]

NON_US_TERMS = [
    "canada", "toronto", "vancouver", "montreal", "london", "england", "united kingdom", "uk", "ireland",
    "dublin", "france", "paris", "germany", "berlin", "munich", "spain", "madrid", "barcelona", "italy",
    "milan", "netherlands", "amsterdam", "denmark", "aarhus", "copenhagen", "serbia", "belgrade",
    "romania", "bucharest", "poland", "warsaw", "switzerland", "zurich", "sweden", "stockholm",
    "singapore", "india", "bangalore", "bengaluru", "hyderabad", "japan", "tokyo", "korea", "seoul",
    "china", "hong kong", "taiwan", "australia", "sydney", "melbourne", "mexico", "brazil", "israel",
    "tel aviv", "philippines", "emea", "apac", "latam",
]


def _contains(text: str, phrase: str) -> bool:
    """Whole-word, case-insensitive match. Works for phrases ending in '.' like 'd.c.'."""
    return re.search(r"(?<!\w)" + re.escape(phrase.lower()) + r"(?!\w)", text.lower()) is not None


def is_us(location: str) -> bool | None:
    """True if any listed location is in the US, False if it's clearly only outside the US,
    None if we can't tell (e.g. 'In-Office' or empty)."""
    if not location.strip():
        return None
    if US_STATE_CODE_RE.search(location) or any(_contains(location, t) for t in US_TERMS):
        return True
    if any(_contains(location, t) for t in NON_US_TERMS):
        return False
    return None


def score_job(title: str, description: str, location: str, profile: dict) -> tuple[int, list[str]]:
    """Return (score, matched keywords). Score -1 means the posting is filtered out
    (an exclude word matched, or it's outside the US when us_only is on)."""
    for word in profile.get("exclude", []):
        if _contains(title, word):
            return -1, []

    if profile.get("us_only") and is_us(location) is False:
        return -1, []

    score = 0
    matched = []
    for keyword, weight in profile.get("keywords", {}).items():
        weight = int(weight)
        if _contains(title, keyword):
            score += weight * TITLE_WEIGHT
            matched.append(keyword)
        elif _contains(description, keyword):
            score += weight
            matched.append(keyword)

    if any(_contains(location, place) for place in profile.get("locations", [])):
        score += int(profile.get("location_bonus", DEFAULT_LOCATION_BONUS))

    return score, matched
