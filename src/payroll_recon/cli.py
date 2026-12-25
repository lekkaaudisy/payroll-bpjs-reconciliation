from __future__ import annotations

import argparse
from pathlib import Path

from .checks import Result, reconcile
from .data import load_members, load_payroll, load_rates
from .excel import write_workbook


def run(data: Path, rates_file: Path) -> list[Result]:
    schemes = load_rates(rates_file)
    employees = load_payroll(data / "payroll.csv", list(schemes))
    return [
        reconcile(name, scheme, employees, load_members(data / f"bpjs_{name}.csv"))
        for name, scheme in schemes.items()
    ]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="payroll-recon", description="Compare payroll with the BPJS member lists."
    )
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--rates", type=Path, default=Path("rates.toml"))
    parser.add_argument("--out", type=Path, default=Path("output/reconciliation.xlsx"))
    args = parser.parse_args(argv)
    results = run(args.data, args.rates)
    write_workbook(results, args.out)
    for r in results:
        billed = sum(c.billed for c in r.costs)
        print(f"\nBPJS {r.scheme.capitalize()}: {len(r.matching.matches)} people matched, bill Rp{billed:,}")
        for f in r.findings:
            amount = f"Rp{f.amount:,}" if f.amount else ""
            print(f"  {f.kind:<28}{f.person.title():<24}{amount:>11}  {f.detail}")
    print(f"\nSaved to {args.out}")


if __name__ == "__main__":
    main()
