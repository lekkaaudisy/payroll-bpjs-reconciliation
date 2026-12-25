"""Write a fictional payroll and two fictional BPJS member lists.

Names are random combinations of common first and last names. The lists start out
correct, then a fixed set of mistakes is added for the reconciliation to find.
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from payroll_recon.data import load_rates  # noqa: E402

FIRST = ("Muhammad Ahmad Dewi Siti Rizky Putri Agus Rina Budi Nur Dimas Ayu Hendra Lestari Fajar "
         "Indah Bayu Wulan Eko Ratna Yoga Mega Arif Sari Teguh Nadia Reza Fitri Galih Tika").split()
LAST = ("Pratama Wijaya Santoso Hidayat Saputra Maulana Permata Kurniawan Nugroho Anggraini "
        "Setiawan Rahmawati Firmansyah Utami Gunawan Puspita Ramadhan Kusuma Handayani Wibowo").split()
UNITS = ["Resto Melati", "Bakery Kenanga", "Kios Dahlia"]
WAGES = [3_000_000, 3_000_000, 3_000_000, 3_250_000, 3_600_000, 4_500_000, 7_500_000, 13_500_000]


def generate(folder: Path, seed: int = 3) -> None:
    rng = random.Random(seed)
    programs = load_rates(Path(__file__).parent.parent / "rates.toml")
    names = [f"{a} {b}" for a in FIRST for b in LAST]
    staff = []
    for i, name in enumerate(rng.sample(names, 44), 1):
        born = date(1978, 1, 1) + timedelta(rng.randrange(365 * 27))
        staff.append({"id": f"E{i:03d}", "name": name, "birth_date": born,
                      "unit": rng.choices(UNITS, [5, 3, 2])[0], "wage": rng.choice(WAGES)})

    payroll, lists = [], {}
    for person in staff:
        payroll.append(person | {
            "ketenagakerjaan": programs["ketenagakerjaan"].employee(person["wage"]),
            "kesehatan": programs["kesehatan"].employee(person["wage"]),
        })
    for key, prefix in (("ketenagakerjaan", "TK"), ("kesehatan", "KS")):
        lists[key] = [
            {"member_no": f"{prefix}-{i:04d}", "name": p["name"].upper(), "birth_date": p["birth_date"],
             "wage": p["wage"], "contribution": programs[key].total(p["wage"])}
            for i, p in enumerate(staff, 1)
        ]
    tk, ks = lists["ketenagakerjaan"], lists["kesehatan"]

    def rebill(row: dict, key: str, wage: int) -> None:
        row["wage"], row["contribution"] = wage, programs[key].total(wage)

    # Same person, different spelling: these must still match.
    tk[0]["name"] = _misspell(tk[0]["name"])
    tk[1]["name"] = _misspell(tk[1]["name"])
    ks[2]["name"] = _misspell(ks[2]["name"])
    # Same name, wrong birth date in one list.
    ks[3]["birth_date"] += timedelta(30)
    # Resigned people still billed.
    for i in (40, 41):
        payroll[i] = None
    # Raise not reported to BPJS, and a bill that does not follow from the wage.
    rebill(tk[5], "ketenagakerjaan", 3_000_000)
    payroll[5]["wage"] = 3_600_000
    for key in ("ketenagakerjaan", "kesehatan"):
        payroll[5][key] = programs[key].employee(3_600_000)
    rebill(ks[5], "kesehatan", 3_600_000)
    ks[6]["contribution"] += 50_000
    # Wrong and missing deductions.
    payroll[7]["ketenagakerjaan"] = 0
    payroll[8]["kesehatan"] *= 2
    # Billed twice, and not registered although money is deducted.
    tk.append(tk[9] | {"member_no": "TK-0099"})
    del ks[43]
    del tk[42]

    rng.shuffle(tk)
    rng.shuffle(ks)
    folder.mkdir(parents=True, exist_ok=True)
    _write(folder / "payroll.csv", [p for p in payroll if p])
    _write(folder / "bpjs_ketenagakerjaan.csv", tk)
    _write(folder / "bpjs_kesehatan.csv", ks)


def _misspell(name: str) -> str:
    """Drop one letter near the end, as a typing mistake would."""
    middle = len(name) - 3
    return name[:middle] + name[middle + 1:]


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data"))
    parser.add_argument("--seed", type=int, default=3)
    args = parser.parse_args()
    generate(args.out, args.seed)
    print(f"Fictional data written to {args.out}")
