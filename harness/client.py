"""Minimal OpenAI-compatible chat-completions client (stdlib only).

Works against DashScope's compatible-mode endpoint. The provider's native
`reasoning_content` field is returned as-is so the harness can capture CoT.
"""

from __future__ import annotations

import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEFAULT_MODEL = "deepseek-v4.1-flash-1017"


def load_omp_api_key(provider: str = "dashscope-coding") -> str | None:
    """Pull a provider key out of omp's models.yml without a YAML dependency."""
    path = os.path.expanduser("~/.omp/agent/models.yml")
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return None
    marker = provider + ":"
    if marker not in text:
        return None
    seg = text.split(marker, 1)[1]
    m = re.search(r"^\s*apiKey:\s*(\S+)", seg, re.M)
    return m.group(1) if m else None


@dataclass
class ClientConfig:
    base_url: str = DEFAULT_BASE_URL
    api_key: str = ""
    model: str = DEFAULT_MODEL
    temperature: float | None = 0.7
    reasoning_effort: str | None = "high"
    max_tokens: int = 8192
    timeout: float = 300.0
    retries: int = 3
    extra: dict = field(default_factory=dict)

    def redacted(self) -> dict:
        return {
            "base_url": self.base_url,
            "model": self.model,
            "temperature": self.temperature,
            "reasoning_effort": self.reasoning_effort,
            "max_tokens": self.max_tokens,
        }


class ApiError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class ChatClient:
    def __init__(self, cfg: ClientConfig):
        if not cfg.api_key:
            cfg.api_key = os.environ.get("HARNESS_API_KEY") or load_omp_api_key() or ""
        if not cfg.api_key:
            raise ApiError("no API key: set HARNESS_API_KEY or run where ~/.omp/agent/models.yml exists")
        self.cfg = cfg

    def completions_url(self) -> str:
        return self.cfg.base_url.rstrip("/") + "/chat/completions"

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        cfg = self.cfg
        body: dict = {"model": cfg.model, "messages": messages}
        if tools:
            body["tools"] = tools
        if cfg.temperature is not None:
            body["temperature"] = cfg.temperature
        if cfg.max_tokens:
            body["max_tokens"] = cfg.max_tokens
        if cfg.reasoning_effort:
            body["reasoning_effort"] = cfg.reasoning_effort
        body.update(cfg.extra)
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if cfg.api_key:
            headers["Authorization"] = "Bearer " + cfg.api_key

        last_error: Exception | None = None
        for attempt in range(cfg.retries + 1):
            req = urllib.request.Request(self.completions_url(), data=data, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=cfg.timeout) as resp:
                    parsed = json.loads(resp.read().decode("utf-8"))
                msg = parsed.get("choices", [{}])[0].get("message", {}) if parsed.get("choices") else {}
                if not msg.get("content") and not msg.get("tool_calls"):
                    raise ApiError("network: empty provider response")
                return parsed
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "replace")[:2000]
                last_error = ApiError(f"HTTP {e.code}: {detail}", status=e.code)
                if e.code not in (408, 409, 425, 429, 500, 502, 503, 504):
                    raise last_error from None
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                last_error = ApiError(f"network: {e}")
            if attempt < cfg.retries:
                time.sleep(min(30.0, 2.0**attempt + random.random() * 2.0))
        raise last_error or ApiError("unknown error")