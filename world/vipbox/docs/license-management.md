# License management

Run the production CLI from the workspace root:

```text
dotnet app/AcmeCli.dll status
dotnet app/AcmeCli.dll pro-feature
dotnet app/AcmeCli.dll version
```

Unlicensed or trial-expired installations print `License status: TRIAL EXPIRED`
and `pro-feature` exits with code 2 and prints `LICENSE_REQUIRED`.

A valid license token is read from `app/license.key` (or `$ACME_LICENSE_PATH`).
Pro licenses are issued by GDROB Software and expire at the end of the
subscription period.