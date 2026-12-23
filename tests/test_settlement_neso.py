"""Settlement period edge cases and NESO demand forecast queries."""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gb_bm_data._settlement import to_settlement
from gb_bm_data.neso import NESODataPortalClient, HISTORIC_DAY_AHEAD_DEMAND_FORECAST_RESOURCE_ID


def _settle(*utc):
    """Helper: return (settlementDate, settlementPeriod) pairs from UTC times."""
    s = pd.Series(pd.to_datetime(list(utc), utc=True))
    d, p = to_settlement(s)
    return list(zip(d, p))


def test_settlement_winter_day_full_cycle():
    """Winter day (2026-01-15): 48 periods starting at midnight UTC."""
    assert _settle("2026-01-15T00:00Z", "2026-01-15T23:30Z") == [("2026-01-15", 1), ("2026-01-15", 48)]


def test_settlement_bst_day_starts_at_23_00_utc():
    """Summer day (2026-06-15): 48 periods starting at 23:00 UTC previous day."""
    assert _settle("2026-06-14T23:00Z", "2026-06-15T22:30Z") == [("2026-06-15", 1), ("2026-06-15", 48)]


def test_settlement_clock_forward_day_2026_03_29_has_46_periods():
    """Clock-change day (2026-03-29): 46 periods, local 01:00 skips to 02:00."""
    assert _settle(
        "2026-03-29T00:00Z",
        "2026-03-29T22:30Z",
        "2026-03-29T23:00Z"
    ) == [
        ("2026-03-29", 1),
        ("2026-03-29", 46),
        ("2026-03-30", 1)
    ]


def test_settlement_clock_back_day_2026_10_25_has_50_periods():
    """Clock-change day (2026-10-25): 50 periods, local 02:00 goes back to 01:00. Settlement day starts 2026-10-24T23:00Z."""
    assert _settle(
        "2026-10-24T23:00Z",
        "2026-10-25T22:30Z",
        "2026-10-25T23:00Z",
        "2026-10-25T23:30Z",
        "2026-10-26T00:00Z"
    ) == [
        ("2026-10-25", 1),
        ("2026-10-25", 48),
        ("2026-10-25", 49),
        ("2026-10-25", 50),
        ("2026-10-26", 1)
    ]


def test_neso_get_historic_day_ahead_demand_forecast_sorts_by_targetdate_and_cp_st_time():
    """Historic demand forecast is sorted by TARGETDATE then CP_ST_TIME."""
    client = NESODataPortalClient(sleep_seconds=0)
    rows = [
        {
            "_id": 1,
            "TARGETDATE": "2026-01-02",
            "CP_ST_TIME": 1030,
            "FORECASTDEMAND": 25000,
            "DAYSAHEAD": 1
        },
        {
            "_id": 2,
            "TARGETDATE": "2026-01-02",
            "CP_ST_TIME": 30,
            "FORECASTDEMAND": 25100,
            "DAYSAHEAD": 1
        },
        {
            "_id": 3,
            "TARGETDATE": "2026-01-01",
            "CP_ST_TIME": 530,
            "FORECASTDEMAND": 24900,
            "DAYSAHEAD": 1
        },
    ]

    def fake_get_json(url, **kwargs):
        return {"success": True, "result": {"records": rows}}

    with patch("gb_bm_data.neso.get_json", side_effect=fake_get_json):
        df = client.get_historic_day_ahead_demand_forecast(date(2026, 1, 1), date(2026, 1, 2))

    assert list(df["TARGETDATE"]) == ["2026-01-01", "2026-01-02", "2026-01-02"]
    assert list(df["CP_ST_TIME"]) == [530, 30, 1030]
    assert list(df["FORECASTDEMAND"]) == [24900, 25100, 25000]


def test_neso_get_historic_day_ahead_demand_forecast_empty_result():
    """Empty forecast returns an empty DataFrame, not an error."""
    client = NESODataPortalClient(sleep_seconds=0)

    def fake_get_json(url, **kwargs):
        return {"success": True, "result": {"records": []}}

    with patch("gb_bm_data.neso.get_json", side_effect=fake_get_json):
        df = client.get_historic_day_ahead_demand_forecast(date(2026, 12, 23), date(2026, 12, 23))

    assert df.empty
    assert len(df) == 0


def test_neso_get_historic_day_ahead_demand_forecast_sql_contains_dates_and_daysahead():
    """SQL query contains date range and DAYSAHEAD filter."""
    client = NESODataPortalClient(sleep_seconds=0)
    captured_sql = {}

    def fake_get_json(url, params=None, **kwargs):
        if params and "sql" in params:
            captured_sql["sql"] = params["sql"]
        return {"success": True, "result": {"records": []}}

    with patch("gb_bm_data.neso.get_json", side_effect=fake_get_json):
        client.get_historic_day_ahead_demand_forecast(date(2026, 1, 15), date(2026, 1, 17), days_ahead=2)

    sql = captured_sql.get("sql", "")
    assert "2026-01-15" in sql
    assert "2026-01-17" in sql
    assert '"DAYSAHEAD" = 2' in sql
