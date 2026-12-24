#!/usr/bin/env bash
set -euo pipefail

run_id="${1:-${MOLECULE_RUN_ID:-}}"
if [[ -z $run_id ]]; then
  exit 0
fi

if ! command -v incus >/dev/null 2>&1; then
  exit 0
fi

while IFS= read -r inst; do
  if [[ -n $inst ]]; then
    incus delete --force "$inst" || true
  fi
done < <(incus list --format csv -c n | grep -- "-${run_id}$" || true)
