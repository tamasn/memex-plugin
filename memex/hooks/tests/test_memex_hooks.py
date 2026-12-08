#!/usr/bin/env python3
"""Planted-violation tests for memex_hooks.py. Run: python3 .memex/hooks/tests/test_memex_hooks.py

Each test builds a throwaway repo with a bare origin, runs one hook event against it, and
asserts the hook blocks the planted violation and passes the clean case.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HOOK = pathlib.Path(__file__).resolve().parents[1] / "memex_hooks.py"
RUN = pathlib.Path(__file__).resolve().parents[1] / "run"
SYNC_HELPER = pathlib.Path(__file__).resolve().parents[2] / "bin" / "sync-raw-docs"
LOG = ".memex/routing-log.jsonl"
GOOD_LINE = json.dumps({"session_id": "s", "timestamp": "2026-01-01T00:00:00Z",
                        "topic_text": "t", "matched_nodes": [], "chosen_nodes": ["food"],
                        "expansion": [], "correct": None, "corrected_to": [], "notes": ""})


def sh(args, cwd, env=None, inp=None):
    return subprocess.run(args, cwd=str(cwd), capture_output=True, text=True, env=env, input=inp)


def add_sync_helper(case, repo):
    # A spoke that never adopted the raw-document store has no helper to copy.
    if not SYNC_HELPER.exists():
        case.skipTest("no .memex/bin/sync-raw-docs: this spoke has no raw-document store")
    (repo / ".memex/bin").mkdir(parents=True, exist_ok=True)
    shutil.copy(SYNC_HELPER, repo / ".memex/bin/sync-raw-docs")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.origin = self.tmp / "origin.git"
        self.repo = self.tmp / "memex"
        sh(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], self.tmp)
        sh(["git", "clone", "-q", str(self.origin), str(self.repo)], self.tmp)
        for k, v in (("user.email", "t@t"), ("user.name", "t")):
            sh(["git", "config", k, v], self.repo)
        self.write("CLAUDE.md", "root\n")
        self.write("food/CLAUDE.md", "---\nparent: .\n---\n")
        self.write("food/finder/CLAUDE.md",
                   "---\ntype: method\nparent: food\nsummary: s\nkeywords: [a]\n"
                   "reads:\n  - food\n---\nbody\n")
        self.write("food/finder/memory/decisions.md", "one\n")
        self.write("conversation-register/assets/old.md", "---\nstatus: active\ntopic: x\n---\n")
        self.write(LOG, GOOD_LINE + "\n")
        self.write(".gitignore", "/raw-docs/\n")
        self.commit("init")
        sh(["git", "push", "-q", "-u", "origin", "main"], self.repo)
        self.env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.repo), HOME=str(self.tmp / "home"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, rel, text, append=False):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a" if append else "w") as f:
            f.write(text)

    def commit(self, msg):
        sh(["git", "add", "-A"], self.repo)
        return sh(["git", "commit", "-q", "-m", msg], self.repo)

    def hook(self, event, payload):
        payload.setdefault("session_id", "S1")
        payload.setdefault("cwd", str(self.repo))
        return sh([sys.executable, str(HOOK), event], self.repo, self.env, json.dumps(payload))


class TestSessionStart(Base):
    def test_injects_checklist_and_activates_git_hooks(self):
        r = self.hook("session-start", {"session_start_type": "startup"})
        self.assertIn("MEMEX SESSION PROTOCOL", r.stdout)
        self.assertIn("old.md", r.stdout)
        hp = sh(["git", "config", "--get", "core.hooksPath"], self.repo).stdout.strip()
        self.assertEqual(hp, ".memex/git-hooks")

    def test_state_is_per_clone_and_self_ignored(self):
        self.hook("session-start", {})
        self.assertTrue((self.repo / ".memex/local/state/S1.json").exists())
        self.assertEqual(sh(["git", "status", "--porcelain"], self.repo).stdout, "")

    def test_migrates_legacy_raw_docs_config(self):
        add_sync_helper(self, self.repo)
        self.commit("helper")
        home = self.tmp / "home" / ".claude"
        home.mkdir(parents=True)
        (home / "raw-docs.env").write_text("RCLONE_REMOTE=box:\n")
        r = self.hook("session-start", {})
        self.assertIn("moved raw-docs config", r.stdout)
        cfg = (self.repo / ".memex/local/raw-docs.env").read_text()
        self.assertIn("RCLONE_REMOTE=box:", cfg)

    def test_pull_fast_forwards_dirty_tree_under_rebase_config(self):
        other = self.tmp / "other"
        sh(["git", "clone", "-q", str(self.origin), str(other)], self.tmp)
        sh(["git", "-c", "user.email=o@o", "-c", "user.name=o", "commit", "-q",
            "--allow-empty", "-m", "remote"], other)
        sh(["git", "push", "-q"], other)
        sh(["git", "config", "pull.rebase", "true"], self.repo)
        self.write("food/finder/memory/decisions.md", "dirty\n", append=True)
        r = self.hook("session-start", {})
        self.assertIn("up to date", r.stdout)
        log = sh(["git", "log", "--oneline", "-1"], self.repo).stdout
        self.assertIn("remote", log)


def bin_dir(tmp, tools):
    """A PATH holding only the named tools, to simulate a machine that lacks the others."""
    d = tmp / "bin"
    d.mkdir(exist_ok=True)
    for t in tools:
        os.symlink(shutil.which(t), d / t)
    return str(d)


class TestLauncher(Base):
    def test_runs_hooks_through_launcher(self):
        r = sh(["sh", str(RUN), "session-start"], self.repo, self.env,
               json.dumps({"session_id": "L1", "cwd": str(self.repo)}))
        self.assertIn("MEMEX SESSION PROTOCOL", r.stdout)

    def test_missing_python_is_loud_at_session_start(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        runner = tmp / "run"
        # A launcher whose fixed PATH prefix points nowhere, so no python3 is found.
        runner.write_text(re.sub(r'(?m)^PATH=".*"$', 'PATH="%s"' % bin_dir(tmp, ["dirname"]),
                                 RUN.read_text()))
        r = sh(["/bin/sh", str(runner), "session-start"], self.repo, self.env, "{}")
        shutil.rmtree(tmp)
        self.assertEqual(r.returncode, 0)
        self.assertIn("python3 not found", r.stdout)

    def test_guard_dispatch(self):
        guards = self.repo / ".memex/hooks/guards"
        guards.mkdir(parents=True)
        (guards / "echo.sh").write_text("#!/bin/sh\necho guarded\n")
        os.chmod(guards / "echo.sh", 0o755)
        (self.repo / ".memex/hooks/run").write_text(RUN.read_text())
        r = sh(["sh", str(self.repo / ".memex/hooks/run"), "guard", "echo.sh"], self.repo, self.env)
        self.assertEqual(r.stdout.strip(), "guarded")


class TestSetupCheck(Base):
    def add_helper(self):
        add_sync_helper(self, self.repo)

    def session_start_without_jq(self):
        env = dict(self.env, PATH=bin_dir(self.tmp, ["git", "python3", "bash", "dirname",
                                                     "basename", "mkdir", "cp", "rm"]))
        return sh([sys.executable, str(HOOK), "session-start"], self.repo, env,
                  json.dumps({"session_id": "D1", "cwd": str(self.repo)}))

    def test_reports_missing_jq(self):
        (self.repo / ".memex/hooks/guards").mkdir(parents=True)
        r = self.session_start_without_jq()
        self.assertIn("MEMEX SETUP PROBLEMS", r.stdout)
        self.assertIn("jq not found", r.stdout)

    def test_reports_missing_raw_docs_config(self):
        self.add_helper()
        r = self.session_start_without_jq()
        self.assertIn("MEMEX SETUP PROBLEMS", r.stdout)
        self.assertIn("no .memex/local/raw-docs.env", r.stdout)

    def test_quiet_when_nothing_is_missing(self):
        r = self.hook("session-start", {})
        self.assertNotIn("SETUP PROBLEMS", r.stdout)

    def test_default_remote_creates_local_config(self):
        self.add_helper()
        self.write(".memex/hooks.json", json.dumps({"raw_docs_remote": "vault:"}))
        self.commit("cfg")
        r = self.hook("session-start", {})
        self.assertIn("committed default remote vault:", r.stdout)
        self.assertIn("RCLONE_REMOTE=vault:",
                      (self.repo / ".memex/local/raw-docs.env").read_text())

    def test_legacy_config_beats_default_remote(self):
        self.add_helper()
        self.write(".memex/hooks.json", json.dumps({"raw_docs_remote": "vault:"}))
        self.commit("cfg")
        home = self.tmp / "home" / ".claude"
        home.mkdir(parents=True)
        (home / "raw-docs.env").write_text("RCLONE_REMOTE=box:\n")
        self.hook("session-start", {})
        self.assertIn("RCLONE_REMOTE=box:",
                      (self.repo / ".memex/local/raw-docs.env").read_text())


class TestInstallHint(Base):
    def hint(self, path, package):
        code = ("import sys; sys.path.insert(0, %r); import memex_hooks as h; "
                "print(h.install_hint(%r))" % (str(HOOK.parent), package))
        return sh([sys.executable, "-c", code], self.repo, dict(self.env, PATH=path)).stdout.strip()

    def test_picks_the_available_package_manager(self):
        fake = self.tmp / "fakepm"
        fake.mkdir()
        (fake / "apt-get").write_text("#!/bin/sh\n")
        os.chmod(fake / "apt-get", 0o755)
        self.assertEqual(self.hint(str(fake), "jq"), "sudo apt-get install -y jq")

    def test_generic_hint_without_a_package_manager(self):
        empty = self.tmp / "empty"
        empty.mkdir()
        self.assertIn("system package manager", self.hint(str(empty), "jq"))


class TestConfig(Base):
    def test_routing_record_path_from_config(self):
        custom = "notes/routing.jsonl"
        self.write(".memex/hooks.json", json.dumps({"routing_record": custom,
                                                    "non_node_dirs": ["notes"]}))
        self.commit("cfg")
        self.hook("session-start", {})
        node = str(self.repo / "food/CLAUDE.md")
        r = self.hook("pre-tool", {"tool_name": "Read", "tool_input": {"file_path": node}})
        self.assertIn(custom, r.stdout)
        self.write(custom, GOOD_LINE + "\n")
        r = self.hook("pre-tool", {"tool_name": "Read", "tool_input": {"file_path": node}})
        self.assertNotIn("deny", r.stdout)

    def test_extra_codes_only_in_context(self):
        self.write(".memex/hooks.json", json.dumps({"extra_codes": [
            {"pattern": "\\bM[12]\\b", "only_if": "experiment"}]}))
        self.commit("cfg")
        self.hook("session-start", {})
        self.write(LOG, GOOD_LINE + "\n", append=True)
        self.write("conversation-register/assets/new.md", "log\n")
        self.commit("work")
        sh(["git", "push", "-q"], self.repo)
        ok = self.hook("stop", {"prompt_id": "a", "last_assistant_message": "An Apple M2 chip."})
        self.assertEqual(ok.returncode, 0, ok.stderr)
        bad = self.hook("stop", {"prompt_id": "b",
                                 "last_assistant_message": "The experiment finished M2."})
        self.assertEqual(bad.returncode, 2)


class TestReadGate(Base):
    def deny(self, r):
        return '"deny"' in r.stdout

    def test_node_read_blocked_until_routing_line(self):
        self.hook("session-start", {})
        node = str(self.repo / "food/finder/CLAUDE.md")
        self.assertTrue(self.deny(self.hook("pre-tool", {"tool_name": "Read",
                                                         "tool_input": {"file_path": node}})))
        self.assertTrue(self.deny(self.hook("pre-tool", {"tool_name": "Bash",
                                                         "tool_input": {"command": "cat food/finder/CLAUDE.md"}})))
        self.write(LOG, GOOD_LINE + "\n", append=True)
        self.assertFalse(self.deny(self.hook("pre-tool", {"tool_name": "Read",
                                                          "tool_input": {"file_path": node}})))

    def test_invalid_routing_line_does_not_unlock(self):
        self.hook("session-start", {})
        self.write(LOG, '{"session_id": "s"}\n', append=True)
        r = self.hook("pre-tool", {"tool_name": "Read",
                                   "tool_input": {"file_path": str(self.repo / "food/CLAUDE.md")}})
        self.assertIn("invalid", r.stdout)

    def test_route_log_helper_passes_gate_and_stamps_time(self):
        self.hook("session-start", {})
        helper = pathlib.Path(__file__).resolve().parents[2] / "bin" / "route-log"
        (self.repo / ".memex/bin").mkdir(parents=True)
        shutil.copy(helper, self.repo / ".memex/bin/route-log")
        shutil.copytree(HOOK.parent, self.repo / ".memex/hooks", dirs_exist_ok=True)
        line = json.dumps({"session_id": "s2", "timestamp": "1999-01-01T00:00:00Z",
                           "topic_text": "t", "matched_nodes": ["food/finder"],
                           "chosen_nodes": ["food/finder"], "expansion": [], "notes": ""})
        cmd = ".memex/bin/route-log <<'EOF'\n%s\nEOF" % line
        self.assertFalse(self.deny(self.hook("pre-tool", {"tool_name": "Bash",
                                                          "tool_input": {"command": cmd}})))
        r = sh([sys.executable, ".memex/bin/route-log"], self.repo, self.env, line)
        self.assertEqual(r.returncode, 0, r.stderr)
        last = json.loads((self.repo / LOG).read_text().splitlines()[-1])
        self.assertNotEqual(last["timestamp"], "1999-01-01T00:00:00Z")
        self.assertIsNone(last["correct"])
        self.assertEqual(list(last)[:2], ["session_id", "timestamp"])

    def test_route_log_heredoc_cannot_smuggle_commands(self):
        self.hook("session-start", {})
        for cmd in (".memex/bin/route-log <<'EOF'\n{}\nEOF\ncat food/finder/CLAUDE.md",
                    ".memex/bin/route-log <<'EOF'\n{}\nEOF\ncat food/finder/CLAUDE.md\nEOF",
                    ".memex/bin/route-log <<'EOF' && cat food/finder/CLAUDE.md\n{}\nEOF",
                    "cat food/finder/CLAUDE.md;.memex/bin/route-log <<'EOF'\n{}\nEOF"):
            self.assertTrue(self.deny(self.hook("pre-tool", {"tool_name": "Bash",
                                                             "tool_input": {"command": cmd}})), cmd)

    def test_ungated_paths(self):
        self.hook("session-start", {})
        for f in ("CLAUDE.md", "conversation-register/assets/old.md", LOG):
            r = self.hook("pre-tool", {"tool_name": "Read",
                                       "tool_input": {"file_path": str(self.repo / f)}})
            self.assertFalse(self.deny(r), f)


class TestPromptTime(Base):
    def context(self, name, start, end, zone, field=None):
        cfg = {"routing_record": LOG, "active_context_glob": "events/*/CLAUDE.md"}
        if field:
            cfg["active_dates_field"] = field
        self.write(".memex/hooks.json", json.dumps(cfg))
        self.write("events/%s/CLAUDE.md" % name,
                   "---\nparent: .\n%s: {start: %s, end: %s}\ntime_zone: %s\n---\n"
                   % (field or "active_dates", start, end, zone))

    def window(self):
        import datetime
        today = datetime.datetime.now(datetime.timezone.utc).date()
        return ((today - datetime.timedelta(days=2)).isoformat(),
                (today + datetime.timedelta(days=2)).isoformat())

    def test_reports_utc_and_active_context_local_time(self):
        self.context("now", *self.window(), zone="Asia/Tokyo")
        self.context("past", "2020-01-01", "2020-01-05", "Europe/Budapest")
        out = self.hook("prompt-submit", {}).stdout
        self.assertIn(" UTC", out)
        self.assertIn("(Asia/Tokyo) in active context now", out)
        self.assertNotIn("past", out)

    def test_date_field_name_is_configurable(self):
        self.context("now", *self.window(), zone="Europe/Budapest", field="event_dates")
        out = self.hook("prompt-submit", {}).stdout
        self.assertIn("(Europe/Budapest) in active context now", out)

    def test_no_context_glob_reports_time_only(self):
        out = self.hook("prompt-submit", {}).stdout
        self.assertIn("Now: ", out)
        self.assertNotIn("in active context", out)


class TestStop(Base):
    def compliant(self):
        self.write(LOG, GOOD_LINE + "\n", append=True)
        self.write("conversation-register/assets/new.md", "log\n")
        self.commit("work")
        sh(["git", "push", "-q"], self.repo)

    def test_blocks_missing_protocol_steps(self):
        self.hook("session-start", {})
        r = self.hook("stop", {"prompt_id": "p1", "last_assistant_message": "done"})
        self.assertEqual(r.returncode, 2)
        self.assertIn("routing-log", r.stderr)
        self.assertIn("conversation-register", r.stderr)

    def test_blocks_uncommitted_and_unpushed(self):
        self.hook("session-start", {})
        self.compliant()
        self.write("food/finder/memory/decisions.md", "two\n", append=True)
        r = self.hook("stop", {"prompt_id": "p1", "last_assistant_message": "done"})
        self.assertEqual(r.returncode, 2)
        self.assertIn("Uncommitted", r.stderr)
        self.commit("more")
        r = self.hook("stop", {"prompt_id": "p2", "last_assistant_message": "done"})
        self.assertIn("not pushed", r.stderr)

    def test_preexisting_dirt_is_not_this_sessions(self):
        self.write("food/finder/memory/decisions.md", "someone else's\n", append=True)
        self.hook("session-start", {})
        self.write(LOG, GOOD_LINE + "\n", append=True)
        self.write("conversation-register/assets/new.md", "log\n")
        sh(["git", "add", LOG, "conversation-register/assets/new.md"], self.repo)
        sh(["git", "commit", "-q", "-m", "mine"], self.repo)
        sh(["git", "push", "-q"], self.repo)
        r = self.hook("stop", {"prompt_id": "p1", "last_assistant_message": "done"})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_clean_session_passes(self):
        self.hook("session-start", {})
        self.compliant()
        r = self.hook("stop", {"prompt_id": "p1", "last_assistant_message": "done"})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_bare_code_blocked_once(self):
        self.hook("session-start", {})
        self.compliant()
        msg = "This breaks D30."
        r = self.hook("stop", {"prompt_id": "p1", "last_assistant_message": msg})
        self.assertEqual(r.returncode, 2)
        self.assertIn("D30", r.stderr)
        r = self.hook("stop", {"prompt_id": "p1", "last_assistant_message": msg})
        self.assertEqual(r.returncode, 0)

    def test_named_codes_and_camera_banks_pass(self):
        self.hook("session-start", {})
        self.compliant()
        msg = ("The rule (D30) holds; D16 — the register. Nikon D850 and banks C1–C7. "
               "An Apple M2 chip.")
        r = self.hook("stop", {"prompt_id": "p1", "last_assistant_message": msg})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_lost_baseline_does_not_block_on_session_steps(self):
        r = self.hook("stop", {"session_id": "fresh", "prompt_id": "p1",
                               "last_assistant_message": "done"})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_lost_baseline_still_blocks_unpushed(self):
        self.write("conversation-register/assets/new.md", "log\n")
        self.commit("local only")
        r = self.hook("stop", {"session_id": "fresh", "prompt_id": "p1",
                               "last_assistant_message": "done"})
        self.assertEqual(r.returncode, 2)
        self.assertIn("not pushed", r.stderr)

    def test_prompt_submit_records_baseline(self):
        self.hook("prompt-submit", {"session_id": "S9"})
        self.assertTrue((self.repo / ".memex/local/state/S9.json").exists())
        r = self.hook("stop", {"session_id": "S9", "prompt_id": "p1",
                               "last_assistant_message": "done"})
        self.assertEqual(r.returncode, 2)
        self.assertIn("routing", r.stderr)

    def test_loop_guard(self):
        self.hook("session-start", {})
        codes = [self.hook("stop", {"prompt_id": "p1", "last_assistant_message": "x"}).returncode
                 for _ in range(5)]
        self.assertEqual(codes, [2, 2, 2, 0, 0])


class TestPreCommit(Base):
    def precommit(self):
        sh(["git", "add", "-A"], self.repo)
        return sh([sys.executable, str(HOOK), "pre-commit"], self.repo, self.env)

    def test_memory_append_ok_rewrite_blocked(self):
        self.write("food/finder/memory/decisions.md", "two\n", append=True)
        self.assertEqual(self.precommit().returncode, 0)
        self.write("food/finder/memory/decisions.md", "rewritten\n")
        r = self.precommit()
        self.assertEqual(r.returncode, 1)
        self.assertIn("append-only", r.stderr)

    def test_routing_line_schema(self):
        self.write(LOG, '{"session_id": "s", "extra": 1}\n', append=True)
        r = self.precommit()
        self.assertEqual(r.returncode, 1)
        self.assertIn("new line invalid", r.stderr)

    def test_frontmatter_dangling_edge(self):
        self.write("food/finder/CLAUDE.md", "---\ntype: method\nparent: food\nsummary: s\n"
                   "keywords: [a]\nreads:\n  - food/nowhere\n---\n")
        r = self.precommit()
        self.assertEqual(r.returncode, 1)
        self.assertIn("food/nowhere", r.stderr)

    def test_local_dir_blocked(self):
        self.write(".memex/local/raw-docs.env", "RCLONE_REMOTE=x:\n")
        sh(["git", "add", "-f", ".memex/local/raw-docs.env"], self.repo)
        r = sh([sys.executable, str(HOOK), "pre-commit"], self.repo, self.env)
        self.assertEqual(r.returncode, 1)

    def test_env_file_blocked(self):
        self.write("food/.env", "KEY=1\n")
        sh(["git", "add", "-f", "food/.env"], self.repo)
        r = sh([sys.executable, str(HOOK), "pre-commit"], self.repo, self.env)
        self.assertEqual(r.returncode, 1)



class TestSyncHelperArgs(Base):
    def run_helper(self, *args):
        add_sync_helper(self, self.repo)
        env = {k: v for k, v in self.env.items() if not k.startswith("RCLONE_")}
        return sh(["bash", ".memex/bin/sync-raw-docs"] + list(args), self.repo, env)

    def test_unknown_verb_is_refused_before_any_side_effect(self):
        for args in (["status"], ["sync", "status"], [str(self.tmp / "nowhere")], [""]):
            r = self.run_helper(*args)
            self.assertEqual(r.returncode, 1, args)
            self.assertIn("neither a verb", r.stderr)
            self.assertFalse((self.repo / "status").exists())
            self.assertFalse((self.repo / ".memex/local").exists())

    def test_a_dir_other_than_the_store_is_refused(self):
        # Every local dir syncs to the same remote path, so another tree would merge into the store.
        (self.repo / "docs").mkdir()
        for args in (["docs"], [str(self.repo / "docs")], ["."], [".raw-docs"]):
            r = self.run_helper(*args)
            self.assertEqual(r.returncode, 1, args)
            self.assertIn("neither a verb", r.stderr)
            self.assertFalse((self.repo / "docs/.keep").exists())
            self.assertFalse((self.repo / ".memex/local").exists())

    def test_the_legacy_store_is_refused_beside_the_store(self):
        (self.repo / ".raw-docs").mkdir()
        (self.repo / "raw-docs").mkdir()
        r = self.run_helper(".raw-docs")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("Merge them by hand", r.stderr)
        self.assertFalse((self.repo / ".raw-docs/.keep").exists())
        self.assertFalse((self.repo / ".memex/local").exists())

    def test_the_store_is_still_a_local_dir(self):
        (self.repo / ".raw-docs").mkdir()
        for args in (["raw-docs"], ["sync", ".raw-docs"]):
            r = self.run_helper(*args)
            # Parsing passed: it stops at the missing configuration, not at the argument.
            self.assertEqual(r.returncode, 3, (args, r.stderr))
            self.assertIn("NOT configured", r.stderr)

    def test_migrate_local_still_runs(self):
        r = self.run_helper("migrate-local")
        self.assertEqual(r.returncode, 0, r.stderr)


class TestBytecode(Base):
    def test_route_log_bytecode_never_shows_as_a_change(self):
        ignore = HOOK.parent / ".gitignore"
        if not ignore.exists():
            self.skipTest("no .memex/hooks/.gitignore: this spoke has not adopted 3.5.0")
        helper = HOOK.parents[1] / "bin" / "route-log"
        if not helper.exists():
            self.skipTest("no .memex/bin/route-log in this spoke")
        (self.repo / ".memex/bin").mkdir(parents=True)
        shutil.copy(helper, self.repo / ".memex/bin/route-log")
        hooks = self.repo / ".memex/hooks"
        hooks.mkdir(parents=True)
        for name in ("memex_hooks.py", ".gitignore"):
            shutil.copy(HOOK.parent / name, hooks / name)
        self.commit("hooks")
        env = {k: v for k, v in self.env.items()
               if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
        line = json.dumps({"session_id": "s3", "topic_text": "t", "matched_nodes": [],
                           "chosen_nodes": ["food"], "expansion": [], "notes": ""})
        r = sh([sys.executable, ".memex/bin/route-log"], self.repo, env, line)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((hooks / "__pycache__").is_dir())  # the write this guards against happened
        status = sh(["git", "status", "--porcelain", "--untracked-files=all"], self.repo).stdout
        self.assertEqual(status.split(), ["M", LOG])


class TestSeededRegister(Base):
    SEED = HOOK.parents[1] / "nodes" / "conversation-register"

    def test_seed_sits_at_the_default_register_dir_and_its_log_shape_is_listed(self):
        if not self.SEED.is_dir():
            self.skipTest("no canonical nodes/: running inside a spoke")
        default = json.loads((HOOK.parent / "hooks.json.example").read_text())["register_dir"]
        self.assertEqual(default, "conversation-register/assets/")
        self.assertTrue((self.SEED / "assets/.keep").exists())
        self.assertTrue((self.SEED / "memory/README.md").exists())
        doc = (self.SEED / "CLAUDE.md").read_text()
        self.assertIn(default, doc)
        shape = re.search(r"```yaml\n(---\n.*?---\n)```", doc, re.S).group(1)
        log = shape.replace("<one line naming the thread of work>", "seeded shape") \
                   .replace("active | closed", "active")
        self.write(default + "2026-01-02-seeded.md", log)
        r = self.hook("session-start", {})
        self.assertIn("2026-01-02-seeded.md", r.stdout)
        self.assertIn("seeded shape", r.stdout)

    def test_seed_passes_the_node_check_when_not_exempt(self):
        if not self.SEED.is_dir():
            self.skipTest("no canonical nodes/: running inside a spoke")
        self.write(".memex/hooks.json", json.dumps({"non_node_dirs": ["repo-skills"]}))
        shutil.copytree(self.SEED, self.repo / "conversation-register", dirs_exist_ok=True)
        sh(["git", "add", "-A"], self.repo)
        r = sh([sys.executable, str(HOOK), "pre-commit"], self.repo, self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)
