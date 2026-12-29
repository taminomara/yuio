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
  - `scripts/` — dev scripts (`bench_theme`, `check_file_headers`, `make_stubs`, `update_dist`)
- Language: Python `>=3.10` (tested 3.10–3.15 and 3.15t; developed on 3.15, pinned in `.python-version`; the dev, doc, lint and ci groups need 3.14+)
- Package manager: uv (uv workspace; `uv.lock`); never `pip install`. `uv add` writes `>=X.Y.Z,<X+1` bounds; dev tools are pinned exactly
- Runtime deps: `typing-extensions` only, with bundled fallback if not available (minimal footprint); optional extras `yaml` and `toml`
- Frameworks/tooling: pytest (+ pytest-cov, pytest-regressions, sybil), Sphinx, pyright (strict) / ty / pyrefly, ruff, poethepoet (task runner), tox + tox-uv, prek (pre-commit)
- Commands:
  - Install: `uv sync`, then `uv run prek install` (poe is in the dev group; `uv tool install poethepoet` also works)
  - Test: `poe test` (Python 3.15) · `poe test-all` (lint, types, every Python, combined coverage) · `poe test-extra` (incl. slow). Extra args go to pytest: `poe test -k test_io -x`
  - Lint: `poe lint` (prek → ruff check/format + file-header check)
  - Type-check: `poe type` → `tox -e type-pyright,type-ty,type-pyrefly,type-runtime,type-stubs`. Checkers target Python 3.10; `examples/` is checked separately at 3.14; `type-runtime` runs ty over `yuio` with only the runtime deps and extras installed; `type-stubs` builds the wheel and checks its stubs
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
- Names say who may use a symbol. At module level, `_foo` is for yuio. In a class, `_foo` is for subclasses if the class is `@open` (then document it) and for yuio otherwise; `_yuio_internal__foo` is for yuio and only needed in `@open` classes. Don't use `__foo`.
- Every public class has exactly one of `@_t.final` (nobody subclasses it), `@_tx.sealed` (only yuio does) and `@_tx.open` (users may; its bases in yuio must be `@open` too). Exceptions and warnings are `@open`. Enums have none. `@_tx.internal_init` marks a final or sealed class that only yuio creates. Modules that use these need `_t` (`typing` or its replacement), because the generated code uses it.
- In public modules, names without an underscore need types, even in private classes. `_foo` needs them only in an `@open` class, a protocol or a typed dict, unless it overrides something. An attribute needs none if a base class declares it and it has no docstring of its own. Leave out a return type only if the function returns nothing and, unless it's abstract, doesn't end with `raise`.
- Public module variables are `_t.Final[...]`.
- Mark every override with `@_t.override`, directly above `def`; pyright reports missing ones.
- Define what stubs show once and not under conditions other than `TYPE_CHECKING`.
- `test/test_make_stubs.py` enforces these rules; `scripts/make_stubs yuio OUT` lists what breaks them or, if nothing does, private names that public signatures mention.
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
