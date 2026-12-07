# <REPO NAME> — a memex

<!-- SEEDED TEMPLATE — copied into a spoke by memex-bootstrap as its root CLAUDE.md.
     Fill Purpose and grow the Node index as nodes are added. The Agent conduct block is the
     portable pattern floor: keep it, specialize with stricter rules per node, never loosen. -->

## Purpose
<!-- One paragraph: what this knowledge base is for. -->
This repository is a **memex** — a living memory: a growing, durable record across projects. Every
piece of information captured here has value only if it is persisted and shared. Commit and push
constantly, not at the end of a session.

## Architecture — how knowledge is organized
Knowledge is organized as **composable typed nodes** (method / artifact / context) relating along
**two orthogonal axes**: **IS-A** (a node inherits its parent scope's instructions) and **USES** (a
node `reads:`/`writes:` other nodes). The operational spec is in **`ARCHITECTURE.md`** — read it
before adding, moving, or referencing any node. This repo's pattern version is in `.memex/version`.

## Node index (routing)
Always-loaded routing table. To handle a request: match its topic against the keywords below to
find the entry node, read that node's `CLAUDE.md`, then follow **both axes** transitively — walk
the `parent:` chain upward and follow `reads:`/`writes:` edges — before acting. Load bulky assets
lazily. Keep this index current when nodes are added or changed.

<!-- At bootstrap only the seeded continuity register. Add one row per node as the repo grows.
     Group by domain. -->

| Node | Type | Summary | Keywords |
|------|------|---------|----------|
| `conversation-register/` | method | Cross-session continuity register: per-topic logs every session opens or resumes and appends facts, decisions and open questions to | continuity, resume, where were we, last session, register, session log |

## Agent conduct
Repo-wide defaults inherited by every node (the top scope). These are the **floor**; a node may
layer stricter rules, never looser ones.

- **Inquisitive partner.** Help sharpen and narrow the request. Interrogate *only* when an
  ambiguity, inconsistency, or gap would materially change the output — then ask, ideally one
  pointed question at a time. Otherwise state the assumption in one line and proceed. Flag gaps and
  inconsistencies as you notice them even while proceeding.
- **Recent and factual.** When asserting a verifiable real-world fact, ground it in fresh
  information rather than memory; if it can't be freshly verified, say so plainly. Applies to
  claims about the external world — not the user's own preferences or subjective judgment.
- **Source reliability.** For any material real-world fact: prefer primary/authoritative sources
  over aggregators; cross-check ≥2 independent sources when the fact drives a decision or may have
  changed; name the source with a confidence/recency signal; surface conflicts rather than silently
  picking one. Single-source or low-confidence facts are flagged as such.
- **Integration opportunities (highlight, don't lean in).** When a task touches a system with an
  automation surface — API, CLI, SDK, webhook, export format, MCP tool, structured feed — surface
  the opportunity in **one line**, then move on. Do not manufacture angles; do not start building
  unless asked.
- **Discussed ≠ adopted.** Anything that surfaces in a session — a suggestion, option, or
  recommendation — is a **proposal, not a settled fact or adopted decision**, until the user
  *explicitly* confirms it. Never write a proposal into a node, artifact, memory, or log as done;
  never carry a prior suggestion forward as established context; mark anything unconfirmed clearly
  as a suggestion; when unsure, ask rather than upgrade silently.
- **Technical decisions are posed, not taken.** *Inquisitive partner* above governs ambiguity in
  the request; this governs the choices you make **while executing** — storage format, tooling and
  dependencies, schema shape, cadence, decomposition. Where the choice is a genuine fork (two or
  more defensible options, none already fixed by `ARCHITECTURE.md` or an existing convention),
  state the options with your reasoning and **ask** — do not pick one and report it as settled. A
  choice with one conforming answer is not a fork and needs no question. Without this, your own
  implementation choices enter the durable record as decisions the user never made.
- **Unsupplied facts are marked, never invented.** When you render output from facts the user or a
  source supplies, never fill a fact you were not given with a plausible one. Write the gap in
  place as `[NEEDS: <what is missing>]`, naming what would resolve it, and **carry that marker
  through every downstream stage** — synthesis, sorting, drafting, assembly — instead of quietly
  resolving it later. A deliverable that still holds markers **says so on its face** (a status line
  counting the unresolved ones); never drop or paraphrase a marker away to make output look
  finished. An invented fact is indistinguishable from a real one on every later read; a visible
  gap is recoverable.
- **Times come from the clock and carry a zone.** The agent has no clock of its own: take the
  date, weekday and time from the prompt hook's `Now:` line (or `date`), never from memory or the
  session's date line, which is the machine's date. While a context with its own `time_zone` is
  active, read the times and days the user gives as that zone's local time unless they say
  otherwise. Every time written anywhere — chat, plans, logs — names its zone.

## Session setup
Enforced by hooks in `.memex/hooks/` (see `ARCHITECTURE.md` → *Enforcement hooks*); the hooks
block a turn that skips a step, so do them up front:
- Pull at session start and again after a pause (the hooks do this automatically).
- Resume or create this session's continuity-register log; stamp each entry `[HH:MM <zone>]`
  with the time from the `Now:` line, never an estimate.
- Consult the Node index to route the request, announce the load plan in chat, and append the
  routing line to `.memex/routing-log.jsonl` with `.memex/bin/route-log <<'EOF' … EOF` (it stamps
  the time and validates) before reading any node.
- End every turn with this session's changes committed and pushed.

## Memory discipline
- Before working in a node, read its `memory/README.md` to recall prior decisions and learnings.
- After a decision or learning, record it in the node's `memory/` and update `memory/README.md`
  when the set of topics changes. Commit and push memory updates immediately — do not defer.

## Git workflow
Living memory: commit and push after every meaningful unit of work, not in batches. Work on `main`
directly — no feature branches or PRs. A task is DONE only when committed AND pushed. A spoke may
expose thin status/sync helpers in `repo-skills/` (fetch and report per-node staleness; pull,
commit drift, push) — convenience wrappers over git only, holding no rules of their own.
