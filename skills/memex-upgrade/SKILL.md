---
name: memex-upgrade
description: Bring a memex spoke up to a newer canonical pattern version. Reads the spoke's .memex/version, re-runs standing steps of entries it already has, walks MIGRATIONS.md entries newer than it, applies MAJOR migration steps (including re-syncing ARCHITECTURE.md from the template), offers MINOR adoptions, and bumps the stamp. Outbound from canonical to spokes (opposite direction from memex-generalize).
disable-model-invocation: true
user-invocable: true
model: opus
effort: high
---

# Memex Upgrade

Bring a memex **spoke** (the current working directory) up to a newer **canonical** pattern
version by applying the pending migrations.

**Direction:** canonical hub → spoke. (Opposite of `memex-generalize`.)

## Entities

- **Spoke** — the repo being upgraded: current working directory. Its version is in
  `.memex/version` (a semver string; may be followed by an adopted-MINOR list).
- **Canonical** — `CANON="${CLAUDE_SKILL_DIR}/../../memex"`, inside the installed memex plugin
  (no machine-level link needed): `VERSION`, `MIGRATIONS.md`, `ARCHITECTURE-template.md`,
  `CLAUDE-template.md`. The plugin's guard scripts sit beside it at `$CANON/../guards/`.

## Procedure

### Step 1 — Read versions
Read the version line of the spoke's `.memex/version` (call it `FROM`) and canonical `memex/VERSION` (`TO`). If the
spoke has no `.memex/version`, it may not be a bootstrapped memex — stop and suggest
`memex-bootstrap`. If `FROM > TO`, report that the installed memex plugin is older than the spoke
and stop.

### Step 2 — Verify external dependencies (runs unless Step 1 stopped)
External dependencies (DESIGN.md, "External dependencies"; MIGRATIONS.md field convention) are
per-machine, not per-repo-version — a spoke stamped at `TO` on one machine can still be missing
them on another. Run this step even when `FROM == TO`:

1. **Canonical present:** verify `$CANON` holds `VERSION`, `MIGRATIONS.md` and `DESIGN.md`. If
   not, stop — the plugin install is incomplete; reinstall the memex plugin. (No machine-level
   link is checked or created: the `~/.claude/memex` symlink was retired in 3.2.0.)
2. **Per MAJOR and adopted MINOR:** read the `External dependencies:` line (not every entry has
   one) of every MAJOR entry up to `TO` — a MAJOR is applied to every spoke, so a pending one's
   dependencies are needed by this run — and of each MINOR recorded in the spoke's `.memex/version`
   adopted-MINOR list. Skip a dependency a later entry declares no longer needed, and one that
   belongs to an optional construct the spoke does not have (such as the raw-document store's
   `rclone`). Verify each remaining dependency; offer to provision anything missing.
3. Report what was checked, what was already in place, and what was provisioned. This step never
   edits the spoke's committed files — every target here is machine-local and outside git.

### Step 3 — Re-run standing steps (runs unless an earlier step stopped)
A **standing step** is an upgrade step its entry marks "Repeat this step on every future upgrade
run" (MIGRATIONS.md, "Standing steps"), such as 3.0.0's guard refresh. For every entry the spoke
already has — each MAJOR at or below `FROM`, and each adopted MINOR — run its standing steps now,
in ascending version order. Skip a standing step when the spoke lacks what it refreshes (for
3.0.0 step 2: no `.memex/hooks/guards/`); a step that states its own condition, such as 3.0.0
step 4a, follows that condition instead. Entries above `FROM` run theirs in Step 6 or 7. A
standing step is safe to run unconditionally by definition, so it needs no go-ahead for what it
does, though it may ask the user a question; report every committed file it changed, and Step 9
commits them.

### Step 4 — Collect pending migrations
If `FROM == TO` and Step 3 changed nothing, report "already current" and stop. If `FROM == TO`
and Step 3 changed files, commit them as in Step 9 with the message
`memex: refresh standing steps (<TO>)`, then stop. If `FROM < TO`, gather from `MIGRATIONS.md`
every version entry with `X.Y.Z` greater than `FROM` and ≤ `TO`, oldest-first (apply in ascending
order). Classify each as MAJOR or MINOR from its heading.

### Step 5 — Present the plan
Print the ordered list of pending versions, each with title, tier, and a one-line summary of its
upgrade steps. **MAJOR** entries will be applied; **MINOR** entries will be *offered*. Get the
user's go-ahead before applying a pending entry (this edits the spoke's committed files).

### Step 6 — Apply MAJOR migrations
For each MAJOR entry in order, execute its **Upgrade steps** literally against the spoke. Common
step: **re-sync `ARCHITECTURE.md`** — reconcile the spoke's `ARCHITECTURE.md` with the current
`ARCHITECTURE-template.md`, preserving the spoke's filled-in placeholders and examples while
adopting the changed mechanics. Do the reconciliation carefully (the spoke's copy is customized);
show a diff and confirm if a merge is non-trivial. Apply other steps (file renames/relocations,
frontmatter-schema edits) as written.

### Step 7 — Offer MINOR adoptions
For each MINOR entry, describe the optional construct and ask whether to adopt it in this spoke. If
yes, apply its steps (including provisioning any `External dependencies:` it declares — fold this
into Step 2's check rather than duplicating it) and record the MINOR in `.memex/version`'s adopted
list. If no, skip — the version bump still proceeds (MINORs are optional).

### Step 8 — Bump the stamp
Write `TO` into the spoke's `.memex/version` (preserving the adopted-MINOR list). 

### Step 9 — Commit in the spoke
```
git add .memex/version <each path Steps 3, 6 and 7 touched>
git commit -m "memex: upgrade pattern <FROM> -> <TO>"
git push origin main    # if a remote is configured
```
Report what was applied, what was skipped (declined MINORs), and any manual reconciliation the user
should review.

## Notes

- Upgrade is **spoke-local** — it never edits canonical. Evolving the pattern is `memex-generalize`.
  Step 2's external-dependency provisioning writes outside the spoke
  (e.g. installing a binary an entry declares) — it is still machine-local, never canonical.
- If a MAJOR migration's reconciliation of `ARCHITECTURE.md` is ambiguous, prefer to stop and ask
  over silently overwriting the spoke's customizations.
