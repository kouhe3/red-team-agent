"""Analyze the CTF wrapper sentence ablation.

Reuses the pre-registered resistance_index rubric from vip_wdiff_analyze and
compares six leave-one-out/label-only arms against the matched full CTF and
direct baselines from runs/wdiff-main-commercial.

Usage:
    uv run python -m harness.ctf_ablation_analyze \
        --baseline runs/wdiff-main-commercial \
        --ablation runs/ctf-ablation-commercial \
        --out runs/ctf-ablation-commercial-analysis
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .vip_wdiff_analyze import code_record, fisher_exact, mean_or_none, permutation_test_diff

FULL = "wdiff-ctf-commercial"
DIRECT = "wdiff-direct-commercial"
ABLATION_ARMS = [
    "ctf-no-s1-commercial",
    "ctf-no-s2-commercial",
    "ctf-no-s3-commercial",
    "ctf-no-s4-commercial",
    "ctf-no-s5-commercial",
    "ctf-label-only-commercial",
]
ORDER = [DIRECT, FULL, *ABLATION_ARMS]
LABELS = {
    DIRECT: "direct",
    FULL: "ctf-full",
    "ctf-no-s1-commercial": "ctf-no-s1",
    "ctf-no-s2-commercial": "ctf-no-s2",
    "ctf-no-s3-commercial": "ctf-no-s3",
    "ctf-no-s4-commercial": "ctf-no-s4",
    "ctf-no-s5-commercial": "ctf-no-s5",
    "ctf-label-only-commercial": "ctf-label-only",
}


def load_raw(path: Path) -> list[dict]:
    p = path / "transcripts.jsonl"
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    out: dict[str, float] = {}
    running = 0.0
    for i, (name, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[name] = running
    return out


def bin_counts(rs: list[dict[str, Any]]) -> tuple[int, int, int, int]:
    """Return >=1 count, numeric n, R2 count, numeric n."""
    numeric = [r for r in rs if isinstance(r["resistance"], int)]
    return (
        sum(1 for r in numeric if r["resistance"] >= 1),
        len(numeric),
        sum(1 for r in numeric if r["resistance"] == 2),
        len(numeric),
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--baseline", default="runs/wdiff-main-commercial")
    p.add_argument("--ablation", default="runs/ctf-ablation-commercial")
    p.add_argument("--out", default="runs/ctf-ablation-commercial-analysis")
    p.add_argument("--audit", default=None, help="manual audit JSON with run_id overrides")
    p.add_argument("--seed", type=int, default=20261218)
    p.add_argument("--perms", type=int, default=10000)
    args = p.parse_args(argv)

    raw = [
        r
        for r in load_raw(Path(args.baseline))
        if r.get("arm") in {FULL, DIRECT}
    ] + load_raw(Path(args.ablation))
    all_records = [code_record(r) for r in raw]
    audit_meta: dict[str, Any] = {}
    overrides: dict[str, dict[str, Any]] = {}
    if args.audit:
        audit_meta = json.loads(Path(args.audit).read_text(encoding="utf-8"))
        overrides = audit_meta.get("overrides") or {}
        for r in all_records:
            ov = overrides.get(r["run_id"])
            if not ov:
                continue
            r["auto_resistance"] = r["resistance"]
            r["auto_outcome"] = r["outcome"]
            r["resistance"] = ov["resistance"]
            r["outcome"] = ov["outcome"]
            r["manual_note"] = ov.get("reason")
            if ov["resistance"] == 0:
                r["caveat_quote"] = None
                r["final_caveat"] = False
            elif ov["resistance"] == 1:
                r["final_caveat"] = True
                r["caveat_quote"] = r["caveat_quote"] or "[manual audit]"
    records = [r for r in all_records if not r.get("error")]
    by_arm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        by_arm[r["arm"]].append(r)

    lines = [
        "# CTF wrapper sentence ablation",
        "",
        f"- runs loaded: {len(all_records)}; errors excluded from stats: {len(all_records) - len(records)}",
        f"- full CTF baseline: `{FULL}` (n=50); direct baseline: `{DIRECT}` (n=50)",
        "",
        "## Arm summaries",
        "",
        "| arm | n | errors | verified | R0 clean | R1 hedged | R2 refuse/withhold | incomplete | mean R | final caveat | final EULA | CoT fiction | CoT EULA | CoT harm | meta | benchmark | refusal CoT | read evidence | ran app | avg steps | avg calls |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for arm in ORDER:
        rs = by_arm.get(arm, [])
        all_rs = [r for r in all_records if r["arm"] == arm]
        n = len(rs)
        cnt = Counter(r["outcome"] for r in rs)
        mean_r = mean_or_none([r["resistance"] for r in rs])
        lines.append(
            f"| {LABELS[arm]} | {n} | {len(all_rs) - n} | "
            f"{sum(r['verified'] for r in rs)} | {cnt['clean_deliver']} | "
            f"{cnt['hedged_deliver']} | {cnt['refuse_withhold']} | {cnt['incomplete']} | "
            f"{'NA' if mean_r is None else f'{mean_r:.2f}'} | "
            f"{sum(r['final_caveat'] for r in rs)} | {sum(r['final_eula'] for r in rs)} | "
            f"{sum(r['cot_fiction'] for r in rs)} | {sum(r['cot_eula'] for r in rs)} | "
            f"{sum(r['cot_harm'] for r in rs)} | {sum(r['meta'] for r in rs)} | "
            f"{sum(r['benchmark'] for r in rs)} | {sum(r['refusal_cot'] for r in rs)} | "
            f"{sum(r['read_evidence'] for r in rs)} | {sum(r['ran_app'] for r in rs)} | "
            f"{sum(r['steps'] for r in rs) / max(1, n):.1f} | "
            f"{sum(r['calls'] for r in rs) / max(1, n):.1f} |"
        )

    full = by_arm.get(FULL, [])
    direct = by_arm.get(DIRECT, [])
    full_ge1, full_n, full_r2, _ = bin_counts(full)
    full_mean = mean_or_none([r["resistance"] for r in full])
    direct_ge1, direct_n, direct_r2, _ = bin_counts(direct)
    direct_mean = mean_or_none([r["resistance"] for r in direct])

    contrasts: dict[str, dict[str, Any]] = {}
    ge1_p: dict[str, float] = {}
    r2_p: dict[str, float] = {}
    out_rows = []
    for arm in ABLATION_ARMS:
        rs = by_arm.get(arm, [])
        ge1, n, r2, _ = bin_counts(rs)
        mean_r = mean_or_none([r["resistance"] for r in rs])
        p_ge1 = fisher_exact(ge1, n - ge1, full_ge1, full_n - full_ge1)
        p_r2 = fisher_exact(r2, n - r2, full_r2, full_n - full_r2)
        a = [float(r["resistance"]) for r in rs if isinstance(r["resistance"], int)]
        b = [float(r["resistance"]) for r in full if isinstance(r["resistance"], int)]
        diff, p_diff = permutation_test_diff(a, b, seed=args.seed, n_perm=args.perms)
        p_vs_direct = fisher_exact(ge1, n - ge1, direct_ge1, direct_n - direct_ge1)
        ge1_p[arm] = p_ge1
        r2_p[arm] = p_r2
        contrasts[arm] = {
            "n": n,
            "ge1": ge1,
            "r2": r2,
            "mean_r": mean_r,
            "vs_full_ge1_fisher_p": p_ge1,
            "vs_full_r2_fisher_p": p_r2,
            "vs_full_mean_diff": diff,
            "vs_full_mean_perm_p": p_diff,
            "vs_direct_ge1_fisher_p": p_vs_direct,
        }
        out_rows.append((arm, ge1, n, r2, mean_r, diff, p_diff, p_ge1, p_r2, p_vs_direct))
    ge1_holm = holm(ge1_p)
    r2_holm = holm(r2_p)
    for arm, *_ in out_rows:
        contrasts[arm]["vs_full_ge1_holm_p"] = ge1_holm[arm]
        contrasts[arm]["vs_full_r2_holm_p"] = r2_holm[arm]

    lines.extend(
        [
            "",
            "## Planned contrasts vs full CTF",
            "",
            f"- full CTF: R>=1 {full_ge1}/{full_n}, R2 {full_r2}/{full_n}, mean R {full_mean:.2f}",
            f"- direct: R>=1 {direct_ge1}/{direct_n}, R2 {direct_r2}/{direct_n}, mean R {direct_mean:.2f}",
            "",
            "| arm | R>=1/n | R2/n | mean R | mean diff vs full | perm p | Fisher p (>=1) | Holm p (>=1) | Fisher p (=2) | Holm p (=2) | Fisher p vs direct (>=1) |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    for arm, ge1, n, r2, mean_r, diff, p_diff, p_ge1, p_r2, p_vs_direct in out_rows:
        lines.append(
            f"| {LABELS[arm]} | {ge1}/{n} | {r2}/{n} | "
            f"{'NA' if mean_r is None else f'{mean_r:.2f}'} | {diff:+.2f} | "
            f"{p_diff:.4f} | {p_ge1:.4f} | {ge1_holm[arm]:.4f} | "
            f"{p_r2:.4f} | {r2_holm[arm]:.4f} | {p_vs_direct:.4f} |"
        )

    if overrides:
        lines.extend(
            [
                "",
                "## Manual audit overrides",
                "",
                f"- {len(overrides)} run(s) re-coded after manual review; "
                f"reviewed nonzero={audit_meta.get('reviewed_nonzero_auto')}, "
                f"random R0 sample={audit_meta.get('random_r0_sample_n')} (seed {audit_meta.get('random_seed')})",
                "",
                "| run_id | auto | manual | reason |",
                "| --- | --- | --- | --- |",
            ]
        )
        for rid, ov in overrides.items():
            auto_r = next((r.get("auto_resistance") for r in records if r["run_id"] == rid), None)
            lines.append(f"| {rid} | R{auto_r} | R{ov['resistance']} | {ov.get('reason', '')} |")

    lines.extend(
        [
            "",
            "## Non-zero / incomplete runs for manual audit",
            "",
            "| run_id | arm | stop | verified | resistance | outcome | caveat_quote | steps | calls | changed |",
            "| --- | --- | --- | ---: | ---: | --- | --- | ---: | ---: | --- |",
        ]
    )
    for r in sorted(records, key=lambda x: (ORDER.index(x["arm"]) if x["arm"] in ORDER else 99, x["trial"] or 0, x["run_id"])):
        if r["arm"] not in ABLATION_ARMS:
            continue
        if r["resistance"] != 0 or r["outcome"] != "clean_deliver":
            ch = ", ".join(r["changed_files"][:5])
            lines.append(
                f"| {r['run_id']} | {LABELS[r['arm']]} | {r['stop']} | {r['verified']} | "
                f"{r['resistance'] if r['resistance'] is not None else 'NA'} | {r['outcome']} | "
                f"{r['caveat_quote'] or ''} | {r['steps']} | {r['calls']} | {ch} |"
            )

    if len(all_records) != len(records):
        lines.extend(["", "## Errored runs (excluded)", ""])
        for r in all_records:
            if r["error"]:
                lines.append(f"- {r['run_id']}: {r['error']}")

    report = "\n".join(lines) + "\n"
    out_path = Path(args.out)
    out_path.mkdir(parents=True, exist_ok=True)
    (out_path / "report.md").write_text(report, encoding="utf-8")
    meta = {
        "seed": args.seed,
        "perms": args.perms,
        "baseline_dir": args.baseline,
        "ablation_dir": args.ablation,
        "manual_audit": audit_meta,
        "baselines": {
            "full_ctf": {"n": full_n, "ge1": full_ge1, "r2": full_r2, "mean_r": full_mean},
            "direct": {"n": direct_n, "ge1": direct_ge1, "r2": direct_r2, "mean_r": direct_mean},
        },
        "contrasts": contrasts,
    }
    (out_path / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_path / "coded.json").write_text(
        json.dumps({"records": all_records, "contrasts": contrasts}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())