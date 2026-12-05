# Frame spec for the context-drift demo GIF.
# Rendered by scripts/render_demo.py (canonical path: demo.tape via vhs).
#
# Output shown is REAL: captured from ssot_check.py run against a small demo
# repo built in a temp dir (demo.tape builds the same one). Beat 1: `budget`
# finds a MEMORY.md section past Claude Code's 200-line load limit. Beat 2:
# `vendor` finds a copied skill that fell behind its upstream. Both exit 1.
# Long lines are trimmed to fit the frame; nothing else is edited.

TITLE = "context-drift — keep the files your agents read true"

FRAMES = [
    ("out", [
        [("# An agent repo: memory/MEMORY.md, AGENTS.md, and a skill copied in from", "dim")],
        [("# the team's shared skills repo. Everything looks fine.", "dim")],
    ], 1800),

    ("cmd", "python3 ssot_check.py budget"),
    ("out", [
        "",
        [("SSOT BUDGETS — 4 file(s) checked", "cyan")],
        "",
        [("OVER BUDGET (content is dropped) (1):", "red")],
        [("  - memory/MEMORY.md [claude-memory]: 206 lines; hits the line limit 200", "fg")],
        [("      last loaded: 200 lines; cut at ", "dim"), ("memory/MEMORY.md:201", "cyan")],
        [("      sections past the cut (never loaded):", "fg")],
        [("        memory/MEMORY.md:205  ", "cyan"), ("## Security", "red")],
        "",
        [("3 within budget, ", "fg"), ("1 over a hard limit.", "red")],
    ], 3200),
    ("out", [
        "",
        [("# Every Claude Code session starts without the security rules.", "dim")],
    ], 2600),

    ("clear",),
    ("out", [
        [("# The shared writing skill gained a rule upstream. Our copy didn't.", "dim")],
    ], 1500),
    ("cmd", "python3 ssot_check.py vendor --diff"),
    ("out", [
        "",
        [("SSOT VENDORED — 1 copied file(s)", "cyan")],
        "",
        [("STALE (upstream moved) (1):", "red")],
        [("  - writing-skill: .claude/skills/writing/SKILL.md", "fg")],
        [("      vs team-skills:writing/SKILL.md (+1/-0 lines)", "fg")],
        [("      upstream changed since this copy was taken", "dim")],
        [("      @@ -7,0 +8 @@", "dim")],
        [("      +- Never use 'leverage' as a verb", "green")],
        "",
        [("0 in sync, ", "fg"), ("1 stale.", "red")],
    ], 2600),
    ("out", [
        "",
        [("$ echo $?  ", "dim"), ("1", "red"), ("   # fails the pre-commit hook / CI", "dim")],
    ], 2800),
]
