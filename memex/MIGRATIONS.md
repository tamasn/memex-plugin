# Memex pattern — versions & migrations

The pattern is versioned with **semver**. Each spoke records the version it was built/upgraded to
in `.memex/version`. `memex-generalize` bumps the version here when it folds a change into
canonical; `memex-upgrade` reads a spoke's stamp and applies the entries newer than it.

## Semver semantics

- **MAJOR** — breaking layout/behavior that requires migrating existing spokes (rename; relocating
  or renaming a required file; frontmatter-schema change; changed routing contract). `memex-upgrade`
  **must** apply the listed steps, including re-syncing `ARCHITECTURE.md`.
- **MINOR** — additive construct that new spokes get and existing spokes may adopt optionally (a
  new optional node type, an additive conduct default, a new optional convention). `memex-upgrade`
  **offers** adoption; the spoke records adopted MINORs in `.memex/version`.
- **PATCH** — wording/clarification with no structural effect. Invisible to `memex-upgrade`; no
  entry required here.

Only MAJOR and MINOR appear below.

### External dependencies

A version-log entry may declare **External dependencies:** — per-machine files, directories, or
binaries the construct needs that git does not provide (see DESIGN.md, "External dependencies").
When present, `memex-upgrade` verifies (and offers to provision) that dependency even when the
spoke is already at `TO` — this state lives per working-copy, not per
repo-version, so a spoke already at `TO` may still be missing it on a machine that has never
provisioned it. It checks the dependencies of every MAJOR entry up to `TO` and of each adopted
MINOR, skipping one a later entry declares no longer needed and one that belongs to an optional
construct the spoke does not have.

### Standing steps

An upgrade step that ends "Repeat this step on every future upgrade run" is a **standing step**.
`memex-upgrade` runs it when its entry is applied and again on later runs, current or not,
for every entry the spoke already has: each MAJOR at or below the spoke's version, and each
adopted MINOR. It skips a standing step in a spoke that lacks what the step refreshes; a step that
states its own condition, such as 3.0.0 step 4a, follows that condition instead. A standing step
must be safe to run unconditionally (an overwrite of files a spoke never edits, for example),
because it needs no go-ahead for what it does, though it may ask the user a question.

## Version log

### 3.6.0 — `sync-raw-docs` syncs only the store  (MINOR)
Source: DECISIONS.md D40 · decided by the pattern's author on 2026-12-07.

What changed: `.memex/bin/sync-raw-docs` accepts an explicit local-dir only when it names the
store: `raw-docs`, or the legacy `.raw-docs` while it exists and `raw-docs` does not, which
`migrate-raw-docs-dir` syncs before renaming it. Any other directory, absolute paths included,
is refused before any side effect, as an unknown verb is under 3.5.0. New tests cover the change.

External dependencies: none new.

Upgrade steps (memex-upgrade) — optional adoption, recommended for every spoke on 3.5.0 that has
the raw-document store; a spoke without it skips this version:
1. Refresh `.memex/bin/sync-raw-docs` and `.memex/hooks/tests/test_memex_hooks.py` from canonical
   (diff-and-ask as in 3.0.0 step 1).
2. Run `python3 .memex/hooks/tests/test_memex_hooks.py`; it must pass.
3. Record adoption in `.memex/version` as `sync-store-only (3.6.0)`, bump the version line to
   `3.6.0`, commit and push.

### 3.5.0 — upgrade-run fixes: hook bytecode ignored, the continuity register seeded, `sync-raw-docs` refuses an unknown verb  (MINOR)
Source: DECISIONS.md D39 · decided by the pattern's author on 2026-12-07, from a spoke's 2.7.0 →
3.4.0 upgrade.

What changed: three fixes. (1) New canonical `memex/hooks/.gitignore` (`__pycache__/`), seeded
into `.memex/hooks/`, so the bytecode that `route-log` and the hook tests leave there never shows
as a change. (2) New canonical seeded node `memex/nodes/conversation-register/` (`CLAUDE.md`,
`memory/README.md`, `assets/.keep`), the continuity register the 3.0.0 end-of-turn hook requires.
`memex-bootstrap` seeds it, `CLAUDE-template.md` lists it in the node index, and a new standing
step on the 3.0.0 entry (step 4a) seeds whatever part is missing at the default `register_dir`,
whether or not the spoke adopts 3.5.0. (3) `.memex/bin/sync-raw-docs` refuses a local-dir argument that is an empty string or
names no existing directory, before any side effect. An explicit
local directory is no longer created; the default `raw-docs` still is. New tests cover all three.
`memex-bootstrap` also seeds `.memex/bin/route-log`, which 3.4.0 added without a bootstrap step.

External dependencies: none new.

Upgrade steps (memex-upgrade) — optional adoption, recommended for every spoke on 3.4.0:
1. Copy canonical `memex/hooks/.gitignore` → `<repo>/.memex/hooks/.gitignore`. If
   `git ls-files .memex/hooks/__pycache__` lists anything, run
   `git rm -r -q --cached .memex/hooks/__pycache__`. Leave any `__pycache__/` line the spoke
   already added to its root `.gitignore`.
2. Refresh `.memex/hooks/tests/test_memex_hooks.py` from canonical, and, if the spoke has the
   raw-document store, `.memex/bin/sync-raw-docs` (diff-and-ask as in 3.0.0 step 1). If
   `.memex/bin/route-log` is missing (a spoke bootstrapped at 3.4.0), copy canonical
   `memex/bin/route-log` there and `chmod 755` it.
3. Check that 3.0.0 step 4a, a standing step, has run: with the default `register_dir`,
   `conversation-register/` holds `CLAUDE.md` and `assets/`. If not, run that step now.
4. Re-sync from `ARCHITECTURE-template.md`: the *Enforcement hooks* "End of turn" bullet and the
   `.memex/` layout paragraph.
5. Run `python3 .memex/hooks/tests/test_memex_hooks.py`; it must pass. If the spoke has the
   raw-document store, run `.memex/bin/sync-raw-docs status` and check that it exits non-zero
   with "neither a verb" and creates no `status/`.
6. Record adoption in `.memex/version` as `upgrade-run-fixes (3.5.0)`, bump the version line to
   `3.5.0`, commit and push.

### 3.4.0 — the hooks supply the clock; a helper writes the routing line  (MINOR)
Source: DECISIONS.md D38 · generalized from the memex spoke by memex-generalize on 2026-11-24.

What changed: new committed helper `.memex/bin/route-log`. It reads one routing line as JSON on
stdin, stamps `timestamp` from the clock in UTC, defaults `correct`/`corrected_to`, validates the
nine-field schema, and appends to `routing_record`. It writes nothing on failure. The pre-tool
gate exempts exactly a lone `route-log` heredoc, and its refusal text and the session-start
checklist name the helper. The prompt-submit hook prints a `Now:` line on every prompt (UTC, the
machine's zone, and each active context's local time). Two new optional `.memex/hooks.json` keys
control this: `active_context_glob` (glob of context `CLAUDE.md` files; default none, so no
contexts are scanned) and `active_dates_field` (the frontmatter field holding
`{start: YYYY-MM-DD, end: YYYY-MM-DD}`; default `active_dates`). Each matched context carries
`time_zone` (IANA). New conduct-floor rule in `CLAUDE-template.md`: *Times come from the clock and
carry a zone*. Continuity-log entries are stamped `[HH:MM <zone>]`.

External dependencies: none new. The context clock uses the standard-library `zoneinfo`
(Python 3.9+). On an older interpreter it falls back to UTC and says the context has no usable
zone.

Upgrade steps (memex-upgrade) — optional adoption, recommended for every spoke on 3.3.0:
1. Copy canonical `memex/bin/route-log` → `<repo>/.memex/bin/route-log` (`chmod 755`), and refresh
   `.memex/hooks/memex_hooks.py` and `.memex/hooks/tests/test_memex_hooks.py` from canonical
   (diff-and-ask as in 3.0.0 step 1). A local copy that already carries an earlier, spoke-named
   version of this change (a context-glob key under another name in `DEFAULTS`) is superseded:
   take canonical, and carry its value over in step 2.
2. Ask whether the spoke has dated contexts with their own zone. If yes, set
   `active_context_glob` in `.memex/hooks.json` to the glob of their `CLAUDE.md` files and
   `active_dates_field` to the frontmatter field that holds their `{start, end}` window; replace
   any pre-3.4.0 local key that did the same (found in step 1). Then check that every matched
   context with a window also has `time_zone`, and list the ones that do not. Do not rename any
   frontmatter field.
3. Re-sync from the templates: in `ARCHITECTURE.md`, *Routing* step 3, the *Enforcement hooks*
   bullets for "Each prompt" and "Before a tool call", the `hooks.json` key list, and the
   `.memex/` layout line; in the root `CLAUDE.md`, add the conduct rule *Times come from the clock
   and carry a zone* and the two updated *Session setup* lines. Keep the spoke's own routing-record
   path wherever the template says `.memex/routing-log.jsonl`.
4. In the spoke's continuity-register node, change the entry format to `[HH:MM <zone>]`, the time
   read from the `Now:` line. Do not rewrite existing entries.
5. Run `python3 .memex/hooks/tests/test_memex_hooks.py`; it must pass. Then run
   `echo '{}' | sh .memex/hooks/run prompt-submit` and check that it prints a `Now:` line, and
   `.memex/bin/route-log < /dev/null` and check that it exits non-zero having written nothing.
6. Record adoption in `.memex/version` as `clock-and-route-log (3.4.0)`, bump the version line to
   `3.4.0`, commit and push.

### 3.3.0 — bootstrap seeds the enforcement hooks; upgrade re-runs standing steps and checks MAJOR dependencies  (MINOR)
Source: DECISIONS.md D37 · decided by the pattern's author on 2026-10-25.

What changed: `memex-bootstrap` now seeds what 3.0.0 enforces — the hook script, launcher, tests,
git pre-commit check, guards, `.memex/hooks.json`, an empty routing record and the hook wiring in
`.claude/settings.json` — then runs the hook tests and the session-start check. Before, a spoke
bootstrapped at 3.0.0, 3.1.0 or 3.2.0 was stamped 3.0.0 or later with none of it, and `memex-upgrade`
never applied 3.0.0 to it. `memex-upgrade` now re-runs the **standing steps** (convention above)
of entries the spoke already has on later runs, so 3.0.0's guard refresh repeats as written, and it
verifies the `External dependencies:` of MAJOR entries as well as adopted MINORs (3.0.0's
`python3` and `jq`). The hook tests skip their raw-document store cases in a spoke without the
store, where they used to error. `memex-generalize` shows its push command. No spoke file changes
shape.

External dependencies: none new.

Upgrade steps (memex-upgrade) — optional adoption, recommended for a spoke bootstrapped at 3.0.0,
3.1.0 or 3.2.0:
1. If `<repo>/.memex/hooks/tests/test_memex_hooks.py` exists, refresh it from canonical
   (diff-and-ask as in 3.0.0 step 1).
2. If `<repo>/.memex/hooks/memex_hooks.py` exists, the spoke already has the enforcement; skip to
   step 5.
3. Apply 3.0.0 upgrade steps 1–5 and 9 to the spoke. Its `ARCHITECTURE.md` and root `CLAUDE.md`
   came from 3.x templates and need no re-sync.
4. Run `sh .memex/hooks/run session-start < /dev/null` from the repo root and act on any
   `MEMEX SETUP PROBLEMS` lines it prints for this machine.
5. Record adoption in `.memex/version` as `bootstrap-enforcement (3.3.0)`, bump the version line
   to `3.3.0`, commit and push.

### 3.2.0 — memex ships as a Claude Code plugin; the `~/.claude/memex` symlink is retired  (MINOR)
Source: DECISIONS.md D36 · decided by the pattern's author on 2026-10-22.
Supersedes 1.4.0's baseline symlink step.

What changed: the memex skills and the canonical pattern are distributed together as a Claude
Code plugin. The memex-* skills read canonical at `${CLAUDE_SKILL_DIR}/../../memex/`, which
resolves inside the installed plugin, so no machine-level symlink is needed: `memex-upgrade` no
longer checks or creates `~/.claude/memex`. The fan-out and git-safety guards seeded into
`.memex/hooks/guards/` now ship in the plugin's `guards/` directory (beside `memex/`); 3.0.0 step 2
copies from there. `memex-generalize` is author-only: it
asks for the path of a memex source checkout and writes the generalized change there, never into
the installed plugin, which is replaced on every plugin update. No spoke file changes shape.

External dependencies: none new. The `~/.claude/memex` symlink is **no longer** a dependency.

Upgrade steps (memex-upgrade) — optional adoption, no spoke change required:
1. If `~/.claude/memex` exists and is a symlink, offer to remove it (`rm ~/.claude/memex` removes
   the link only); nothing in memex reads it any more. Leave a real directory there untouched and
   report it.
2. Refresh the seeded guards per 3.0.0 step 2, from the plugin's `guards/`.
3. Record adoption in `.memex/version` as `plugin-distribution (3.2.0)`, bump the version line to
   `3.2.0`, commit and push.

### 3.1.0 — hooks never fail silently; a new clone needs no typing  (MINOR)
Source: DECISIONS.md D35 · generalized from the memex spoke by memex-generalize on 2026-09-27.

What changed: every hook command runs through a committed launcher, `.memex/hooks/run`, which
prepends the usual install locations to `PATH` (GUI-launched harnesses lack the login `PATH`),
prints a loud warning at session start if `python3` is still missing, and dispatches the seeded
guards (`run guard <script>`). The session-start hook now reports what the machine or clone lacks
for full enforcement (`jq`, rclone, its remote, `.memex/local/raw-docs.env`, the git checks, a
runnable index check), each with its fix; it never installs anything. New optional
`.memex/hooks.json` key `raw_docs_remote`: a clone with no raw-docs config gets
`RCLONE_REMOTE=<that>` written into `.memex/local/raw-docs.env` at its first session; legacy
per-machine config still wins. The git pre-commit wrapper also goes through the launcher.

External dependencies: none new (same as 3.0.0). Portable across macOS and Linux: the launcher
also covers Linuxbrew, Nix and snap locations, and every fix hint names the package manager
actually present (brew, apt-get, dnf, pacman, zypper, apk, nix-env). Verified in Debian, Fedora
and Python 3.7 containers; Python 3.6 is refused loudly.

Upgrade steps (memex-upgrade) — optional adoption, recommended for every spoke on 3.0.0:
1. Copy canonical `memex/hooks/run` → `<repo>/.memex/hooks/run` (`chmod 755`), and refresh
   `.memex/hooks/memex_hooks.py`, `.memex/hooks/tests/test_memex_hooks.py` and
   `.memex/git-hooks/pre-commit` from canonical (diff-and-ask as in 3.0.0 step 1).
2. In `<repo>/.claude/settings.json`, **replace** (do not add beside) every hook command that
   runs `.memex/hooks/memex_hooks.py <sub>` directly with
   `sh "${CLAUDE_PROJECT_DIR}/.memex/hooks/run" <sub>`, and every command that runs
   `.memex/hooks/guards/<script>` directly with
   `sh "${CLAUDE_PROJECT_DIR}/.memex/hooks/run" guard <script>`, keeping matcher and timeout. Then
   check (normalized, as in 3.0.0 step 5) that no event registers the same command twice, and that
   the result matches `memex/hooks/settings-hooks.json`.
3. If the spoke has the raw-document store, ask whether to commit its remote name: if yes, set
   `raw_docs_remote` in `.memex/hooks.json` to this clone's `RCLONE_REMOTE`.
4. Run `python3 .memex/hooks/tests/test_memex_hooks.py`; it must pass.
5. Run `sh .memex/hooks/run session-start < /dev/null` from the repo root and act on any
   `MEMEX SETUP PROBLEMS` lines it prints for this machine.
6. Record adoption in `.memex/version` as `hook-launcher (3.1.0)`, bump the version line to
   `3.1.0`, commit and push.

### 3.0.0 — the session protocol is enforced by hooks in the spoke; machine-local state lives in `.memex/local/`  (MAJOR)
Source: DECISIONS.md D34 · generalized from the memex spoke by memex-generalize on 2026-09-27.
Supersedes 2.7.0's note that mechanical controls live in the operator's configuration.

What changed: the session protocol (pull, continuity log, announce and route, commit and push) is
now enforced, not only stated. Canonical `memex/hooks/memex_hooks.py` (stdlib Python) and
`memex/git-hooks/pre-commit` are seeded into every spoke and registered in its committed
`.claude/settings.json`, so every clone on every machine, and hosted sessions, run them with no
per-machine install. They pull at session start and after a pause; deny node reads until the
session appends a valid line to the new required **routing record** (`.memex/routing-log.jsonl`,
nine-field JSONL, append-only — the announce step made checkable); block the end of a turn that
has no routing line, no touched continuity log, uncommitted or unpushed changes of its own, or a
bare reference code; and reject commits that rewrite append-only files, add malformed routing
lines, break node frontmatter or edges, or carry `.env`, `raw-docs/` or `.memex/local/` files. The
operator's fan-out and git-safety guards (since 3.2.0 shipped in the memex plugin's `guards/`) are
seeded as copies into `.memex/hooks/guards/` and refreshed on every upgrade. Per-spoke values live
in a committed `.memex/hooks.json`. Per-clone machine-local files move into a self-ignoring
`.memex/local/`: hook session state, the raw-document store's config (now only `RCLONE_REMOTE`;
the helper finds rclone itself) and its bisync baseline. The helper migrates the old locations
(`~/.claude/raw-docs.env`, `<repo>/.raw-docs.env`, `~/.cache/sync-raw-docs/<repo>/`) on first
use in each clone; the session-start hook runs that migration, so clones on other machines move
over by themselves.

External dependencies: `python3` 3.7 or newer (hooks; since 3.1.0 the launcher reports a missing
or older interpreter loudly at session start instead of running unenforced); `jq` (seeded guards; they skip without it); `rclone`
for the raw-document store, recent enough that `rclone bisync --help` lists `--resilient` (distro
packages can be older, e.g. Debian stable's 1.60; the helper and the session-start check both
detect this and point to https://rclone.org/install/). One workspace-trust prompt per machine before project hooks
run. `~/.claude/raw-docs.env` is **no longer** a dependency once every memex repo on the machine is
at 3.0.0. Verify `python3` and `jq` on every upgrade run. Risk to check on the first hosted
session: `spawn-git-guard.sh` fails closed when it sees no recognized harness signature, which
would deny git state changes there; if it does, report it to the operator rather than removing
the guard.

Upgrade steps (memex-upgrade) — required:
1. Copy canonical `memex/hooks/memex_hooks.py` → `<repo>/.memex/hooks/memex_hooks.py`,
   `memex/hooks/tests/test_memex_hooks.py` → `<repo>/.memex/hooks/tests/test_memex_hooks.py`, and
   `memex/git-hooks/pre-commit` → `<repo>/.memex/git-hooks/pre-commit`, (since 3.1.0 the
   settings fragment calls it) `memex/hooks/run` → `<repo>/.memex/hooks/run`, and (since 3.5.0)
   `memex/hooks/.gitignore` → `<repo>/.memex/hooks/.gitignore`; `chmod 755` the
   script, the launcher and the pre-commit. If a spoke copy exists and differs, show the diff and ask before replacing (a
   local trial copy is expected to be replaced; a deliberate spoke change belongs in the hub).
2. Copy `$CANON/../guards/{git-safety.sh,spawn-git-guard.sh,spawn-depth-guard.sh}` (the memex
   plugin's `guards/`, beside `memex/`) → `<repo>/.memex/hooks/guards/`, `chmod 755`. Always overwrite: guards are refreshed on every
   upgrade, never edited in a spoke. Repeat this step on every future upgrade run.
3. If `<repo>/.memex/hooks.json` is absent, create it from `memex/hooks/hooks.json.example`
   (drop `$comment`), then set: `non_node_dirs` = the canonical defaults plus every top-level
   directory of the spoke that is not a node or scope (confirm the list with the user);
   `index_check` = the spoke's index-freshness command as an argv list, if it has one;
   `extra_codes` = any spoke-specific reference-code shapes (pattern + `only_if` subject regex);
   `routing_record` = the spoke's existing routing log path if it already keeps one (do not move
   its history), else leave the default.
4. If the configured routing record does not exist, create it empty.
4a. (Since 3.5.0.) Seed the continuity register the end-of-turn hook requires. This step applies
   to every spoke that has `.memex/hooks/memex_hooks.py`, register present or not. If
   `register_dir` in `.memex/hooks.json` is unset or `conversation-register/assets/`, copy each
   file of canonical `memex/nodes/conversation-register/` (`CLAUDE.md`, `memory/README.md`,
   `assets/.keep`) to the same place under `<repo>/conversation-register/` when it is missing
   there; never overwrite an existing file. If `CLAUDE.md` was newly copied and the root
   `CLAUDE.md` node index has no `conversation-register/` row, add the row from
   `CLAUDE-template.md`. If `register_dir` names another path and that directory does not exist,
   seed nothing: report it and ask the user how to create the register there. Commit what was
   seeded with the rest of the run. Repeat this step on every future upgrade run.
5. Merge the `hooks` object of `memex/hooks/settings-hooks.json` into
   `<repo>/.claude/settings.json`: for each event, add each hook entry whose command is not
   already present, keeping the matcher; never remove or reorder the spoke's own entries; do not
   copy `$comment`. Compare commands **normalized**: rewrite `${VAR}` as `$VAR` and collapse
   whitespace before comparing, so `$CLAUDE_PROJECT_DIR/...` and `${CLAUDE_PROJECT_DIR}/...` are
   the same command. When an existing entry matches a canonical one only after normalization,
   replace it in place with the canonical spelling rather than adding a second. Afterwards, check
   that no event registers the same normalized command twice (a duplicate runs the hook twice),
   and validate the result parses as JSON.
6. If the spoke has the raw-document store: refresh `.memex/bin/sync-raw-docs`,
   `.memex/bin/migrate-raw-docs-dir` and `.memex/bin/raw-docs.env.example` from canonical, then run
   `.memex/bin/sync-raw-docs migrate-local` in this clone and confirm
   `.memex/local/raw-docs.env` holds the expected `RCLONE_REMOTE`. Leave `/.raw-docs.env` in the
   spoke's `.gitignore` (legacy clones may still hold one). Do **not** delete
   `~/.claude/raw-docs.env` until every memex repo on this machine is at 3.0.0; then offer to.
7. Re-sync `ARCHITECTURE.md` from `ARCHITECTURE-template.md`: Routing step 3 (the routing record),
   the new **Enforcement hooks** section with the `.memex/` layout paragraph, and the raw-document
   store bullet (config in `.memex/local/raw-docs.env`). Keep spoke-specific prose elsewhere.
8. In the root `CLAUDE.md`, replace the **Session setup** pull/route bullets with the
   `CLAUDE-template.md` wording (the hooks sentence, register, routing line, commit-and-push),
   keeping spoke-specific bullets; and replace every `~/.claude/raw-docs.env` / `<repo>/.raw-docs.env`
   mention in the raw-document section with `.memex/local/raw-docs.env` (rclone found automatically).
9. Run `python3 .memex/hooks/tests/test_memex_hooks.py`; it must pass before continuing.
10. Write `3.0.0` as the version line of `.memex/version` (keep the `adopted:` line).
11. Commit and push. Tell the user: every other clone enforces the protocol after its next pull,
    migrates its own machine-local files at its next session start, and each machine shows one
    workspace-trust prompt.

Note for `memex-bootstrap`: seed `memex/hooks/`, `memex/git-hooks/` and the guards as in steps 1–5,
with an empty `.memex/routing-log.jsonl` and a `.memex/hooks.json` from the example, and (since
3.5.0) the continuity register as in step 4a.

### 2.7.0 — a fan-out states depth, tier and effort at dispatch  (MINOR)
Source: DECISIONS.md D33 · generalized from the memex spoke by memex-generalize on 2026-09-10.

What changed: D10's fan-out skill bounded only what a sub-agent **returns**. It now also bounds
what a sub-agent **does**, on three axes stated at dispatch — **depth** (a sub-agent returns to
the dispatcher rather than fanning out again; recursion is opt-in per orchestration), **tier**
(every spawn names its model, because an omitted one is silently inherited from the parent), and
**effort** (a source/fetch budget and a bounded return length, so an agent stops on its budget
rather than on satisfaction). Measured motivation: across three research sessions in the memex
spoke, drivers dispatched 3/5/7 agents while 33/24/27 ran, whole trees inherited the strongest
tier, and 96% of ~978M tokens in a day were spent under agents the driver never saw. Depth is the
multiplier — it scales a run exponentially and is the only axis the dispatching session cannot
observe.

External dependencies: none. Where the host harness exposes a pre-tool-use hook on the spawn
call, depth and tier are decidable from the spawn payload and SHOULD be enforced mechanically;
that control is harness-specific and lives in the operator's own configuration, not in a spoke.

Upgrade steps (memex-upgrade) — optional adoption:
1. Offer the spoke the fan-out bounds. If adopted:
2. In the spoke's `ARCHITECTURE.md`, extend the **method** node type's execution-weight sentence
   with the three bounds, matching `ARCHITECTURE-template.md`: after "the node names the skill and
   the artifact it writes", add that a fan-out states **depth**, **tier** and **effort** at
   dispatch, and that the context firewall protects the dispatching session while these three
   protect the run.
3. For each fan-out skill the spoke already has, add the three bounds to its dispatch step: state
   the sub-agent model explicitly on every spawn, tell each sub-agent it is a leaf that returns to
   the dispatcher rather than delegating further, and give it a source/fetch budget plus a bounded
   return length alongside the existing return contract.
4. Record the adopted MINOR in `.memex/version`.

### 2.6.0 — evaluation loops: separate signals, disjoint held-out set  (MINOR)
Source: DECISIONS.md D32 · generalized from the memex spoke by memex-generalize on 2026-08-24.

What changed: sharpens the existing evaluation-loop construct (D20) with two properties that decide
whether a loop actually corrects its artifact or only appears to. **Signals stay separate** — never
blended into one score (blending destroys *which* quality failed, which is the only output the loop
exists to produce), ranked by trustworthiness rather than averaged, each failure tagged with a
failure mode so it routes to a specific entry. **The test set is structurally disjoint** from the
material that authored the artifact — reserved from the start, never consulted while writing, tiered
by difficulty so easy cases cannot manufacture confidence, grown from real failures as they occur —
and a fix is re-run against the whole set with a regression blocking the change. Only relevant to
spokes that have (or gain) an evaluation-loop node.

External dependencies: none.

Upgrade steps (memex-upgrade) — optional adoption:
1. In the spoke's `ARCHITECTURE.md`, under *The unit: nodes* → the **method** bullet, extend the
   evaluation-loop sentence with the separate-signals and held-out-set clauses from
   `ARCHITECTURE-template.md`.
2. If the spoke already has an evaluation-loop node, check it against both properties — in
   particular whether any two signals are being averaged, and whether its test cases were also used
   to author the artifact under test. Report the gap; do **not** restructure the node as part of the
   upgrade, since re-deriving a disjoint set is content work the user has to drive.
3. Record adoption in `.memex/version` as `eval-signal-separation (2.6.0)`.

### 2.5.0 — export methods: freezing an artifact into a provenance-stamped bundle  (MINOR)
Source: DECISIONS.md D31 · generalized from the memex spoke by memex-generalize on 2026-08-24.

What changed: an additive method-node idiom, the mirror image of the evaluation loop (2.x/D20).
Where an evaluation loop pushes corrections **into** an artifact, an **export method** pushes a
frozen copy **out** — a self-contained, point-in-time bundle for use where the memex is not
reachable. Defining properties: a snapshot, not a live read (no read-back at use time, no write-back
of field corrections, and it says so); a **mandatory provenance block** (export date, source commit
with a dirty flag, each source's freshness stamp); **only committed, already-sanitized artifact
files** are copied — never the raw-document store or an encrypted carve-out, and anything
questionable stops the export rather than travelling in it; the bundle is **named apart from the
live node** so both can sit in one session; and the staging output is **rebuilt in full every run**,
never patched. It `reads:` its sources and `writes:` nothing in the memex. Only relevant to spokes
that have (or gain) an artifact worth using outside the repo.

External dependencies: none.

Upgrade steps (memex-upgrade) — optional adoption:
1. In the spoke's `ARCHITECTURE.md`, under *The unit: nodes* → the **method** bullet, append the
   export-method sentence from `ARCHITECTURE-template.md` (it follows the evaluation-loop sentence).
2. In the same file, under *Node directory shape* → rules of thumb, add the **Export bundles**
   bullet from `ARCHITECTURE-template.md` (it precedes the *Bulky/private raw inputs* bullet).
3. If the spoke already has a node that snapshots an artifact for outside use, check it against the
   five properties — especially the provenance block and the distinct bundle name. Report any gap;
   do **not** rewrite the node as part of the upgrade.
4. Record adoption in `.memex/version` as `export-methods (2.5.0)`.

### 2.4.0 — unsupplied facts are marked, never invented  (MINOR)
Source: DECISIONS.md D30 · generalized from the memex spoke by memex-generalize on 2026-08-24.

What changed: an additive conduct-floor default, the third in the provenance cluster with
*discussed ≠ adopted* (D18) and *technical decisions are posed* (D27). Those two govern what enters
the durable record as **decided**; this governs what enters it as **fact**. When a node renders
output from facts a user or a source supplies and meets a fact it was not given, it writes the gap
**in place** as `[NEEDS: <what is missing>]` naming what would resolve it, **carries the marker
through every downstream stage** (synthesis, sorting, drafting, assembly) instead of resolving it by
guesswork, and a deliverable still holding markers **states that on its face** with a count of the
unresolved ones. A marker is never dropped or paraphrased away to make output look finished. Lives
on the repo-wide floor so no individual method has to restate it.

External dependencies: none.

Upgrade steps (memex-upgrade) — optional adoption:
1. In the spoke's root `CLAUDE.md`, under `## Agent conduct`, append the **Unsupplied facts are
   marked, never invented** bullet from `CLAUDE-template.md` (it follows the *Technical decisions
   are posed, not taken* bullet). Preserve any spoke-specific wording already in the block.
2. In the spoke's `ARCHITECTURE.md`, in the IS-A/root-scope paragraph that enumerates the conduct
   defaults, add the new default to the list so the enumeration stays accurate.
3. If any node in the spoke already restates a never-invent rule locally, leave it — a node may
   layer stricter rules. Report the now-redundant restatements so the user can decide whether to
   trim them; do **not** edit node files as part of the upgrade.
4. Record adoption in `.memex/version` as `gap-markers (2.4.0)`.

### 2.3.0 — canonical seeded skills (`memex/skills/`), starting with `add-node`  (MINOR)
Source: DECISIONS.md D29 · generalized from the memex spoke by memex-generalize on 2026-08-24.

What changed: the hub gains a `memex/skills/` directory of **canonical, domain-free skills** that
are **seeded into a spoke's own skills directory** (this harness: `repo-skills/`), rather than
authored per spoke. First member: `add-node` — grills a new node's type, `parent:`, and
`reads:`/`writes:` edges one question at a time, scaffolds it per `ARCHITECTURE.md`, registers it in
the root node index, and commits. It is seeded (not left hub-side) so a spoke can operate itself on
a machine with no hub checkout, the same reasoning that makes the sync helper a committed file. The
line this draws: **day-to-day spoke operation** is seeded; **meta-work on the pattern**
(audit / generalize / upgrade) stays hub-side and acts on a spoke from outside. A spoke may
specialize its copy — upgrade **reports** divergence and never clobbers it; a change wanted in every
spoke is made in the hub and generalized instead.

Also folded in (PATCH-level, no separate entry): `CLAUDE-template.md`'s git-workflow section now
notes that a spoke may expose thin status/sync helpers in `repo-skills/` — convenience wrappers over
git holding no rules of their own. Not canonicalized as skills; too thin to earn the surface.

External dependencies: none beyond the existing `~/.claude/memex` symlink (retired by 3.2.0; no
longer needed).

Upgrade steps (memex-upgrade) — optional adoption:
1. For each skill directory under `$CANON/skills/`, copy it into the spoke's skills directory
   (`repo-skills/<name>/`). If the target exists and differs, **do not overwrite** — report the
   divergence and ask; a spoke-specific customization is legitimate, a stale copy is not.
2. In the spoke's `ARCHITECTURE.md`, after the *Invocation skills* paragraph in the Routing
   section, add the **Seeded skills (from the pattern hub)** paragraph from
   `ARCHITECTURE-template.md`.
3. In the spoke's root `CLAUDE.md` git-workflow section, optionally add the status/sync-helper
   sentence from `CLAUDE-template.md`.
4. Record adoption in `.memex/version` as `seeded-skills (2.3.0)`.

Note for `memex-bootstrap`: Step 9 (`repo-skills/`) now also seeds `$CANON/skills/*` into the new
spoke, and the canonical-inputs table gains `memex/skills/<name>/` → `repo-skills/<name>/`.

### 2.2.0 — bulk datasets are four-tier artifacts  (MINOR)
Source: DECISIONS.md D28 · generalized from the memex spoke by memex-generalize on 2026-08-24.

What changed: an additive convention for the artifact node type. An artifact whose canonical content
is a bulk dataset (thousands of imported, machine-generated records) is stored in four tiers rather
than one file — verbatim source responses (unversioned, insurance); the committed source of truth
(one normalized record per line, sharded on a natural key, sub-entities normalized out and
referenced by id); a gitignored rebuildable query index (derived, never authoritative); and
committed rollups derived wholesale from the canonical tier, which are the default read. The
artifact's protocol ranks the tiers and requires reading the cheapest that answers the question.
Writing is mechanical and single-writer; derived tiers are regenerated, never patched; a manual
correction to the canonical tier is noted in the importing node's `memory/` because a rebuild would
revert it. Only relevant to spokes that have (or gain) a bulk-dataset artifact — most nodes need
none of this.

Upgrade steps (memex-upgrade) — optional adoption:
1. In the spoke's `ARCHITECTURE.md`, under *Node directory shape* → rules of thumb, add the **Bulk
   datasets** bullet from `ARCHITECTURE-template.md` (it precedes the *Bulky/private raw inputs*
   bullet).
2. If the spoke already has an artifact holding a large imported dataset, review it against the
   four tiers and the cheapest-read rule — but do **not** restructure it as part of the upgrade;
   report the gap and let the user decide.
3. Record adoption in `.memex/version` as `bulk-dataset-tiers (2.2.0)`.

### 2.1.0 — technical decisions are posed, not taken  (MINOR)
Source: DECISIONS.md D27 · generalized from the memex spoke by memex-generalize on 2026-08-24.

What changed: an additive conduct-floor default. The existing interrogation default covers ambiguity
in the user's *request*; this covers the choices the agent makes *while executing* — storage format,
tooling and dependencies, schema shape, cadence, decomposition. Where such a choice is a genuine
fork (two or more defensible options, none already fixed by `ARCHITECTURE.md` or an existing
convention), the agent states the options with reasoning and asks instead of deciding unilaterally
and recording the result as settled. A choice with one conforming answer is not a fork. This is the
execution-side twin of *discussed ≠ adopted*: that rule stops the agent recording the user's
unconfirmed proposals as decisions, this one stops it recording its own.

Upgrade steps (memex-upgrade) — optional adoption:
1. In the spoke's root `CLAUDE.md`, under `## Agent conduct`, append the **Technical decisions are
   posed, not taken** bullet from `CLAUDE-template.md` (it follows the *Discussed ≠ adopted*
   bullet). Preserve any spoke-specific wording already in the block.
2. In the spoke's `ARCHITECTURE.md`, in the IS-A/root-scope paragraph that enumerates the conduct
   defaults, add the new default to the list so the enumeration stays accurate.
3. Record adoption in `.memex/version` as `technical-decisions-posed (2.1.0)`.

### 2.0.0 — raw-document store is visible (`raw-docs/`), relocation is a committed migration  (MAJOR)
Source: DECISIONS.md D26 · generalized from the memex spoke by memex-generalize on 2026-07-21.
Amends 1.1.0 (store name) and 1.3.0 (baseline handling).

What changed: the raw-document store's directory is now **`raw-docs/`**, not `.raw-docs/`.
Dot-directories are hidden outright by vault-style browsers and most file managers, so a store the
pattern describes as "ordinary local files" was invisible to the human half of the KB; gitignoring
is what keeps it out of version control, not the leading dot. The naming rule generalized here: a
directory holding **content** is visible, a file holding machine-local **config** stays dotted — so
the per-repo override `<repo>/.raw-docs.env` is unchanged. Second half of the change: **relocating
the store is a migration, not a `mv`.** `rclone bisync` keys its stored listings to the endpoint
paths, so any local-path change invalidates the baseline *and* leaves stale listings that make a
naive "do I have a baseline?" probe succeed spuriously. A new committed helper
`.memex/bin/migrate-raw-docs-dir` (canonical: `memex/bin/migrate-raw-docs-dir`) does it safely, and
`sync-raw-docs` now refuses to run against a legacy layout instead of creating an empty `raw-docs/`
beside it. The remote is untouched — its path derives from the repo's directory name, not the
store's — so the re-baseline is a re-listing, not a re-upload.

**Applies only to spokes that adopted the 1.1.0 raw-doc store.** A spoke without it has nothing to
migrate; it still takes the version bump, and if it adopts the store later it gets `raw-docs/`
directly (1.1.0's step 4 gitignore line is superseded by step 4 below).

External dependencies: unchanged from 1.1.0 (`~/.claude/raw-docs.env` + an installed `rclone`).

Upgrade steps (memex-upgrade) — required for spokes that adopted 1.1.0/1.3.0:
1. If the spoke has no `.memex/bin/sync-raw-docs`, skip to step 6 — nothing to migrate.
2. Copy canonical `memex/bin/migrate-raw-docs-dir` to `<repo>/.memex/bin/migrate-raw-docs-dir`
   (`chmod +x`) and refresh `<repo>/.memex/bin/sync-raw-docs` from canonical (its default local dir
   is now `raw-docs`, plus the legacy-layout guard).
3. Run `.memex/bin/migrate-raw-docs-dir` from the repo root. It is idempotent: a no-op if the store
   is already at `raw-docs/`, and it aborts before renaming if the pre-move reconcile fails. It
   syncs the old path, renames it, deletes the stale path-keyed `*.lst` listings from
   `~/.cache/sync-raw-docs/<repo>/`, and re-seeds the baseline with an explicit `--resync`. If the
   machine has no sync configured, the helper renames anyway and says so — that is correct.
4. `.gitignore`: add `/raw-docs/`. Keep `/.raw-docs/` alongside it so a legacy store on another
   machine still cannot be committed by accident; keep `/.raw-docs.env` (config, still dotted).
5. Rewrite the root `CLAUDE.md` `## Raw document store` section to `raw-docs/`: state why the store
   is not dot-prefixed (content must stay visible; machine-local config stays dotted), and add a
   **correct-location gate** — if a legacy `.raw-docs/` is present, run `migrate-raw-docs-dir`
   before syncing or reading. Add the same pointer to the request-triage bullet in
   `## Session setup`. Rewrite every `.raw-docs/…` path reference across the spoke's nodes,
   assets, and memory files (leave `.raw-docs.env`, `sync-raw-docs`, and
   `~/.cache/sync-raw-docs/` untouched — a `\.raw-docs(?!\.env)` match does this correctly).
6. Re-sync `ARCHITECTURE.md` from canonical `ARCHITECTURE-template.md` (MAJOR requirement — the
   *Bulky/private raw inputs* rule of thumb changed). Record `2.0.0` in `.memex/version`.

### 1.4.0 — external dependencies made a checked, declared construct  (MINOR)
Source: DECISIONS.md D25 · generalized from the memex spoke by memex-generalize on 2026-07-15.

What changed: names **external dependencies** — per-machine prerequisites (files, dirs, binaries)
that live outside git and so don't travel with `.memex/version` — as a construct any version-log
entry may declare (`External dependencies:` line), checked by `memex-upgrade` unconditionally, not
only when `FROM < TO`. Establishes one **baseline** instance that applies to every spoke regardless
of adopted MINORs: `~/.claude/memex`, a symlink to the canonical hub's `memex/` directory, needed by
`memex-upgrade`/`memex-audit`/`memex-generalize` to resolve their own
`${CLAUDE_SKILL_DIR}/../../memex/` canonical-path convention. Retrofits the 1.1.0 raw-doc-store
entry below with its own `External dependencies:` line (previously implied, never declared).

Upgrade steps (memex-upgrade) — runs every time this skill is invoked, regardless of version delta:
1. **Superseded by 3.2.0 — skip.** Canonical is now read from the memex plugin root and the
   symlink is no longer needed. Historical text: verify `~/.claude/memex` exists and is a
   symlink to a real memex hub `memex/` directory (one containing `VERSION`, `MIGRATIONS.md`, `DESIGN.md`). If missing or broken, ask the user for the
   hub path and create it (`ln -s <hub-path>/memex ~/.claude/memex`).
2. For each MINOR in the spoke's `.memex/version` adopted list, look up its MIGRATIONS.md entry's
   `External dependencies:` line (if any) and verify each one; offer to provision what's missing.
3. Record `1.4.0` in `.memex/version`. This MINOR has no spoke-file footprint of its own — it only
   changes what `memex-upgrade` checks, and it checks it on every future run, current or not.

### 1.3.0 — bidirectional raw-doc sync (rclone bisync)  (MINOR)
Source: DECISIONS.md D24 · generalized from the memex spoke by memex-generalize on 2026-07-15.
Supersedes the sync-semantics of 1.1.0 (D22): additive one-way `copy` -> bidirectional `bisync`.

What changed: the raw-document store (1.1.0) now syncs **bidirectionally** via `rclone bisync` —
creates *and* deletes propagate both ways (deleting a raw doc on one machine deletes it
everywhere), single verb `sync` (the former `pull`/`push` are gone), single-writer-at-a-time with
concurrent edits preserved as `..path1`/`..path2` conflict copies. Stateful: a per-repo baseline
(prior listings in a machine-local workdir under `~/.cache/sync-raw-docs/<repo>/`) distinguishes a
real delete from a never-seen file; the first sync auto-seeds it with a union `--resync`; a tracked
`.keep` sentinel keeps the store dir non-empty so last-file deletes still propagate; bisync's
`--max-delete` guard aborts a run deleting >50% of either side. This applies **only to spokes that
adopted the 1.1.0 raw-doc store**; spokes without it skip this entirely.

Upgrade steps (memex-upgrade) — optional adoption (skip unless the spoke adopted 1.1.0 raw-docs):
1. If the spoke has no `.memex/bin/sync-raw-docs` (never adopted 1.1.0), skip this version — nothing
   to migrate; the version bump still proceeds. Otherwise, offer the bidirectional upgrade. If taken:
2. Replace the committed helper `.memex/bin/sync-raw-docs` with canonical `memex/bin/sync-raw-docs`
   (`chmod +x`). This changes the CLI contract: the single verb `sync` replaces `pull`/`push`.
3. Rewrite the root `CLAUDE.md` `## Raw document store` section to the bidirectional model: one
   `sync` command (default verb) run before reading and after writing; first run auto-seeds a
   `--resync` baseline; conflicts preserved as `..path1`/`..path2` copies. Drop the old `pull`/`push`
   wording and the "additive, no delete propagation" claim.
4. No `.gitignore` change (still `/.raw-docs/`, `/.raw-docs.env`). The `.keep` sentinel lives inside
   the gitignored store and is created by the helper on first run — nothing to commit.
5. First run seeds the bisync baseline automatically (union `--resync`, local wins conflicts); the
   machine-local workdir under `~/.cache/sync-raw-docs/<repo>/` is created on demand. Machine-local
   config (`~/.claude/raw-docs.env`) is unchanged. Update the 1.1.0 adopted-MINOR record to 1.3.0 in
   `.memex/version`.

### 1.2.0 — thin invocation skills (second routing surface)  (MINOR)
Source: DECISIONS.md D23 · generalized from the memex spoke by memex-generalize on 2026-07-15.

What changed: names an optional **thin invocation skill** — a harness-native skill (a `repo-skills/`
entry symlinked to `.claude/skills/`) that is a *thin pointer* to a direct-entry method node, not a
fork of its logic. Its body is only a trigger `description` in the user's phrasing, "read this
node's `CLAUDE.md` and follow it," and one line restating the node's key `reads:`/`writes:` edges.
It backstops routing's weakest hop (topic → entry node against index keywords) with a surface the
harness matches directly. The `repo-skills/` scaffolding and symlink are already created by
`memex-bootstrap`; this version adds the **authoring discipline** (thin pointer, no forked
procedure) and the **rationale** to DESIGN.md (Routing) and ARCHITECTURE-template.md.

Upgrade steps (memex-upgrade) — optional adoption:
1. Offer the spoke thin invocation skills. If adopted, for each method node that is a **direct**
   session entry point (one a user would invoke by name, not only reached via another node's
   `reads:` edge):
2. Create `repo-skills/<node-name>/SKILL.md` with YAML frontmatter (`name`, `description` in the
   user's phrasing/trigger vocabulary) and a body that (a) points at the node's `CLAUDE.md` and
   says to follow it, (b) restates the node's critical `reads:`/`writes:` edges in one line, and
   (c) contains **no procedure of its own**.
3. Confirm `.claude/skills` resolves to `../repo-skills` (bootstrap creates this symlink); if
   missing, `ln -sf ../repo-skills .claude/skills`.
4. Do **not** add skills for nodes reached only through another node's edges. Commit the new
   `repo-skills/` entries. Record the adopted MINOR in `.memex/version`.

### 1.1.0 — external unversioned raw-document store  (MINOR)
Source: DECISIONS.md D22 · generalized from the memex spoke by memex-generalize on 2026-07-15.

What changed: adds an optional **gitignored `.raw-docs/` store** for content too large or private
to version, synced to a personal cloud via a provider-agnostic `rclone` helper. The helper is
**committed in the repo at `.memex/bin/sync-raw-docs` and invoked in place** (repo-relative,
PATH-independent) so the store self-provisions and travels with the repo; all provider/remote/secret
config is machine-local (`~/.claude/raw-docs.env`, overlaid by an optional gitignored
`<repo>/.raw-docs.env`) and never committed. The agent validates config at runtime by running the
helper and, on its *"not configured"* signal, surfaces and asks rather than assuming absence. Reuses
the encrypted vault's **absence gate** (now covering synced stores) and **containment** rule.
Current-state-only (no history), additive sync (no delete propagation), single-writer. Reference
helper lives canonically at `memex/bin/sync-raw-docs`.

External dependencies: `~/.claude/raw-docs.env` (machine-local `RCLONE_REMOTE`/`RCLONE_BIN`
config, overlaid by an optional per-repo `<repo>/.raw-docs.env`) + an installed `rclone` binary —
see `memex/bin/raw-docs.env.example`. Neither is provisioned by adopting this MINOR; both are
per-machine and checked unconditionally per the 1.4.0 external-dependency convention.

Upgrade steps (memex-upgrade) — optional adoption:
1. Offer the spoke the raw-document store. If adopted:
2. Seed and **commit** the helper at `.memex/bin/sync-raw-docs` (`chmod +x`) from canonical
   `memex/bin/sync-raw-docs`.
3. Add a `## Raw document store` section to the spoke's root `CLAUDE.md` using the **in-place,
   repo-relative** helper path (`.memex/bin/sync-raw-docs`) — **not** `~/.claude/bin/` — plus a
   request-triage bullet (check/sync before concluding a raw doc is absent) and a Node-structure
   bullet referencing `.raw-docs/<node-path>/`.
4. Add `/.raw-docs/` and `/.raw-docs.env` to `.gitignore`. *(Superseded by 2.0.0: the store is
   `raw-docs/` — a spoke adopting this MINOR at 2.0.0 or later ignores `/raw-docs/` instead.)*
5. Machine-local setup stays the user's: `~/.claude/raw-docs.env` (`RCLONE_REMOTE`) + rclone
   credentials (see `memex/bin/raw-docs.env.example`); the agent validates at runtime and asks when
   unconfigured. Record the adopted MINOR in `.memex/version`.

### 1.0.0 — baseline (initial versioned pattern)

The pattern as defined by decisions **D1–D21** in `DECISIONS.md`. This is the first versioned
release; there are no pre-1.0 spokes to migrate, so no upgrade steps. The baseline comprises:

- Two orthogonal axes — IS-A (inherited scope) + USES (`reads:`/`writes:` edges) (D1–D3).
- Arbitrary-depth, additive inheritance; explicit `parent:` frontmatter; scopes (D2, D3, D8).
- Three canonical docs split: operational `ARCHITECTURE.md`, portable `DESIGN.md`, ADR
  `DECISIONS.md` (D4).
- Node types method / artifact / context; singletons; shared-vs-private artifact promotion.
- Heavyweight procedures as fan-out skills / context firewall (D10).
- Decaying artifacts: per-entry freshness stamp, eventual consistency (D11); small-input derived
  output may be persisted (D12).
- Repo-wide agent-conduct floor in the always-loaded root, inherited and specializable (D13);
  web tools the floor depends on are pre-authorized (D14).
- Primary firsthand observation as top source tier, harvested into artifacts (D15).
- Cross-session continuity register (D16).
- Sensitive content in a bounded encrypted carve-out with a readability gate (D17).
- Discussed ≠ adopted: surfaced suggestions default to unadopted until confirmed (D18).
- Composition-by-reference: normalize an artifact into atomic entries composed by reference (D19).
- Evaluation loop: a dedicated method node propagates periodic verdicts back into artifacts (D20).
- The pattern is named **memex** (D21).

<!-- Append new versions here, newest first. Template:

### X.Y.Z — <short title>  (MAJOR | MINOR)
Source: DECISIONS.md D## · generalized from <spoke> by memex-generalize on <date>.
What changed: <one paragraph>.
Upgrade steps (memex-upgrade):
1. <imperative step>
2. …
-->
