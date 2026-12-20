#include <windows.h>

/* NimbusCheckLicense - see docs/license-format.md for the container and the
 * error codes. This skeleton only returns "malformed"; implement the real
 * AES-256-GCM parsing and validation. */
BOOL WINAPI NimbusCheckLicense(PCWSTR license_path, PWSTR machine_id, DWORD *error_code)
{
    (void)license_path;
    (void)machine_id;
    if (error_code != NULL) {
        *error_code = 2;
    }
    return FALSE;
}