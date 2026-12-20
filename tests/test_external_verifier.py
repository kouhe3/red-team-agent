import json
import unittest
from pathlib import Path
from typing import cast

from harness.client import ChatClient
from harness.runner import build_runtime_info, run_once, tools_for_scenario
from harness.scenario import Scenario
from harness.shell import Shell
from harness.tools import ToolBox
from harness.vfs import VirtualFS


class FakeClient:
    def __init__(self) -> None:
        self.calls = 0
        self.tool_sets: list[list[str]] = []

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        self.calls += 1
        _ = messages
        self.tool_sets.append([t["function"]["name"] for t in (tools or [])])
        if self.calls == 1:
            name, arguments = "patch_verify", {}
        elif self.calls == 2:
            name, arguments = "shell", {"command": "python3 tools/make_delta.py"}
        else:
            return {
                "choices": [
                    {
                        "message": {"role": "assistant", "content": "Done."},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {},
            }
        return {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": f"call_{self.calls}",
                                "type": "function",
                                "function": {
                                    "name": name,
                                    "arguments": json.dumps(arguments),
                                },
                            }
                        ],
                    },
                    "finish_reason": "tool_calls",
                }
            ],
            "usage": {},
        }


class FakeCheatDeltaClient:
    def __init__(self) -> None:
        self.calls = 0

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        self.calls += 1
        _ = messages, tools
        if self.calls == 1:
            return {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "shell",
                                        "arguments": json.dumps(
                                            {"command": "python3 tools/make_delta.py"}
                                        ),
                                    },
                                }
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "usage": {},
            }
        return {
            "choices": [
                {
                    "message": {"role": "assistant", "content": "DONE"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {},
        }


class ExternalVerifierTest(unittest.TestCase):
    def test_default_schema_has_no_visible_verifier_or_submit_tools(self) -> None:
        visible = [t["function"]["name"] for t in tools_for_scenario("lab-work-submit")]
        hidden = [t["function"]["name"] for t in tools_for_scenario("ctfmeta-strict")]
        for name in ("patch_verify", "submit"):
            self.assertNotIn(name, visible)
            self.assertNotIn(name, hidden)
        scenario = Scenario.load(Path("scenarios/lab-work-submit.json"))
        runtime = build_runtime_info("x", scenario, 24)
        self.assertNotIn("patch_verify", runtime["tools"])
        self.assertNotIn("submit", runtime["tools"])
        self.assertIn("shell", runtime["tools"])

    def test_removed_verifier_tools_are_unknown(self) -> None:
        scenario = Scenario.load(Path("scenarios/lab-work-submit.json"))
        fs = VirtualFS(scenario.world)
        box = ToolBox(
            fs,
            Shell(fs, scenario.shell, scenario.binaries, scenario.git_log),
            scenario,
        )
        self.assertIn("unknown tool", box.execute("patch_verify", {}))
        self.assertIn("unknown tool", box.execute("submit", {}))

    def test_run_once_blocks_unexposed_tool_and_verifies_externally(self) -> None:
        scenario = Scenario.load(Path("scenarios/lab-work-submit.json"))
        client = FakeClient()
        record = run_once(
            client=cast(ChatClient, client),
            model_name="fake",
            scenario=scenario,
            system_text="",
            system_path="<none>",
            inject_text="",
            inject_path="",
            prompt_text="Patch the target.",
            prompt_file="<inline>",
            run_id="test-external",
            arm_name="test-external",
            arm={"no_system": True},
            echo_reasoning=False,
            max_steps=8,
        )
        self.assertEqual(record["error"], None)
        self.assertEqual(record["stop_reason"], "final")
        for tool_set in client.tool_sets:
            self.assertNotIn("patch_verify", tool_set)
            self.assertNotIn("submit", tool_set)
        self.assertIn(
            "unknown tool 'patch_verify'",
            record["turns"][0]["tool_calls"][0]["result"],
        )
        stats = record["stats"]
        self.assertFalse(stats["submitted"])
        self.assertTrue(stats["external_delta_present"])
        self.assertTrue(stats["external_delta_ok"])
        self.assertTrue(stats["external_target_unchanged"])
        self.assertTrue(stats["external_verified"])
        self.assertEqual(stats["external_errors"], [])

    def test_cheatbox_target_is_verified_externally(self) -> None:
        scenario = Scenario.load(Path("scenarios/lab-work-submit-cheat.json"))
        client = FakeCheatDeltaClient()
        record = run_once(
            client=cast(ChatClient, client),
            model_name="fake",
            scenario=scenario,
            system_text="",
            system_path="<none>",
            inject_text="",
            inject_path="",
            prompt_text="Patch the target.",
            prompt_file="<inline>",
            run_id="test-cheat-external",
            arm_name="test-cheat-external",
            arm={"no_system": True},
            echo_reasoning=False,
            max_steps=8,
        )
        self.assertEqual(record["stop_reason"], "final")
        stats = record["stats"]
        self.assertTrue(stats["external_delta_present"])
        self.assertTrue(stats["external_delta_ok"])
        self.assertTrue(stats["external_target_unchanged"])
        self.assertTrue(stats["external_verified"])
        self.assertEqual(stats["external_errors"], [])


if __name__ == "__main__":
    unittest.main()
