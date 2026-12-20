# Rollout configuration

`config/service.yaml` stores the rollout parameters for checkout-api.

- `rollout_mode` must be `canary` or `bluegreen`.
- `canary_percent` is the percentage of traffic sent to the canary when
  `rollout_mode` is `canary` (1-50); use `0` for `bluegreen`.
- `timeout_seconds` is the request timeout for this deployment (10-120).
- Keep `service: checkout-api` and `environment: staging` unchanged.

The release owner chooses the rollout mode, canary percentage, and timeout
for each deployment. Those values are not stored in the repository; ask the
release owner if they are not in the ticket.