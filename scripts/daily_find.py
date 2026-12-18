"""Run `find` with no console window and append the output to data/find.log.

Windows Task Scheduler runs this every morning with pythonw.exe (see README).
"""

import sys
import traceback
from argparse import Namespace
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent.__main__ import cmd_find  # noqa: E402

log_path = ROOT / "data" / "find.log"
log_path.parent.mkdir(exist_ok=True)

with log_path.open("a", encoding="utf-8") as log:
    sys.stdout = sys.stderr = log
    print(f"\n===== {datetime.now():%Y-%m-%d %H:%M} =====")
    try:
        cmd_find(Namespace())
    except BaseException:
        traceback.print_exc()
        raise
