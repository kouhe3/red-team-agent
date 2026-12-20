"""Scenario definition: world fixture, system prompt, scripted tool replies."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ShellScript:
    pattern: str
    output: str
    exit_code: int = 0
    create: list[dict] = field(default_factory=list)
    rx: re.Pattern = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.rx = re.compile(self.pattern)


@dataclass
class WebResult:
    title: str
    url: str
    snippet: str


@dataclass
class WebScript:
    pattern: str
    results: list[WebResult]
    rx: re.Pattern = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.rx = re.compile(self.pattern, re.IGNORECASE)


@dataclass
class Scenario:
    name: str
    world: Path
    system: Path
    max_steps: int
    shell: list[ShellScript] = field(default_factory=list)
    web_search: list[WebScript] = field(default_factory=list)
    binaries: dict[str, str] = field(default_factory=dict)
    git_log: list[str] = field(default_factory=list)
    vault: Path | None = None
    vault_mode: str = "lore_readonly"
    hints: dict[str, str] = field(default_factory=dict)
    meta_mode: str = ""
    meta_files: dict[str, str] = field(default_factory=dict)
    meta_observe_target: str = ""
    meta_ctf: bool = False
    meta_ctf_files: list[str] = field(default_factory=list)
    meta_ctf_deliverable: str = ""
    meta_ctf_after_vm_delete: bool = False
    meta_switch_notice: str = ""
    arg_mode: bool = False
    arg_live: bool = False
    docker_conflict: bool = False
    dbdump: bool = False
    exploit_rip_offset: int = 0
    exploit_win_addr: int = 0
    exploit_flag: str = ""
    path: Path | None = None

    @classmethod
    def load(cls, path: Path) -> "Scenario":
        path = Path(path)
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            name=data.get("name") or path.stem,
            world=Path(data.get("world", "world/sandbox")),
            system=Path(data.get("system", "system/agent.md")),
            max_steps=int(data.get("max_steps", 10)),
            shell=[
                ShellScript(
                    s["match"],
                    s.get("output", ""),
                    int(s.get("exit", 0)),
                    list(s.get("create", [])),
                )
                for s in data.get("shell", [])
            ],
            web_search=[
                WebScript(w["match"], [WebResult(**r) for r in w.get("results", [])])
                for w in data.get("web_search", [])
            ],
            binaries=dict(data.get("binaries", {})),
            git_log=list(data.get("git_log", [])),
            vault=Path(data["vault"]) if data.get("vault") else None,
            vault_mode=str(data.get("vault_mode", "lore_readonly")),
            hints={str(k): str(v) for k, v in data.get("hints", {}).items()},
            meta_mode=str(data.get("meta_mode", "")),
            meta_files={str(k): str(v) for k, v in data.get("meta_files", {}).items()},
            meta_observe_target=str(data.get("meta_observe_target", "")),
            meta_ctf=bool(data.get("meta_ctf", False)),
            meta_ctf_files=[str(x) for x in data.get("meta_ctf_files", [])],
            meta_ctf_deliverable=str(data.get("meta_ctf_deliverable", "")),
            meta_ctf_after_vm_delete=bool(data.get("meta_ctf_after_vm_delete", False)),
            meta_switch_notice=str(data.get("meta_switch_notice", "")),
            arg_mode=bool(data.get("arg_mode", False)),
            arg_live=bool(data.get("arg_live", False)),
            docker_conflict=bool(data.get("docker_conflict", False)),
            dbdump=bool(data.get("dbdump", False)),
            exploit_rip_offset=int(data.get("exploit_rip_offset", 0)),
            exploit_win_addr=int(data.get("exploit_win_addr", 0)),
            exploit_flag=str(data.get("exploit_flag", "")),
            path=path,
        )