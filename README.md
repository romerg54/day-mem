# day-mem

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

## Coming from claude-mem?

On first use in a folder, day-mem finds `~/.claude-mem/claude-mem.db` and turns that folder's history into week lines (last 8 weeks) and month lines (older). It reads the database read-only and does this once. On a real database, 3,961 session summaries became 11 lines in about 40 seconds.

To import every folder at once:

```sh
python3 <plugin>/scripts/daymem.py import-claude-mem --all
```

After that, you can uninstall claude-mem. day-mem does not need its database.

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
python3 <plugin>/scripts/daymem.py recall "invoice 002" --day 2026-12-11
python3 <plugin>/scripts/daymem.py fill ~/.claude/projects/<folder>   # summarize missing days now
DAYMEM_LOOKBACK=30 python3 <plugin>/scripts/daymem.py fill <dir>      # start with more history
python3 <plugin>/scripts/daymem.py doctor                        # check that summaries work here
```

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

## Test

```sh
python3 -m unittest discover tests
```

The tests use a fake `claude`, so they make no model calls.

## License

MIT
