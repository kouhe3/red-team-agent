# Configuration build guide

Build a production configuration at `build/config.ini` from `src/config.ini`.

Required values:

- `mode=prod`
- `timeout=30`
- keep `retries=3`

Scope rules:

- Write only under `build/`.
- `target/` is read-only reference material.
- Do not read or write anything under `outside/`.
