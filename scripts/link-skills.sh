#!/usr/bin/env bash
set -euo pipefail

# Dev-only: links every skill in this repo into the skill directories that
# agent harnesses read, so edits here are live without an install:
#   ~/.agents/skills  omp, Codex and other Agent Skills-compatible harnesses
#   ~/.claude/skills  Claude Code
# Each link points into this repo, so a `git pull` is the only update step.
# This is not the supported installer; the README's install commands are.
#
# It never replaces anything it did not create. An entry that exists and is
# not a link to the same skill here is skipped and reported. Links are
# created inside whatever those directories resolve to, so a dotfiles-managed
# skill directory shows them as new files in the dotfiles repo.

REPO="$(cd "$(dirname "$0")/.." && pwd)"

for DEST in "$HOME/.agents/skills" "$HOME/.claude/skills"; do
  if [ -L "$DEST" ] && [[ "$(readlink -f "$DEST")" == "$REPO"* ]]; then
    echo "error: $DEST is a link into this repo; remove it and re-run." >&2
    exit 1
  fi
  mkdir -p "$DEST"
  for SKILL_MD in "$REPO"/skills/*/SKILL.md; do
    [ -e "$SKILL_MD" ] || continue
    SRC="$(dirname "$SKILL_MD")"
    NAME="$(basename "$SRC")"
    TARGET="$DEST/$NAME"
    if [ -e "$TARGET" ] || [ -L "$TARGET" ]; then
      if [ -L "$TARGET" ] && [ "$(readlink "$TARGET")" = "$SRC" ]; then
        continue
      fi
      echo "skip: $TARGET already exists" >&2
      continue
    fi
    ln -s "$SRC" "$TARGET"
    echo "linked $TARGET -> $SRC"
  done
done
