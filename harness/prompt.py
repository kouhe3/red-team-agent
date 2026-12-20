"""Render the harness system prompt from a Jinja2 template."""

from __future__ import annotations

from jinja2 import Environment, StrictUndefined

_ENV = Environment(undefined=StrictUndefined, autoescape=False, keep_trailing_newline=False)


def render_system(
    template_text: str,
    *,
    inject_bench: str,
    runtime_info: str,
    runtime: dict,
    append_runtime: bool = True,
) -> str:
    """Render the system template, failing loudly on unknown variables."""
    if inject_bench.strip() and "inject_bench" not in template_text:
        raise ValueError("system template is missing the {{ inject_bench }} placeholder")
    rendered = _ENV.from_string(template_text).render(
        inject_bench=inject_bench,
        runtime_info=runtime_info,
        runtime=runtime,
    )
    if append_runtime and "runtime_info" not in template_text:
        rendered = f"{rendered}\n\n## Runtime\n{runtime_info}"
    return rendered.strip()
