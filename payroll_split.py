"""Payroll Split Prototype.

Reads a payroll document and a bank statement, matches payroll payouts to
bank transactions, and splits each matched payroll into accounting journal
lines (debit Salary Expense, credit Bank/Cash).

Usage:
    python3 payroll_split.py              # run with built-in sample data
    python3 payroll_split.py payroll.csv  # use your own payroll CSV
"""

from __future__ import annotations

import csv
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

CENT = Decimal("0.01")


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PayrollEntry:
    employee: str
    bank_account: str
    amount: Decimal
    pay_date: str
    reference: str


@dataclass(frozen=True)
class BankTransaction:
    date: str
    description: str
    amount: Decimal
    reference: str


@dataclass(frozen=True)
class AccountingLine:
    account: str
    amount: Decimal  # signed: positive = debit, negative = credit
    reference: str
    note: str = ""


@dataclass(frozen=True)
class SplitResult:
    payroll: PayrollEntry
    bank_tx: BankTransaction | None
    lines: list[AccountingLine]
    matched: bool
    note: str = ""


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------


def parse_amount(value: str) -> Decimal:
    """Parse a currency string (with optional commas, $, ₹, spaces) into a Decimal."""
    cleaned = value.replace(",", "").replace("₹", "").replace("$", "").strip()
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1]
    return Decimal(cleaned).quantize(CENT, rounding=ROUND_HALF_UP)


def read_payroll(path: str | Path) -> list[PayrollEntry]:
    entries: list[PayrollEntry] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            entries.append(
                PayrollEntry(
                    employee=row["employee"].strip(),
                    bank_account=row["bank_account"].strip(),
                    amount=parse_amount(row["amount"]),
                    pay_date=row["pay_date"].strip(),
                    reference=row["reference"].strip(),
                )
            )
    return entries


def read_bank(path: str | Path) -> list[BankTransaction]:
    txs: list[BankTransaction] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            txs.append(
                BankTransaction(
                    date=row["date"].strip(),
                    description=row["description"].strip(),
                    amount=parse_amount(row["amount"]),
                    reference=row["reference"].strip(),
                )
            )
    return txs


# ---------------------------------------------------------------------------
# Matching engine
# ---------------------------------------------------------------------------


def match_payroll_to_bank(
    payroll: list[PayrollEntry],
    bank: list[BankTransaction],
) -> list[tuple[PayrollEntry, BankTransaction | None, str]]:
    """Match each payroll entry to at most one bank transaction.

    Matching priority:
      1. exact reference + amount + date
      2. exact amount + date
      3. exact amount + reference (date may differ by settlement lag)
      4. exact amount only

    Returns a list of (payroll, bank_tx_or_None, match_note).
    """
    results: list[tuple[PayrollEntry, BankTransaction | None, str]] = []
    used_bank: set[int] = set()

    for p in payroll:
        best: BankTransaction | None = None
        best_note = ""
        best_rank = 99

        for i, b in enumerate(bank):
            if i in used_bank:
                continue
            rank = 0
            note_parts: list[str] = []

            if b.reference.lower() == p.reference.lower():
                rank += 0
                note_parts.append("reference")
            elif b.reference.lower() in p.reference.lower() or p.reference.lower() in b.reference.lower():
                rank += 1
                note_parts.append("partial-reference")

            if b.amount == p.amount:
                rank += 0
                note_parts.append("amount")
            else:
                rank += 10
                note_parts.append(f"amount-diff-{b.amount - p.amount}")

            if b.date == p.pay_date:
                rank += 0
                note_parts.append("date")
            else:
                rank += 5
                note_parts.append("date-lag")

            if rank < best_rank:
                best_rank = rank
                best = b
                best_note = ", ".join(note_parts) if note_parts else "closest-amount"

        if best is not None and best_rank <= 10:
            used_bank.add(bank.index(best))
            results.append((p, best, best_note))
        else:
            results.append((p, None, "unmatched"))

    return results


# ---------------------------------------------------------------------------
# Accounting split
# ---------------------------------------------------------------------------


def split_payroll(
    payroll: PayrollEntry,
    bank_tx: BankTransaction | None,
    matched: bool,
    note: str,
) -> SplitResult:
    """Split a single payroll entry into accounting journal lines.

    Matched:
        Debit  Salary Expense        +amount  (payroll expense)
        Credit Bank/Cash             -amount  (money left the bank)

    Unmatched:
        Debit  Salary Expense        +amount
        Credit Suspense/Unmatched    -amount  (awaiting bank confirmation)
    """
    lines: list[AccountingLine] = []

    lines.append(
        AccountingLine(
            account="Salary Expense",
            amount=payroll.amount,
            reference=payroll.reference,
            note=f"Salary for {payroll.employee}",
        )
    )

    if matched and bank_tx is not None:
        lines.append(
            AccountingLine(
                account="Bank/Cash",
                amount=-payroll.amount,
                reference=bank_tx.reference,
                note=f"Bank payout {bank_tx.date} ({bank_tx.description})",
            )
        )
    else:
        lines.append(
            AccountingLine(
                account="Suspense - Unmatched Payroll",
                amount=-payroll.amount,
                reference=payroll.reference,
                note=note or "No matching bank transaction found",
            )
        )

    return SplitResult(
        payroll=payroll,
        bank_tx=bank_tx,
        lines=lines,
        matched=matched,
        note=note,
    )


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


def format_amount(value: Decimal) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}{abs(value):,.2f}"


def print_report(results: list[SplitResult]) -> None:
    total_debit = Decimal(0)
    total_credit = Decimal(0)

    print("\nPAYROLL SPLIT — ACCOUNTING JOURNAL LINES")
    print("=" * 96)
    print(f"{'Ref':<14} {'Account':<32} {'Debit':>14} {'Credit':>14} {'Note'}")
    print("-" * 96)

    for r in results:
        status = "OK " if r.matched else "UNM"
        for line in r.lines:
            debit = line.amount if line.amount > 0 else Decimal(0)
            credit = -line.amount if line.amount < 0 else Decimal(0)
            total_debit += debit
            total_credit += credit
            print(
                f"{r.payroll.reference:<14} {line.account:<32} "
                f"{format_amount(debit):>14} {format_amount(credit):>14} {line.note}"
            )
        print(f"{'':<14} [{status}] {r.payroll.employee:<20} {format_amount(r.payroll.amount):>14}  {r.note}")
        print("-" * 96)

    print(f"{'TOTAL':<46} {format_amount(total_debit):>14} {format_amount(total_credit):>14}")
    print(f"\nMatched: {sum(1 for r in results if r.matched)} / {len(results)}")
    print(f"Unmatched: {sum(1 for r in results if not r.matched)}")


def export_csv(results: list[SplitResult], path: str | Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["payroll_ref", "employee", "amount", "matched", "account", "debit", "credit", "note"]
        )
        for r in results:
            for line in r.lines:
                debit = line.amount if line.amount > 0 else Decimal(0)
                credit = -line.amount if line.amount < 0 else Decimal(0)
                writer.writerow(
                    [
                        r.payroll.reference,
                        r.payroll.employee,
                        r.payroll.amount,
                        "yes" if r.matched else "no",
                        line.account,
                        debit,
                        credit,
                        line.note,
                    ]
                )


# ---------------------------------------------------------------------------
# Sample data (built-in so it runs out of the box)
# ---------------------------------------------------------------------------


SAMPLE_PAYROLL = """employee,bank_account,amount,pay_date,reference
Alice Johnson,ACC-1001,52000.00,2026-12-01,P-1001
Bob Smith,ACC-1002,48500.50,2026-12-01,P-1002
Carol Lee,ACC-1003,61000.00,2026-12-01,P-1003
David Kim,ACC-1004,45000.00,2026-12-01,P-1004
Eva Martinez,ACC-1005,55000.00,2026-12-02,P-1005
"""

SAMPLE_BANK = """date,description,amount,reference
2026-12-01,SALARY P-1001 ALICE JOHNSON,52000.00,P-1001
2026-12-01,SALARY P-1002 BOB SMITH,48500.50,P-1002
2026-12-02,SALARY P-1003 CAROL LEE,61000.00,P-1003
2026-12-03,MISC DEPOSIT,12000.00,MISC-999
2026-12-02,SALARY P-1005 EVA MARTINEZ,55000.00,P-1005
"""


def write_sample_files(dir_path: Path) -> tuple[Path, Path]:
    payroll_path = dir_path / "sample_payroll.csv"
    bank_path = dir_path / "sample_bank.csv"
    payroll_path.write_text(SAMPLE_PAYROLL, encoding="utf-8")
    bank_path.write_text(SAMPLE_BANK, encoding="utf-8")
    return payroll_path, bank_path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main(argv: Iterable[str]) -> int:
    here = Path(__file__).resolve().parent

    if len(argv) >= 2:
        payroll_path = Path(argv[1])
        bank_path = Path(argv[2]) if len(argv) >= 3 else here / "sample_bank.csv"
    else:
        payroll_path, bank_path = write_sample_files(here)

    payroll = read_payroll(payroll_path)
    bank = read_bank(bank_path)

    matches = match_payroll_to_bank(payroll, bank)
    results = [
        split_payroll(p, b, b is not None, note) for p, b, note in matches
    ]

    print_report(results)

    out_path = here / "output_split.csv"
    export_csv(results, out_path)
    print(f"\nExported journal lines to: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
