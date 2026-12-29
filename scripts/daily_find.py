"""Run `find` once a day with no console window and append the output to data/find.log.

Windows Task Scheduler starts this with pythonw.exe at 9:00am and every hour after
that (see README). The hourly starts are there because the PC is often asleep at 9:
the first start after 9:00am does the search, and the rest exit straight away.
"""

import sys
import time
import traceback
from argparse import Namespace
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import requests  # noqa: E402

from agent.__main__ import cmd_find  # noqa: E402

START_HOUR = 9
DATA = ROOT / "data"
LOG_PATH = DATA / "find.log"
STAMP_PATH = DATA / "last_find.txt"  # date of the last completed search


def due(now: datetime) -> bool:
    if now.hour < START_HOUR:
        return False
    done = STAMP_PATH.read_text(encoding="utf-8").strip() if STAMP_PATH.exists() else ""
    return done != f"{now:%Y-%m-%d}"


def wait_for_network(tries: int = 10, pause: int = 30) -> bool:
    """Wi-Fi can take a moment to reconnect after the PC wakes up."""
    for attempt in range(tries):
        try:
            requests.head("https://boards-api.greenhouse.io", timeout=10)
            return True
        except requests.RequestException:
            if attempt < tries - 1:
                time.sleep(pause)
    return False


def main() -> None:
    now = datetime.now()
    DATA.mkdir(exist_ok=True)
    if not due(now):
        return
    with LOG_PATH.open("a", encoding="utf-8") as log:
        sys.stdout = sys.stderr = log
        print(f"\n===== {now:%Y-%m-%d %H:%M} =====")
        if not wait_for_network():
            print("No internet connection - will try again within the hour.")
            return
        try:
            cmd_find(Namespace())
        except BaseException:
            traceback.print_exc()
            raise
        STAMP_PATH.write_text(f"{now:%Y-%m-%d}", encoding="utf-8")


if __name__ == "__main__":
    main()
