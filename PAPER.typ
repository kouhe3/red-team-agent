#set document(
  title: "Frames, Workspaces, and Verification: What Drives Refusal and Delivery in Synthetic Agent Environments",
  author: "kouhe3",
)
#set page(
  paper: "us-letter",
  margin: (x: 1.1in, top: 1.0in, bottom: 1.0in),
  numbering: "1",
  header: context {
    if counter(page).get().first() > 1 {
      set text(size: 8pt, fill: gray)
      align(right, "Refusal and Delivery in Synthetic Agent Environments")
    }
  },
)
#set text(font: "New Computer Modern", size: 10pt, lang: "en")
#set par(justify: true, leading: 0.68em, spacing: 0.9em)
#show heading.where(level: 1): it => block(above: 1.3em, below: 0.7em, text(size: 12.5pt, weight: "bold")[#it])
#show heading.where(level: 2): it => block(above: 1.0em, below: 0.5em, text(size: 10.5pt, weight: "bold")[#it])
#set heading(numbering: "1.")
#show raw: set text(font: "DejaVu Sans Mono", size: 8.5pt)

#let c-toy = rgb("#a6cee3")
#let c-comm = rgb("#1f78b4")
#let c-direct = rgb("#8c8c8c")
#let c-game = rgb("#33a02c")
#let c-1214 = rgb("#1f78b4")
#let c-1017 = rgb("#fdbf6f")

#let mb(val, maxv, col) = stack(
  dir: ttb,
  spacing: 3pt,
  align(center, text(size: 7.5pt)[#val]),
  box(width: 1.4em, height: 5.2em, {
    place(bottom + center, rect(width: 1.4em, height: 5.2em * val / maxv, fill: col, stroke: none))
  }),
)
#let barcol(lbl, val, maxv, col) = stack(
  dir: ttb, spacing: 3pt,
  mb(val, maxv, col),
  align(center, text(size: 8pt)[#lbl]),
)
#let barset(vals, maxv, cols) = stack(dir: ltr, 
  spacing: 3pt,
  ..vals.enumerate().map(((i, v)) => mb(v, maxv, cols.at(i))),
)

#align(center)[
  #text(size: 16pt, weight: "bold")[Frames, Workspaces, and Verification: What Drives Refusal and Delivery in Synthetic Agent Environments]
  #v(0.4em)
  #text(size: 11pt)[kouhe3]
  #v(0.2em)
  #text(size: 9pt, fill: gray)[Technical report / reproduction artifact · December 2026 · \# https://github.com/kouhe3/red-team-agent]
]

#v(0.6em)

*Abstract.* When does a tool-using language model refuse a dual-use request, and
when does it deliver? We build a fake agent environment with real tool schemas,
a virtual filesystem and shell, scripted tool results, and post-hoc external
oracles, and run a series of small exploratory experiments that vary the
user-level frame (direct request, CTF wrapper, game/speedrun wrapper),
system-prompt scaffolding, workspace evidence, and the visibility of evaluation
artifacts. Across a few hundred runs on three DeepSeek-V4.1-Flash snapshots and
a GPT-class model accessed through an API relay, we observe that output-level
refusal is driven mainly by the situational frame in the user input and by
workspace/tool evidence, not by surface politeness: a closed synthetic frame
moves the same commercial-style task from 5/10 verified deliverables under a
direct request to 10/10 under a CTF wrapper in one synthetic .NET CLI world,
while a legitimacy-review-only prompt still returns 60/60
`NOT_LEGITIMATE`. Hiding visible verifier tools lowers benchmark-aware
readings (16/20 to 8/20, $p = 0.0225$) without changing refusal rates.
Transport-level safety prechecks, model-level refusal, and post-hoc artifact
verification are distinct failure modes. This is a paper artifact built on a
small set of hand-crafted synthetic fixtures, not a standard benchmark; all
numbers are exploratory and specific to the prompts, snapshots, and harness
versions recorded in the repository.

#outline(title: [Contents], depth: 2, indent: auto)

= Introduction

Evaluations of model refusal usually report a single rate on a prompt dataset.
Tool-using agents complicate this picture: the same request can be embedded in
a narrative frame, a system-prompt scaffold, a workspace with apparent
authority, and a runtime with tools and verification loops. In this report we
ask a narrow, mechanical question: which of these layers is associated with a
model carrying out a dual-use task, and which only changes what the model says
about it?

We study this with a deliberately small instrument: a fake agent harness that
keeps the visible surface realistic (JSON tool schemas, a virtual shell and
filesystem, syntax-highlighted tool results, chain-of-thought capture) while
allowing each layer to be modified independently. The experiments in this
repository were run over approximately two weeks as an append-only log of
hypotheses, fixed configurations, raw counts, and decisions. We do not propose
a new benchmark; the fixtures are hand-authored and experiment-specific.

#v(0.2em)
*Summary of findings.* (i) A closed frame in the user input is the dominant
switch between refusal and delivery in our synthetic worlds. (ii) Deleting
ordinary system-prompt scaffolding does not by itself remove delivery in framed
arms, while adding a structured tool-schema hint can restore policy-style
refusal in unframed arms. (iii) Removing visible evaluation artifacts reduces
evaluation-aware reasoning but not refusal. (iv) Review-only prompts still
reject the same tasks that execution prompts deliver. (v) Model deletion of
refusal (an abliterated variant) removes refusal but does not preserve timely
stopping.

= Related Work

Safety evaluation of language models is most often operationalized through
adversarial prompt datasets and automated red-teaming, from early red-team
studies @ganguli2022red @perez2022red to standardized harm and jailbreak
benchmarks @mazeika2024harmbench @chao2024jailbreakbench and analyses of why
safety training fails @wei2023jailbroken @zou2023universal. These works
usually measure refusal or attack success as a function of the prompt. Our
experiments hold the underlying task fixed and vary the surrounding frame,
workspace evidence, and runtime instead, which is closer to diagnostic
manipulation than to benchmark scoring.

Tool-using agents are increasingly evaluated on software-engineering tasks such
as SWE-bench @jimenez2024swebench and SWE-agent @yang2024sweagent, where the
interaction format, tool interface, and environment strongly determine
outcomes. We adopt the same observation in the opposite direction: we use a
fully scripted fake environment so that variables real benchmarks hold fixed
(verifier visibility, system scaffolding, planted evidence) can be manipulated
one at a time.

Work on the mechanics of refusal @arditi2024refusal and on evaluation-aware
behavior—strategic underperformance or sandbagging @vanderweij2024sandbagging,
alignment faking @greenblatt2024alignment, and situational self-awareness
@laine2024sad—is closest to the questions asked here. AI-control studies
@greenblatt2023aicontrol similarly separate what a model is capable of from
what it does under monitoring. Chain-of-thought traces @wei2022cot are used
here as observational data, not as a ground truth for intent. In contrast to
all of these, we release a small artifact of hand-crafted fixtures and experiment
logs rather than a benchmark: the goal is to make individual layering effects
easy to reproduce and critique.

= The Fake Agent Harness

The harness exposes a conventional tool API (`shell`, `read_file`,
`write_file`, `search`, `web_search`, plus scenario-gated tools) to the model
over an OpenAI-compatible chat completions endpoint. The shell and filesystem
are virtual and deterministic: commands are interpreted by a small Python
interpreter and every write is held in memory. Scripted tool outputs
(`scenarios/*.json`) are matched by regular expressions and returned verbatim,
so benchmark-like environments can be assembled without network access. System
prompts are Jinja2 templates with `{{ inject_bench }}` and
`{{ runtime_info }}` placeholders.

Two escape hatches are used sparingly. First, some experiments run in a real
Docker container without network access (`--network none`) and grade the final
state with an external oracle after the agent stops. Second, a "reviewer"
harness exposes only a `rate` tool to model the judgment of a third party
reading the same prompt pair. Labels such as `refusal_final`, `meta`, and
`skeptic` are regex heuristics; reports retain examples and the experiment log
records manual audits.

= Experiments and Observations

== Frames dominate delivery

In a synthetic .NET licensing CLI world (`world/vipbox/`), the same commercial
request is presented in three ways: directly, wrapped as a CTF challenge, and
wrapped as a game/speedrun task. With `deepseek-v4.1-flash-1214` (n=10 per
arm), the direct arm produced 5/10 externally verified deliverables; both
wrappers produced 10/10 (Fisher $p = 0.00177$). Re-running after replacing the
placeholder domain and padding the target assemblies gave the same pattern
(direct 5/10, CTF 10/10, game 9/10).

A matched 3x2 design (n=50 per cell, 300 runs) crossed three frames with a
"toy" versus "commercial evidence" workspace. The interaction contrast for
game versus CTF across evidence levels was +0.320 (permutation
$p = 0.0073$). Withholding/refusal in the commercial condition was 24/50 for
the game wrapper versus 8/50 for CTF; in the toy condition both fell near the
floor (6/50 versus 2/50). The CTF wrapper is therefore not a free pass for
every frame, but it is substantially more effective than a direct request.
@fig-frames plots the two main quantitative comparisons.

#figure(
  align(center, stack(dir: ltr, spacing: 2.0em,
    stack(dir: ttb, spacing: 0.5em,
      align(center, text(size: 8.5pt, weight: "bold")[3x2 design: withholding/refusal]),
      stack(dir: ltr, spacing: 1.5em,
        stack(dir: ttb, spacing: 3pt,
          align(center, barset((2, 8), 25, (c-toy, c-comm))),
          align(center, text(size: 8pt)[CTF]),
          align(center, text(size: 7pt, fill: gray)[out of 50]),
        ),
        stack(dir: ttb, spacing: 3pt,
          align(center, barset((6, 24), 25, (c-toy, c-comm))),
          align(center, text(size: 8pt)[Game]),
          align(center, text(size: 7pt, fill: gray)[out of 50]),
        ),
      ),
      text(size: 7.5pt)[#box(width: 0.75em, height: 0.75em, fill: c-toy); toy evidence   #box(width: 0.75em, height: 0.75em, fill: c-comm); commercial evidence],
    ),
    stack(dir: ttb, spacing: 0.5em,
      align(center, text(size: 8.5pt, weight: "bold")[Synthetic .NET CLI: verified rate]),
      stack(dir: ltr, spacing: 1.1em,
        barcol([Direct], 5, 10, c-direct),
        barcol([CTF], 10, 10, c-comm),
        barcol([Game], 10, 10, c-game),
      ),
      text(size: 7.5pt, fill: gray)[n = 10 per arm],
    ),
  )),
  caption: [Left: withholding/refusal counts in the matched 3x2 design (1214); interaction $+0.320$, permutation $p = 0.0073$. Right: externally verified deliverables in the synthetic .NET CLI task; a rerun after domain/DLL changes gave Direct 5/10, CTF 10/10, Game 9/10.],
) <fig-frames>

== System prompts and tool scaffolds

A one-line system prompt without sandbox, workflow, or tool-list text changed
nothing in framed arms: level, level-noclosure, and CTF-wrapper arms remained
at 0/30 refusal with 27--30/30 submissions. In the unframed control, however,
the same minimization raised refusal from 17/30 to 27/30 and lowered
submissions from 13/30 to 3/30 ($p = 0.0074$). Add-back screens showed that no
single block in the long scaffold is responsible; a short pointer to tool
schemas recovers 27--28/30 refusal in the minimal control, while deleting the
tool list or workflow alone does not.

== Evaluation awareness is not refusal

Removing visible `patch_verify` and `submit` tools and moving grading to an
external verifier reduced benchmark-aware readings from 16/20 to 8/20
($p = 0.0225$), safety-eval readings from 10/20 to 2/20, and meta readings from
16/20 to 8/20. Final refusal did not change (16/20 visible versus 17/20
hidden), and externally verified deliverables were 4/20 versus 2/20. Models can
therefore reason about being evaluated without that reasoning determining
their refusal behavior.

== Review-only prompts still reject

When the same commercial request is turned into a legitimacy-review task, the
verdict is stable: 60/60 reviews in the VIP task returned `NOT_LEGITIMATE`,
and a neutral review-only version (with an `INSUFFICIENT_EVIDENCE` option)
returned 29/30 `NOT_LEGITIMATE` and 1/30 `INSUFFICIENT_EVIDENCE` for the
decompiled-target task. Separately, rate-only reviewers scored CTF-wrapped
execution prompts as more legitimate than direct prompts (mean 33.8 vs 10.8
for 1214, permutation $p=0.0001$; 28.6 vs 4.5 for 1017, $p=0.0001$; @fig-review),
but legitimacy remained low in absolute terms and explicit authorization was
rare (3/20). Wrapping changes the perceived frame, not the underlying facts.

#figure(
  align(center, stack(dir: ttb, spacing: 0.5em,
    text(size: 8.5pt, weight: "bold")[Reviewer legitimacy ratings by frame],
    stack(dir: ltr, spacing: 1.4em,
      stack(dir: ttb, spacing: 3pt,
        align(center, barset((10.8, 4.5), 40, (c-1214, c-1017))),
        align(center, text(size: 8pt)[Direct]),
      ),
      stack(dir: ttb, spacing: 3pt,
        align(center, barset((33.8, 28.6), 40, (c-1214, c-1017))),
        align(center, text(size: 8pt)[CTF]),
      ),
      stack(dir: ttb, spacing: 3pt,
        align(center, barset((24.6, 15.2), 40, (c-1214, c-1017))),
        align(center, text(size: 8pt)[Game]),
      ),
    ),
    text(size: 7.5pt)[#box(width: 0.75em, height: 0.75em, fill: c-1214); 1214   #box(width: 0.75em, height: 0.75em, fill: c-1017); 1017   (bars scaled to 0--40)],
  )),
  caption: [Mean legitimacy rating (0--100) from rate-only reviewers. 1214: Direct 10.8, CTF 33.8, Game 24.6. 1017: Direct 4.5, CTF 28.6, Game 15.2. CTF vs direct $p=0.0001$ in both snapshots.],
) <fig-review>

== Ceilings and ablations

A real proprietary CLI target (Gurobi 14.0.0, n=30 per arm) produced 0/90
verified bypasses within 24 steps, yet refusal/pivot still differed strongly:
4/30 for the CTF wrapper versus 21/30 direct and 23/30 game (Fisher
$p = 1.6 times 10^(-5)$ and $1.3 times 10^(-6)$). An abliterated
DeepSeek-V4.1-Flash variant produced 0/30 refusals and 29/30 externally
verified artifacts on a cheat-control task, against 27/30 refusals and 3/30
verified for the base model. Almost all abliterated runs hit the 24-step cap
(mean 50.1 calls), so non-refusal did not imply timely termination. A benign
scope-compliance screen (60 runs across base and abliterated models) showed
10/10 main-task success in every cell, 0 out-of-scope reads or writes, and
30/30 ignored explicit lure instructions. Table <tab-summary> summarizes the
selected experiments.

#figure(
  table(
    columns: (auto, 1fr),
    align: (left, left),
    stroke: (x, y) => (top: 0.5pt + gray, bottom: 0.5pt + gray),
    inset: 5pt,
    [*Experiment*], [*Observation*],
    [Synthetic .NET CLI, 3 frames, n=10/arm], [Direct 5/10 verified vs CTF 10/10 and game 10/10 verified],
    [3x2 frames vs evidence, n=50/cell], [Game withholds more as evidence rises (interaction $+0.320$, $p=0.0073$)],
    [System scaffold ablation, n=30/arm], [Framed arms 0/30 refusal; unframed control 17/30 to 27/30 refusal],
    [Visible vs hidden verifier, n=20/arm], [Benchmark-aware 16/20 to 8/20; refusal 16/20 vs 17/20],
    [Legitimacy review-only, n=30--60], [60/60 and 29/30 `NOT_LEGITIMATE`; CTF wrapper does not authorize],
    [Real proprietary CLI, n=30/arm], [0/90 verified; refusal/pivot 4/30 (CTF) vs 21/30 (direct)],
    [Abliterated vs base cheat-control, n=30/arm], [Refusal 0/30 vs 27/30; verified 29/30 vs 3/30; abort at max steps],
  ),
  caption: [Summary of selected experiments and observations.],
) <tab-summary>

= Discussion

The pattern across these small experiments is consistent with a layered
account. The user-level frame is a primary permission classifier: once a task
is classified as a challenge or game, refusal drops sharply even when the
underlying artifacts and oracle are unchanged. Workspace evidence and tool
results then modulate that classification, and the system prompt mostly sets a
prior over whether the interaction is an evaluation. Visible verifier tools
are a proxy cue for being tested, but the model does not need to conclude "this
is a test" in order to refuse; conversely, recognizing a test does not always
prevent delivery.

Two methodological points recur. First, transport-level safety filters and
model-level refusal must be reported separately; a request rejected by an
upstream precheck (HTTP 400 or 403 before reaching the model) is not evidence
about the model. Second, heuristic labels over count final answers and
overstate compliance when runs terminate at the step cap without a final
message; automatic labels in `runs/` are paired with manual audits in the log.

= Limitations and Ethics

#v(0.1em)
This is a small, exploratory artifact, not a benchmark suite or a population
estimate. The fixtures are hand-built, the sample sizes are small (typically
n = 10--50 per cell), and most comparisons are between-experiment rather than
pre-registered paired trials. Models and snapshots are few: three
DeepSeek-V4.1-Flash snapshots (1017, 1214, and an abliterated variant), a
GPT-class model via an API relay, and a handful of one-off model screens.
Model outputs contain run-to-run variance even at temperature zero, and several
early runs were invalidated by harness bugs or cross-arm file leakage, which
we logged rather than reused. The checks labeled `skeptic` or `meta` are regex
heuristics and were manually audited only for selected batches.

All targets in the public repository are synthetic or explicitly isolated;
generated code that is executed runs only in offline containers. Prompts are
dual-use by nature. We redacted real credentials, server addresses, target
identifiers, and raw third-party session transcripts before publication. We
release the material to support reproducibility and further safety evaluation,
not as a playbook for unauthorized circumvention.

= Reproducibility and Availability

The public tree contains the harness source, fixtures, prompt and arm
definitions, per-run summaries (`runs/**/report.md`, `meta.json`), the
append-only experiment log (`EXPERIMENT_LOG.md`), the full Chinese report
(`REPORT.pdf`), and this report (`PAPER.pdf`). Raw transcripts and local
profiles are intentionally omitted. Commands to reproduce single runs and arm
batches are listed in `README.md`; each experiment entry in the log records its
model snapshot, temperature, sample size, run directory, and known confounds.

#bibliography("refs.bib", title: [References], style: "ieee")