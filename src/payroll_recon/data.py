from __future__ import annotations

import csv
import tomllib
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path


@dataclass(frozen=True)
class Employee:
    id: str
    name: str
    birth_date: date
    unit: str
    wage: int
    deductions: dict[str, int]  # per scheme, what payroll took from the salary


@dataclass(frozen=True)
class Member:
    number: str
    name: str
    birth_date: date
    wage: int
    contribution: int


@dataclass(frozen=True)
class Program:
    employee_rate: Decimal
    employer_rate: Decimal
    cap: int | None


@dataclass(frozen=True)
class Scheme:
    """One BPJS bill, made up of one or more programs."""

    programs: tuple[Program, ...]

    def employee(self, wage: int) -> int:
        return sum(_share(wage, p.employee_rate, p.cap) for p in self.programs)

    def employer(self, wage: int) -> int:
        return sum(_share(wage, p.employer_rate, p.cap) for p in self.programs)

    def total(self, wage: int) -> int:
        return self.employee(wage) + self.employer(wage)


def _share(wage: int, rate: Decimal, cap: int | None) -> int:
    base = min(wage, cap) if cap else wage
    return int((base * rate).quantize(Decimal(1), ROUND_HALF_UP))


def load_rates(path: Path) -> dict[str, Scheme]:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    return {
        scheme: Scheme(tuple(
            Program(Decimal(p["employee"]), Decimal(p["employer"]), p.get("cap"))
            for p in programs.values()
        ))
        for scheme, programs in raw.items()
    }


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_payroll(path: Path, schemes: list[str]) -> list[Employee]:
    return [
        Employee(r["id"], r["name"], date.fromisoformat(r["birth_date"]), r["unit"],
                 int(r["wage"]), {s: int(r[s]) for s in schemes})
        for r in _rows(path)
    ]


def load_members(path: Path) -> list[Member]:
    return [
        Member(r["member_no"], r["name"], date.fromisoformat(r["birth_date"]),
               int(r["wage"]), int(r["contribution"]))
        for r in _rows(path)
    ]
