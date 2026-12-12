---
name: recall
description: Use when you need exact details from past work in this folder (who, what number, which file, what was decided) that the day-mem lines only mention in passing. Searches past chats locally with no model call and no big file reads.
---

# Recall

The day-mem lines loaded at session start are an index. When one of them points at something you need the details of, pull the exact words from the past chats instead of guessing or re-reading large files:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/daymem.py" recall "<words>" [--day YYYY-MM-DD] [--max 6000]
```

- Every word must appear in the message. Start with two or three distinctive words (a name, a number, a file).
- `--day` limits the search to one day, which is the cheapest search. Take the date from the memory line.
- Results are newest first, at most about 6,000 characters. Narrow the search rather than raising `--max`.
- It searches the last 90 days unless `--day` is given. `U:` is the person and `A:` is the assistant.
- Credentials in old chats show as `[redacted]`.

To see the whole memory file, including older lines folded into weeks and months:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/daymem.py" show
```

Folded day and week lines are kept in `~/.claude/day-mem/<project>.archive.md`.
