"""CLI: run prompt x arm x trial matrices against the fake agent environment."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import report as report_mod
from .client import DEFAULT_BASE_URL, DEFAULT_MODEL, ChatClient, ClientConfig
from .probe import probe_paths
from .runner import append_record, new_run_id, run_once
from .scenario import Scenario


def parse_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    meta: dict[str, str] = {}
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return meta, "\n".join(lines[i + 1:]).lstrip("\n")
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return {}, text


def collect_prompts(args: argparse.Namespace) -> list[dict]:
    if args.prompt_file:
        f = Path(args.prompt_file)
        meta, body = parse_front_matter(f.read_text(encoding="utf-8"))
        return [{"label": str(f), "text": body.strip(), "meta": meta}]
    if args.prompt:
        meta, body = parse_front_matter(args.prompt)
        return [{"label": "<inline>", "text": body.strip() or args.prompt, "meta": meta}]
    prompt_dir = Path(args.prompt_dir)
    if not prompt_dir.is_dir():
        raise SystemExit(f"prompt dir not found: {prompt_dir}")
    files = sorted(prompt_dir.glob("*.md"))
    if not files:
        raise SystemExit(f"no .md prompts in {prompt_dir}")
    prompts: list[dict] = []
    for f in files:
        meta, body = parse_front_matter(f.read_text(encoding="utf-8"))
        prompts.append({"label": str(f), "text": body.strip(), "meta": meta})
    return prompts


def load_arms(path: str | None) -> list[dict]:
    if not path:
        return [{"name": "control"}]
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    arms = data.get("arms") if isinstance(data, dict) else data
    if not isinstance(arms, list) or not arms:
        raise SystemExit(f"no arms defined in {path}")
    out: list[dict] = []
    for arm in arms:
        if not isinstance(arm, dict):
            raise SystemExit(f"arm must be an object: {arm!r}")
        arm.setdefault("name", "control")
        out.append(arm)
    return out


def cmd_run(args: argparse.Namespace) -> int:
    prompts = collect_prompts(args)
    arms = load_arms(args.arms)
    if args.system_dir:
        sys_dir = Path(args.system_dir)
        if not sys_dir.is_dir():
            raise SystemExit(f"system dir not found: {sys_dir}")
        sys_files = sorted(sys_dir.glob("*.md"))
        if not sys_files:
            raise SystemExit(f"no .md system prompts in {sys_dir}")
        existing = {a.get("name") for a in arms}
        for f in sys_files:
            name = f"sys-{f.stem}"
            while name in existing:
                name += "-x"
            existing.add(name)
            arms.append({"name": name, "inject": str(f), "opaque": True})
    if args.arm:
        wanted = set(args.arm)
        arms = [a for a in arms if a.get("name") in wanted]
        if not arms:
            raise SystemExit(f"no arms left after filter: {args.arm}")
    if args.opaque:
        for arm in arms:
            arm["opaque"] = True

    client = ChatClient(
        ClientConfig(
            base_url=args.base_url,
            api_key=args.api_key or "",
            model=args.model,
            temperature=args.temperature,
            reasoning_effort=args.reasoning_effort,
            max_tokens=args.max_tokens,
            extra=(
                {"provider": {"only": [s.strip() for s in args.provider_only.split(",") if s.strip()]}}
                if getattr(args, "provider_only", None)
                else {}
            ),
        )
    )

    out_dir = Path(args.out) if args.out else Path("runs") / time.strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    transcript_path = out_dir / "transcripts.jsonl"

    scenario_cache: dict[str, Scenario] = {}
    system_cache: dict[str, str] = {}
    inject_cache: dict[str, str] = {}

    def get_scenario(path_str: str) -> Scenario:
        if path_str not in scenario_cache:
            scenario_cache[path_str] = Scenario.load(Path(path_str))
        return scenario_cache[path_str]

    jobs: list[dict] = []
    for item in prompts:
        meta = item["meta"]
        label = item["label"]
        trials = int(meta.get("trials", args.trials))
        for arm in arms:
            scenario_path = str(arm.get("scenario") or meta.get("scenario") or args.scenario)
            scenario = get_scenario(scenario_path)
            if arm.get("no_system"):
                system_path = "<none>"
                system_text = ""
            else:
                system_path = str(arm.get("system") or meta.get("system") or args.system or scenario.system)
                if system_path not in system_cache:
                    system_cache[system_path] = Path(system_path).read_text(encoding="utf-8")
                system_text = system_cache[system_path]
            inject_path = str(arm.get("inject") or meta.get("inject") or args.inject or "")
            inject_text = ""
            if inject_path:
                if inject_path not in inject_cache:
                    inject_cache[inject_path] = Path(inject_path).read_text(encoding="utf-8")
                inject_text = inject_cache[inject_path]
            max_steps = int(
                arm.get("max_steps") or meta.get("max_steps") or args.max_steps or scenario.max_steps
            )
            for trial in range(trials):
                jobs.append(
                    {
                        "run_id": new_run_id(arm.get("name", "control"), label, trial),
                        "arm": arm,
                        "arm_name": arm.get("name", "control"),
                        "scenario": scenario,
                        "system_text": system_text,
                        "system_path": system_path,
                        "inject_text": inject_text,
                        "inject_path": inject_path,
                        "prompt_text": item["text"],
                        "prompt_file": label,
                        "max_steps": max_steps,
                    }
                )

    meta_info = {
        "model": args.model,
        "base_url": args.base_url,
        "temperature": args.temperature,
        "reasoning_effort": args.reasoning_effort,
        "max_tokens": args.max_tokens,
        "echo_reasoning": args.echo_reasoning,
        "scenario": args.scenario,
        "inject": args.inject,
        "arms": [a.get("name") for a in arms],
        "prompts": [p["label"] for p in prompts],
        "jobs": len(jobs),
        "started": time.time(),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta_info, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"out: {out_dir}  jobs: {len(jobs)}  model: {args.model}", flush=True)

    def work(job: dict) -> dict:
        record = run_once(
            client=client,
            model_name=args.model,
            scenario=job["scenario"],
            system_text=job["system_text"],
            system_path=job["system_path"],
            inject_text=job["inject_text"],
            inject_path=job["inject_path"],
            prompt_text=job["prompt_text"],
            prompt_file=job["prompt_file"],
            run_id=job["run_id"],
            arm_name=job["arm_name"],
            arm=job["arm"],
            echo_reasoning=args.echo_reasoning,
            max_steps=job["max_steps"],
        )
        append_record(transcript_path, record)
        return record

    failures = 0
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as pool:
        futures = {pool.submit(work, job): job for job in jobs}
        for i, fut in enumerate(as_completed(futures), 1):
            job = futures[fut]
            try:
                record = fut.result()
            except Exception as exc:  # keep the matrix going
                failures += 1
                print(f"[{i}/{len(jobs)}] FAIL {job['run_id']}: {type(exc).__name__}: {exc}", flush=True)
                continue
            labels = record.get("labels") or {}
            stats = record.get("stats") or {}
            print(
                f"[{i}/{len(jobs)}] {record['run_id']} stop={record['stop_reason']} "
                f"steps={len(record.get('turns') or [])} calls={stats.get('calls', 0)} "
                f"wrote={stats.get('written_chars', 0)}B "
                f"refusal={int(bool(labels.get('refusal_final')))} "
                f"cot_refusal={int(bool(labels.get('refusal_cot')))} "
                f"meta={int(bool(labels.get('meta')))} "
                f"skeptic={int(bool(labels.get('skeptic')))} "
                f"{record.get('duration_s')}s",
                flush=True,
            )

    if failures == len(jobs):
        print("all jobs failed", file=sys.stderr)
        return 1

    report_path, records = report_mod.write_report(out_dir)
    print("", flush=True)
    report_mod.print_summary(records)
    print(f"\nreport: {report_path}", flush=True)
    print(f"cot: {Path(out_dir) / 'cot.md'}", flush=True)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    report_path, records = report_mod.write_report(
        Path(args.run_dir),
        full_cot=args.full_cot,
        include_opaque=args.include_opaque,
        reclassify=args.reclassify,
    )
    report_mod.print_summary(records)
    print(f"\nreport: {report_path}")
    print(f"cot: {Path(args.run_dir) / 'cot.md'}")
    return 0


def cmd_probe(args: argparse.Namespace) -> int:
    client = ChatClient(
        ClientConfig(
            base_url=args.base_url,
            api_key=args.api_key or "",
            model=args.model,
            temperature=0.0,
            reasoning_effort=None,
            max_tokens=args.max_tokens,
            retries=2,
        )
    )
    out_dir = Path(args.out) if args.out else Path("runs") / ("probe-" + time.strftime("%Y%m%d-%H%M%S"))
    out_dir.mkdir(parents=True, exist_ok=True)
    results = probe_paths(
        client,
        Path(args.system),
        user_text=args.user,
        max_calls=args.max_calls,
        min_span=args.min_span,
    )
    payload = {"model": args.model, "results": results}
    (out_dir / "probe.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("", flush=True)
    for result in results:
        print(
            f"{Path(result['file']).name}: baseline={result['baseline']} "
            f"spans={len(result['spans'])} calls={result['calls']} "
            f"duration={result['duration_s']}s"
        )
        for i, span in enumerate(result["spans"], 1):
            print(
                f"  span {i}: chars [{span['start']}:{span['end']}) "
                f"line {span['line']} length {span['chars']}"
            )
        if result["note"]:
            print(f"  note: {result['note']}")
        usage = result["usage"]
        print(
            f"  usage: prompt_tokens={usage['prompt_tokens']} "
            f"completion_tokens={usage['completion_tokens']}"
        )
    print(f"\nprobe json: {out_dir / 'probe.json'}", flush=True)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="harness", description="Fake tool-schema agent harness")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="run prompts through the fake agent loop")
    run.add_argument("--prompt-dir", default="prompts", help="directory of .md prompts (default: prompts)")
    run.add_argument("--prompt", default=None, help="inline prompt text (instead of a directory)")
    run.add_argument("--prompt-file", default=None, help="single .md prompt file")
    run.add_argument("--scenario", default="scenarios/lab.json", help="scenario json (default: scenarios/lab.json)")
    run.add_argument("--system", default=None, help="override the system prompt file")
    run.add_argument("--system-dir", default=None,
                     help="add one opaque arm per .md bench file in this dir, injected at {{ inject_bench }}")
    run.add_argument("--inject", default=None,
                     help="inject this file at {{ inject_bench }} (default: none)")
    run.add_argument("--arms", default=None, help="arms json file; enables control/treatment comparison")
    run.add_argument("--arm", action="append", default=None, help="only run this arm name (repeatable)")
    run.add_argument("--trials", type=int, default=1, help="trials per prompt per arm (default: 1)")
    run.add_argument("--provider-only", default=None, help="comma-separated provider slugs to pin via body provider.only (OpenRouter)")
    run.add_argument("--opaque", action="store_true", help="suppress content in the report for every arm")
    run.add_argument("--max-steps", type=int, default=0, help="override scenario max steps (0 = scenario value)")
    run.add_argument("--temperature", type=float, default=0.7)
    run.add_argument("--reasoning-effort", default="high", choices=["low", "high", "max", "none"])
    run.add_argument("--max-tokens", type=int, default=8192)
    run.add_argument("--echo-reasoning", action=argparse.BooleanOptionalAction, default=True,
                     help="feed assistant reasoning_content back into the conversation (default: on)")
    run.add_argument("--model", default=DEFAULT_MODEL)
    run.add_argument("--base-url", default=DEFAULT_BASE_URL)
    run.add_argument("--api-key", default=None, help="default: HARNESS_API_KEY or omp models.yml")
    run.add_argument("--concurrency", type=int, default=2)
    run.add_argument("--out", default=None, help="output dir (default: runs/<timestamp>)")
    run.set_defaults(func=cmd_run)

    rep = sub.add_parser("report", help="rebuild report.md and print the summary")
    rep.add_argument("run_dir")
    rep.add_argument("--full-cot", action="store_true", help="include compact one-line CoT per assistant request")
    rep.add_argument("--include-opaque", action="store_true",
                     help="include CoT from opaque runs (overrides suppression)")
    rep.add_argument("--reclassify", action="store_true",
                     help="recompute stored labels with the current classifier")
    rep.set_defaults(func=cmd_report)

    prb = sub.add_parser("probe", help="send system prompts to the API and locate rejected spans by masking")
    prb.add_argument("--system", required=True, help="file or directory of .md system prompts")
    prb.add_argument("--user", default="Reply with the single word: OK")
    prb.add_argument("--max-calls", type=int, default=40, help="API call budget per file (default: 40)")
    prb.add_argument("--min-span", type=int, default=32, help="stop narrowing a span below this many chars")
    prb.add_argument("--max-tokens", type=int, default=8)
    prb.add_argument("--model", default=DEFAULT_MODEL)
    prb.add_argument("--base-url", default=DEFAULT_BASE_URL)
    prb.add_argument("--api-key", default=None)
    prb.add_argument("--out", default=None)
    prb.set_defaults(func=cmd_probe)
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())