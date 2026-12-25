from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .data import Employee, Member, Scheme
from .matching import Matching, match, normalise


@dataclass(frozen=True)
class Finding:
    scheme: str
    kind: str
    person: str
    unit: str
    detail: str
    amount: int  # rupiah per month at stake


@dataclass(frozen=True)
class UnitCost:
    unit: str
    people: int
    deducted: int
    employer: int
    billed: int


@dataclass
class Result:
    scheme: str
    matching: Matching
    findings: list[Finding]
    costs: list[UnitCost]


def reconcile(scheme_name: str, scheme: Scheme, employees: list[Employee],
              members: list[Member], tolerance: int = 2) -> Result:
    matching = match(employees, members)
    findings: list[Finding] = []

    def add(kind: str, person: str, unit: str, detail: str, amount: int) -> None:
        findings.append(Finding(scheme_name, kind, person, unit, detail, amount))

    costs: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    for m in matching.matches:
        e, member = m.employee, m.member
        should_pay, taken = scheme.employee(e.wage), e.deductions[scheme_name]
        if abs(taken - should_pay) > tolerance:
            add("Wrong deduction", e.name, e.unit,
                f"Deducted {taken:,}, should be {should_pay:,}", abs(taken - should_pay))
        if member.wage != e.wage:
            add("Reported wage differs", e.name, e.unit,
                f"Payroll {e.wage:,}, BPJS {member.wage:,}",
                abs(scheme.total(e.wage) - scheme.total(member.wage)))
        expected_bill = scheme.total(member.wage)
        if abs(member.contribution - expected_bill) > tolerance:
            add("Wrong bill", e.name, e.unit,
                f"Billed {member.contribution:,}, should be {expected_bill:,}",
                abs(member.contribution - expected_bill))
        if m.how == "spelling":
            add("Name spelled differently", e.name, e.unit, f"BPJS has {member.name}", 0)
        elif m.how == "birth date":
            add("Birth date differs", e.name, e.unit,
                f"Payroll {e.birth_date}, BPJS {member.birth_date}", 0)
        row = costs[e.unit]
        row[0] += 1
        row[1] += taken
        row[2] += member.contribution - taken
        row[3] += member.contribution

    hints = {p.employee.id: p.member for p in reversed(matching.possible)}
    for e in matching.employees_left:
        hint = f". Perhaps {hints[e.id].name} ({hints[e.id].number})" if e.id in hints else ""
        taken = e.deductions[scheme_name]
        if taken:
            add("Deducted but not registered", e.name, e.unit, f"Deducted {taken:,}{hint}", taken)
        else:
            add("Not registered", e.name, e.unit, f"No BPJS member found{hint}", scheme.total(e.wage))
    paid = {(normalise(m.member.name), m.member.birth_date) for m in matching.matches}
    for member in matching.members_left:
        twice = (normalise(member.name), member.birth_date) in paid
        kind = "Billed twice" if twice else "Billed but not on payroll"
        add(kind, member.name, "", f"Member {member.number}", member.contribution)
        row = costs["Not on payroll"]
        row[0] += 1
        row[2] += member.contribution
        row[3] += member.contribution

    findings.sort(key=lambda f: (-f.amount, f.kind, f.person))
    return Result(scheme_name, matching, findings,
                  [UnitCost(unit, *row) for unit, row in sorted(costs.items())])
