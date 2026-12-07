# DESIGN — the memex pattern

This document describes the **abstract pattern** this repository instantiates, stripped
of any content specific to this repo. It is the part meant to be carried into *other*
repositories built on the same idea — repositories about entirely different topics.

The pattern — and any repository built on it — is called a **memex**, after Vannevar
Bush's "As We May Think" (*The Atlantic*, July 1945): a personal store of one's knowledge,
consulted at speed via user-built **associative trails** of linked items. The name fits on
three counts — it is an agent-operated *memory extender*, it is traversed by association
(the routing walk across the two axes below is exactly Bush's trails), and it stores
knowledge together with the processes to grow it. (See DECISIONS.md D21.)

It contains **no domain content**: no specific node, domain, or routing keyword from
this repo appears here. Those live in [ARCHITECTURE-template.md](ARCHITECTURE-template.md) and the node
index. For the rationale behind each choice below, see [DECISIONS.md](DECISIONS.md).

> **This file is inert during ordinary use.** It is read and updated only when a session
> is deliberately doing meta-work (see *Recording discipline* below). Day-to-day, the
> repository operates from ARCHITECTURE.md and the node index alone.

---

## What the pattern is for

A knowledge base that captures two things together: **accumulated knowledge** and **the
processes used to accumulate it**. It is used by an agent that, during a conversation or
skill invocation, decides which pieces of stored knowledge and which processes are
relevant — pulling them into context like books off a library shelf — and applies them
to the problem at hand.

The pattern separates what a naive "one folder per topic" layout fuses together:
**instructions**, **capabilities**, and **accumulated data**. Separating them makes each
independently referenceable and composable — a process can be reused across topics, one
topic's output can feed another, and a shared profile is defined once and read in many
places.

## Nodes

The unit of organization is a **node**: a directory with a `CLAUDE.md` (its instructions
plus its axis declarations) and whatever assets it owns. Every node is exactly one type:

- **method** — a reusable procedure: *how* to do something. Carries the reasoning and
  conversation flow, and knows how to consume its dependencies and write its outputs. A
  valid session entry point.
- **artifact** — governed, evolving data: a living document, catalogue, or profile. Its
  `CLAUDE.md` carries **only its own read/write protocol** (layout, identity/dedup rules,
  changelog policy, freshness/decay policy, how a writer must update it) — no domain
  reasoning. Multiple nodes may write to it; the artifact governs *how*. This is the key
  composability primitive. An artifact whose facts decay stamps each entry with a freshness
  date and is **eventually consistent**: reads are provisional, corrected by re-verification
  at the point of use, not by holding globally-current state (see DECISIONS.md D11). An artifact
  may also be **normalized into atomic entries** (one recurring unit per file, identity =
  category + name) that other data composes **by reference** rather than duplicating the unit
  inline — so improving one entry propagates to every composite that uses it. Factor a unit out
  only when it genuinely recurs across composites; a one-off unit stays inline (see DECISIONS.md D19).
- **context** — fixed configuration for a specific instance: the standing parameters that
  wrap methods and artifacts for one situation. A natural session entry point; pointing a
  session at a context activates the right set of nodes. Either a **bounded instance**
  (finite, e.g. a dated event) or a **perpetual configuration** (never expires).

Nothing loads a node automatically — the agent is the router.

## The two axes

A node relates to other nodes along **two orthogonal axes**. A node has both at once,
and they are independent.

### IS-A — hierarchy (inherited scope)

A node may be a more specific instance of a parent. It **inherits** the parent's
instructions and adds its own, more-specific instructions and knowledge. Inheritance is:

- **Arbitrary-depth** — chains nest as deep as the knowledge does, not a single level.
- **Additive and specializing** — each level adds genuine context; a deeper level may
  refine or override a shallower one. Both layers are part of the active context.
- **Always implied by containment** — being a child in the hierarchy *always* means
  inheriting the parent's instructions. (Pure organizational grouping with no inheritance
  is not part of this pattern; if two things are nested, the child inherits.)

Intermediate levels in an IS-A chain are **scopes**: they contribute inheritable
instructions downward but are not themselves session entry points and declare no USES
edges. A leaf is a typed node.

The **top scope** (the repo root) may carry repo-wide **agent-conduct defaults** — how the
agent collaborates and researches (e.g. when to interrogate vs. proceed, factuality and
source-reliability floors). Because the root is just the top of the IS-A chain, these are
inherited by every node as ordinary scope instructions, and a node may **specialize** them
with stricter rules. This reuses the inheritance mechanism rather than adding a separate
construct, and keeps cross-cutting behavior in the always-loaded layer instead of any one
node. A conduct default that *requires* a capability — e.g. a recency/source-reliability floor
that can only be met with live web access — implies the harness **pre-authorizes** that
capability, so the floor is not friction-gated (nor silently unmet in non-interactive runs).
(See DECISIONS.md D13–D14.)

A KB with a **persist-everything** posture needs one conduct default to counter a hazard that
posture creates: **discussed ≠ adopted.** Anything that surfaces in a session — a suggestion,
option, or recommendation — is a **proposal, not a settled fact or adopted decision**, until the
user explicitly confirms it. The default status of everything the conversation produces is
**unadopted**: a proposal is never written into the durable record as done/decided, never carried
forward as established context, and is marked **clearly** as a suggestion (distinct from confirmed
content) until confirmed; when adoption is uncertain the agent asks rather than silently upgrading.
This is the provenance twin of the freshness discipline (don't assert stale facts as current — see
below): don't assert unadopted proposals as decisions. (See DECISIONS.md D18.)

A second default follows from the same posture, on the other side of the boundary: **technical
decisions are posed, not taken.** The interrogation default above governs ambiguity in *the user's
request*; this one governs the choices the agent makes **while executing** — storage format,
tooling and dependencies, schema shape, cadence, decomposition. Where such a choice is a genuine
fork (two or more defensible options, not one already fixed by the operational spec or an existing
convention), the agent **states the options with the reasoning and asks**, rather than picking one
and reporting it as settled. Genuine forks only: a choice with one conforming answer is not a fork
and does not earn a question. The failure this prevents is structural, not stylistic — an
unsurfaced fork enters the durable record as a decision the user never made, and every later read
treats it as given. It is the execution-side twin of *discussed ≠ adopted*: that one stops the
agent recording the user's unconfirmed proposals as decisions, this one stops it recording **its
own**. (See DECISIONS.md D27.)

A third default closes the remaining hole: **an unsupplied fact is marked, never invented.** The
first two govern what enters the record as *decided*; this governs what enters it as *fact*. A
method that renders output from facts a user or a source supplies will always meet a fact it was
not given — an owner, an outcome, an assessment, a date. Filling it with a plausible one is the
worst available failure, because an invented fact is indistinguishable from a supplied one on every
later read, while a **visible** gap is recoverable. So the missing fact is written **in place** as
an explicit gap marker naming what would resolve it (`[NEEDS: <what>]`), and the marker is
**carried through every downstream stage** — synthesis, sorting, drafting, assembly — rather than
resolved by guesswork at whichever stage first finds it inconvenient. Two rules keep the marker
load-bearing: a **deliverable that still contains markers says so on its face** (a status line
counting the unresolved ones, so "looks finished" and "is finished" cannot diverge), and a marker
is **never dropped or paraphrased away** to make output look complete. This is the third face of
the same provenance discipline: don't assert stale facts as current, don't assert proposals as
decisions, don't assert absent facts at all. (See DECISIONS.md D30.)

The IS-A parent is declared **explicitly** via a `parent:` frontmatter field, so the
chain is navigable **bottom-up**, not inferred from directory nesting. To act on a node,
the agent walks the `parent:` chain upward and loads every ancestor's instructions before
acting.

### USES — lateral edges (fetched dependencies)

Independently of where it sits in the IS-A hierarchy, a node may **use** other nodes:
pulling their content into context to do its work. Edges are **directed** and carry
**read/write semantics**:

- A method declares which artifacts it `reads:` and which it `writes:`.
- An artifact declares nothing about its consumers — it only defines its own protocol.
- Write-back across an edge is allowed and immediate: a session that surfaces a durable
  insight writes it into the target artifact following that artifact's protocol. The
  artifact governs the mutation, not the writer.

Edges are declared two ways, and both must agree: machine-readable `reads:` / `writes:`
frontmatter (for a future routing skill or script to traverse), and one imperative line
in the node body restating the critical edges (the fallback when a node is worked without
the index).

### Why two axes and not one

A pure graph hides the inheritance relationship; a pure hierarchical catalog ("each book
on one shelf") cannot express cross-cutting dependencies. A node legitimately lives in an
IS-A hierarchy *and* has USES edges that cut across it. IS-A governs *what context is
inherited*; USES governs *what content is fetched*. (See DECISIONS.md D1.)

## Routing — how a session pulls in context

Goal: discover the relevant nodes without explicit prompting, while keeping the
always-loaded context small. Reconciled with a cheap first-pass index plus lazy loading.

1. **An always-loaded index** holds, per node: type, path, a one-line summary, and a few
   routing keywords. A few dozen nodes at this density is cheap enough to always load.
2. **Match the topic against the index keywords** to find the entry node(s).
3. **Announce the load plan** before reading: one line naming every node about to be
   pulled in, its type, and why — an auditable trace of what will shape the response — and
   **record it** as one line in the routing record (`.memex/routing-log.jsonl`: the request,
   the nodes the index matched, the nodes chosen, the transitive expansion, and a correctness
   label left null until the user confirms or corrects the route). The record is what makes the
   announce mechanically checkable, and over time it is the evaluation set for any routing
   change. A committed helper writes the line: it takes the fields as JSON, stamps the time from
   the clock, validates the schema and appends, so the record's timestamps are real and the read
   gate can exempt that one command (the line names node paths by design).
4. **Read the entry node's `CLAUDE.md`**, then **follow its axes transitively**: walk the
   `parent:` chain upward for inherited scope, and follow `reads:` / `writes:` edges for
   dependencies, reading each target before acting.
5. **Load lazily** — pull a node's bulky assets only when the task needs them.
6. **Announce additional loads mid-session** in one line, so the user sees context expand.

Routing is **model-mediated, not automatic** — no engine traverses the frontmatter today.
The weakest hop is topic → entry node, a judgment against the index keywords, so routing
reliability is mostly a function of **keyword quality**. The frontmatter axes exist so a
future routing skill or script can traverse them deterministically if model-mediated
routing proves unreliable.

## Invocation skills — a second, harness-native routing surface

The routing above depends on the agent consulting the always-loaded index and matching the topic
against keywords — a model judgment, and (per the caveat) the weakest hop. A method node meant as
a **direct session entry point** — one a user reaches by naming the task, not only via another
node's `reads:` edge — may additionally be exposed as a **thin invocation skill**: a harness-native
skill (in this harness, a `repo-skills/` entry symlinked to `.claude/skills/`) whose body is only
(1) a trigger `description` in the user's own phrasing, (2) an instruction to read that node's
`CLAUDE.md` and follow it, and (3) one line restating the node's critical `reads:`/`writes:` edges.

The skill holds **no procedure of its own** — all methodology stays in the node, exactly as a
fan-out skill (below) owns no rules. What it adds is **discoverability**: the harness matches a
skill's `description` against the request directly (auto-suggested, or invoked by name), so a node
is reachable even when the agent didn't think to consult the index. The two surfaces are redundant
**by design** — index keywords and skill descriptions backstop each other; the skill does not
replace the index, it covers the index's weakest hop. Not every node earns one: add a skill only
for a node a user would invoke *directly*; a node reached only through another node's edges needs
none. This is distinct from the fan-out (heavyweight) skill in *Execution weight* below — that
exists for context hygiene, this for discoverability; a node may have both, one, or neither. (See
DECISIONS.md D23.)

## Seeded skills — the pattern's own operating tools

Two skill roles already exist above: the **thin invocation skill** (discoverability for one node)
and the **fan-out skill** (context hygiene for one heavyweight pass). Both are *spoke-authored* —
they encode a specific node's methodology. There is a third role, and it belongs to the pattern
rather than to any spoke: a skill that performs a **pattern operation** — creating a node with the
right type, parent, and edges — correctly and identically in every spoke.

Such a skill is **canonical and seeded**: it lives in the hub, contains no domain content, and is
**copied into the spoke** (alongside the spoke's own skills) at bootstrap, then refreshed on
upgrade. It travels *with the repo*, like the committed sync helper, for the same reason: a spoke
must be able to operate itself on a machine that has no hub checkout. This distinguishes it from
the **hub-side** skills that evolve the pattern (audit / generalize / upgrade), which act on a spoke
from outside and are deliberately not vendored — the split is *day-to-day spoke operation* versus
*meta-work on the pattern*.

Seeding a copy accepts drift as the cost of independence: a spoke may specialize its copy, so an
upgrade **reports** a divergence rather than clobbering it. The rule that keeps this honest is that
a change meant for *every* spoke is made in the hub and generalized, never edited spoke-by-spoke.
(See DECISIONS.md D29.)

## Session continuity

The agent harness's session boundary does not coincide with the **logical** continuity of the
work: a task spans many sessions, and a session may touch many topics. The pattern keeps a
standing **continuity register** — every session, before other work, **opens or resumes** a
per-topic log and appends, as they occur, the **facts** established, **decisions** made, and
**open questions** left. It is the **resumption surface** a later session reads to continue a
thread instead of reconstructing it, and it is independent of any node's subject matter
(referencing touched nodes by path, not importing their content). Each entry carries a time read
from the clock, with its zone. It is valuable even when a
session produces no other artifact. Distinct from the *recording discipline* below, which
governs deliberate meta-work on the pattern; this governs ordinary content continuity. It ships
as a seeded method node, `conversation-register/`, so a spoke has it from bootstrap. (See
DECISIONS.md D16, D39.)

## Mechanical enforcement — the protocol is checked, not only stated

Prose instructions compete for attention with everything read after them, and the steps that
matter most (pull, open the continuity log, record the route, commit and push) are exactly the
ones a session drops when it is absorbed in the task. The first spoke measured it: about half of
its sessions skipped the routing step, and a well-placed conduct rule was still broken. So every
protocol step that can be decided from files, git state, or the hook payload is **enforced by
hooks**, and prose is kept for what cannot be.

- **What is enforced.** Session start pulls, activates the git checks, and injects the checklist
  with the open continuity logs; a stale pull is refreshed on the next prompt; node reads are
  denied until the session has a valid routing line; a turn cannot end without the routing line,
  a touched continuity log, and its own changes committed and pushed, or with a bare reference
  code the user has no way to resolve; a commit cannot rewrite an append-only file, add a
  malformed routing line, break node frontmatter or edges, or carry secrets and machine-local
  files.
- **Where it lives.** In the **repo**, not the operator's configuration: the scripts are seeded
  into `.memex/hooks/`, registered in the committed harness settings, and the git checks are
  activated per clone by the session-start hook. A pull is the whole install, so every clone on
  every machine enforces the same protocol, including hosted sessions that never read the
  operator's machine settings. The operator's own guards (fan-out bounds, git safety) are seeded
  alongside as copies refreshed on every upgrade, for the same reason; the memex plugin ships
  them in its `guards/` directory, so seeding needs nothing from the operator's machine.
  The continuity register's node, the routing-line helper, and an ignore file that keeps the
  scripts' Python bytecode out of commits are seeded with them.
- **Configured, not forked.** The scripts are identical in every spoke; per-spoke values (routing
  record path, which top-level folders are not nodes, an index-freshness command, spoke-specific
  reference-code shapes) live in a committed `.memex/hooks.json`. So an upgrade can replace the
  scripts without clobbering anything local.
- **Machine-local state stays in the clone.** Hook session state, the raw-document store's config
  and its sync baseline live in `.memex/local/`, which ignores itself. Keyed by clone rather than
  by a machine-wide directory named after the repo, two clones of the same repo never share state.
- **Fail open, block deliberately — but never fail silently.** An error in a hook never blocks a
  session; only a check that found a violation does, and the end-of-turn check blocks at most
  three times per prompt. Every hook runs through one launcher that puts the usual install
  locations on the path first (a GUI-launched harness lacks the login path, which otherwise hides
  the interpreter and tools), and the session-start hook reports anything this machine or clone
  lacks for full enforcement — a missing interpreter, `jq`, sync tool or sync remote, the git
  checks switched off, an index check that cannot run — each with its exact fix. Installing
  software stays with the user.
- **A new clone needs no typing.** The raw-document store's remote *name* may be committed as a
  default in `.memex/hooks.json`; a clone with no local config gets it written into
  `.memex/local/` at its first session. Only the name is committed — a label in the sync tool's
  own configuration, not a provider, credential or key — and legacy per-machine config still wins.
  What cannot be automated is stated plainly: the harness's one-time trust prompt, the sync tool's
  credentials, and commits made in a clone before its first session.
- **The agent has no clock; the hooks supply one.** Every prompt carries a `Now:` line with the
  time in UTC and in the machine's zone, plus the local time of any context active today. Such a
  context declares its date window and its zone in frontmatter, and a configured glob and window
  field name find it. Spokes name these keys after their own domain, so the mechanism needs no
  renames there. Times the agent writes come from that line. Routing timestamps come from the
  helper's clock. The first spoke measured why: hand-written routing timestamps were a median of
  about 5.7 hours off, and weekdays were wrong while the user was abroad.
- **The enforcement must not block its own remedy.** The read gate matches node paths in the
  text of shell commands, so it refused the command that appends the routing line, whose JSON
  names nodes. The first spoke counted about 109 such refusals across 59 sessions, and the
  workarounds leaked a stale shared temp-file line into the record. The helper fed one heredoc,
  with nothing smuggled after it, is the single exemption besides `git`.
- **Not everything is mechanizable.** Whether a suggestion was adopted, whether a constraint came
  from the user, and whether a source is reliable stay prose rules in the conduct floor.

(See DECISIONS.md D34, D35, D38.)

## Evaluation loops — keeping artifacts current

Freshness discipline makes a stale read honest and corrects it *at the point of use*, but nothing
drives corrections **back into** the stored entry, so the same defect recurs on the next read. The
pattern closes that loop with a **dedicated method node** whose sole job is evaluation: it captures
outcomes/verdicts at a **periodic review** and **propagates** each one, via its USES `writes:` edges,
into the specific artifact it affects — editing the governed entry in place per that artifact's
protocol. Defining properties: a dedicated node (not propagation scattered across other methods);
batch capture at a review, not log-as-you-go; **real signal is actual outcomes, never in-session
approvals**; and an explicit verdict→artifact routing so no observation is silently dropped. This
makes the feedback structural rather than vigilance-dependent, and generalizes firsthand-observation
harvest (a source-tier rule) into a standing node that fans one review across several artifacts. (See
DECISIONS.md D20; it is the write-back complement of the freshness discipline above.)

Two further properties decide whether such a loop actually **corrects** the artifact or merely
appears to. First, **keep the signals separate — never blend them into one number.** A loop that
scores several distinct qualities (is the content right, does it match the spec, does a human
accept it) and reduces them to a single score destroys the only information the loop exists to
produce: *which* quality failed, and therefore which entry to fix. Distinct signals stay distinct
all the way to the verdict, are ranked by trustworthiness rather than averaged (a cheap
deterministic gate and an expensive human judgment are not interchangeable, and the expensive one
is the ground truth the others approximate), and each failure is **tagged with a failure mode** so
it routes to a specific entry instead of a general unease.

Second, **the test set is structurally disjoint from the material that built the artifact.** Cases
used to write the entries cannot test them — scoring against them measures recall, not
correctness, and it improves monotonically while the artifact gets no better. The held-out set is
reserved from the start, never consulted while authoring, **tiered by difficulty** (a set of easy
cases manufactures confidence, so the subtle ones must be represented deliberately), and grown from
real failures as they occur rather than assembled once. The corollary that makes the loop honest is
that a fix is **re-run against the whole set** and a case that regressed blocks the change: without
that, iterating the artifact trades one failure for another indefinitely. (See DECISIONS.md D32.)

## Export methods — freezing a governed artifact for use outside the memex

An artifact is governed *here*: its protocol, its freshness stamp, and the methods that read and
correct it all live in the repo. Some of its value, though, is wanted **somewhere the memex is
not** — another project, another tool, a context with no access to this repo. Copying the files by
hand loses everything that made them trustworthy: which version this is, how old it is, and whether
it is still connected to the source.

The pattern names that job a **export method**: a method node whose sole output is a
**self-contained, point-in-time bundle** derived from one or more artifacts. Its defining
properties:

- **Snapshot, not a live read.** The bundle does not reach back into the memex when it is used, and
  corrections made against it in the field are **not** written back. It is explicitly outside the
  write-back loops that keep the source current — which is a limitation to state in the bundle, not
  a defect to hide.
- **A provenance block is mandatory.** Every bundle carries, on its face, the export date, the
  source commit (flagged when exported from a dirty working tree, so a snapshot taken mid-edit is
  honest), and the source artifacts' own freshness stamps. Without it a stale bundle is
  indistinguishable from a current one, and the freshness discipline stops at the repo boundary
  exactly where it is needed most.
- **Only already-sanitized, committed content is copied.** An export crosses the containment
  boundary by construction, so it draws exclusively from committed artifact files — never from the
  unversioned raw store or the encrypted carve-out — and it **stops and flags** rather than
  exporting anything that looks like it should not have left.
- **The bundle is named apart from the live method.** A snapshot and the node it came from will
  eventually sit in one session together; giving them the same name makes the agent pick between
  two things it cannot tell apart. The exported name differs deliberately.
- **Regenerated wholesale, never patched.** The staging output is removed and rebuilt in full on
  every export, so it can never be a partial merge of two vintages — the same discipline the
  derived tiers of a bulk dataset follow.

An export method `reads:` its source artifacts and `writes:` nothing in the memex, which is what
distinguishes it from an evaluation loop: the loop exists to push corrections **in**, the export
exists to push a frozen copy **out**. Refreshing a bundle is re-running the method, never editing
the bundle. (See DECISIONS.md D31.)

## Execution weight: inline vs. fan-out skills

A method's procedure runs in one of two weights, chosen by how much raw input it must pull
into context:

- **Inline (lightweight).** One-off questions and small refinements run conversationally in
  the main session. No special machinery.
- **Fan-out skill (heavyweight).** A pass that would pull a large volume of raw external
  input into context runs as a **skill that fans out sub-agents**. Each sub-agent fetches and
  processes one slice of raw input, discards it, and returns only a compact, synthesized
  result under an **enforced return contract** (bounded length, fixed shape, no raw dumps).
  The raw input stays in the sub-agents' disposable contexts; only the synthesis reaches the
  main session. The skill is a **context firewall** — it makes context hygiene structural
  rather than dependent on the operator noticing a step is about to balloon.

The method node **dispatches** to its heavyweight skills — naming them and the artifacts they
write — rather than inlining the procedure. The skill executes the node's methodology and
owns no rules of its own, so when the methodology changes the skill follows it. (See
DECISIONS.md D10.)

**A fan-out is bounded on three axes, stated at dispatch.** The firewall above protects the
*driver's* context, which is the smaller half of the cost — the sub-agents' own loops are where
the work actually runs and where the spend lands. Each axis, left unstated, defaults against the
pattern:

- **Depth.** A sub-agent returns to the driver rather than fanning out again. This is the axis
  that fails silently, because a delegation rule written as a standing default is inherited by
  every agent at every level: it re-fires inside each child, and the tree grows invisibly from the
  session that launched it — the driver can account for the spawns it made, not for the ones those
  made.
- **Tier.** Every spawn names its model. An omitted tier is inherited from the parent, so the
  cheap fetch-and-summarize work a fan-out exists to offload runs at the tier the driver needed
  for planning.
- **Effort.** Every spawn carries a source/fetch budget and a bounded return length, so an agent
  terminates on its budget rather than on satisfaction. The return contract bounds what comes
  *back*; it does not bound what the agent spends getting there.

Depth and tier are decidable from the spawn payload alone, so where the harness supports it they
belong in a mechanical control rather than in prose — the conduct floor that *triggers* delegation
is loaded in every session, while the contract that governs it usually is not. (See DECISIONS.md
D33.)

## Node directory shape

```
<scope>/                       ← an IS-A level: domain conventions, inherited downward
├── CLAUDE.md                  ← scope instructions; parent: <its own parent scope>
├── <method-node>/
│   ├── CLAUDE.md              ← role, procedure, flow; parent:, reads:, writes:
│   ├── assets/                ← data the method privately owns (not shared → stays here)
│   └── memory/                ← provenance + node-scoped design rationale
├── <artifact-node>/
│   ├── CLAUDE.md              ← read/write protocol ONLY (layout, dedup, changelog)
│   └── <data files>           ← the governed content
└── <context-node>/
    ├── CLAUDE.md              ← standing config + the activation set; parent:, reads:
    ├── assets/
    └── memory/
```

Rules of thumb:
- An artifact **shared** by more than one method is its own artifact node. An artifact
  **private** to one method stays as `assets/` inside that method. Promote a private
  artifact to its own node the moment a second node needs it.
- Provenance and node-scoped design rationale are not instructions — keep them in the
  node's `memory/`, not its `CLAUDE.md`.
- A self-contained topic with no siblings and no cross-cutting edges does not need a
  multi-node scope wrapper — its directory *is* the node (a singleton).
- **Primary firsthand observation is the top source tier.** Evidence the user gathers in
  situ outranks any researched source. Capture it stamped (date + place) in the node's
  `memory/`, then **harvest** it into the relevant standing artifact, marking the harvested
  entry so provenance and catalogue stay reconciled. Firsthand entries carry their own decay
  horizons (operational facts stale faster than physical-layout facts). (See DECISIONS.md D15.)

## Bulk datasets: a four-tier artifact

Most artifacts are small enough that an agent reads the governed file directly. An artifact whose
canonical content is a **bulk dataset** — thousands of machine-generated records, typically
imported from an external source rather than authored — cannot work that way: loading it whole
burns the context the routing model exists to protect, and the raw form answers no question
without aggregation. Such an artifact is **tiered by durability and purpose**, not stored as one
file:

1. **Raw archival tier** — verbatim source responses, **unversioned** (the external store above).
   Insurance and provenance: every other tier is reconstructible from it, so an import bug is
   recoverable rather than terminal.
2. **Canonical record tier** — the **committed source of truth**: one normalized record per line
   in a plain-text, append-friendly, greppable format, **sharded** on a natural key (time period,
   category) so a monthly append touches one shard instead of rewriting the whole blob. Recurring
   sub-entities (the venue, the counterparty, the device a record refers to) are normalized into
   their own table and referenced by id, per the atomic-entry rule above.
3. **Query index tier** — a **derived, unversioned, rebuildable** index (a local database) for
   aggregation, ranges, and cross-tabs. Explicitly **never authoritative**: it is a function of
   tier 2, regenerated by command, and its absence on a fresh clone is normal rather than an error.
4. **Rollup tier** — **committed** human- and agent-readable summaries derived wholesale from
   tier 2. This is the **default read**: the cheap tier that answers most questions without
   touching the dataset.

Two rules make the tiering load-bearing rather than decorative. **Read cheapest-first** — the
artifact's protocol ranks its tiers explicitly and forbids loading a tier-2 shard when a rollup or
a query answers the question. And **write mechanically, one writer** — a bulk artifact is written
only by its importing method, never by hand; derived tiers are regenerated wholesale, never
patched; and because a rebuild from tier 1 would silently discard a manual correction to tier 2,
any such correction is recorded in the importing node's `memory/`.

The tiering also fixes what each exception above owns: raw and index tiers are unversioned because
they are bulky and reconstructible, while the canonical records stay in git because history and
`grep` are the point. Absence of a record in a bulk dataset means **not captured**, never **did not
happen** — the same provisional-read discipline the freshness rule applies to decaying facts.
(See DECISIONS.md D28.)

## Sensitive content: a bounded encrypted carve-out

A living-memory KB with a **share-by-default** posture (persist and commit everything) needs one
bounded exception for material too sensitive for cleartext. The pattern: a dedicated **encrypted
sub-tree** governed by two rules that override the share-default —

- **Readability gate** — an unreadable or missing vault means *locked*, never *absent*. The agent
  must not infer absence, parse the blobs, or proceed as if empty; it stops and asks to unlock.
- **Containment carve-out** — sensitive values, and sensitive facts derived from them, never leak
  into cleartext nodes, memory, logs, or commits. Only plainly non-sensitive conclusions surface
  outside the vault; when unsure, the fact stays in.

The vault obeys the same freshness discipline as any decaying artifact. Localizing the exception
keeps the global share-default crisp instead of pushing a security judgment into every write.
(See DECISIONS.md D17.)

## Bulky/private raw content: an unversioned external store

The encrypted vault above is one bounded exception to share-by-default; content too **large or
private to version** is a **second**. Where the vault keeps sensitive material *inside* git (as
ciphertext, carrying history), this store keeps it *outside* git entirely — a **gitignored
sidecar** (`raw-docs/`) for scans, exports, media, and attachments that shouldn't cost repo size,
GitHub exposure, or versioning. Once synced, its files are ordinary local files (`Read`/`Glob`/
`grep` work directly). The two exceptions form a small **family**: distinct storage, one shared
discipline (below).

- **Content is visible; only config is hidden.** The store is deliberately **not** dot-prefixed.
  Vault-style browsers and most file managers hide dot-directories outright, so a dotted store is
  invisible to the human half of the knowledge base — which defeats the point of keeping the files
  as ordinary local files. The naming rule the pattern draws from this: *a directory holding
  **content** is visible; a file holding machine-local **config** (the per-repo sync override) stays
  dotted.* Gitignoring is what keeps the store out of version control — hiding it was never load-
  bearing, only incidental.

- **Self-provisioning via an in-repo helper** — the sync helper is **committed with the repo** (at
  `.memex/bin/sync-raw-docs`) and invoked **in place**: repo-relative, PATH-independent, travelling
  with the repo so it can never be *missing*. The repo names **no provider, secret, or binary
  path** — the only config is the remote name, in the clone's self-ignoring
  `.memex/local/raw-docs.env` (written automatically from a committed default remote name when
  the spoke sets one); the helper finds the sync binary itself, and credentials and
  encryption keys stay in the sync tool's own configuration. Effective config is per **clone**;
  swapping cloud backends (object storage, Drive, etc.) is a per-clone edit with zero repo
  changes. Legacy machine-level config is copied in automatically on first use (see D34).
- **Validate before use** — because provisioning is per-machine, the agent runs the committed
  helper (`sync` before reading and after writing) rather than assuming the store works. The
  helper self-validates — resolves the sync binary without relying on PATH, requires a remote, and
  exits non-zero with a plain *"not configured on this machine"* message when the machine isn't set
  up. On that signal the agent **surfaces it and asks the user** (config — the remote and its
  credentials — cannot be fabricated or committed); it does not silently proceed.
- **Absence gate** (shared with the vault) — an empty, unconfigured, or unsynced store means *not
  set up / not synced on this machine*, **never** *absent*. The agent must not conclude a document
  doesn't exist; it stops and asks to configure or sync.
- **Containment** (shared with the vault) — store contents never get promoted into git-tracked
  files (nodes, memory, logs, commits); only plainly non-sensitive derived conclusions surface.
  Referencing a file by its `raw-docs/…` path is fine.
- **Relocation is a migration, not a `mv`.** Because bidirectional sync is stateful (below) and the
  sync tool keys its stored baseline to the *endpoint paths*, renaming or moving the local store
  silently invalidates that baseline — and a stale baseline left behind is worse than none, since a
  naive "do I have a baseline?" probe still succeeds. Any change to the store's local path
  therefore runs a **committed migration helper** (alongside the sync helper, same in-place,
  repo-relative discipline) that: reconciles the old path with the remote *first*, moves it, drops
  the stale path-keyed baseline, and re-seeds a fresh one with an explicit union re-sync. It is
  **idempotent** (a no-op once migrated), refuses to guess when both old and new paths exist, and
  aborts *before* moving anything if the pre-move reconcile fails. The sync helper complements it
  by **refusing to run** against a legacy layout rather than silently creating an empty store
  beside it. The remote is untouched throughout: its path derives from the repo's own directory
  name, not the store's, so the re-seed is a re-listing, not a re-upload.

The store holds **current state only** (no history — if past versions matter, that content belongs
in git); sync is **bidirectional** (`rclone bisync`) — creates *and* deletes propagate both ways,
so removing a file on one machine removes it everywhere, and it is **single-writer-at-a-time**
(run it from one machine at a time; concurrent edits are preserved as conflict copies, never
dropped). Bidirectional sync is stateful: a per-repo baseline (prior listings in the clone's
`.memex/local/`) lets it distinguish a real delete from a never-seen file, the first sync auto-seeds that
baseline with a union `--resync`, and a tracked sentinel keeps the store dir non-empty so removing
the last file still propagates instead of tripping the sync tool's empty-directory guard. (See
DECISIONS.md D22, D24.)

## External dependencies: per-machine prerequisites outside version control

Some constructs the pattern generalizes rely on state that lives **outside any repository** — a
file, directory, symlink, or binary present on the **machine** (or working copy) rather than
committed to git. This state does not travel with `git clone`; a fresh machine or worktree starts
without it even when the repo itself is fully up to date. The raw-document store's sync tool
(rclone, with its remote credentials — D22) is one instance; the hooks' interpreter (`python3`)
and the seeded guards' `jq` are others. The pattern's own tooling has none: the memex-* skills
ship as a Claude Code plugin together with canonical, and resolve it via a relative path
(`${CLAUDE_SKILL_DIR}/../../memex/`) inside the installed plugin. (Before 3.2.0 that path needed a
`~/.claude/memex` symlink to a checkout of the pattern, a baseline dependency every spoke's
tooling shared; D36 retired it.)

- **Declared, not assumed.** A construct that needs one lists it explicitly in its
  `MIGRATIONS.md` version-log entry (`External dependencies:` line) — what the file/dir/binary is,
  why it's needed, and how to tell missing from present.
- **Verified unconditionally.** Because this state is per-machine/per-working-copy, not
  per-repo-version, a spoke stamped at the latest version says nothing about whether a given
  machine has ever provisioned it. `memex-upgrade` therefore checks — and offers to provision —
  every declared external dependency (which ones: `MIGRATIONS.md`, "External dependencies"),
  even when `FROM == TO` and no migration applies.
- **Never committed.** By definition this state is machine-local; it is provisioned once per
  machine (a symlink, an installed binary, a tool's own credentials) or once per clone (the
  self-ignoring `.memex/local/`), never written into the repo's tracked files.

(See DECISIONS.md D25.)

## Recording discipline

The pattern's own evolution is captured separately from its content:

- **This file (DESIGN.md)** holds the portable mechanics. **DECISIONS.md** is the
  ADR-style log of model-level decisions. Both are **inert during ordinary use** —
  stored, not loaded.
- A **`design-mode`** affordance marks when a session is doing meta-work — changing the
  structure or behavior of the knowledge base itself. It is the only context in which
  these two files are actively updated.
- Recording is **retrospective and manual**: after a structural change has settled, the
  user directs what to record. There is no automatic capture, because most in-flight
  structural changes are experiments that get reverted; only durable changes are logged.

## What is portable

Only this file and DECISIONS.md travel to a new repository *as pattern docs* — and they are
hub-only, never copied into a spoke, since a spoke's agent operates from its seeded
`ARCHITECTURE.md` and node index alone. What is **seeded into** a spoke is the operating layer:
the two templates, the committed helpers, the enforcement hooks, and the canonical skills above — each domain-free by
construction. **No content carries** — not a node, a scope, a routing keyword, nor any per-node
memory. A new repo built on this
pattern starts with these mechanics and an empty index, then grows its own nodes around
its own topics. (See DECISIONS.md D7.)
