# Changelog

All notable changes to ssot-check are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and the project uses
[semantic versioning](https://semver.org/).

## Unreleased

### Added

- **`budget`**: simulates the load limits agent runtimes apply to instruction
  files and lists the Markdown sections past the cut, the instructions no
  session sees. Built-in presets for Claude Code `MEMORY.md` (200 lines or
  25KB), Codex's `AGENTS.md` chain (32 KiB `project_doc_max_bytes`), and the
  advisory `CLAUDE.md` (200 lines) and `SKILL.md` (500 lines) sizes. Needs no
  manifest; a manifest `budgets:` list declares custom limits, including
  `combine: ancestors` and advisory `level: warn`.
  Also `claude-ondemand` (subdirectory `CLAUDE.md` and rules files, 40,000
  characters), Codex's per-directory `AGENTS.override.md` precedence, and
  `skill-description` (description + `when_to_use` truncated at 1,536
  characters in the skill listing). Every preset quotes its runtime's docs,
  checked 2026-12-05. Budget keys `max_chars`, `exclude`, `part`, and a list
  for `file`.
- **`vendor`**: checks files copied in from another repo (skills, prompts,
  configs) against their upstream through a manifest `vendored:` list, and
  against an optional sha256 pin, reporting each copy as in sync, `stale`
  (upstream moved), `edited` (changed locally), missing or unverified.
  `local_section` excludes a local tail; `--diff`, `--print-sha` and `--fetch`
  are supported. Newlines are normalized, so CRLF checkouts are not drift.
- `check` runs a manifest's `budgets:` and `vendored:` entries when it declares
  them, and a manifest may now declare only those (`facts` is no longer
  required when either is present). The JSON schema covers both sections.

### Changed

- **Renamed to context-drift** (repository, plugin, skill, GitHub Action
  display name and docs). Compatible by design: `ssot_check.py`, the
  `.ssot.yaml` manifest, the `SSOT_*` environment variables, the CLI's output
  and the `ssot-check` / `ssot-check-validate` pre-commit hook ids keep their
  names; `context-drift` and `context-drift-validate` are new hook aliases.
  GitHub redirects the old repository URL. Plugin users reinstall as
  `context-drift@context-drift`.
- README and skill repositioned around agent instruction files: fact drift,
  stale copied skills, and content past the load limit.
- New demo GIF (`budget` finding a `MEMORY.md` section past the load limit,
  then `vendor` finding a stale copied skill), recorded from real output.
  `scripts/demo_setup.sh` builds the demo repo for `demo.tape`. The social
  preview card shows the same and drops its stale "45 tests" line.

## [0.3.1] — 2026-11-24

### Security

- `fix --write` no longer rewrites a local copy whose path is a symlink to a
  file outside the repo. Glob matches were already resolved and kept inside the
  root, but a literal copy path was written through the symlink. Such a copy is
  now refused as **resolves outside the repo (symlink)**, and the file it
  points to is left alone.

## [0.3.0] — 2026-11-24

### Added

- **`check --strict`** (and the Action's `strict` input) exits `1` when a
  locator's pattern matches more than once. `check` reads the first match, so
  a later matching line can take a locator over; strict mode makes that a
  failure instead of a note.

### Fixed

- An ambiguous copy locator is now counted in `summary.warnings` and shown in
  the text report under **AMBIGUOUS LOCATORS**, with the summary line ending
  `N ambiguous`. Before, only a canonical's ambiguity was counted, and neither
  appeared in the text report, so the README's statement that `check` reports
  an ambiguous pattern held only for `--json` canonicals.

## [0.2.0] — 2026-11-18

The project is no longer in maintenance mode; new features are being added.

### Added

- **Guards.** A fact may carry a `guard` that scans the repo's prose for its
  value on lines that contain an anchor word. `superseded` values still present
  are reported as **STALE VALUE**; with `restated: true`, the current value
  (the canonical's value plus `also_current` spellings) outside the canonical
  and declared copies is reported as **RESTATED**. `paths`, `exempt` and a
  top-level `guard_skip_marker` set the scope. A guarded fact may have no
  `copies`. Values match as whole numbers (`77K` never matches `177K`) and
  anchors as whole words. Both findings exit `1`.
- **Named repos.** A top-level `repos:` map and a `repo:` key on any locator
  replace hardcoded `../sibling` paths. Names resolve from `--repo NAME=PATH`,
  `$SSOT_REPO_<NAME>`, `$SSOT_REPOS_DIR/<name>`, then the manifest's `path`
  (default `../<name>`); explicit overrides never fall back. A repo found
  nowhere is reported as **REPO NOT FOUND** with every location tried, instead
  of as a moved canonical or an unverified copy. Exits `1`.
- `check --json` includes a `repos` block showing how each name resolved.
- **JSON locators.** A canonical or copy may give `json: a.b.0.c` instead of
  `pattern`, reading a scalar from a JSON file; a final `#` segment reads the
  length of a list or object (`episodes.#`). A missing path reports where it
  stopped.
- **Floors.** A copy with `relation: floor` passes when at or below the
  canonical and, with `max_gap_pct`, within that percentage of it. Floors may
  use `K`/`M`/`B` suffixes. Reported as **DRIFTED (floor overstates)** or
  **DRIFTED (floor lagging)**.
- **`fix` subcommand.** Rewrites drifted local copies with their canonical
  value, written in the copy's format (separators, currency symbol, decimals,
  `v` prefix, trailing `+`). Prints a diff unless `--write`, then re-checks.
  Refuses, with a reason, copies in other repos, floors, rounded and JSON
  copies, dates, canonical suspects, and ambiguous or overlapping matches.
  The only command that edits files.
- **`fleet` subcommand.** Checks several repos, each with its own manifest and
  root, and gives one report and one exit code (`2` for any invalid
  manifest, `1` for any problems or missing repo directory, else `0`). Repos
  come from the command line or a fleet file; a repo without a `.ssot.yaml`
  is skipped, but a manifest the fleet file names must exist, a fleet file
  with an unknown key is an error, and a run in which every repo was skipped
  exits `2`.
- **`pointers` subcommand.** Finds every pointer marker (default `⏳`) in the
  repo's prose and checks that its target exists, resolving from the repo
  root, the pointing file's directory, or another repo (`~/repo/path`,
  `repo:path`, `repo/path`, or a repo name before the target). **MISSING** and
  **REPO NOT FOUND** exit `1`; a marker with no target is **MALFORMED**,
  advisory unless `--strict`. Markers in code, placeholder targets and URLs
  are skipped; the manifest's `ignore_paths` and `guard_skip_marker` apply.
- Automatic releases: merging a version bump to `main` tags `vX.Y.Z` and
  publishes the GitHub release from its changelog section
  (`.github/workflows/release.yml`, decisions in `scripts/release_meta.py`).
- **pre-commit hooks.** `.pre-commit-hooks.yaml` defines `ssot-check` (runs
  `check` on every commit) and `ssot-check-validate` (runs `validate` when
  `.ssot.yaml` changes). Both run the stdlib script; nothing is installed.

### Changed

- **The manifest parser rejects YAML it cannot read correctly.** Unquoted
  flow collections (`{a: 1}`, `[a, b]`), anchors and aliases (`&x`, `*x`),
  tags (`!!str`) and a sequence item on its key's line used to be read as
  plain strings, which silently changed their meaning. They now fail with
  the line number and the fix. An unquoted regex that is entirely
  bracketed, such as `[abc]`, must now be quoted, as in real YAML. So must
  an unquoted value that starts with `*`, `&` or `!`: a glob such as
  `- *.lock` in `ignore_paths` or `exempt`, `file: *.md`, or a negated
  `!vendor/**`. Real YAML reads those as an alias, an anchor or a tag; write
  `- '*.lock'`. The empty forms `[]` and `{}` now parse as an empty list and
  mapping.

### Fixed

- **Cross-repo reads ignore the sibling repo's config-driven commands.** git
  runs with the system config off, fsmonitor, hooks and automatic maintenance
  disabled, and the repo's filter and diff drivers blanked. A checkout whose only
  changes are to filtered files is labelled "possibly dirty".
- **Copy globs don't follow a symlink out of the repo.** Such a match is a
  stale manifest entry. `fix` and `discover` skip it, and in-repo symlinks
  still work.
- **`discover` no longer stalls on long digit/comma runs or long whitespace
  runs.** A 20 KB `data-points="1,1,1,…"` attribute took about 30 s, and a unit
  noun followed by 20 K spaces took about 2 s; both now finish in milliseconds.
  A count now starts only at the head of a digit run, so a mid-token tail such
  as the `000 users` in `a1,000 users` is no longer proposed (#25).
- `hooks/pre-commit` no longer passes quietly in strict mode. With
  `SSOT_STRICT=1`, a missing CLI or an `SSOT_MANIFEST` that does not exist
  aborts the commit (exit 2), and a manifest error is reported as one rather
  than as drift. Non-strict behaviour is unchanged (#26).

## [0.1.4] — 2026-11-16

### Fixed

- Discovery no longer proposes conventional `127.0.0.1` loopback examples as
  copied versions. Explicit version labels/prefixes and other four-part
  versions still produce candidates; registered address checks still detect
  drift. Covered by regression and complementary detection controls.

### Added

- Square plugin logo and composer icon in `assets/icon.png`, referenced from
  `.codex-plugin/plugin.json` for marketplace uploads.
- Claude Code plugin manifest in `.claude-plugin/plugin.json` and a
  repository-local marketplace in `.claude-plugin/marketplace.json`, so
  `/plugin marketplace add conorbronsdon/ssot-check` installs the skill. The
  manifest version is a checked copy of `release-version`.
- [Privacy policy](docs/privacy.md) describing local processing, host and Git
  provider boundaries, retention, and user controls.

### Changed

- Marketplace subtitle shortened to the portal's 30-character limit; listing
  metadata includes the website, privacy policy, and starter prompts.
- README marks the project as in maintenance mode: stable, receiving security
  fixes, with no new features planned.

## [0.1.3] — 2026-09-08

### Added

- Manifest-aware discovery via `discover --manifest PATH --untracked-only`,
  which suppresses occurrences already represented by a curated manifest.
- Advisory GitHub Actions annotations for uncovered discovery candidates, and
  an opt-in `discover: warn` Action input. Discovery findings never fail a
  build — reported candidates exit `0` — and deterministic `check` remains the
  gate.
- A repository `.ssot.yaml` and CI self-check so ssot-check verifies its own
  release metadata and discovery coverage.
- Agent-level pointer audit for disconnected setup guides, cross-repo ownership,
  stale worktrees and configuration-versus-access evidence. Includes a fictional
  broken-route case and a no-change control for independent behavioral evaluation.
- Pointer-mode discovery in the Codex adapter and full-package install guidance.

### Changed

- **Breaking (Action):** the `root` input now defaults to empty, so an omitted
  `root` lets the CLI infer the manifest's directory — matching the input's
  long-documented default and the behavior of `check`/`explain`. Previously the
  Action always passed `--root .`. If your manifest is not at the repository
  root and its `file:` paths are relative to that root, set `root: .`
  explicitly to keep the old behavior; without it `check` reports
  `CANONICAL MOVED` and fails the build.
- **`check`, `explain` and discovery now report the line of the captured
  value** rather than the line the match started on. These differ only when a
  pattern spans lines, where the reported location moves from the pattern's
  first line to the value's. The reported `file:line` appears in the text
  report and in `--json`.
- The skill now distinguishes audit-only requests from explicitly authorized
  fixes, preserving scope without asking again for an already-approved edit.
  CLI commands and their opt-in `--fetch` boundary are unchanged.
- `discover --root` now defaults to the manifest's directory, matching `check`
  and `explain`, instead of the working directory.
- An explicitly passed `discover --manifest` that is missing, unparseable or
  schema-invalid is now a configuration error (exit `2`). Previously `discover`
  swallowed it and silently dropped the manifest's `ignore_paths`.
- `discover --github-annotations` now requires `--untracked-only`, since its
  annotation text asserts that an occurrence is untracked.

### Fixed

- CLI, Codex plugin, README Action example and changelog release versions now
  agree. The published v0.1.2 tag is preserved rather than rewritten.
- Manifest-aware discovery now matches physical capture spans rather than
  inferred line/value identities. This suppresses tracked multiline and
  display-normalized values while preserving genuinely untracked repetitions
  on the same line.
- GitHub annotations are relative to the runner workspace (`GITHUB_WORKSPACE`,
  falling back to the working directory) when discovery scans a nested root.
  They previously carried scan-root-relative paths, which GitHub could not
  resolve to a file in the checkout.
- Plain discovery continues to honor valid `ignore_paths` from an auto-loaded
  draft manifest even before that manifest has a complete `facts` section.
- `--github-annotations` can no longer be used without `--untracked-only`, so
  the coverage claim in an annotation is always backed by a coverage pass.
- `discover --untracked-only` warns on stderr when no manifest locator resolves
  under the scanned root, so a misconfigured root is distinguishable from a
  repository with nothing curated.

## [0.1.2] — 2026-09-02

### Added

- Initial GitHub Actions Marketplace release of the dependency-free composite
  Action, with manifest, root, fetch and JSON inputs.

## [0.1.1] — 2026-08-03

No behavior change to `--fetch`. This release fixes documentation that
described the tool's write surface inaccurately, plus one ref-resolution bug.

### Fixed

- **Docs claimed a read-only guarantee the tool doesn't make.** `SKILL.md` said
  "All commands are read-only", `--fetch`'s own help said "read-only; never
  pulls", and the call site carried a `# read-only; safe` comment — while
  `--fetch` runs `git fetch` in the sibling repo, which makes a network call and
  updates that repo's remote-tracking refs and `FETCH_HEAD`. The flag's behavior
  is correct and off by default; the sentences describing it were wrong. They
  now state the boundary precisely: no file is ever written and no working tree,
  index, `HEAD`, or local branch is ever moved, and `--fetch` is the one opt-in
  exception. Same correction in the README, `.ssot.example.yaml`, and
  `action.yml`.
- **`origin/HEAD` was assumed to exist.** `git clone` writes
  `refs/remotes/origin/HEAD`, but `git remote add` + `git fetch` does not.
  Hardcoding it made `--fetch` fail against that repo shape and report
  UNVERIFIED even though a usable `origin/main` was present. The ref is now
  resolved (`branch@{upstream}`, else `origin/HEAD`) and verified to exist
  before use.

### Added

- Cross-repo values carry their ref and tip date — `remote origin/main @
  2026-07-28`. When the fetch itself fails (offline, auth, no remote), the value
  still comes from refs on disk and is labelled `fetch failed; local mirror may
  be stale`, so a stale mirror can't be mistaken for a fresh one.
- Tests pinning the write boundary in both directions: no `git fetch` runs
  without the flag (and no `FETCH_HEAD` appears), a `git fetch` does run with
  it, and in neither case does any pull/rebase/merge/checkout/reset run or the
  sibling's `HEAD` and working tree move. Plus: `--fetch` reads the remote ref
  rather than a drifted working tree, a sibling with no remote-tracking ref
  reports UNVERIFIED, and `--fetch`'s help text names the write.

## [0.1.0] — 2026-07-13

Initial release. The tool-backed graduation of the `ssot-check` skill: a
deterministic, stdlib-only CLI with a skill wrapper, a pre-commit hook, and a
GitHub Action.

### Added

- `ssot_check.py` — single-file CLI (Python 3.9+, standard library only):
  - `check` (default) — extract each fact's canonical value via a one-capture-
    group regex and compare every copy. Exit `0` in sync, `1` drift/staleness,
    `2` manifest/config error. `--json` for machine-readable output. `--fetch`
    to compare cross-repo copies against their remote ref (read-only).
  - `validate` — structural manifest check with line-context errors.
  - `discover` — heuristic proposal mode that scans prose for drift-prone values
    (repeated distinctive numbers, `$` amounts, percentages, x.y.z versions,
    "as of/currently/over N" phrasing). Never writes the manifest.
  - `explain NAME` — show a fact's canonical value and all copies.
  - Per-fact `type` (string|integer|currency|semver|date) with normalization,
    `monotonic` canonical-suspect direction hint, `freshness` (git last-edit
    age), `ignore_paths` globs, globbed copy paths, per-copy `rounding`
    transforms, and read-only cross-repo copy handling.
  - A small, tested YAML-subset parser (no third-party dependencies).
- `schema/ssot.schema.json` — formal JSON Schema for the manifest.
- `SKILL.md` — thin skill wrapper for AI-assisted discovery and check
  interpretation (model-invocable; the CLI is read-only, manifest writes are
  human-gated).
- `.ssot.example.yaml` — annotated manifest template.
- `hooks/pre-commit` — sample hook (soft-fail by default, hard-fail with
  `SSOT_STRICT=1`).
- `action.yml` — composite GitHub Action that fails a build on drift.
- `tests/` — stdlib `unittest` suite (parser, normalization, extraction, drift
  detection, exit codes, discover heuristics) with fixtures.
- `.github/workflows/test.yml` — CI running the suite on push and PR.

[0.2.0]: https://github.com/conorbronsdon/ssot-check/releases/tag/v0.2.0
[0.1.4]: https://github.com/conorbronsdon/ssot-check/releases/tag/v0.1.4
[0.1.3]: https://github.com/conorbronsdon/ssot-check/releases/tag/v0.1.3
[0.1.2]: https://github.com/conorbronsdon/ssot-check/releases/tag/v0.1.2
[0.1.1]: https://github.com/conorbronsdon/ssot-check/releases/tag/v0.1.1
[0.1.0]: https://github.com/conorbronsdon/ssot-check/releases/tag/v0.1.0
