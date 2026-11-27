# Data dictionary

Column names are exactly those returned by the clients. Machine-readable
version: `gb_bm_data/schema.py` (`SCHEMAS`, `validate`). Ranges are sanity
bounds, marked Draft, check where they are assumptions, not API guarantees.

Settlement day: GB settlement dates are Europe/London local days. A day has
48 half-hour settlement periods (SP), 46 on the spring clock change and 50 on
the autumn one. SP1 starts at local midnight (23:00 UTC the previous day in
British Summer Time).

## system_prices (BMRS DISEBSP, `BMRSClient.get_system_prices`)

Grain: one row per settlement date and settlement period.

| Column | Type | Unit | Allowed range | Notes |
|---|---|---|---|---|
| settlementDate | ISO date string | local day | valid date | Europe/London settlement day |
| settlementPeriod | int | none | 1 to 50 | 1 to 46 or 1 to 50 on clock change days |
| systemBuyPrice | float | GBP/MWh | -1000 to 10000 (Draft, check) | System buy price (SBP) |
| systemSellPrice | float | GBP/MWh | -1000 to 10000 (Draft, check) | System sell price (SSP) |
| netImbalanceVolume | float | MWh | -10000 to 10000 (Draft, check) | Signed |
| totalAcceptedOfferVolume | float | MWh | 0 to 20000 (Draft, check) | Non-negative |
| totalAcceptedBidVolume | float | MWh | -20000 to 0 (Draft, check) | Negative by convention, code uses abs() |
| approx_cost_gbp | float | GBP | none | Derived: offer_vol * SBP + abs(bid_vol) * SSP. Approximation, not a settled cost |

The raw API may return further columns; they pass through unvalidated.

## demand_outturn (`BMRSClient.get_demand_outturn`)

Grain: one row per settlement date and period. Source is the 5-minute
`/generation/outturn` feed averaged to 30 minutes.

| Column | Type | Unit | Range | Notes |
|---|---|---|---|---|
| settlementDate | ISO date string | day | valid date | See known issue 1 |
| settlementPeriod | int | none | 1 to 48 | See known issue 1 |
| demand_mw | int | MW | 0 to 100000 (Draft, check) | Mean, rounded to integer |

## generation_mix (`CarbonIntensityClient.get_generation_mix`)

| Column | Type | Unit | Range |
|---|---|---|---|
| settlementDate | ISO date string | day | valid date |
| settlementPeriod | int | none | 1 to 48 |
| wind_pct, solar_pct, gas_pct, nuclear_pct, imports_pct | float | percent of mix | 0 to 100 |

Other fuels in the source are dropped. Missing fuels default to 0.0, so a
missing fuel cannot be told apart from a true zero.

## demand_forecast (`NESODataPortalClient.get_historic_day_ahead_demand_forecast`)

Returned unmodified from the NESO CKAN Datastore, so it has no enforced
schema in this package. Fields seen in the test fixture: `_id`, `DAYSAHEAD`
(int), `TARGETDATE` (date string), `FORECASTDEMAND` (MW, int), `CARDINALPOINT`
(string), `CP_TYPE` (string), `CP_ST_TIME` and `CP_END_TIME` (int, HHMM style,
for example 930). Types in the live feed not verified (no network in this
session). Cardinal points are not settlement periods, so they cannot be joined
on settlementPeriod without a mapping.

## Known issues found while documenting (not fixed, no change to behaviour)

1. Settlement period and date are derived from UTC clock time in
   `get_demand_outturn` and `_parse_row`. During British Summer Time local SP1
   starts at 23:00 UTC, so periods are shifted by two against BMRS settlement
   periods, and clock change days always yield 48 periods instead of 46 or 50.
   Joining demand or mix data to system_prices on (date, SP) is wrong in BST
   unless converted. Needs Karan's decision before any fix, since the
   dissertation results may depend on current behaviour.
2. `client.BASE_URL` ends in `/api/v1` but the README says v2. Not checked
   against the live API (no network access to it in this session).
3. Demand query window `T00:00Z` to `T23:59Z` is UTC, same cause as issue 1.
