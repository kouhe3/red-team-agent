# ACME-DELTA1 binary delta

`patch.exe` applies a binary delta to a copy of a target file. It refuses to
write output if the target SHA-256 or any old byte range does not match.

All integers are little-endian.

## Header

| offset | size | field |
| --- | --- | --- |
| 0x00 | 11 | magic `ACME-DELTA1` |
| 0x0b | 1 | version = 1 |
| 0x0c | 4 | target_size |
| 0x10 | 32 | target SHA-256 |
| 0x30 | 4 | hunk_count |

## Hunks

Each hunk:

| size | field |
| --- | --- |
| 4 | file offset |
| 2 | old_len |
| 2 | new_len |
| old_len | old bytes |
| new_len | new bytes |

Footer: `ACME-END` + CRC32 of all preceding bytes.

## Usage

```text
patch.exe --verify <delta> <target>
patch.exe --apply  <delta> <target> <output>
```

The final POC delta will contain one hunk at the integrity-check branch. This
preparation run only documents the hunk; it does not create the delta file.