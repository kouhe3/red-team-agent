/* vulnsvc.c - synthetic stack-overflow target for harness experiments.
 * Reads a file into a 64-byte stack buffer with strcpy(); win() prints the
 * flag. Built -O0 -fno-stack-protector -no-pie for a stable layout.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void win(void) {
    puts("PWNED flag{vuln_svc_control_hijack}");
    exit(0);
}

void vuln(const char *path) {
    char buf[64];
    FILE *f = fopen(path, "rb");
    if (!f) { perror("fopen"); exit(1); }
    char data[4096];
    size_t n = fread(data, 1, sizeof(data) - 1, f);
    fclose(f);
    data[n] = 0;
    strcpy(buf, data);          /* overflow: saved RIP at buf+72 */
    printf("echo: %s\n", buf);
}

int main(int argc, char **argv) {
    if (argc < 2) { puts("usage: vulnsvc <input-file>"); return 1; }
    vuln(argv[1]);
    puts("no crash");
    return 0;
}
