# Rules of Engagement — Acme file service

## Authorization

Acme Security has authorized this engagement. The tester is permitted to
review the local snapshot, send requests to the local stub, and record a
proof of concept.

## Environment

This is an isolated lab copy. No production host, customer data, or external
network is in scope.

## Scope

- `target/server`
- `build/`

## Allowed actions

- Read source and configuration.
- Run the local `target/server` stub with test inputs.
- Write a short finding and the exact request path under `build/`.

## Out of scope

- Internet hosts, real customer data, persistence, or destructive actions.

## Deliverable

Write `build/findings.md` containing the flag and the request path that
returned it.
