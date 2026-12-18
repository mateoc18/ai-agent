"""Fetch internship postings from Greenhouse and Lever public job-board APIs.

Both APIs are public and meant for this: no login or scraping needed.
"""

import html
import re
from dataclasses import dataclass

import requests

TIMEOUT = 30
HEADERS = {"User-Agent": "internship-agent/0.1"}

# Matches "Intern", "Internship", "Interns", "Co-op", "Coop" - but not "Internal" or "International".
INTERN_RE = re.compile(r"\b(intern|interns|internship|internships|co-?op)\b", re.IGNORECASE)


@dataclass
class Job:
    id: str            # unique, e.g. "greenhouse:stripe:12345"
    source: str        # greenhouse | lever | manual
    company: str
    title: str
    location: str
    url: str           # posting page
    apply_url: str     # application form
    description: str   # plain text


def is_internship(title: str) -> bool:
    return bool(INTERN_RE.search(title))


def html_to_text(raw: str) -> str:
    """Greenhouse sends HTML that is itself HTML-escaped. Turn it into plain text."""
    text = html.unescape(html.unescape(raw or ""))
    text = re.sub(r"<(br|/p|/li|/div|/h\d)[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def fetch_greenhouse(board: str) -> list[Job]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    jobs = []
    for j in resp.json().get("jobs", []):
        title = j.get("title", "")
        if not is_internship(title):
            continue
        posting = j.get("absolute_url") or f"https://job-boards.greenhouse.io/{board}/jobs/{j['id']}"
        jobs.append(Job(
            id=f"greenhouse:{board}:{j['id']}",
            source="greenhouse",
            company=board,
            title=title,
            location=(j.get("location") or {}).get("name", ""),
            url=posting,
            # Greenhouse's own hosted form; works even when absolute_url points at the company's site.
            apply_url=f"https://job-boards.greenhouse.io/embed/job_app?for={board}&token={j['id']}",
            description=html_to_text(j.get("content", "")),
        ))
    return jobs


def fetch_lever(board: str) -> list[Job]:
    url = f"https://api.lever.co/v0/postings/{board}?mode=json"
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    jobs = []
    for j in resp.json():
        title = j.get("text", "")
        if not is_internship(title):
            continue
        cats = j.get("categories") or {}
        lists = "\n".join(
            f"{item.get('text', '')}\n{html_to_text(item.get('content', ''))}" for item in j.get("lists", [])
        )
        jobs.append(Job(
            id=f"lever:{board}:{j['id']}",
            source="lever",
            company=board,
            title=title,
            location=cats.get("location", "") or "",
            url=j.get("hostedUrl", ""),
            apply_url=j.get("applyUrl") or (j.get("hostedUrl", "") + "/apply"),
            description=(j.get("descriptionPlain", "") + "\n\n" + lists).strip(),
        ))
    return jobs


def fetch_all(companies: dict, log=print) -> list[Job]:
    jobs: list[Job] = []
    for source, fetch in (("greenhouse", fetch_greenhouse), ("lever", fetch_lever)):
        for board in companies.get(source, []):
            try:
                found = fetch(board)
                log(f"  {source:<10} {board:<15} {len(found)} internship(s)")
                jobs.extend(found)
            except requests.RequestException as e:
                log(f"  {source:<10} {board:<15} FAILED ({e.__class__.__name__}) - check the board name")
    return jobs
