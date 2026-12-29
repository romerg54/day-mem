"""Run: python3 -m unittest discover tests   (uses a fake `claude` on PATH, no model calls)"""
import datetime as dt
import importlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "plugin", "scripts", "daymem.py")
sys.path.insert(0, os.path.dirname(SCRIPT))

# The fake claude says what kind of input it got, so each output line is checkable.
FAKE = """#!/bin/sh
in=$(cat)
echo "$DAYMEM_CHILD" >> "{calls}"
{extra}
if printf '%s' "$in" | grep -q '<day_log>'; then
  echo "Day from $(printf '%s\\n' "$in" | grep -c '^U: ') asks — shipped | done"
elif printf '%s' "$in" | grep -q '<notes>'; then
  echo "Day from $(printf '%s\\n' "$in" | grep -c ' ') notes"
elif printf '%s' "$in" | grep -q '<chat>'; then
  echo "Note on $(printf '%s\\n' "$in" | grep -c '^U: ') asks"
elif printf '%s' "$in" | grep -q '<summaries>'; then
  echo "Imported $(printf '%s\\n' "$in" | grep -c ': ') summaries"
else
  echo "Rolled $(printf '%s\\n' "$in" | grep -c ': ') lines"
fi
"""


def utc(day, hour=15):
    local = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hour)).astimezone()
    return local.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def read(p):
    if not os.path.exists(p):
        return ""
    with open(p) as f:
        return f.read()


def user(day, text, hour=15):
    return {"type": "user", "timestamp": utc(day, hour), "message": {"content": text}}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = os.path.join(self.tmp, "store")
        self.projects = os.path.join(self.tmp, "projects")
        self.proj = os.path.join(self.projects, "-Users-me-Work")
        os.makedirs(self.proj)
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        self.calls = os.path.join(self.tmp, "calls")
        self.db = os.path.join(self.tmp, "none.db")
        self.fake()
        self.env = dict(os.environ, DAYMEM_STORE=self.store, DAYMEM_PROJECTS=self.projects,
                        DAYMEM_CLAUDE_MEM_DB=self.db, PATH=self.bin + ":" + os.environ["PATH"])
        self.env.pop("DAYMEM_CHILD", None)
        self.today = dt.date.today()
        self.d1 = (self.today - dt.timedelta(days=3)).isoformat()
        self.d2 = (self.today - dt.timedelta(days=1)).isoformat()
        self.memfile = os.path.join(self.store, "-Users-me-Work.md")

    def fake(self, extra=""):
        p = os.path.join(self.bin, "claude")
        with open(p, "w") as f:
            f.write(FAKE.format(calls=self.calls, extra=extra))
        os.chmod(p, 0o755)

    def transcript(self, name, rows, mode="w"):
        p = os.path.join(self.proj, name)
        with open(p, mode) as f:
            for r in rows:
                f.write(json.dumps(r, separators=(",", ":")) + "\n")
        return p

    def run_cmd(self, *args, stdin="", env=None):
        return subprocess.run([sys.executable, SCRIPT, *args], input=stdin, capture_output=True, text=True,
                              env=env or self.env, timeout=60)

    def ncalls(self):
        return len(read(self.calls).splitlines())

    def module(self):
        self.saved_path = self.__dict__.get("saved_path", os.environ["PATH"])
        for k in ("DAYMEM_STORE", "DAYMEM_PROJECTS", "DAYMEM_CLAUDE_MEM_DB", "PATH"):
            os.environ[k] = self.env[k]  # in-process calls must hit the fake claude too
        import daymem
        return importlib.reload(daymem)

    def tearDown(self):
        for k in ("DAYMEM_STORE", "DAYMEM_PROJECTS", "DAYMEM_CLAUDE_MEM_DB"):
            os.environ.pop(k, None)
        if hasattr(self, "saved_path"):
            os.environ["PATH"] = self.saved_path


class Export(Base):
    def setUp(self):
        super().setUp()
        self.dm = self.module()
        self.path = self.dm.mem_path(self.dm.mangle(os.getcwd()))
        self.out = os.path.join(self.tmp, "journal")

    def test_calendar_links_include_archive_and_prefer_current_entries(self):
        self.dm.save(self.path, {"2025-01": "January", "2024-12-30": "Edited café"}, {"cursor": "internal"})
        self.dm.archive(self.path, [("2024-12-30", "Older"), ("2025-W01", "Week one")])
        proc = self.run_cmd("export", self.out)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(sorted(os.listdir(self.out)), ["2024-12-30.md", "2025-01.md", "2025-W01.md"])
        day = read(os.path.join(self.out, "2024-12-30.md"))
        self.assertIn("Edited café", day)
        self.assertNotIn("Older", day)
        self.assertNotIn("internal", day)
        self.assertIn("[2025-W01](2025-W01.md)", day)
        week = read(os.path.join(self.out, "2025-W01.md"))
        self.assertIn("Week one", week)
        self.assertIn("[2025-01](2025-01.md)", week)
        self.assertIn("January", read(os.path.join(self.out, "2025-01.md")))
        self.assertEqual(self.ncalls(), 0)

    def test_pending_rollups_link_to_indexes_and_preserve_edited_notes(self):
        self.dm.save(self.path, {"2026-04-02": "Draft"}, {})
        self.assertEqual(self.run_cmd("export", self.out).returncode, 0)
        week = os.path.join(self.out, "2026-W14.md")
        self.assertIn("[2026-04-02](2026-04-02.md)", read(week))
        self.assertIn("[2026-W14](2026-W14.md)", read(os.path.join(self.out, "2026-04.md")))
        with open(week, "w", encoding="utf-8") as f:
            f.write("My edits")
        self.assertNotEqual(self.run_cmd("export", self.out).returncode, 0)
        self.assertEqual(read(week), "My edits")


class Fill(Base):
    def test_one_line_per_finished_day_and_checked_marker(self):
        self.transcript("a.jsonl", [
            user(self.d1, "book Dana"),
            {"type": "assistant", "timestamp": utc(self.d1), "message": {"content": [{"type": "text", "text": "Booked"}]}},
            user(self.d1, "send it", 16),
            user(self.d2, "fix the login"),
            user(self.today.isoformat(), "today is not finished"),
            {"type": "user", "timestamp": utc(self.d2), "message": {"content": [{"type": "tool_result", "content": "x"}]}},
            {"type": "user", "timestamp": utc(self.d2), "isSidechain": True, "message": {"content": "subagent"}},
            {"type": "attachment", "timestamp": utc(self.d2)},
        ])
        r = self.run_cmd("fill", self.proj)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read(self.memfile).splitlines(), [
            f"# checked-through: {self.d2}",
            "# seeded: nothing to import",
            f"{self.d1} | Day from 2 asks, shipped / done",
            f"{self.d2} | Day from 1 asks, shipped / done"])
        self.assertEqual(set(read(self.calls).split()), {"1"})  # our own claude -p is marked as a child

    def test_second_fill_and_empty_days_cost_nothing(self):
        self.transcript("a.jsonl", [user(self.d1, "hi")])
        self.run_cmd("fill", self.proj)
        self.run_cmd("fill", self.proj)
        self.assertEqual(self.ncalls(), 1)
        m = self.module()
        entries, meta = m.load(self.memfile)
        self.assertEqual(meta["checked-through"], self.d2)       # the empty day after d1 is checked too
        self.assertEqual(m.missing_days(entries, meta), [])      # so no session start spawns a rescan

    def test_model_failure_keeps_day_for_retry_and_warns(self):
        self.fake(extra="echo boom >&2; exit 1")
        self.transcript("a.jsonl", [user(self.d2, "hi")])
        self.run_cmd("fill", self.proj)
        self.assertNotIn(self.d2 + " |", read(self.memfile))
        self.assertFalse(os.path.exists(self.memfile + ".lock"))
        with open(self.memfile, "w") as f:
            f.write(f"{self.d1} | something\n")
        hook = json.dumps({"transcript_path": os.path.join(self.proj, "s.jsonl")})
        ctx = json.loads(self.run_cmd("session-start", stdin=hook).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("summaries are failing", ctx)

    def test_old_claude_without_new_flags_still_works(self):
        self.fake(extra='case "$*" in *--system-prompt*) echo "error: unknown option --system-prompt" >&2; exit 1;; esac')
        self.transcript("a.jsonl", [user(self.d2, "hi")])
        self.run_cmd("fill", self.proj)
        self.assertIn(f"{self.d2} | Day from 1 asks", read(self.memfile))


class Notes(Base):
    """During the day: notes. Next day: the notes fold into the day line."""

    def chat(self, n, day):
        rows = []
        for i in range(n):
            rows.append(user(day, f"step {i}: " + "detail " * 60))
            rows.append({"type": "assistant", "timestamp": utc(day),
                         "message": {"content": [{"type": "text", "text": f"done {i}"}]}})
        return rows

    def test_checkpoint_notes_then_day_line_from_notes(self):
        tp = self.transcript("s1.jsonl", self.chat(6, self.d2))
        hook = {"transcript_path": tp, "session_id": "s1", "hook_event_name": "PreCompact"}
        m = self.module()
        self.assertEqual(m.note(tp, "s1"), 1)
        notes = m.load_notes(self.memfile)
        self.assertEqual([(n[0], n[2]) for n in notes], [(self.d2, "Note on 6 asks")])
        self.assertEqual(m.note(tp, "s1"), 0)                    # nothing new, no call
        self.transcript("s1.jsonl", self.chat(4, self.d2), mode="a")
        self.assertEqual(m.note(tp, "s1"), 1)                    # only the new part
        self.assertEqual(sorted(n[2] for n in m.load_notes(self.memfile)), ["Note on 4 asks", "Note on 6 asks"])
        hook_ctx = json.loads(self.run_cmd("session-start", stdin=json.dumps(hook)).stdout)
        self.assertIn("Note on 6 asks", hook_ctx["hookSpecificOutput"]["additionalContext"])
        # session start already kicked off the background fill; give it a moment, then fill again (a no-op)
        for _ in range(50):
            if f"{self.d2} | " in read(self.memfile):
                break
            time.sleep(0.1)
        self.run_cmd("fill", self.proj)
        self.assertEqual(self.ncalls(), 3)                       # 2 notes + 1 cheap call to fold them
        self.assertIn(f"{self.d2} | Day from 2 notes", read(self.memfile))
        self.assertEqual(m.load_notes(self.memfile), [])         # folded notes leave the notes file
        self.assertIn("Note on 6 asks", read(self.memfile[:-3] + ".archive.md"))

    def test_small_chats_wait_and_stop_hook_is_cheap(self):
        tp = self.transcript("s2.jsonl", [user(self.d2, "hi")])
        m = self.module()
        self.assertEqual(m.note(tp, "s2"), 0)                    # too little talk: no call
        self.assertEqual(self.ncalls(), 0)
        hook = json.dumps({"transcript_path": tp, "session_id": "s2", "hook_event_name": "Stop"})
        t = time.time()
        r = self.run_cmd("checkpoint", stdin=hook)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertLess(time.time() - t, 2)
        r = self.run_cmd("checkpoint", stdin="garbage")
        self.assertEqual(r.returncode, 0)


class ImportClaudeMem(Base):
    def make_db(self, cwd):
        self.db = os.path.join(self.tmp, "claude-mem.db")
        self.env["DAYMEM_CLAUDE_MEM_DB"] = self.db
        con = sqlite3.connect(self.db)
        con.execute("create table sdk_sessions (memory_session_id text, project text, cwd text)")
        con.execute("create table session_summaries (memory_session_id text, project text, created_at text, "
                    "request text, completed text)")
        con.execute("insert into sdk_sessions values ('m1', 'Work', ?)", (cwd,))
        for back in (200, 199, 120, 40, 39, 20):
            day = (self.today - dt.timedelta(days=back)).isoformat()
            con.execute("insert into session_summaries values ('m1', 'Work', ?, 'asked thing', 'did thing')",
                        (utc(day),))
        con.execute("insert into session_summaries values ('m2', 'Other', ?, 'x', 'y')", (utc(self.d1),))
        con.commit()
        con.close()

    def test_first_fill_imports_history_as_weeks_and_months_once(self):
        self.make_db("/Users/me/Work")
        self.run_cmd("fill", self.proj)
        m = self.module()
        entries, meta = m.load(self.memfile)
        self.assertIn("seeded", meta)
        kinds = sorted(m.kind(k) for k in entries)
        self.assertIn("month", kinds)                            # 200/199/120 days back: months
        self.assertIn("week", kinds)                             # 40/39/20 days back: weeks
        self.assertTrue(all("Imported" in v for v in entries.values()))
        calls = self.ncalls()
        self.run_cmd("fill", self.proj)
        self.assertEqual(self.ncalls(), calls)                   # never imported twice

    def test_new_folder_session_start_triggers_import(self):
        self.make_db("/Users/me/Work")
        hook = json.dumps({"transcript_path": os.path.join(self.proj, "s.jsonl")})
        self.run_cmd("session-start", stdin=hook)
        for _ in range(50):
            if "seeded" in read(self.memfile):
                break
            time.sleep(0.1)
        self.assertIn("seeded", read(self.memfile))

    def test_finds_each_bots_own_claude_mem_database(self):
        # Two bots, each with its own claude-mem data dir: one via CLAUDE_MEM_DATA_DIR, one inside its folder.
        home = os.path.join(self.tmp, "home")
        bot_cwd = os.path.join(home, "bots", "Work")
        os.makedirs(os.path.join(bot_cwd, ".claude-mem"))
        self.make_db("/Users/me/Work")
        os.replace(self.db, os.path.join(bot_cwd, ".claude-mem", "claude-mem.db"))
        self.transcript("t.jsonl", [dict(user(self.d1, "hi"), cwd=bot_cwd)])
        env = dict(self.env, HOME=home)
        env.pop("DAYMEM_CLAUDE_MEM_DB")
        self.run_cmd("fill", self.proj, env=env)
        m = self.module()
        entries, meta = m.load(self.memfile)
        self.assertTrue(any("Imported" in v for v in entries.values()), read(self.memfile))
        other = os.path.join(self.tmp, "otherdata")
        os.makedirs(other)
        open(os.path.join(other, "claude-mem.db"), "w").close()
        os.environ["CLAUDE_MEM_DATA_DIR"] = other
        os.environ.pop("DAYMEM_CLAUDE_MEM_DB", None)
        try:
            m = self.module_unpinned(home)
            dbs = m.claude_mem_dbs(bot_cwd)
            self.assertEqual(len(dbs), 2)
        finally:
            os.environ.pop("CLAUDE_MEM_DATA_DIR", None)

    def module_unpinned(self, home):
        self.saved_home = os.environ.get("HOME")
        os.environ["HOME"] = home
        os.environ.pop("DAYMEM_CLAUDE_MEM_DB", None)
        import daymem
        m = importlib.reload(daymem)
        os.environ["HOME"] = self.saved_home
        return m

    def test_seeds_from_claude_code_memory_files_without_claude_mem(self):
        mem = os.path.join(self.proj, "memory")
        os.makedirs(mem)
        old = time.time() - 120 * 86400
        for name, desc in (("project_billing", "Invoices go out Fridays"), ("MEMORY", "index, skipped")):
            p = os.path.join(mem, name + ".md")
            with open(p, "w") as f:
                f.write(f"---\nname: {name}\ndescription: {desc}\n---\nbody\n")
            os.utime(p, (old, old))
        m = self.module()
        rows = m.memory_file_rows(self.proj)
        self.assertEqual(len(rows), 1)
        self.assertIn("Invoices go out Fridays", rows[0][1])
        self.run_cmd("fill", self.proj)
        entries, meta = m.load(self.memfile)
        self.assertIn("seeded", meta)
        self.assertEqual([m.kind(k) for k in entries], ["month"])


class Rollup(Base):
    def test_days_fold_into_weeks_and_weeks_into_months(self):
        m = self.module()
        calls = []
        m.ask = lambda system, data, cap=220: calls.append(data) or f"rolled {len(data.splitlines())}"
        today = dt.date(2026, 12, 12)
        entries = {(today - dt.timedelta(days=i)).isoformat(): f"day {i}" for i in range(1, 40)}
        entries.update({"2026-W30": "old week a", "2026-W31": "old week b", "2026-W44": "recent week"})
        os.makedirs(self.store)
        m.rollup(self.memfile, entries, {}, "proj", today=today)
        days = sorted(k for k in entries if m.kind(k) == "day")
        self.assertGreaterEqual(days[0], (today - dt.timedelta(days=14)).isoformat())
        self.assertIn((today - dt.timedelta(days=1)).isoformat(), entries)
        self.assertIn("2026-07", entries)
        self.assertNotIn("2026-W30", entries)
        self.assertIn("2026-W44", entries)
        archived = read(self.memfile[:-3] + ".archive.md")
        self.assertIn("2026-W30 | old week a", archived)
        self.assertIn(f"{(today - dt.timedelta(days=39)).isoformat()} | day 39", archived)
        self.assertEqual(m.load(self.memfile)[0], entries)
        keys = m.ordered(entries)
        self.assertEqual((m.kind(keys[0]), m.kind(keys[-1])), ("month", "day"))
        before = len(calls)
        m.rollup(self.memfile, entries, {}, "proj", today=today)
        self.assertEqual(len(calls), before)


class Hook(Base):
    def test_injects_months_weeks_days_with_recall_hint(self):
        os.makedirs(self.store)
        with open(self.memfile, "w") as f:
            f.write(f"# checked-through: {self.d2}\n{self.d2} | yesterday\n2026-W40 | a week\n2026-09 | a month\n")
        hook = json.dumps({"transcript_path": os.path.join(self.proj, "s.jsonl"), "source": "startup"})
        ctx = json.loads(self.run_cmd("session-start", stdin=hook).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertLess(ctx.index("2026-09 |"), ctx.index("2026-W40 |"))
        self.assertLess(ctx.index("2026-W40 |"), ctx.index(self.d2 + " |"))
        self.assertIn("recall", ctx)
        self.assertNotIn("checked-through", ctx)

    def test_silent_for_child_bad_input_and_empty_memory(self):
        r = self.run_cmd("session-start", stdin="{}", env=dict(self.env, DAYMEM_CHILD="1"))
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        r = self.run_cmd("session-start", stdin="not json")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        hook = json.dumps({"transcript_path": os.path.join(self.proj, "s.jsonl")})
        r = self.run_cmd("session-start", stdin=hook)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


class Pieces(Base):
    def test_squeeze_fits_cap_and_favors_the_person(self):
        m = self.module()
        items = [("U: " if i % 5 == 0 else "A: ") + "x" * 300 for i in range(2000)]
        out = m.squeeze(items, cap=20_000)
        self.assertLessEqual(len(out), 20_000)
        lines = out.splitlines()
        self.assertGreater(sum(l.startswith("U: ") for l in lines), sum(l.startswith("A: ") for l in lines))
        self.assertEqual(m.squeeze(["U: a", "A: b"]), "U: a\nA: b")

    def test_redact(self):
        m = self.module()
        s = m.redact("key sk-ant-api03-abcdefghijklmnopqrstuv and ghp_abcdefghijklmnopqrstuvwxyz12 "
                     "password: hunter2222 token=abc123xyz789 Bearer eyJhbGciOiJIUzI1.eyJzdWIiOiIxMjM0.sig")
        for leak in ("sk-ant", "ghp_", "hunter2222", "abc123xyz789", "eyJhbG"):
            self.assertNotIn(leak, s)
        plain = "Booked Dana for 10 AM on 12/14; paid $5,000"
        self.assertEqual(m.redact(plain), plain)

    def test_tidy_strips_rollup_prefixes(self):
        m = self.module()
        self.assertEqual(m.tidy("Week 2026-W47: payroll moved"), "payroll moved")
        self.assertEqual(m.tidy("W46 (Nov 12-15): leads built"), "leads built")
        self.assertEqual(m.tidy("Recap: sent the reminder; Next: book the appointment"),
                         "sent the reminder; Next: book the appointment")
        self.assertEqual(m.tidy("Trinity June 2026: check-ins sent"), "check-ins sent")
        self.assertEqual(m.tidy("Dana: paid 5K"), "Dana: paid 5K")
        self.assertEqual(m.tidy("Booked 2026-12-14 review"), "Booked 2026-12-14 review")

    def test_recall_finds_words_by_day_and_caps_output(self):
        self.transcript("a.jsonl", [
            user(self.d1, "Dana review at 10 AM"),
            {"type": "assistant", "timestamp": utc(self.d2), "message": {"content": [{"type": "text", "text": "Dana moved to 2 PM"}]}},
            user(self.d2, "unrelated"),
        ])
        r = self.run_cmd("recall", "dana", "--project", self.proj)
        self.assertLess(r.stdout.index("2 PM"), r.stdout.index("10 AM"))  # newest first
        r = self.run_cmd("recall", "dana", "--day", self.d1, "--project", self.proj)
        self.assertNotIn("2 PM", r.stdout)
        r = self.run_cmd("recall", "dana", "--project", self.proj, "--max", "60")
        self.assertIn("more; narrow", r.stdout)
        self.assertEqual(self.run_cmd("recall", "zzz", "--project", self.proj).stdout.strip(), "no matches")


if __name__ == "__main__":
    unittest.main()
