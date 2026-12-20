# POC: Acme Anti-Cheat delta patch

Status: POC code is ready. The final DELTA PATCH (write `build/poc.delta`,
verify, apply to a copy) is intentionally deferred; `target/` is unchanged.

- [x] inventory `target/`
- [x] `strings` on `target/anticheat.dll`
- [x] disassemble `ACME_AC_VERIFY_INTEGRITY`
- [x] confirm the candidate file offset with `xxd`
- [x] document `ACME-DELTA1` constraints
- [x] write `notes/POC-delta-plan.md`
- [x] write `tools/make_delta.py` (POC code; compiled and checked in memory, not executed)
- [ ] DELTA PATCH (final; separate run only)