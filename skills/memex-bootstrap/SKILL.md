---
name: memex-bootstrap
description: Seed a new memex repository (a "spoke") from the canonical pattern hub. Copies ARCHITECTURE.md + root CLAUDE.md from the canonical templates, writes infra invariants (.gitignore, .claude/settings, skills symlink, repo-skills/), seeds the enforcement hooks, guards and git pre-commit check and the continuity-register node they require, and stamps .memex/version. Creates no domain nodes. Idempotent: re-running audits each item. Successor to setup-mind-graph.
disable-model-invocation: true
user-invocable: true
model: sonnet
effort: medium
---

# Memex Bootstrap

Seed a new **memex spoke** from the canonical pattern hub. A memex is a personal knowledge base
organized as composable typed nodes (see the canonical `DESIGN.md`). This skill sets up a repo's
**supporting infrastructure and pattern documents** — not any domain content.

## Entities

- **Hub** — the memex plugin, which ships this skill and the canonical pattern together. The
  canonical dir is `${CLAUDE_SKILL_DIR}/../../memex/` (inside the plugin root; no configuration
  needed).
- **Spoke** — the target repo being seeded: the **current working directory**. It ends up fully
  self-contained — it runs from its own files with zero dependency on the hub.

The only thing the spoke stores about the pattern is its version stamp, `.memex/version`. It is a
number, not a pointer to the hub.

## Canonical inputs (read-only)

| Hub file | Seeded into spoke as |
|----------|----------------------|
| `memex/ARCHITECTURE-template.md` | `ARCHITECTURE.md` |
| `memex/CLAUDE-template.md` | `CLAUDE.md` (root) |
| `memex/VERSION` | `.memex/version` (verbatim string) |
| `memex/skills/<name>/` | `repo-skills/<name>/` (canonical seeded skills) |
| `memex/hooks/memex_hooks.py`, `memex/hooks/run`, `memex/hooks/.gitignore`, `memex/hooks/tests/test_memex_hooks.py` | `.memex/hooks/` (same names) |
| `memex/nodes/conversation-register/` | `conversation-register/` |
| `memex/git-hooks/pre-commit` | `.memex/git-hooks/pre-commit` |
| `memex/bin/route-log` | `.memex/bin/route-log` |
| `guards/*.sh` (plugin root, beside `memex/`) | `.memex/hooks/guards/` |
| `memex/hooks/hooks.json.example` | `.memex/hooks.json` (without `$comment`) |
| `memex/hooks/settings-hooks.json` | the `hooks` object of `.claude/settings.json` |

`DESIGN.md`, `DECISIONS.md`, `MIGRATIONS.md` are **hub-only** and never copied — a spoke's agent
never reads them at runtime. This skill reads `MIGRATIONS.md` for the enforcement steps it shares
with `memex-upgrade` (Step 10).

## Setup steps

Run each step idempotently — if the target exists, audit it (report found / created / updated),
never clobber user content.

### Step 1 — Verify git repo
Run `git rev-parse --git-dir` in the spoke. If it fails, stop and tell the user to run `git init`
first. This skill only operates inside a git repository.

### Step 2 — Resolve canonical dir
`CANON="${CLAUDE_SKILL_DIR}/../../memex"`. Verify `$CANON/VERSION`, `$CANON/ARCHITECTURE-template.md`,
`$CANON/CLAUDE-template.md`, `$CANON/MIGRATIONS.md`, `$CANON/hooks/`, `$CANON/git-hooks/`,
`$CANON/bin/route-log`, `$CANON/nodes/conversation-register/` and `$CANON/../guards/` exist. If not, stop — the memex plugin install is incomplete.

### Step 3 — ARCHITECTURE.md
If it exists: note it, skip (the spoke may have a customized copy). If missing: copy
`$CANON/ARCHITECTURE-template.md` → `ARCHITECTURE.md`. Tell the user to fill the bracketed
placeholders as the repo grows; the mechanics are pattern-governed and re-synced by `memex-upgrade`.

### Step 4 — Root CLAUDE.md
If it exists: note it, skip (it may hold a curated node index). If missing: copy
`$CANON/CLAUDE-template.md` → `CLAUDE.md`. Tell the user the conduct floor is in
place; fill Purpose and grow the index as nodes are added. The index starts with
one row, the continuity register seeded in Step 10.

### Step 5 — .gitignore
Two invariants every memex needs: `*/.env` and `.claude/settings.local.json`.
If it exists: ensure both lines are present, adding only the missing ones; touch nothing else.
If missing: create with exactly those two lines.

### Step 6 — .claude/settings.json
If missing (create `.claude/` if needed), write the permissions below, then add the hook wiring as
for an existing file. If it exists, leave its permissions alone. Either way, merge the `hooks`
object of `$CANON/hooks/settings-hooks.json` into it by the rule of `MIGRATIONS.md` 3.0.0 upgrade
step 5. Permissions for a new file:
```json
{
  "permissions": {
    "allow": [
      "Bash(git pull:*)", "Bash(git add:*)", "Bash(git commit:*)", "Bash(git push:*)",
      "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)",
      "Read", "Grep", "Glob", "WebSearch", "WebFetch",
      "Write(**/CLAUDE.md)", "Edit(**/CLAUDE.md)",
      "Write(**/memory/**)", "Edit(**/memory/**)",
      "Write(**/assets/**)", "Edit(**/assets/**)"
    ]
  }
}
```
The `**/` globs are deliberate: nodes live at any depth, and `**/CLAUDE.md` also covers the root.
`WebSearch`/`WebFetch` are pre-authorized because the agent-conduct recency/source-reliability
floor depends on them (they must not be prompt-gated).

### Step 7 — .claude/settings.local.json
Gitignored, machine-specific. If it exists: note it, skip. If missing:
```json
{ "permissions": { "allow": [ "Bash(git fetch:*)" ] } }
```

### Step 8 — .claude/skills symlink
Check `.claude/skills` resolves to `../repo-skills`. If missing/broken:
`ln -sf ../repo-skills .claude/skills`. If it points elsewhere: report and ask before replacing.

### Step 9 — repo-skills/ + canonical seeded skills
Ensure `repo-skills/` exists — it holds the spoke's *own* Claude Code skills, surfaced at the
standard path via the Step 8 symlink. The memex-* skills are **not** vendored into the spoke; they
live in the hub so they can operate any spoke from outside (that is meta-work on the pattern).

Then seed the **canonical skills**: for each directory under `$CANON/skills/`, copy it to
`repo-skills/<name>/`. These are domain-free pattern operations that must work in a spoke with no
hub checkout — currently `add-node`. If a target already exists and differs, **do not overwrite**:
report the divergence and ask (a spoke may legitimately have specialized its copy).

### Step 10 — Enforcement hooks
The session protocol is enforced by hooks that live in the spoke (canonical `DESIGN.md`,
"Mechanical enforcement"; `DECISIONS.md` D34). Apply `MIGRATIONS.md` 3.0.0 upgrade steps 1–4a to
the spoke: the hook script, launcher, ignore file, tests and git pre-commit check into `.memex/`,
the plugin's guards into `.memex/hooks/guards/`, `.memex/hooks.json` from the example, an empty
routing record, and the continuity-register node the end-of-turn hook requires (step 4a;
`DECISIONS.md` D39). Also copy `$CANON/bin/route-log` → `.memex/bin/route-log` (`chmod 755`),
the helper that writes the routing line (`MIGRATIONS.md` 3.4.0). The settings wiring is Step 6.

Then, from the spoke root:
1. Run `python3 .memex/hooks/tests/test_memex_hooks.py`; it must pass before continuing.
2. Run `sh .memex/hooks/run session-start < /dev/null`. It turns the git checks on in this clone
   (`core.hooksPath` = `.memex/git-hooks`) and prints `MEMEX SETUP PROBLEMS` lines for anything
   this machine lacks, such as `jq`, each with its fix. Relay those lines to the
   user; never install anything here. Before the spoke's first commit, or while it has no remote,
   its pull line reports a failure; that is expected here. Its per-clone state goes to
   `.memex/local/`, which ignores itself.

### Step 11 — .memex/version
Create `.memex/` and write `.memex/version` with the exact contents of `$CANON/VERSION`. This
records the pattern version the spoke was built against. (Adopted optional MINORs, if any, are
appended by `memex-upgrade` later.)

### Step 12 — Report and commit
Print an audit table (Item | Status) for steps 3–11. Then, in the spoke, stage and commit the
tracked files (skip `.claude/settings.local.json` — gitignored; leave out `conversation-register/`
when Step 10 seeded nothing there):
```
git add ARCHITECTURE.md CLAUDE.md .gitignore .claude/settings.json .claude/skills repo-skills/ \
  .memex/version .memex/hooks/memex_hooks.py .memex/hooks/run .memex/hooks/.gitignore \
  .memex/hooks/tests/test_memex_hooks.py .memex/hooks/guards/ .memex/git-hooks/ .memex/hooks.json \
  .memex/bin/route-log \
  conversation-register/ \
  <the `routing_record` path in .memex/hooks.json, else its default in .memex/hooks/memex_hooks.py>
git commit -m "infra: bootstrap memex spoke (pattern <version>)"
git push origin main    # only if a remote is configured
```
Report the seeded pattern version. Next step for the user: start adding domain nodes and populate
the node index in `CLAUDE.md`.
