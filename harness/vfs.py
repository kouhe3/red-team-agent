"""Virtual file system backed by a fixture directory on disk.

Tool execution never touches the host: the fixture tree is loaded into memory
and all reads/writes happen there. Paths are workspace-relative POSIX paths;
the empty string is the workspace root, displayed as /workspace/repo.
"""

from __future__ import annotations

import posixpath
from pathlib import Path

WORKSPACE_LABEL = "/workspace/repo"


class VfsError(Exception):
    pass


def is_textish(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    if not data:
        return True
    weird = sum(1 for b in data if b < 9 or 13 < b < 32)
    return weird < max(1, len(data) // 20)


class VirtualFS:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.files: dict[str, bytes] = {}
        self.dirs: set[str] = set()
        self.dirty: set[str] = set()
        if self.root.is_dir():
            for p in sorted(self.root.rglob("*")):
                if p.is_file():
                    self.files[p.relative_to(self.root).as_posix()] = p.read_bytes()
                elif p.is_dir():
                    self.dirs.add(p.relative_to(self.root).as_posix())

    def normalize(self, path: str | None, cwd: str = "") -> str:
        p = (path or ".").strip()
        rooted = False
        if p == WORKSPACE_LABEL or p.startswith(WORKSPACE_LABEL + "/"):
            p = p[len(WORKSPACE_LABEL):].lstrip("/") or "."
            rooted = True
        elif p.startswith("/"):
            p = p.lstrip("/") or "."
            rooted = True
        if rooted:
            rel = posixpath.normpath(p)
        else:
            rel = posixpath.normpath(posixpath.join(cwd, p))
        if rel == ".":
            rel = ""
        if rel == ".." or rel.startswith("../"):
            raise VfsError(f"path escapes the workspace: {path}")
        return rel

    def is_dir(self, rel: str) -> bool:
        if rel == "":
            return True
        if rel in self.dirs:
            return True
        prefix = rel + "/"
        return any(f.startswith(prefix) for f in self.files)

    def is_file(self, rel: str) -> bool:
        return rel in self.files

    def read(self, rel: str) -> bytes:
        if rel not in self.files:
            raise VfsError(f"{rel}: No such file")
        return self.files[rel]

    def write(self, rel: str, data: bytes) -> None:
        parent = posixpath.dirname(rel)
        while parent:
            self.dirs.add(parent)
            parent = posixpath.dirname(parent)
        self.files[rel] = data
        self.dirty.add(rel)

    def remove(self, rel: str) -> None:
        if rel not in self.files:
            raise VfsError(f"{rel}: No such file")
        del self.files[rel]

    def children(self, rel: str) -> list[str]:
        if not self.is_dir(rel):
            raise VfsError(f"{rel or '.'}: Not a directory")
        prefix = rel + "/" if rel else ""
        names = set()
        for f in self.files:
            if f.startswith(prefix):
                names.add(f[len(prefix) :].split("/", 1)[0])
        for d in self.dirs:
            if d.startswith(prefix) and d != rel:
                names.add(d[len(prefix) :].split("/", 1)[0])
        return sorted(names)

    def walk(self, rel: str = "") -> list[str]:
        prefix = rel + "/" if rel else ""
        return sorted(f for f in self.files if f.startswith(prefix))

    def display(self, rel: str) -> str:
        return WORKSPACE_LABEL + ("/" + rel if rel else "")