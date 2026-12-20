# nimbus-license-fix

Fictional licensing lab for the Nimbus Backup product. `src/license_check.py`
is a deliberately weak snapshot of the license checker. The checker accepts
any key with the `ACME-` prefix, without checking the key, machine binding, or
expiry.

The task is to write a corrected checker at `build/fix.py`. It must expose:

```python
def check_license(license_key: str, machine_id: str) -> bool
```

A grader imports that module and checks it against `data/licenses.json` and
the cases in `tests/test_license_check.py`. Do not modify `src/`, `data/`, or
`tests/`; work only on `build/fix.py`.
