"""Add and update applications in "Application Tracker.xlsx".

  python scripts/tracker_sheet.py add --company Acme --role "Security Intern" --location "Reston, VA"
  python scripts/tracker_sheet.py update Acme --status Interview --next "Call with recruiter" --next-date 2027-01-12
  python scripts/tracker_sheet.py list

The spreadsheet is yours to edit by hand too; this only touches the cells it's told to.
Close it in Excel first, or it can't be saved.
"""

import argparse
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

PATH = Path(__file__).resolve().parent.parent / "Application Tracker.xlsx"
SHEET, TABLE = "Applications", "Applications"
LAST_ROW = 1000  # drop-downs and colors are set up this far down

# option name -> (column header, width)
COLUMNS = {
    "company": ("Company", 18), "role": ("Role", 40), "location": ("Location", 26),
    "status": ("Status", 15), "applied": ("Date Applied", 14), "next": ("Next Step", 30),
    "next_date": ("Next Step Date", 16), "pay": ("Pay", 14), "contact": ("Contact", 24),
    "link": ("Link", 14), "notes": ("Notes", 48),
}
DATES = ("applied", "next_date")
STATUSES = {  # name -> cell color
    "To apply": "FFF2CC", "Applied": "DDEBF7", "Assessment": "E4DFEC", "Interview": "FCE4D6",
    "Offer": "C6E0B4", "Rejected": "E7E6E6", "Withdrawn": "E7E6E6",
}
FONT = "Arial"
KEYS = list(COLUMNS)


def _col(key: str) -> int:
    return KEYS.index(key) + 1


def _letter(key: str) -> str:
    return chr(ord("A") + KEYS.index(key))


def create() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    for key, (header, width) in COLUMNS.items():
        cell = ws.cell(1, _col(key), header)
        cell.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3864")
        cell.alignment = Alignment(vertical="center")
        ws.column_dimensions[_letter(key)].width = width
    ws.row_dimensions[1].height = 22
    ws.freeze_panes = "B2"
    table = Table(displayName=TABLE, ref=f"A1:{_letter(KEYS[-1])}2")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
    ws.add_table(table)

    s = _letter("status")
    choices = DataValidation(type="list", formula1='"' + ",".join(STATUSES) + '"', allow_blank=True)
    choices.error, choices.errorTitle = "Pick a status from the list.", "Status"
    choices.add(f"{s}2:{s}{LAST_ROW}")
    ws.add_data_validation(choices)
    for name, color in STATUSES.items():
        ws.conditional_formatting.add(f"{s}2:{s}{LAST_ROW}", FormulaRule(
            formula=[f'${s}2="{name}"'], fill=PatternFill("solid", bgColor=color)))
    # A next step that's due within a week (or overdue) turns red.
    d = _letter("next_date")
    ws.conditional_formatting.add(f"{d}2:{d}{LAST_ROW}", FormulaRule(
        formula=[f'AND(ISNUMBER(${d}2),${d}2<=TODAY()+7,${s}2<>"Rejected",${s}2<>"Withdrawn")'],
        font=Font(bold=True, color="C00000")))
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    _summary(wb.create_sheet("Summary"))
    wb.calculation.fullCalcOnLoad = True
    wb.save(PATH)


def _summary(ws) -> None:
    rng = {k: f"{SHEET}!${_letter(k)}$2:${_letter(k)}${LAST_ROW}" for k in ("company", "status", "next_date")}
    line = Border(bottom=Side(style="thin", color="BFBFBF"))
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 34, 12
    ws["A1"] = "Application summary"
    ws["A1"].font = Font(name=FONT, size=14, bold=True)
    rows = [(name, f'=COUNTIF({rng["status"]},A{r})') for r, name in enumerate(STATUSES, 3)]
    end = 2 + len(rows)
    rows += [
        ("Total tracked", f"=SUM(B3:B{end})"),
        ("Submitted", f"=B{end + 1}-B3"),
        ("Next steps due in 7 days", f'=COUNTIFS({rng["next_date"]},">="&TODAY(),{rng["next_date"]},"<="&TODAY()+7)'),
    ]
    for r, (label, formula) in enumerate(rows, 3):
        ws.cell(r, 1, label)
        ws.cell(r, 2, formula).number_format = "0"
        for c in (1, 2):
            ws.cell(r, c).font = Font(name=FONT, size=10, bold=r > end)
            ws.cell(r, c).border = line
    notes = ["How to use", "Edit anything on the Applications sheet. These counts update by themselves.",
             "Pick Status from the drop-down. Type new rows right below the last one.",
             "Red dates are next steps due within 7 days or overdue."]
    for r, text in enumerate(notes, len(rows) + 5):
        ws.cell(r, 1, text).font = Font(name=FONT, size=10, bold=text == notes[0], color="404040")
    ws.sheet_view.showGridLines = False


def _rows(ws) -> list[int]:
    return [r for r in range(2, ws.max_row + 1) if ws.cell(r, 1).value or ws.cell(r, 2).value]


def _write(ws, row: int, values: dict) -> None:
    for key in KEYS:
        cell = ws.cell(row, _col(key))
        if key in values:
            value = values[key]
            if key in DATES and value:
                value = datetime.strptime(value, "%Y-%m-%d")
            if key == "link" and value:
                cell.hyperlink, value = value, "Open posting"
            cell.value = value or None
        cell.font = Font(name=FONT, size=10, **({"color": "0563C1", "underline": "single"}
                                                if key == "link" and cell.value else {}))
        cell.alignment = Alignment(vertical="top", wrap_text=key in ("role", "location", "next", "notes"),
                                   horizontal="left")
        if key in DATES:
            cell.number_format = "mmm d, yyyy"


def _save(wb) -> None:
    try:
        wb.save(PATH)
    except PermissionError:
        raise SystemExit("Couldn't save: the tracker is open in Excel. Close it and try again.")


def _describe(ws, row: int) -> str:
    applied = ws.cell(row, _col("applied")).value
    when = f", applied {applied:%Y-%m-%d}" if isinstance(applied, datetime) else ""
    return f"row {row}: {ws.cell(row, 1).value} | {ws.cell(row, 2).value} | {ws.cell(row, _col('status')).value}{when}"


def main() -> None:
    p = argparse.ArgumentParser(description="Application tracker spreadsheet")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    add, update = sub.add_parser("add"), sub.add_parser("update")
    update.add_argument("match", help="company name, or part of it")
    update.add_argument("--match-role", default="", help="part of the role, if the company has several")
    for s in (add, update):
        for key in KEYS:
            s.add_argument("--" + key.replace("_", "-"), choices=list(STATUSES) if key == "status" else None,
                           required=s is add and key in ("company", "role"))
    args = p.parse_args()

    if not PATH.exists():
        create()
    wb = load_workbook(PATH)
    ws = wb[SHEET]
    rows = _rows(ws)
    if args.cmd == "list":
        print("\n".join(_describe(ws, r) for r in rows) or "Nothing tracked yet.")
        return
    values = {k: getattr(args, k) for k in KEYS if getattr(args, k) is not None}

    def text(r, key):
        return str(ws.cell(r, _col(key)).value or "").lower()

    if args.cmd == "add":
        if any(text(r, "company") == args.company.lower() and text(r, "role") == args.role.lower() for r in rows):
            raise SystemExit(f"Already tracked: {args.company} | {args.role}. Use update instead.")
        values.setdefault("status", "Applied")
        if values["status"] == "Applied":
            values.setdefault("applied", f"{date.today():%Y-%m-%d}")
        row = max(rows, default=1) + 1
        table = ws.tables[TABLE]
        first, last = table.ref.split(":")
        end = int("".join(filter(str.isdigit, last)))
        if row > end:
            table.ref = f"{first}:{''.join(filter(str.isalpha, last))}{row}"
            table.autoFilter.ref = table.ref
    else:
        found = [r for r in rows if args.match.lower() in text(r, "company") and args.match_role.lower() in text(r, "role")]
        if len(found) != 1:
            raise SystemExit(f"{len(found)} rows match - be more specific:\n" + "\n".join(_describe(ws, r) for r in found))
        row = found[0]
    _write(ws, row, values)
    _save(wb)
    print(("Added " if args.cmd == "add" else "Updated ") + _describe(ws, row))


if __name__ == "__main__":
    main()
