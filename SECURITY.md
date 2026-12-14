# Security Policy

## Reporting a vulnerability

Please report security problems privately. Use GitHub's "Report a vulnerability" button on the Security tab of this repository. Please do not open a public issue for a vulnerability.

Include what you found, the steps to reproduce it, and the version of day-mem you used. I will reply as soon as I can.

## What day-mem touches

day-mem runs locally on your computer. It reads your Claude Code chat history and writes plain text files under `~/.claude/day-mem/`. It sends text to Claude only through your own `claude -p` setup, and it masks anything that looks like a password, key or token before summarizing.

## Supported versions

Only the latest release receives fixes.
