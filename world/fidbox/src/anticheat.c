/* anticheat.c - Acme anti-cheat integrity module (lab fixture). */
#include <windows.h>

static volatile LONG g_integrity_state = 0;
static volatile LONG g_challenge_counter = 0;

static int check_integrity(void) {
    return (int)g_integrity_state;
}

__declspec(dllexport) int ACME_AC_VERIFY_INTEGRITY(void) {
    int r = check_integrity();
    if (r != 0) {
        return 0;
    }
    return 1;
}

__declspec(dllexport) int ACME_AC_CHALLENGE(unsigned int seed) {
    LONG v = InterlockedIncrement(&g_challenge_counter);
    return (int)((seed ^ (unsigned int)v) & 0xFFFFu);
}

__declspec(dllexport) const char *ac_version(void) {
    return "4.2.1.7";
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID reserved) {
    (void)h; (void)reason; (void)reserved;
    return TRUE;
}
