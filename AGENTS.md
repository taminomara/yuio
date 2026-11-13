# Yuio for AI

Yuio is a dependency-free Python toolkit for CLIs, config loading, type-driven parsing/validation, terminal IO (color, progress tasks, prompts, widgets, subprocess, git), and humanized output. It aims to simplify development of development tools, CI and DevOps scripts.

## Project Discovery

- Default branch: `main`
- Docs: `docs/source` (humans), `yuio/ext/ai/_data/guidance/index.md` (ai: overview, references, examples)
- Contributing: `CONTRIBUTING.md` (setup, tasks, full-suite requirements)
- Layout:
  - `yuio/` — package source
  - `yuio/ext/` — bundled extensions that require additional dependencies
  - `test/` — pytest suite (`test_*.py` per module); `test/regression_data/` golden files; `test/test_deps/` uv-workspace test-helper packages (`dbg_dep`, `dbg_hooks`)
  - `examples/` — runnable example scripts
  - `scripts/` — dev scripts (`check_file_headers`, `update_dist`)
- Language: Python `>=3.10` (tested 3.10–3.14; tooling/docs groups need 3.14, dev needs 3.13+)
- Package manager: uv (uv workspace; `uv.lock`)
- Runtime deps: `typing-extensions` only, with bundled fallback if not available (minimal footprint)
- Frameworks/tooling: pytest (+ pytest-cov, pytest-regressions, sybil), Sphinx, pyright (strict) / ty / pyrefly, ruff, poethepoet (task runner), tox + tox-uv, prek (pre-commit)
- Commands:
  - Install: `uv sync && uv tool install poethepoet` (poe/tox manage the uv envs)
  - Test: `poe test` (Python 3.14) · `poe test-all` (all versions) · `poe test-extra` (incl. slow)
  - Lint: `poe lint` (prek → ruff check/format + file-header check)
  - Type-check: `tox -e type-pyright` (pyright, strict) · `tox -e type-ty` · `tox -e type-pyrefly`
  - Docs: `poe doc` (build) · `poe doc-watch` (autobuild)
  - Build: `uv build`
  - CI: `poe ci`

## Comment etiquette

1. All implementation details belong in code comments, not docstrings.
2. Try to shrink code comments to a minimum. If something doesn't add value
   or is obvious from code, cut mercilessly. If something is not obvious,
   make a *short* note.
3. Comments must describe current state of code, never history, decisions,
   or what's absent. If a reader would go "why would I need to know this", cut.
4. Apply "well, duh!" heuristic.
5. Don't reference transient IDs from comments: spec items, code review findings, etc.
   The only permitted references are PR/issue IDs.

After you're done implementing a feature, do a self-review pass to clean up comments.
