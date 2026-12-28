#!/bin/sh
# The project's memory (decisions, ideas, knowledge, tasks). One collection for all worktrees: the one in the main tree.
main="$(cd "$(dirname "$(git -C "$(dirname "$0")" rev-parse --path-format=absolute --git-common-dir)")" && pwd)"
exec "$main/tools/dikt/bin/dikt" --root "$main/dikt" "$@"
