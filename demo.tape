# demo.tape — canonical vhs recording script for docs/demo.gif
#
# Regenerate with vhs (https://github.com/charmbracelet/vhs):
#     vhs demo.tape
#
# vhs runs the commands in a real shell, so the output is captured live. The
# demo repo comes from scripts/demo_setup.sh. If vhs/ttyd/ffmpeg are
# unavailable, use the Pillow fallback renderer, which replays the same
# captured output:
#     python3 scripts/render_demo.py      # -> docs/demo.gif

Output docs/demo.gif

Set Shell "bash"
Set FontSize 18
Set Width 1200
Set Height 520
Set Theme "Dracula"
Set Padding 20
Set TypingSpeed 45ms

# Build the demo repo: memory/MEMORY.md runs past Claude Code's 200-line load
# limit, and .claude/skills/writing/SKILL.md was copied from ../team-skills,
# which has since gained a rule.
Hide
Type "src=$PWD; d=$(mktemp -d); bash $src/scripts/demo_setup.sh $d; cd $d/app" Enter
Type "alias ssot_check.py='python3 $src/ssot_check.py'" Enter
Type "clear" Enter
Show

# --- Beat 1: a MEMORY.md section no session ever loads ----------------------
Type "python3 $src/ssot_check.py budget"
Enter
Sleep 4s

# --- Beat 2: a copied skill that fell behind its upstream --------------------
Type "clear" Enter
Type "python3 $src/ssot_check.py vendor --diff"
Enter
Sleep 500ms
Type "echo $?"
Enter
Sleep 3s
