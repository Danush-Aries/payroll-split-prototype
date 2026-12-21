# Payroll Split Prototype

Bizeract internship assignment — a working prototype that reads a payroll
document and a bank statement, matches payroll payouts to bank transactions,
and splits each matched payroll into accounting journal lines.

## What it does

Given a payroll file (who got paid, how much, when, reference) and a bank
statement (what actually hit the account), the prototype:

1. **Parses** both CSVs (amounts tolerate `$`, `₹`, commas, parentheses for negatives).
2. **Matches** each payroll entry to at most one bank transaction using a
   ranked heuristic: reference + amount + date → amount + date → amount +
   reference → amount only.
3. **Splits** every payroll into journal lines:
   - Matched → `Debit Salary Expense` / `Credit Bank/Cash`
   - Unmatched → `Debit Salary Expense` / `Credit Suspense - Unmatched Payroll`
4. **Prints** a journal table and exports `output_split.csv`.

No accounting background is needed — the matching rules and assumptions are
documented below, and a built-in sample dataset lets you run it immediately.

## Run it

```bash
# built-in sample data (no args)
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

David Kim (`P-1004`, 45,000.00) has no matching bank transaction, so it lands
in `Suspense - Unmatched Payroll` — exactly the kind of honest flagging the
assignment asks for ("be honest about what didn't work").

## Files

| File | Purpose |
|------|---------|
| `payroll_split.py` | Prototype: parse, match, split, report, export |
| `sample_payroll.csv` | Sample payroll document (built-in default) |
| `sample_bank.csv` | Sample bank statement (built-in default) |
| `output_split.csv` | Generated journal export (created on run) |
| `test_payroll_split.py` | Small verification of matching + splitting |

## Assumptions (stated, per the assignment)

- One payroll = one journal entry pair (expense + bank). Partial bank splits and multi-currency are out of scope for this prototype.
- Bank amounts matching payroll amounts are treated as the salary payout; bank fees/deductions are not modelled.
- Date differences are allowed with a small rank penalty (settlement lag), but exact amount is the strongest signal.
- Unmatched payrolls are surfaced explicitly rather than silently dropped.

## What does / doesn't work

- **Works:** CSV parsing with currency symbols, reference/amount/date matching, journal-line generation, CSV export, unmatched-flagging.
- **Doesn't work:** PDF payroll parsing (input is expected as CSV), bank-fee reconciliation, multi-currency, duplicate-transaction detection beyond first-match-wins.

## Notes

Built for the Bizeract Payroll Split Prototype assignment. Accuracy and transparent
assumptions are prioritised over a deployed product. Matching rules can be
tightened in `match_payroll_to_bank()` as the real payroll/bank formats are seen.
