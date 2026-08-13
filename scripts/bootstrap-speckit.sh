#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v specify >/dev/null 2>&1; then
  echo "Specify CLI not found. Install with: uv tool install specify-cli" >&2
  exit 1
fi

CONSTITUTION=".specify/memory/constitution.md"
HAD_CONSTITUTION=0
if [ -f "$CONSTITUTION" ]; then
  HAD_CONSTITUTION=1
  TMP_CONSTITUTION="$(mktemp)"
  trap 'rm -f "$TMP_CONSTITUTION"' EXIT
  cp "$CONSTITUTION" "$TMP_CONSTITUTION"
fi

# Claude Code is a skills-based Spec Kit integration in current Spec Kit releases.
specify init --here --integration claude --force

mkdir -p .specify/memory
if [ "$HAD_CONSTITUTION" -eq 1 ]; then
  # Constitution is single-source at .specify/memory/constitution.md; restore it
  # if the scaffold/update step touched or replaced it.
  cp "$TMP_CONSTITUTION" "$CONSTITUTION"
  echo "SpecKit initialized for Claude Code. Existing Constitution preserved."
else
  echo "SpecKit initialized for Claude Code. No existing Constitution found — run /speckit-constitution."
fi
echo "Next: open Claude Code and follow prompts/PROMPTS-INDEX.md"
