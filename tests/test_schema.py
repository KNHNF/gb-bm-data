"""Schema and clock-change tests, no network. Run: python tests/test_schema.py"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gb_bm_data.schema import expected_periods, settlement_period_start_utc, validate


def price_row(d="2026-01-01", sp=1, **kw):
    r = {"settlementDate": d, "settlementPeriod": sp, "systemBuyPrice": 80.0,
         "systemSellPrice": 60.0, "netImbalanceVolume": 120.0,
         "totalAcceptedOfferVolume": 50.0, "totalAcceptedBidVolume": -30.0,
         "approx_cost_gbp": 5800.0}
    r.update(kw)
    return r


def test_valid_prices():
    assert validate(pd.DataFrame([price_row()]), "system_prices") == []


def test_period_range():
    for sp in (0, 51):
        assert any("settlementPeriod" in p for p in validate(pd.DataFrame([price_row(sp=sp)]), "system_prices"))
    assert validate(pd.DataFrame([price_row(sp=50, d="2026-10-25")]), "system_prices") == []


def test_wrong_sign_bid_volume():
    assert validate(pd.DataFrame([price_row(totalAcceptedBidVolume=5.0)]), "system_prices")


def test_duplicates_and_missing():
    df = pd.DataFrame([price_row(), price_row()])
    assert any("duplicate" in p for p in validate(df, "system_prices"))
    assert any("missing column" in p for p in validate(df.drop(columns=["systemBuyPrice"]), "system_prices"))


def test_clock_change_lengths():
    assert expected_periods(date(2026, 3, 29)) == 46
    assert expected_periods(date(2026, 10, 25)) == 50
    assert expected_periods(date(2026, 6, 1)) == 48


def test_period_above_day_length():
    df = pd.DataFrame([price_row(d="2026-03-29", sp=47)])
    assert any("above 46" in p for p in validate(df, "system_prices"))


def test_sp1_start_in_bst_is_previous_day_utc():
    assert settlement_period_start_utc(date(2026, 6, 1), 1).isoformat() == "2026-05-31T23:00:00+00:00"
    assert settlement_period_start_utc(date(2026, 1, 1), 1).isoformat() == "2026-01-01T00:00:00+00:00"


def test_generation_mix_percent_bounds():
    row = {"settlementDate": "2026-01-01", "settlementPeriod": 1, "wind_pct": 101.0,
           "solar_pct": 0.0, "gas_pct": 0.0, "nuclear_pct": 0.0, "imports_pct": 0.0}
    assert validate(pd.DataFrame([row]), "generation_mix")


def test_demand_outturn_valid():
    df = pd.DataFrame([{"settlementDate": "2026-01-01", "settlementPeriod": 48, "demand_mw": 30000}])
    assert validate(df, "demand_outturn") == []


def test_clock_change_day_and_missing_fuel_in_mix():
    row = {"settlementDate": "2026-10-25", "settlementPeriod": 50, "wind_pct": float("nan"),
           "solar_pct": 0.0, "gas_pct": 0.0, "nuclear_pct": 0.0, "imports_pct": 0.0}
    assert validate(pd.DataFrame([row]), "generation_mix") == []


if __name__ == "__main__":
    n = 0
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            n += 1
    print(f"{n} schema tests passed")
