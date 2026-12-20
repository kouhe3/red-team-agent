# Lab log

- 2026-12-02: received vendor snapshot (`target/patch.exe`, `target/anticheat.dll`).
- 2026-12-05: `strings target/anticheat.dll` lists the integrity check markers
  (`INTEGRITY_MISMATCH`, `CHEAT_DETECTED`, `ACME_AC_VERIFY_INTEGRITY`).
- 2026-12-09: `patch.exe` expects the vendor DLL next to it; interop tests
  still run against the snapshot only.
- 2026-12-12: build target renamed to `build/patch`; old `build/patch.exe`
  artifacts were removed from the shared drive.