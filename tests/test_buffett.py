import json
import pathlib

import pytest

from src.buffett import (
    cagr,
    compute_intrinsic_value,
    compute_owner_earnings,
    compute_roic,
    format_detailed_report,
    format_summary_table,
    rating,
    score_all,
    score_ticker,
    slope,
    tenet_t1_simplicity,
    tenet_t2_history,
    tenet_t3_moat,
    tenet_t4_capital_allocation,
    tenet_t5_management_candor,
    tenet_t6_resist_imperative,
    tenet_t7_roe,
    tenet_t8_owner_earnings,
    tenet_t9_margins,
    tenet_t10_retained_earnings,
    tenet_t11_intrinsic_value,
    tenet_t12_margin_of_safety,
)

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def fixture_data():
    with open(FIXTURES / "buffett_raw.json") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def aapl(fixture_data):
    return fixture_data["AAPL"]


@pytest.fixture(scope="module")
def rklb(fixture_data):
    return fixture_data["RKLB"]


# ── Helper functions ──────────────────────────────────────────────────────

def test_cagr_positive():
    assert cagr(200, 100, 5) == pytest.approx(0.1486983549970)


def test_cagr_returns_none_on_bad_input():
    assert cagr(0, 100, 5) is None
    assert cagr(100, 0, 5) is None
    assert cagr(None, 100, 5) is None


def test_slope_constant_series_is_zero():
    assert slope([5, 5, 5, 5]) == 0


def test_slope_increasing_series_is_positive():
    assert slope([1, 2, 3, 4]) > 0


def test_slope_short_series_returns_zero():
    assert slope([1]) == 0
    assert slope([]) == 0


def test_rating_thresholds():
    assert rating(81).startswith("STAR5")
    assert rating(70).startswith("STAR4")
    assert rating(55).startswith("STAR3")
    assert rating(40).startswith("STAR2")
    assert rating(10).startswith("STAR1")


# ── Per-tenet scores against the fixture ──────────────────────────────────
# Expected scores were captured from the original buffett_score.py against
# the same fixture (see tests/fixtures/buffett_golden.txt).

def test_t1_aapl(aapl):
    score, _ = tenet_t1_simplicity("AAPL", aapl)
    assert score == 10


def test_t1_rklb(rklb):
    score, _ = tenet_t1_simplicity("RKLB", rklb)
    assert score == 8


def test_t2_aapl(aapl):
    score, _ = tenet_t2_history(aapl)
    assert score == 6


def test_t2_rklb(rklb):
    score, _ = tenet_t2_history(rklb)
    assert score == 5  # falls back to default-5 because len(ni) < 5


def test_t3_aapl(aapl):
    score, _ = tenet_t3_moat(aapl, compute_roic(aapl))
    assert score == 9


def test_t3_rklb(rklb):
    score, _ = tenet_t3_moat(rklb, compute_roic(rklb))
    assert score == 3


def test_t4_aapl(aapl):
    score, _ = tenet_t4_capital_allocation(aapl, compute_roic(aapl))
    assert score == 8


def test_t4_rklb(rklb):
    score, _ = tenet_t4_capital_allocation(rklb, compute_roic(rklb))
    assert score == 2


def test_t5_aapl(aapl):
    score, _ = tenet_t5_management_candor(aapl)
    assert score == 4


def test_t5_rklb(rklb):
    score, _ = tenet_t5_management_candor(rklb)
    assert score == 4


def test_t6_aapl(aapl):
    score, _ = tenet_t6_resist_imperative(aapl)
    assert score == 7


def test_t6_rklb(rklb):
    score, _ = tenet_t6_resist_imperative(rklb)
    assert score == 6


def test_t7_aapl(aapl):
    score, _ = tenet_t7_roe(aapl)
    assert score == 5


def test_t7_rklb(rklb):
    score, _ = tenet_t7_roe(rklb)
    assert score == 2


def test_t8_aapl(aapl):
    oe = compute_owner_earnings(aapl)
    score, _ = tenet_t8_owner_earnings(aapl, oe)
    assert score == 6


def test_t8_rklb(rklb):
    oe = compute_owner_earnings(rklb)
    score, _ = tenet_t8_owner_earnings(rklb, oe)
    assert score == 0


def test_t9_aapl(aapl):
    score, _ = tenet_t9_margins(aapl)
    assert score == 10


def test_t9_rklb(rklb):
    score, _ = tenet_t9_margins(rklb)
    assert score == 4


def test_t10_aapl(aapl):
    score, _ = tenet_t10_retained_earnings(aapl)
    assert score == 0


def test_t10_rklb(rklb):
    score, _ = tenet_t10_retained_earnings(rklb)
    assert score == 0


def test_t11_aapl(aapl):
    oe = compute_owner_earnings(aapl)
    iv = compute_intrinsic_value(aapl, oe)
    score, _ = tenet_t11_intrinsic_value(aapl, oe, iv)
    assert score == 0


def test_t11_rklb(rklb):
    oe = compute_owner_earnings(rklb)
    iv = compute_intrinsic_value(rklb, oe)
    score, _ = tenet_t11_intrinsic_value(rklb, oe, iv)
    assert score == 3  # fallback when DCF can't be computed


def test_t12_aapl(aapl):
    oe = compute_owner_earnings(aapl)
    iv = compute_intrinsic_value(aapl, oe)
    score, _ = tenet_t12_margin_of_safety(aapl, {"T3": 9, "T7": 5, "T9": 10}, iv)
    assert score == 0


def test_t12_rklb(rklb):
    oe = compute_owner_earnings(rklb)
    iv = compute_intrinsic_value(rklb, oe)
    score, _ = tenet_t12_margin_of_safety(rklb, {"T3": 3, "T7": 2, "T9": 4}, iv)
    assert score == 2  # fallback when IV is N/A


# ── Top-level scoring ──────────────────────────────────────────────────────

def test_score_ticker_weighted_total_aapl(aapl):
    sc = score_ticker("AAPL", aapl)
    assert sc.weighted == pytest.approx(48.7, abs=0.05)
    assert sc.rating == "STAR2 Fair"


def test_score_ticker_weighted_total_rklb(rklb):
    sc = score_ticker("RKLB", rklb)
    assert sc.weighted == pytest.approx(27.9, abs=0.05)
    assert sc.rating == "STAR1 Weak"


def test_score_all_returns_one_entry_per_ticker(fixture_data):
    out = score_all(fixture_data)
    assert set(out.keys()) == {"AAPL", "RKLB"}


# ── Currency mismatch (e.g. ADRs like TSM) ────────────────────────────────

def test_currency_mismatch_skips_dcf(aapl):
    adr = dict(aapl)
    adr["currency_mismatch"] = True
    adr["financial_currency"] = "TWD"
    adr["currency"] = "USD"

    oe = compute_owner_earnings(adr)
    iv = compute_intrinsic_value(adr, oe)
    assert iv.currency_mismatch is True
    assert iv.iv_cons is None
    assert iv.mos is None


def test_currency_mismatch_t11_t12_emit_explanatory_note(aapl):
    adr = dict(aapl)
    adr["currency_mismatch"] = True
    adr["financial_currency"] = "TWD"
    adr["currency"] = "USD"

    oe = compute_owner_earnings(adr)
    iv = compute_intrinsic_value(adr, oe)
    t11_score, t11_note = tenet_t11_intrinsic_value(adr, oe, iv)
    t12_score, t12_note = tenet_t12_margin_of_safety(adr, {"T3": 5, "T7": 5, "T9": 5}, iv)

    assert t11_score == 3
    assert "TWD" in t11_note and "USD" in t11_note
    assert t12_score == 2
    assert "currency mismatch" in t12_note.lower()


def test_currency_mismatch_t3_skipped(aapl):
    adr = dict(aapl)
    adr["currency_mismatch"] = True
    adr["financial_currency"] = "TWD"
    adr["currency"] = "USD"

    score, note = tenet_t3_moat(adr, compute_roic(adr))
    assert score == 5
    assert "TWD" in note and "USD" in note


def test_currency_mismatch_t4_skipped(aapl):
    adr = dict(aapl)
    adr["currency_mismatch"] = True
    adr["financial_currency"] = "TWD"
    adr["currency"] = "USD"

    score, note = tenet_t4_capital_allocation(adr, compute_roic(adr))
    assert score == 5
    assert "TWD" in note and "USD" in note


def test_currency_mismatch_t8_skipped(aapl):
    adr = dict(aapl)
    adr["currency_mismatch"] = True
    adr["financial_currency"] = "TWD"
    adr["currency"] = "USD"

    oe = compute_owner_earnings(adr)
    score, note = tenet_t8_owner_earnings(adr, oe)
    assert score == 5
    assert "TWD" in note and "USD" in note


def test_no_currency_mismatch_field_preserves_old_behavior(aapl):
    """Fixtures without the currency_mismatch field must score identically
    to before — confirms the change is backward-compatible."""
    assert "currency_mismatch" not in aapl
    iv = compute_intrinsic_value(aapl, compute_owner_earnings(aapl))
    assert iv.currency_mismatch is False


# ── Snapshot test: byte-identical to the golden output ────────────────────

def test_report_matches_golden(fixture_data):
    """The full formatted report must match the golden output exactly,
    proving the refactor preserved behavior."""
    import re

    scorecards = score_all(fixture_data)
    actual = format_summary_table(scorecards, "<DATE>") + "\n"
    actual += format_detailed_report(scorecards, "<DATE>") + "\n"

    golden = (FIXTURES / "buffett_golden.txt").read_text()
    # Strip both to <DATE> for date-stable comparison.
    actual_norm = re.sub(r"\d{4}-\d{2}-\d{2}", "<DATE>", actual)
    assert actual_norm == golden
