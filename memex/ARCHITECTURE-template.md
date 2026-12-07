# Repository Architecture — how this knowledge base is organized

<!-- SEEDED TEMPLATE — this file is copied into a spoke by memex-bootstrap and re-synced by
     memex-upgrade on MAJOR pattern bumps. It is the operational spec the spoke's agent reads
     at runtime. Fill the bracketed placeholders and add concrete first-instance examples as
     the repo grows; do NOT edit the mechanics (they are governed by the canonical pattern). -->

This repo is a **memex** — a living-memory knowledge base. It captures both **accumulated
knowledge** and **the processes used to accumulate it**, organized so that a session can pull
the relevant pieces into context — like books off a library shelf — and apply them to the
problem at hand. ("Memex" is the name of the general pattern.)

This document is **operational**: it describes how *this* repo is structured and maintained,
day to day. For the abstract, portable pattern behind it, and the rationale for structural
choices, see the canonical `DESIGN.md` / `DECISIONS.md` in the pattern hub — you do not need
either to operate this repo; they are inert during ordinary use.

---

## The unit: nodes

A **node** is a directory with a `CLAUDE.md` (its instructions plus its axis declarations in
frontmatter) and whatever assets it owns. Every node is exactly one type:
- **method** — a reusable procedure: *how* to do something. Carries the reasoning and
  conversation flow. A session entry point. A method runs in two weights: lightweight work stays
  conversational; a **heavyweight pass** that would pull a large volume of raw input into context
  is **dispatched to a skill that fans out sub-agents** (each returns only a compact synthesis,
  keeping raw content out of the main session). The skill executes the node's methodology; the
  node names the skill and the artifact it writes. A fan-out states three bounds at dispatch:
  **depth** (a sub-agent returns to the dispatcher; it does not fan out again), **tier** (every
  spawn names its model — an omitted one is inherited from the parent), and **effort** (a
  source/fetch budget and a bounded return length, so an agent stops on its budget). The context
  firewall protects the dispatching session; these three protect the run. A method may also be an
  **evaluation loop** — a dedicated node that captures verdicts at a periodic review and
  propagates them, via its `writes:` edges, back into the artifacts it maintains, so those
  artifacts stay current instead of decaying into a stale snapshot. Such a loop keeps its
  **signals separate** — never blended into one score, ranked by trustworthiness rather than
  averaged, each failure tagged with a failure mode so it routes to a specific entry — and scores
  against a **held-out set disjoint from the material that built the artifact**, tiered by
  difficulty, with a full re-run gating each fix so a regression blocks it. A method may instead
  be an **export method** — one whose only output is a self-contained, point-in-time bundle of an
  artifact for use outside this repo (see the rules of thumb below); it `reads:` its sources and
  `writes:` nothing here, the mirror image of an evaluation loop.
- **artifact** — governed, evolving data: a living document, catalogue, or profile. Its
  `CLAUDE.md` carries **only its read/write protocol** — layout, dedup/identity rules, changelog
  policy, freshness/decay policy (per-entry staleness stamping where facts decay; reads are
  provisional, corrected by re-verification at use), how a writer must update it. No domain
  reasoning. Multiple nodes may write to it; the artifact governs how. This is the composability
  primitive. An artifact may also be **normalized into atomic entries** — one recurring unit per
  file (identity = category + name) — that other data composes **by reference**, so improving one
  entry propagates to every composite that uses it; factor a unit out only when it recurs across
  composites.
- **context** — fixed configuration for a specific instance: the standing parameters that wrap
  methods and artifacts for one situation. A natural entry point; pointing a session at it
  activates the right set of nodes. Either a **bounded instance** (a dated event) or a
  **perpetual configuration**.

Nothing loads automatically — the agent is the router.

## How nodes relate: two axes

A node relates to other nodes along **two orthogonal axes**, and has both at once.

### IS-A — hierarchy (inherited context)

A node may be a more specific instance of a parent, **inheriting** the parent's instructions and
adding its own. Inheritance here is:

- **Arbitrary-depth** — chains nest as deep as the knowledge does, not just one level.
- **Additive and specializing** — each level adds genuine, more-specific context and may refine a
  shallower level. Both layers are active context.
- **Always inheritance** — if a directory is nested under a scope, the child inherits that scope's
  instructions. There is no "organizational nesting without inheritance" here.

Intermediate levels are **scopes** (the domain `CLAUDE.md` files): they contribute inheritable
instructions downward, are never session entry points, and declare no USES edges. The **root** is
the top scope: besides the node index and operating conventions it carries the repo-wide
**`## Agent conduct`** defaults (inquisitive partnering, recency/factuality, source-reliability
floor, integration-opportunity highlighting, discussed ≠ adopted — surfaced suggestions default
to *unadopted* and are marked as such until the user confirms — and technical decisions posed,
not taken: a genuine implementation fork encountered mid-task is presented as options with
reasoning rather than decided unilaterally, and unsupplied facts marked rather than invented —
a fact not given is written in place as a `[NEEDS: ...]` gap marker, carried through every
downstream stage, and counted on the deliverable rather than dropped), inherited by every node
and specializable with
stricter rules. The read-only web tools (`WebSearch`, `WebFetch`) that the
recency/source-reliability floor depends on are pre-authorized in `.claude/settings.json` so
verification is not prompt-gated.

The IS-A parent is declared **explicitly** in frontmatter:

```yaml
parent: <path to the parent scope or node>
```

so the chain is navigable bottom-up, not inferred from the directory path. To act on a node,
**walk its `parent:` chain upward and read every ancestor `CLAUDE.md` before acting**.

### USES — lateral edges (fetched dependencies)

Independently of the hierarchy, a node may **use** other nodes by pulling their content into
context. Edges are directed with read/write semantics:

```yaml
reads:
  - <node path>
writes:
  - <node path>        # write-back follows the target artifact's own protocol
```

- A method declares what it `reads:` and `writes:`. An artifact declares nothing about consumers —
  only its own protocol.
- Write-back across an edge is allowed and immediate (a session that surfaces a durable insight
  writes it into the target artifact per that artifact's protocol).
- Both declarations must agree with **one imperative line in the node body** restating the
  critical edges — the fallback when a node is worked without the index.

IS-A governs *what context is inherited*; USES governs *what content is fetched*.

## Routing — how a session pulls in context

1. **The node index lives in the root `CLAUDE.md`** and is always in context: per node, its type,
   path, one-line summary, and routing keywords. Cheap enough to always load.
2. **At session start / on a new topic**, match the topic against the index keywords to find the
   entry node(s).
3. **Announce the load plan** before reading — one line naming every node about to be pulled in,
   its type, and why — **and record it**: append one line to the routing record
   (`.memex/routing-log.jsonl`, JSONL, exactly these fields: `session_id`, `timestamp`,
   `topic_text`, `matched_nodes`, `chosen_nodes`, `expansion`, `correct` (null until the user
   confirms or corrects the route), `corrected_to`, `notes`). Append-only. A hook blocks node
   reads until the session's line exists (see *Enforcement hooks*). Write it with
   `.memex/bin/route-log` fed a heredoc of the JSON: the helper stamps the real UTC time and
   validates the schema, and it is the one Bash command naming node paths that the gate lets
   through (the agent has no clock; hand-written timestamps drift by hours).
4. **Read the entry node's `CLAUDE.md`**, then **follow both axes transitively**: walk the
   `parent:` chain upward for inherited scope, and follow `reads:` / `writes:` edges for
   dependencies. Read before acting.
5. **Load lazily** — pull bulky assets only when the task needs them.
6. **Announce additional loads mid-session** in one line, so context expansion is visible.

> **Caveat (current Claude Code behaviour):** ancestor `CLAUDE.md` files auto-load only off the
> working-directory chain, and sessions here launch from the repo root. So both inheritance (the
> `parent:` walk) and edge-following are **agent-mediated**, not automatic — no engine traverses
> the frontmatter today. The weakest hop is topic → entry node, a judgment against the index
> keywords; routing reliability is mostly a function of **keyword quality** in the index. The
> frontmatter axes exist so a future routing skill or script can traverse them deterministically.

**Invocation skills (optional second routing surface).** A method node meant as a *direct* entry
point may also be exposed as a thin skill in `repo-skills/` (symlinked to `.claude/skills/`): a
trigger description in the user's phrasing, plus "read this node's `CLAUDE.md` and follow it" and a
line naming its key edges — **no forked procedure**. The harness matches the skill description
directly, backstopping the weak topic → entry-node keyword hop above. Add one only for a node a
user would invoke by name; a node reached only via another node's `reads:` edge needs none.

**Seeded skills (from the pattern hub).** `repo-skills/` also holds skills the pattern seeds rather
than the repo authors — currently `add-node`, which grills a new node's type, `parent:`, and
`reads:`/`writes:` edges before scaffolding it and registering it in the index. Use it to add a
node; do not scaffold one by hand. These are refreshed by `memex-upgrade`, so a local edit to one
will be reported as divergence — a change wanted in every memex belongs in the hub (via
`memex-audit` / `memex-generalize`), not in this copy.

## Enforcement hooks

The session protocol is enforced mechanically, not only stated. `.memex/hooks/memex_hooks.py`
(seeded from the pattern hub, stdlib Python) is registered in the committed
`.claude/settings.json`, so every clone on every machine, and cloud sessions, run it with no
install beyond one workspace-trust prompt per machine:

- **Session start:** pulls (fetch + fast-forward), activates the git checks for this clone
  (`core.hooksPath` → `.memex/git-hooks`), moves legacy machine-level files into `.memex/local/`,
  and injects the protocol checklist plus the active continuity-register logs.
- **Each prompt:** reports the current time — UTC, the machine's zone, and the local time of each
  context matched by `active_context_glob` whose date window covers today in its own `time_zone` —
  and re-pulls when the last pull is older than the configured staleness.
- **Before a tool call:** reading or editing a node file is denied until this session has appended
  a valid line to the routing record. A Bash command counts as touching nodes when its text names
  a node path; `git` commands and a lone `.memex/bin/route-log` heredoc are exempt.
- **End of turn:** blocked while the session has no routing line, has touched no continuity-register
  log (under `register_dir`; by default the seeded `conversation-register/` node), has uncommitted or unpushed changes of its own, or cites a bare reference code (a decision
  number with no name beside it). At most three blocks per prompt, so a turn is never trapped.
- **`git commit`:** memory topic files and the routing record are append-only; new routing lines
  must match the schema; node frontmatter must parse with existing `parent:`/`reads:`/`writes:`
  targets; the optional index check must pass; `.env`, `raw-docs/` and `.memex/local/` never enter.

Also seeded: copies of the operator's fan-out and git-safety guards in `.memex/hooks/guards/`
(need `jq`; they skip without it), refreshed on every upgrade. Every hook runs through the
launcher `.memex/hooks/run`, which puts the usual install locations on the path (GUI-launched
harnesses lack the login path). Per-repo values live in the committed `.memex/hooks.json` (every
key optional: `routing_record`, `register_dir`, `non_node_dirs`, `index_check`, `extra_codes`,
`pull_stale_minutes`, `raw_docs_remote`, `active_context_glob`, `active_dates_field`). A context
matched by `active_context_glob` carries its window in frontmatter as
`<active_dates_field>: {start: YYYY-MM-DD, end: YYYY-MM-DD}` (inclusive; the field defaults to
`active_dates`) and its IANA zone as `time_zone`; omitting the window means it is never active.
A hook that errors fails open; the session-start hook
lists anything the machine or clone lacks (interpreter, `jq`, rclone or its remote, raw-docs
config, git checks off, index check unable to run) with the exact fix.

**On a new machine:** pull, open a session in the repo, accept the one-time trust prompt, and
fix whatever the session-start hook lists. Not automatable: that prompt, rclone's credentials,
and commits made in a clone before its first session (run
`git config core.hooksPath .memex/git-hooks` to cover those). Do not edit the seeded scripts here — upgrade reports divergence; change them in the hub.

**`.memex/` layout.** Committed: `version`, `bin/` (helpers, including `route-log`), `hooks/` (it
ignores its own Python bytecode through `hooks/.gitignore`), `git-hooks/`,
`hooks.json`, `routing-log.jsonl`. Not committed: `local/` — per-clone, machine-local files
(raw-docs config, sync baseline, hook session state). It ignores itself (`local/.gitignore` is
`*`), so it needs no root `.gitignore` entry and never shows as a change.

## Node directory shape

```
<domain>/                      ← a scope (IS-A level): conventions inherited downward
├── CLAUDE.md                  ← domain conventions; not a node; parent: <root or parent scope>
├── <method-node>/
│   ├── CLAUDE.md              ← role, procedure, flow; parent:, reads:, writes: frontmatter
│   ├── assets/                ← data the method privately owns (not shared → stays here)
│   └── memory/                ← provenance (exploration-log) + node-scoped decisions
├── <artifact-node>/
│   ├── CLAUDE.md              ← read/write protocol ONLY (layout, dedup, changelog rule)
│   └── <data files>           ← the governed content
└── <context-node>/
    ├── CLAUDE.md              ← standing config + activation set; parent:, reads: frontmatter
    ├── assets/
    └── memory/
```

Rules of thumb:
- An artifact **shared** by more than one method is its own artifact node. An artifact **private**
  to one method stays as `assets/` inside that method. Promote it the moment a second node needs
  it.
- Provenance (`exploration-log.md`, source UUIDs) and node-scoped design rationale
  (`memory/decisions.md`) are not instructions — keep them in the node's `memory/`, not its
  `CLAUDE.md`. These per-node decisions are subject-scoped and never leave this repo; model-level
  decisions about the *pattern* live in the pattern hub, not here.
- **Singletons:** a self-contained topic with no siblings and no cross-cutting edges does not need
  a multi-node domain wrapper — its top-level directory *is* the node, carrying the type
  frontmatter and owning `assets/`/`memory/` directly. Wrap it in a domain only if it grows
  siblings.
- **Bulk datasets:** an artifact whose canonical content is thousands of imported, machine-
  generated records is **tiered**, not stored as one file: (1) verbatim source responses,
  gitignored — insurance, everything else rebuilds from them; (2) the **committed source of
  truth** — one normalized record per line, plain text, sharded on a natural key, with recurring
  sub-entities normalized into their own table and referenced by id; (3) a gitignored,
  **rebuildable** local query index for aggregation — derived, never authoritative, normal to be
  absent on a fresh clone; (4) **committed** markdown rollups derived wholesale from tier 2 — the
  default read. The artifact's protocol ranks these tiers and requires reading the cheapest one
  that answers the question. Such an artifact is written **only** by its importing method, never by
  hand; derived tiers are regenerated wholesale, never patched; a manual correction to tier 2 is
  noted in the importing node's `memory/`, because a rebuild from tier 1 would silently discard it.
  Absence of a record means *not captured*, never *did not happen*.
- **Export bundles:** a method that snapshots an artifact for use outside this repo writes its
  bundle to a staging directory the method owns, **rebuilt in full on every run** (remove, then
  recreate — never a partial merge of two vintages). The bundle copies **only committed, already
  sanitized artifact files** — never the raw-document store or an encrypted carve-out — and stops
  and flags rather than exporting anything that should not leave. It carries a **provenance block**
  on its face: export date, source commit (marked dirty when exported from uncommitted edits), and
  each source file's freshness stamp. It is named **differently from the live node** it came from,
  so both can sit in one session without the agent having to choose between two things it cannot
  tell apart, and it states plainly that it is a snapshot: it does not read the memex at use time
  and corrections made against it are not written back. Refresh by re-running the method, never by
  editing the bundle.
- **Bulky/private raw inputs:** a node whose raw inputs are too large or private to version may
  reference a subdirectory of the gitignored raw-document store (`raw-docs/<node-path>/`) instead
  of, or alongside, `assets/` — documenting the path in its own `CLAUDE.md` the same way `assets/`
  is. The store is **not** dot-prefixed: it holds content, and content must stay visible in
  vault-style browsers that hide dot-directories. The store's sync helper is committed at
  `.memex/bin/sync-raw-docs` (scaffolding, alongside `.memex/version`) and invoked repo-relative;
  the only config it needs is the remote name, in this clone's `.memex/local/raw-docs.env`
  (hidden, never committed; written automatically when `.memex/hooks.json` sets
  `raw_docs_remote`). It finds rclone itself; the remote's credentials and encryption keys
  stay in rclone's own configuration. A repo still holding the legacy `.raw-docs/` runs `.memex/bin/migrate-raw-docs-dir`
  to move it. (See DESIGN.md.)

## Evolving the repo itself

Changes to the repo's *content* (new findings, new nodes, node data) are ordinary work — commit
and push as you go. Changes to the repo's *structure or behavior* (node types, the axes,
inheritance, routing, this document) are **meta-work on the pattern**: they belong in the pattern
hub, surfaced from this repo with **`memex-audit`** and folded into canonical with
**`memex-generalize`**, then propagated back to this repo with **`memex-upgrade`**. This repo's
pattern version is recorded in `.memex/version`.

## Repo conventions

Living memory: commit and push after every meaningful unit of work. Work on `main`, no PRs, no
feature branches. A step is done only when committed AND pushed. See root `CLAUDE.md`.
