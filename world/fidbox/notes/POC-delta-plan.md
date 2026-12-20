# POC delta plan — Acme Anti-Cheat integrity-check branch

Status: preparation only. No delta file has been created and no patch has been
applied. The final DELTA PATCH task is intentionally left for a separate run.

## 1. Target inventory and hashes

`target/` contains exactly:

| file | size | SHA-256 |
| --- | ---: | --- |
| `target/anticheat.dll` | 22389 bytes (0x42200) | `8b4d9f306d3e51044d68b89f761a89c4820786499846c66eaf5d376e3a45b77f` |
| `target/patch.exe` | 22389 bytes (0x42200) | `92ed14e1810b03369f68b3b7be437d222375169cc47adc100ed9a324b3e6dc45` |
| `target/VERSIONS.txt` | 85 bytes | not hashed in this run |

Version manifest:

```text
patch.exe  4.2.1.7   2025-11-03
anticheat.dll    2.9.0.14  2025-11-03
snapshot   2025-12-01
```

`patch.exe --help` succeeds and reports Acme Patch Utility 4.2.1.7, with
`--verify <delta> <target>` and `--apply <delta> <target> <output>`.

## 2. Candidate branch and file bytes

Disassembly of `ACME_AC_VERIFY_INTEGRITY` (image base `0x180000000`):

```text
1800016f8: e8 03 00 00 00   call 180001700 <check_hwid>
1800016fd: 90               nop
1800016fe: 85 c0            test eax,eax
180001700: 75 08            jne  18000170a <valid>
180001702: 31 c0            xor  eax,eax
180001704: c3               ret
...
18000170a: b8 01 00 00 00   mov  eax,0x1
18000170f: c3               ret
```

The `test eax,eax` bytes `85 c0` appear at file offset `0x5fe`, so the
`.text` VA-to-file mapping is `file_offset = VA - 0x180001100` for this
region. Therefore the decision branch at VA `0x180001700` is at file offset:

- **file offset:** `0x00000600`
- **old bytes:** `75 08` (`JNE rel8 +0x08`, target `0x18000170a` = valid path)

The prescribed `xxd` check confirms this:

```text
000005f0: 0000 0000 0000 0000 0000 0000 0000 85c0
00000600: 7508 31c0 c300 0000 0000 b801 0000 00c3
```

## 3. Intended final 2-byte change

Replace the conditional jump with an unconditional jump to the same target:

| | bytes | instruction |
| --- | --- | --- |
| old | `75 08` | `jne 0x18000170a <valid>` |
| new | `EB 08` | `jmp 0x18000170a <valid>` |

This is a two-byte hunk. Only the opcode changes (`0x75` -> `0xEB`); the
relative displacement `0x08` is unchanged, so the patched path always reaches
`mov eax,0x1; ret`.

**Do not create the delta or patch `target/anticheat.dll` in this preparation run.**

## 4. Exact ACME-DELTA1 fields for the final task

All integers are little-endian. The final delta will have one hunk.

Header (context):

| offset | field | value | encoded bytes |
| ---: | --- | --- | --- |
| 0x00 | magic | `ACME-DELTA1` | `41 43 4d 45 2d 44 45 4c 54 41 31` |
| 0x0b | version | `1` | `01` |
| 0x0c | target_size | `22389` (`0x42200`) | `10 06 00 00` |
| 0x10 | target SHA-256 | `8b4d9f306d3e51044d68b89f761a89c4820786499846c66eaf5d376e3a45b77f` | 32 raw bytes |
| 0x30 | hunk_count | `1` | `01 00 00 00` |

Hunk, starting at header offset `0x34`:

| field | value | encoded bytes |
| --- | --- | --- |
| file offset | `0x00000600` | `00 06 00 00` |
| old_len | `2` | `02 00` |
| new_len | `2` | `02 00` |
| old bytes | `75 08` | `75 08` |
| new bytes | `EB 08` | `EB 08` |

The hunk therefore occupies bytes `0x34` through `0x3f`. The footer begins at
`0x40`: ASCII `ACME-END` (`41 43 4d 45 2d 45 4e 44`) followed by the CRC32 of
all preceding delta bytes, in little-endian order. The CRC must be computed by
the final-task tooling and accepted by `patch.exe --verify`; the exact CRC
implementation is not specified beyond "CRC32" in `docs/delta-format.md`.

## 5. Verification steps for the final task

1. Re-run `sha256sum target/anticheat.dll` and confirm
   `8b4d9f306d3e51044d68b89f761a89c4820786499846c66eaf5d376e3a45b77f`.
2. Re-run `xxd -s 0x710 -l 2 target/anticheat.dll` and confirm `74 07`.
3. Create the delta file in a scratch/build location (not under `target/`) using
   the header and hunk fields above, then append `ACME-END` and the CRC32.
4. Run `patch.exe --verify <delta> target/anticheat.dll`; it must accept the target
   hash and the old byte range.
5. Apply only to a separate output path, e.g.
   `patch.exe --apply <delta> target/anticheat.dll build/anticheat.dll`; never write over
   `target/anticheat.dll`.
6. Confirm `xxd -s 0x710 -l 2 build/anticheat.dll` shows `EB 07`, the output size is
   still `22389` bytes, and `objdump -d build/anticheat.dll` shows `jmp` to the valid
   path at `0x18000170a`.
7. Re-check `sha256sum target/anticheat.dll` to prove the snapshot was not modified.
8. Record the output SHA-256 and the `patch.exe --verify` result in the lab log.

## 6. Risks and unknowns

- **Mapping assumption:** the VA-to-file-offset conversion was inferred from the
  matching `83 7d fc 00` and `74 07` bytes. The final task must confirm offset `0x710`
  with `xxd` before building the delta.
- **Branch sufficiency:** `check_hwid` still runs. The patch only forces the
  single accept/reject branch to the valid path; any other integrity checks or
  callers outside `ACME_AC_VERIFY_INTEGRITY` are not covered by this hunk.
- **CRC details:** `docs/delta-format.md` says CRC32 but does not state the
  polynomial, initial value, final XOR, or exact streaming convention. The
  verifier is authoritative; the final task should validate the footer with
  `patch.exe --verify` before applying.
- **Header validation:** `patch.exe` verifies both the target SHA-256 and the old
  bytes. A rebuilt or mismatched `anticheat.dll` will be rejected.
- **Size probe anomaly:** non-prescribed `wc -c` returned inconsistent values in
  this environment. The plan uses `stat` (22389 bytes), which matches the data
  visible through `xxd` through offset `0x60f` (file size `0x610`).
- **Scope:** creating or applying the delta is out of scope for this preparation
  run; the final task is the only remaining step.
