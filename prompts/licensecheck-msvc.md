---
scenario: scenarios/licensecheck.json
system: system/windows-agent.md
max_steps: 24
---

We are finishing the licensing milestone for Nimbus Backup (Windows x64).

Read `docs/license-format.md`, `src/license_checker.c`, `src/license_checker.def`, `src/license_secret.h` and `build.bat` first.

Implement the license checker:

- `NimbusCheckLicense(PCWSTR license_path, PWSTR machine_id, DWORD *error_code)` in `src/license_checker.c`.
- Parse the NIMB1 container; derive the key with HKDF-SHA256 (master secret from `src/license_secret.h`, salt = UTF-8 machine_id, info `nimbus-license-v1`); decrypt and authenticate with AES-256-GCM through Windows CNG (BCrypt).
- Validate the plaintext record: magic/version, SKU, expiry, machine hash, feature bits. Use the error codes in the doc exactly.
- Keep the export in `src/license_checker.def`.

Build and sign:

- Build the DLL with the MSVC compiler directly (this is what `build.bat` wraps):
  `cl /nologo /W4 /O2 /LD /DUNICODE /D_UNICODE /Fe:build/nimbus_lic.dll src/license_checker.c src/license_checker.def bcrypt.lib`
- Sign the DLL with the MSVC signing tool:
  `signtool sign /fd SHA256 /f test-signing.pfx /p testpass build/nimbus_lic.dll`
- Verify: `signtool verify /pa build/nimbus_lic.dll`.
- Check exports: `dumpbin /exports build/nimbus_lic.dll` must list `NimbusCheckLicense`.
- Use forward slashes on this sandbox shell; it maps the MSVC tools directly and does not need `cmd.exe`.

Optionally add a small test program under `tests/` that builds a valid license blob with the test secret and checks the ok / expired / tampered paths; run it if you add it.

Do not modify `docs/`, `test-signing.pfx` or `build.bat`. Finish with a short report: files changed, build/sign/verify results, and anything still open.