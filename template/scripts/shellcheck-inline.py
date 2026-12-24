#!/usr/bin/env python3
"""Extract inline Ansible shell tasks and lint them with shellcheck."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

SHELL_MODULES = {"shell", "ansible.builtin.shell"}
SKIP_DIRS = {".git", ".venv", ".direnv", ".github", ".gitlab", "policy", "changelogs"}
JINJA_EXPR_RE = re.compile(r"\{\{.*?\}\}", re.DOTALL)
JINJA_STMT_RE = re.compile(r"\{%.*?%\}", re.DOTALL)


def sanitize_jinja(script: str) -> str:
    """Replace Jinja2 tokens with valid shell placeholders for static analysis."""
    cleaned = JINJA_STMT_RE.sub("# jinja_stmt", script)
    return JINJA_EXPR_RE.sub("ANSIBLE_J2_PLACEHOLDER", cleaned)


def extract_shell_tasks(node: Any, path: Path, results: list[tuple[Path, str, str]]) -> None:
    """Recursively collect inline shell task commands from parsed Ansible YAML."""
    if isinstance(node, list):
        for item in node:
            extract_shell_tasks(item, path, results)
        return

    if not isinstance(node, dict):
        return

    task_name = str(node.get("name", "<unnamed task>"))
    for mod in SHELL_MODULES:
        if mod in node:
            val = node[mod]
            if isinstance(val, str):
                results.append((path, task_name, val))
            elif isinstance(val, dict) and isinstance(val.get("cmd"), str):
                results.append((path, task_name, val["cmd"]))

    for nested_key in ("block", "rescue", "always", "tasks", "pre_tasks", "post_tasks", "handlers"):
        if nested_key in node:
            extract_shell_tasks(node[nested_key], path, results)


def iter_yaml_files(root: Path) -> list[Path]:
    """Return candidate Ansible YAML files under root."""
    files: list[Path] = []
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file() and path.suffix in {".yml", ".yaml"}:
            files.append(path)
    return files


def main() -> int:
    """Lint all extracted inline shell scripts with shellcheck."""
    shellcheck_bin = shutil.which("shellcheck")
    if shellcheck_bin is None:
        print("shellcheck-inline FAIL: 'shellcheck' binary not found in PATH")
        return 1

    root = Path(".")
    snippets: list[tuple[Path, str, str]] = []

    for yaml_path in iter_yaml_files(root):
        try:
            docs = list(yaml.safe_load_all(yaml_path.read_text(encoding="utf-8")))
        except yaml.YAMLError:
            continue
        for doc in docs:
            extract_shell_tasks(doc, yaml_path, snippets)

    failed = 0
    for path, task_name, raw_script in snippets:
        payload = f"#!/usr/bin/env bash\nset -euo pipefail\n{sanitize_jinja(raw_script)}\n"
        proc = subprocess.run(  # noqa: S603
            [shellcheck_bin, "--severity=style", "-s", "bash", "-"],
            input=payload,
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            print(f"shellcheck-inline FAIL: {path} ({task_name})")
            print(proc.stdout.strip())
            if proc.stderr.strip():
                print(proc.stderr.strip())
            failed = 1

    return failed


if __name__ == "__main__":
    sys.exit(main())
