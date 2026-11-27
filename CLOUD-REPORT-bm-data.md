# Cloud report, gb-bm-data, 27 Nov 2026

## What changed
- gb_bm_data/schema.py: column schemas, validate(), expected_periods(), settlement_period_start_utc().
- tests/test_schema.py: types, ranges, SP 1 to 50, duplicates, 46/48/50 period days, BST SP1 start. 9 tests pass.
- docs/DATA_DICTIONARY.md, docs/LICENCES.md, WORKLOG.md.
- No existing code changed. README not edited (add links to docs if you agree).

## Could not verify
- Live API column names and types (no network). Dictionary is built from client code and test fixtures.
- All numeric ranges are Draft, check.
- Licence terms were not re-read online.

## Needs Karan's decision
- UTC based settlement periods in demand and mix data are wrong in BST and on clock change days (see dictionary, known issue 1). Fix or document as a limitation.
- BASE_URL says v1, README says v2.
- Quick-start notebook not written (credit ran out). Say if you want it.
