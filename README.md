<p align="center">
  <img src="assets/banner.svg" alt="day-mem: a memory brain for Claude Code. Sharp today, packed tighter as it ages." width="100%">
</p>

<p align="center">
  <a href="https://github.com/romerg54/day-mem/actions/workflows/test.yml"><img src="https://github.com/romerg54/day-mem/actions/workflows/test.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-7c5cff" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-3fb950" alt="zero dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

<p align="center">
  <b>Install in 10 seconds:</b><br>
  <code>claude plugin marketplace add romerg54/day-mem && claude plugin install day-mem@day-mem</code>
</p>

---

A memory brain for Claude Code that lives on your own computer and works like a real one. Today's memory is sharp and detailed. As days get further away, it packs them tighter: today's notes become one line for the day, days become a line per week, and weeks become a line per month. Every new session starts already knowing your recent days, the weeks before them and every month before that, in about 1,500 tokens.

When Claude needs the exact details behind a line, it searches your past chats on your own machine instead of guessing or re-reading big files. That search needs no model call.

No server, no database, no background worker, no subscription. One Python file and a few hooks.

```
2026-09 | Launched the billing portal; migrated 40 clients; hired two support staff
2026-W47 | Payroll moved to biweekly; Q4 ad campaign approved; fixed the invoice sync
2026-12-11 | Booked five client reviews for 12/14-12/15; vendor paid $5K of invoice 002; Next: chase the other $5K
notes from chats not yet folded into a day line:
2026-12-12 09:40 | Sent the interview reminder and filed two signed forms; Next: candidate books the fingerprint appointment
```

## How memory gets smaller as it ages

| Age | What is kept | Made from |
|---|---|---|
| Today | A recap note every so often while you work: what got done, then "Next:" with what is still open | The new part of the chat since the last note |
| Last 7 days | One line per day, with "Next:" for anything still open that evening | That day's notes (or the day's chat, if no notes were taken) |
| Last 8 weeks | One line per week | The week's day lines |
| Older | One line per month | The month's week lines |

Nothing is thrown away. Every line that gets folded into a shorter one moves to `<folder>.archive.md`, and the full chats stay where Claude Code keeps them.

## Why it is cheap

<p align="center"><img src="assets/compare.svg" alt="A typical memory plugin makes a model call on most tool calls; day-mem makes a few small Haiku calls per folder per day" width="100%"></p>

| | day-mem | typical memory plugins |
|---|---|---|
| Model calls | a few small Haiku calls a day per folder | one on most tool calls |
| Loaded per session | about 1-1.5K tokens, and it stays that size for years | grows, or needs a search call first |
| Storage | a few KB of plain text | a database, often GBs |
| Runs between sessions | nothing | a worker process all day |
| Exact details | `recall` searches your past chats locally, no model call | stored copies of everything |

## How it works

- **Session start** (new session, `/clear`, or after compaction): loads this folder's memory, which is months, then weeks, then days, then today's notes. It is not loaded again on resume, because the resumed chat already has it.
- **While you work:** after a turn, the hook checks how much the chat has grown, which costs one file size check. Once there is about 25,000 characters of new conversation, and always just before compaction and when the session ends, a one-off background job writes a recap note. Short chats wait; the day line still covers them.
- **Next session after a day ends:** a background job folds yesterday's notes into one line, rolls whole weeks older than 7 days into week lines, and rolls weeks older than 8 weeks into month lines.
- **Every model call** is `claude -p --model haiku` on your own Claude Code plan, with tools, MCP servers, hooks and plugins off. It only summarizes. Anything that looks like a password, key or token is masked first.
- **If summaries start failing** (for example, Claude Code got logged out), the next session start says so in one line and points to `doctor`.

## Coming from claude-mem or claude-memory?

You keep your history. The first time day-mem runs in a folder, it seeds itself once, in the background, from what is already on your machine:

- **claude-mem:** the session summaries in every claude-mem database it can find, read-only: `~/.claude-mem/`, `$CLAUDE_MEM_DATA_DIR`, `~/.claude-mem-*/`, and a `.claude-mem/` folder inside the project. If each of your bots keeps its own claude-mem store, each one gets its own history. To point at a database somewhere else, set `DAYMEM_CLAUDE_MEM_DB` (several paths are allowed, separated by `:`).
- **claude-memory and Claude Code memory files:** the notes in `~/.claude/projects/<folder>/memory/`. `MEMORY.md` itself is skipped, because Claude Code already loads it.

Older history becomes week lines (last 8 weeks) and month lines (before that). On a real claude-mem database, 3,961 session summaries became 11 lines in about 40 seconds.

To seed every folder at once instead of waiting for each one's first session:

```sh
python3 <plugin>/scripts/daymem.py import-claude-mem --all
```

After that, you can uninstall the old plugin. day-mem does not need its database.

## Install

In a terminal:

```sh
claude plugin marketplace add romerg54/day-mem
claude plugin install day-mem@day-mem
```

Or inside Claude Code: `/plugin marketplace add romerg54/day-mem`, then `/plugin install day-mem@day-mem`.

Restart Claude Code. The first session in a folder summarizes the last 7 days (and imports claude-mem, if you had it) in the background. The memory shows up from the next session on.

Needs: Claude Code (logged in) and Python 3 (`python3`, or `python` on Windows). No other dependencies.

Uninstall: `claude plugin uninstall day-mem@day-mem`. Your memory stays in `~/.claude/day-mem/` until you delete it.

## Commands

`<plugin>` is where Claude Code installed it, usually `~/.claude/plugins/cache/day-mem/day-mem/<version>`.

```sh
python3 <plugin>/scripts/daymem.py show                          # this folder's memory
python3 <plugin>/scripts/daymem.py export ./journal              # local Markdown notes
python3 <plugin>/scripts/daymem.py recall "invoice 002" --day 2026-12-11
python3 <plugin>/scripts/daymem.py fill ~/.claude/projects/<folder>   # summarize missing days now
DAYMEM_LOOKBACK=30 python3 <plugin>/scripts/daymem.py fill <dir>      # start with more history
python3 <plugin>/scripts/daymem.py doctor                        # check that summaries work here
```

`export` writes one note per day, ISO week and month from this folder's memory and archive. Open the output folder in Obsidian or any Markdown reader. A day links to its week, and a week to the month containing its Thursday. Periods without a summary are indexes. No chats are read and no model is called. Choose a fresh directory for each export: existing notes are never overwritten.

Memory lives next to your Claude Code config, so a bot that runs with its own `CLAUDE_CONFIG_DIR` keeps its own memory too.

Settings (env vars): `DAYMEM_KEEP_DAYS` (7), `DAYMEM_KEEP_WEEKS` (8), `DAYMEM_NOTE_EVERY` (25000 characters), `DAYMEM_LOOKBACK` (7), `DAYMEM_MODEL` (haiku), `DAYMEM_STORE` (`~/.claude/day-mem`).

## Files

All in `~/.claude/day-mem/`, plain text:

- `<folder>.md`: the memory that gets loaded
- `<folder>.notes.md`: notes for days that have not been folded yet
- `<folder>.archive.md`: everything that was folded into something shorter
- `status.json` and `fill.log`: health and errors

## Privacy

- Read, edit or delete any of these files any time.
- Passwords, API keys, tokens and private keys are masked before anything is summarized, saved or shown by recall.
- The only model call is `claude -p` on your machine, on your plan. No telemetry, no account, no server.

## Roadmap

Ideas we want help with. Each one is an open issue, and several are labeled **good first issue**:

- `/day-mem` slash command to show or edit memory from inside Claude Code
- Windows CI, plus a PowerShell-friendly hook command
- A shared "everything I did today" line across all folders
- Read Codex and Cursor chat logs, not only Claude Code's

## Contributing

Pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md), pick an issue, and run the tests:

```sh
python3 -m unittest discover tests
```

The tests use a fake `claude`, so they make no model calls. One rule above all: keep it small and cheap. No new dependencies, no always-on process, and no growth in what gets loaded each session.

If day-mem saves you tokens, a ⭐ helps other people find it.

## License

MIT. See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.
