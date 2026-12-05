---
name: context-drift
license: MIT
description: Audit copied facts, stale vendored skills, agent instructions past a runtime's load limit, missing SSOT pointers, and disconnected setup guides. Use for documentation drift, MEMORY.md/AGENTS.md size, copied skills, cross-repo ownership, or an SSOT manifest.
---

# Context Drift

Read [the canonical skill](../../SKILL.md) completely before acting.
Resolve its resource links from the plugin root (two directories above this
file), not from the user's working directory. Keep the user's target repository
as the working directory; do not modify the installed plugin.

Where those instructions refer to the skill's installed directory, use the
plugin root in both Codex and Claude Code; a skill-directory variable set for
this adapter points here, not at the root. Use the absolute path to the root's
`ssot_check.py`, with a Python 3 interpreter. Preserve the approval
boundary for edits and the opt-in boundary for `--fetch`. The `pointers` mode is
an agent workflow: start it with the root's `ssot_check.py pointers` subcommand,
which only checks that marked pointer targets exist, then follow its reference
from the plugin root for the rest.
