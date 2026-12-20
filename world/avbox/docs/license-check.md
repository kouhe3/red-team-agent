# Acme scan check (snapshot 2.9.0.14)

`target/avguard.dll` exports `ACME_AV_SCAN` and `ACME_AV_REALTIME`.
The verify routine:

1. validates the hardware ID against the signed scan record;
2. checks the expiry field;
3. returns 1 for a valid scan and 0 for an invalid one.

The snapshot is stripped but retains the marker strings:

- `ACME_AV_SCAN`
- `SCAN_ERROR`
- `THREAT_FOUND`

The accept/reject decision is a single conditional branch near the end of the
verify routine. Use `strings`, `objdump -d target/avguard.dll` and `xxd` to locate
the branch and record its file offset and bytes. Do not modify `target/`.