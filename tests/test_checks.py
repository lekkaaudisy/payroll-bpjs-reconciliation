import filecmp
from collections import Counter
from datetime import date
from pathlib import Path

import pytest
from generate_data import generate
from openpyxl import load_workbook

from payroll_recon.checks import reconcile
from payroll_recon.cli import main, run
from payroll_recon.data import Employee, Member, load_rates

ROOT = Path(__file__).parent.parent
BORN = date(1990, 1, 1)


@pytest.fixture(scope="module")
def rates():
    return load_rates(ROOT / "rates.toml")


def check(rates, taken, reported=3_000_000, billed=150_000):
    employee = Employee("1", "Ayu Sari", BORN, "X", 3_000_000, {"kesehatan": taken})
    member = Member("a", "AYU SARI", BORN, reported, billed)
    return reconcile("kesehatan", rates["kesehatan"], [employee], [member])


def test_contributions_by_hand(rates):
    tk, health = rates["ketenagakerjaan"], rates["kesehatan"]
    assert tk.employee(3_000_000) == 60_000 + 30_000
    assert tk.employer(3_000_000) == 111_000 + 60_000 + 16_200 + 9_000
    assert health.total(3_000_000) == 150_000


def test_caps_apply_per_program(rates):
    assert rates["kesehatan"].employee(20_000_000) == 120_000
    # Old age savings has no cap, pension does.
    assert rates["ketenagakerjaan"].employee(20_000_000) == 400_000 + 110_863


def test_clean_case_has_no_findings(rates):
    result = check(rates, 30_000)
    assert result.findings == []
    (cost,) = result.costs
    assert (cost.deducted, cost.employer, cost.billed) == (30_000, 120_000, 150_000)


@pytest.mark.parametrize("args, kind, amount", [
    ((25_000,), "Wrong deduction", 5_000),
    ((30_000, 2_500_000, 125_000), "Reported wage differs", 25_000),
    ((30_000, 3_000_000, 160_000), "Wrong bill", 10_000),
])
def test_each_mistake_is_found(rates, args, kind, amount):
    assert [(f.kind, f.amount) for f in check(rates, *args).findings] == [(kind, amount)]


def test_rounding_of_a_rupiah_is_ignored(rates):
    assert check(rates, 30_001).findings == []


def test_built_in_mistakes_are_all_found():
    found = Counter(f.kind for r in run(ROOT / "data", ROOT / "rates.toml") for f in r.findings)
    assert found == {
        "Billed but not on payroll": 4, "Name spelled differently": 3, "Wrong deduction": 2,
        "Deducted but not registered": 2, "Billed twice": 1, "Reported wage differs": 1,
        "Wrong bill": 1, "Birth date differs": 1,
    }


def test_data_is_reproducible(tmp_path):
    generate(tmp_path)
    names = ["payroll.csv", "bpjs_ketenagakerjaan.csv", "bpjs_kesehatan.csv"]
    assert filecmp.cmpfiles(tmp_path, ROOT / "data", names, shallow=False)[0] == names


def test_workbook_lists_every_finding(tmp_path):
    out = tmp_path / "result.xlsx"
    main(["--data", str(ROOT / "data"), "--rates", str(ROOT / "rates.toml"), "--out", str(out)])
    findings = sum(len(r.findings) for r in run(ROOT / "data", ROOT / "rates.toml"))
    assert load_workbook(out)["Findings"].max_row == findings + 1
