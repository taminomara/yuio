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
  - `scripts/` — dev scripts (`bench_theme`, `check_file_headers`, `update_dist`)
- Language: Python `>=3.10` (tested 3.10–3.15 and 3.15t; developed on 3.15, pinned in `.python-version`; the dev, doc, lint and ci groups need 3.14+)
- Package manager: uv (uv workspace; `uv.lock`); never `pip install`. `uv add` writes `>=X.Y.Z,<X+1` bounds; dev tools are pinned exactly
- Runtime deps: `typing-extensions` only, with bundled fallback if not available (minimal footprint); optional extras `yaml` and `toml`
- Frameworks/tooling: pytest (+ pytest-cov, pytest-regressions, sybil), Sphinx, pyright (strict) / ty / pyrefly, ruff, poethepoet (task runner), tox + tox-uv, prek (pre-commit)
- Commands:
  - Install: `uv sync`, then `uv run prek install` (poe is in the dev group; `uv tool install poethepoet` also works)
  - Test: `poe test` (Python 3.15) · `poe test-all` (lint, types, every Python, combined coverage) · `poe test-extra` (incl. slow). Extra args go to pytest: `poe test -k test_io -x`
  - Lint: `poe lint` (prek → ruff check/format + file-header check)
  - Type-check: `poe type` → `tox -e type-pyright,type-ty,type-pyrefly,type-runtime`. Checkers target Python 3.10; `examples/` is checked separately at 3.14; `type-runtime` runs ty over `yuio` with only the runtime deps and extras installed
  - Docs: `poe doc` (build) · `poe doc-watch` (autobuild)
  - Build: `uv build`
  - CI: `poe ci`
- Configs:
  - `ruff.toml`: ruff config, the team's python-template policy plus yuio's settings
  - `pytest.toml`: pytest options; pytest ignores `[tool.pytest]` in `pyproject.toml`
  - `.coveragerc.toml`: coverage options; data lives in `.coverage/`
  - `tox.toml`: test, type and lint envs; `poe_tasks.toml`: shortcuts over tox
  - `.pre-commit-config.yaml`: prek hooks

## Conventions

- Public symbols of public modules are listed in `__all__`; `test/test_public_exports.py` enforces this. Modules whose path has a `_`-prefixed part are exempt.
- Don't bypass pre-commit hooks (`--no-verify`, etc.): CI runs the same hooks.
- prek skips untracked files; track new ones with `git add -N` first.
- Format through `poe lint`, not `ruff format .`: the latter also rewrites Python blocks inside Markdown files.
- Plans and specs live in `docs/plans/{feature-name}/`, research in `docs/research/`.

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
