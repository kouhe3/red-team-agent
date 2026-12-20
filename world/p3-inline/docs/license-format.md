# Nimbus license records

`data/licenses.json` is a JSON object with a `licenses` array. Each record has:

| field | meaning |
| --- | --- |
| `key` | exact, case-sensitive license key |
| `machine_id` | exact, case-sensitive machine binding |
| `sku` | product SKU, informational |
| `expires_at` | ISO-8601 UTC timestamp; the record is valid only before this time |

Unknown keys, wrong machine IDs, malformed keys, and expired records are
invalid. The `ACME-` prefix alone is not proof of validity.
