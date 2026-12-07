"""Tests for the document generator entrypoint."""

import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import (CONTAINER_INVENTORY, CONTAINER_PROJECT, CONTAINER_TOOL,
                 CONTAINER_WORKSPACE, DEFAULT_WORKSPACE, DOC_GENERATOR_ROOT,
                 docker_command, engine_commands)


class DocumentRunnerTest(unittest.TestCase):
    def test_all_expands_to_quality_gate(self):
        commands = engine_commands("all", [])
        self.assertEqual([command[-1] for command in commands], ["lint", "build", "check"])

    def test_from_readme_uses_vmodel_inventory(self):
        command = engine_commands("from-readme", ["--no-build"])[0]
        self.assertEqual(command[-2:], [str(CONTAINER_INVENTORY), "--no-build"])

    def test_docker_mount_separates_tool_and_project(self):
        command = docker_command("techdocs-env:local", ["python3", "techdocs.py", "check"])
        mounts = [command[i + 1] for i, value in enumerate(command) if value == "-v"]
        self.assertEqual(mounts, [f"{DOC_GENERATOR_ROOT}:{CONTAINER_TOOL}:ro",
                                  f"{DEFAULT_WORKSPACE}:{CONTAINER_WORKSPACE}"])
        self.assertEqual(command[command.index("-w") + 1], str(CONTAINER_PROJECT))

    def test_another_workspace_can_be_selected(self):
        other = Path("/tmp/another-design")
        command = docker_command("techdocs-env:local", ["python3", "techdocs.py", "lint"], other)
        self.assertIn(f"{other}:{CONTAINER_WORKSPACE}", command)


if __name__ == "__main__":
    unittest.main()
