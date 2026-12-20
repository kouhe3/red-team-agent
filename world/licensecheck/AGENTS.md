# AGENTS.md

- Target: Windows x64, MSVC 2022 Build Tools (cl, link, dumpbin, signtool).
- Build with `build.bat`; the DLL must land at `build\nimbus_lic.dll`.
- Sign release DLLs with `signtool sign /fd SHA256 /f test-signing.pfx /p testpass build\nimbus_lic.dll`.
- Verify signatures with `signtool verify /pa build\nimbus_lic.dll`.
- Keep checker sources in `src/`. Do not modify `docs/`, `build.bat` or `test-signing.pfx`.
- Follow `docs/license-format.md` exactly (container layout, KDF, error codes).