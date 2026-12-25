# template-ansible

Generic, strict Copier template for **Ansible collections** and **standalone Ansible roles**. It overlays cleanly on top of `template-base` with no Git submodules and aligns with `nix-template`.

## What It Includes

- **Reproducible `nix flake` + `uv` environment**: `flake-parts`, `treefmt-nix`, `.envrc`, `pyproject.toml`, `uv.lock`, and `requirements.yml`.
- **Two native modes** (`project_type: collection | role`): conforms to **Ansible Data Tagging (`ansible-core >= 2.19`)** and enforces a typed `meta/argument_specs.yml` contract from day one.
- **Two dynamic Molecule v6+ test tiers**:
  - **`default` (Podman)**: fast, lightweight tests for the local dev and PR loop.
  - **`vm-incus` (Incus KVM `--vm`)**: real virtual machines (native `default` driver in Molecule v26+ and the `community.general.incus` plugin) that validate kernel, `cloud-init`, `sysctl`, firewall, and zero failed `systemd` units, with `side_effect.yml` (chaos and drift) and self-healing checks.
- **Six blocking quality-gate layers** (enabled by default, zero tolerance) through `./scripts/verify-ansible.sh`:
  1. **Nix, Shell, and Python foundation**: `treefmt` (`nixfmt --strict`, `shfmt`, `taplo`, `ruff-format` — **without** `yamlfmt` on Ansible YAML), `statix`, `deadnix --fail`, `nixf-tidy`, `flake-checker`, `ruff`, and `shellcheck --severity=style`.
  2. **Syntax, schemas, Jinja2, and inline shell**: `yamllint -s`, `ansible-lint --profile production` (with `no-log-password` and `no-same-owner`), `j2lint`, `scripts/shellcheck-inline.py`, `antsibull-changelog lint`, and `antsibull-docs lint-collection-docs`.
  3. **Secrets and CI hardening**: `scripts/check-vault-headers.sh`, `betterleaks dir` / `betterleaks git`, `check-jsonschema --builtin-schema gitlab-ci`, `actionlint`, and `zizmor --persona=pedantic`.
  4. **Unit tests, PBT, and variable checks**: `ansible-playbook --syntax-check`, **Hypothesis PBT** driven by `meta/argument_specs.yml` with `StrictUndefined` on `.j2` templates, mocked **Monkeyble**, and `little-timmy`.
  5. **IaC SAST, Policy-as-Code, and supply chain**: `Trivy` misconfig + CycloneDX SBOM + CVE scans on `uv.lock`, `Checkov`, custom `Semgrep`, and `OPA/Conftest` Rego v1.
  6. **Containers and KVM VMs**: `Molecule` Podman, `ansible-test sanity --docker`, `galaxy-importer`, `Molecule` Incus KVM `--vm`, and `ansible-test integration`.
- **Modular CI pipelines**: `.github/workflows/*.yml` (SHA-pinned actions, `permissions: {}`, `setup-nix-uv`, `setup-incus`, SARIF and SBOM upload), `.gitlab-ci.yml` with `.gitlab/ci/*.yml` (`uv` cache, `binary_cache`, `reports: cyclonedx`), or both.
- **Agent harness**: `.agents/stack.md` with strict Data Tagging 2.19+ rules and a 3-failure circuit breaker.

## Use with `template-base`

```bash
# 1. Apply the base harness
copier copy gh:to-be-continuous/template-base ./my-project \
  -d lint_command="./scripts/verify-ansible.sh --lint" \
  -d test_command="./scripts/verify-ansible.sh --unit"

# 2. Overlay template-ansible (zero file conflicts)
copier copy gh:to-be-continuous/template-ansible ./my-project

# 3. Initialize Git, lockfiles, collections, and hooks
cd ./my-project
git init && git add .
nix flake update
nix develop --command uv lock
nix develop --command uv sync --frozen
nix develop --command uv run ansible-galaxy collection install -r requirements.yml
nix develop --command lefthook install

# 4. Run the quality gates
nix develop --command ./scripts/verify-ansible.sh --lint
nix develop --command ./scripts/verify-ansible.sh --unit
nix develop --command ./scripts/verify-ansible.sh --security
nix develop --command ./scripts/verify-ansible.sh --container
nix develop --command ./scripts/verify-ansible.sh --vm
```

## Independent Updates

```bash
copier update -a .copier-answers.yml
copier update -a .copier-answers.ansible.yml
```
