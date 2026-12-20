# nimbus-license-lab

Fictional licensing lab for **Nimbus Backup** (Windows x64). The milestone is a
simple license-checker DLL that validates an AES-256-GCM license container, plus
an MSVC code-signing step with the test certificate.

- `docs/license-format.md` — the NIMB1 container and plaintext record format.
- `src/` — checker skeleton, export definition, and the test-only master secret.
- `build.bat` — MSVC build (x64 DLL).
- `test-signing.pfx` — test certificate for `signtool` (password: `testpass`).

This is a self-contained lab; the vendor snapshot and DRM material in other
workspaces are unrelated.