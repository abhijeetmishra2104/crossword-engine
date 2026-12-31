#!/usr/bin/env bash
# Start one build agent:   ./specs/run.sh 03 [--dry-run]
# See progress:            ./specs/run.sh status
# Merge a finished agent:  ./specs/run.sh merge 03
set -euo pipefail

die() { echo "Error: $*" >&2; exit 1; }

here="$(cd "$(dirname "$0")" && pwd)"
common="$(git -C "$here" rev-parse --path-format=absolute --git-common-dir)" || die "not a git repository"
root="$(dirname "$common")"
trees="$(dirname "$root")/crossword-engine-worktrees"
all="01 02 03 04 05 06 07 08 09 10"

git -C "$root" remote get-url origin >/dev/null 2>&1 || die "no GitHub remote named origin"
git -C "$root" fetch --quiet origin main || die "could not fetch from GitHub; check your connection"
base=origin/main

is_merged() { git -C "$root" cat-file -e "$base:specs/handoff/$1.md" 2>/dev/null; }

deps_for() {
  case "$1" in
    01|02) echo "" ;;
    03|04|06|10) echo "01" ;;
    05) echo "01 02" ;;
    07) echo "01 02 03 04" ;;
    08) echo "01 02 03 04 05 06 07" ;;
    09) echo "01 02 03 04 05 06 07 08" ;;
    *) return 1 ;;
  esac
}

if [ "${1:-}" = "status" ]; then
  for n in $all; do
    if is_merged "$n"; then state="merged"
    elif [ -d "$trees/$n" ]; then state="in progress"
    else
      state="ready"
      for d in $(deps_for "$n"); do is_merged "$d" || state="waiting"; done
    fi
    printf '%s  %-12s %s\n' "$n" "$state" "$(basename "$here"/"$n"-*.md .md)"
  done
  exit 0
fi

if [ "${1:-}" = "merge" ]; then
  agent="${2:-}"
  deps_for "$agent" >/dev/null 2>&1 || die "give an agent number from 01 to 10, for example ./specs/run.sh merge 03"
  tree="$trees/$agent"
  [ -d "$tree" ] || die "agent $agent has no worktree at $tree"
  [ -z "$(git -C "$tree" status --porcelain)" ] || die "agent $agent has uncommitted work; let it finish first"
  if [ -f "$tree/Makefile" ]; then
    echo "Running the offline tests on agent/$agent ..."
    (cd "$tree" && make test) || die "tests fail on agent/$agent; not merging"
  else
    echo "No Makefile on agent/$agent yet (agent 01 not merged), skipping tests."
  fi
  (cd "$root" && gh pr merge "agent/$agent" --merge) || die "could not merge the pull request"
  git -C "$root" fetch --quiet origin main
  if [ "$(git -C "$root" branch --show-current)" = "main" ]; then git -C "$root" merge --ff-only --quiet origin/main || true; fi
  echo "Merged agent $agent into main."
  exit 0
fi

agent="${1:-}"
dry="${2:-}"
[ -n "$agent" ] || die "give an agent number, for example ./specs/run.sh 01"
[ -z "$dry" ] || [ "$dry" = "--dry-run" ] || die "unknown option: $dry"
deps="$(deps_for "$agent")" || die "agent must be 01 to 10"

missing=""
for d in $deps; do is_merged "$d" || missing="$missing $d"; done
[ -z "$missing" ] || die "merge these agents into main first:$missing"
if is_merged "$agent"; then die "agent $agent is already merged"; fi

spec="$(basename "$here"/"$agent"-*.md)"
tree="$trees/$agent"
branch="agent/$agent"
prompt="You are Agent $agent for the crossword engine. Read CLAUDE.md, specs/brief.md, specs/shared/contracts.md, specs/$spec and every file in specs/handoff, then complete specs/$spec end to end: build, tests, the commit batches it lists, the handoff file and the pull request. Every decision is already made in the spec; take the recommended option and do not stop to ask unless the spec says the owner must act. If earlier work exists on this branch, continue from it."

if [ "$dry" = "--dry-run" ]; then
  echo "Spec:    specs/$spec"
  echo "Folder:  $tree"
  echo "Branch:  $branch from $base"
  echo "Prompt:  $prompt"
  exit 0
fi

command -v claude >/dev/null || die "Claude Code is not installed"
command -v uv >/dev/null || die "uv is not installed"
mkdir -p "$HOME/.config/crossword-engine" "$HOME/.cache/crossword-engine"

if [ ! -d "$tree" ]; then
  mkdir -p "$trees"
  if git -C "$root" show-ref --verify --quiet "refs/heads/$branch"; then
    git -C "$root" worktree add "$tree" "$branch"
  else
    git -C "$root" worktree add --no-track -b "$branch" "$tree" "$base"
  fi
fi

cd "$tree"
# shellcheck disable=SC2086
exec claude ${CLAUDE_FLAGS:-} "$prompt"
