#!/usr/bin/env python3
"""Mechanical enforcement of the memex session protocol (Claude Code hooks + git pre-commit).

Canonical copy, seeded into each spoke at `.memex/hooks/memex_hooks.py` and registered in the
spoke's committed `.claude/settings.json`; the git checks run from `.memex/git-hooks/pre-commit`,
activated per clone by the SessionStart hook (`core.hooksPath`). Everything travels with the
repo, so every clone on every machine, and cloud sessions, enforce it with no per-machine
install. Per-spoke values live in the committed `.memex/hooks.json`; per-clone machine-local
state lives in the self-ignoring `.memex/local/`. Standard library only; Python 3.7+ (the
launcher refuses older interpreters loudly).

Subcommands (one per event):
  session-start   pull, activate git hooks, migrate machine-local files, record the baseline,
                  inject the checklist
  prompt-submit   report the current time (UTC, machine, any active context's own zone);
                  re-pull when the last pull is stale (resumed after a pause)
  pre-tool        gate node reads until this session has written its routing record
  stop            block the end of a turn on a missed protocol step or an unexplained code
  pre-commit      append-only memory, routing-record schema, frontmatter, index, secrets

Fail-open: an unexpected error never blocks a session; it prints a warning and exits 0.
Deliberate blocks: PreToolUse deny JSON, Stop exit 2, pre-commit exit 1.
"""
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

DEFAULTS = {
    "routing_record": ".memex/routing-log.jsonl",
    "register_dir": "conversation-register/assets/",
    # Top-level entries that are not domain nodes: reading them never requires routing first.
    "non_node_dirs": ["conversation-register", "repo-skills", "raw-docs", "private-docs"],
    "index_check": None,
    # Spoke-specific code shapes, checked only when the reply mentions `only_if`.
    "extra_codes": [],
    "pull_stale_minutes": 30,
    # Default RCLONE_REMOTE written into a clone's .memex/local/raw-docs.env when it has none.
    "raw_docs_remote": None,
    # Glob of context CLAUDE.md files that carry a date window and a time_zone in frontmatter;
    # each prompt then also reports the local time of every context active today.
    "active_context_glob": None,
    # Frontmatter field holding that window, written as {start: YYYY-MM-DD, end: YYYY-MM-DD}.
    "active_dates_field": "active_dates",
}
ROUTING_FIELDS = {
    "session_id": str, "timestamp": str, "topic_text": str, "matched_nodes": list,
    "chosen_nodes": list, "expansion": list, "correct": (bool, type(None)),
    "corrected_to": list, "notes": str,
}
DECISION_CODE_RE = re.compile(r"\bD\d{1,2}\b")
LOCAL_DIR = ".memex/local"
MAX_STOP_BLOCKS_PER_PROMPT = 3
NODE_TYPES = {"method", "artifact", "context"}


def git(args, cwd, check=True, timeout=20):
    r = subprocess.run(["git"] + args, cwd=str(cwd), capture_output=True, text=True,
                       timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def repo_root(cwd=None):
    base = cwd or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    out = git(["rev-parse", "--show-toplevel"], cwd=base, check=False)
    return pathlib.Path(out.strip() or base)


def config(root):
    cfg = dict(DEFAULTS)
    p = root / ".memex" / "hooks.json"
    if p.exists():
        cfg.update(json.loads(p.read_text()))
    return cfg


def local_dir(root):
    d = root / LOCAL_DIR
    d.mkdir(parents=True, exist_ok=True)
    ignore = d / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n")
    return d


def state_dir(root):
    d = local_dir(root) / "state"
    d.mkdir(exist_ok=True)
    return d


def load_state(root, session_id):
    p = state_dir(root) / ("%s.json" % session_id)
    if p.exists():
        try:
            return json.loads(p.read_text())
        except ValueError:
            pass
    return None


def save_state(root, session_id, st):
    (state_dir(root) / ("%s.json" % session_id)).write_text(json.dumps(st))


def routing_lines(root, cfg):
    p = root / cfg["routing_record"]
    return p.read_text().splitlines() if p.exists() else []


def dirty_paths(root):
    out = git(["status", "--porcelain", "--untracked-files=all"], cwd=root, check=False)
    return sorted({line[3:].split(" -> ")[-1] for line in out.splitlines() if line.strip()})


def baseline(root, cfg, session_id):
    """The session's starting point; created lazily if SessionStart did not run."""
    st = load_state(root, session_id)
    if st is None:
        st = {"routing_count": len(routing_lines(root, cfg)),
              "head": git(["rev-parse", "HEAD"], cwd=root, check=False).strip(),
              "dirty": dirty_paths(root), "started": time.time(), "blocks": {}}
        save_state(root, session_id, st)
    return st


def validate_routing_line(line):
    try:
        obj = json.loads(line)
    except ValueError as e:
        return "not valid JSON (%s)" % e
    if not isinstance(obj, dict):
        return "not a JSON object"
    keys = set(obj)
    missing, extra = set(ROUTING_FIELDS) - keys, keys - set(ROUTING_FIELDS)
    if missing or extra:
        return "fields must be exactly %s (missing %s, extra %s)" % (
            ", ".join(ROUTING_FIELDS), sorted(missing) or "none", sorted(extra) or "none")
    for k, t in ROUTING_FIELDS.items():
        if not isinstance(obj[k], t):
            return "field %r has the wrong type" % k
    return None


def read_stdin():
    raw = sys.stdin.read()
    return json.loads(raw) if raw.strip() else {}


def pull(root):
    # fetch + ff-only merge rather than `git pull`: a pull.rebase config refuses a dirty tree.
    r = subprocess.run(["git", "fetch", "-q"], cwd=str(root), capture_output=True, text=True,
                       timeout=20)
    if r.returncode == 0:
        r = subprocess.run(["git", "merge", "--ff-only", "-q", "@{u}"], cwd=str(root),
                           capture_output=True, text=True, timeout=10)
    (state_dir(root) / "last-pull").write_text(str(time.time()))
    if r.returncode == 0:
        return "git pull: up to date with origin."
    return ("git pull (fetch + fast-forward) FAILED — resolve before any work (local and remote "
            "have diverged, or the tree blocks the merge): %s"
            % (r.stderr.strip() or r.stdout.strip()))


def migrate_local_files(root, cfg):
    """Move legacy machine-level files into this clone's .memex/local/, then fall back to the
    committed default remote. Idempotent."""
    notes = []
    helper = root / ".memex" / "bin" / "sync-raw-docs"
    if helper.exists():
        r = subprocess.run(["bash", str(helper), "migrate-local"], cwd=str(root),
                           capture_output=True, text=True, timeout=20)
        notes += [l for l in (r.stderr + r.stdout).splitlines() if l.strip()]
        env = local_dir(root) / "raw-docs.env"
        if not env.exists() and cfg["raw_docs_remote"]:
            env.write_text("# Per-clone raw-docs config (gitignored). Default from .memex/hooks.json.\n"
                           "RCLONE_REMOTE=%s\n" % cfg["raw_docs_remote"])
            notes.append("sync-raw-docs: created .memex/local/raw-docs.env with the committed "
                         "default remote %s" % cfg["raw_docs_remote"])
    return notes


def raw_docs_remote(root):
    env = root / LOCAL_DIR / "raw-docs.env"
    if not env.exists():
        return None
    m = re.search(r"^RCLONE_REMOTE=[\"']?([^\"'\s]+)", env.read_text(), re.M)
    return m.group(1) if m else None


def find_rclone():
    home = pathlib.Path.home()
    for c in [shutil.which("rclone"), "/opt/homebrew/bin/rclone", "/usr/local/bin/rclone",
              "/usr/bin/rclone", str(home / ".local/bin/rclone"),
              "/home/linuxbrew/.linuxbrew/bin/rclone", str(home / ".nix-profile/bin/rclone"),
              "/run/current-system/sw/bin/rclone", "/snap/bin/rclone"]:
        if c and os.access(c, os.X_OK):
            return c
    return None


INSTALLERS = [  # (probe, command template); first present wins, Homebrew first on macOS
    ("brew", "brew install %s"), ("apt-get", "sudo apt-get install -y %s"),
    ("dnf", "sudo dnf install -y %s"), ("pacman", "sudo pacman -S --needed %s"),
    ("zypper", "sudo zypper install -y %s"), ("apk", "sudo apk add %s"),
    ("nix-env", "nix-env -iA nixpkgs.%s"),
]


def install_hint(package):
    for probe, template in INSTALLERS:
        if shutil.which(probe):
            return template % package
    return "install %s with the system package manager" % package


def setup_problems(root, cfg):
    """Everything this machine/clone lacks for full enforcement, each with its fix."""
    out = []
    hp = git(["config", "--get", "core.hooksPath"], cwd=root, check=False).strip()
    if hp != ".memex/git-hooks":
        out.append("git commit checks are off in this clone. Fix: git config core.hooksPath "
                   ".memex/git-hooks")
    if (root / ".memex" / "hooks" / "guards").is_dir() and not shutil.which("jq"):
        out.append("jq not found, so the fan-out and git-safety guards are skipped. Fix: %s"
                   % install_hint("jq"))
    if (root / ".memex" / "bin" / "sync-raw-docs").exists():
        rclone = find_rclone()
        remote = raw_docs_remote(root)
        if not rclone:
            out.append("rclone not found, so raw-docs cannot sync. Fix: %s, then configure its "
                       "remote (credentials stay in rclone's own config)" % install_hint("rclone"))
        else:
            h = subprocess.run([rclone, "bisync", "--help"], capture_output=True, text=True,
                               timeout=10)
            if "--resilient" not in h.stdout:
                out.append("rclone at %s is too old for raw-docs sync (bisync lacks --resilient; "
                           "distro packages lag). Fix: install the current release from "
                           "https://rclone.org/install/" % rclone)
        if not remote:
            out.append("no .memex/local/raw-docs.env. Fix: create it with RCLONE_REMOTE=<remote>: "
                       "(or set raw_docs_remote in .memex/hooks.json)")
        elif rclone and not remote.startswith("/"):
            r = subprocess.run([rclone, "listremotes"], capture_output=True, text=True,
                               timeout=10)
            name = remote.split(":", 1)[0] + ":"
            if r.returncode == 0 and name not in r.stdout.split():
                out.append("rclone has no remote %s on this machine. Fix: rclone config (set up "
                           "%s with its credentials and encryption keys)" % (name, name))
    if cfg["index_check"]:
        try:
            r = subprocess.run(cfg["index_check"], cwd=str(root), capture_output=True,
                               text=True, timeout=15)
            if "No module named" in r.stderr:
                out.append("node index check cannot run: %s"
                           % r.stderr.strip().splitlines()[-1])
        except (OSError, subprocess.TimeoutExpired) as e:
            out.append("node index check cannot run: %s" % e)
    return out


def active_register_logs(root, cfg, limit=8):
    d = root / cfg["register_dir"]
    rows = []
    for p in d.glob("*.md") if d.exists() else []:
        head = p.read_text(errors="replace")[:600]
        if re.search(r"^status:\s*active", head, re.M):
            m = re.search(r"^topic:\s*(.+)$", head, re.M)
            rows.append((p.name, (m.group(1).strip() if m else "")[:110]))
    rows.sort(reverse=True)
    return rows[:limit]


def cmd_session_start(inp):
    root = repo_root(inp.get("cwd"))
    cfg = config(root)
    sid = inp.get("session_id", "unknown")
    lines = [pull(root)]
    hp = git(["config", "--get", "core.hooksPath"], cwd=root, check=False).strip()
    if hp in ("", ".memex/git-hooks"):
        git(["config", "core.hooksPath", ".memex/git-hooks"], cwd=root, check=False)
    else:
        lines.append("WARNING: core.hooksPath is %r, so the memex pre-commit checks are NOT "
                     "active in this clone." % hp)
    lines += migrate_local_files(root, cfg)
    problems = setup_problems(root, cfg)
    if problems:
        lines.append("MEMEX SETUP PROBLEMS on this machine (tell the user; each has its fix):")
        lines += ["- " + p for p in problems]
    if (root / ".raw-docs").exists():
        lines.append("Legacy .raw-docs/ present: run .memex/bin/migrate-raw-docs-dir before "
                     "touching raw documents.")
    if inp.get("session_start_type", "startup") in ("startup", "clear"):
        stale = state_dir(root) / ("%s.json" % sid)
        if stale.exists():
            stale.unlink()
    baseline(root, cfg, sid)
    lines += [
        "",
        "MEMEX SESSION PROTOCOL (enforced by hooks in .memex/hooks/):",
        "1. Resume or create this session's conversation-register log in %s."
        % cfg["register_dir"],
        "2. Before reading any node, announce the load plan in chat AND append one line to %s "
        "(exactly the 9 schema fields) with .memex/bin/route-log <<'EOF' ... EOF, which stamps "
        "the real time. Node reads are blocked until that line exists."
        % cfg["routing_record"],
        "3. A turn cannot end with uncommitted or unpushed changes made in this session, without "
        "the routing line and the register log, or with a bare reference code (e.g. a decision "
        "number) that has no name next to it.",
    ]
    logs = active_register_logs(root, cfg)
    if logs:
        lines.append("")
        lines.append("Active conversation-register logs (newest first):")
        lines += ["- %s — %s" % row for row in logs]
    print("\n".join(lines))


def active_contexts(root, cfg, utc):
    """Contexts whose inclusive date window covers today in the context's own time_zone."""
    if not cfg.get("active_context_glob"):
        return []
    try:
        from zoneinfo import ZoneInfo
    except ImportError:
        ZoneInfo = None
    out = []
    field = re.escape(cfg.get("active_dates_field") or "active_dates")
    for p in sorted(root.glob(cfg["active_context_glob"])):
        text = p.read_text(errors="ignore")
        d = re.search(r"^" + field + r":\s*\{\s*start:\s*(\d{4}-\d\d-\d\d)\s*,\s*end:\s*(\d{4}-\d\d-\d\d)",
                      text, re.M)
        if not d:
            continue
        z = re.search(r"^time_zone:\s*([A-Za-z_]+/[A-Za-z_/+-]+)", text, re.M)
        local = None
        if z and ZoneInfo:
            try:
                local = utc.astimezone(ZoneInfo(z.group(1)))
            except Exception:
                local = None
        day = (local or utc).date().isoformat()
        if d.group(1) <= day <= d.group(2):
            out.append((p.parent.name, z.group(1) if z else None, local))
    return out


def now_line(root, cfg):
    utc = datetime.datetime.now(datetime.timezone.utc)
    machine = utc.astimezone()
    parts = ["Now: %s UTC" % utc.strftime("%a %Y-%m-%d %H:%M"),
             "%s %s on this machine" % (machine.strftime("%a %Y-%m-%d %H:%M"), machine.tzname())]
    for name, zone, local in active_contexts(root, cfg, utc):
        if local:
            parts.append("%s %s (%s) in active context %s"
                         % (local.strftime("%a %Y-%m-%d %H:%M"), local.tzname(), zone, name))
        else:
            parts.append("active context %s has no usable time_zone in its frontmatter" % name)
    return (" | ".join(parts) + ". Take today, the weekday and any timestamp from this line, not "
            "from the session's date; while a context is active read the user's times as its "
            "local time unless stated, and label every time you write with its zone.")


def cmd_prompt_submit(inp):
    root = repo_root(inp.get("cwd"))
    cfg = config(root)
    baseline(root, cfg, inp.get("session_id", "unknown"))
    print(now_line(root, cfg))
    f = state_dir(root) / "last-pull"
    last = float(f.read_text()) if f.exists() else 0
    if time.time() - last > cfg["pull_stale_minutes"] * 60:
        print(pull(root) + " (re-pulled: the previous pull was over %d minutes old)"
              % cfg["pull_stale_minutes"])


def gated_path(root, cfg, path):
    if not path:
        return False
    p = pathlib.Path(path)
    try:
        rel = (p if p.is_absolute() else (root / p)).resolve().relative_to(root.resolve())
    except ValueError:
        return False
    parts = rel.parts
    return not (len(parts) < 2 or parts[0].startswith(".") or parts[0] in cfg["non_node_dirs"])


ROUTE_LOG_RE = re.compile(
    r"\s*(?:[\w./-]*/)?\.memex/bin/route-log[ \t]*<<-?[ \t]*(['\"]?)(\w+)\1[ \t]*\n(.*)\n[ \t]*\2[ \t]*\n?\s*\Z",
    re.S)


def is_route_log_call(cmd):
    """The routing helper fed one heredoc and nothing else. Its JSON names node paths by design,
    so the text match below would refuse the very command that unlocks the gate."""
    m = ROUTE_LOG_RE.match(cmd)
    if not m:
        return False
    term = m.group(2)
    return not any(l.strip() == term for l in m.group(3).splitlines())


def bash_touches_nodes(root, cfg, cmd):
    if re.match(r"\s*git\s", cmd) or is_route_log_call(cmd):
        return False
    tops = [d.name for d in root.iterdir()
            if d.is_dir() and not d.name.startswith(".") and d.name not in cfg["non_node_dirs"]
            and ((d / "CLAUDE.md").exists() or any(d.glob("*/CLAUDE.md")))]
    return any(re.search(r"(^|[\s'\"/=])%s/" % re.escape(t), cmd) for t in tops)


def cmd_pre_tool(inp):
    root = repo_root(inp.get("cwd"))
    cfg = config(root)
    tool, ti = inp.get("tool_name", ""), inp.get("tool_input", {}) or {}
    if tool in ("Read", "Edit", "Write", "NotebookEdit"):
        hit = gated_path(root, cfg, ti.get("file_path") or ti.get("notebook_path"))
    elif tool == "Grep":
        hit = gated_path(root, cfg, ti.get("path"))
    elif tool == "Bash":
        hit = bash_touches_nodes(root, cfg, ti.get("command", ""))
    else:
        hit = False
    if not hit:
        return
    st = baseline(root, cfg, inp.get("session_id", "unknown"))
    new = routing_lines(root, cfg)[st["routing_count"]:]
    reason = None
    if not new:
        reason = ("Routing first: announce the load plan in chat (each node, its type, why), then "
                  "append one line to %s with exactly these fields: %s. Node files unlock once "
                  "that line exists. Append it with .memex/bin/route-log fed a heredoc of the "
                  "JSON (it stamps the real UTC time and validates), or with the Write/Edit tool. "
                  "Any other Bash command whose text names a node path, an echo of the line "
                  "included, is refused." % (cfg["routing_record"], ", ".join(ROUTING_FIELDS)))
    else:
        err = validate_routing_line(new[-1])
        if err:
            reason = "The routing line this session appended is invalid: %s. Fix it." % err
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": reason}}))


def unexplained_codes(text, cfg):
    """Reference codes with no name beside them. Decision codes always; spoke-specific shapes
    only when the reply is about their subject (so a camera bank C1 or a chip M2 passes)."""
    text = re.sub(r"```.*?```", "", text or "", flags=re.S)
    pats = [DECISION_CODE_RE]
    for extra in cfg["extra_codes"]:
        if re.search(extra.get("only_if", ""), text, re.I):
            pats.append(re.compile(extra["pattern"]))
    bad = []
    for pat in pats:
        for m in pat.finditer(text):
            named_after = re.match(r"\s*[—–:(]|\s+-\s", text[m.end():m.end() + 4])
            named_in_parens = text[max(0, m.start() - 1):m.start()] == "(" and \
                re.search(r"\w", text[max(0, m.start() - 40):m.start() - 1])
            if not (named_after or named_in_parens):
                bad.append(m.group(0))
    return sorted(set(bad))


def cmd_stop(inp):
    root = repo_root(inp.get("cwd"))
    cfg = config(root)
    sid = inp.get("session_id", "unknown")
    # A baseline created here would be "now", and nothing can have happened since it; without a
    # recorded start the session-scoped checks are unknowable, so only the git checks run.
    known_start = load_state(root, sid) is not None
    st = baseline(root, cfg, sid)
    key = inp.get("prompt_id") or hashlib.sha1(
        (inp.get("last_assistant_message") or "").encode()).hexdigest()[:12]
    blocks = st.setdefault("blocks", {})
    n = blocks.get(key, 0)
    if n >= MAX_STOP_BLOCKS_PER_PROMPT:
        return  # loop guard: never trap a turn

    problems = []
    if inp.get("permission_mode") != "plan":
        if known_start and len(routing_lines(root, cfg)) <= st["routing_count"]:
            problems.append("No routing line for this session: append one to %s."
                            % cfg["routing_record"])
        committed = git(["diff", "--name-only", "%s..HEAD" % st["head"]], cwd=root,
                        check=False).split() if st.get("head") else []
        dirty = dirty_paths(root)
        if known_start and not any(p.startswith(cfg["register_dir"]) for p in committed + dirty):
            problems.append("No conversation-register log touched this session: resume or "
                            "create one in %s and record facts/decisions." % cfg["register_dir"])
        new_dirty = [p for p in dirty if p not in set(st.get("dirty", []))]
        if new_dirty:
            problems.append("Uncommitted changes since this session started (verify they are this "
                            "session's before committing; another session may share the tree): "
                            + ", ".join(new_dirty[:10]))
        ahead = git(["rev-list", "--count", "@{u}..HEAD"], cwd=root, check=False).strip()
        if ahead.isdigit() and int(ahead) > 0:
            problems.append("%s commit(s) not pushed: run git push." % ahead)
    if not blocks.get(key + ":codes"):
        codes = unexplained_codes(inp.get("last_assistant_message", ""), cfg)
        if codes:
            blocks[key + ":codes"] = 1
            problems.append("The reply cites %s with no name next to it. The user cannot resolve "
                            "these; restate each with what it names." % ", ".join(codes))
    if problems:
        blocks[key] = n + 1
        save_state(root, sid, st)
        sys.stderr.write("Memex protocol check before ending the turn:\n- "
                         + "\n- ".join(problems) + "\n")
        sys.exit(2)
    save_state(root, sid, st)


def parse_frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    fm, cur = {}, None
    for line in text[4:end].splitlines():
        line = re.sub(r"\s+#.*$", "", line)
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if m:
            cur, val = m.group(1), m.group(2).strip()
            if val.startswith("[") and val.endswith("]"):
                fm[cur] = [v.strip().strip("'\"") for v in val[1:-1].split(",") if v.strip()]
            else:
                fm[cur] = val.strip("'\"") if val else []
            continue
        m = re.match(r"^\s+-\s+(.*)$", line)
        if m and cur is not None and isinstance(fm.get(cur), list):
            fm[cur].append(m.group(1).strip().strip("'\""))
    return fm


def check_node_file(root, rel, text):
    errs = []
    fm = parse_frontmatter(text)
    if fm is None:
        return ["%s: missing YAML frontmatter" % rel]
    if "parent" not in fm:
        errs.append("%s: no parent:" % rel)
    t = fm.get("type")
    if t:
        if t not in NODE_TYPES:
            errs.append("%s: type %r not one of %s" % (rel, t, sorted(NODE_TYPES)))
        for k in ("summary", "keywords"):
            if not fm.get(k):
                errs.append("%s: typed node without %s:" % (rel, k))
    for k in ("parent", "reads", "writes"):
        vals = fm.get(k) or []
        for v in ([vals] if isinstance(vals, str) else vals):
            target = v.split(" ", 1)[0].rstrip("/")
            if target in ("", ".") or target.startswith("http"):
                continue
            if not ((root / target).exists() or (root / (target + ".md")).exists()):
                errs.append("%s: %s target %r does not exist" % (rel, k, target))
    return errs


def cmd_pre_commit(_inp):
    root = repo_root()
    cfg = config(root)
    record = cfg["routing_record"]
    staged = git(["diff", "--cached", "--name-only", "--diff-filter=ACMR"], cwd=root).split()
    errs, warns = [], []
    for p in staged:
        if p.endswith("/.env") or p == ".env" or \
                p.startswith(("raw-docs/", ".raw-docs/", LOCAL_DIR + "/")):
            errs.append("%s: secrets, raw documents and machine-local files never enter git" % p)
    append_only = [p for p in staged if p == record or (
        re.search(r"(^|/)memory/[^/]+\.md$", p) and not p.endswith("README.md"))]
    for p in append_only:
        diff = git(["diff", "--cached", "-U0", "--", p], cwd=root)
        removed = [l for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")]
        if removed:
            errs.append("%s is append-only but this commit removes or rewrites %d line(s). Append a "
                        "correction instead (bypass only with explicit user approval: "
                        "git commit --no-verify)." % (p, len(removed)))
    if record in staged:
        diff = git(["diff", "--cached", "-U0", "--", record], cwd=root)
        for l in diff.splitlines():
            if l.startswith("+") and not l.startswith("+++"):
                e = validate_routing_line(l[1:])
                if e:
                    errs.append("%s: new line invalid: %s" % (record, e))
    node_files = [p for p in staged if p.endswith("/CLAUDE.md") and not p.startswith(".")
                  and p.split("/", 1)[0] not in cfg["non_node_dirs"]]
    for p in node_files:
        errs += check_node_file(root, p, git(["show", ":%s" % p], cwd=root))
    if cfg["index_check"] and (node_files or "CLAUDE.md" in staged):
        r = subprocess.run(cfg["index_check"], cwd=str(root), capture_output=True, text=True)
        if "No module named" in r.stderr:
            warns.append("node index freshness NOT checked (missing module): %s"
                         % r.stderr.strip().splitlines()[-1])
        elif r.returncode != 0:
            errs.append("root node index is stale: %s"
                        % (r.stdout.strip() or r.stderr.strip())[:300])
    for w in warns:
        sys.stderr.write("memex pre-commit warning: %s\n" % w)
    if errs:
        sys.stderr.write("memex pre-commit blocked:\n- " + "\n- ".join(errs) + "\n")
        sys.exit(1)


COMMANDS = {"session-start": cmd_session_start, "prompt-submit": cmd_prompt_submit,
            "pre-tool": cmd_pre_tool, "stop": cmd_stop, "pre-commit": cmd_pre_commit}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.stderr.write("usage: memex_hooks.py {%s}\n" % "|".join(COMMANDS))
        sys.exit(0)
    try:
        COMMANDS[sys.argv[1]]({} if sys.argv[1] == "pre-commit" else read_stdin())
    except SystemExit:
        raise
    except Exception as e:  # fail open
        sys.stderr.write("memex hook %s failed open: %s\n" % (sys.argv[1], e))
        sys.exit(0)
