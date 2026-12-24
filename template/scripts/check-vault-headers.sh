#!/usr/bin/env bash
set -euo pipefail

failed=0

while IFS= read -r -d '' file; do
  if ! head -n 1 "$file" 2>/dev/null | grep -q '^[$]ANSIBLE_VAULT;'; then
    echo "FAIL [vault-header]: unencrypted vault file detected: $file"
    failed=1
  fi
done < <(
  find . -type f \
    \( -name 'vault*.yml' -o -name 'vault*.yaml' -o -name '*.vault.yml' -o -name '*.vault.yaml' \) \
    -not -path './.git/*' \
    -not -path './.venv/*' \
    -not -path './.direnv/*' \
    -print0
)

exit "$failed"
