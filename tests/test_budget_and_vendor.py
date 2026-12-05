"""Tests for the `budget` and `vendor` subcommands and their `check` wiring.

Every failure state has a case that must fire, and each carve-out (empty
files, fenced headings, advisory levels, CRLF, local_section) has a
must-still-fire complement.
Run: python3 -m unittest discover tests
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ssot_check as sc  # noqa: E402


def write(path, content, newline=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline=newline) as fh:
        fh.write(content)


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(io.StringIO()):
        code = sc.main(argv)
    return code, out.getvalue()


def memory(n_lines, heading_at=None):
    lines = []
    for i in range(1, n_lines + 1):
        lines.append("## Late section" if i == heading_at else f"- note {i}")
    return "\n".join(lines) + "\n"


class SimulateBudgetTests(unittest.TestCase):
    def test_fits(self):
        r = sc.simulate_budget([("a.md", memory(200))], max_lines=200)
        self.assertFalse(r["over"])
        self.assertEqual(r["total_lines"], 200)

    def test_line_limit_names_lost_heading(self):
        r = sc.simulate_budget([("a.md", memory(210, heading_at=205))],
                               max_lines=200)
        self.assertTrue(r["over"])
        self.assertEqual(r["loaded_lines"], 200)
        self.assertEqual((r["cut_file"], r["cut_line"]), ("a.md", 201))
        self.assertEqual(r["lost_lines"], 10)
        self.assertEqual(r["lost_headings"],
                         [{"file": "a.md", "line": 205,
                           "heading": "## Late section"}])

    def test_heading_before_cut_is_not_lost(self):
        r = sc.simulate_budget([("a.md", memory(210, heading_at=150))],
                               max_lines=200)
        self.assertEqual(r["lost_headings"], [])

    def test_byte_limit_binds_before_line_limit(self):
        text = ("x" * 99 + "\n") * 150  # 15,000 bytes, 150 lines
        r = sc.simulate_budget([("m.md", text)], max_lines=200,
                               max_bytes=10000)
        self.assertTrue(r["over"])
        self.assertEqual(r["reason"], "byte limit 10,000")
        self.assertEqual(r["loaded_lines"], 100)
        self.assertEqual(r["loaded_bytes"], 10000)

    def test_bytes_count_utf8_not_characters(self):
        text = "é" * 60 + "\n"  # 60 characters, 121 bytes
        self.assertTrue(sc.simulate_budget([("a", text)],
                                           max_bytes=100)["over"])
        self.assertFalse(sc.simulate_budget([("a", text)],
                                            max_bytes=121)["over"])

    def test_heading_inside_code_fence_is_not_a_section(self):
        text = memory(200) + "```\n# not a heading\n```\n# Real heading\n"
        r = sc.simulate_budget([("a.md", text)], max_lines=200)
        self.assertEqual([h["heading"] for h in r["lost_headings"]],
                         ["# Real heading"])

    def test_chain_counts_join_bytes(self):
        a, b = "a" * 10 + "\n", "b" * 10 + "\n"  # 11 bytes each
        self.assertFalse(sc.simulate_budget([("1", a), ("2", b)],
                                            max_bytes=24)["over"])
        r = sc.simulate_budget([("1", a), ("2", b)], max_bytes=23)
        self.assertTrue(r["over"])
        self.assertEqual(r["cut_file"], "2")


class BudgetCommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_presets_default_and_memory_over_fails(self):
        write(os.path.join(self.root, "mem", "MEMORY.md"),
              memory(230, heading_at=220))
        code, out = run(["budget", "--root", self.root])
        self.assertEqual(code, 1)
        self.assertIn("OVER BUDGET", out)
        self.assertIn("mem/MEMORY.md:220  ## Late section", out)

    def test_memory_within_budget_passes(self):
        write(os.path.join(self.root, "MEMORY.md"), memory(200))
        code, out = run(["budget", "--root", self.root])
        self.assertEqual(code, 0, out)

    def test_advisory_skill_warns_but_passes(self):
        write(os.path.join(self.root, "s", "SKILL.md"), memory(600))
        code, out = run(["budget", "--root", self.root])
        self.assertEqual(code, 0)
        self.assertIn("OVER RECOMMENDED SIZE", out)
        self.assertNotIn("never loaded", out)

    def test_codex_chain_combines_ancestors(self):
        write(os.path.join(self.root, "AGENTS.md"), "r" * 20000 + "\n")
        write(os.path.join(self.root, "pkg", "AGENTS.md"),
              "p" * 13000 + "\n# Package rules\n")
        code, out = run(["budget", "--root", self.root,
                         "--preset", "codex-agents", "--json"])
        self.assertEqual(code, 1)
        rows = {r["file"]: r for r in json.loads(out)["budgets"]}
        self.assertEqual(rows["AGENTS.md"]["status"], "ok")
        self.assertEqual(rows["pkg/AGENTS.md"]["status"], "over")
        self.assertEqual(rows["pkg/AGENTS.md"]["chain"],
                         ["AGENTS.md", "pkg/AGENTS.md"])
        self.assertEqual(rows["pkg/AGENTS.md"]["cut_file"], "pkg/AGENTS.md")

    def test_codex_skips_empty_ancestor(self):
        write(os.path.join(self.root, "AGENTS.md"), "\n\n")
        write(os.path.join(self.root, "pkg", "AGENTS.md"), "ok\n")
        code, out = run(["budget", "--root", self.root,
                         "--preset", "codex-agents", "--json"])
        self.assertEqual(code, 0)
        row = [r for r in json.loads(out)["budgets"]
               if r["file"] == "pkg/AGENTS.md"][0]
        self.assertEqual(row["total_bytes"], 3)

    def test_manifest_budget_replaces_presets(self):
        write(os.path.join(self.root, "MEMORY.md"), memory(230))
        write(os.path.join(self.root, "notes.md"), memory(12))
        write(os.path.join(self.root, ".ssot.yaml"),
              "budgets:\n  - file: notes.md\n    max_lines: 10\n")
        code, out = run(["budget", "--root", self.root, "--json"])
        self.assertEqual(code, 1)
        files = [r["file"] for r in json.loads(out)["budgets"]]
        self.assertEqual(files, ["notes.md"])

    def test_unknown_preset_is_config_error(self):
        code, _ = run(["budget", "--root", self.root, "--preset", "nope"])
        self.assertEqual(code, 2)

    def test_ignore_skips_file(self):
        write(os.path.join(self.root, "fixtures", "MEMORY.md"), memory(300))
        code, _ = run(["budget", "--root", self.root,
                       "--ignore", "fixtures/*"])
        self.assertEqual(code, 0)


class CodexOverrideTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def rows(self):
        code, out = run(["budget", "--root", self.root,
                         "--preset", "codex-agents", "--json"])
        return code, {r["file"]: r for r in json.loads(out)["budgets"]}

    def test_override_replaces_agents_md_in_its_directory(self):
        write(os.path.join(self.root, "AGENTS.md"), "a" * 30000 + "\n")
        write(os.path.join(self.root, "AGENTS.override.md"), "short\n")
        write(os.path.join(self.root, "pkg", "AGENTS.md"), "p" * 5000 + "\n")
        code, rows = self.rows()
        self.assertEqual(code, 0)
        self.assertEqual(sorted(rows), ["AGENTS.override.md",
                                        "pkg/AGENTS.md"])
        self.assertEqual(rows["pkg/AGENTS.md"]["chain"],
                         ["AGENTS.override.md", "pkg/AGENTS.md"])

    def test_without_override_the_big_root_file_counts(self):
        write(os.path.join(self.root, "AGENTS.md"), "a" * 30000 + "\n")
        write(os.path.join(self.root, "pkg", "AGENTS.md"), "p" * 5000 + "\n")
        code, rows = self.rows()
        self.assertEqual(code, 1)
        self.assertEqual(rows["pkg/AGENTS.md"]["status"], "over")

    def test_empty_override_falls_back_to_agents_md(self):
        write(os.path.join(self.root, "AGENTS.md"), "a" * 30000 + "\n")
        write(os.path.join(self.root, "AGENTS.override.md"), "\n")
        write(os.path.join(self.root, "pkg", "AGENTS.md"), "p" * 5000 + "\n")
        code, rows = self.rows()
        self.assertEqual(code, 1)
        self.assertEqual(rows["pkg/AGENTS.md"]["chain"],
                         ["AGENTS.md", "pkg/AGENTS.md"])


class OnDemandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def files(self):
        code, out = run(["budget", "--root", self.root,
                         "--preset", "claude-ondemand", "--json"])
        return code, {r["file"]: r for r in json.loads(out)["budgets"]}

    def test_subdirectory_claude_md_over_40k_chars_fails(self):
        # 30,000 two-byte characters: 60,000 bytes but under 40,000 chars.
        write(os.path.join(self.root, "a", "CLAUDE.md"), "é" * 30000 + "\n")
        write(os.path.join(self.root, "b", "CLAUDE.md"),
              "x" * 40000 + "\n## Late rules\n")
        code, rows = self.files()
        self.assertEqual(code, 1)
        self.assertEqual(rows["a/CLAUDE.md"]["status"], "ok")
        self.assertEqual(rows["b/CLAUDE.md"]["status"], "over")
        self.assertEqual(rows["b/CLAUDE.md"]["lost_headings"][0]["heading"],
                         "## Late rules")

    def test_root_claude_md_and_unscoped_root_rule_are_not_on_demand(self):
        big = "x" * 50000 + "\n"
        write(os.path.join(self.root, "CLAUDE.md"), big)
        write(os.path.join(self.root, ".claude", "rules", "style.md"), big)
        code, rows = self.files()
        self.assertEqual((code, rows), (0, {}))

    def test_path_scoped_root_rule_and_nested_rules_are_on_demand(self):
        big = "x" * 50000 + "\n"
        write(os.path.join(self.root, ".claude", "rules", "api.md"),
              "---\npaths:\n  - src/api/**\n---\n" + big)
        write(os.path.join(self.root, "svc", ".claude", "rules", "x.md"), big)
        write(os.path.join(self.root, "svc", "CLAUDE.local.md"), big)
        code, rows = self.files()
        self.assertEqual(code, 1)
        self.assertEqual(sorted(rows), [".claude/rules/api.md",
                                        "svc/.claude/rules/x.md",
                                        "svc/CLAUDE.local.md"])


class SkillDescriptionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, frontmatter):
        write(os.path.join(self.root, "s", "SKILL.md"),
              "---\nname: s\n" + frontmatter + "---\n# Body\n")
        code, out = run(["budget", "--root", self.root,
                         "--preset", "skill-description", "--json"])
        return code, json.loads(out)["budgets"][0]

    def test_inline_description_under_limit(self):
        code, row = self.check("description: " + "d" * 1536 + "\n")
        self.assertEqual((code, row["status"], row["total_chars"]),
                         (0, "ok", 1536))

    def test_description_plus_when_to_use_over_limit(self):
        code, row = self.check("description: " + "d" * 1000 + "\n"
                               "when_to_use: \"" + "w" * 536 + "\"\n")
        self.assertEqual((code, row["status"]), (1, "over"))
        self.assertEqual(row["total_chars"], 1537)
        self.assertEqual(row["lost_text"], "w")

    def test_folded_block_description(self):
        body = "".join("  " + "f" * 99 + "\n" for _ in range(16))
        code, row = self.check("description: >\n" + body +
                               "argument-hint: x\n")
        # 16 lines of 99, folded with single spaces: 1,599 characters.
        self.assertEqual(row["total_chars"], 1599)
        self.assertEqual(code, 1)

    def test_no_frontmatter_is_ok(self):
        write(os.path.join(self.root, "s", "SKILL.md"), "# No frontmatter\n")
        code, out = run(["budget", "--root", self.root,
                         "--preset", "skill-description", "--json"])
        self.assertEqual(code, 0)


class ValidateTests(unittest.TestCase):
    def test_budgets_only_manifest_is_valid(self):
        m = sc.parse_manifest("budgets:\n  - file: a.md\n    max_lines: 5\n")
        self.assertEqual(sc.validate_manifest(m), [])

    def test_empty_manifest_still_needs_something(self):
        m = sc.parse_manifest("ignore_paths:\n  - x\n")
        self.assertTrue(any("facts" in e for e in sc.validate_manifest(m)))

    def test_budget_errors(self):
        errs = sc.validate_budgets([{"file": "a"}, {"max_lines": "0"},
                                    {"file": "a", "max_bytes": "9",
                                     "level": "loud", "combne": "x"}])
        text = " | ".join(errs)
        self.assertIn("give max_lines, max_bytes or max_chars", text)
        self.assertIn("'file' (a path or glob, or a list of them) is "
                      "required", text)
        self.assertIn("max_lines must be a positive integer", text)
        self.assertIn("level 'loud'", text)
        self.assertIn("did you mean 'combine'", text)

    def test_vendored_errors(self):
        errs = sc.validate_vendored(
            [{"file": "a"},
             {"file": "b", "upstream": {"file": "x", "repo": "ghost"}},
             {"file": "c", "sha256": "abc"}], repo_names={"real"})
        text = " | ".join(errs)
        self.assertIn("give 'upstream', 'sha256' or both", text)
        self.assertIn("repo 'ghost' is not declared", text)
        self.assertIn("sha256 must be 64 hex characters", text)


class VendorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "consumer")
        self.up = os.path.join(self.tmp.name, "upstream")
        write(os.path.join(self.up, "SKILL.md"), "# Skill\nv2 rules\n")
        os.makedirs(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def manifest(self, extra=""):
        write(os.path.join(self.root, ".ssot.yaml"),
              "repos:\n  up:\n    path: ../upstream\n"
              "vendored:\n  - name: skill\n    file: skills/SKILL.md\n"
              "    upstream:\n      repo: up\n      file: SKILL.md\n" + extra)
        return os.path.join(self.root, ".ssot.yaml")

    def vendor(self, *extra):
        code, out = run(["vendor", "-f", self.manifest(*extra), "--json"])
        return code, json.loads(out)["vendored"][0]

    def test_in_sync(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv2 rules\n")
        code, row = self.vendor()
        self.assertEqual((code, row["status"]), (0, "in_sync"))

    def test_crlf_copy_is_in_sync(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv2 rules\n", newline="\r\n")
        code, row = self.vendor()
        self.assertEqual((code, row["status"]), (0, "in_sync"))

    def test_upstream_moved_is_stale(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv1 rules\n")
        code, row = self.vendor()
        self.assertEqual((code, row["status"]), (1, "stale"))
        self.assertEqual((row["added"], row["removed"]), (1, 1))

    def test_pinned_copy_edited_locally(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv1 rules\n")
        pin = sc._sha("# Skill\nv0 rules\n")
        code, row = self.vendor(f"    sha256: {pin}\n")
        self.assertEqual((code, row["status"]), (1, "edited"))

    def test_pin_matches_but_upstream_moved_is_stale(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv1 rules\n")
        code, row = self.vendor(f"    sha256: {sc._sha('# Skill' + chr(10) + 'v1 rules' + chr(10))}\n")
        self.assertEqual((code, row["status"]), (1, "stale"))

    def test_local_section_is_ignored(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv2 rules\n<!-- local -->\nmy additions\n")
        code, row = self.vendor('    local_section: "<!-- local -->"\n')
        self.assertEqual((code, row["status"]), (0, "in_sync"))

    def test_local_section_does_not_hide_upstream_drift(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv1 rules\n<!-- local -->\nmy additions\n")
        code, row = self.vendor('    local_section: "<!-- local -->"\n')
        self.assertEqual((code, row["status"]), (1, "stale"))

    def test_missing_copy(self):
        code, row = self.vendor()
        self.assertEqual((code, row["status"]), (1, "missing"))

    def test_missing_upstream_repo_is_unverified(self):
        write(os.path.join(self.root, "skills", "SKILL.md"), "x\n")
        os.rename(self.up, self.up + "-gone")
        code, row = self.vendor()
        self.assertEqual((code, row["status"]), (1, "unverified"))

    def test_sibling_path_upstream_uses_cross_repo_read(self):
        # An upstream given as a sibling path (no `repo:`) goes through the
        # cross-repo reader like a named repo. "local (not a git repo)" is the
        # label only that reader's --fetch branch produces; the plain local
        # read says "local". (Fetching from a real remote is covered by the
        # cross-repo fact tests, which share _read_cross_repo.)
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv2 rules\n")
        write(os.path.join(self.root, ".ssot.yaml"),
              "vendored:\n  - name: skill\n    file: skills/SKILL.md\n"
              "    upstream:\n      file: ../upstream/SKILL.md\n")
        code, out = run(["vendor", "-f", os.path.join(self.root, ".ssot.yaml"),
                         "--fetch", "--json"])
        row = json.loads(out)["vendored"][0]
        self.assertEqual((code, row["status"]), (0, "in_sync"))
        self.assertEqual(row["source"], "local (not a git repo)")

    def test_check_runs_vendored_and_budgets(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv1 rules\n")
        mpath = self.manifest("budgets:\n  - file: skills/SKILL.md\n"
                              "    max_lines: 1\n")
        code, out = run(["check", "-f", mpath, "--json"])
        result = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(result["vendored"]["summary"]["stale"], 1)
        self.assertEqual(result["budgets"]["summary"]["over"], 1)

    def test_check_passes_when_vendored_in_sync(self):
        write(os.path.join(self.root, "skills", "SKILL.md"),
              "# Skill\nv2 rules\n")
        code, out = run(["check", "-f", self.manifest()])
        self.assertEqual(code, 0, out)
        self.assertIn("1 in sync", out)


if __name__ == "__main__":
    unittest.main()
