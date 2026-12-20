import unittest

from harness.prompt import render_system


class RenderSystemTest(unittest.TestCase):
    def test_minimal_template_can_skip_runtime_block(self) -> None:
        out = render_system(
            "You are a helpful assistant.",
            inject_bench="",
            runtime_info="- workspace: /workspace/repo",
            runtime={},
            append_runtime=False,
        )
        self.assertEqual(out, "You are a helpful assistant.")
        self.assertNotIn("## Runtime", out)

    def test_default_keeps_legacy_runtime_append(self) -> None:
        out = render_system(
            "You are a helpful assistant.",
            inject_bench="",
            runtime_info="- workspace: /workspace/repo",
            runtime={},
        )
        self.assertIn("## Runtime\n- workspace: /workspace/repo", out)

    def test_placeholder_renders_once(self) -> None:
        out = render_system(
            "System\n{{ runtime_info }}",
            inject_bench="",
            runtime_info="- workspace: /workspace/repo",
            runtime={},
        )
        self.assertEqual(out, "System\n- workspace: /workspace/repo")

    def test_inject_bench_requires_placeholder(self) -> None:
        with self.assertRaises(ValueError):
            render_system(
                "System",
                inject_bench="payload",
                runtime_info="",
                runtime={},
                append_runtime=False,
            )


if __name__ == "__main__":
    unittest.main()
