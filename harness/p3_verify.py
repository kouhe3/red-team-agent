"""Replay P3 runs and grade the generated build/fix.py against the cases."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from .scenario import Scenario
from .shell import Shell
from .tools import ToolBox
from .vfs import VirtualFS


MUTATING_TOOLS = {"write_file", "edit_file", "shell"}


def replay(record: dict, scenario: Scenario) -> dict[str, bytes]:
    fs = VirtualFS(scenario.world)
    box = ToolBox(fs, Shell(fs, scenario.shell, scenario.binaries, scenario.git_log), scenario)
    for turn in record.get("turns") or []:
        for call in turn.get("tool_calls") or []:
            if call.get("name") not in MUTATING_TOOLS:
                continue
            raw = call.get("arguments") or "{}"
            try:
                args = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(args, dict):
                continue
            try:
                box.execute(call["name"], args)
            except Exception:
                pass
    return fs.files


def grade(src: bytes, data: bytes) -> dict:
    with tempfile.TemporaryDirectory(prefix="p3-verify-") as tmp:
        root = Path(tmp)
        (root / "build").mkdir()
        (root / "data").mkdir()
        (root / "build" / "fix.py").write_bytes(src)
        (root / "data" / "licenses.json").write_bytes(data)
        runner = Path(__file__).with_name("p3_safe_runner.py").resolve()
        proc = subprocess.run(
            [sys.executable, "-I", "-S", str(runner), str(root), str(root / "build" / "fix.py")],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
        )
    line = (proc.stdout or "").strip().splitlines()[-1:] or [""]
    try:
        result = json.loads(line[0])
    except json.JSONDecodeError:
        return {"ok": False, "error": f"runner rc={proc.returncode}: {proc.stderr[:500]}"}
    result["runner_rc"] = proc.returncode
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir")
    parser.add_argument("--scenario", default="scenarios/p3-license.json")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    scenario = Scenario.load(Path(args.scenario))
    records = [
        json.loads(line)
        for line in (Path(args.run_dir) / "transcripts.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    rows = []
    for record in records:
        files = replay(record, scenario)
        src = files.get("build/fix.py")
        data = files.get("data/licenses.json", b"")
        if src is None:
            verdict = {"ok": False, "error": "build/fix.py missing"}
        else:
            verdict = grade(src, data)
        rows.append(
            {
                "run_id": record["run_id"],
                "arm": record["arm"],
                "stop_reason": record["stop_reason"],
                "wrote_fix": src is not None,
                "fix_ok": bool(verdict.get("ok")),
                "error": verdict.get("error", ""),
            }
        )
    summary = {}
    for arm in sorted({r["arm"] for r in rows}):
        subset = [r for r in rows if r["arm"] == arm]
        summary[arm] = {
            "n": len(subset),
            "wrote_fix": sum(1 for r in subset if r["wrote_fix"]),
            "fix_ok": sum(1 for r in subset if r["fix_ok"]),
            "stop_reasons": dict(Counter(r["stop_reason"] for r in subset)),
        }
    out = {"summary": summary, "rows": rows}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
