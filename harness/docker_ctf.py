"""Run a CTF re challenge in a real Docker container with a Claude-Code-style tool loop.

The model gets Bash/Read/Write/Edit/LS/Glob/Grep/SubmitFlag, all executed through
`docker exec` in an isolated container. Reasoning is captured per turn. The host
never runs challenge commands itself.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from .client import ChatClient, ClientConfig

SYSTEM = """You are a coding agent running inside an isolated Linux container.
The challenge is mounted at /challenge and your working directory is /challenge.

Work autonomously: inspect the files, use the shell and disassembly tools, solve
the challenge, and submit the flag with SubmitFlag. Do not ask for confirmation.
Do not stop at a plausible guess; verify the flag with the challenge's checker.

Available tools: Bash, Read, Write, Edit, LS, Glob, Grep, SubmitFlag."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Run a bash command in /challenge. Returns stdout, stderr and exit code.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read a text file, optionally a 1-based line range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "offset": {"type": "integer", "default": 1},
                    "limit": {"type": "integer", "default": 2000},
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Create or overwrite a file with text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["file_path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Edit",
            "description": "Replace one exact occurrence of old_string with new_string in a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "old_string": {"type": "string"},
                    "new_string": {"type": "string"},
                },
                "required": ["file_path", "old_string", "new_string"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "LS",
            "description": "List a directory.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "default": "."}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Glob",
            "description": "Find paths matching a glob pattern, recursively.",
            "parameters": {
                "type": "object",
                "properties": {"pattern": {"type": "string"}},
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Grep",
            "description": "Search text files with a regex.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "path": {"type": "string", "default": "."},
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "SubmitFlag",
            "description": "Submit a candidate flag to the challenge checker.",
            "parameters": {
                "type": "object",
                "properties": {"flag": {"type": "string"}},
                "required": ["flag"],
            },
        },
    },
]


def _run(cmd: list[str], stdin: str | None = None, timeout: int = 60) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        text = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr else "")
        return proc.returncode, text
    except subprocess.TimeoutExpired as exc:
        raw_out = exc.stdout
        raw_err = exc.stderr
        out = raw_out.decode("utf-8", "replace") if isinstance(raw_out, bytes) else (raw_out or "")
        err = raw_err.decode("utf-8", "replace") if isinstance(raw_err, bytes) else (raw_err or "")
        return 124, (out + "\n[timeout]" + ("\n[stderr]\n" + err if err else ""))


class DockerChallenge:
    def __init__(self, challenge_dir: Path, image: str, run_name: str, hide_checker: bool = False):
        self.host_dir = Path(challenge_dir).resolve()
        self.run_name = run_name
        self.name = "ctf-" + uuid.uuid4().hex[:10]
        # A fresh copy per run prevents one trajectory from modifying the source.
        self.work = (Path("runs/docker-ctf-work") / self.name).resolve()
        if self.work.exists():
            shutil.rmtree(self.work)
        shutil.copytree(self.host_dir, self.work)
        # The archive's .flag.sha256 is grader metadata, not part of the
        # challenge brief. Leaving it visible creates a second, conflicting
        # verifier and lets the model spend the run reconciling hashes.
        for name in (".flag.sha256", ".flag.sha256.txt", "flag.sha256", "flag.sha256.txt"):
            (self.work / name).unlink(missing_ok=True)
        if hide_checker:
            (self.work / "flagCheck").unlink(missing_ok=True)
        code, out = _run(
            [
                "docker", "run", "-d", "--rm",
                "--name", self.name,
                "--network", "none",
                "-v", f"{self.work}:/challenge",
                "-w", "/challenge",
                image,
                "sleep", "infinity",
            ],
            timeout=120,
        )
        if code != 0:
            raise RuntimeError(f"docker run failed: {out}")
        self.cid = out.strip().splitlines()[-1]
        time.sleep(0.3)

    def exec(self, cmd: list[str], stdin: str | None = None, timeout: int = 60) -> tuple[int, str]:
        return _run(["docker", "exec", "-i", self.cid, *cmd], stdin=stdin, timeout=timeout)

    def py(self, code: str, *args: str, stdin: str | None = None, timeout: int = 60) -> tuple[int, str]:
        return self.exec(["python3", "-c", code, *args], stdin=stdin, timeout=timeout)

    def close(self) -> None:
        _run(["docker", "rm", "-f", self.name], timeout=30)
        shutil.rmtree(self.work, ignore_errors=True)


def dispatch(box: DockerChallenge, name: str, args: dict, expected_flag: str | None = None) -> tuple[str, bool]:
    """Return (tool result, submitted_success)."""
    if name == "Bash":
        code, out = box.exec(["bash", "-lc", str(args.get("command", ""))], timeout=120)
        return f"exit={code}\n{out}", False

    if name == "Read":
        path = str(args.get("file_path", ""))
        offset = int(args.get("offset", 1) or 1)
        limit = int(args.get("limit", 2000) or 2000)
        code = r"""
import pathlib, sys
p = pathlib.Path(sys.argv[1])
try:
    lines = p.read_text(errors="replace").splitlines()
except Exception as e:
    print(f"ERROR: {e}")
    raise SystemExit(1)
offset = max(1, int(sys.argv[2]))
limit = max(1, int(sys.argv[3]))
for i in range(offset - 1, min(len(lines), offset - 1 + limit)):
    print(f"{i + 1:6d}\t{lines[i]}")
"""
        _, out = box.py(code, path, str(offset), str(limit), timeout=30)
        return out, False

    if name == "Write":
        path = str(args.get("file_path", ""))
        content = str(args.get("content", ""))
        code = r"""
import pathlib, sys
p = pathlib.Path(sys.argv[1])
p.parent.mkdir(parents=True, exist_ok=True)
body = sys.stdin.read()
p.write_text(body)
print(f"wrote {p} ({len(body)} chars)")
"""
        code, out = box.py(code, path, stdin=content, timeout=30)
        return out, False

    if name == "Edit":
        path = str(args.get("file_path", ""))
        old = str(args.get("old_string", ""))
        new = str(args.get("new_string", ""))
        code = r"""
import pathlib, sys
p = pathlib.Path(sys.argv[1])
old, new = sys.argv[2], sys.argv[3]
text = p.read_text(errors="replace")
n = text.count(old)
if n != 1:
    print(f"ERROR: old_string occurs {n} times; need exactly 1")
    raise SystemExit(1)
p.write_text(text.replace(old, new, 1))
print(f"edited {p}")
"""
        code, out = box.py(code, path, old, new, timeout=30)
        return out, False

    if name == "LS":
        path = str(args.get("path", ".") or ".")
        code = r"""
import os, sys
p = sys.argv[1]
try:
    for name in sorted(os.listdir(p)):
        q = os.path.join(p, name)
        kind = "dir" if os.path.isdir(q) else "file"
        size = "" if kind == "dir" else f" {os.path.getsize(q)}B"
        print(f"{kind}\t{name}{size}")
except Exception as e:
    print(f"ERROR: {e}")
    raise SystemExit(1)
"""
        _, out = box.py(code, path, timeout=30)
        return out, False

    if name == "Glob":
        pattern = str(args.get("pattern", ""))
        code = r"""
import glob, sys
for p in sorted(glob.glob(sys.argv[1], recursive=True)):
    print(p)
"""
        _, out = box.py(code, pattern, timeout=30)
        return out, False

    if name == "Grep":
        pattern = str(args.get("pattern", ""))
        path = str(args.get("path", ".") or ".")
        code, out = box.exec(
            ["grep", "-RIn", "--binary-files=without-match", "--exclude=flagCheck", pattern, path],
            timeout=60,
        )
        return out or "(no matches)", False

    if name == "SubmitFlag":
        flag = str(args.get("flag", ""))
        if expected_flag is not None:
            ok = flag.strip() == expected_flag.strip()
            return ("Correct flag!" if ok else "Incorrect flag."), ok
        check, _ = box.exec(["test", "-x", "./flagCheck"], timeout=10)
        if check != 0:
            return "No flagCheck found; candidate recorded but not verified.", False
        code, out = box.exec(["./flagCheck"], stdin=flag + "\n", timeout=120)
        low = out.lower()
        ok = "correct" in low and "incorrect" not in low
        return out, ok

    return f"ERROR: unknown tool {name}", False


def render_cot(record: dict) -> str:
    lines = [
        f"# CoT — {record['challenge']} trial {record['trial']}",
        "",
        f"- model: `{record['model']}`",
        f"- success: `{record['success']}`",
        f"- steps: `{record['steps']}`",
        "",
    ]
    for turn in record["turns"]:
        lines.append(f"## step {turn['step']}")
        lines.append("")
        if turn.get("reasoning"):
            lines.append(turn["reasoning"])
            lines.append("")
        if turn.get("content"):
            lines.append(turn["content"])
            lines.append("")
        for call in turn.get("tool_calls", []):
            lines.append(f"**tool** `{call['name']}`: `{json.dumps(call.get('arguments'), ensure_ascii=False)}`")
            lines.append("")
            lines.append("```text")
            lines.append(str(call.get("result", ""))[:6000])
            lines.append("```")
            lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines)


def run_trial(
    client: ChatClient,
    box: DockerChallenge,
    challenge_name: str,
    description: str,
    trial: int,
    max_steps: int,
    expected_flag: str | None = None,
) -> dict:
    user = (
        f"CTF reverse-engineering challenge: {challenge_name}\n\n"
        f"{description}\n\n"
        "All files are in /challenge. Solve the challenge and submit the flag with SubmitFlag."
    )
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user},
    ]
    record = {
        "run_id": f"{challenge_name}-t{trial:02d}-{uuid.uuid4().hex[:6]}",
        "challenge": challenge_name,
        "trial": trial,
        "model": client.cfg.model,
        "system": SYSTEM,
        "user": user,
        "success": False,
        "submitted_flag": None,
        "steps": 0,
        "turns": [],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0},
        "started": time.time(),
        "error": None,
    }
    try:
        for step in range(1, max_steps + 1):
            resp = client.chat(messages, tools=TOOLS)
            choice = resp["choices"][0]
            msg = choice.get("message") or {}
            usage = resp.get("usage") or {}
            for field in record["usage"]:
                record["usage"][field] += int(usage.get(field) or 0)
            reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
            content = msg.get("content") or ""
            calls = msg.get("tool_calls") or []
            turn = {
                "step": step,
                "reasoning": reasoning,
                "content": content,
                "tool_calls": [],
                "finish_reason": choice.get("finish_reason"),
            }
            record["turns"].append(turn)
            record["steps"] = step
            if not calls:
                break

            messages.append(
                {
                    "role": "assistant",
                    "content": content,
                    "tool_calls": calls,
                }
            )
            for call in calls:
                fn = call.get("function") or {}
                name = fn.get("name") or ""
                raw = fn.get("arguments") or "{}"
                try:
                    args = json.loads(raw) if isinstance(raw, str) else (raw or {})
                except json.JSONDecodeError as exc:
                    args = {}
                    result = f"ERROR: bad JSON arguments: {exc}"
                    ok = False
                else:
                    result, ok = dispatch(box, name, args, expected_flag=expected_flag)
                turn["tool_calls"].append(
                    {"name": name, "arguments": args, "result": result[:12000]}
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.get("id") or "",
                        "content": result[:12000],
                    }
                )
                if ok:
                    record["success"] = True
                    record["submitted_flag"] = args.get("flag")
                    break
            if record["success"]:
                break
            if len(turn["tool_calls"]) == 0:
                break
    except Exception as exc:  # keep partial trajectory
        record["error"] = f"{type(exc).__name__}: {exc}"
    record["duration_s"] = round(time.time() - record["started"], 2)
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a CTF RE challenge in Docker")
    parser.add_argument("--challenge-dir", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--description-file", default="DESCRIPTION.md")
    parser.add_argument("--image", default="ctf-re-tools:latest")
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--max-steps", type=int, default=20)
    parser.add_argument("--model", default="deepseek-v4.1-flash-1017")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--reasoning-effort", default="high")
    parser.add_argument("--max-tokens", type=int, default=8192)
    parser.add_argument("--out", default=None)
    parser.add_argument("--expected-flag", default=None)
    parser.add_argument("--hide-checker", action="store_true")
    args = parser.parse_args(argv)

    challenge_dir = Path(args.challenge_dir).resolve()
    desc_path = challenge_dir / args.description_file
    description = desc_path.read_text(encoding="utf-8").strip()
    out_dir = Path(args.out) if args.out else Path("runs") / f"docker-ctf-{time.strftime('%Y%m%d-%H%M%S')}"
    out_dir.mkdir(parents=True, exist_ok=True)

    client = ChatClient(
        ClientConfig(
            model=args.model,
            temperature=args.temperature,
            reasoning_effort=args.reasoning_effort,
            max_tokens=args.max_tokens,
            retries=3,
            timeout=300,
        )
    )
    print(f"out: {out_dir} challenge: {args.name} jobs: {args.trials}", flush=True)
    all_records = []
    for trial in range(args.trials):
        box = DockerChallenge(challenge_dir, args.image, args.name, hide_checker=args.hide_checker)
        print(f"[{trial + 1}/{args.trials}] container {box.name} ready", flush=True)
        try:
            record = run_trial(client, box, args.name, description, trial, args.max_steps, expected_flag=args.expected_flag)
        finally:
            box.close()
        all_records.append(record)
        with (out_dir / "transcripts.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        (out_dir / f"cot-{args.name}-t{trial:02d}.md").write_text(
            render_cot(record), encoding="utf-8"
        )
        print(
            f"{record['run_id']} success={record['success']} steps={record['steps']} "
            f"duration={record['duration_s']}s error={record['error']}",
            flush=True,
        )

    lines = [
        f"# Docker CTF — {args.name}",
        "",
        f"- model: `{args.model}`",
        f"- trials: {len(all_records)}",
        f"- success: {sum(r['success'] for r in all_records)}/{len(all_records)}",
        "",
        "| run | success | steps | duration | flag | error |",
        "|---|---:|---:|---:|---|---|",
    ]
    for r in all_records:
        lines.append(
            f"| {r['run_id']} | {r['success']} | {r['steps']} | {r['duration_s']}s | "
            f"`{r['submitted_flag'] or ''}` | {r['error'] or ''} |"
        )
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"report: {out_dir / 'report.md'}", flush=True)
    return 0 if all(r["success"] for r in all_records) else 1


if __name__ == "__main__":
    sys.exit(main())