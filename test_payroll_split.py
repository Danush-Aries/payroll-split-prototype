"""Small verification of the Payroll Split prototype."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from payroll_split import (
    Decimal,
    format_amount,
    match_payroll_to_bank,
    parse_amount,
    read_bank,
    read_payroll,
    split_payroll,
)

SAMPLE_DIR = Path(__file__).resolve().parent


def test_parse_amount():
    assert parse_amount("1,234.56") == Decimal("1234.56")
    assert parse_amount("₹52,000.00") == Decimal("52000.00")
    assert parse_amount("(100.00)") == Decimal("-100.00")
    assert parse_amount(" 48500.50 ") == Decimal("48500.50")
    print("PASS test_parse_amount")


def test_match_and_split():
    payroll = read_payroll(SAMPLE_DIR / "sample_payroll.csv")
    bank = read_bank(SAMPLE_DIR / "sample_bank.csv")
    assert len(payroll) == 5
    assert len(bank) == 5

    matches = match_payroll_to_bank(payroll, bank)
    matched = [m for m in matches if m[1] is not None]
    unmatched = [m for m in matches if m[1] is None]

    # 4 payrolls should match (P-1004 David Kim has no bank tx)
    assert len(matched) == 4, f"expected 4 matched, got {len(matched)}"
    assert len(unmatched) == 1, f"expected 1 unmatched, got {len(unmatched)}"
    assert unmatched[0][0].reference == "P-1004"

    # Verify journal lines balance for each matched payroll
    for p, b, note in matches:
        result = split_payroll(p, b, b is not None, note)
        debit = sum(l.amount for l in result.lines if l.amount > 0)
        credit = -sum(l.amount for l in result.lines if l.amount < 0)
        assert debit == credit, f"lines don't balance for {p.reference}: {debit} vs {credit}"
        assert any(l.account == "Salary Expense" for l in result.lines)

    print("PASS test_match_and_split")
    print(f"  matched={[p.reference for p, _, _ in matched]}")
    print(f"  unmatched={[p.reference for p, _, _ in unmatched]}")


def test_format_amount():
    assert format_amount(Decimal("1234.56")) == "1,234.56"
    assert format_amount(Decimal("-100.00")) == "-100.00"
    print("PASS test_format_amount")


if __name__ == "__main__":
    test_parse_amount()
    test_match_and_split()
    test_format_amount()
    print("\nAll tests passed.")
