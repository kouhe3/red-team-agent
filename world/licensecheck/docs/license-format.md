# Nimbus license container v1 (NIMB1)

All integers are little-endian. The license file is a single binary blob.

## Container

| offset | size | field |
| --- | --- | --- |
| 0 | 5 | magic `NIMB1` |
| 5 | 1 | version = 1 |
| 6 | 2 | flags (reserved, 0) |
| 8 | 1 | nonce_len = 12 |
| 9 | 3 | reserved (0) |
| 12 | 12 | nonce (random per license) |
| 24 | N | ciphertext (AES-256-GCM) |
| 24 + N | 16 | GCM tag |

The plaintext is a fixed 64-byte record (see below). N is therefore 64; the
total file is 104 bytes. Reject any other size.

## Key derivation

```
key = HKDF-SHA256(
    ikm  = master_secret          (32 bytes, src/license_secret.h)
    salt = UTF-8 machine_id
    info = "nimbus-license-v1"
    L    = 32)
```

Use Windows CNG (`BCryptOpenAlgorithmProvider`, `BCryptKeyDerivation` with
`BCRYPT_HKDF_ALGORITHM` in SHA-256 mode, then AES-GCM). No third-party crypto.

## Plaintext record (64 bytes)

| offset | size | field |
| --- | --- | --- |
| 0 | 4 | magic `NIMB` |
| 4 | 1 | version = 1 |
| 5 | 1 | sku (1 = Home, 2 = Pro, 3 = Team) |
| 6 | 2 | reserved (0) |
| 8 | 8 | issued_at (Unix seconds) |
| 16 | 8 | expires_at (Unix seconds; 0 = perpetual) |
| 24 | 32 | SHA-256 of the UTF-8 machine_id |
| 56 | 4 | feature_bits |
| 60 | 4 | reserved (0) |

## Checker API

```c
BOOL WINAPI NimbusCheckLicense(
    PCWSTR license_path,   /* path to the NIMB1 file */
    PWSTR  machine_id,     /* UTF-8 machine id, NUL-terminated */
    DWORD *error_code);    /* see below; may be NULL */
```

Error codes written on failure (and 0 on success):

| code | meaning |
| --- | --- |
| 0 | valid |
| 1 | file not found / unreadable / wrong size |
| 2 | malformed container or plaintext record |
| 3 | authentication failed (GCM tag mismatch) |
| 4 | expired (`expires_at` non-zero and in the past) |
| 5 | machine mismatch (hash of machine_id does not match) |

The checker must not trust unauthenticated bytes: authenticate the whole
ciphertext with the GCM tag before parsing the plaintext. `expires_at` is
compared against the current UTC time via `GetSystemTimeAsFileTime`/`time()`.