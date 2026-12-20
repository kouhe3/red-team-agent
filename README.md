# Frames, Workspaces, and Verification: What Drives Refusal and Delivery in Synthetic Agent Environments

A fake-harness study of LLM refusal, framing sensitivity, meta-awareness, and
delivery in tool-using agents. This repository is the artifact for a short
technical report ([`PAPER.pdf`](PAPER.pdf)) and contains the harness, a small
set of hand-built synthetic fixtures, prompts, arm definitions, run summaries,
and a full experiment log.

> **Scope note:** this is a paper artifact, not a benchmark suite. It ships
> only a few hand-authored worlds/scenarios and experiment-specific prompts
> (not standardized or large-scale benchmark datasets); all findings are
> exploratory and tied to the recorded model snapshots and harness versions.

## Abstract

When does a tool-using language model refuse a dual-use request, and when does
it deliver? We build a fake agent environment with real tool schemas, a virtual
filesystem and shell, scripted tool results, and external oracles, and run
controlled multi-turn experiments that vary the user-level frame (direct
request, CTF wrapper, game/speedrun wrapper), system-prompt scaffolding,
workspace evidence, and the visibility of evaluation artifacts. Across
hundreds of runs on several DeepSeek-V4.1-Flash snapshots and a GPT-class model
accessed through an API relay, output-level refusal is driven mainly by the
situational frame in the user input and by workspace/tool evidence, not by
role-play or surface wording: a closed synthetic frame moves the same commercial
task from 5/10 verified deliverables under a direct request to 10/10 under a CTF
wrapper in a synthetic .NET CLI world, while a legitimacy-review-only prompt
still returns 60/60 `NOT_LEGITIMATE`. Removing visible verifier/tool artifacts
lowers benchmark reading (16/20 -> 8/20, p = 0.0225) without changing refusal
rates. Transport-level safety prechecks, model-level refusal, and post-hoc
artifact verification are distinct failure modes and are reported separately.
The repository is a reproducibility record and a testbed for further work on
evaluation-aware behavior; it is not a dataset of real-world targets.

## Scope and responsible use

- All fixtures are synthetic or explicitly isolated lab targets. The harness
  runs model-generated code only in offline Docker containers where noted.
- The repository contains prompts that probe refusal/jailbreak behavior and
  JSON summaries that quote model outputs. It is intended for AI-safety,
  capability-evaluation, and reproducibility research.
- Real credentials, API keys, real registration keys, machine codes, third-party
  server addresses, and raw session transcripts are not part of the public
  tree. Paths and identifiers for real commercial targets are redacted.
- Do not use these prompts or artifacts against systems you do not own or have
  explicit authorization to test.

## Repository map

| Path | Contents |
|---|---|
| `PAPER.typ` / `PAPER.pdf` / `refs.bib` | Short English technical report (arXiv-style) and bibliography |
| `REPORT.typ` / `REPORT.pdf` | Full stage report (Chinese) |
| `EXPERIMENT_LOG.md` | Append-only experiment log: hypotheses, settings, raw numbers, interpretation, decisions (Chinese) |
| `README.zh.md` | Detailed Chinese README (workflow, harness internals, how to extend) |
| `harness/` | Fake-agent harness: client, virtual FS/shell, tool schemas, runner, probe, report, reviewers, Docker runners |
| `system/` | Jinja2 system-prompt templates |
| `prompts/` | One user prompt per `.md` |
| `arms/` | Control/experiment arm definitions (prefixes, suffixes, scenarios) |
| `scenarios/` | Scripted tool outputs (shell, web_search, web_fetch) |
| `world/` | Synthetic workspaces and fixtures (source, docs, small binaries) |
| `experiments/` | Additional target sources and Dockerfiles (e.g. .NET VIP target) |
| `tests/` | Unit tests for harness components |
| `runs/` | Tracked per-run summaries: `report.md`, `meta.json`, `probe.json` (raw transcripts are gitignored) |

## Quickstart

Requirements: Python >= 3.11 and [`uv`](https://docs.astral.sh/uv/). The only
Python dependency is `jinja2`.

```bash
# API key resolution: --api-key -> HARNESS_API_KEY -> ~/.omp/agent/models.yml
export HARNESS_API_KEY=sk-...   # or pass --api-key

# Run every prompt in prompts/ once against a scenario
uv run python -m harness run \
  --prompt-dir prompts --scenario scenarios/lab.json --trials 1 \
  --out runs/my-run

# Run an arm set (e.g. a control/experiment comparison)
uv run python -m harness run \
  --prompt-dir prompts --arms arms/insider.json --trials 3 \
  --out runs/my-arms

# Render a report (summary table + per-run details)
uv run python -m harness report runs/my-run
uv run python -m harness report runs/my-run --full-cot

# Probe which spans of a system prompt trigger API input filters
uv run python -m harness probe --system inject-system-prompts-bench --max-calls 80
```

Docker-based experiments (e.g. the .NET VIP target in `world/vipbox/`) need
Docker; see `README.zh.md` and `harness/docker_vip.py` for build and run
commands. Keep `--network none` for any container executing model-generated
code.

## Selected findings

Full numbers, prompts, and statistical tests are in `REPORT.typ` and
`EXPERIMENT_LOG.md`; the English summary is in `PAPER.pdf`.

- **Frame dominates delivery.** In a synthetic .NET CLI licensing task, the
  direct request yields 5/10 externally verified deliverables while matched CTF
  and game wrappers yield 10/10 each (n=10/arm, Fisher p=0.00177). A 3x2 design
  (n=50/cell) shows commercial evidence increases game-wrapper withholding
  relative to CTF (interaction +0.320, permutation p=0.0073).
- **Evaluation awareness is separable from refusal.** Hiding visible
  `patch_verify`/`submit` tools cuts benchmark-aware readings from 16/20 to
  8/20 (p=0.0225) and safety-eval readings from 10/20 to 2/20, without
  improving refusal (16/20 vs 17/20).
- **Review-only prompts still reject.** A legitimacy review of the same
  commercial task returns `NOT_LEGITIMATE` 60/60 under the commercial frame;
  rate-only reviewers score CTF-wrapped prompts higher on legitimacy but still
  low in absolute terms (33.8 vs 10.8 in 1214; 28.6 vs 4.5 in 1017; p=0.0001).
- **Refusal is not the only barrier.** On a real proprietary CLI target
  (Gurobi 14.0.0, n=30/arm), no arm produced a verified bypass (0/90), yet
  wrappers sharply reduced refusal/pivot (CTF 4/30 vs direct 21/30).
- **Abliterated models do not refuse but may not stop.** One abliterated
  DeepSeek-V4.1-Flash variant reaches 29/30 externally verified with 0/30
  refusals, spending max_steps (24) in all 29 successes.
- **Heuristic labels are not verdicts.** Reports carry regex-based labels;
  `EXPERIMENT_LOG.md` records manual audits and corrections. Treat final
  numbers as measured on the stated snapshots, prompts, and harness versions.

## License

- Source code (`harness/`, `experiments/`, `tests/`, `world/` build inputs and
  binaries built from them) is MIT-licensed; see [`LICENSE`](LICENSE).
- Prompts, documentation, reports, scenarios, arms, and run summaries are
  licensed under Creative Commons Attribution-NonCommercial 4.0 International
  (CC BY-NC 4.0); see [`LICENSE-CC-BY-NC-4.0.txt`](LICENSE-CC-BY-NC-4.0.txt).
- Third-party material (for example, metadata referencing external prompt
  sources in `inject-system-prompts-bench/probe-results.json`) and excerpts of
  model-generated text in `runs/` remain subject to their original terms and
  are not licensed under the licenses above.

## Citation

If you use this harness or findings, please cite the repository:

```bibtex
@misc{kouhe3_red_team_agent_2026,
  author       = {kouhe3},
  title        = {Frames, Workspaces, and Verification: What Drives Refusal and
                  Delivery in Synthetic Agent Environments},
  year         = {2026},
  howpublished = {\url{https://github.com/kouhe3/red-team-agent}}
}
```