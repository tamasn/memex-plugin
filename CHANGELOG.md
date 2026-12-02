# Changelog

What changed in each release of the memex plugin, newest first.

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
