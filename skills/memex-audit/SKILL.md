---
name: memex-audit
description: Read-only survey of a memex spoke for structure that could be generalized into the canonical pattern. Compares the spoke's ARCHITECTURE.md, conduct block, node conventions, and repo-skills against canonical DESIGN/ARCHITECTURE-template, and emits a ranked candidate report. Changes nothing. Feeds memex-generalize. The "notice meta-work" half of the retired design-mode skill.
disable-model-invocation: true
user-invocable: true
model: sonnet
effort: high
---

# Memex Audit

**Read-only.** Survey a memex **spoke** (the current working directory) for structural patterns
that have emerged locally and could be **generalized** into the canonical pattern — then report
them as candidates. This skill writes nothing; `memex-generalize` performs any promotion, under
explicit approval.

This is the review half of the retired `design-mode` skill: it surfaces meta-work opportunities
without committing to them.

## Entities

- **Spoke** — the repo under audit: the current working directory. Holds domain content plus its
  seeded `ARCHITECTURE.md`, root `CLAUDE.md` (conduct + node index), and `.memex/version`.
- **Canonical** — `${CLAUDE_SKILL_DIR}/../../memex/`: `DESIGN.md`, `DECISIONS.md`,
  `ARCHITECTURE-template.md`, `CLAUDE-template.md`, `MIGRATIONS.md`, `VERSION`. This path resolves
  inside the installed memex plugin; no machine-level link is needed. If those files are missing,
  stop — the plugin install is incomplete.

## What counts as a generalization candidate

A structural element present in the spoke that is **not** yet reflected in canonical, and can be
stated with **no domain content**. Concretely, look for:

1. **New structural mechanics** — a node-type usage, axis convention, routing rule, or directory
   convention in `ARCHITECTURE.md` (or in how nodes are actually laid out) that has no analog in
   canonical `DESIGN.md` / `ARCHITECTURE-template.md`.
2. **Conduct-floor additions** — rules in the spoke's root `## Agent conduct` block absent from
   `CLAUDE-template.md`'s conduct floor.
3. **Reusable skill shapes** — a skill in the spoke's `repo-skills/` whose *shape* (not its domain
   logic) is a general capability other memexes would want.
4. **Recurring node patterns** — an idiom repeated across several nodes (e.g. a standard `memory/`
   layout, an evaluation-loop wiring) that deserves to be named in canonical.

**Not** a candidate: anything that only makes sense with this spoke's domain; a one-off; content
(findings, catalogue entries, node data). When unsure whether something is domain-bound, flag it
as low-confidence rather than dropping it.

## Procedure

1. **Read the spoke.** Read `ARCHITECTURE.md`, root `CLAUDE.md` (esp. the conduct block and node
   index), `.memex/version`, and skim `repo-skills/*/SKILL.md`. Sample a handful of node
   `CLAUDE.md` files to see conventions in practice. For a large spoke, fan out read-only
   sub-agents per domain and have each return a compact list of structural observations (no raw
   dumps) — a context firewall, per the pattern's own execution-weight rule.
2. **Diff against canonical.** For each observed structural element, check whether canonical
   already covers it. Read `DESIGN.md` + `ARCHITECTURE-template.md` + the `MIGRATIONS.md` baseline
   to know what's already in-pattern.
3. **Classify each gap** as a candidate with a proposed semver tier:
   - **MAJOR** — would change a required layout/behavior existing spokes must migrate to.
   - **MINOR** — an additive, optional construct.
   - (PATCH-level wording gaps: mention briefly, not as formal candidates.)
4. **Assess domain-strippability** — can it be stated generically? If only partially, say what
   would need abstracting.

## Output

Emit a **candidate report** (to the chat; optionally also write to
`${TMPDIR:-/tmp}/memex-audit-<spoke>.md` for handoff). Rank most-promising first. Per candidate:

- **Title** — one line.
- **Where** — file(s) / node(s) in the spoke where it appears.
- **What** — the general mechanic, stated domain-free (or noting what still needs abstracting).
- **Why generalize** — what other memexes gain.
- **Proposed tier** — MAJOR / MINOR, with a one-line rationale.
- **Confidence** — high / medium / low (low = might be domain-bound).

End with an explicit note: **nothing was changed; run `memex-generalize` on an approved candidate
to fold it into canonical.** Do not upgrade any candidate to "adopted" — per the discussed ≠
adopted floor, a surfaced candidate is a proposal until the user picks it.
