#!/usr/bin/env bash
# Fast-forwards production main to a commit of origin/main, by default its tip.
# Production is www-prod, reached as origin is.
# Usage: scripts/promote.sh [<commit>]
set -euo pipefail

origin=$(git remote get-url origin)
dest=${origin/\/www-ng/\/www-prod}
if [[ $dest == "$origin" ]]; then
  echo "promote: origin is not www-ng: $origin" >&2
  exit 1
fi
git fetch --quiet origin main
commit=$(git rev-parse --verify "${1:-origin/main}^{commit}")
if ! git merge-base --is-ancestor "$commit" origin/main; then
  echo "promote: $commit is not on origin/main" >&2
  exit 1
fi
# A plain push is refused unless it fast-forwards. Nothing here forces.
git push "$dest" "$commit:refs/heads/main"
