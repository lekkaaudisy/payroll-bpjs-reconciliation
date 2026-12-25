from datetime import date

import pytest

from payroll_recon.data import Employee, Member
from payroll_recon.matching import match, normalise, similarity

A, B = date(1990, 1, 1), date(1995, 5, 5)


def person(id, name, born=A):
    return Employee(id, name, born, "X", 1, {})


def member(number, name, born=A):
    return Member(number, name, born, 1, 1)


def pairs(result):
    return {(m.employee.id, m.member.number, m.how) for m in result.matches}


@pytest.mark.parametrize("a, b", [
    ("Muh. Rizky", "MUHAMMAD RIZKY"), ("Hj. Siti Aminah, S.E", "siti aminah"),
    ("  Budi   Santoso ", "BUDI SANTOSO"), ("M. Fajar", "Mochamad Fajar"),
])
def test_normalise_treats_common_variants_as_equal(a, b):
    assert normalise(a) == normalise(b)


def test_exact_match_wins_over_similar_name():
    result = match([person("1", "Dewi Sari"), person("2", "Dewi Sarii")],
                   [member("b", "DEWI SARII"), member("a", "DEWI SARI")])
    assert pairs(result) == {("1", "a", "exact"), ("2", "b", "exact")}


def test_spelling_difference_needs_the_same_birth_date():
    assert similarity("Rina Lestari", "Rina Lestri") > 0.85
    assert pairs(match([person("1", "Rina Lestari")], [member("a", "Rina Lestri")])) == {
        ("1", "a", "spelling")}
    apart = match([person("1", "Rina Lestari", A)], [member("a", "Rina Lestri", B)])
    assert not apart.matches and len(apart.possible) == 1


def test_same_name_other_birth_date_matches_only_when_unique():
    assert pairs(match([person("1", "Agus Budi", A)], [member("a", "Agus Budi", B)])) == {
        ("1", "a", "birth date")}
    two = match([person("1", "Agus Budi", A)],
                [member("a", "Agus Budi", B), member("b", "Agus Budi", date(1980, 1, 1))])
    assert not two.matches


def test_nobody_is_used_twice():
    result = match([person("1", "Tika Dewi")], [member("a", "Tika Dewi"), member("b", "Tika Dewi")])
    assert len(result.matches) == 1 and len(result.members_left) == 1


def test_different_people_with_the_same_birthday_stay_apart():
    assert not match([person("1", "Hendra Wijaya")], [member("a", "Lestari Putri")]).matches
