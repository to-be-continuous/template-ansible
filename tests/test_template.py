#!/usr/bin/env python3
"""Render template-ansible variants and validate structure and quality gates."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent


def run(cmd: list[str], cwd: Path) -> None:
    """Run a subprocess and raise with stdout/stderr on failure."""
    proc = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}) in {cwd}: {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )


def render_variant(dest: Path, data: dict[str, str]) -> None:
    """Copy template-ansible into dest using explicit Copier answers."""
    cmd = ["copier", "copy", "--defaults", "--force", "--vcs-ref=HEAD"]
    for key, val in data.items():
        cmd.extend(["-d", f"{key}={val}"])
    cmd.extend([str(TEMPLATE_ROOT), str(dest)])
    run(cmd, cwd=TEMPLATE_ROOT)


def assert_collection_layout(root: Path) -> None:
    """Verify expected files exist for collection mode."""
    required = [
        "CHANGELOG.rst",
        "galaxy.yml",
        "meta/runtime.yml",
        "changelogs/config.yaml",
        "changelogs/fragments/0-initial.yml",
        "docs/docsite/links.yml",
        "roles/base/meta/main.yml",
        "roles/base/meta/argument_specs.yml",
        "roles/base/tasks/main.yml",
        "roles/base/templates/service.conf.j2",
        "extensions/molecule/default/molecule.yml",
        "extensions/molecule/vm-incus/molecule.yml",
        "extensions/molecule/vm-incus/create.yml",
        "extensions/molecule/vm-incus/destroy.yml",
        "extensions/molecule/vm-incus/verify.yml",
        "tests/integration/targets/base/tasks/main.yml",
        "tests_unit/property/test_argspecs_pbt.py",
        "tests_unit/monkeyble/monkeyble.yml",
        "tests_unit/monkeyble/scenarios.yml",
        "policy/ansible.rego",
        "policy/semgrep-ansible.yml",
        "scripts/verify-ansible.sh",
        "scripts/cleanup-incus-vm.sh",
        "scripts/shellcheck-inline.py",
        ".agents/stack.md",
        ".copier-answers.ansible.yml",
        ".github/workflows/ci.yml",
        ".github/workflows/test-vm-incus.yml",
        ".gitlab-ci.yml",
        ".gitlab/ci/test-vm-incus.yml",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing collection file: {rel}"
    assert not (root / "molecule").exists(), "Role molecule/ must not exist in collection mode"


def assert_role_layout(root: Path) -> None:
    """Verify expected files exist for standalone role mode."""
    required = [
        "meta/main.yml",
        "meta/argument_specs.yml",
        "defaults/main.yml",
        "tasks/main.yml",
        "handlers/main.yml",
        "templates/service.conf.j2",
        "molecule/default/molecule.yml",
        "molecule/vm-incus/molecule.yml",
        "molecule/vm-incus/create.yml",
        "molecule/vm-incus/destroy.yml",
        "molecule/vm-incus/verify.yml",
        "tests_unit/property/test_argspecs_pbt.py",
        "tests_unit/monkeyble/monkeyble.yml",
        "tests_unit/monkeyble/scenarios.yml",
        "policy/ansible.rego",
        "policy/semgrep-ansible.yml",
        "scripts/verify-ansible.sh",
        "scripts/cleanup-incus-vm.sh",
        ".agents/stack.md",
        ".copier-answers.ansible.yml",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing role file: {rel}"
    assert not (root / "galaxy.yml").exists(), "galaxy.yml must not exist in role mode"
    assert not (root / "extensions").exists(), "extensions/ must not exist in role mode"
    assert not (root / ".github").exists(), ".github/ must not exist when ci_provider=none"
    assert not (root / ".gitlab").exists(), ".gitlab/ must not exist when ci_provider=none"


def main() -> int:
    """Render and validate template variants."""
    with tempfile.TemporaryDirectory(prefix="template-ansible-test-") as tmp:
        tmp_path = Path(tmp)

        col_dir = tmp_path / "demo_collection"
        render_variant(
            col_dir,
            {
                "project_type": "collection",
                "namespace": "to_be_continuous",
                "project_name": "demo_collection",
                "initial_role_name": "base",
                "ci_provider": "both",
            },
        )
        assert_collection_layout(col_dir)
        print("PASS [render-collection-both]")

        role_dir = tmp_path / "demo_role"
        render_variant(
            role_dir,
            {
                "project_type": "role",
                "namespace": "to_be_continuous",
                "project_name": "demo_role",
                "ci_provider": "none",
            },
        )
        assert_role_layout(role_dir)
        print("PASS [render-role-none]")

        if shutil.which("nix"):
            for name, target in [("collection", col_dir), ("role", role_dir)]:
                run(["git", "init", "-b", "main"], cwd=target)
                run(["git", "config", "user.name", "CI"], cwd=target)
                run(["git", "config", "user.email", "ci@example.invalid"], cwd=target)
                run(["git", "add", "."], cwd=target)
                run(["nix", "flake", "update"], cwd=target)
                run(["git", "add", "flake.lock"], cwd=target)
                run(["nix", "develop", "--command", "uv", "lock"], cwd=target)
                run(["nix", "develop", "--command", "uv", "sync", "--frozen"], cwd=target)
                run(
                    [
                        "nix",
                        "develop",
                        "--command",
                        "uv",
                        "run",
                        "ansible-galaxy",
                        "collection",
                        "install",
                        "-r",
                        "requirements.yml",
                    ],
                    cwd=target,
                )
                run(
                    ["nix", "develop", "--command", "./scripts/verify-ansible.sh", "--lint"],
                    cwd=target,
                )
                run(
                    ["nix", "develop", "--command", "./scripts/verify-ansible.sh", "--unit"],
                    cwd=target,
                )
                run(
                    ["nix", "develop", "--command", "./scripts/verify-ansible.sh", "--security"],
                    cwd=target,
                )
                print(f"PASS [gates-{name}]")

    return 0


if __name__ == "__main__":
    sys.exit(main())
