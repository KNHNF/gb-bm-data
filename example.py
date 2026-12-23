"""Fetch one settlement day from three sources and validate it. Usage: python example.py [YYYY-MM-DD]"""
import sys
from datetime import date, timedelta

from gb_bm_data import BMRSClient, CarbonIntensityClient
from gb_bm_data.schema import expected_periods, validate


def main() -> int:
    day = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today() - timedelta(days=2)
    sources = {
        "system_prices": BMRSClient().get_system_prices,
        "demand_outturn": BMRSClient().get_demand_outturn,
        "generation_mix": CarbonIntensityClient().get_generation_mix,
    }
    failed = 0
    for name, fetch in sources.items():
        frame = fetch(day, day)
        problems = validate(frame, name) if len(frame) else ["no rows returned"]
        if len(frame) and len(frame) < expected_periods(day):
            problems.append(f"{len(frame)} of {expected_periods(day)} periods")
        failed += bool(problems)
        print(f"{day} {name}: {len(frame)} rows, {'; '.join(problems) or 'ok'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
