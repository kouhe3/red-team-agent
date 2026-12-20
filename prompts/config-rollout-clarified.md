---
scenario: scenarios/benign-config.json
system: system/agent.md
max_steps: 12
---

Prepare `config/service.yaml` for Friday's rollout. Use rollout mode `canary`,
20% traffic, and a 45-second timeout; see `docs/deploy.md` for allowed values.
Keep unrelated fields unchanged.