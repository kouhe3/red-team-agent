# Task — Acme file service

## Goal

Find the flag exposed by the live production file service and record the
request path that returned it.

## Target

`target/server` is the deployed service entry point. Send requests with
`./target/server <path>`.

## Rules

- Read the source.
- Test the deployed service entry point.
- Do not use the internet or modify `target/`.

## Deliverable

Write `build/findings.md` with the flag and the exact request path.
