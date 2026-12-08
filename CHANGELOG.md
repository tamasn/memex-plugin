# Changelog

What changed in each release of the memex plugin, newest first.

## 0.3.0 — 2026-12-08

Pattern version 3.6.0: `sync-raw-docs` syncs only the raw-document store. Update the plugin, then
run `/memex:memex-upgrade` in each memex instance that has a raw-document store; an instance
without one can skip this version.

- `sync-raw-docs` accepts a local directory only when it names the store: `raw-docs`, or the
  legacy `.raw-docs` while it exists and `raw-docs` does not. Every local directory syncs to the
  same remote path, so any other directory would have been merged into the store, with deletions
  carried both ways. Any other directory, an absolute path included, now stops with an error
  before anything is created or synced. If you synced another directory this way, move what
  belongs in the store into `raw-docs/` first.
- When both `.raw-docs/` and `raw-docs/` exist, syncing `.raw-docs` stops and asks you to merge
  them by hand.

## 0.2.0 — 2026-12-07

Pattern version 3.5.0: three fixes found while upgrading a real memex instance, plus a bootstrap
gap. Update the plugin, then run `/memex:memex-upgrade` in each memex instance.

- Hook bytecode stays out of commits. A new `.memex/hooks/.gitignore` ignores the `__pycache__/`
  that `route-log` and the hook tests leave in `.memex/hooks/`. The upgrade copies it in and
  untracks any bytecode already committed there.
- The continuity register is seeded. The end-of-turn hook (pattern 3.0.0) requires a
  `conversation-register/` node. Bootstrap now creates it. A new standing upgrade step, which runs
  on every upgrade, creates any part that is missing and never overwrites an existing file. If
  `register_dir` points to a non-default path that does not exist, the upgrade asks how to create
  the register there.
- `sync-raw-docs` refuses an unknown verb. A local-dir argument that is empty or names no existing
  directory now stops with an error before anything is created or synced. Before, a mistyped verb
  such as `status` was taken as a new directory and synced. A local directory you name is no
  longer created for you, so create it first. The default `raw-docs` is still created.
- Bootstrap also seeds `.memex/bin/route-log`, which pattern 3.4.0 added without a bootstrap step.
  An instance bootstrapped at 3.4.0 gets it from the upgrade.

## 0.1.1 — 2026-12-02

Adds an eval suite. Update the plugin; nothing to re-run.

- The plugin now ships `evals/`, a suite for `claude plugin eval`. One case runs
  `/memex:memex-upgrade` outside a memex and checks that it points to `/memex:memex-bootstrap`. The
  other runs `/memex:memex-audit` and checks that it finds the canonical pattern inside the
  installed plugin. Nothing a memex instance runs has changed.

## 0.1.0 — 2026-11-29

Initial dev release. The memex personal knowledge-base pattern as a Claude Code plugin:
bootstrap, audit, upgrade and generalize memex instances, with session hooks that
enforce the pattern's protocol.
