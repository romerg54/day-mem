# Changelog

## Unreleased
- Day lines and `recall` now also cover Codex rollout logs and Cursor agent transcripts for the folder, not only Claude Code transcripts.

## 1.4.0
- Finds every claude-mem database: `~/.claude-mem`, `$CLAUDE_MEM_DATA_DIR`, `~/.claude-mem-*`, and a project's own `.claude-mem`. Setups where each bot has its own store now import correctly.
- Memory follows `CLAUDE_CONFIG_DIR`, so bots with their own config dir keep their own memory.
- `DAYMEM_CLAUDE_MEM_DB` accepts several paths.

## 1.3.0
- First run in a folder seeds memory automatically from claude-mem and from Claude Code memory files (the claude-memory plugin), once, in the background.
- A missing or unreadable claude-mem database no longer blocks the first run.

## 1.2.0
- Notes during the day: recap notes ("done X; Next: Y") while you work, before compaction and at session end.
- Day lines are built from the day's notes when there are any, which is much cheaper than rereading the chat.
- One-time import of claude-mem history into week and month lines.
- Rollup lines no longer start with labels like "Week 2026-W47:".

## 1.1.0
- Day lines roll up into week lines, and week lines into month lines. The loaded memory stays about the same size for years.
- `recall`: exact words from past chats, searched locally with no model call.
- Passwords, keys and tokens are masked before anything is summarized or saved.
- Days with no work are marked as checked and never rescanned.
- Next session start warns if summaries are failing; new `doctor` command.
- Works with older Claude Code versions, and on Windows.
- Memory is not loaded again on resume.

## 1.0.0
- One line of memory per day, per project folder, loaded at session start.
