---
name: add-node
description: Add a new typed node (method / artifact / context) to the knowledge base. Routes it to the right scope, settles its type and its IS-A parent and USES edges, grills the definition one question at a time, scaffolds the node per ARCHITECTURE.md, registers it in the root node index, and commits. Use when adding a new capability, profile/catalogue, or instance configuration.
disable-model-invocation: true
user-invocable: true
argument-hint: "[what the node is for]"
model: opus
---

<!-- CANONICAL SEEDED SKILL — copied into a spoke's repo-skills/ by memex-bootstrap / memex-upgrade.
     Contains no domain content. A spoke may specialize it; edits meant for every spoke belong here
     in the hub, folded in via memex-audit / memex-generalize. -->

# Add Node

Create a new node in this knowledge base. The point of this skill is not to scaffold
directories quickly — it is to force a sharp definition *before* the node exists, and to
place it correctly in the model: the right **type**, the right **IS-A parent**, the right
**USES edges**. A mistyped or mis-placed node is the thing that wastes the most time
later, so the grill and the typing are the heart of this flow, not a formality.

Read `ARCHITECTURE.md` (node types, the two axes, directory shape, routing) and the root
`CLAUDE.md` (the node index and conventions) first. This skill MUST produce a node that
conforms to them. If those ever change, they win over this skill — flag the drift instead
of silently diverging.

> This is **content** work, not meta-work: you are adding knowledge, not changing how the
> repo works. (If adding the node forces a change to the model itself — a new node type, a
> new convention — stop and raise it; that is pattern meta-work, handled in the pattern hub
> via `memex-audit` / `memex-generalize`, not here.)

## Step 1 — Get the purpose
- If `$ARGUMENTS` is provided, treat it as the purpose. Otherwise ask:
  > In a sentence or two, what is this node for — what capability, body of knowledge, or
  > situation does it capture?

Ask, then wait for the answer.

## Step 2 — Settle the type
Decide which of the three node types it is, using the `ARCHITECTURE.md` definitions. This
is a real decision — propose a type with your reasoning, then confirm with the user:
- **method** — a reusable *procedure*: how to do something. Carries reasoning + conversation
  flow.
- **artifact** — governed, *evolving data*: a living profile, catalogue, or document. Its
  `CLAUDE.md` is a read/write protocol only, no domain reasoning. Pick this if other nodes
  will read or write a shared body of data.
- **context** — fixed *configuration for one instance*: standing parameters wrapping methods
  and artifacts (a bounded instance, or a perpetual configuration).

If the purpose secretly contains two of these (a procedure *and* the data it maintains),
that is usually a **method + an artifact** — say so; the artifact may need to be its own
node if anything else will read it (otherwise it lives as the method's private `assets/`).

If the node's canonical data is a **bulk imported dataset**, say so now — it is an artifact
with a tiered layout (raw / canonical / index / rollup, per `ARCHITECTURE.md`) and usually
implies a companion **method** node that owns the import.

## Step 3 — Place it (IS-A parent) and wire it (USES edges)
- **Scope / parent.** Which scope does it belong under? Match against the root node index.
  - Under an existing scope → `parent:` is that scope's directory (or an intermediate scope
    if one fits more specifically).
  - A self-contained topic with **no siblings and no cross-cutting edges** → a top-level
    **singleton** node: its directory is the node, `parent: .` (the repo root).
  - Starts a **new scope** → you will also create the scope `CLAUDE.md` (`parent: .`) and a
    new section in the index (Step 6). Confirm this with the user before creating a new scope
    rather than fitting an existing one.
- **USES edges.** What existing nodes must it `reads:` (e.g. a profile or reference it needs)
  and `writes:` (artifacts it updates, following their protocol)? List them as repo-relative
  node paths. Artifacts declare no consumers — only methods/contexts declare edges.

## Step 4 — Draft and grill the definition
Draft a terse definition to attack — Goal, Scope (in/out), what it reads/writes, and (for a
method) the procedure outline; (for an artifact) the layout + dedup/identity + changelog
rule; (for a context) the standing parameters + activation set.

Then pressure-test it: **one pointed question at a time, wait for the answer, then ask the
next** — never a batch. Target real weaknesses:
- Is the type right, or is this secretly two nodes?
- Is the `parent:` the most specific correct scope, or is an intermediate scope missing?
- Are the `reads:`/`writes:` edges complete and correctly directed?
- A scope boundary that is fuzzy — what is deliberately excluded?
- For an artifact: what is the identity/dedup rule, and who is allowed to write?
- Vocabulary the user used that isn't pinned down.

Every implementation fork this raises — storage format, tooling, cadence, decomposition — is
**posed as options with reasoning**, not decided for the user (root `CLAUDE.md` → *Agent
conduct*). Stop when the significant weaknesses are probed — not after a fixed count. Update
the draft as answers land. Capture each resolved choice (and its rationale) for
`memory/decisions.md`. Never invent a rationale. If it survives cleanly, say so — don't
manufacture objections.

## Step 5 — Scaffold the node
Create the directory at its placed path and write, per `ARCHITECTURE.md`:

**All node types — `CLAUDE.md`** with frontmatter then body:
```yaml
---
type: <method | artifact | context>
parent: <repo-relative path to parent scope/node, or . for a top-level singleton>
reads:            # methods/contexts only; omit for artifacts
  - <node path>
writes:
  - <node path>
---
```
- **method** — role, procedure, conversation flow; one imperative line in the body restating
  the critical edges. Plus `memory/{README.md,decisions.md}` and `assets/` if it owns data.
- **artifact** — the read/write protocol ONLY (layout, identity/dedup rule, changelog
  policy, how a writer updates it). Plus the initial data file(s). No domain reasoning.
- **context** — standing config + the activation set (which nodes to load for this instance);
  one imperative line restating the edges. Plus `memory/{README.md,decisions.md}` and
  `assets/` as needed.

`memory/README.md` is the index (what the node is + what each memory file holds); seed it
pointing at `decisions.md` (founding decisions from the grill). `memory/decisions.md` records
the grill's decisions, each dated, with the why; the first entry is the node's creation.

**New scope only:** also create `<scope>/CLAUDE.md` (`parent: .`, no edges) holding the
conventions inherited by every node beneath it.

## Step 6 — Register in the node index
Edit the root `CLAUDE.md` node index: add a row (Node path, Type, one-line Summary, routing
Keywords) under the node's scope section — creating that section if new. Keyword quality is
what makes routing work, so choose keywords a future session would actually match the topic
against. If the spoke generates its index from node frontmatter, edit the frontmatter and
re-run the generator instead of hand-editing inside the generated markers.

## Step 7 — Commit and push
Per the root conventions:
- Stage the new node directory and the index change.
- Commit: `add <type> node: <scope>/<node-name>`.
- Push to `origin`. The node is not added until it is pushed.

## Notes
- One question at a time through Steps 1–4 — wait for real answers, never assume them.
- The grill (Step 4) and correct typing (Step 2) are the value of this skill. Do not
  shortcut them to get to scaffolding faster.
- Offer suggestions if the user is unsure, but the definition is theirs to settle.
