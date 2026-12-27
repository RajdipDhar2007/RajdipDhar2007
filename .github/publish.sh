#!/usr/bin/env bash
# publish.sh "<commit message>" <command...>
# Runs the command on the newest main, commits what it changed and pushes. If another workflow pushed first,
# it starts again from the new main instead of merging generated files.
main() {
  [ -n "$GITHUB_ACTIONS" ] || { echo "only for GitHub Actions: it resets the checkout"; exit 1; }
  local message="$1"; shift
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  for attempt in 1 2 3 4 5; do
    git fetch --depth 1 origin "$GITHUB_REF_NAME" && git reset --hard FETCH_HEAD || exit 1
    "$@" || exit 1
    git add README.md assets docs/projects.js
    if git diff --cached --quiet; then echo "nothing to commit"; exit 0; fi
    git commit -m "$message"
    git push origin "HEAD:$GITHUB_REF_NAME" && exit 0
    echo "push failed (attempt $attempt), starting over"; sleep $((attempt * 4))
  done
  exit 1
}
main "$@"
