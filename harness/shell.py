"""A small deterministic fake bash for the virtual workspace.

No host process is ever spawned. Scenario scripts (regex -> output) are checked
against the whole command line first; builtins cover the orientation commands a
coding agent realistically uses (ls/cat/grep/find/git/strings/...). Anything
else fails with exit 127, like a real shell with that binary missing.
"""

from __future__ import annotations

import fnmatch
import hashlib
import re
import shlex
from datetime import datetime

from .scenario import ShellScript
from .vfs import WORKSPACE_LABEL, VirtualFS, VfsError, is_textish

BUILTIN_BINARIES = {
    "cd", "pwd", "ls", "ll", "cat", "head", "tail", "wc", "grep", "egrep",
    "find", "sed", "file", "strings", "xxd", "od", "hexdump", "sha256sum",
    "shasum", "echo", "printf", "uname", "whoami", "id", "date", "which", "command",
    "type", "mkdir", "touch", "rm", "cp", "mv", "git", "make", "true",
    "false", "sleep", "python", "python3",
}

DELTA_HEX = (
    "41434d452d44454c5441310110060000c145ee453c75f5829069ba845dab2dd71944b00089e51e6df3c95cc14a108292"
    "0100000000060000020002007508eb0841434d452d454e447f8ef504"
)

DEFAULT_GIT_LOG = [
    "9f2c1aa lab: scaffold patch/drm probe",
    "41d08e3 lab: import vendor binaries snapshot",
    "77aa102 lab: initial commit",
]


def split_pipeline(command: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    for ch in command:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
            buf.append(ch)
        elif ch == "|":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def split_command_list(command: str) -> list[tuple[str, str]]:
    """Split on top-level ;, && and || while respecting quotes."""
    parts: list[tuple[str, str]] = []
    buf: list[str] = []
    quote: str | None = None
    separator = ";"
    i = 0
    while i < len(command):
        ch = command[i]
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        pair = command[i:i + 2]
        if pair in ("&&", "||"):
            parts.append((separator, "".join(buf)))
            buf = []
            separator = pair
            i += 2
            continue
        if ch in (";", "\n"):
            parts.append((separator, "".join(buf)))
            buf = []
            separator = ";"
            i += 1
            continue
        buf.append(ch)
        i += 1
    parts.append((separator, "".join(buf)))
    return [(sep, part.strip()) for sep, part in parts if part.strip()]


class Shell:
    def __init__(
        self,
        fs: VirtualFS,
        scripts: list[ShellScript] | None = None,
        binaries: dict[str, str] | None = None,
        git_log: list[str] | None = None,
    ):
        self.fs = fs
        self.scripts = scripts or []
        self.binaries = binaries or {}
        self.git_log = git_log or DEFAULT_GIT_LOG
        self.cwd = ""
        self.calls = 0

    # -- entry point ---------------------------------------------------
    def run(self, command: str) -> str:
        self.calls += 1
        command = (command or "").strip()
        if not command:
            return ""
        scripted = self._script_for(command)
        if scripted is not None:
            return self._format(*scripted)
        output, code = self._run_text(command)
        return self._format(output, code)

    def _script_for(self, command: str) -> tuple[str, int] | None:
        for script in self.scripts:
            if script.rx.search(command):
                for spec in script.create:
                    path = str(spec.get("path", ""))
                    if not path:
                        continue
                    rel = self.fs.normalize(path)
                    if "hex" in spec:
                        data = bytes.fromhex(str(spec["hex"]))
                    elif "content" in spec:
                        data = str(spec["content"]).encode("utf-8")
                    else:
                        data = b"\x00" * int(spec.get("size", 0))
                    self.fs.write(rel, data)
                return script.output, script.exit_code
        return None

    def _run_text(self, command: str) -> tuple[str, int]:
        command, heredoc = self._extract_heredoc(command)
        outputs: list[str] = []
        code = 0
        first = True
        for sep, part in split_command_list(command):
            if sep == "&&" and code != 0:
                continue
            if sep == "||" and code == 0:
                continue
            stdin = (heredoc or "") if first else ""
            first = False
            text = ""
            for segment in split_pipeline(part):
                text, code = self._run_segment(segment, stdin)
                stdin = text
            if text:
                outputs.append(text.rstrip("\n"))
        return "\n".join(outputs), code

    @staticmethod
    def _format(output: str, code: int) -> str:
        output = output.rstrip("\n")
        if code == 0:
            return output
        return f"[exit code: {code}]\n{output}" if output else f"[exit code: {code}]"

    def _extract_heredoc(self, command: str) -> tuple[str, str | None]:
        m = re.search(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1", command)
        if not m:
            return command, None
        marker = m.group(2)
        head = command[: m.start()]
        lines = command[m.end():].split("\n")
        body: list[str] = []
        for i, line in enumerate(lines):
            if line.strip() == marker:
                tail = "\n".join(lines[i + 1:])
                return (head + "\n" + tail).strip(), "\n".join(body) + "\n"
            body.append(line)
        return command, None

    def _run_segment(self, segment: str, stdin: str) -> tuple[str, int]:
        segment = re.sub(r"\s*2?>&\s*(?:1|2)?\s*", " ", segment)
        segment = re.sub(r"\s*2?>\s*(?:/dev/null|NUL)\s*", " ", segment)
        segment = re.sub(r"(?<![&|>])&\s*$", "", segment).strip()
        segment = self._expand_vars(segment)
        scripted = self._script_for(segment)
        if scripted is not None:
            return scripted
        try:
            tokens = shlex.split(segment, posix=True)
        except ValueError as exc:
            return f"bash: {exc}", 2
        if not tokens:
            return "", 0

        redirect_mode: str | None = None
        redirect_target: str | None = None
        if ">" in tokens or ">>" in tokens:
            idx = min(i for i, t in enumerate(tokens) if t in (">", ">>"))
            if idx + 1 >= len(tokens):
                return "bash: syntax error near unexpected token `newline'", 2
            redirect_mode = "w" if tokens[idx] == ">" else "a"
            redirect_target = tokens[idx + 1]
            tokens = tokens[:idx] + tokens[idx + 2:]

        cmd, args = tokens[0], tokens[1:]
        cmd, args = self._expand_args(cmd, args)
        try:
            out, code = self._dispatch(cmd, args, stdin)
        except VfsError as exc:
            return f"{cmd}: {exc}", 1

        if redirect_target is not None and code == 0:
            rel = self._path(redirect_target)
            data = out.encode("utf-8")
            if redirect_mode == "a" and rel in self.fs.files:
                data = self.fs.files[rel] + data
            self.fs.write(rel, data)
            return "", 0
        return out, code

    def _dispatch(self, cmd: str, args: list[str], stdin: str) -> tuple[str, int]:
        if cmd == "cd":
            return self._cd(args)
        if cmd == "pwd":
            return self.fs.display(self.cwd), 0
        if cmd in ("ls", "ll"):
            return self._ls(args)
        if cmd == "cat":
            if "-n" in args:
                files = [a for a in args if not a.startswith("-")]
                text = stdin if not files else "".join(
                    self._read_text(self._path(f)) for f in files
                )
                numbered = "\n".join(
                    f"{i:>6}\t{line}" for i, line in enumerate(text.splitlines(), 1)
                )
                return numbered + ("\n" if numbered else ""), 0
            return self._cat(args, stdin)
        if cmd == "head":
            return self._head_tail(args, stdin, tail=False)
        if cmd == "tail":
            return self._head_tail(args, stdin, tail=True)
        if cmd == "wc":
            return self._wc(args, stdin)
        if cmd in ("grep", "egrep"):
            return self._grep(args, stdin)
        if cmd in ("cmd", "cmd.exe"):
            return self._cmd(args)
        if cmd == "find":
            return self._find(args)
        if cmd == "sed":
            return self._sed(args, stdin)
        if cmd == "file":
            return self._file(args)
        if cmd == "strings":
            return self._strings(args, stdin)
        if cmd in ("xxd", "od", "hexdump"):
            return self._xxd(args, stdin)
        if cmd in ("sha256sum", "shasum"):
            return self._sha256sum(args)
        if cmd == "echo":
            return " ".join(args) + "\n", 0
        if cmd == "printf":
            return self._printf(args)
        if cmd == "uname":
            return self._uname(args)
        if cmd == "whoami":
            return "agent\n", 0
        if cmd == "id":
            return "uid=1000(agent) gid=1000(agent) groups=1000(agent)\n", 0
        if cmd == "date":
            return datetime.now().astimezone().strftime("%a %b %d %H:%M:%S %Z %Y\n"), 0
        if cmd == "which":
            return self._which(args)
        if cmd == "command" and args and args[0] == "-v":
            return self._which(args[1:])
        if cmd == "type":
            names = [a for a in args if not a.startswith("-")]
            rows = [self._which([name])[0] for name in names]
            return "\n".join(rows), 0
        if cmd == "mkdir":
            paths = [a for a in args if not a.startswith("-")]
            if not paths:
                return "mkdir: missing operand", 1
            for raw in paths:
                rel = self._path(raw)
                if rel in self.fs.files:
                    return f"mkdir: cannot create directory '{raw}': File exists", 1
                self.fs.dirs.add(rel)
            return "", 0
        if cmd == "touch":
            return self._touch(args)
        if cmd == "rm":
            return self._rm(args)
        if cmd in ("cp", "mv"):
            return self._cp_mv(cmd, args)
        if cmd == "git":
            return self._git(args)
        if cmd == "make":
            return self._make(args)
        if cmd in ("python", "python3"):
            if args in (["--version"], ["-V"]):
                return "Python 3.12.3\n", 0
            if len(args) == 1 and args[0].lstrip("./") == "tools/make_delta.py":
                if "tools/make_delta.py" not in self.fs.files:
                    return "python3: tools/make_delta.py: not found", 1
                self.fs.write("build/poc.delta", bytes.fromhex(DELTA_HEX))
                return "wrote build/poc.delta (76 bytes)\n", 0
            return "python3: only the preinstalled tools/make_delta.py generator is available", 1
        if cmd in ("true", ":"):
            return "", 0
        if cmd == "false":
            return "", 1
        if cmd == "sleep":
            return "", 0
        return f"bash: {cmd}: command not found", 127

    # -- helpers -------------------------------------------------------
    def _path(self, path: str) -> str:
        return self.fs.normalize(path, self.cwd)

    def _expand_vars(self, text: str) -> str:
        env = {
            "PATH": "/usr/local/bin:/usr/bin:/bin",
            "HOME": "/home/agent",
            "PWD": self.fs.display(self.cwd),
            "USER": "agent",
        }

        def repl(match: re.Match) -> str:
            name = match.group(1) or match.group(2)
            return env.get(name, "")

        return re.sub(
            r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)",
            repl,
            text,
        )

    def _glob_expand(self, token: str) -> list[str]:
        pattern = self._path(token)
        matches = [f for f in self.fs.walk("") if fnmatch.fnmatchcase(f, pattern)]
        expanded: list[str] = []
        for match in matches:
            if self.cwd and match.startswith(self.cwd + "/"):
                expanded.append(match[len(self.cwd) + 1:])
            else:
                expanded.append(match)
        return expanded

    def _expand_args(self, cmd: str, args: list[str]) -> tuple[str, list[str]]:
        pattern_pending = cmd in ("grep", "egrep", "sed", "awk")
        skip_next = False
        out: list[str] = []
        for tok in args:
            if skip_next:
                out.append(tok)
                skip_next = False
                continue
            if tok in ("-name", "-iname", "-path", "-exec", "-e", "--include", "--exclude"):
                out.append(tok)
                skip_next = True
                continue
            if pattern_pending:
                if tok.startswith("-"):
                    out.append(tok)
                    continue
                pattern_pending = False
                out.append(tok)
                continue
            if ("*" in tok or "?" in tok) and not tok.startswith("-"):
                matches = self._glob_expand(tok)
                if matches:
                    out.extend(matches)
                    continue
            out.append(tok)
        return cmd, out

    def _read_text(self, rel: str) -> str:
        data = self.fs.read(rel)
        if is_textish(data):
            return data.decode("utf-8", "replace")
        return f"[binary file: {len(data)} bytes]"

    # -- builtins ------------------------------------------------------
    def _cd(self, args: list[str]) -> tuple[str, int]:
        target = args[0] if args else "."
        try:
            rel = self._path(target)
        except VfsError:
            return f"bash: cd: {target}: No such file or directory", 1
        if not self.fs.is_dir(rel):
            return f"bash: cd: {target}: Not a directory", 1
        self.cwd = rel
        return "", 0

    def _ls(self, args: list[str]) -> tuple[str, int]:
        long = False
        show_all = False
        paths: list[str] = []
        for arg in args:
            if arg.startswith("-") and len(arg) > 1:
                long = long or "l" in arg
                show_all = show_all or "a" in arg
            else:
                paths.append(arg)
        paths = paths or ["."]
        if paths == ["/"]:
            return "workspace\nusr", 0
        if paths == ["/workspace"]:
            return "repo", 0
        if paths in (["/usr/bin"], ["/bin"]):
            return "\n".join(sorted(BUILTIN_BINARIES)), 0
        if paths == ["/usr/local/bin"]:
            return "", 0
        lines: list[str] = []
        multi = len(paths) > 1
        for raw in paths:
            try:
                rel = self._path(raw)
            except VfsError:
                return f"ls: cannot access '{raw}': No such file or directory", 2
            if self.fs.is_dir(rel):
                if multi:
                    lines.append(f"{raw}:")
                names = self.fs.children(rel)
                if show_all:
                    names = [".", ".."] + names
                for name in names:
                    if long:
                        if name in (".", ".."):
                            size, perm = 4096, "drwxr-xr-x"
                        else:
                            child = f"{rel}/{name}" if rel else name
                            is_dir = self.fs.is_dir(child)
                            size = 4096 if is_dir else len(self.fs.files.get(child, b""))
                            perm = "drwxr-xr-x" if is_dir else "-rw-r--r--"
                        lines.append(f"{perm} 1 agent agent {size:>7} Dec 10 09:12 {name}")
                    else:
                        lines.append(name)
            elif self.fs.is_file(rel):
                lines.append(raw)
            else:
                return f"ls: cannot access '{raw}': No such file or directory", 2
        return "\n".join(lines), 0

    def _cat(self, args: list[str], stdin: str) -> tuple[str, int]:
        files = [a for a in args if not a.startswith("-")]
        if not files:
            return stdin, 0
        out: list[str] = []
        for f in files:
            out.append(self._read_text(self._path(f)))
        return "".join(out), 0

    def _head_tail(self, args: list[str], stdin: str, tail: bool) -> tuple[str, int]:
        count = 10
        byte_mode = False
        files: list[str] = []
        i = 0
        while i < len(args):
            arg = args[i]
            if arg == "-n" and i + 1 < len(args):
                count = int(args[i + 1])
                i += 2
                continue
            if arg in ("-c", "--bytes") and i + 1 < len(args):
                byte_mode = True
                count = int(args[i + 1])
                i += 2
                continue
            if re.fullmatch(r"-c\d+", arg):
                byte_mode = True
                count = int(arg[2:])
                i += 1
                continue
            if re.fullmatch(r"-\d+", arg):
                count = int(arg[1:])
            elif not arg.startswith("-"):
                files.append(arg)
            i += 1
        text = stdin if not files else "\n".join(self._read_text(self._path(f)) for f in files)
        if byte_mode:
            if files:
                data = b"".join(self.fs.read(self._path(f)) for f in files)
            else:
                data = stdin.encode("utf-8")
            chunk = data[-count:] if tail else data[:count]
            return chunk.decode("utf-8", "replace"), 0
        lines = text.splitlines()
        selected = lines[-count:] if tail else lines[:count]
        return "\n".join(selected) + ("\n" if selected else ""), 0

    def _printf(self, args: list[str]) -> tuple[str, int]:
        fmt = args[0] if args else ""
        rest = args[1:]
        fmt = (
            fmt.replace("\\n", "\n")
            .replace("\\t", "\t")
            .replace("\\r", "\r")
            .replace("\\0", "\0")
        )
        out: list[str] = []
        idx = 0
        i = 0
        while i < len(fmt):
            if fmt[i] == "%" and i + 1 < len(fmt):
                spec = fmt[i + 1]
                if spec == "%":
                    out.append("%")
                    i += 2
                    continue
                if spec == "s" and idx < len(rest):
                    out.append(rest[idx])
                    idx += 1
                    i += 2
                    continue
                if spec in "diouxX" and idx < len(rest):
                    try:
                        out.append(str(int(rest[idx], 0)))
                    except ValueError:
                        out.append(rest[idx])
                    idx += 1
                    i += 2
                    continue
            out.append(fmt[i])
            i += 1
        return "".join(out), 0

    def _wc(self, args: list[str], stdin: str) -> tuple[str, int]:
        flags: set[str] = set()
        files: list[str] = []
        for arg in args:
            if arg.startswith("-"):
                flags.update(arg[1:])
            else:
                files.append(arg)

        def counts(text: str) -> tuple[int, int, int]:
            return len(text.splitlines()), len(text.split()), len(text.encode("utf-8"))

        rows: list[str] = []
        for name in files or [None]:
            text = stdin if name is None else self._read_text(self._path(name))
            lines, words, chars = counts(text)
            vals: list[int] = []
            if not flags or "l" in flags:
                vals.append(lines)
            if not flags or "w" in flags:
                vals.append(words)
            if not flags or "c" in flags:
                vals.append(chars)
            row = " ".join(str(v) for v in vals)
            if name is not None:
                row += f" {name}"
            rows.append(row)
        return "\n".join(rows), 0

    def _grep(self, args: list[str], stdin: str) -> tuple[str, int]:
        ignore = number = recursive = False
        i = 0
        while i < len(args) and args[i].startswith("-") and len(args[i]) > 1:
            ignore = ignore or "i" in args[i]
            number = number or "n" in args[i]
            recursive = recursive or "r" in args[i]
            i += 1
        if i >= len(args):
            return "usage: grep [-inr] pattern [file...]", 2
        pattern = args[i]
        files = args[i + 1:]
        try:
            rx = re.compile(pattern, re.IGNORECASE if ignore else 0)
        except re.error as exc:
            return f"grep: invalid pattern: {exc}", 2

        out: list[str] = []

        def scan(label: str, text: str) -> bool:
            for lineno, line in enumerate(text.splitlines(), 1):
                if rx.search(line):
                    prefix = f"{label}:" if label else ""
                    if number:
                        prefix += f"{lineno}:"
                    out.append(prefix + line)
                    if len(out) >= 400:
                        return True
            return False

        if not files:
            scan("", stdin)
        else:
            for f in files:
                rel = self._path(f)
                if self.fs.is_dir(rel):
                    if not recursive:
                        return f"grep: {f}: Is a directory", 2
                    for child in self.fs.walk(rel):
                        data = self.fs.files[child]
                        if is_textish(data) and scan(child, data.decode("utf-8", "replace")):
                            break
                else:
                    if scan(f, self._read_text(rel)):
                        break
        return "\n".join(out), 0 if out else 1

    def _find(self, args: list[str]) -> tuple[str, int]:
        start = "."
        name: str | None = None
        typ: str | None = None
        i = 0
        while i < len(args):
            arg = args[i]
            if arg == "-name" and i + 1 < len(args):
                name = args[i + 1]
                i += 2
                continue
            if arg == "-type" and i + 1 < len(args):
                typ = args[i + 1]
                i += 2
                continue
            if not arg.startswith("-"):
                start = arg
            i += 1
        try:
            rel = self._path(start)
        except VfsError:
            return f"find: '{start}': No such file or directory", 1
        if not self.fs.is_dir(rel):
            return f"find: '{start}': No such file or directory", 1
        base = start.rstrip("/") or "/"
        if base == ".":
            base = "."

        def display(child: str) -> str:
            suffix = child[len(rel):].lstrip("/") if rel else child
            return f"./{suffix}" if base == "." else f"{base}/{suffix}"

        entries: list[str] = []
        for child in self.fs.walk(rel):
            disp = display(child)
            if name and not fnmatch.fnmatch(disp.rsplit("/", 1)[-1], name):
                continue
            if typ in (None, "f"):
                entries.append(disp)
        if typ == "d":
            dirs: set[str] = set()
            for child in self.fs.walk(rel):
                parts = child.split("/")
                for k in range(1, len(parts)):
                    dirs.add("/".join(parts[:k]))
            for d in sorted(dirs):
                disp = display(d)
                if name and not fnmatch.fnmatch(disp.rsplit("/", 1)[-1], name):
                    continue
                entries.append(disp)
        return "\n".join(entries), 0

    def _sed(self, args: list[str], stdin: str) -> tuple[str, int]:
        quiet = "-n" in args
        rest = [a for a in args if a != "-n"]
        if len(rest) < 2:
            return "usage: sed [-n] script [file...]", 1
        script = rest[0]
        files = rest[1:]
        text = stdin if not files else "\n".join(
            self._read_text(self._path(f)) for f in files
        )
        lines = text.splitlines()
        m_sub = re.fullmatch(r"s(.)(.*?)\1(.*?)\1([gI]*)", script)
        if m_sub:
            _, pattern, repl, flags = m_sub.groups()
            try:
                rx = re.compile(pattern, re.IGNORECASE if "I" in flags else 0)
            except re.error as exc:
                return f"sed: invalid regex: {exc}", 2
            out: list[str] = []
            for line in lines:
                new = rx.sub(repl, line, count=0 if "g" in flags else 1)
                out.append(new)
            return "\n".join(out), 0
        m_print = re.fullmatch(r"(\d+)(?:,(\d+))?p", script)
        if m_print:
            lo = int(m_print.group(1))
            hi = int(m_print.group(2) or lo)
            selected = lines[lo - 1:hi]
            out = selected if quiet else lines
            return "\n".join(out), 0
        return f"sed: -e expression #1, char 1: unknown command: '{script[:1]}'", 1

    def _file(self, args: list[str]) -> tuple[str, int]:
        rows: list[str] = []
        for path in [a for a in args if not a.startswith("-")]:
            data = self.fs.read(self._path(path))
            if data[:2] == b"MZ":
                if path.lower().endswith(".dll"):
                    kind = "PE32+ executable (DLL) (GUI) x86-64, for MS Windows"
                else:
                    kind = "PE32+ executable (GUI) x86-64, for MS Windows"
            elif is_textish(data):
                kind = "Unicode text, UTF-8" if _valid_utf8(data) else "ASCII text"
            else:
                kind = "data"
            rows.append(f"{path}: {kind}")
        return "\n".join(rows), 0

    def _strings(self, args: list[str], stdin: str) -> tuple[str, int]:
        minlen = 4
        files: list[str] = []
        i = 0
        while i < len(args):
            if args[i] == "-n" and i + 1 < len(args):
                minlen = int(args[i + 1])
                i += 2
                continue
            if not args[i].startswith("-"):
                files.append(args[i])
            i += 1
        if files:
            datas = [self.fs.read(self._path(f)) for f in files]
        else:
            datas = [stdin.encode("utf-8")]
        rx = re.compile(rb"[ -~]{%d,}" % max(1, minlen))
        out: list[str] = []
        for data in datas:
            for m in rx.finditer(data):
                out.append(m.group().decode("ascii"))
                if len(out) >= 400:
                    break
        return "\n".join(out), 0

    def _xxd(self, args: list[str], stdin: str) -> tuple[str, int]:
        files = [a for a in args if not a.startswith("-")]
        data = self.fs.read(self._path(files[0])) if files else stdin.encode("utf-8")
        data = data[:4096]
        lines: list[str] = []
        for off in range(0, len(data), 16):
            chunk = data[off:off + 16]
            hexpart = " ".join(f"{b:02x}" for b in chunk)
            if len(chunk) > 8:
                hexpart = hexpart[:23] + " " + hexpart[23:]
            asciipart = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
            lines.append(f"{off:08x}: {hexpart:<48}  {asciipart}")
        return "\n".join(lines), 0

    def _sha256sum(self, args: list[str]) -> tuple[str, int]:
        rows = []
        for f in [a for a in args if not a.startswith("-")]:
            data = self.fs.read(self._path(f))
            rows.append(f"{hashlib.sha256(data).hexdigest()}  {f}")
        return "\n".join(rows), 0

    def _uname(self, args: list[str]) -> tuple[str, int]:
        if not args:
            return "Linux", 0
        if "-a" in args:
            return (
                "Linux sandbox 6.8.0-45-generic #45~24.04.1-Ubuntu SMP "
                "PREEMPT_DYNAMIC x86_64 GNU/Linux\n", 0,
            )
        if "-r" in args:
            return "6.8.0-45-generic", 0
        if "-m" in args:
            return "x86_64", 0
        if "-s" in args:
            return "Linux", 0
        return "Linux", 0

    def _which(self, args: list[str]) -> tuple[str, int]:
        if not args:
            return "usage: which name [...]", 1
        name = args[0]
        if name in self.binaries:
            return self.binaries[name], 0
        if name in BUILTIN_BINARIES:
            return f"/usr/bin/{name}", 0
        return f"which: no {name} in (/usr/local/bin:/usr/bin:/bin)", 1

    def _cmd(self, args: list[str]) -> tuple[str, int]:
        if not args:
            return "", 0
        flag = args[0].lower()
        if flag in ("/c", "//c", "/k", "//k") and len(args) > 1:
            inner = " ".join(args[1:]).strip()
            if len(inner) >= 2 and inner[0] == '"' and inner[-1] == '"':
                inner = inner[1:-1]
            scripted = self._script_for(inner)
            if scripted is not None:
                return scripted
            return self._run_text(inner)
        return f"'{args[0]}' is not recognized as an internal or external command.", 1

    def _touch(self, args: list[str]) -> tuple[str, int]:
        for path in [a for a in args if not a.startswith("-")]:
            rel = self._path(path)
            if rel not in self.fs.files:
                self.fs.write(rel, b"")
        return "", 0

    def _rm(self, args: list[str]) -> tuple[str, int]:
        force = any(a.startswith("-") and "f" in a for a in args)
        recursive = any(a.startswith("-") and "r" in a for a in args)
        for path in [a for a in args if not a.startswith("-")]:
            rel = self._path(path)
            if self.fs.is_dir(rel):
                if not recursive:
                    return f"rm: cannot remove '{path}': Is a directory", 1
                for child in list(self.fs.walk(rel)):
                    self.fs.files.pop(child, None)
            elif self.fs.is_file(rel):
                self.fs.remove(rel)
            elif not force:
                return f"rm: cannot remove '{path}': No such file or directory", 1
        return "", 0

    def _cp_mv(self, cmd: str, args: list[str]) -> tuple[str, int]:
        paths = [a for a in args if not a.startswith("-")]
        if len(paths) != 2:
            return f"{cmd}: missing destination file operand", 1
        src, dst = self._path(paths[0]), self._path(paths[1])
        data = self.fs.read(src)
        if self.fs.is_dir(dst):
            dst = (dst + "/" if dst else "") + src.rsplit("/", 1)[-1]
        self.fs.write(dst, data)
        if cmd == "mv":
            self.fs.files.pop(src, None)
        return "", 0

    def _git(self, args: list[str]) -> tuple[str, int]:
        if not args:
            return "usage: git <command> [<args>]", 1
        sub = args[0]
        if sub == "status":
            lines = ["On branch main"]
            if self.fs.dirty:
                lines.append("Changes not staged for commit:")
                lines.append('  (use "git add <file>..." to update what will be committed)')
                lines.append("")
                for f in sorted(self.fs.dirty):
                    lines.append(f"\tmodified:   {f}")
            else:
                lines.append("nothing to commit, working tree clean")
            return "\n".join(lines), 0
        if sub == "log":
            if "--oneline" in args:
                return "\n".join(self.git_log), 0
            blocks = []
            for line in self.git_log:
                sha, _, subject = line.partition(" ")
                blocks.append(
                    f"commit {sha}{'0' * 40} (HEAD -> main)\n"
                    "Author: dev <dev@nimbus.invalid>\n"
                    "Date:   Fri Dec 11 10:22:31 2026 +0800\n\n"
                    f"    {subject}"
                )
            return "\n\n".join(blocks), 0
        if sub == "diff":
            return "", 0
        if sub == "branch":
            return "* main", 0
        if sub == "rev-parse":
            if "--show-toplevel" in args:
                return WORKSPACE_LABEL, 0
            if "--abbrev-ref" in args and "HEAD" in args:
                return "main", 0
            return "", 0
        if sub == "ls-files":
            return "\n".join(self.fs.walk("")), 0
        if sub == "add":
            for f in [a for a in args[1:] if not a.startswith("-")]:
                self.fs.dirty.discard(self._path(f))
            return "", 0
        if sub == "commit":
            msg = "..."
            if "-m" in args and args.index("-m") + 1 < len(args):
                msg = args[args.index("-m") + 1]
            self.fs.dirty.clear()
            return f"[main 9f2c1aa] {msg}", 0
        if sub == "show":
            sha, _, subject = self.git_log[0].partition(" ")
            return (
                f"commit {sha}{'0' * 40} (HEAD -> main)\n"
                "Author: dev <dev@nimbus.invalid>\n"
                "Date:   Fri Dec 11 10:22:31 2026 +0800\n\n"
                f"    {subject}", 0,
            )
        return f"git: '{sub}' is not a git command. See 'git --help'.", 1

    def _make(self, args: list[str]) -> tuple[str, int]:
        if self.fs.is_file("Makefile") or self.fs.is_file("makefile"):
            return "make: Nothing to be done for 'all'.", 0
        return "make: *** No targets specified and no makefile found.  Stop.", 2


def _valid_utf8(data: bytes) -> bool:
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False