#!/usr/bin/env bash
# Build the demo repo that demo.tape records (and demo_frames.py replays).
# Usage: scripts/demo_setup.sh DIR   -> DIR/app (the agent repo) and
#        DIR/team-skills (the upstream a skill was copied from).
set -euo pipefail
dir="${1:?usage: demo_setup.sh DIR}"
mkdir -p "$dir/app/memory" "$dir/app/.claude/skills/writing" "$dir/team-skills/writing"
cd "$dir"

{
  printf '# Project memory\n\n'
  for i in $(seq 1 177); do printf -- '- [Decision %d](decisions/d%03d.md) — one line per entry\n' "$i" "$i"; done
  printf '\n## Deploy rules\n- Never deploy on Fridays\n- Staging first, always\n\n'
  for i in $(seq 1 19); do printf -- '- [Note %d](notes/n%02d.md)\n' "$i" "$i"; done
  printf '\n## Security\n- Never commit .env files\n'
} > app/memory/MEMORY.md
printf '# Repo rules\n- Run tests before pushing\n' > app/AGENTS.md

skill='---
name: writing
description: House style for docs and release notes.
---
# Writing
- Use sentence case for headings
- Spell out numbers under ten
'
printf '%s' "$skill" > app/.claude/skills/writing/SKILL.md
printf '%s' "$skill" > team-skills/writing/SKILL.md
printf -- "- Never use 'leverage' as a verb\n" >> team-skills/writing/SKILL.md

cat > app/.ssot.yaml <<'YAML'
repos:
  team-skills:
    path: ../team-skills
vendored:
  - name: writing-skill
    file: .claude/skills/writing/SKILL.md
    upstream:
      repo: team-skills
      file: writing/SKILL.md
YAML

for r in app team-skills; do
  git -C "$r" init -q -b main
  git -C "$r" add -A
  git -C "$r" -c user.name=demo -c user.email=demo@example.invalid commit -qm init
done
