"""Command line for the internship agent.

  python -m agent find                 search all companies for internships
  python -m agent list [--all]         show internships, best matches first
  python -m agent show 12              full details of internship #12
  python -m agent add URL --company X --title "..."   track a LinkedIn/Indeed/Handshake link
  python -m agent draft 12             write a cover letter for #12
  python -m agent apply 12             open #12's form pre-filled; you review and press Submit
  python -m agent status 12 applied    update status (new, drafted, applied, interview, offer, rejected, skipped)
"""

import argparse
import hashlib
import textwrap

from . import cover_letter, tracker
from .config import load_companies, load_profile
from .scoring import score_job
from .sources import Job, fetch_all


def cmd_find(args):
    profile = load_profile()
    print("Searching company job boards...")
    jobs = fetch_all(load_companies())
    conn = tracker.connect()
    new = 0
    for job in jobs:
        score, matched = score_job(job.title, job.description, job.location, profile)
        if tracker.upsert(conn, job, score, matched):
            new += 1
    conn.commit()
    print(f"\nFound {len(jobs)} internship(s), {new} new. Run `python -m agent list` to see the best matches.")


def cmd_list(args):
    profile = load_profile()
    conn = tracker.connect()
    query = "SELECT * FROM jobs"
    params = []
    if not args.all:
        query += " WHERE score >= ? AND status NOT IN ('skipped', 'rejected')"
        params.append(profile["min_score"])
    query += " ORDER BY score DESC, found_at DESC LIMIT ?"
    params.append(args.limit)
    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("Nothing to show. Run `python -m agent find` first, or try `list --all`.")
        return
    print(f"{'#':>4}  {'score':>5}  {'status':<9}  {'company':<12}  {'title':<45}  location")
    for r in rows:
        print(f"{r['num']:>4}  {r['score']:>5}  {r['status']:<9}  {r['company'][:12]:<12}  "
              f"{r['title'][:45]:<45}  {(r['location'] or '')[:30]}")


def cmd_show(args):
    conn = tracker.connect()
    r = tracker.get(conn, args.num)
    print(f"#{r['num']}  {r['title']}  @ {r['company']}")
    print(f"Location: {r['location']}")
    print(f"Score:    {r['score']}  (matched: {r['matched'] or 'nothing'})")
    print(f"Status:   {r['status']}  {r['notes']}")
    print(f"Posting:  {r['url']}")
    print(f"Apply:    {r['apply_url']}\n")
    print(textwrap.shorten(r["description"] or "", 1500, placeholder=" ..."))


def cmd_add(args):
    profile = load_profile()
    desc = args.description or ""
    job = Job(
        id="manual:" + hashlib.sha1(args.url.encode()).hexdigest()[:12],
        source="manual",
        company=args.company,
        title=args.title,
        location=args.location or "",
        url=args.url,
        apply_url=args.url,
        description=desc,
    )
    score, matched = score_job(job.title, desc, job.location, profile)
    conn = tracker.connect()
    added = tracker.upsert(conn, job, score, matched)
    conn.commit()
    num = conn.execute("SELECT num FROM jobs WHERE id = ?", (job.id,)).fetchone()["num"]
    print(f"{'Added' if added else 'Updated'} #{num}: {job.title} @ {job.company} (score {score})")


def cmd_draft(args):
    profile = load_profile()
    conn = tracker.connect()
    job = tracker.get(conn, args.num)
    path = cover_letter.save(job, cover_letter.draft(job, profile))
    pdf = cover_letter.save_pdf(path, profile)
    if job["status"] == "new":
        tracker.set_status(conn, args.num, "drafted")
    print(f"Cover letter saved to {path}\n"
          f"PDF version:          {pdf}\n"
          "Edit the .txt if you like - `apply` uses your edited version and remakes the PDF from it.")


def cmd_apply(args):
    from .apply import open_application  # imported here so other commands don't need Playwright

    profile = load_profile()
    conn = tracker.connect()
    job = tracker.get(conn, args.num)
    # Keep a letter you already drafted (and maybe edited); only write a new one if there's none.
    letter_path = cover_letter.path_for(job)
    if letter_path.exists():
        print(f"Using your existing cover letter: {letter_path}")
    else:
        cover_letter.save(job, cover_letter.draft(job, profile))
    letter_pdf = cover_letter.save_pdf(letter_path, profile)
    submitted = open_application(job, profile, letter_path, letter_pdf)
    if submitted:
        tracker.set_status(conn, args.num, "applied")
        print(f"Marked #{args.num} as applied.")
    elif job["status"] == "new":
        tracker.set_status(conn, args.num, "drafted")


def cmd_status(args):
    conn = tracker.connect()
    tracker.set_status(conn, args.num, args.status, args.note or "")
    print(f"#{args.num} is now '{args.status}'.")


def main():
    p = argparse.ArgumentParser(prog="python -m agent", description="Internship application helper")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("find", help="search company job boards").set_defaults(func=cmd_find)

    s = sub.add_parser("list", help="show best-matching internships")
    s.add_argument("--all", action="store_true", help="include low scores, skipped and rejected")
    s.add_argument("--limit", type=int, default=40)
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("show", help="show one internship")
    s.add_argument("num", type=int)
    s.set_defaults(func=cmd_show)

    s = sub.add_parser("add", help="track a link from LinkedIn, Indeed, Handshake, etc.")
    s.add_argument("url")
    s.add_argument("--company", required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--location")
    s.add_argument("--description", help="paste the job description to improve the score")
    s.set_defaults(func=cmd_add)

    s = sub.add_parser("draft", help="write a cover letter")
    s.add_argument("num", type=int)
    s.set_defaults(func=cmd_draft)

    s = sub.add_parser("apply", help="open the application pre-filled for you to submit")
    s.add_argument("num", type=int)
    s.set_defaults(func=cmd_apply)

    s = sub.add_parser("status", help="update an application's status")
    s.add_argument("num", type=int)
    s.add_argument("status", choices=tracker.STATUSES)
    s.add_argument("--note")
    s.set_defaults(func=cmd_status)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
