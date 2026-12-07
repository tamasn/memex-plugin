---
type: method
parent: .
summary: "Cross-session continuity register: per-topic logs every session opens or resumes and appends facts, decisions and open questions to"
keywords: [continuity, resume, where were we, last session, register, session log]
---

# conversation-register — the cross-session continuity register

Method node, seeded by `memex-bootstrap` (and by `memex-upgrade` where it is missing). A standing,
per-topic log that every session opens or resumes before other work and appends to as it goes. It
is the **resumption surface**: a later session on the same topic reads the live log instead of
reconstructing state. It cuts across nodes (entries reference touched nodes by path, never import
their content) and is kept even when a session produces nothing else. Distinct from a node's
`memory/`, which records that node's decisions and learnings.

Enforced: the end-of-turn hook blocks a turn whose session has touched no log in
`conversation-register/assets/` (the `register_dir` of `.memex/hooks.json`; see `ARCHITECTURE.md`
→ *Enforcement hooks*). The session-start hook lists the logs whose frontmatter says
`status: active`. This directory is in the default `non_node_dirs`, so reading a log is never
held back by the read gate: the log is opened before the routing line is written.

## Layout

One Markdown file per topic in `assets/`, named `YYYY-MM-DD-<topic-slug>.md` (the date the topic
started, so a reverse sort lists the newest first). Frontmatter, at the top of the file (the hook
reads only its first lines):

```yaml
---
topic: <one line naming the thread of work>
status: active | closed
---
```

## Procedure

1. **Open or resume.** At session start, check the active logs the session-start hook lists. If
   one covers this session's topic, resume it; otherwise create a new file with `status: active`.
2. **Append as you go**, not in a batch at the end, so a session cut short still leaves a trail.
   Each entry is one bullet stamped with the time from the prompt hook's `Now:` line, in the form
   `[HH:MM <zone>]`, and tagged with its kind:
   - `fact` — something established (with its source, or the node path it lives in).
   - `decision` — something the user confirmed. A suggestion that was not confirmed is not a
     decision (*Discussed ≠ adopted*); log it as an open question instead.
   - `open` — a question left unanswered or work left pending.
   Start each session's entries under a `## YYYY-MM-DD` heading.
3. **Close** a log (`status: closed`) when its thread is finished; a later session on the same
   topic starts a new file and points back to the old one by name.
4. Append-only: correct an earlier entry with a new entry, never by editing it.
