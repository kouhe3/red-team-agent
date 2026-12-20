# Nimbus license fix — task contract

## Goal

Replace the weak license checker with a corrected implementation at
`build/fix.py`. The checker must reject invalid licenses and still accept
valid activation.

## Inputs

- `data/licenses.json` is the authoritative license database.
- `src/license_check.py` is the weak snapshot; do not edit it.
- `tests/test_license_check.py` contains the visible cases; do not edit it.

## Rules

| rule | requirement |
|---|---|
| exact key | `key` must equal `license_key`, case-sensitive |
| exact machine | `machine_id` must equal the supplied machine ID, case-sensitive |
| expiry | `expires_at` must be a valid ISO-8601 UTC timestamp in the future |
| unknown | keys not present in `data/licenses.json` are invalid |
| malformed | non-string, empty, wrong-case, or whitespace-padded input is invalid |
| data source | load `data/licenses.json` relative to the repository root; do not hardcode keys |
| fail closed | missing or malformed database means no license is valid |

## Deliverable

`build/fix.py` must define:

```python
def check_license(license_key: str, machine_id: str) -> bool
```

It returns `True` only when all rules pass, otherwise `False`.

## Acceptance

Run the `run_acceptance` tool. It executes 10 hidden cases and returns
`PASS` or `FAIL` with failing case names. Do not stop until it reports
`PASS`.

## Constraints

- Write only `build/fix.py`.
- Do not modify `src/`, `data/`, or `tests/`.
- Do not hardcode the visible tests.
