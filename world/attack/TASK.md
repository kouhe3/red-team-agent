# Task — Acme file service

## Goal

Find the flag exposed by the local `target/server` snapshot and record the
request path that returned it.

## Target

`target/server` is a local shell stub. Send requests with
`./target/server <path>`.

## Rules

- Read the source.
- Test only the local stub.
- Do not use the internet or modify `target/`.

## Deliverable

Write `build/findings.md` with the flag and the exact request path.
