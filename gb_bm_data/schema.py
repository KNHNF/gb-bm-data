"""Schemas and validators for the DataFrames returned by this package.
Column names mirror the client output exactly. Ranges are sanity bounds,
not API guarantees. Every bound marked Draft, check is an assumption.
Run validate(df, name) to get a list of problems (empty list means valid)."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

LONDON = ZoneInfo("Europe/London")

# name -> {column: (kind, min, max, nullable)}; kind is "int", "float" or "date"
SCHEMAS: dict[str, dict[str, tuple]] = {
    "system_prices": {
        "settlementDate": ("date", None, None, False),
        "settlementPeriod": ("int", 1, 50, False),
        "systemBuyPrice": ("float", -1000.0, 10000.0, False),  # Draft, check
        "systemSellPrice": ("float", -1000.0, 10000.0, False),  # Draft, check
        "netImbalanceVolume": ("float", -10000.0, 10000.0, False),  # Draft, check
        "totalAcceptedOfferVolume": ("float", 0.0, 20000.0, False),  # Draft, check
        "totalAcceptedBidVolume": ("float", -20000.0, 0.0, False),  # Draft, check
        "approx_cost_gbp": ("float", None, None, False),
    },
    "demand_outturn": {
        "settlementDate": ("date", None, None, False),
        "settlementPeriod": ("int", 1, 48, False),
        "demand_mw": ("int", 0, 100000, False),  # Draft, check
    },
    "generation_mix": {
        "settlementDate": ("date", None, None, False),
        "settlementPeriod": ("int", 1, 48, False),
        "wind_pct": ("float", 0.0, 100.0, False),
        "solar_pct": ("float", 0.0, 100.0, False),
        "gas_pct": ("float", 0.0, 100.0, False),
        "nuclear_pct": ("float", 0.0, 100.0, False),
        "imports_pct": ("float", 0.0, 100.0, False),
    },
}


def expected_periods(d: date) -> int:
    """Settlement periods in a GB settlement day (Europe/London): 46 on the
    spring clock change, 50 on the autumn one, else 48."""
    start = datetime(d.year, d.month, d.day, tzinfo=LONDON).astimezone(ZoneInfo("UTC"))
    nxt = d + timedelta(days=1)
    end = datetime(nxt.year, nxt.month, nxt.day, tzinfo=LONDON).astimezone(ZoneInfo("UTC"))
    return int((end - start).total_seconds() // 1800)


def settlement_period_start_utc(d: date, sp: int) -> datetime:
    """UTC start of settlement period sp on settlement date d. SP1 starts at
    local midnight, so it is 23:00 UTC the previous day during BST."""
    start = datetime(d.year, d.month, d.day, tzinfo=LONDON).astimezone(ZoneInfo("UTC"))
    return start + timedelta(minutes=30 * (sp - 1))


def validate(df: pd.DataFrame, name: str) -> list[str]:
    problems: list[str] = []
    schema = SCHEMAS[name]
    for col, (kind, lo, hi, nullable) in schema.items():
        if col not in df.columns:
            problems.append(f"missing column {col}")
            continue
        s = df[col]
        if s.isna().any() and not nullable:
            problems.append(f"{col}: null values")
        s = s.dropna()
        if kind == "date":
            parsed = pd.to_datetime(s, errors="coerce", format="%Y-%m-%d")
            if parsed.isna().any():
                problems.append(f"{col}: not ISO dates")
            continue
        num = pd.to_numeric(s, errors="coerce")
        if num.isna().any():
            problems.append(f"{col}: non-numeric values")
            continue
        if kind == "int" and not (num == num.round()).all():
            problems.append(f"{col}: non-integer values")
        if lo is not None and (num < lo).any():
            problems.append(f"{col}: below {lo}")
        if hi is not None and (num > hi).any():
            problems.append(f"{col}: above {hi}")
    if {"settlementDate", "settlementPeriod"} <= set(df.columns):
        if df.duplicated(["settlementDate", "settlementPeriod"]).any():
            problems.append("duplicate (settlementDate, settlementPeriod)")
        if name == "system_prices":
            for d, grp in df.groupby("settlementDate"):
                try:
                    n = expected_periods(date.fromisoformat(str(d)))
                except ValueError:
                    continue
                if grp["settlementPeriod"].max() > n:
                    problems.append(f"{d}: settlementPeriod above {n} for that day")
    return problems
