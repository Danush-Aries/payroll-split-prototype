# Payroll Split Prototype

Bizeract internship assignment. Reads a payroll document and a bank statement, matches payouts to transactions, and splits each matched payroll into accounting journal lines.

## What it does

Given a payroll CSV (who got paid, how much, when, reference) and a bank CSV (what hit the account), the prototype:

1. Parses both CSVs — amounts tolerate `$`, `₹`, commas, parentheses for negatives.
2. Matches each payroll entry to at most one bank transaction using a ranked heuristic: reference + amount + date → amount + date → amount + reference → amount only.
3. Splits every payroll into journal lines:
   - Matched → Debit Salary Expense / Credit Bank/Cash
   - Unmatched → Debit Salary Expense / Credit Suspense - Unmatched Payroll
4. Prints a journal table and exports `output_split.csv`.

A built-in sample dataset lets you run it immediately with no arguments.

## Run it

```bash
# built-in sample data
python3 payroll_split.py

# your own files
python3 payroll_split.py payroll.csv bank.csv
```

Expected output (sample):

```
PAYROLL SPLIT — ACCOUNTING JOURNAL LINES
====================================================================================================
Ref            Account                              Debit            Credit            Note
----------------------------------------------------------------------------------------------------
P-1001         Salary Expense                     52,000.00          0.00            Salary for Alice Johnson
P-1001         Bank/Cash                          0.00               52,000.00         Bank payout 2026-12-01 (SALARY P-1001 ALICE JOHNSON)
...
TOTAL                                             261,500.50        261,500.50

Matched: 4 / 5
Unmatched: 1

Exported journal lines to: output_split.csv
```

David Kim (`P-1004`, 45,000.00) has no matching bank transaction, so it lands in `Suspense - Unmatched Payroll`.

## Files

| File | Purpose |
|------|---------|
| `payroll_split.py` | Prototype: parse, match, split, report, export |
| `sample_payroll.csv` | Sample payroll document |
| `sample_bank.csv` | Sample bank statement |
| `output_split.csv` | Generated journal export |
| `test_payroll_split.py` | Verification of matching + splitting |

## Assumptions

- One payroll = one journal entry pair (expense + bank). Partial bank splits and multi-currency are out of scope.
- Matching bank amounts are treated as salary payouts; bank fees are not modelled.
- Date differences are allowed with a rank penalty (settlement lag); exact amount is the strongest signal.
- Unmatched payrolls are surfaced explicitly, not silently dropped.

## What does / doesn't work

Works: CSV parsing with currency symbols, reference/amount/date matching, journal-line generation, CSV export, unmatched-flagging.

Doesn't work: PDF payroll parsing (input is CSV), bank-fee reconciliation, multi-currency, duplicate-transaction detection beyond first-match-wins.

## Notes

Built for the Bizeract Payroll Split Prototype assignment. Accuracy and transparent assumptions are prioritised over a deployed product. Tighten matching rules in `match_payroll_to_bank()` as real payroll/bank formats come in.
