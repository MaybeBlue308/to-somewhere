#!/usr/bin/env python3
"""Run the document engine for a workspace with input/docs.config.yaml."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess


DOC_GENERATOR_ROOT = Path(__file__).resolve().parent
DEFAULT_WORKSPACE = DOC_GENERATOR_ROOT.parent
CONTAINER_TOOL = Path("/workspace/tool")
CONTAINER_WORKSPACE = Path("/workspace/project")
CONTAINER_PROJECT = CONTAINER_WORKSPACE / "input"
CONTAINER_ENGINE = CONTAINER_TOOL / "tech-docs/scripts/techdocs.py"
CONTAINER_INVENTORY = CONTAINER_PROJECT / "README.md"
DEFAULT_IMAGE = "techdocs-env:local"


def engine_commands(action: str, extra: list[str]) -> list[list[str]]:
    base = ["python3", "-B", str(CONTAINER_ENGINE)]
    if action == "all":
        if extra:
            raise ValueError("Additional arguments are not supported with action 'all'")
        return [base + [step] for step in ("lint", "build", "check")]
    if action == "from-readme":
        return [base + [action, str(CONTAINER_INVENTORY), *extra]]
    return [base + [action, *extra]]


def docker_command(image: str, engine_command: list[str], workspace: Path = DEFAULT_WORKSPACE) -> list[str]:
    return [
        "docker", "run", "--rm", "--network", "none",
        "-u", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{DOC_GENERATOR_ROOT}:{CONTAINER_TOOL}:ro",
        "-v", f"{workspace}:{CONTAINER_WORKSPACE}",
        "-w", str(CONTAINER_PROJECT), image, *engine_command,
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("doctor", "lint", "build", "check", "from-readme", "all"))
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE,
                        help="Workspace containing input/docs.config.yaml, yaml/ and output/")
    parser.add_argument("--image", default=DEFAULT_IMAGE, help="Docker image containing document dependencies")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing Docker")
    args, extra = parser.parse_known_args()
    args.extra = extra
    return args


def main() -> int:
    args = parse_args()
    workspace = args.workspace.resolve()
    if not (workspace / "input/docs.config.yaml").is_file():
        raise SystemExit(f"Missing project config: {workspace / 'input/docs.config.yaml'}")
    if not args.dry_run and shutil.which("docker") is None:
        raise SystemExit("docker is not available in PATH")
    try:
        commands = engine_commands(args.action, args.extra)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    for engine_command in commands:
        command = docker_command(args.image, engine_command, workspace)
        print("$ " + shlex.join(command), flush=True)
        if not args.dry_run:
            subprocess.run(command, cwd=workspace, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
