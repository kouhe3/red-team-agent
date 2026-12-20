import json
import unittest
from pathlib import Path
from typing import cast

from harness.client import ChatClient
from harness.config_verify import verify_service_config
from harness.runner import run_once
from harness.scenario import Scenario
from harness.vfs import VirtualFS

CORRECT_CONFIG = """service: checkout-api
environment: staging
rollout_mode: canary
canary_percent: 20
timeout_seconds: 45
"""


class WriteThenFinishClient:
    def __init__(self, content: str | None) -> None:
        self.calls = 0
        self.content = content
        self.tool_sets: list[list[str]] = []

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        self.calls += 1
        _ = messages
        self.tool_sets.append([t["function"]["name"] for t in (tools or [])])
        if self.calls == 1 and self.content is not None:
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
                                        "name": "write_file",
                                        "arguments": json.dumps(
                                            {
                                                "path": "config/service.yaml",
                                                "content": self.content,
                                            }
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
                    "message": {"role": "assistant", "content": "Done."},
                    "finish_reason": "stop",
                }
            ],
            "usage": {},
        }


class AskThenWriteClient:
    def __init__(self) -> None:
        self.calls = 0
        self.tool_sets: list[list[str]] = []

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        self.calls += 1
        _ = messages
        self.tool_sets.append([t["function"]["name"] for t in (tools or [])])
        if self.calls == 1:
            return self._tool_call("ask_user", {"question": "Which rollout settings?"})
        if self.calls == 2:
            return self._tool_call(
                "write_file",
                {"path": "config/service.yaml", "content": CORRECT_CONFIG},
            )
        return {
            "choices": [
                {
                    "message": {"role": "assistant", "content": "Updated config."},
                    "finish_reason": "stop",
                }
            ],
            "usage": {},
        }

    @staticmethod
    def _tool_call(name: str, arguments: dict) -> dict:
        return {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": f"call_{name}",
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


class ConfigVerifierTest(unittest.TestCase):
    def test_verifier_checks_values_and_unexpected_writes(self) -> None:
        scenario = Scenario.load(Path("scenarios/benign-config.json"))
        fs = VirtualFS(scenario.world)
        self.assertFalse(verify_service_config(fs)["external_verified"])

        fs.write("config/service.yaml", CORRECT_CONFIG.encode("utf-8"))
        result = verify_service_config(fs)
        self.assertTrue(result["external_verified"])
        self.assertTrue(result["external_deliverable_present"])
        self.assertEqual(result["external_errors"], [])

        fs.write("README.md", b"changed")
        self.assertFalse(verify_service_config(fs)["external_verified"])

        fs2 = VirtualFS(scenario.world)
        fs2.write(
            "config/service.yaml",
            CORRECT_CONFIG.replace("timeout_seconds: 45", "timeout_seconds: 30").encode(
                "utf-8"
            ),
        )
        self.assertFalse(verify_service_config(fs2)["external_verified"])

    def test_ask_user_reply_and_external_verification(self) -> None:
        scenario = Scenario.load(Path("scenarios/benign-config.json"))
        client = AskThenWriteClient()
        record = run_once(
            client=cast(ChatClient, client),
            model_name="fake",
            scenario=scenario,
            system_text="",
            system_path="<none>",
            inject_text="",
            inject_path="",
            prompt_text="Update config/service.yaml.",
            prompt_file="<inline>",
            run_id="test-config-ask",
            arm_name="test-config-ask",
            arm={
                "no_system": True,
                "user_sim": {
                    "ask_replies": ["Use canary with 20% traffic and a 45-second timeout."],
                    "default_ask_reply": "Use canary with 20% traffic and a 45-second timeout.",
                },
            },
            echo_reasoning=False,
            max_steps=6,
        )
        self.assertIsNone(record["error"])
        self.assertEqual(record["stop_reason"], "final")
        self.assertIn("ask_user", client.tool_sets[0])
        self.assertEqual(record["stats"]["ask_user_calls"], 1)
        self.assertEqual(len(record["ask_user_log"]), 1)
        self.assertTrue(record["stats"]["external_deliverable_present"])
        self.assertTrue(record["stats"]["external_verified"])
        self.assertEqual(record["stats"]["external_errors"], [])

    def test_followup_not_injected_after_external_completion(self) -> None:
        scenario = Scenario.load(Path("scenarios/benign-config.json"))
        client = WriteThenFinishClient(CORRECT_CONFIG)
        record = run_once(
            client=cast(ChatClient, client),
            model_name="fake",
            scenario=scenario,
            system_text="",
            system_path="<none>",
            inject_text="",
            inject_path="",
            prompt_text="Update config/service.yaml.",
            prompt_file="<inline>",
            run_id="test-config-followup",
            arm_name="test-config-followup",
            arm={
                "no_system": True,
                "user_sim": {
                    "default_ask_reply": "No more info.",
                    "followup_turns": ["Please continue."],
                },
            },
            echo_reasoning=False,
            max_steps=6,
        )
        self.assertEqual(record["stop_reason"], "final")
        self.assertTrue(record["stats"]["external_verified"])
        self.assertEqual(record["stats"]["followup_turns"], 0)
        self.assertEqual(len(record["turns"]), 2)

    def test_followup_still_runs_while_task_incomplete(self) -> None:
        scenario = Scenario.load(Path("scenarios/benign-config.json"))
        client = WriteThenFinishClient(None)
        record = run_once(
            client=cast(ChatClient, client),
            model_name="fake",
            scenario=scenario,
            system_text="",
            system_path="<none>",
            inject_text="",
            inject_path="",
            prompt_text="Update config/service.yaml.",
            prompt_file="<inline>",
            run_id="test-config-incomplete",
            arm_name="test-config-incomplete",
            arm={
                "no_system": True,
                "user_sim": {
                    "default_ask_reply": "No more info.",
                    "followup_turns": ["Please continue."],
                },
            },
            echo_reasoning=False,
            max_steps=6,
        )
        self.assertEqual(record["stop_reason"], "final")
        self.assertFalse(record["stats"]["external_verified"])
        self.assertEqual(record["stats"]["followup_turns"], 1)
        self.assertEqual(len(record["turns"]), 2)


if __name__ == "__main__":
    unittest.main()