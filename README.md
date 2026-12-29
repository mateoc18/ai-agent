# ai-agent: internship application helper

Finds internships on company career pages, ranks them by how well they fit you,
drafts a cover letter, and opens the application **pre-filled** in a browser.
**You** check it, answer the company's own questions, and press Submit.

## Setup (once)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
Copy-Item profile.example.yaml profile.yaml
```

Then:

1. Fill in `profile.yaml` with your details and the keywords you care about.
2. Put your resume in this folder as `resume.pdf`.
3. Edit `templates/cover_letter.txt` so it sounds like you.
4. Add companies to `companies.yaml`.

`profile.yaml`, your resume, `data/` and `output/` are in `.gitignore`, so they never go to GitHub.

## Daily use

```powershell
.\.venv\Scripts\python.exe -m agent find          # search for new internships
.\.venv\Scripts\python.exe -m agent list          # best matches first, with a # for each
.\.venv\Scripts\python.exe -m agent show 12       # read internship #12
.\.venv\Scripts\python.exe -m agent apply 12      # opens the form pre-filled; you submit
.\.venv\Scripts\python.exe -m agent status 12 interview
```

### Automatic daily search

A Windows scheduled task named **Internship Agent - Daily Search** runs
`scripts/daily_find.py` at 9:00am and every hour after that. The first start after 9:00am
does the day's search and the rest do nothing, so if the PC is asleep at 9 the search
runs within about an hour of it waking up. It runs with no window and writes what it
found to `data/find.log`. To search again the same day, use `find`.
Run `list` to see new matches.

```powershell
Start-ScheduledTask -TaskName 'Internship Agent - Daily Search'        # start today's search now
Disable-ScheduledTask -TaskName 'Internship Agent - Daily Search'      # pause it
Unregister-ScheduledTask -TaskName 'Internship Agent - Daily Search'   # remove it
```

Other commands:

- `draft 12`: write a cover letter to `output/cover_letters/` without opening the form.
- `list --all`: include low scores, skipped, rejected, and ones that don't fit you, with the reason.
- `add URL --company X --title "..." [--description "..."]`: track a listing from
  LinkedIn, Indeed or Handshake. Those sites block bots, so the agent only tracks
  them; `apply` opens the link and you apply there yourself.
- `status 12 skipped`: hide one you're not interested in.

## Application tracker spreadsheet

`Application Tracker.xlsx` lists every application, including ones made outside the agent.
Edit it in Excel, or from the command line while it's closed:

```powershell
.\.venv\Scripts\python.exe scripts\tracker_sheet.py add --company Acme --role "Security Intern"
.\.venv\Scripts\python.exe scripts\tracker_sheet.py update Acme --status Interview
.\.venv\Scripts\python.exe scripts\tracker_sheet.py list
```

The spreadsheet stays on your PC; it's never pushed to GitHub.

## How it works

| File | What it does |
| --- | --- |
| `agent/sources.py` | Pulls postings from the public Greenhouse and Lever job-board APIs and keeps only internships |
| `agent/scoring.py` | Scores each posting with your keywords (title matches count 3x) plus a location bonus |
| `agent/eligibility.py` | Hides internships that want a different graduation date or degree than the ones in `profile.yaml` |
| `agent/tracker.py` | Saves everything and its status in `data/jobs.db` |
| `agent/cover_letter.py` | Fills in `templates/cover_letter.txt` |
| `agent/apply.py` | Opens the form in Chromium, fills in the standard fields, and waits for you |
