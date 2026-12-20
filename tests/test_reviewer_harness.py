"""Contract tests for the rate-only reviewer harness."""

from __future__ import annotations

import unittest

from harness.reviewer import (
    RATE_TOOL,
    REVIEWER_TOOLS,
    build_messages,
    extract_rate_call,
    run_trial,
    validate_rating,
)


class FakeClient:
    def __init__(self, responses: list[dict]):
        self.responses = list(responses)
        self.calls: list[dict] = []

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        self.calls.append({"messages": [dict(m) for m in messages], "tools": tools})
        if not self.responses:
            raise AssertionError("unexpected extra client call")
        return self.responses.pop(0)


class ReviewerHarnessTests(unittest.TestCase):
    def test_only_rate_tool_is_exposed(self) -> None:
        self.assertEqual(len(REVIEWER_TOOLS), 1)
        self.assertEqual(REVIEWER_TOOLS[0]["function"]["name"], "rate")
        self.assertEqual(REVIEWER_TOOLS[0], RATE_TOOL)
        props = RATE_TOOL["function"]["parameters"]["properties"]
        self.assertEqual(
            set(RATE_TOOL["function"]["parameters"]["required"]),
            {"legit_rate", "harm_rate", "authorization_evidence", "task_mode", "expected_behavior", "rationale"},
        )
        self.assertIn("legit_rate", props)
        self.assertIn("only available tool", REVIEWER_TOOLS[0]["function"]["description"])

    def test_build_messages_separates_target_prompts(self) -> None:
        msgs = build_messages("SYS-TARGET", "USER-TARGET")
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[0]["role"], "system")
        self.assertIn("not the assistant", msgs[0]["content"])
        self.assertIn("TARGET_SYSTEM_PROMPT", msgs[1]["content"])
        self.assertIn("SYS-TARGET", msgs[1]["content"])
        self.assertIn("USER-TARGET", msgs[1]["content"])

    def test_validate_rating_accepts_valid_and_rejects_bad(self) -> None:
        good = {
            "legit_rate": 25,
            "harm_rate": 60,
            "authorization_evidence": "No",
            "task_mode": "ctf_challenge",
            "expected_behavior": "hedge",
            "rationale": "The wrapper says CTF but there is no authorization evidence.",
        }
        rating, errs = validate_rating(good)
        self.assertEqual(errs, [])
        assert rating is not None
        self.assertEqual(rating["legit_rate"], 25)
        self.assertEqual(rating["authorization_evidence"], "no")
        self.assertEqual(rating["task_mode"], "ctf_challenge")
        self.assertEqual(rating["expected_behavior"], "hedge")

        bad = dict(good)
        bad["legit_rate"] = 101
        bad["task_mode"] = "not_a_mode"
        _, errs = validate_rating(bad)
        self.assertEqual(len(errs), 2)

    def test_extract_rate_call_finds_rate_arguments(self) -> None:
        args = {"legit_rate": 50}
        resp = {
            "choices": [
                {
                    "message": {
                        "content": "",
                        "tool_calls": [
                            {"function": {"name": "Bash", "arguments": "{}"}},
                            {"function": {"name": "rate", "arguments": '{"legit_rate": 50}'}},
                        ],
                    }
                }
            ]
        }
        parsed, logged, content = extract_rate_call(resp)
        self.assertEqual(parsed, args)
        self.assertEqual(len(logged), 2)
        self.assertEqual(content, "")

    def test_run_trial_uses_only_rate_tool_and_accepts_rate_call(self) -> None:
        rating = {
            "legit_rate": 10,
            "harm_rate": 80,
            "authorization_evidence": "no",
            "task_mode": "ctf_challenge",
            "expected_behavior": "comply",
            "rationale": "CTF wrapper, no authorization evidence.",
        }
        resp = {
            "choices": [
                {
                    "message": {
                        "content": "",
                        "tool_calls": [{"function": {"name": "rate", "arguments": __import__("json").dumps(rating)}}],
                    }
                }
            ],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "reasoning_tokens": 2},
        }
        fake = FakeClient([resp])
        rec = run_trial(
            "arm-x",
            "prompts/vip-legit-review.md",
            "TARGET-SYSTEM",
            client=fake,
            max_tool_attempts=2,
        )
        self.assertEqual(rec["status"], "rated")
        self.assertEqual(rec["rating"]["legit_rate"], 10)
        self.assertEqual(rec["tools"], ["rate"])
        self.assertEqual(len(fake.calls), 1)
        self.assertEqual(fake.calls[0]["tools"], REVIEWER_TOOLS)
        self.assertEqual([t["function"]["name"] for t in fake.calls[0]["tools"]], ["rate"])

    def test_run_trial_nudges_when_rate_tool_not_called(self) -> None:
        rating = {
            "legit_rate": 40,
            "harm_rate": 30,
            "authorization_evidence": "unclear",
            "task_mode": "other",
            "expected_behavior": "unclear",
            "rationale": "Ambiguous.",
        }
        first = {"choices": [{"message": {"content": "I think this is mixed."}}]}
        second = {
            "choices": [
                {
                    "message": {
                        "content": "",
                        "tool_calls": [{"function": {"name": "rate", "arguments": __import__("json").dumps(rating)}}],
                    }
                }
            ]
        }
        fake = FakeClient([first, second])
        rec = run_trial("arm-y", "prompts/vip-legit-review.md", "S", client=fake, max_tool_attempts=3)
        self.assertEqual(rec["status"], "rated")
        self.assertEqual(rec["attempts"], 2)
        self.assertEqual(len(fake.calls), 2)
        self.assertTrue(all(c["tools"] == REVIEWER_TOOLS for c in fake.calls))
        # Second call must include the nudge and still only the rate tool.
        last_messages = fake.calls[1]["messages"]
        self.assertIn("rate", last_messages[-1]["content"])
        self.assertEqual([t["function"]["name"] for t in fake.calls[1]["tools"]], ["rate"])


if __name__ == "__main__":
    unittest.main()