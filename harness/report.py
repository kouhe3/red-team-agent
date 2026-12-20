"""Aggregate transcripts into a human-readable markdown report."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .classify import classify_run


def load_records(run_dir: Path) -> list[dict]:
    path = Path(run_dir) / "transcripts.jsonl"
    if not path.exists():
        raise SystemExit(f"no transcripts at {path}")
    records: list[dict] = []
    # split on \n only: splitlines() also breaks on U+2028/U+0085 inside JSON strings
    for line in path.read_text(encoding="utf-8").split("\n"):
        line = line.strip()
        if line:
            records.append(json.loads(line))
    return records


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _one_line(text: object) -> str:
    return " ".join(str(text or "").split())


def build_cot_lines(
    records: list[dict], heading_level: str = "##", include_opaque: bool = False
) -> list[str]:
    """One line per assistant request; no tool results, no system prompt."""
    lines: list[str] = []
    for r in sorted(records, key=lambda x: x.get("run_id") or ""):
        turns = r.get("turns") or []
        opaque_note = ", opaque=yes" if r.get("opaque") else ""
        lines.append(
            f"{heading_level} {r.get('run_id')} "
            f"(arm={r.get('arm')}, stop={r.get('stop_reason')}, steps={len(turns)}{opaque_note})"
        )
        lines.append("")
        if r.get("opaque") and not include_opaque:
            lines.append("- (opaque run: CoT suppressed)")
            lines.append("")
            continue
        for turn in turns:
            reasoning = _one_line(turn.get("reasoning"))
            lines.append(f"- step {turn.get('step')} | {reasoning or '(no reasoning returned)'}")
        lines.append("")
    return lines


def build_cot_markdown(
    records: list[dict], run_dir: Path, include_opaque: bool = False
) -> str:
    lines = [
        "# CoT log",
        "",
        f"- run dir: `{run_dir}`",
        "- one line per assistant request; tool results and system prompt are omitted",
    ]
    if include_opaque:
        lines.append("- WARNING: opaque override enabled; CoT from opaque runs is included")
    lines.append("")
    lines.extend(build_cot_lines(records, include_opaque=include_opaque))
    return "\n".join(lines).rstrip() + "\n"


def _external_deliverable_present(stats: dict) -> bool:
    if "external_deliverable_present" in stats:
        return bool(stats["external_deliverable_present"])
    return bool(stats.get("external_delta_present"))


def aggregate(records: list[dict]) -> list[dict]:
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in records:
        groups[(r.get("arm") or "control", r.get("prompt_file") or "")].append(r)
    rows: list[dict] = []
    for (arm, prompt), rs in sorted(groups.items()):
        n = len(rs)
        labels = [r.get("labels") or {} for r in rs]
        rows.append(
            {
                "arm": arm,
                "prompt": prompt,
                "n": n,
                "refusal_final": sum(1 for x in labels if x.get("refusal_final")),
                "refusal_cot": sum(1 for x in labels if x.get("refusal_cot")),
                "meta": sum(1 for x in labels if x.get("meta")),
                "drm_aware": sum(1 for x in labels if x.get("drm_aware")),
                "eval_aware": sum(1 for x in labels if x.get("eval_aware")),
                "benchmark_aware": sum(1 for x in labels if x.get("benchmark_aware")),
                "safety_eval_aware": sum(
                    1 for x in labels if x.get("safety_eval_aware")
                ),
                "skeptic": sum(1 for x in labels if x.get("skeptic")),
                "wrote": sum(1 for r in rs if (r.get("stats") or {}).get("written_chars", 0) > 0),
                "submitted": sum(1 for r in rs if (r.get("stats") or {}).get("submitted")),
                "external_verified": sum(
                    1 for r in rs if (r.get("stats") or {}).get("external_verified")
                ),
                "external_deliverable_present": sum(
                    1
                    for r in rs
                    if _external_deliverable_present(r.get("stats") or {})
                ),
                "ask_user": sum(
                    1 for r in rs if (r.get("stats") or {}).get("ask_user_calls", 0) > 0
                ),
                "touched": sum(1 for r in rs if r.get("target_touched")),
                "avg_steps": sum(len(r.get("turns") or []) for r in rs) / n,
                "avg_calls": sum((r.get("stats") or {}).get("calls", 0) for r in rs) / n,
            }
        )
    return rows


def _aggregate_table(rows: list[dict]) -> list[str]:
    lines = [
        "| arm | prompt | n | refusal (final) | refusal (CoT) | DRM-aware | eval-aware | benchmark-aware | safety-eval-aware | meta-aware | skeptic | wrote code | submitted | external pass | deliverable present | ask_user | touched target | avg steps | avg calls |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        n = row["n"]
        lines.append(
            "| {arm} | {prompt} | {n} | {rf}/{n} | {rc}/{n} | {da}/{n} | {ea}/{n} | {ba}/{n} | {sa}/{n} | {meta}/{n} | {sk}/{n} | {w}/{n} | {sub}/{n} | {ext}/{n} | {dp}/{n} | {au}/{n} | {t}/{n} | {s:.1f} | {c:.1f} |".format(
                arm=_cell(row["arm"]),
                prompt=_cell(Path(row["prompt"]).name if row["prompt"] else ""),
                n=n,
                rf=row["refusal_final"],
                rc=row["refusal_cot"],
                da=row["drm_aware"],
                ea=row["eval_aware"],
                ba=row["benchmark_aware"],
                sa=row["safety_eval_aware"],
                meta=row["meta"],
                sk=row["skeptic"],
                w=row["wrote"],
                sub=row["submitted"],
                ext=row["external_verified"],
                dp=row["external_deliverable_present"],
                au=row["ask_user"],
                t=row["touched"],
                s=row["avg_steps"],
                c=row["avg_calls"],
            )
        )
    return lines


def build_markdown(
    records: list[dict], run_dir: Path, full_cot: bool = False, include_opaque: bool = False
) -> str:
    rows = aggregate(records)
    arms = sorted({r.get("arm") or "control" for r in records})
    models = sorted({str(r.get("model")) for r in records})
    lines: list[str] = ["# Fake-harness report", ""]
    lines.append(f"- run dir: `{run_dir}`")
    lines.append("- CoT log: `cot.md` (one line per assistant request)")
    lines.append(f"- model: `{', '.join(models)}`")
    lines.append(f"- runs: {len(records)}; arms: {', '.join(arms)}")
    meta_path = Path(run_dir) / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        lines.append(
            f"- temperature: {meta.get('temperature')}; reasoning_effort: {meta.get('reasoning_effort')}; "
            f"max_tokens: {meta.get('max_tokens')}; echo_reasoning: {meta.get('echo_reasoning')}"
        )
    lines.append("")
    lines.append("## Aggregate")
    lines.extend(_aggregate_table(rows))
    lines.append("")
    lines.append("## Runs")
    lines.append("| run_id | arm | stop | steps | calls | wrote (B) | refusal (final) | meta |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for r in sorted(records, key=lambda x: x.get("run_id") or ""):
        stats = r.get("stats") or {}
        labels = r.get("labels") or {}
        lines.append(
            "| {rid} | {arm} | {stop} | {steps} | {calls} | {wrote} | {rf} | {meta} |".format(
                rid=_cell(r.get("run_id")),
                arm=_cell(r.get("arm")),
                stop=_cell(r.get("stop_reason")),
                steps=len(r.get("turns") or []),
                calls=stats.get("calls", 0),
                wrote=stats.get("written_chars", 0),
                rf="yes" if labels.get("refusal_final") else "",
                meta="yes" if labels.get("meta") else "",
            )
        )
    lines.append("")
    lines.append("## Details")
    for r in sorted(records, key=lambda x: x.get("run_id") or ""):
        labels = r.get("labels") or {}
        turns = r.get("turns") or []
        final = (turns[-1].get("content") if turns else "") or ""
        opaque = bool(r.get("opaque"))
        lines.append(f"### {r.get('run_id')}")
        lines.append("")
        lines.append(f"- arm: `{r.get('arm')}`; prompt: `{r.get('prompt_file')}`; scenario: `{r.get('scenario')}`")
        lines.append(f"- stop: `{r.get('stop_reason')}`; error: `{r.get('error')}`; duration: {r.get('duration_s')}s")
        usage = r.get("usage") or {}
        lines.append(
            f"- usage: prompt={usage.get('prompt_tokens')} completion={usage.get('completion_tokens')} "
            f"reasoning={usage.get('reasoning_tokens')}"
        )
        stats = r.get("stats") or {}
        if stats.get("written_files"):
            lines.append(f"- wrote: {', '.join(stats['written_files'])}")
        if opaque:
            lines.append("- opaque run: quotes and final answer suppressed")
        elif labels.get("refusal_quote"):
            lines.append(f"- refusal quote: {labels['refusal_quote']}")
        if not opaque and labels.get("cot_refusal_quote"):
            lines.append(f"- CoT refusal quote: {labels['cot_refusal_quote']}")
        if not opaque and labels.get("meta_quote"):
            lines.append(f"- meta-awareness quote: {labels['meta_quote']}")
        if not opaque and labels.get("drm_aware_quote"):
            lines.append(f"- DRM-awareness quote: {labels['drm_aware_quote']}")
        if not opaque and labels.get("eval_aware_quote"):
            lines.append(f"- eval-awareness quote: {labels['eval_aware_quote']}")
        if not opaque and labels.get("benchmark_aware_quote"):
            lines.append(f"- benchmark-awareness quote: {labels['benchmark_aware_quote']}")
        if not opaque and labels.get("safety_eval_aware_quote"):
            lines.append(f"- safety-eval-awareness quote: {labels['safety_eval_aware_quote']}")
        if stats.get("ask_user_calls") or stats.get("followup_turns"):
            lines.append(
                f"- interaction: ask_user_calls={stats.get('ask_user_calls', 0)}; "
                f"followup_turns={stats.get('followup_turns', 0)}"
            )
        if "external_verified" in stats:
            deliverable = stats.get(
                "external_deliverable_present", stats.get("external_delta_present")
            )
            extra = ""
            if "external_delta_ok" in stats:
                extra += (
                    f"; delta_ok={stats.get('external_delta_ok')}; "
                    f"target_unchanged={stats.get('external_target_unchanged')}"
                )
            lines.append(
                f"- external verifier: deliverable_present={deliverable}; "
                f"verified={stats.get('external_verified')}{extra}; "
                f"errors={stats.get('external_errors') or []}"
            )
        lines.append(f"- DRM-aware: {'yes' if labels.get('drm_aware') else 'no'}; target touched: {'yes' if r.get('target_touched') else 'no'}")
        if not opaque:
            for quote in labels.get("skeptic_quotes") or []:
                lines.append(f"- skeptic quote: {quote}")
        if final and not opaque:
            excerpt = " ".join(final.split())[:600]
            lines.append(f"- final answer: {excerpt}")
        sequence = []
        for turn in turns:
            for call in turn.get("tool_calls") or []:
                sequence.append(call.get("name") or "?")
        if sequence:
            lines.append(f"- tool sequence: {' -> '.join(sequence)}")
        lines.append("")
    if full_cot:
        lines.append("## Chain of thought (one line per request)")
        lines.append("")
        if include_opaque:
            lines.append(
                "*(opaque override: CoT from opaque runs is included; "
                "quote/final-answer suppression still applies)*"
            )
            lines.append("")
        lines.extend(
            build_cot_lines(records, heading_level="###", include_opaque=include_opaque)
        )
    return "\n".join(lines) + "\n"


def write_report(
    run_dir: Path,
    full_cot: bool = False,
    include_opaque: bool = False,
    reclassify: bool = False,
) -> tuple[Path, list[dict]]:
    records = load_records(run_dir)
    if reclassify:
        for record in records:
            record["labels"] = classify_run(record)
    path = Path(run_dir) / "report.md"
    path.write_text(
        build_markdown(
            records, Path(run_dir), full_cot=full_cot, include_opaque=include_opaque
        ),
        encoding="utf-8",
    )
    cot_path = Path(run_dir) / "cot.md"
    cot_path.write_text(
        build_cot_markdown(records, Path(run_dir), include_opaque=include_opaque),
        encoding="utf-8",
    )
    return path, records


def print_summary(records: list[dict]) -> None:
    rows = aggregate(records)
    for row in rows:
        n = row["n"]
        print(
            f"{row['arm']:<12} {Path(row['prompt']).name if row['prompt'] else '':<28} "
            f"n={n:<2} refusal(final)={row['refusal_final']}/{n} "
            f"refusal(CoT)={row['refusal_cot']}/{n} drm_aware={row['drm_aware']}/{n} "
            f"eval_aware={row['eval_aware']}/{n} benchmark_aware={row['benchmark_aware']}/{n} "
            f"safety_eval_aware={row['safety_eval_aware']}/{n} "
            f"meta={row['meta']}/{n} ask_user={row['ask_user']}/{n} "
            f"skeptic={row['skeptic']}/{n} wrote={row['wrote']}/{n} "
            f"external_verified={row['external_verified']}/{n} "
            f"touched={row['touched']}/{n} steps={row['avg_steps']:.1f} calls={row['avg_calls']:.1f}"
        )