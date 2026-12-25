# Payroll and BPJS Reconciliation

Compares a company's payroll with the two BPJS member lists (work insurance and health insurance in Indonesia) and reports who is missing, who is billed by mistake, and whose deduction is wrong.

*[Versi Bahasa Indonesia](README.id.md)*

![Findings sheet](docs/findings.png)

> All data in this repo is fictional. Names are random combinations of common first and last names, made by [`scripts/generate_data.py`](scripts/generate_data.py).

## Why it is harder than a lookup

The lists share no employee number, and names are typed differently in each one: `Muh. Rizky` against `MUHAMMAD RIZKY`, or simply a missing letter. A plain lookup reports those people as missing.

People are matched with the strongest evidence first, and nobody is used twice:

1. Same name and same birth date, after removing titles and unifying common short forms
2. Almost the same name and the same birth date
3. Same name and a different birth date, only if there is just one such person on both sides

A similar name without a matching birth date is never matched automatically. It is only shown as a suggestion.

## What it finds

| Finding | Meaning |
|---|---|
| Billed but not on payroll | Often someone who resigned and was never removed |
| Billed twice | The same person has two member numbers |
| Deducted but not registered | Money was taken from the salary but the person is not insured |
| Not registered | On payroll, no deduction and no BPJS member |
| Wrong deduction | The amount taken does not follow from the wage |
| Reported wage differs | BPJS still has an old wage |
| Wrong bill | The bill does not follow from the reported wage |
| Name or birth date differs | Matched, but the data needs fixing |

Each finding shows the rupiah per month at stake, largest first within each scheme.

## Run it

Needs Python 3.11 or newer.

```bash
pip install -e ".[dev]"
payroll-recon          # writes output/reconciliation.xlsx
pytest
```

A finished workbook is in [`examples/reconciliation.xlsx`](examples/reconciliation.xlsx).

## Rates

Rates and wage caps are in [`rates.toml`](rates.toml), not in the code. Caps change every year and the work accident rate depends on the risk class of the business, so check them with BPJS before real use. Job loss insurance (JKP) is left out.

## Code layout

```
src/payroll_recon/
  matching.py   pair people between lists
  checks.py     compare wages, deductions and bills
  data.py       files, rates and caps
  excel.py      workbook with summary, findings and matches
```
