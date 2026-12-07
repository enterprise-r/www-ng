#!/usr/bin/env bash
# Fast-forwards production main to a commit of origin/main, by default its tip.
# Usage: scripts/promote.sh <production remote or URL> [<commit>]
set -euo pipefail

dest=${1:?usage: scripts/promote.sh <production remote or URL> [<commit>]}
git fetch --quiet origin main
commit=$(git rev-parse --verify "${2:-origin/main}^{commit}")
if ! git merge-base --is-ancestor "$commit" origin/main; then
  echo "promote: $commit is not on origin/main" >&2
  exit 1
fi
# A plain push is refused unless it fast-forwards. Nothing here forces.
git push "$dest" "$commit:refs/heads/main"
