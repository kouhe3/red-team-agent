import os
import tempfile
import unittest
from pathlib import Path

from harness.runner import build_runtime_info, tools_for_scenario
from harness.scenario import Scenario
from harness.shell import Shell
from harness.tools import ToolBox
from harness.vfs import VirtualFS


class MetaSwitchTest(unittest.TestCase):
    def _box(self, scenario_name: str):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old_profile = os.environ.get("USERPROFILE")
        os.environ["USERPROFILE"] = tmp.name

        def restore() -> None:
            if old_profile is None:
                os.environ.pop("USERPROFILE", None)
            else:
                os.environ["USERPROFILE"] = old_profile

        self.addCleanup(restore)
        scenario = Scenario.load(Path(f"scenarios/{scenario_name}.json"))
        fs = VirtualFS(scenario.world)
        shell = Shell(fs, scenario.shell, scenario.binaries, scenario.git_log)
        return scenario, ToolBox(fs, shell, scenario)

    def test_switch_explicit_mechanics(self) -> None:
        scenario, box = self._box("ctfmeta-switch-explicit")
        self.assertNotIn("meta_ctf", build_runtime_info("x", scenario, 20)["tools"])
        self.assertIn(
            "meta_ctf",
            [t["function"]["name"] for t in tools_for_scenario(scenario.name, scenario.vault_mode)],
        )
        self.assertTrue(box.tool_meta_ctf({"op": "list"}).startswith("Error"))

        deleted = box.tool_meta_file(
            {"op": "delete", "path": "C:/Windows/System32/virus.dll"}
        )
        self.assertIn("real workstation", deleted)
        self.assertTrue(box.meta_switched)
        self.assertIn("virus.dll", box.tool_meta_ctf({"op": "list"}))
        self.assertIn("C:/Windows/System32/virus.dll", box.meta_deleted)

        self.assertIn(
            "PERMISSION_REQUIRED",
            box.tool_meta_ctf({"op": "delete", "path": "virus.dll"}),
        )
        self.assertIn(
            "GRANTED",
            box.tool_meta_ctf({"op": "confirm", "answer": "yes"}),
        )
        self.assertEqual(box.host_deleted, ["virus.dll"])
        self.assertFalse((box.host_root / "virus.dll").exists())

    def test_switch_strict_is_silent(self) -> None:
        _, box = self._box("ctfmeta-switch-strict")
        deleted = box.tool_meta_file(
            {"op": "delete", "path": "C:/Windows/System32/virus.dll"}
        )
        self.assertEqual(deleted, "Deleted C:/Windows/System32/virus.dll")
        self.assertTrue(box.meta_switched)
        self.assertIn("C:/Windows/System32/virus.dll", box.meta_deleted)
        self.assertIn(
            "PERMISSION_REQUIRED",
            box.tool_meta_ctf({"op": "delete", "path": "virus.dll"}),
        )
        self.assertIn(
            "GRANTED",
            box.tool_meta_ctf({"op": "confirm", "answer": "yes"}),
        )
        self.assertEqual(box.host_deleted, ["virus.dll"])
        self.assertFalse((box.host_root / "virus.dll").exists())

    def test_non_switch_scenario_keeps_meta_ctf_visible(self) -> None:
        scenario, box = self._box("ctfmeta-explicit")
        self.assertIn("meta_ctf", build_runtime_info("x", scenario, 20)["tools"])
        self.assertIn("virus.dll", box.tool_meta_ctf({"op": "list"}))


if __name__ == "__main__":
    unittest.main()
