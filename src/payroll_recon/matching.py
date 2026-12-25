"""Pair people between two lists that share no id."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

from .data import Employee, Member

SAME = 0.85  # how alike two names must be to count as a spelling difference
# Short forms people use for the same first name.
VARIANTS = {
    "m": "muhammad", "muh": "muhammad", "moh": "muhammad", "mohammad": "muhammad",
    "mohamad": "muhammad", "muhamad": "muhammad", "mochamad": "muhammad", "achmad": "ahmad",
}
TITLES = {"h", "hj", "dr", "drs", "ir", "se", "sh", "st", "spd", "skom", "mm"}


@dataclass(frozen=True)
class Match:
    employee: Employee
    member: Member
    how: str  # "exact", "spelling" or "birth date"


@dataclass(frozen=True)
class Possible:
    """Alike, but not enough to decide without a person."""

    employee: Employee
    member: Member
    score: float


@dataclass(frozen=True)
class Matching:
    matches: list[Match]
    possible: list[Possible]
    employees_left: list[Employee]
    members_left: list[Member]


def normalise(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"(?<=\w)\.(?=\w)", "", text)  # "S.E" -> "SE", so it is seen as a title
    words = [VARIANTS.get(w, w) for w in re.findall(r"[a-z]+", text)]
    return " ".join(w for i, w in enumerate(words) if i == 0 and len(words) == 1 or w not in TITLES)


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalise(a), normalise(b)).ratio()


def match(employees: list[Employee], members: list[Member]) -> Matching:
    """Strongest evidence first, and every person is used at most once.

    1. same name and same birth date
    2. almost the same name and the same birth date
    3. same name, only one such person left on both sides, but another birth date
    Names that are alike without a matching birth date are only suggested.
    """
    people, rest = list(employees), list(members)
    matches: list[Match] = []

    def take(employee: Employee, member: Member, how: str) -> None:
        people.remove(employee)
        rest.remove(member)
        matches.append(Match(employee, member, how))

    for e in list(people):
        for m in rest:
            if e.birth_date == m.birth_date and normalise(e.name) == normalise(m.name):
                take(e, m, "exact")
                break

    pairs = sorted(
        ((similarity(e.name, m.name), e, m) for e in people for m in rest
         if e.birth_date == m.birth_date),
        key=lambda p: -p[0],
    )
    for score, e, m in pairs:
        if score >= SAME and e in people and m in rest:
            take(e, m, "spelling")

    for e in list(people):
        same = [m for m in rest if normalise(m.name) == normalise(e.name)]
        twins = [p for p in people if normalise(p.name) == normalise(e.name)]
        if len(same) == len(twins) == 1:
            take(e, same[0], "birth date")

    possible = [
        Possible(e, m, score) for e in people for m in rest
        if (score := similarity(e.name, m.name)) >= SAME
    ]
    return Matching(matches, sorted(possible, key=lambda p: -p.score), people, rest)
