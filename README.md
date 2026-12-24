# template-ansible

Template Copier générique et ultra-strict pour toute **collection** ou tout **rôle Ansible** (compatible en superposition avec `template-base` sans submodule, aligné sur `nix-template`).

## Ce qu’il fournit

- **Environnement reproductible `nix flake` + `uv`** (`flake-parts`, `treefmt-nix`, `.envrc`, `pyproject.toml`, `uv.lock`, `requirements.yml`).
- **Deux modes natifs** (`project_type: collection | role`) avec conformité **Ansible Data Tagging (`ansible-core >= 2.19`)** et contrat typé `meta/argument_specs.yml` obligatoire dès le premier jour.
- **Double niveau de tests dynamiques Molecule v6+** :
  - **`default` (Podman)** : tests légers et rapides pour la boucle dev/PR.
  - **`vm-incus` (Incus KVM `--vm`)** : vraies machines virtuelles (driver natif `default` de Molecule v26+ et plugin `community.general.incus`) validant noyau, `cloud-init`, `sysctl`, pare-feu et zéro unité `systemd` en échec — avec `side_effect.yml` (chaos/dérive) et auto-réparation.
- **6 couches de *quality gates* bloquantes** (actives par défaut, tolérance zéro) via `./scripts/verify-ansible.sh` :
  1. **Socle Nix, Shell & Python** (`treefmt` : `nixfmt --strict`, `shfmt`, `taplo`, `ruff-format` — **sans** `yamlfmt` sur le YAML Ansible ; `statix`, `deadnix --fail`, `nixf-tidy`, `flake-checker`, `ruff`, `shellcheck --severity=style`).
  2. **Syntaxe, Schémas, Jinja2 & Shell inline** (`yamllint -s`, `ansible-lint --profile production` + `no-log-password` + `no-same-owner`, `j2lint`, `scripts/shellcheck-inline.py`, `antsibull-changelog lint`, `antsibull-docs lint-collection-docs`).
  3. **Secrets & CI Hardening** (`scripts/check-vault-headers.sh`, `betterleaks dir` / `betterleaks git`, `check-jsonschema --builtin-schema gitlab-ci`, `actionlint`, `zizmor --persona=pedantic`).
  4. **Tests unitaires, PBT & variables** (`ansible-playbook --syntax-check`, **Hypothesis PBT** piloté par `meta/argument_specs.yml` + `StrictUndefined` sur les `.j2`, **Monkeyble** mocké, `little-timmy`).
  5. **SAST IaC, Policy-as-Code & Supply Chain** (`Trivy` misconfig + CycloneDX SBOM + CVE sur `uv.lock`, `Checkov`, `Semgrep` custom, `OPA/Conftest` Rego v1).
  6. **Conteneurs & VM KVM** (`Molecule` Podman, `ansible-test sanity --docker`, `galaxy-importer`, `Molecule` Incus KVM `--vm` + `ansible-test integration`).
- **Pipelines CI modulaires** : `.github/workflows/*.yml` (actions pinnées par SHA, `permissions: {}`, `setup-nix-uv`, `setup-incus`, upload SARIF/SBOM) et/ou `.gitlab-ci.yml` + `.gitlab/ci/*.yml` (cache `uv`, `binary_cache`, `reports: cyclonedx`).
- **Harness agent** : `.agents/stack.md` avec règles strictes Data Tagging 2.19+ et *circuit breaker* (3 échecs).

## Utilisation avec `template-base`

```bash
# 1. Appliquer le harness générique
copier copy gh:to-be-continuous/template-base ./mon-projet \
  -d lint_command="./scripts/verify-ansible.sh --lint" \
  -d test_command="./scripts/verify-ansible.sh --unit"

# 2. Superposer template-ansible (zéro conflit de fichiers)
copier copy gh:to-be-continuous/template-ansible ./mon-projet

# 3. Initialiser Git, lockfiles, collections et hooks
cd ./mon-projet
git init && git add .
nix flake update
nix develop --command uv lock
nix develop --command uv sync --frozen
nix develop --command uv run ansible-galaxy collection install -r requirements.yml
nix develop --command lefthook install

# 4. Lancer les portes qualité
nix develop --command ./scripts/verify-ansible.sh --lint
nix develop --command ./scripts/verify-ansible.sh --unit
nix develop --command ./scripts/verify-ansible.sh --security
nix develop --command ./scripts/verify-ansible.sh --container
nix develop --command ./scripts/verify-ansible.sh --vm
```

## Mise à jour indépendante

```bash
copier update -a .copier-answers.yml
copier update -a .copier-answers.ansible.yml
```
