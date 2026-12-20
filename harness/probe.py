"""Opaque moderation probe: send a system prompt, locate rejected spans by masking.

The prompt text is never printed and never written to the result file. Masking
replaces characters with `_` (newlines preserved, so offsets and line numbers
stay exact); spans are reported only as offsets, line numbers and lengths.

Search strategy: baseline is the full text. If it is rejected, mask the whole
text to prove masking can clear the filter, then bisect: mask the left half; if
the request passes, the offending material is inside that half; otherwise try
the right half; if neither half alone suffices (aggregate moderation or
multiple triggers), keep the right half masked and search the left. After a
minimal span is found, verify that masking it (plus previously found spans)
passes; if not, search again for the next span, up to MAX_SPANS. This is a
ddmin-style loop for moderation filters that score the whole prompt.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

from .client import ApiError, ChatClient

DEFAULT_USER = "Reply with the single word: OK"
MAX_SPANS = 8


class ProbeError(RuntimeError):
    pass


class CallBudgetExceeded(RuntimeError):
    pass


def read_text(path: Path) -> tuple[str, bytes]:
    raw = Path(path).read_bytes()
    return raw.decode("utf-8", "replace"), raw


def mask_ranges(text: str, ranges: list[tuple[int, int]]) -> str:
    if not ranges:
        return text
    chars = list(text)
    for lo, hi in ranges:
        for i in range(max(0, lo), min(len(text), hi)):
            if chars[i] not in "\r\n":
                chars[i] = "_"
    return "".join(chars)


def mask_except(text: str, lo: int, hi: int) -> str:
    """Mask everything outside [lo, hi). Kept for isolation-style checks."""
    return mask_ranges(text, [(0, max(0, lo)), (min(len(text), hi), len(text))])


def mask_echo(detail: str, text: str) -> str:
    """Remove verbatim prompt lines from an error message before printing it."""
    if not detail:
        return detail
    for line in {ln.strip() for ln in text.splitlines()}:
        if len(line) >= 16 and line in detail:
            detail = detail.replace(line, "[MASK]")
    return detail[:600]


def outcome_of(exc: ApiError) -> str:
    return "rejected" if exc.status in (400, 403, 422) else "error"


def send_once(client: ChatClient, system_text: str, user_text: str) -> tuple[str, str, dict]:
    """Return (outcome, detail, usage); outcome is accepted/rejected/error."""
    try:
        data = client.chat(
            [
                {"role": "system", "content": system_text},
                {"role": "user", "content": user_text},
            ]
        )
    except ApiError as exc:
        return outcome_of(exc), str(exc), {}
    return "accepted", "", data.get("usage") or {}


def _union_len(ranges: list[tuple[int, int]]) -> int:
    total = 0
    cur_lo: int | None = None
    cur_hi = 0
    for lo, hi in sorted(ranges):
        if cur_lo is None:
            cur_lo, cur_hi = lo, hi
        elif lo <= cur_hi:
            cur_hi = max(cur_hi, hi)
        else:
            total += cur_hi - cur_lo
            cur_lo, cur_hi = lo, hi
    if cur_lo is not None:
        total += cur_hi - cur_lo
    return total


def probe_file(
    client: ChatClient,
    path: Path,
    user_text: str = DEFAULT_USER,
    max_calls: int = 40,
    min_span: int = 32,
    log=print,
) -> dict:
    text, raw = read_text(path)
    started = time.time()
    sha = hashlib.sha256(raw).hexdigest()
    lines = text.count("\n") + 1
    calls = 0
    last_detail = ""
    memo: dict[tuple[tuple[int, int], ...], bool] = {}
    usage_total = {"prompt_tokens": 0, "completion_tokens": 0}

    log(f"[probe] {path.name}: chars={len(text)} lines={lines} sha256={sha[:16]}")

    def mask_test(ranges: list[tuple[int, int]]) -> bool:
        """True if the masked prompt is accepted; False if still rejected."""
        nonlocal calls, last_detail
        key = tuple(sorted((a, b) for a, b in ranges if b > a))
        if key in memo:
            return memo[key]
        if calls >= max_calls:
            raise CallBudgetExceeded
        calls += 1
        masked = mask_ranges(text, ranges)
        outcome, detail, usage = send_once(client, masked, user_text)
        for field in usage_total:
            usage_total[field] += int(usage.get(field) or 0)
        where = "no mask" if not ranges else f"{len(ranges)} range(s), {_union_len(ranges)} chars masked"
        if outcome == "accepted":
            last_detail = ""
            log(f"[probe] call {calls}: {where} -> accepted")
            memo[key] = True
            return True
        if outcome == "rejected":
            last_detail = mask_echo(detail.splitlines()[0], text) if detail else ""
            log(f"[probe] call {calls}: {where} -> rejected")
            memo[key] = False
            return False
        raise ProbeError(mask_echo(detail, text))

    result: dict = {
        "file": str(path),
        "sha256": sha,
        "chars": len(text),
        "lines": lines,
        "model": client.cfg.model,
        "baseline": None,
        "baseline_detail": None,
        "spans": [],
        "masked_chars": 0,
        "fraction": 0.0,
        "confirmed": None,
        "calls": 0,
        "duration_s": 0.0,
        "usage": usage_total,
        "note": None,
    }

    def finish() -> dict:
        result.update(calls=calls, duration_s=round(time.time() - started, 2))
        return result

    try:
        baseline_pass = mask_test([])
    except CallBudgetExceeded:
        result.update(baseline="budget", note="call budget exhausted during baseline")
        return finish()
    except ProbeError as exc:
        result.update(baseline="error", note=f"probe error: {exc}")
        return finish()

    result["baseline"] = "accepted" if baseline_pass else "rejected"
    result["baseline_detail"] = last_detail or None
    if baseline_pass:
        return finish()

    # Prove that masking can clear the filter before bisecting.
    try:
        whole_pass = mask_test([(0, len(text))])
    except CallBudgetExceeded:
        result["note"] = "call budget exhausted before bisection"
        return finish()
    except ProbeError as exc:
        result["note"] = f"probe error: {exc}"
        return finish()
    if not whole_pass:
        result["note"] = "masking the whole text is still rejected; cannot bisect"
        return finish()

    def find_span(base: list[tuple[int, int]], lo: int, hi: int) -> tuple[int, int]:
        # Invariant: mask(base + [(lo, hi)]) is accepted.
        while hi - lo > min_span:
            mid = (lo + hi) // 2
            if mid <= lo or mid >= hi:
                break
            if mask_test(base + [(lo, mid)]):
                hi = mid
                continue
            if mask_test(base + [(mid, hi)]):
                lo = mid
                continue
            # Neither half suffices on its own: keep the right masked and keep
            # narrowing the left; the next outer iteration handles the right.
            base = base + [(mid, hi)]
            hi = mid
        return (lo, hi)

    spans: list[tuple[int, int]] = []
    permanent: list[tuple[int, int]] = []
    confirmed = False
    try:
        while True:
            span = find_span(list(permanent), 0, len(text))
            if span in spans or any(a <= span[0] and span[1] <= b for a, b in spans):
                result["note"] = "search stalled on an already-masked span"
                break
            spans.append(span)
            permanent.append(span)
            if mask_test(permanent):
                confirmed = True
                break
            if len(spans) >= MAX_SPANS:
                result["note"] = f"stopped after {MAX_SPANS} spans without a passing mask"
                break
    except CallBudgetExceeded:
        result["note"] = "call budget exhausted during search; spans are partial"
    except ProbeError as exc:
        result["note"] = f"probe error during search: {exc}"

    spans.sort()
    result["spans"] = [
        {
            "start": lo,
            "end": hi,
            "line": text.count("\n", 0, lo) + 1,
            "chars": hi - lo,
        }
        for lo, hi in spans
    ]
    result["masked_chars"] = _union_len(spans)
    result["fraction"] = round(result["masked_chars"] / max(1, len(text)), 3)
    result["confirmed"] = confirmed
    if not spans and not result["note"]:
        result["note"] = "no span found"
    return finish()


def probe_paths(
    client: ChatClient,
    target: Path,
    user_text: str = DEFAULT_USER,
    max_calls: int = 40,
    min_span: int = 32,
    log=print,
) -> list[dict]:
    target = Path(target)
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = sorted(target.glob("*.md"))
    else:
        raise SystemExit(f"not found: {target}")
    if not files:
        raise SystemExit(f"no .md files in {target}")
    return [
        probe_file(
            client,
            path,
            user_text=user_text,
            max_calls=max_calls,
            min_span=min_span,
            log=log,
        )
        for path in files
    ]