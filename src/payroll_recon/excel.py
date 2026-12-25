from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .checks import Result

HEADER = PatternFill("solid", fgColor="1F4E4A")
YELLOW = PatternFill("solid", fgColor="FFF2A8")
MONEY = '#,##0;(#,##0);"-"'


def write_workbook(results: list[Result], path: Path) -> None:
    book = Workbook()
    _summary(book.active, results)
    _sheet(book.create_sheet("Findings"),
           ["Scheme", "Finding", "Person", "Unit", "Detail", "Rp per month"], [18, 28, 26, 18, 48, 15],
           [[r.scheme.capitalize(), f.kind, f.person.title(), f.unit, f.detail, f.amount]
            for r in results for f in r.findings], money={6})
    _sheet(book.create_sheet("Matches"),
           ["Scheme", "Employee", "Payroll name", "BPJS name", "Member no", "Matched on", "Payroll wage",
            "BPJS wage", "Deducted", "Billed"], [18, 11, 26, 26, 12, 26, 14, 14, 13, 13],
           [[r.scheme.capitalize(), m.employee.id, m.employee.name, m.member.name, m.member.number,
             {"exact": "Name and birth date", "spelling": "Similar name, birth date",
              "birth date": "Name only"}[m.how],
             m.employee.wage, m.member.wage, m.employee.deductions[r.scheme], m.member.contribution]
            for r in results for m in sorted(r.matching.matches, key=lambda m: m.employee.id)],
           money={7, 8, 9, 10}, highlight=lambda row: row[5] != "Name and birth date")
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


def _summary(ws, results: list[Result]) -> None:
    ws.title = "Summary"
    rows: list[list] = []
    totals: list[int] = []
    for r in results:
        first = len(rows) + 2
        rows += [[r.scheme.capitalize(), c.unit, c.people, c.deducted, c.employer, c.billed]
                 for c in r.costs]
        last = len(rows) + 1
        rows.append([r.scheme.capitalize(), "Total",
                     *(f"=SUM({col}{first}:{col}{last})" for col in "CDEF")])
        totals.append(len(rows) + 1)
    _sheet(ws, ["Scheme", "Unit", "People", "Paid by employees", "Paid by company", "BPJS bill"],
           [18, 20, 10, 20, 20, 16], rows, money={4, 5, 6},
           highlight=lambda row: row[1] == "Not on payroll")
    for row in totals:
        for cell in ws[row]:
            cell.font = Font(name="Arial", size=10, bold=True)


def _sheet(ws, headers, widths, rows, money=frozenset(), highlight=lambda row: False) -> None:
    ws.append(headers)
    for row in rows:
        ws.append(row)
        for col, cell in enumerate(ws[ws.max_row], 1):
            cell.font = Font(name="Arial", size=10)
            if col in money:
                cell.number_format = MONEY
            if highlight(row):
                cell.fill = YELLOW
    for col, width in enumerate(widths, 1):
        cell = ws.cell(1, col)
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.fill = HEADER
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToHeight = 0
