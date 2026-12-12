# Contributing to day-mem

Thanks for helping. day-mem has one rule above all others: **stay small and cheap.** Every change should keep the memory loaded per session around 1-1.5K tokens, add no always-on process and need no dependencies beyond Python's standard library.

## Get set up

```sh
git clone https://github.com/romerg54/day-mem
cd day-mem
python3 -m unittest discover tests      # all tests use a fake `claude`, so they make no model calls
```

To try your copy in Claude Code:

```sh
claude plugin marketplace add "$PWD"
claude plugin install day-mem@day-mem
```

## Where things live

| File | What it does |
|---|---|
| `plugin/scripts/daymem.py` | everything: hooks, notes, fill, rollups, claude-mem import, recall, doctor |
| `plugin/hooks/hooks.json` | SessionStart loads memory; Stop, PreCompact and SessionEnd take notes |
| `plugin/skills/recall/SKILL.md` | tells Claude when and how to use `recall` |
| `tests/test_daymem.py` | the test suite |

## Good changes

- Fix a bug, with a test that fails before the fix.
- Make a summary cheaper or better without making the loaded memory bigger.
- Support another platform or shell.

Check the issues labeled **good first issue** for a place to start.

## Pull requests

- Keep each pull request to one change.
- Run the tests.
- Never include real chats, memory files or keys in tests or examples. Make up the names.
