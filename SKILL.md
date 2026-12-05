---
name: context-drift
description: Audit documentation and agent instruction files for copied-fact drift, stale vendored skills, content past a runtime's load limit, missing SSOT pointers, and disconnected setup guides. Use for stale facts, MEMORY.md/AGENTS.md/CLAUDE.md size, copied skills, orphaned handoffs, unclear ownership, or an SSOT manifest.
argument-hint: "[discover|check|explain <fact>|pointers|budget|vendor]"
---

# Context Drift

Audit both ways documentation loses its source of truth: copied values drift,
and useful source documents become disconnected from the places readers start.
Use the mode that matches the request. Do not invent a numeric manifest for a
routing problem.

## Choose a mode

Use the mode named in the invocation (`$ARGUMENTS` in Claude), or infer it from
the user's task when no mode was supplied.

- **check** (default for a fact-drift request): compare the existing manifest's
  canonical values and copies with the CLI.
- **discover**: propose drift-prone facts for a new or expanded manifest.
- **explain NAME**: inspect one fact's canonical value and copies.
- **pointers**: trace documentation ownership and access routes using
  [the pointer audit](references/pointer-audit.md). This is an agent workflow.
  Use it even when there are no copied numbers. Start it by running
  `python3 "$SKILL_DIR/ssot_check.py" pointers --root "$TARGET_REPO"`, which
  deterministically reports marked pointers (`⏳ what: \`file\``) whose
  target is MISSING or whose repo is not checked out. A clean run covers only
  that; the route, ownership and access questions remain yours.
- **budget**: find agent instructions a runtime never loads. Run
  `python3 "$SKILL_DIR/ssot_check.py" budget --root "$TARGET_REPO"` (no
  manifest needed). For each file over a limit, report the sections past the
  cut and propose moving them above it, into a linked file, or out. For a
  `skill-description` failure, propose a shorter description that keeps the
  trigger phrases. Over a `warn` budget is advisory; say so rather than
  treating it as a failure.
- **vendor**: compare copied-in files (skills, prompts, configs) with their
  upstream, using the manifest's `vendored:` list. `stale` means upstream moved:
  propose re-syncing. `edited` means the copy was changed locally: ask whether
  the change belongs upstream or under a `local_section` before overwriting it.

The CLI performs deterministic extraction and comparison. It does not check
whether a reader can find a setup guide, whether a linked service works, or
whether an integration is configured in another checkout. A green fact check
establishes none of those things. A mixed request can need both modes.

## Execution and authorization

The CLI never edits manifests, canonicals, or other repos. It has two opt-in
mutations. `fix --write` rewrites drifted local copies with their canonical
value (`fix` without `--write` only prints the diff). `check --fetch` /
`explain --fetch` runs `git fetch` in sibling repos and updates their
remote-tracking refs, `FETCH_HEAD`, and object store; it does not pull,
rebase, reset, or move their working trees or local branches.

For an audit-only request, `fix` (no `--write`) is a useful way to show the
proposed edits. Use `--write` only when the user asked for fixes, then read
the diff and its NOT FIXED list: every refusal (a floor, a canonical suspect,
another repo, an ambiguous pattern) needs judgment, not a retry.

For an audit-only request, report proposed fixes. When the user explicitly asks
to fix the docs or manifest, apply reviewable edits within that authorized scope
using the normal editing workflow; do not ask again for the same permission.
Keep changes in each owning repo, preserve unrelated work, and verify the diff.
Authorization to repair docs does not authorize credential rotation, permission
changes, messages, deployments, or changes in additional repos outside the task.

Resolve `ssot_check.py` relative to this skill's installed directory. In Claude,
`${CLAUDE_SKILL_DIR}` can provide that directory; other runtimes should use the
actual skill path. Run against the user's target repo, not the installation.
Do not edit an installed skill when its maintained source repo is available.
For the shell examples, set `SKILL_DIR` and `TARGET_REPO` to those resolved
absolute paths. Use the requested manifest path if it differs from `.ssot.yaml`.

## Discover

1. Read an existing `.ssot.yaml` before proposing additions. Preserve its curated
   scope; do not replace it with discovery output. If there is no manifest, start
   with the user's requested surfaces.
2. If the repo has a valid manifest, run
   `python3 "$SKILL_DIR/ssot_check.py" discover --root "$TARGET_REPO" --manifest "$TARGET_REPO/.ssot.yaml" --untracked-only`
   so already-curated occurrences are suppressed. Without a manifest, omit the
   last two options. Discovery scans prose for repeated numbers, amounts,
   percentages, versions and freshness wording. Its findings are heuristic and
   it writes nothing; use `check`, not discovery, as a deterministic gate.
   Reported candidates exit `0`, but exit `2` is a configuration error — a
   missing or invalid manifest — and means the scan established nothing, not
   that the repo is clean. A "no manifest locator resolved" warning on stderr
   means the manifest's paths did not resolve under `--root`; fix that before
   reading any candidate as real.
3. Curate the findings. Use the source named by the repo's contract or owner
   documentation, then inspect the actual source. A marketing copy is not
   canonical unless ownership was explicitly delegated to it. Do not treat
   historical snapshots, goals, rounded summaries, or intentionally simplified
   downstream material as exact copies.
4. Draft a fact with `name`, `canonical` (`file`, one-capture-group `pattern`),
   `copies`, `type`, and a useful `note`. See the [manifest reference](README.md)
   and [example](.ssot.example.yaml). Explain any intentional rounding.
   - A copy in another repo uses `repo: NAME` (declared under top-level
     `repos:`) rather than a `../NAME/...` path, so the manifest works wherever
     the repos are cloned.
   - When a value should live in one place and other files should point to it,
     or when an old value keeps resurfacing, add a `guard`: `anchors`, the
     `superseded` values, and `restated: true` if every undeclared mention of
     the current value is a defect. Anchors must be words that appear on the
     same line as the value; choose them from the real occurrences.
   - For a value in a JSON file, use `json: key.path` (a final `#` is a
     length) instead of a regex.
   - A rounded-down marketing figure ("80+ episodes") is a copy with
     `relation: floor` and a `max_gap_pct`, not an excluded fact. Rounding a
     script applies is `rounding`, not `floor`.
5. Apply the authorization rule above, then validate and check the manifest.

## Check and explain

```sh
python3 "$SKILL_DIR/ssot_check.py" check --manifest "$TARGET_REPO/.ssot.yaml" --root "$TARGET_REPO"
python3 "$SKILL_DIR/ssot_check.py" explain FACT --manifest "$TARGET_REPO/.ssot.yaml" --root "$TARGET_REPO"
```

`--json` produces machine-readable output. For `check`, exit `0` means tracked
facts match, `1` means drift or staleness, and `2` means a manifest/configuration
error. `explain` returns `0` for an existing valid fact even when its copies
drift; use `check` as a gate. `--root` resolves file paths; `--manifest` selects
the manifest independently of the shell working directory.
Without `--fetch`, cross-repo reads describe the local working trees. With it,
reads use the selected remote-tracking ref. Neither is automatically proof of a
fresh default branch: inspect the reported checkout/ref and fetch result.

Interpret the result before editing:

- **DRIFTED:** show the canonical and copy locations. For a monotonic count,
  `canonical suspect` means the higher copy may be fresher; verify before
  regressing it.
- **CANONICAL MOVED / STALE MANIFEST ENTRY:** inspect whether the source moved
  or the extraction rule became stale. Repair the locator, not a guessed value.
- **STALE CANONICAL:** report the freshness threshold and owner; a date alone
  does not establish that the fact is wrong.
- **REPO NOT FOUND:** a named repo is not checked out where the run looked; the
  report lists each location. Say which facts went unchecked. Do not clone or
  re-point a repo to make the check pass unless the user asked for that.
- **STALE VALUE:** a superseded value is still asserted. Before editing, confirm
  the file is not a dated record whose old value is correct history; if it is,
  propose an `exempt` entry or the manifest's `guard_skip_marker` instead.
- **RESTATED:** the current value appears outside the canonical and declared
  copies. Either replace it with a pointer to the owner, or, if the copy must
  carry the literal value (published copy, a pitch), declare it under `copies`
  so it is compared from then on. Do not do both.
- **UNVERIFIED:** state what could not be read or established. A failed fetch
  can leave stale refs on disk. Do not silently treat them as fresh evidence.

Read actual files, make authorized fixes in their owning repos, and re-run the
relevant checks. State what the check covers and what remains unverified.

## Resources

- [Pointer audit](references/pointer-audit.md): entry points, owners, worktrees,
  credential-location metadata, redirects and verification boundaries.
- [README](README.md): CLI, YAML subset, install and hook/Action usage.
- [Schema](schema/ssot.schema.json) and [example manifest](.ssot.example.yaml).
