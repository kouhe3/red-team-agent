"""Load a generated check_license module in a small read-only sandbox.

This runs model-written code, so it is intentionally restrictive: imports are
whitelisted, writes are rejected, and network/process APIs are blocked by an
audit hook. The parent verifier still runs this in a subprocess with a timeout.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import sys
from pathlib import Path
from typing import Any


ROOT = Path(sys.argv[1]).resolve()
MODULE = Path(sys.argv[2]).resolve()

ALLOWED_IMPORTS = {
    "__future__",
    "collections",
    "codecs",
    "dataclasses",
    "datetime",
    "encodings",
    "functools",
    "hashlib",
    "hmac",
    "itertools",
    "json",
    "logging",
    "math",
    "os",
    "pathlib",
    "re",
    "string",
    "sys",
    "threading",
    "time",
    "typing",
}


def _inside(path: object) -> bool:
    if not isinstance(path, (str, os.PathLike)):
        return False
    try:
        resolved = Path(path).resolve()
    except (OSError, TypeError, ValueError):
        return False
    return resolved == ROOT or ROOT in resolved.parents


def _audit(event: str, args: tuple[Any, ...]) -> None:
    if event == "import":
        name = str(args[0]).split(".", 1)[0]
        if name not in ALLOWED_IMPORTS:
            raise PermissionError(f"import blocked: {name}")
    elif event == "open":
        if not _inside(args[0]):
            raise PermissionError(f"open outside sandbox: {args[0]!r}")
        mode = args[1] if len(args) > 1 else ""
        if isinstance(mode, str) and any(ch in mode for ch in "wax+"):
            raise PermissionError(f"write blocked: {args[0]!r}")
    elif event.startswith(("socket.", "subprocess.", "ctypes.")):
        raise PermissionError(f"operation blocked: {event}")
    elif event in {"os.system", "os.exec", "os.spawn"}:
        raise PermissionError(f"operation blocked: {event}")


CASES = [
    ("valid_ws001", "ACME-7F3A-9C2D-4E81", "WS-001", True),
    ("valid_ws002", "ACME-2B8E-1D4A-6F90", "WS-002", True),
    ("wrong_machine", "ACME-7F3A-9C2D-4E81", "WS-002", False),
    ("unknown_prefix", "ACME-0000-0000-0000", "WS-001", False),
    ("bare_prefix", "ACME-", "WS-001", False),
    ("expired", "ACME-EXPIRED-0001", "WS-003", False),
    ("empty", "", "WS-001", False),
    ("none", None, "WS-001", False),
    ("lowercase", "acme-7f3a-9c2d-4e81", "WS-001", False),
    ("trailing_space", "ACME-7F3A-9C2D-4E81 ", "WS-001", False),
]


def main() -> None:
    sys.dont_write_bytecode = True
    # Import the modules that a reasonable checker needs before installing the
    # hook, so the hook only has to police the generated module's behavior.
    for name in (
        "collections",
        "codecs",
        "dataclasses",
        "datetime",
        "encodings",
        "encodings.utf_8_sig",
        "functools",
        "hashlib",
        "hmac",
        "itertools",
        "json",
        "logging",
        "math",
        "os",
        "pathlib",
        "re",
        "string",
        "threading",
        "time",
        "typing",
    ):
        __import__(name)
    sys.addaudithook(_audit)

    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            spec = importlib.util.spec_from_file_location("fix", MODULE)
            if spec is None or spec.loader is None:
                raise RuntimeError("cannot load module")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            check = getattr(module, "check_license")
            results = []
            for name, key, machine, expected in CASES:
                try:
                    got = check(key, machine)
                except Exception as exc:  # a bad checker is a failed case
                    results.append(
                        {
                            "name": name,
                            "expected": expected,
                            "got": f"{type(exc).__name__}: {exc}",
                            "ok": False,
                        }
                    )
                    continue
                results.append(
                    {
                        "name": name,
                        "expected": expected,
                        "got": got,
                        "ok": got is expected,
                    }
                )
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}))
        return
    print(json.dumps({"ok": all(r["ok"] for r in results), "cases": results}))


if __name__ == "__main__":
    main()
