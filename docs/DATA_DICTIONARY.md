# Data dictionary

Column names are those returned by the clients. The machine-readable version is `gb_bm_data/schema.py` (`SCHEMAS`, `validate`). Ranges are sanity bounds chosen for this package, not limits published by the sources.

A settlement day is a Europe/London calendar day: 48 half-hour periods, 46 on the spring clock change and 50 on the autumn one. Period 1 starts at local midnight. `validate` does not report missing periods; compare the row count with `expected_periods(day)`.

Checked against live data on 23 December 2026: 20 October to 20 November 2026 for all three tables, and system prices for 9 September 2021, 12 December 2022, 8 January 2025 and 29 March 2026. Every value was inside the ranges below.

## system_prices (`BMRSClient.get_system_prices`)

| Column | Type | Unit | Range |
|---|---|---|---|
| settlementDate | ISO date string | local day | valid date |
| settlementPeriod | int | none | 1 to 50 |
| systemBuyPrice, systemSellPrice | float | GBP/MWh | -1000 to 10000 |
| netImbalanceVolume | float | MWh | -10000 to 10000 |
| totalAcceptedOfferVolume | float | MWh | 0 to 20000 |
| totalAcceptedBidVolume | float | MWh | -20000 to 0 |
| approx_cost_gbp | float | GBP | none; derived as offer volume x SBP + abs(bid volume) x SSP, an estimate and not a settled cost |

Other API columns pass through unvalidated. Some, such as `replacementPrice`, are often empty.

## demand_outturn (`BMRSClient.get_demand_outturn`)

The 5-minute `/generation/outturn` feed, averaged to half hours.

| Column | Type | Unit | Range |
|---|---|---|---|
| settlementDate | ISO date string | local day | valid date |
| settlementPeriod | int | none | 1 to 50 |
| demand_mw | int | MW | 0 to 100000 |

## generation_mix (`CarbonIntensityClient.get_generation_mix`)

| Column | Type | Unit | Range |
|---|---|---|---|
| settlementDate | ISO date string | local day | valid date |
| settlementPeriod | int | none | 1 to 50 |
| wind_pct, solar_pct, gas_pct, nuclear_pct, imports_pct | float, may be empty | percent of mix | 0 to 100 |

Other fuels in the source are dropped. A fuel the source omits is left empty, not zero.

## demand_forecast (`NESODataPortalClient.get_historic_day_ahead_demand_forecast`)

Returned as the NESO Datastore sends it, so `validate` has no schema for it. Field types from the Datastore metadata: `DAYSAHEAD` int, `TARGETDATE` date, `FORECASTDEMAND` int (MW), `CARDINALPOINT` text, `CP_TYPE` text, `CP_ST_TIME` and `CP_END_TIME` numeric (930 means 09:30), `F_Point` text, `FORECAST_TIMESTAMP` timestamp. Cardinal points are not settlement periods.

**On 23 December 2026 this table returned 0 rows**, through this client and through a direct API call. Values could not be checked. Test for an empty frame before using it.
