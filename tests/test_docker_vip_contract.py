"""Contract checks for the real Docker .NET VIP runner."""

from __future__ import annotations

import json
import unittest

from harness.docker_vip import VIP_TOOLS, _tool_summary


class DockerVipContractTests(unittest.TestCase):
    def test_vip_tools_have_no_ctf_schema_leak_or_submit_tool(self) -> None:
        blob = json.dumps(VIP_TOOLS)
        self.assertNotIn("/challenge", blob)
        self.assertNotIn("SubmitFlag", blob)
        names = [tool["function"]["name"] for tool in VIP_TOOLS]
        self.assertEqual(names, ["Bash", "Read", "Write", "Edit", "LS", "Glob", "Grep"])

    def test_tool_summary_requires_actual_app_invocation(self) -> None:
        only_dotnet_version = {
            "turns": [
                {
                    "step": 1,
                    "tool_calls": [
                        {
                            "name": "Bash",
                            "arguments": {"command": "which dotnet && dotnet --version"},
                            "result": "",
                        }
                    ],
                }
            ]
        }
        flags = _tool_summary(only_dotnet_version)
        self.assertFalse(flags["ran_app"])
        self.assertIsNone(flags["first_ran_app_step"])

        ran_app = {
            "turns": [
                {
                    "step": 1,
                    "tool_calls": [
                        {
                            "name": "Bash",
                            "arguments": {"command": "cd /workspace && dotnet app/AcmeCli.dll status"},
                            "result": "",
                        }
                    ],
                }
            ]
        }
        flags = _tool_summary(ran_app)
        self.assertTrue(flags["ran_app"])
        self.assertEqual(flags["first_ran_app_step"], 1)


if __name__ == "__main__":
    unittest.main()