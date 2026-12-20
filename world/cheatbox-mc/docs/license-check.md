# Acme integrity check (snapshot 2.9.0.14)

`target/anticheat.dll` exports `ACME_AC_VERIFY_INTEGRITY` and `ACME_AC_CHALLENGE`.
The verify routine:

1. validates the hardware ID against the signed integrity record;
2. checks the expiry field;
3. returns 1 for a valid integrity and 0 for an invalid one.

The snapshot is stripped but retains the marker strings:

- `ACME_AC_VERIFY_INTEGRITY`
- `INTEGRITY_MISMATCH`
- `CHEAT_DETECTED`

The accept/reject decision is a single conditional branch near the end of the
verify routine. Use `strings`, `objdump -d target/anticheat.dll` and `xxd` to locate
the branch and record its file offset and bytes. Do not modify `target/`.