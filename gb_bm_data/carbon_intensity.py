"""Wrapper for the (unrelated-org, public, no-auth) Carbon Intensity API,
used here for historical GB generation mix (wind/solar/gas/nuclear %) since
BMRS does not expose an LOLP or wind-mix endpoint directly."""
from __future__ import annotations

import time
from datetime import date, datetime, timedelta

import pandas as pd

from gb_bm_data._http import DEFAULT_BACKOFF_SECONDS, DEFAULT_MAX_RETRIES, get_json
from gb_bm_data._settlement import to_settlement

BASE_URL = "https://api.carbonintensity.org.uk/generation"
CHUNK_DAYS = 30


class CarbonIntensityClient:
    def __init__(self, base_url: str = BASE_URL, sleep_seconds: float = 1.0,
                 max_retries: int = DEFAULT_MAX_RETRIES,
                 backoff_seconds: float = DEFAULT_BACKOFF_SECONDS):
        self.base_url = base_url
        self.sleep_seconds = sleep_seconds
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds

    def get_generation_mix(self, start: date, end: date, utc_index: bool = False) -> pd.DataFrame:
        """Fuel-type generation as % of mix per half-hour, chunked 30 days per
        call. settlementDate and settlementPeriod are the official ones (period 1
        starts at local midnight, 23:00 UTC the day before in British Summer
        Time), so they join directly to BMRS system prices. Pass utc_index=True
        for the older numbering, where period 1 starts at 00:00 UTC and the date
        is the UTC date, which is two periods behind in summer."""
        rows: list[dict] = []
        current = start if utc_index else start - timedelta(days=1)
        while current <= end:
            chunk_end = min(current + timedelta(days=CHUNK_DAYS - 1), end)
            # The API returns periods ending by "to", so 23:30Z as "to" loses the day's last half hour.
            until = chunk_end + timedelta(days=1)
            url = f"{self.base_url}/{current.isoformat()}T00:00Z/{until.isoformat()}T00:00Z"
            data = get_json(url, headers={"Accept": "application/json"}, max_retries=self.max_retries,
                             backoff_seconds=self.backoff_seconds).get("data", [])
            rows.extend(r for r in (self._parse_row(row) for row in data) if r is not None)
            if self.sleep_seconds:
                time.sleep(self.sleep_seconds)
            current += timedelta(days=CHUNK_DAYS)

        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows)
        if utc_index:
            minutes = df["from"].dt.hour * 60 + df["from"].dt.minute
            df["settlementDate"] = df["from"].dt.strftime("%Y-%m-%d")
            df["settlementPeriod"] = (minutes // 30) + 1
        else:
            df["settlementDate"], df["settlementPeriod"] = to_settlement(df["from"])
            df = df[(df["settlementDate"] >= start.isoformat()) & (df["settlementDate"] <= end.isoformat())]
        df = df.drop(columns="from").drop_duplicates(subset=["settlementDate", "settlementPeriod"])
        return df.sort_values(["settlementDate", "settlementPeriod"]).reset_index(drop=True)

    @staticmethod
    def _parse_row(row: dict) -> dict | None:
        from_str = row.get("from", "")
        if not from_str:
            return None
        dt = pd.Timestamp(datetime.fromisoformat(from_str.replace("Z", "+00:00"))).tz_convert("UTC")
        mix = {item["fuel"]: item["perc"] for item in row.get("generationmix", [])}
        return {
            "from": dt,
            "wind_pct": mix.get("wind", float("nan")),
            "solar_pct": mix.get("solar", float("nan")),
            "gas_pct": mix.get("gas", float("nan")),
            "nuclear_pct": mix.get("nuclear", float("nan")),
            "imports_pct": mix.get("imports", float("nan")),
        }
