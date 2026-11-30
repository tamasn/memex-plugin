---
name: memex-generalize
description: Fold an approved generalization candidate into the canonical memex pattern. Edits DESIGN/ARCHITECTURE-template/CLAUDE-template as needed, appends a DECISIONS.md ADR entry, bumps memex/VERSION per semver, and appends a MIGRATIONS.md entry with upgrade steps. Author-only: writes into a memex source checkout whose path the user supplies, never into the installed plugin. The "record the decision" half of the retired design-mode skill. Inbound to canonical (opposite direction from memex-upgrade).
disable-model-invocation: true
user-invocable: true
model: opus
effort: high
---

# Memex Generalize

Fold an **approved** candidate (typically surfaced by `memex-audit`) into the **canonical**
memex pattern, and record it with a version bump. This is the write half of the retired
`design-mode` skill.

**Direction:** spoke candidate → canonical hub. (Do not confuse with `memex-upgrade`, which pushes
canonical → spokes.)

**Precondition — discussed ≠ adopted.** Only run this on a candidate the user has *explicitly*
approved for generalization. A candidate from an audit report is a proposal, not a decision.

**Author-only — write to a source checkout, never to the plugin.** The installed plugin
(`${CLAUDE_SKILL_DIR}/../..`) is a versioned cache copy that every plugin update replaces, and nobody
commits from it. Before writing anything:

1. Ask the user for the path of a **memex source checkout** — the git repository that holds the
   canonical pattern. Do not guess or search for one.
2. Locate canonical in it: `SRC=<path>/memex` if `<path>/memex/VERSION` exists, else `SRC=<path>`
   if `<path>/VERSION` exists (the user gave the `memex/` directory itself). Verify `$SRC` holds
   `VERSION`, `DESIGN.md`, `DECISIONS.md`, `MIGRATIONS.md`, `ARCHITECTURE-template.md` and
   `CLAUDE-template.md`, and that `git -C "$SRC" rev-parse --show-toplevel` succeeds. If any check
   fails, stop and report what is missing.
3. Refuse a `$SRC` that resolves inside `${CLAUDE_SKILL_DIR}/../..` (compare real paths).
4. If `$SRC/VERSION` differs from the installed `${CLAUDE_SKILL_DIR}/../../memex/VERSION`, report
   both and ask which to proceed from (the checkout may be ahead of, or behind, the install).

## Canonical targets (in `$SRC`)

| File | When to edit |
|------|--------------|
| `DESIGN.md` | The change is a portable mechanic — always update if the mechanic is new |
| `ARCHITECTURE-template.md` | The change affects the operational spec spokes run from (→ propagates to spokes via upgrade) |
| `CLAUDE-template.md` | The change adds/alters the conduct floor or the root skeleton |
| `DECISIONS.md` | Always — append one ADR entry |
| `VERSION` | Always — bump per semver |
| `MIGRATIONS.md` | Always for MAJOR/MINOR — append the version entry + upgrade steps |

## Procedure

1. **Restate the candidate** domain-free. If it still carries spoke-specific wording, abstract it
   now — canonical contains **no domain content**. Confirm the abstraction with the user if
   non-obvious.
2. **Decide the semver tier.** MAJOR (breaking; spokes must migrate — e.g. renamed/relocated
   required file, changed frontmatter schema or routing contract) · MINOR (additive optional
   construct) · PATCH (wording only; no MIGRATIONS entry, no upgrade). Read `VERSION` for the
   current version and compute the next.
3. **Edit the mechanic docs.** Apply the generalization to `DESIGN.md` and — if it touches the
   operational spec — `ARCHITECTURE-template.md` and/or `CLAUDE-template.md`. Keep prose consistent
   with the existing voice.
4. **Append the ADR.** Add a new `## D<next>` entry at the top of `DECISIONS.md`'s log (highest
   number first, matching existing order): the decision, its rationale, and the first spoke it was
   observed in. Use the next integer above the current highest D-number.
5. **Bump `VERSION`.** Write the new semver string.
6. **Append `MIGRATIONS.md`.** For MAJOR/MINOR, add a newest-first entry:
   ```
   ### X.Y.Z — <title>  (MAJOR | MINOR)
   Source: DECISIONS.md D## · generalized from <spoke> on <date>.
   What changed: <paragraph>.
   Upgrade steps (memex-upgrade):
   1. <imperative, spoke-relative step>   # MAJOR must include re-syncing ARCHITECTURE.md if it changed
   ```
   Write **concrete, mechanical** upgrade steps — `memex-upgrade` will execute them against real
   spokes. For a MINOR, note it is optional adoption. End a step that must run on every upgrade
   with "Repeat this step on every future upgrade run" (a standing step, per `MIGRATIONS.md`).
7. **Commit in the source checkout.** This change alters canonical pattern docs. Changes it
   implies to the memex-* skills themselves are a separate change in the same source checkout,
   not folded in here. Commit and push from the checkout:
   ```
   git -C "$SRC" add .
   git -C "$SRC" commit -m "memex X.Y.Z: <title> (generalized from <spoke>)"
   git -C "$SRC" push    # only if the checkout has a remote
   ```
8. **Report.** State the new version and remind the user to run `memex-upgrade` on existing spokes
   to propagate a MAJOR (or to offer a MINOR).

## Notes

- One candidate per run keeps the ADR and version bump clean. Batch only tightly-related changes.
- Do **not** touch any spoke here — generalize writes canonical only (in `$SRC`). Propagation is
  `memex-upgrade`, once the change is released in a new plugin version and installed.
