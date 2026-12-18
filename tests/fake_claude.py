"""Small deterministic stand-in for Claude Code's `claude -p` command."""
import os
import sys


mode = os.environ.get("DAYMEM_FAKE_MODE", "")
if mode == "legacy-flags" and "--system-prompt" in sys.argv:
    print("error: unknown option --system-prompt", file=sys.stderr)
    raise SystemExit(1)
if mode == "failure":
    print("boom", file=sys.stderr)
    raise SystemExit(1)

calls = os.environ.get("DAYMEM_FAKE_CALLS")
if calls:
    with open(calls, "a", encoding="utf-8") as f:
        f.write(os.environ.get("DAYMEM_CHILD", "") + "\n")

prompt = sys.stdin.read()
lines = prompt.splitlines()
if "<day_log>" in prompt:
    result = f"Day from {sum(line.startswith('U: ') for line in lines)} asks — shipped | done"
elif "<notes>" in prompt:
    result = f"Day from {sum(' ' in line for line in lines)} notes"
elif "<chat>" in prompt:
    result = f"Note on {sum(line.startswith('U: ') for line in lines)} asks"
elif "<summaries>" in prompt:
    result = f"Imported {sum(': ' in line for line in lines)} summaries"
else:
    result = f"Rolled {sum(': ' in line for line in lines)} lines"
print(result)

