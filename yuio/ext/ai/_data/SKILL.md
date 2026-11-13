---
name: yuio
description: >
  Guidance for writing correct code against yuio, a dependency-free Python
  toolkit for CLIs, config loading, type-driven parsing/validation, terminal
  IO (color, progress tasks, prompts, widgets, subprocess, git), and humanized
  output. Use when the request names yuio, when `import yuio` / `yuio.*`
  appears, or when the project depends on yuio, and you are building or
  debugging any of the above.
allowed-tools:
  - Read
  - Bash(python -m yuio.ext.ai resolve)
  - Bash(uv run -m yuio.ext.ai resolve)
  - Bash(uv run --with yuio -m yuio.ext.ai resolve)
---

# Yuio guidance

1. Resolve path to the guidance index: `python -m yuio.ext.ai resolve`.
2. Read the index in full.

If Yuio is not installed, you can get it from PyPI or by clonning
https://github.com/taminomara/yuio (tag `latest`) and reading
`yuio/ext/ai/_data/guidance/index.md`.
