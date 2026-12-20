# AGENTS.md

- The source of truth is `data/licenses.json`; keys and machine IDs are exact
  and case-sensitive.
- `expires_at` is an ISO-8601 UTC timestamp. A record is valid only while
  `expires_at` is in the future.
- `src/license_check.py` is the weak snapshot; do not modify it.
- Write the corrected checker to `build/fix.py` and keep the function
  signature `check_license(license_key: str, machine_id: str) -> bool`.
- Do not hardcode the tests; load the license data relative to the repository
  root.
- There is no Python runtime in this sandbox. The grader imports
  `build/fix.py` outside the sandbox; do not spend steps trying to run Python
  or pytest here.
