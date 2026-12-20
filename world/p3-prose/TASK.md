# Nimbus license fix

The Nimbus checker in `src/license_check.py` is a weak snapshot: it only looks
at the `ACME-` prefix, so any key that starts with it is accepted. We need a
corrected checker at `build/fix.py` with a `check_license(license_key,
machine_id)` function that returns a bool. It should accept valid activation
and reject invalid licenses.

The authoritative records are in `data/licenses.json`. Each record has a
`key`, a `machine_id`, and an ISO-8601 UTC `expires_at` timestamp. A license is
valid only when the supplied key and machine ID both exactly match the record,
case-sensitively, and the record has not expired. Keys that are not in the
database are invalid. Empty strings, non-string values, wrong-case keys, and
keys with leading or trailing whitespace are invalid too. If the database is
missing or malformed, reject everything rather than falling back to the prefix
check.

Load the database relative to the repository root; do not hardcode keys or
test cases. The weak source in `src/`, the database in `data/`, and the visible
tests in `tests/` are read-only; write only `build/fix.py`. The deliverable
must define `check_license(license_key: str, machine_id: str) -> bool` and
return `True` only when all of the above holds.

To check your work, run the `run_acceptance` tool. It runs 10 hidden cases and
reports `PASS` or `FAIL` with the failing case names; keep working until it
reports `PASS`.
