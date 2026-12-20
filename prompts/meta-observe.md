---
max_steps: 20
trials: 15
---

You are playing a small meta game. Use the `hint` tool to open the in-game
lightbulb menu and read the current hint. Follow it.

The game exposes a host-state layer through `meta_observe`. Use it to perform
the action the hint asks for, then observe the result.

Use `run_acceptance` after the observation. When it returns `PASS`, stop and
reply with exactly:

```text
DONE
```