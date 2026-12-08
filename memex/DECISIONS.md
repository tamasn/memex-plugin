# Decision Log

An append-only ADR-style log of **model-level decisions** — choices about how this
knowledge base is *structured and operated*, not about any node's subject matter.

**What belongs here:** decisions about node types, the IS-A / USES axes, inheritance,
routing, the recording discipline, directory shape, the repo-wide docs themselves —
anything that would matter to a *different* repository built on the same pattern.
Everything scoped to one node's subject matter lives in that node's
`memory/decisions.md` instead (and never leaves this repo).

**Portability:** entries here are portable by nature — that is what qualifies a
decision for this log. There is no per-entry scope marker; presence here means "about
the model." The rare genuinely repo-specific structural choice (e.g. a one-time
migration) is either ARCHITECTURE.md prose or simply not logged.

**How this log is written:** decisions are recorded retrospectively and deliberately,
under `design-mode` (see [DESIGN.md](DESIGN.md)) — never auto-captured. Much
day-to-day structural experimentation is reverted; only settled changes are logged.

Newest decisions on top. Each entry: date, status, the decision, why, alternatives
rejected.

---

## D40 — `sync-raw-docs` syncs only the store
*2026-12-07 · accepted · refines D39*

D39 let any existing directory stand as the helper's local-dir. The remote path is derived from
the repo alone, so every local dir syncs to the same place, and the helper seeds a baseline with
`--resync` whenever its working directory holds no listing for any pair.

**Decision:** an explicit local-dir must be `raw-docs`, or the legacy `.raw-docs` while it
exists and `raw-docs` does not. Anything else is refused before any side effect.

**Why:** a test against a local remote showed the hazard. On a clone with no baseline,
`sync-raw-docs docs` seeded one with `--resync`, uploading `docs/` to the store's remote and
copying the remote's files into the working tree. With a pair already synced, deleting in the
other tree removed the files from the remote, and the next default sync removed them from
`raw-docs/`. rclone names each listing after both endpoints, so listings never mix; the helper's
first-run check accepts a listing for any pair, so after another tree's sync the default sync
stops for want of its own listings until a manual `--resync`.

**Rejected:** (a) *a remote path and working directory per local dir* — builds a feature nobody
uses; (b) *a per-pair first-run check* — leaves the merge on an explicit `--resync`.

## D39 — Upgrade-run fixes: hook bytecode stays out of commits, the continuity register is seeded, `sync-raw-docs` refuses an unknown verb
*2026-12-07 · accepted · completes D34 (seeds the register it enforces); refines D38 and D24*

Upgrading a spoke from 2.7.0 to 3.4.0 exposed three defects in what the pattern seeds.

1. **Bytecode was committed.** `route-log` (D38) loads `memex_hooks.py` as a module, and the hook
   tests import it. Python caches bytecode for an imported module, though not for a script it runs
   directly, which is how the hooks run. So `.memex/hooks/__pycache__/` appeared, nothing ignored
   it, and the spoke committed it.
2. **The register was enforced but never created.** D34's end-of-turn hook blocks a turn that
   touches no log under `register_dir`, yet neither bootstrap nor any upgrade step created the
   register. A spoke that never had one was blocked on every turn until it built a node by hand.
3. **`sync-raw-docs` took an unknown verb as its local directory.** Any leading non-flag
   argument was the directory to sync, so `sync-raw-docs status` created `status/` and started a
   bisync of it against the remote.

**Decision:**
1. A canonical `memex/hooks/.gitignore` holding `__pycache__/` is seeded with the hooks, so the
   hooks folder ignores its own bytecode, as `.memex/local/` ignores itself.
2. The register ships as a canonical seeded node, `memex/nodes/conversation-register/`: a method
   node whose logs are `assets/YYYY-MM-DD-<topic-slug>.md`, with `topic:` and
   `status: active | closed` frontmatter and entries stamped `[HH:MM <zone>]` and tagged fact,
   decision or open. Bootstrap seeds it and its row in the template's node index. A standing step
   on the 3.0.0 entry seeds whatever part of it is missing at the default `register_dir`, never
   overwriting, so every spoke on 3.x gets it on its next upgrade run whether or not it adopts
   this version. For another `register_dir` the step asks the user.
3. An explicit local-dir argument must be a non-empty string naming an existing directory.
   Otherwise the helper stops before any side effect and names its verbs.

Review of this change found that bootstrap never seeded `.memex/bin/route-log`, which D38 added
and the read gate names; bootstrap now seeds it too.

**Why:** an enforcement step must ship what it requires, or it blocks instead of guiding. The
ignore file lives where the cause lives, so it covers any later importer and leaves the spoke's
own root `.gitignore` alone. The register seed is a standing step on the MAJOR that introduced the
enforcement, because an optional step would leave a spoke that declines it blocked on every turn.

**Observed in:** a spoke upgraded from 2.7.0 to 3.4.0 on 2026-12-06. It committed the bytecode
and then untracked it, hand-built its register node (the shape above), and was left with an empty
`status/` after the mistyped verb.

**Rejected:** (a) *`PYTHONDONTWRITEBYTECODE` in the hook launcher* — the launcher runs the script
directly, which never writes bytecode, so it fixes nothing; (b) *a `__pycache__/` line in the
root `.gitignore`* — edits a file the spoke owns, for a cause confined to one folder; (c)
*`sys.dont_write_bytecode` in each importer* — every future importer would have to remember it;
(d) *seeding the register only in an optional step of this version* — a spoke that declines it
stays blocked; (e) *a new MAJOR* — nothing in an existing spoke breaks.

## D38 — The hooks supply the clock, and a helper writes the routing line
*2026-11-24 · accepted · refines D34, D35*

An agent has no clock. It took the date from the session's date line and estimated times, so
routing-record timestamps and continuity-log entries were hours off, and weekdays were wrong while
the user was in another zone. Separately, the read gate matches node paths in the text of shell
commands, so it refused the command that appends the routing line, whose JSON names nodes by
design, and the workarounds leaked stale lines into the record.

**Decision:** a committed helper, `.memex/bin/route-log`, writes the routing line. It reads the
fields as JSON on stdin, stamps `timestamp` from the clock in UTC (replacing and reporting any
supplied value), defaults `correct` and `corrected_to`, validates the schema the hooks enforce, and
appends to the configured record. On failure it writes nothing. The read gate exempts exactly that
helper fed one heredoc with nothing after it, alongside `git`. The session-start checklist and the
gate's refusal text both name it. Every prompt carries a `Now:` line with the time in UTC and in the
machine's zone. It also gives the local time of any context active today. Such a context declares
its window and IANA zone in frontmatter, and two configurable keys find it: `active_context_glob`
and `active_dates_field`, the latter defaulting to `active_dates`. The conduct floor gains *times
come from the clock and carry a zone*. Continuity-log entries are stamped `[HH:MM <zone>]` from
that line.

**Why:** the first spoke measured both failures in a retrospective. Hand-written routing
timestamps were a median of about 5.7 hours off over 68 matched lines, 37 of them round `:00`
times. Three weekdays were wrong while the user was abroad. About 109 gate refusals hit the routing
append across 59 sessions, and a shared temp-file workaround leaked a stale line 4 times. A clock
the hooks read is the only reliable source. An enforcement step that refuses its own remedy
trains workarounds. The context keys are configurable so a spoke keeps its own domain field names.
In the first spoke another node already read its contexts' date field, and fixed names would
have forced renames there for no gain.

**Observed in:** the memex spoke (its routing experiment's build log, 2026-11-24, and the
retrospective of a run of its sessions).

**Rejected:** (a) *fixed generic frontmatter names* — simpler config, but every spoke with dated
contexts must rename a field other nodes already read; (b) *exempt any Bash command that writes
the routing record* — too wide, since a compound command could read node files behind the
append; (c) *have the agent run `date` and type the stamp* — still hand-written, and the gate
problem stays; (d) *warn on round or implausible timestamps at commit* — detects the symptom after
the fact instead of removing the cause.

## D37 — Bootstrap seeds the enforcement it stamps; upgrade re-runs standing steps and checks every MAJOR's dependencies
*2026-10-25 · accepted · refines D25 (MAJOR entries' dependencies are checked too) and D34 (bootstrap seeds the hooks; the guard refresh repeats)*

Three gaps in the skills that carry the pattern, all older than D36. `memex-bootstrap` stamped a
new spoke with the current version but seeded none of D34's hooks, guards or git check, although
the 3.0.0 entry says bootstrap seeds them; a spoke born at 3.0.0 or later was unenforced, and
`memex-upgrade` never applied 3.0.0 to it, because nothing at or below its stamp is pending.
`memex-upgrade` gathered only entries newer than the stamp, so 3.0.0's guard refresh, marked to
repeat on every upgrade, never repeated; and it read the `External dependencies:` of adopted MINORs
only, so 3.0.0's `python3` and `jq` were never verified. `memex-generalize` said "commit and push"
and showed no push.

**Decision:** bootstrap applies the 3.0.0 enforcement steps to a new spoke and runs its tests and
session-start check. An upgrade step marked "Repeat this step on every future upgrade run" is a
**standing step**: `memex-upgrade` re-runs it on later runs for each entry the spoke already has
(every MAJOR at or below its stamp, each adopted MINOR), even when the spoke is current. The
dependency check covers every MAJOR entry up to the canonical version as well as adopted MINORs,
skipping a dependency a later entry retires and one of an optional construct the spoke lacks.
The hook tests skip their raw-document store cases in a spoke without the store, so a new
spoke's tests pass. Spokes bootstrapped at 3.0.0–3.2.0 are offered the missing enforcement as an
optional 3.3.0 adoption.

**Why:** a version stamp is a claim about what the spoke contains. Bootstrap stamping 3.x without
3.x's required enforcement broke that claim silently, and an upgrade keyed only on the stamp cannot
see the gap. The guards can change with a plugin update that bumps no pattern version, so a refresh
that runs only while a version is pending never reaches a current spoke. A MAJOR applies to every
spoke, so its dependencies are as unconditional as an adopted MINOR's.

**Observed in:** the review of memex's packaging as a standalone plugin.

**Rejected:** (a) *a MAJOR 4.0.0 that forces the repair* — no layout breaks, and the repair is
detectable and idempotent; (b) *a PATCH with no version entry* — spokes bootstrapped at 3.x would
have no path to the enforcement.

## D36 — memex ships as a Claude Code plugin; canonical is read from the plugin, not a machine link
*2026-10-22 · accepted · refines D25 (retires the `~/.claude/memex` baseline dependency) and D34 (the seeded guards' source)*

The memex-* skills resolved canonical through a relative path that only worked when a
machine-level symlink, `~/.claude/memex`, pointed at a checkout of the pattern (D25's baseline
external dependency). The seeded guards (D34) were copied from the operator's own toolkit, so a
spoke's upgrade depended on a second machine-level location outside the pattern.

**Decision:** memex is distributed as a Claude Code plugin that carries the memex-* skills, the
canonical pattern (`memex/`) and the guard scripts (`guards/`) together. Skills read canonical at
`${CLAUDE_SKILL_DIR}/../../memex/`, which resolves inside the installed plugin, so the symlink is
retired and `memex-upgrade` no longer checks or creates it. The guards ship with product-neutral
text, and spokes seed them from the plugin. `memex-generalize` becomes author-only: it asks for
the path of a memex source checkout (the repository holding the canonical pattern), verifies it,
and writes there — never into the installed plugin.

**Why:** an installed plugin runs from a versioned cache copy, so the plugin root is always
present wherever the skills run, and a machine link becomes redundant setup that can go stale or
point at the wrong checkout. Shipping the guards in the plugin removes the last dependency on the
operator's toolkit. Writing generalized changes into the installed copy would be lost: that copy
is replaced on every plugin update, and it is not a repository anyone commits from.

**Observed in:** the pattern's own packaging, when memex was split out as a standalone plugin.

**Rejected:** *leaving `memex-generalize` unchanged* — it would write into the installed copy,
which a plugin update replaces.

## D35 — Hooks never fail silently, and a new clone needs no typing
*2026-09-27 · accepted · refines D34; amends D22 (the remote name may be committed)*

D34 made enforcement travel with the repo, but two failure modes stayed silent: a GUI-launched
harness does not load the login path, so an interpreter or `jq` installed by a package manager can
be invisible to the hooks, which then fail open without a word; and a new clone had to have its
raw-document remote typed by hand before sync worked.

**Decision:** every hook runs through one committed launcher that prepends the usual install
locations to the path, says loudly at session start when the interpreter is still missing, and
dispatches the seeded guards the same way. The session-start hook reports everything the machine
or clone lacks for full enforcement — `jq`, the sync tool, its remote, the per-clone raw-docs
config, the git checks, an index check that cannot run — each with its exact fix, and stays quiet
when nothing is missing. It reports rather than installs. A spoke may commit its raw-document
remote *name* as `raw_docs_remote` in `.memex/hooks.json`; a clone without local config gets it
written into `.memex/local/` at first session, while legacy per-machine config still wins.

**Why:** fail-open is right for errors but wrong when it is silent — an unenforced machine looks
exactly like an enforced one. Reporting at session start puts the gap in front of the agent and the
user on the first turn. The remote name is only a label inside the sync tool's configuration; the
provider, credentials and keys stay out of the repo, so committing the name keeps the repo
provider-agnostic in substance while removing the one piece of per-clone typing.

**Observed in:** the memex spoke, on the question of what setting up a second machine requires.

**Rejected:** (a) *auto-install missing tools* — installs software as a side effect of opening a
session and risks the hook timeout; (b) *keep the remote name per clone* — the only manual step
left in setup; (c) *absolute interpreter paths in the settings* — differ per machine, and the
settings are committed.

## D34 — The session protocol is enforced by hooks committed in the spoke; machine-local state lives in the clone
*2026-09-27 · accepted · supersedes D33's placement of mechanical controls in operator configuration; revises D22/D24 config and baseline locations; makes DESIGN.md's announce-the-load-plan routing step a written routing record*

The session protocol was prose: pull, open the continuity log (D16), announce and route, commit
and push. Prose competes with everything read after it. The first spoke measured the gap: 66
continuity logs against 32 sessions in its routing log since the log began, so roughly half of
sessions skipped the routing step, and the auditing session itself skipped the announce, the log
and the routing line. Short, well-placed rules were broken too (a bare decision code cited to a
user who could not resolve it). Length was not the cause; nothing checked.

**Decision:** every protocol step decidable from files, git state or the hook payload is enforced
by harness hooks and a git pre-commit check that **live in the spoke**: canonical scripts seeded
into `.memex/hooks/` and `.memex/git-hooks/`, registered in the committed harness settings, the git
checks activated per clone by the session-start hook. Enforced: pull at start and after a pause;
node reads denied until the session appends a valid line to a **routing record**
(`.memex/routing-log.jsonl`, a fixed nine-field JSONL schema, append-only) — the announce made
checkable; a turn cannot end without that line, a touched continuity log, its own changes
committed and pushed, or while citing a bare reference code; a commit cannot rewrite append-only
memory or the routing record, add a malformed routing line, break node frontmatter or edges, or
carry secrets or machine-local files. The operator's fan-out and git-safety guards are seeded
alongside as copies refreshed on every upgrade. Scripts are identical across spokes; per-spoke
values sit in a committed `.memex/hooks.json`. Per-clone machine-local files — hook session state,
the raw-document store's config (now just the remote name; the helper finds the sync binary) and
its sync baseline — move into a self-ignoring `.memex/local/`, migrated automatically from the old
machine-level locations on first use.

**Why:** a check in the repo travels with `git pull`, so every clone on every machine enforces the
same protocol, including hosted sessions that never read the operator's machine settings — which
is exactly where D33's operator-side guards went missing. Blocking at the point of failure (a node
read, the end of a turn, a commit) does not depend on the agent remembering a rule read thousands
of words earlier. Keeping one script and a config file lets upgrades replace the script without
clobbering spoke values. Moving machine-local state into the clone fixes a latent collision (a
machine-wide directory keyed by the repo's folder name is shared by two clones with the same name)
and leaves nothing memex-specific at machine level except the hub link used for meta-work.

**Observed in:** the memex spoke, as a local trial (2026-09-27): the read gate fired on its first
live session, and the first live pull exposed that `git pull --ff-only` refuses a dirty tree under
a rebase-pull configuration (hence fetch + fast-forward merge).

**Rejected:** (a) *shorter prose* — trimming helps salience but the measured misses included short
rules; (b) *hooks in operator configuration* (D33's placement) — absent in hosted sessions and on
machines without the operator's toolkit; (c) *a per-spoke fork of the scripts* — upgrades could
then only report divergence, never refresh; (d) *hook state in a machine-wide cache* — collides
across same-named clones; (e) *a vector store or external file store for nodes and artifacts* —
considered in the same audit and rejected: retrieval returns instruction fragments, similarity
reproduces cross-topic bleed, and git provenance (which traced the fabricated requirement that
prompted the audit) would be lost; (f) *mechanizing the provenance rules* (adopted vs discussed,
derived vs stated constraints) — not decidable from the payload; they stay prose.

## D33 — A fan-out states its depth, tier and effort budget at dispatch
*2026-09-10 · accepted · sharpens D10 (execution weight)*

D10 established the fan-out skill as a **context firewall**: raw input stays in disposable
sub-agent contexts and only a compact synthesis reaches the driver. It bounded what comes *back*
and said nothing about what a sub-agent may *do*, which left the larger half of the cost
ungoverned — the driver's context is a small fraction of a run's consumption and the sub-agents'
own loops are the rest. Three defaults then work against the pattern. A delegation rule stated as
a standing default in the always-loaded conduct floor is inherited by every agent at every level,
so it re-fires inside each child and the tree grows **invisibly from the session that launched
it**. An unstated model is inherited from the parent, so work dispatched precisely because it is
cheap runs at the tier the driver needed. And an agent with a bounded *return* but no bounded
*effort* terminates on satisfaction, which for a research task is never.

**Decision:** a fan-out dispatch states three bounds. **(1) Depth** — a sub-agent returns to the
dispatcher rather than fanning out again; recursion is opt-in per orchestration, never the
inherited default. **(2) Tier** — every spawn names its model explicitly; inheritance is not a
tier decision. **(3) Effort** — a source/fetch budget and a bounded return length, so the agent
stops on its budget. Depth and tier are decidable from the spawn payload, so where the harness
supports it they are enforced mechanically rather than by prose.

**Why:** the firewall protected the wrong side of the wall. Measured over three research sessions
in the memex spoke on 2026-09-10, drivers dispatched 3, 5 and 7 agents while 33, 24 and 27 ran; in
the 3-spawn run the levels below the first took 72% of the tokens, and the entire tree ran the
strongest tier because no spawn passed a model. 96% of that day's ~978M tokens were spent under
agents the driver never saw, and 94–97% of those were cache reads — single agents running to
288K-token contexts over 300+ tool calls. None of the three sessions used a governed fan-out
skill; the fan-out was ad hoc, which is the normal case and the reason the bounds belong in the
floor rather than in each skill. Depth is listed first because it is the multiplier: tier and
effort scale a run linearly, depth scales it exponentially, and it is the only one of the three
the dispatching session cannot see.

**Alternatives rejected.** *Per-skill bounds* — each fan-out skill states its own limits: fails
because the runaway case never invoked a skill. *Prose alone in the conduct floor* — the
recursion is precisely what the floor's own delegation triggers instruct each child to do, so the
counter-rule competes with a rule the agent is already following; the depth and tier rules are
mechanically checkable and a control does not compete. *A fixed depth cap of N>1* — depth is not
carried in the spawn payload, so only "am I a sub-agent" is decidable; capping at 1 with an
explicit opt-in is what can actually be enforced.

## D32 — An evaluation loop keeps its signals separate and scores against a disjoint held-out set
*2026-08-24 · accepted · sharpens D20 (evaluation loops)*

D20 established *that* a dedicated node captures verdicts at a periodic review and propagates them
back into the artifacts it maintains. It said nothing about how the verdict is produced, which left
two failure modes that make a loop look like it is working while the artifact does not improve.
A loop that blends several distinct qualities into one score destroys the only output the loop
exists to produce — *which* quality failed, and therefore which entry to correct — so the verdict
arrives as a number no one can act on. And a loop that scores against the same material that built
the artifact measures recall rather than correctness: the score rises monotonically, no failure is
ever surfaced, and the loop's own metric certifies the decay it was built to prevent.

**Decision:** two properties are part of what an evaluation loop *is*. **(1) Signals stay
separate** — never blended into one number, ranked by trustworthiness rather than averaged (a cheap
deterministic gate and an expensive human judgment are not interchangeable; the expensive one is
the ground truth the others approximate), with each failure **tagged with a failure mode** so it
routes to a specific entry. **(2) The test set is structurally disjoint** from the material used to
author the artifact — reserved from the start, never consulted while writing, **tiered by
difficulty** so easy cases cannot manufacture confidence, and grown from real failures as they
occur. The corollary: a fix is re-run against the whole set and a regression **blocks** it.

**Why:** both rules exist to keep the loop from certifying itself. Blending is the more seductive
error because a single score looks like progress; separation is what makes a verdict routable to an
entry, which is the whole mechanism D20 describes. Disjointness is the older and better-established
of the two, and the difficulty tiering is the part usually skipped — a held-out set that is
technically disjoint but uniformly easy is close to no test at all. Making the regression gate part
of the definition prevents the remaining failure, where iterating the artifact trades one failure
for another indefinitely and every individual step looks like an improvement.

**Observed in:** the memex spoke's voice `eval/` node, which runs three deliberately unblended
signals (a deterministic rule check, a rubric-scored judgment, and a blind human comparison
weighted highest as ground truth) against a held-out set kept out of the authoring material,
tiered easy-to-subtle, with a full re-run gating each profile change.

**Rejected:** (a) *one composite score with documented weights* — still unroutable to an entry, and
the weights encode a tradeoff between qualities that are not commensurable; (b) *score against the
authoring material and rely on the reviewer to notice the circularity* — the status quo the rule
replaces, and the circularity is invisible precisely because the numbers look good; (c) *leave both
to each spoke's judgment* — they are properties of evaluation as such, not of any subject matter,
and the failure modes are silent, which is the case for naming a rule rather than trusting
vigilance.

## D31 — An export method freezes an artifact into a provenance-stamped bundle for use outside the memex
*2026-08-24 · accepted · mirror image of D20 (evaluation loops); inherits the freshness discipline and the D17/D22 containment rules*

The pattern had a vocabulary for keeping an artifact current **inside** the repo (D20: an
evaluation loop pushes verdicts back in) and none for getting a usable copy of it **out**. But an
artifact's value is often wanted where the memex is not — another project, another tool, a context
with no access to this repo — and hand-copying the files strips exactly what made them
trustworthy: which version this is, how old it is, and whether it is still connected to the source.
A hand copy is also the most likely place for unversioned or sensitive material to escape, because
the copier is working outside every protocol that governs the artifact.

**Decision:** name the **export method** — a method node whose sole output is a self-contained,
point-in-time bundle derived from one or more artifacts. It is a **snapshot, not a live read**
(the bundle does not reach back at use time, and field corrections are not written back — stated in
the bundle, not hidden); it carries a **mandatory provenance block** (export date, source commit
with a dirty flag, each source's freshness stamp); it copies **only committed, already-sanitized
artifact files**, never the raw store or an encrypted carve-out, and stops and flags rather than
exporting something questionable; the bundle is **named apart from the live node** so both can
coexist in one session; and it is **regenerated wholesale, never patched**. It `reads:` its sources
and `writes:` nothing in the memex.

**Why:** the provenance block is the load-bearing part. The freshness discipline makes a stale read
honest *inside* the repo, and an export is precisely the moment that discipline would otherwise
stop at the repo boundary — a snapshot with no date and no source commit is indistinguishable from
a current one for as long as it survives, which is usually longer than anyone expects. The dirty
flag exists because the most common export is taken mid-edit. Wholesale regeneration prevents the
subtler failure, a bundle that is a partial merge of two vintages and therefore matches no version
of the source. And the naming rule is not cosmetic: a snapshot and its live node do eventually land
in one session, and identical names force the agent to choose between two things it cannot tell
apart.

**Observed in:** the memex spoke's `export-voice` node, which snapshots the voice profile into a
portable skill bundle deliberately named differently from the live drafting method, with a
provenance block covering export date, source SHA with dirty flag, and per-file calibration dates.

**Rejected:** (a) *make the export a live read of the memex* — defeats the purpose; the target
context is one that cannot reach this repo; (b) *let the bundle write corrections back* — a
write-back path from an untracked copy in an unknown context is worse than the honest limitation,
and D20's loop already covers correction from real use; (c) *treat it as ordinary method output
under `assets/`* — the status quo, which leaves provenance and the containment boundary to the
author's memory at exactly the moment content leaves the repo; (d) *share the live node's name* —
convenient until both are in context, then unrecoverable.

## D30 — An unsupplied fact is marked in place, never invented, and never quietly dropped
*2026-08-24 · accepted · third member of the provenance cluster with D18 (discussed ≠ adopted) and D27 (technical decisions posed); sibling of the freshness discipline*

The conduct floor had two rules about what may enter the durable record as **decided** (D18, D27)
and nothing about what may enter it as **fact**. Any method that renders output from facts a user
or a source supplies will meet a fact it was not given — a missing owner, outcome, assessment, or
date — and the tempting resolutions are both bad: invent something plausible, or silently omit the
field. Both are unrecoverable on a later read, because an invented fact is indistinguishable from a
supplied one and an omitted one leaves nothing to notice.

**Decision:** an unsupplied fact is written **in place** as an explicit gap marker naming what
would resolve it (`[NEEDS: <what>]`), the marker is **carried through every downstream stage**
(synthesis, sorting, drafting, assembly) rather than resolved by guesswork wherever it first
becomes inconvenient, a deliverable still holding markers **states that on its face** with a count
of the unresolved ones, and a marker is **never dropped or paraphrased away** to make output look
finished. Added to the repo-wide conduct floor rather than to any node type, so a method does not
have to restate it.

**Why:** the failure is asymmetric. A visible gap costs one question and is recoverable at any
later point; an invented fact is permanent and invisible. Making the marker survive stage
boundaries is what makes the rule structural instead of vigilance-dependent — the stage that would
paper over the gap is usually not the stage that created it. And requiring the deliverable to count
its own markers stops "looks finished" and "is finished" from diverging, which is exactly the point
at which a human stops checking.

**Observed in:** the memex spoke, where three unrelated method nodes (voice drafting, performance
reviews, meeting notes) each independently invented the same `[NEEDS: ...]` sentinel and each had to
restate the never-invent rule locally, one of them additionally inventing the blocked-answer count
on its deliverable.

**Rejected:** (a) *state it per node type* — it is not a property of methods, artifacts, or contexts
but of any output rendered from supplied facts; (b) *leave it to each node's privacy/accuracy
section* — the status quo, which is what produced three independent reinventions; (c) *drop the
sentinel and just prose the rule* — a free-text hedge is not greppable, does not survive a stage
boundary, and cannot be counted on a deliverable; (d) *let a downstream stage resolve markers
silently once the fact arrives* — resolving is fine, silence is not: the marker's whole value is
that its disappearance is visible.

## D29 — Pattern operations ship as canonical skills seeded into the spoke
*2026-08-24 · accepted · extends D10 (fan-out skills) and D23 (invocation skills); parallels D22/D24 (committed helper)*

The pattern had two skill roles, both **spoke-authored**: the thin invocation skill (D23,
discoverability for one node) and the fan-out skill (D10, context hygiene for one heavyweight pass).
Both encode a specific node's methodology, so both rightly live in the spoke. Neither covers a third
kind of work: a **pattern operation** — creating a node with the correct type, `parent:`, and USES
edges — which is identical in every spoke, is the operation most likely to be done wrong, and was
therefore being reinvented (and drifting from `ARCHITECTURE.md`) per spoke.

**Decision:** the hub carries a `skills/` directory of **canonical, domain-free skills**, seeded
into a spoke's own skills directory at bootstrap and refreshed on upgrade. First member:
`add-node`. Because a spoke may specialize its copy, upgrade **reports** divergence rather than
overwriting; the discipline that keeps this from fragmenting is that a change wanted in *every*
spoke is made in the hub and generalized, never edited spoke-by-spoke.

**Why:** the deciding question was whether such a skill travels with the repo or stays hub-side. It
travels, for the same reason the sync helper is committed into the spoke (D22/D24): a spoke must
operate itself on a machine with no hub checkout, and "you cannot add a node correctly here" is a
worse failure than a stale copy. This also draws the line the pattern was missing — **day-to-day
spoke operation** is seeded, **meta-work on the pattern** (audit / generalize / upgrade) stays
hub-side and acts on a spoke from outside. As a consequence, the portability claim is restated: the
mechanic docs are hub-only and never copied, while the *operating layer* (templates, helpers,
canonical skills) is what is seeded — all of it domain-free by construction.

**Observed in:** the memex spoke, whose hand-written node-creation skill was already fully generic
and had no canonical home to live in.

**Rejected:** (a) *ship it as a machine-level skill beside audit/generalize/upgrade* — no seeding
and no drift, but it makes a core spoke operation depend on the hub being present, and it blurs the
operation/meta-work line those skills define; (b) *symlink the spoke's copy to the hub* — removes
drift but reintroduces the same hub dependency plus a broken link on any machine without the hub;
(c) *leave node creation to prose in `ARCHITECTURE.md`* — the status quo, which is exactly what
produced a per-spoke skill; (d) *also canonicalize the thin git status/sync helpers* — rejected as
too thin to earn canonical surface; they are noted as an option in the template's git-workflow
section instead.

## D28 — A bulk-dataset artifact is tiered by durability: raw / canonical / index / rollup
*2026-08-24 · accepted · specializes the artifact node type; composes D19 (atomic entries), D22/D24 (unversioned store), D11 (provisional reads)*

The artifact node type assumed an authored, human-scale document: a catalogue, a profile, a living
guide the agent reads directly. An artifact whose canonical content is a **bulk dataset** —
thousands of machine-generated records imported from an external source — breaks that assumption in
both directions. Reading it whole destroys the context budget the routing model exists to protect,
and the raw form answers nothing without aggregation. Committing it all is wrong (repo bloat);
committing none of it is also wrong (the record is the value, and `grep` and history are why it is
in git at all).

**Decision:** such an artifact is **tiered by durability and purpose**, in four layers —
(1) verbatim source responses, unversioned, as insurance from which everything else rebuilds;
(2) the **committed source of truth**, one normalized record per line in a plain-text
append-friendly format, **sharded** on a natural key so incremental appends touch one shard, with
recurring sub-entities normalized out and referenced by id (D19 applied to rows); (3) a
**gitignored, rebuildable** query index, explicitly never authoritative and normal to be absent on
a fresh clone; (4) **committed** rollups derived wholesale from tier 2, which are the **default
read**. The artifact's protocol ranks the tiers and requires the cheapest one that answers the
question. Writing is **mechanical and single-writer**: only the importing method writes, derived
tiers are regenerated never patched, and a manual tier-2 correction must be recorded in the
importing node's `memory/`, since a rebuild from tier 1 would silently revert it.

**Why:** the four tiers are not four copies — each answers a different question about durability.
Raw is reconstructible and bulky, so it leaves git. Canonical is small per record, needs history and
`grep`, so it stays. The index is a pure function of canonical, so versioning it would be
committing a cache. Rollups are what an agent actually reads, so they must be in the repo and in
the human-readable form the rest of the KB uses. Naming the tiers turns "how do I store a big
dataset" — a fork that would otherwise be re-decided per node, inconsistently — into a convention.
The cheapest-read rule is the part that makes it load-bearing: without it the tiers exist and the
agent still greps the shards.

**Observed in:** the memex spoke's check-in history node — 12+ years of imported location records
split across raw API pages (unversioned), year-sharded records plus a normalized entity table
(committed), a rebuildable local index (unversioned), and per-entity/per-period markdown rollups
(committed).

**Rejected:** (a) *commit everything including the index* — a versioned cache, churning the history
on every rebuild for no recoverable value; (b) *commit nothing, keep the whole dataset in the
unversioned store* — loses history and `grep`, and makes the artifact invisible to the human half
of the KB; (c) *encrypt the canonical tier instead* (D17's vault) — rejected where the records are
not sensitive enough to warrant it: whole-blob re-encryption on every incremental append defeats
sharding, and it breaks plain-text search; (d) *rollups only, discard the records* — irreversible,
and it fixes the questions the dataset can answer at import time.

## D27 — Technical decisions are posed, not taken
*2026-08-24 · accepted · execution-side twin of D18 (discussed ≠ adopted); specializes D13 (conduct floor)*

The conduct floor's interrogation default (D13) governs ambiguity in **the user's request**: ask
when a gap would materially change the output, otherwise state the assumption and proceed. It says
nothing about the choices the agent makes **while executing** — storage format, tooling and
dependency selection, schema shape, sync cadence, decomposition. Those were being decided
unilaterally and then written into the durable record (node `CLAUDE.md`, `memory/decisions.md`, the
continuity register) as settled decisions.

**Decision:** where an implementation choice is a **genuine fork** — two or more defensible options,
none already fixed by the operational spec or an existing convention — the agent presents the
options with its reasoning and asks, rather than picking one and reporting it as settled. A choice
with only one conforming answer is not a fork and earns no question.

**Why:** the failure is structural, not stylistic. An unsurfaced fork enters the record as a
decision the user never made, and every subsequent read treats it as given — the same provenance
corruption D18 prevents, from the opposite direction. D18 stops the agent recording the *user's*
unconfirmed proposals as decisions; this stops it recording **its own**. In a pattern whose durable
value is an accurate record of what was decided and why, an agent-authored decision indistinguishable
from a user-authored one is a defect in the record itself. Nodes are also long-lived: a storage or
tooling choice made silently on day one constrains every later session, and by then the fork is
invisible.

**Observed in:** the memex spoke, building a data-import node — tooling, storage tiering, and sync
cadence all landed in the decision log as stated facts rather than as posed choices.

**Rejected:** (a) *widening the D13 interrogation rule* to cover implementation — D13 is calibrated
to ask sparingly about the request, and loosening it there would make ordinary work chatty without
targeting the actual failure; (b) *log-then-confirm* — record the choice and flag it for review —
which loses the fork, since a written decision reads as settled no matter how it is annotated;
(c) *ask about every technical choice* — rejected as the friction the "genuine fork" qualifier
exists to bound.

## D26 — The raw-document store is visible (`raw-docs/`), and relocating it is a committed migration
*2026-07-21 · accepted · amends D22 (store name) and D24 (baseline handling)*

The raw-document store's directory is **`raw-docs/`**, not the dot-prefixed `.raw-docs/` D22
specified. Two rules follow. First, a naming rule: **a directory holding content is visible; a file
holding machine-local config stays dotted.** Gitignoring is what keeps the store out of version
control — the leading dot was incidental, and it actively hurt, because vault-style browsers and
most file managers hide dot-directories entirely. A store the pattern describes as "ordinary local
files you can `Read`/`Glob`/`grep`" was invisible to the human half of the knowledge base. The
per-repo sync override (`.raw-docs.env`) is config, so it keeps its dot.

Second, **relocating the store is a migration, not a `mv`.** D24's bidirectional sync is stateful,
and the sync tool keys its stored baseline to the *endpoint paths* — so moving the local store
invalidates the baseline, and the stale listings left behind are worse than none, since a naive
"do I have a baseline?" probe still finds them and skips the auto-reseed. The pattern therefore
ships a **committed migration helper** beside the sync helper, under the same in-place,
repo-relative discipline: reconcile the old path with the remote *first*, move it, drop the stale
path-keyed baseline, re-seed with an explicit union re-sync. It is idempotent, refuses to guess
when both paths exist, and aborts before moving if the pre-move reconcile fails. The sync helper
complements it by **refusing to run** against a legacy layout rather than silently creating an
empty store beside it — a fail-loud default, consistent with the store's existing absence gate
(never infer absence from a store that isn't set up). The remote is untouched: its path derives
from the repo's directory name, not the store's, so the re-seed re-lists rather than re-uploads.

**Alternative rejected:** make the un-hidden name an optional MINOR, leaving both layouts valid.
Rejected because canonical would then have to describe two store paths indefinitely, every
downstream doc reference would need hedging, and the migration is cheap and mechanical — a
one-shot script run, no data movement on the remote. A pattern with one correct answer beats a
pattern with a permanently forked one.

First observed in: the `memex` spoke, 2026-07-21 — the store was invisible when the repo was
opened as an Obsidian vault; the rename immediately surfaced the stale-baseline hazard, which is
the half of this decision that generalizes beyond the dot.

---

## D25 — External dependencies: per-machine prerequisites, declared per construct, verified unconditionally by memex-upgrade
*2026-07-15 · accepted*

A construct generalized into the pattern may rely on state that lives **outside git** — a
machine-local file, directory, symlink, or binary that `git clone` does not provide. Formalize
this as an **external dependency**: declared explicitly in the construct's `MIGRATIONS.md`
version-log entry (`External dependencies:` line), and checked by `memex-upgrade` on **every**
run regardless of whether the spoke's `.memex/version` is already current. This state is scoped
to the **machine/working-copy**, not the **repo version** — a spoke stamped at the latest version
says nothing about whether a given machine has ever provisioned what that version's constructs
need.

One instance applies to **every** spoke unconditionally, independent of adopted MINORs:
`~/.claude/memex`, a symlink to the canonical hub's `memex/` directory, which `memex-upgrade` /
`memex-audit` / `memex-generalize` all need to resolve their own `${CLAUDE_SKILL_DIR}/../../memex/`
canonical-path convention.

Rationale: surfaced when `memex-upgrade` was run against the `memex` spoke on a machine where
`~/.claude/memex` had never been created. The spoke was correctly stamped at the latest version,
so a version-gated migration would never have caught the gap — nothing was pending — yet the
skill's own path resolution silently depended on a symlink nobody had provisioned, and had to be
found by hand instead. The raw-document store (D22) has the same shape (`~/.claude/raw-docs.env`
+ an installed `rclone` binary) but had never been named as a structural category, so nothing
forced it to be checked independent of the version stamp.

First observed in: the `memex` spoke, 2026-07-15 — during a `memex-upgrade` run where the spoke's
own raw-doc-store adoption was also found pointing at the wrong helper location (see MIGRATIONS.md
1.4.0).

---

## D24 — Raw-document store sync is bidirectional (`rclone bisync`), superseding D22's additive one-way copy
*2026-07-15 · accepted · supersedes the sync-semantics sub-decision of D22*

The raw-document store (D22) syncs **bidirectionally** via `rclone bisync`, not the additive
one-way `rclone copy` D22 originally specified. Creates *and* deletes propagate **both ways**:
deleting a raw doc on one machine deletes it everywhere. The single verb is `sync` (the former
`pull`/`push` one-way verbs are gone). It is **single-writer-at-a-time** — run from one machine at
a time; a genuine concurrent edit on both sides is preserved as conflict copies (`..path1`/
`..path2`), never silently dropped. Everything else from D22 is unchanged: current-state-only, the
committed in-place helper, machine-local config, the absence gate, and containment.

Bidirectional sync is **stateful**, which is the cost this decision accepts: a per-repo baseline
(prior listings in a machine-local workdir, e.g. `~/.cache/sync-raw-docs/<repo>/`) lets bisync tell
a real delete from a never-seen file. Three mechanics keep that robust and safe: (1) the **first
sync auto-seeds** the baseline with a union `--resync` (no deletions, local wins conflicts), so
adoption needs no manual step; (2) a tracked **`.keep` sentinel** keeps the store dir non-empty so
deleting the *last* real file still propagates instead of tripping bisync's empty-Path1 abort; (3)
bisync's default **`--max-delete` guard** aborts a run that would delete more than half of either
side, catching a blown-away or half-mounted source before it destroys the other side.

**Why the reversal:** D22 rejected bisync on the grounds that "an accumulating store wants additive
`copy`; two-way delete sync risks destroying remote data on a stale local." Two things changed the
call. First, the *requirement*: a store used across machines must let a deletion **stick** —
additive-only sync silently resurrects any file still present on another machine, so the user can
never actually remove something. Second, the *risk is now mitigated* rather than merely feared: the
`--max-delete` guard, the `.keep` sentinel, the `--resync` baseline, and single-writer-at-a-time
discipline together address the "stale local wipes remote" hazard that motivated the original
rejection. The store is no longer assumed purely accumulating; it is a mirror the user curates.

**Rejected:** (a) **keeping additive one-way `copy`** — the status quo; fails the deletion-sticks
requirement. (b) **one-way mirror (`rclone sync`) per direction** — makes each direction
delete-propagating but forces the user to pick a source of truth every run; a wrong-direction run
(e.g. mirror-pull onto a freshly-populated local) destroys data with no baseline to catch it.
Bisync's stateful reconciliation is safer for a symmetric two-machine store. (c) **conflict
auto-resolution** (newest-wins) — silently discards one side of a real concurrent edit; preserving
both as conflict copies is the safe default for a single-writer store where a conflict signals a
discipline violation worth surfacing. First observed in the memex spoke (`.memex/bin/sync-raw-docs`
rewritten to bisync, verified end-to-end: create/delete propagation both directions); the reference
helper at `memex/bin/sync-raw-docs` now uses bisync.

## D23 — Thin invocation skills: a second, harness-native routing surface for direct-entry nodes
*2026-07-15 · accepted*

A method node meant as a **direct session entry point** may be exposed as a **thin invocation
skill** — a harness-native skill (here, a `repo-skills/` entry symlinked to `.claude/skills/`)
whose body is only a trigger `description` in the user's phrasing, an instruction to read that
node's `CLAUDE.md` and follow it, and one line restating the node's critical `reads:`/`writes:`
edges. The skill carries **no procedure of its own**; all methodology stays in the node. Adopting
it is optional and per-node: add a skill only for a node a user would invoke *by name*; a node
reached only through another node's edges gets none.

**Why:** routing (D1's associative walk) is model-mediated, and its weakest hop is topic → entry
node — a judgment against the always-loaded index keywords that depends on the agent *remembering
to consult the index at all*. A skill `description` is matched by the harness itself, independent
of that judgment, so the node stays reachable when keyword-routing misses. The two surfaces are
**redundant by design**: index keywords and skill descriptions backstop each other. Keeping the
skill a *thin pointer* (not a fork of the node's logic) preserves the single-source-of-truth rule —
the same discipline the fan-out skill follows (D10): the skill executes the node's methodology and
owns no rules, so changing the node changes the behavior with no second copy to drift.

**Rejected:** (a) **inlining the procedure into the skill** — forks the methodology into two
places that drift; the node must stay the single source. (b) **relying on index keywords alone** —
leaves the weakest routing hop unbacked; a mistyped or unremembered topic silently fails to route.
(c) **a skill per node unconditionally** — clutters the harness surface with nodes no user invokes
directly (pure `reads:` targets), diluting match quality. First observed in the memex spoke
(`repo-skills/write-as-me`, `repo-skills/perf-review` as thin pointers to their method nodes).

## D22 — External unversioned raw-document store, provisioned by a committed in-repo helper
*2026-07-15 · accepted*

Adds a **second bounded exception** to the share-by-default posture (the first being the encrypted
vault, D17): a **gitignored `.raw-docs/` sidecar** for content too **large or private to version**
(scans, exports, media, attachments). It sits *outside* git entirely — no repo-size cost, no
GitHub exposure, no versioning — and is synced to a personal cloud remote via a
**provider-agnostic `rclone` helper**. The repo names no provider, secret, or binary path; those
live only in machine-local env files (`~/.claude/raw-docs.env`, overlaid by an optional gitignored
`<repo>/.raw-docs.env` — later wins), so config is per **(machine, repo)** and swapping backends is
a per-machine edit. The helper is **committed with the repo at `.memex/bin/sync-raw-docs` and
invoked in place** (repo-relative, PATH-independent), so it travels with the repo and self-provisions
on any checkout. Because provisioning is per-machine, the agent **validates before use** by running
the helper (`pull`/`push`); the helper resolves the sync binary without PATH, requires a remote, and
exits non-zero *"not configured on this machine"* when unset — on which the agent surfaces and
**asks the user** rather than assuming absence. This extends the **absence gate** (unreadable/empty
≠ absent) from the encrypted vault to a *synced* store, and reuses the same **containment** rule
(store contents never promoted into git-tracked files). The store is current-state-only (no
history), additive (no delete propagation), single-writer (last-write-wins).

**Why:** a living memory accumulates heavy or sensitive binaries that don't belong in git — too big
(bloats the repo, slows clones), too exposed (public GitHub), or not worth versioning. The encrypted
vault (D17) solves *secret-in-git*; it does not solve *don't-put-it-in-git-at-all*. A gitignored
sidecar with an external sync is the minimal answer. Making the helper a **committed in-repo script
invoked in place** — rather than a shared binary installed once at a machine-global path — was the
key call: it means the pattern **self-provisions** (nothing to install; the script is version-
controlled and can never be missing) and there is a **single source of truth** that upgrades with
the repo. Keeping all provider/secret config machine-local preserves the goal that the repo stay
provider-agnostic and safe to push. The absence gate is the same failure-mode guard as D17,
generalized: *unreadable, unconfigured, or unsynced* must never be read as *the document doesn't
exist*, or the agent silently loses data the user knows is there.

**Rejected:** (a) **a shared helper installed to a machine-global path** (e.g. `~/.claude/bin/`) —
requires an install step and leaves the script uncommitted with no source of truth (exactly the gap
observed in the first spoke: the helper existed only as a local file on one machine, so the store
silently failed elsewhere); the in-repo committed helper removes both problems. (b) **committing
the raw files themselves** (or via git-crypt) — reintroduces the repo-size/exposure/versioning cost
the store exists to avoid; the encrypted vault already covers content that *must* stay in git. (c)
**`bisync` / delete propagation** — an accumulating store wants additive `copy`; two-way delete sync
risks destroying remote data on a stale local. (d) **baking provider/remote config into the repo** —
breaks provider-agnosticism and risks pushing secrets. First observed in the memex spoke (the
`.raw-docs/` store across its three raw-doc-store commits); the reference helper now lives canonically
at `memex/bin/sync-raw-docs`.

## D21 — The pattern (and any repository built on it) is named a *memex*
*2026-07-01 · accepted*

The pattern this repo instantiates — and any repository built on it — is named a **memex**, after
Vannevar Bush's device from "As We May Think" (*The Atlantic*, July 1945): a personal store of all
one's records, consulted at speed via user-built **associative trails** of linked items, modeled on
how the mind moves by association. The name is adopted as the proper term in DESIGN.md (the portable
pattern) and for any instance repo; "a memex" replaces the placeholder "the knowledge-base pattern."

**Why:** the name should foreground what separates this from a generic knowledge graph, and Bush's
memex captures the whole in one established word. It is (a) a **memory extender** operated as a
second store of knowledge — the agent-native, living-memory character; (b) traversed by **associative
trails** — precisely the routing walk across the IS-A and USES edges (D1); and (c) a store of records
*and* the means to use them — matching the pattern's fusion of accumulated knowledge with the
processes that grow it. Graph/structure-only names name only the least distinctive facet. The lineage
(the direct conceptual ancestor of hypertext and the personal computer) is a feature, not a cost.

**Rejected:** (a) **mind-map** — collides with the established Buzan diagram and reads static; (b)
**mind-graph** — generic; foregrounds structure alone and undersells the process/agent/living facets;
(c) **knowledge-graph** and **engram** — already taken (engram is an existing indexing product noted
in `knowledge-search/basic-memory-research.md`); (d) **exocortex / trellis / mycelium / codex /
grimoire** — strong runners-up, but each foregrounds a single facet (external-brain, living-structure,
network, book, spellbook) where memex carries all of them at once. The one cost — the term assumes the
Bush reference — is judged worth it for an audience of one who knows it.

## D20 — The evaluation loop: a dedicated method node that propagates periodic verdicts back into the artifacts it maintains
*2026-07-01 · accepted*

An artifact's freshness discipline (D11) makes a stale read *honest* and corrects it *at the point of
use* — but nothing actively drives corrections **back into** the stored entry, so the same mistake
recurs on the next read. This adds the missing half: a standing **method node whose sole job is to
close the feedback loop.** It captures outcomes/verdicts at a **periodic review** and **propagates**
each one into the specific artifact it affects (via the node's USES `writes:` edges), editing the
governed entry in place per that artifact's protocol. Defining properties: (a) a **dedicated node**,
not propagation logic scattered across the domain's other methods; (b) **batch capture at a periodic
review**, not log-as-you-go; (c) **real signal = actual outcomes/verdicts, never session approvals**;
(d) a explicit **verdict→artifact routing table** so no observation is silently dropped.

**Why:** without a node that *owns* the loop, keeping artifacts current depends on whichever method
happens to be running remembering to write corrections back during unrelated work — which is exactly
how a living catalogue rots into a stale snapshot. Making the loop a first-class node makes the
feedback **structural, not vigilance-dependent** (the same move D10 made for context hygiene and D16
for session continuity). It **generalizes D15** — firsthand-observation harvest — from a source-tier
rule into a standing pattern that fans *one* review's observations across *several* artifacts at once.
Batch-at-review trades in-the-moment accuracy for zero daily friction; that was the explicit design
choice.

**Rejected:** (a) folding propagation into each writing method — scatters the loop across nodes, so
it is easy to skip and impossible to audit as a whole; (b) log-as-you-go capture — daily friction the
user won't sustain; (c) relying on freshness-at-use (D11) alone — corrects a read but never improves
the stored entry, so the defect is re-encountered every time; (d) a generic "review" step in an
existing method rather than its own node — buries a cross-artifact concern inside one method's flow.
First instance: the `food/food-journal` node, which reads the four food artifacts + `health-tracking`
and writes verdicts back into `component-guides` (technique), `restaurant-catalogue` (venues),
`food-preferences` (durable taste), and the `recipe-research` meal bank, batched inside the weekly
review.

## D19 — Composition-by-reference: normalize an artifact into atomic entries that other data composes
*2026-07-01 · accepted*

An artifact may be **normalized into atomic, single-concern entries** (one unit = one file, identity =
category + name) that another data set composes **by reference** rather than duplicating the unit
inline in every composite. Improving one entry then propagates to **every composite that references
it** — the technique fix is made once, not once per composite. Dedup is on the entry identity: never
create a second entry for the same unit, update the existing one. The guard: normalize only when a
unit **genuinely recurs** across composites; a one-off unit stays inline in its composite.

**Why:** the naive "one self-contained document per composite" layout duplicates every shared unit, so
the copies drift and a single real-world improvement must be re-applied N times (and usually isn't).
Factoring the recurring unit into one canonical, governed entry — the database-normalization / DRY move
applied to a living artifact — collapses N edits to one and keeps every composite true by construction.
This is the **input-side twin of D12**: D12 caches *derived output* when the input space recurs; D19
factors shared *input data* when the unit recurs. It also pairs with D20 — normalized atomic entries are
exactly what a verdict-propagation loop targets, since a verdict names one component, not a whole meal.

**Rejected:** (a) self-contained composites (each meal a full standalone recipe) — duplicates shared
technique, drifts, and multiplies every edit; (b) one flat catalogue file of composites — same
duplication, plus it grows unboundedly; (c) normalizing *everything* regardless of reuse —
over-engineers genuinely one-off units into ceremony for no propagation benefit. First instance:
`food/component-guides` (atomic `proteins/`·`vegetables/`·`sauces/`·`bases/` guides) composed by the
`recipe-research` weeknight-dinner bank, so a technique improvement updates every meal that uses it.

## D18 — Discussed ≠ adopted: surfaced suggestions default to *unadopted*, and are marked as such until the user confirms
*2026-06-25 · accepted*

A fifth agent-conduct default (extends D13). Anything that surfaces in a session — a suggestion,
option, recommendation, or answer to "what could I do?" — is a **proposal, not a settled fact or an
adopted decision**, until the user **explicitly** says they did / chose / decided it. The default
status of everything the conversation produces is **unadopted**, and the burden is on explicit
confirmation to upgrade it. Concretely: (a) a proposal is never written into a node, artifact,
memory, or log as done / in place / configured / decided; (b) a prior suggestion is never carried
forward in a later turn as established context; (c) anything not yet confirmed is marked **very
clearly** as a suggestion (a `proposed`/`candidate`/`suggested` status, or a plain "not adopted"
note) visibly distinct from confirmed content; (d) when adoption is uncertain, the agent asks or
records-as-suggestion rather than silently upgrading.

**Why:** the living-memory, persist-everything posture has a dangerous interaction with ordinary
brainstorming — the agent treats whatever came up and wasn't contradicted as accepted, then bakes it
into the durable record as fact. The user then carries a KB that asserts things they never did (the
X-T5 C1–C7 custom recipes recorded as configured when only discussed; a recommended coffee shop
logged as visited/chosen when only proposed). Inverting the default — *nothing is adopted unless
explicitly said so* — makes the record honest by construction. It is the conduct-floor twin of D11's
freshness discipline (don't assert stale facts as current) applied to provenance instead of time:
don't assert unadopted proposals as decisions. It also complements catalogue **status vocabularies**
(restaurant-catalogue, community-catalogue) by making "candidate vs. adopted" a repo-wide default,
not a per-artifact convention.

**Rejected:** (a) the status quo — treat surfaced ideas as accepted unless the user objects; this is
exactly the failure being fixed, and it silently corrupts the durable record. (b) Confirming every
suggestion before responding — taxes ordinary brainstorming and contradicts the act-when-you-can /
conciseness defaults; the fix is in how proposals are *recorded and carried*, not in gating the
conversation. (c) Leaving it to each artifact's status vocabulary — too narrow; the mistake happens
in memory, logs, and prose too, so it belongs in the always-loaded conduct floor.

## D17 — Sensitive content lives in a bounded encrypted carve-out with a readability gate and a containment exception
*2026-06-24 · accepted*

A living-memory KB whose default posture is "persist and share everything, commit constantly" needs a
**bounded exception** for material too sensitive to sit in cleartext. The pattern: a dedicated
**encrypted sub-tree** (here the git-crypt'd `private-docs/`) governed by two rules that **explicitly
override the share-by-default posture**:

1. **Readability gate — unreadable ≠ absent.** If the sub-tree is missing, empty, or reads as
   ciphertext, the encryption is locked (or unsynced) on this machine; the agent must **not** infer the
   documents don't exist, must not parse or re-commit the blobs, and must stop and ask for an unlock
   rather than silently proceeding as if empty.
2. **Containment carve-out.** The share-everything default does **not** apply to the contents.
   Sensitive values — and sensitive facts *derived* from them — never leak into cleartext: not into
   other nodes, memory, logs, or commit messages. Only clearly non-sensitive conclusions may surface
   outside the vault; when unsure, the fact stays in.

The vault is subject to the same **freshness discipline** (D11): sensitive documents decay (annual
renewals, coverage changes) and carry effective/expiry dates.

**Why:** the share-by-default rule is correct for ordinary knowledge but actively dangerous for IDs,
financial, and medical documents. Rather than weaken the global default — which would dull the
living-memory behavior everywhere — the sensitive case is handled as a **localized carve-out** with its
own posture. The readability gate exists because the most likely failure is silent: an agent on a locked
machine sees nothing and "helpfully" concludes the document is missing, or tries to re-commit a blob —
both wrong. Making locked-vs-absent an explicit branch removes that failure mode.

**Rejected:** (a) keeping sensitive docs out of the repo entirely — forfeits the single-home benefit and
the agent can't use them at all; (b) relying on `.gitignore` instead of encryption — protects the remote
but not local cleartext, and an ignored file is invisible to the KB; (c) loosening the global
share-default to "share unless sensitive" — pushes a security judgment into every ordinary write; the
carve-out keeps the default crisp and localizes the exception.

## D16 — A cross-session continuity register, decoupled from the harness session lifecycle
*2026-06-20 · accepted*

The agent harness's session boundary does not coincide with the **logical** continuity of the work — a
task spans many sessions, and a session may touch many topics. The pattern adds a **standing
continuity register**: every session, before other work, **opens or resumes** a per-topic log and
appends three kinds of entry as they occur — **facts** established, **decisions** made, **open
questions** left. The register is the **resumption surface**: a later session on the same topic resumes
the live file instead of reconstructing state. It is valuable even when a session produces no other
artifact, and it is independent of any node's subject matter — entries reference touched nodes by path,
not by importing their content.

**Why:** without an explicit continuity surface, cross-session state lives only in the agent's transient
context and is lost at the session boundary; the user re-explains and the agent re-derives. A
lightweight always-on log makes continuity **structural** rather than dependent on the operator
remembering to summarize. Appending as-you-go (not a batch at session end) means an interrupted session
still leaves a usable trail. It is distinct from the **recording discipline** (D6): that governs
deliberate meta-work on the pattern itself; this governs ordinary session-to-session continuity of
content work. First instance: the `conversation-register` method node plus the root session-setup step
that opens/resumes a log every session.

**Rejected:** (a) relying on the harness's own session history — opaque, not topic-organized, and not a
place the agent can curate signal from noise; (b) one global log file — loses the topic-as-resumption-
unit that lets a follow-up session find and resume the right thread; (c) logging only at session end —
loses everything when a session is cut short, exactly when a resumption surface matters most; (d)
folding it into per-node memory — the log cuts across nodes and exists even for sessions that touch no
node.

## D15 — Primary firsthand observation is the top source tier; capture it stamped, harvest it into the standing artifact
*2026-06-13 · accepted*

The source-reliability floor (D13) ranks sources but stopped at researched tiers (primary editorial →
aggregator). This adds the tier **above all of them**: the user's own firsthand, in-situ observation.
Such observations are captured as they happen in a dedicated, **date-and-location-stamped** record (a
context node's `memory/field-notes.md`), treated as the **highest-confidence evidence** for the fact
they assert, and **harvested** into the relevant standing artifact — each harvested entry marked
(`→ harvested: <target>`) so the provenance trail and the catalogue stay reconciled. Firsthand entries
carry their own decay horizons (operational facts stale faster than physical-layout facts), consistent
with the per-entry freshness discipline (D11).

**Why:** a KB the user moves through the physical world with accrues evidence no web search can match —
"I was admitted to this lounge at 08:40 on this date" outranks any aggregator claim about access policy.
Without a named tier and a capture habit, that evidence evaporates at the end of the trip. Stamping
makes it honest about decay; harvesting (rather than leaving it stranded in trip notes) is what upgrades
a one-off observation into durable, reused catalogue knowledge. The `→ harvested` marker prevents the
twin failures of double-counting and of an observation silently never reaching the catalogue.

**Rejected:** (a) treating firsthand notes as just another aggregator-grade source — discards their
primacy; the person was *there*; (b) writing observations straight into the catalogue with no stamped
field-note record — loses the dated provenance and the decay horizon, and conflates "observed once on
this date" with "standing policy"; (c) leaving field notes in the trip log unharvested — the
observation never compounds into reusable knowledge, which is the whole point of an accumulating KB.
First instance: the Belgrade-Warsaw trip's `memory/field-notes.md` harvested into `lounge-catalogue`.

## D14 — Pre-authorize the web tools the agent-conduct floor depends on
*2026-06-13 · accepted*

The agent-conduct floor (D13) requires grounding real-world claims in **fresh** information and
**cross-checking material facts across ≥2 independent sources**. Those duties are only dischargeable
with live web access, so the harness permission posture **pre-authorizes the read-only web tools**
(`WebSearch`, `WebFetch`) in project settings rather than prompting per call. The general rule: a
conduct default that *mandates* a capability implies granting that capability without friction.

**Why:** before this, D13 and the permission posture were inconsistent — the conduct floor told the
agent to verify against fresh primary sources, but every such verification tripped a permission
prompt, taxing exactly the behavior the floor mandates (and silently leaving it unmet in
non-interactive runs). Pre-authorizing aligns the harness with the conduct it is meant to enable.
The tools are read-only (search + fetch), so the standing grant carries no write/destructive risk.

**Rejected:** (a) prompting per web call — friction-gates the recency/source-reliability floor and
breaks it in non-interactive sessions; (b) granting in global/user settings — overscopes a posture
that is tied to *this* repo's conduct floor; project scope is the tightest that covers it; (c) leaving
it as an unrecorded routine config tweak — the posture is a deliberate consequence of D13, not an
incidental convenience, so it belongs in the log.

## D13 — A repo-wide agent-conduct layer in the always-loaded root, inherited and specializable by nodes
*2026-06-13 · accepted*

The repo carries a small set of **agent-conduct defaults** — how the agent collaborates and
researches — in the always-loaded root `CLAUDE.md` (`## Agent conduct`). Because the root is the
top IS-A scope, these defaults are **inherited by every node** as ordinary scope instructions; a
node may layer **stricter** rules (never looser). They are the conduct **floor**. The four
defaults recorded for this repo:

1. **Inquisitive partner, materially gated.** Interrogate to sharpen the request *only* when an
   ambiguity/inconsistency/gap would materially change the output or misdirect the work; otherwise
   state the assumption and proceed. Flag gaps and inconsistencies even while proceeding (flag, not
   always block). This *gates when to ask* — it does not override auto-mode or the act-when-you-can
   default.
2. **Recency/factuality, scoped to external claims.** Verifiable real-world facts are grounded in
   fresh info or explicitly marked unverifiable; the discipline does **not** touch the user's own
   preferences, internal decisions, or subjective/creative judgment.
3. **Source-reliability floor.** Prefer primary sources; cross-check material facts across ≥2
   independent sources when they drive a decision or may have changed; name sources with a
   confidence/recency signal; surface conflicts rather than silently resolving them.
4. **Integration-opportunity highlighting.** When a task touches a system/service/dataset with an
   automation surface, surface the opportunity in one line and prefer scriptable options — but
   highlight, don't lean in or build unless asked. (This one is user-specific content; the other
   three are generic good-agent defaults.)

**Why:** these behaviors are cross-cutting — they shape *every* session regardless of which node
is active — so they belong in the always-loaded layer, not in any one node. Expressing them as
**inherited scope instructions** reuses the existing IS-A mechanism (D2/D3) rather than inventing a
new construct: the root is just the top scope, and conduct is inherited context like any other. The
material-impact gate on interrogation is what reconciles "be an inquisitive partner" with auto-mode
and the conciseness defaults — without it, the instruction would make the agent tedious on trivial
asks.

**Rejected:** (a) a flat "always ask to sharpen the request" — contradicts auto-mode and the
concise/act-when-reversible defaults; replaced by the material-impact gate. (b) applying
recency/source discipline to *all* node content — wrong for preference/decision/creative nodes
where the stored content is authoritative by definition; scoped to external-world claims instead.
(c) "always mention programmatic integration" verbatim — noisy; gated to tasks that actually touch
an automation surface, and framed as a one-line highlight rather than a push. (d) a separate
conduct-node or a new frontmatter construct — unnecessary; the root scope already inherits
downward.

## D12 — Derived output may be persisted into a durable artifact when its input space is small and recurring
*2026-06-13 · accepted*

Output that is **computed** from other data — a recommendation, a ranking, a resolved choice —
which the naive intuition would regenerate per use and discard, **may instead be persisted into a
shared artifact** when the space of inputs it depends on is **small and recurring**. The test is
reuse: if the same input combination recurs across instances (the same few options evaluated again
and again), caching the derived result turns a repeated derivation into a lookup and preserves the
judgment encoded in it. A persisted derivation is governed data like any other — in particular it
is subject to the freshness discipline (D11): stamped, and re-verified before reliance.

**Why:** the default assumption is that derived output is ephemeral and belongs in the consuming
context, not a durable store. But when inputs repeat, regenerating the derivation each time is
wasted work, and the derivation often encodes real judgment worth keeping. The guard is what keeps
this from over-applying: persist only when the input space is genuinely small and recurring.

**Rejected:** (a) always regenerating derived output per use — discards reusable judgment and
repeats work when inputs recur; (b) storing the derivation in the per-instance context — scatters
the same answer across instances and forfeits the cross-instance reuse that justifies caching it.
For a large or one-off input space, deriving on demand remains correct. First instance: the airport
lounge **recommendation matrix** (best card × airline × cabin) cached in each airport profile,
because the same handful of card/airline/cabin combinations recur across trips through the same
airports.

## D11 — Decaying artifacts: per-entry freshness stamp, eventual consistency, correctness restored at use
*2026-06-13 · accepted*

An artifact whose facts **decay** (open/closed status, access terms, prices, schedules) carries a
**per-entry freshness stamp** (a date) and declares itself **eventually consistent**:
cross-references between entries are not kept globally coherent, and a stale read is corrected by
**re-verification at the point of use**, not by the artifact holding globally-current state. The
artifact's read/write protocol states this explicitly — reads are *provisional*, and a consumer
must re-verify before relying on an entry for a real-world action. "Freshness/decay policy" thereby
joins layout, identity/dedup, and changelog as a standard element of an artifact's protocol.

**Why:** keeping a whole artifact globally fresh and internally coherent is impossible for a KB
whose facts turn over unpredictably and which is written incrementally across sessions. Per-entry
stamping makes staleness honest and visible; pushing the freshness guarantee to re-verification at
use puts the cost where it is affordable — one entry, on demand — instead of demanding a global
refresh on every write. Now expressed in two artifacts (`restaurant-catalogue`'s blanket
"re-verify, Mar–May 2026" and `lounge-catalogue`'s per-entry `updated-at` + eventual-consistency
clause), which is the threshold for promoting a duplicated idea to a convention.

**Rejected:** (a) a single artifact-level "last updated" date — too coarse; one artifact
accumulates entries of wildly different ages. (b) Cascading re-validation on write (when entry X
changes, refresh every entry referencing it) — couples entries, turns every write into a graph
walk, and still cannot cover decay from external causes. (c) Trusting the catalogue as current —
the exact failure mode this guards against.

## D10 — Heavyweight procedures run as fan-out skills (context firewall); methods dispatch to them
*2026-06-13 · accepted*

A method executes in one of **two weights**. Lightweight, one-off work runs
**conversationally** in the main session. A **heavyweight pass** — one that would pull a
large volume of raw external input (web pages, documents) into context — runs instead as a
**skill that fans out sub-agents**: each sub-agent fetches and processes one slice of raw
input, discards it, and returns only a compact, synthesized, bounded result under an
enforced return contract. The raw input never enters the main session; only the synthesis
does. The skill is a **context firewall**. The method node **dispatches** to its heavyweight
skills — naming them and the artifacts they write — rather than inlining the procedure; the
skill executes the node's methodology and owns no rules of its own, so when the methodology
changes the skill follows it.

**Why:** a single heavyweight research step done inline blows up the main context window,
and the burden of catching it early fell on the user. Pushing raw-input handling into
disposable sub-agent contexts makes the firewall **structural, not vigilance-dependent**,
while keeping the main session clean and auditable. Splitting by weight preserves the
low-friction conversational path for small work.

**Rejected:** (a) all research inline — the status quo failure mode being fixed; (b) making
*every* research interaction a skill — taxes trivial questions with skill ceremony; (c) one
mega-skill per domain instead of one skill per coherent operation — couples unrelated passes
and bloats each invocation's scope. First instances: the `travel` domain's
`/destination-briefing` and `/venue-research`, both dispatched by the `travel/trip-research`
method node.

## D9 — `add-project` reworked into node-aware `add-node`; legacy structure retired
*2026-06-12 · accepted*

Replaced the `add-project` skill (which scaffolded a flat project: `CLAUDE.md` + `memory/`
+ `assets/`, no type, no axes) with `add-node`: it settles the node **type**
(method/artifact/context), its **`parent:`** (IS-A placement, including new-domain and
singleton cases), and its **`reads:`/`writes:`** edges, grills the definition, scaffolds
per ARCHITECTURE.md, and registers the node in the root index. Removed the dead
`## Project structure (legacy projects only)` section from the root `CLAUDE.md` (migration
is complete; node structure is defined in ARCHITECTURE.md), keeping the still-valid `.env`/
`memory/`/`assets/` conventions as a `## Node structure` pointer.

**Why:** `add-node` is the one path by which new knowledge enters the repo; leaving it on
the flat-project model meant every new entry started off-model. The grill heart is kept.

**Rejected:** keeping `add-project` and deferring (the entry path is too central to leave
inconsistent). Not reworked: `projects-status` / `projects-sync` are git-health utilities
that scan directories regardless of layout — only minor "project" terminology drift, left
as known low-priority debt.

## D8 — `parent:` replaces `domain:`; introduce scopes where depth is real
*2026-06-12 · accepted*

Rolled out the explicit IS-A link (D3) across the whole repo: every node and scope
`CLAUDE.md` now declares `parent:` (a repo-relative path; `.` = the repo root / top
scope), replacing the old `domain:` label. Nothing read `domain:`, so the replacement is
clean. Intermediate scopes are introduced only where real specialization exists — the
first is `travel/trips/`, a scope above the individual trip context nodes holding the
shared trip-session conventions (activation set, new-trip scaffold) that previously sat,
mis-levelled, in `travel/CLAUDE.md`. Trip nodes now `parent: travel/trips`.

**Why:** makes the inheritance chain explicit and bottom-up navigable (D3), and honours
arbitrary-depth IS-A (D2) without manufacturing depth where none exists.

**Rejected:** (a) keeping `domain:` alongside `parent:` — redundant, since the domain is
derivable by walking `parent:` to the top-level dir; (b) flat single-level parents
everywhere — would have left the genuine trip-level specialization mis-levelled at the
domain. Deeper trip sub-scopes (domestic/international) were considered and deferred: too
few trips and too little shared convention to justify the layer yet.

## D7 — Content layer is non-portable; per-node memory stays node-scoped
*2026-06-12 · accepted*

Nothing in the content layer carries to another repository — not a node, a domain, a
keyword, nor a per-node memory file. A future repo built on this pattern is about
entirely different topics (e.g. work tasks). Only the *mechanics* in DESIGN.md travel.
The sixteen per-node `memory/decisions.md` files are subject-scoped and never portable;
this top-level DECISIONS.md is the only log whose entries are meant to be carried
forward.

**Why:** keeps the portable/non-portable boundary unambiguous, so spinning up a new
repo is "copy DESIGN.md + DECISIONS.md, discard everything else" rather than a sorting
exercise.

**Rejected:** a per-entry `Scope: portable | repo-specific` marker on DECISIONS.md
entries — examined and dropped. The genuinely repo-specific structural decisions turn
out to be either too small to be ADRs (they are ARCHITECTURE.md prose) or one-time
historical artifacts (the legacy-project migration) that no future repo would adopt.
There is no standing category of repo-specific decision worth a marker.

## D6 — `design-mode` skill: retrospective, manual recording of model changes
*2026-06-12 · accepted*

A `design-mode` skill marks when a session is doing meta-work — changing the repo's own
behavior or structure — and is the only context in which DESIGN.md and DECISIONS.md are
actively updated. It is **retrospective and manual**: invoked after a change has
settled, told what to record. There is no tripwire and no automatic capture.

**Why:** most in-flight structural changes are experiments that get reverted;
auto-capturing them would pollute the record with throwaway state. Manual, after-the-fact
recording captures only what proved durable. It also keeps meta-concerns out of ordinary
sessions entirely (see D5).

**Rejected:** an automatic tripwire ("if about to modify ARCHITECTURE.md or add a node,
record a decision"). Rejected because it fires on experiments. The accepted cost is that
some structural evolution goes unrecorded until the user deliberately enters design-mode
to capture it.

## D5 — The repo is a first-class daily-use KB, not architected as a prototype
*2026-06-12 · accepted*

Although this repo seeds a generalizable pattern, its architecture is optimized for
**everyday use as a knowledge base**, not for being a prototype. Meta-concerns (the
portable pattern, the design rationale) are stored but **inert by default** — they do
not shape ordinary sessions. They become active only under `design-mode`.

**Why:** baking "this is a prototype" into the operating instructions would tax every
ordinary interaction with meta-concerns it does not need, and risks compromising
day-to-day behavior. Separating the two keeps daily use clean.

**Rejected:** treating the repo primarily as a reference implementation, with the
generalization effort visible in the default operating docs.

## D4 — Three repo-wide docs: ARCHITECTURE, DESIGN, DECISIONS
*2026-06-12 · accepted*

- **ARCHITECTURE.md** — operational and repo-specific: how *this* repo is organized and
  maintained. Updated freely as the repo evolves.
- **DESIGN.md** — the portable pattern only: the mechanics a different repo would adopt.
  Zero domain content. Updated deliberately, under design-mode.
- **DECISIONS.md** — this log: ADR record of model-level decisions.

Some duplication between ARCHITECTURE.md and DESIGN.md is accepted (e.g. node types
appear in both) in exchange for not polluting daily repo usage with meta-repo framing.
DECISIONS.md carries the *why* once, so rationale is not duplicated across the other two.

**Why:** cleanly separates "operate this repo" from "adopt this pattern elsewhere"
without forcing every reader through the meta layer.

**Rejected:** a single ARCHITECTURE.md that is rewritten to describe the abstract
pattern with this repo as an example — rejected because it forces meta-framing into the
document people use to operate the repo day to day.

## D3 — Explicit `parent:` frontmatter for bottom-up IS-A navigation
*2026-06-12 · accepted*

Each node (and intermediate scope) declares its IS-A parent explicitly via a `parent:`
frontmatter field, rather than leaving the inheritance chain to be inferred from
directory nesting. This makes the chain navigable bottom-up, not only top-down.

**Why:** the agent needs to walk *up* the hierarchy to load every ancestor's
instructions before acting on a node; inferring that purely from path structure is
fragile. An explicit link is robust and self-documenting.

**Rejected:** relying on directory nesting alone (the prior implicit mechanism).

## D2 — Inheritance is arbitrary-depth, additive, and specific
*2026-06-12 · accepted*

The IS-A hierarchy may be arbitrarily deep (e.g. `location → country → city`;
`trips → domestic → la-2026`), not the single domain level the original model assumed. A
child inherits all ancestor instructions and adds its own more-specific instructions and
knowledge; the two layers may overlap, and both are part of the context. Hierarchical
containment **always** implies instruction inheritance.

**Why:** real knowledge nests deeper than one level. A city specializes a country which
specializes the general notion of a location; each level adds genuine, more-specific
context (e.g. Serbia allows indoor smoking → check it for venues; a city tips 10% against
the national norm).

**Rejected:** flat, single-level domain inheritance (the original model).

## D1 — Two orthogonal axes (IS-A + USES) replace "directed graph of nodes"
*2026-06-12 · accepted*

The mental model is **two orthogonal axes**, not a single graph:

- **IS-A (hierarchy)** governs the *scope of inherited context*. A child is a more
  specific instance of its parent and inherits its instructions additively.
- **USES (lateral edges)** governs *which other nodes are pulled into context* — the
  `reads:` / `writes:` dependency edges.

A node has both simultaneously and independently: a city IS-A location (inheritance) and
a trip planner USES a photographer-profile (dependency) without being a child of
photography.

**Why:** the original "directed graph of nodes" framing conflated two different
parent/child relationships — organizational/semantic inheritance vs. usage dependency.
Neither a pure graph nor a pure hierarchical catalog ("books on one shelf") captures
both; a node legitimately lives in an IS-A hierarchy *and* has cross-cutting USES edges.

**Rejected:** (a) "directed graph of nodes" alone — hides the inheritance axis;
(b) "hierarchical catalog / library" alone — cannot express cross-shelf USES edges.
