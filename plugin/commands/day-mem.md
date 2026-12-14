---
description: Show or edit this folder's day-mem memory
argument-hint: [edit]
---

- If `$ARGUMENTS` is `edit`: open this folder's memory file in `${EDITOR:-vi}`. The file is `${DAYMEM_STORE:-$HOME/.claude/day-mem}/$(python3 -c "import os,re;print(re.sub(r'[^A-Za-z0-9]','-',os.getcwd()))").md`.
- Otherwise: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/daymem.py" show || python "${CLAUDE_PLUGIN_ROOT}/scripts/daymem.py" show` and show the output.
