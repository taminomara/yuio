# yuio source bugs — documentation & parser subsystem

Bugs and gaps in the **yuio library source** (not the docs or the agent skill), found while auditing yuio's documentation/help subsystem (`app`, `config`, `parse`, `util`, `doc`, `rst`, `md`, `ext/sphinx`). Each item is grounded in a `file:line` citation against the current working tree and, where possible, a reproduction. Line numbers were current at the time of writing — re-verify before editing, as they drift.

**Environment / how to check:** the package is at `yuio/` under the repo root; run code with `uv run python -c "..."`; run tests with `poe test` (Python 3.14) or `tox`. Trust these as codebase findings — each stands on its citation.

Priorities are the reporter's estimate, not yuio's: **P1** = crash/incorrect output on ordinary input; **P2** = misleading docstring or untested behavior; **P3** = cosmetic or a documented limitation.

## Resolution status (uncommitted)

Everything except BUG-10 is fixed in the current uncommitted changes (`yuio/md.py`,
`yuio/doc.py`, `yuio/rst.py`, `yuio/parse.py`, `yuio/io.py`, plus tests):

- **Fixed:** BUG-1 (images render as a link with alt text), BUG-2 (`RstParser`
  docstring now says ReStructuredText), BUG-3 (`doc_inline` docstring scoped to JSON
  schema, "does not affect Sphinx"), BUG-4 (`yuio.md`/`io.md`/`io.rst` docstrings
  corrected — most CommonMark; tables/raw HTML/autolinks unsupported, hard break =
  trailing backslash), BUG-5 / BUG-7 / BUG-8 (tests added for `doc_format`,
  conditional directives, md images), BUG-9 (unknown-directive title no longer uses
  RST syntax), BUG-6 (`__yuio_short_help__` test) reported fixed as well.
- **Open:** BUG-10 (RST substitutions and inline internal targets parsed but inert —
  a documented limitation).

Also landed alongside these: more CommonMark-faithful Markdown link/image parsing
(whitespace and newlines between link components, angle-bracketed and empty
destinations) and a rename of `yuio/ext/sphinx/setup.py` → `_setup.py`.

---

## P1 — Crashes

### BUG-1: `yuio.md` crashes with `AssertionError` on image syntax `![alt](url)`

- **Location:** `yuio/md.py` — image token pushed at `yuio/md.py:868` (`_push_link_start("image_start", 2)`) and closed at `yuio/md.py:1009` (`image_end`), but the AST-emission `match` in `run()` has no case for either kind and hits the catch-all `assert False, kind` at `yuio/md.py:815`.
- **Expected:** an image renders (or degrades gracefully to its alt text / link).
- **Actual:** `AssertionError: image_start`.
- **Reproduction:**
  ```
  uv run python -c "import yuio.md; yuio.md.MdParser().parse('![a](http://x/y.png)')"
  # AssertionError: image_start
  ```
- **Impact:** any markdown docstring or help text containing an image crashes rendering whenever `App.doc_format="md"` (or `yuio.io.md(...)` is called on such text). The tokenizer recognizes the syntax, so the crash fires only when the URL parses successfully.
- **Fix direction:** add `"image_start"`/`"image_end"` cases to the `run()` token→AST switch (render as a link/alt-text node), or make the tokenizer not emit image tokens if images are unsupported. Pair with a regression test (see BUG-8).

---

## P2 — Misleading docstrings

### BUG-2: `RstParser` class docstring is a copy-paste of `MdParser`'s

- **Location:** `yuio/rst.py:311` — class docstring reads `Parses subset of CommonMark/MyST.`, but this is the RST parser. The module docstring (`yuio/rst.py:8-11`) correctly says "Parser for ReStructuredText. Yuio supports all RST features except tables and option lists."
- **Expected:** the class docstring describes RST.
- **Actual:** it describes CommonMark/MyST (copied from `MdParser`).
- **Impact:** misleads anyone reading `help(yuio.rst.RstParser)`.
- **Fix direction:** replace the class docstring with an RST-specific one (or defer to the module docstring).

### BUG-3: `__yuio_doc_inline__` / `doc_inline` docstring claims a documentation effect it does not have

- **Location:** `yuio/parse.py:2503-2505` — the `doc_inline` param docstring says "inline this enum in json schema **and in documentation**" and "don't warrant a separate section in **documentation**."
- **Expected:** if the docstring promises a documentation (Sphinx) effect, the Sphinx layer reads the flag.
- **Actual:** `doc_inline` / `__yuio_doc_inline__` is read only in `yuio/parse.py` (the JSON-schema generator); `grep -rn doc_inline yuio/` shows no reads in `yuio/ext/sphinx/` or `yuio/doc.py`. Sphinx autodoc renders enums the same way regardless of the flag.
- **Impact:** an author sets `__yuio_doc_inline__` expecting inlined Sphinx docs and sees no change; only the JSON schema shape changes (own `$defs` entry vs. inlined).
- **Fix direction:** either make the Sphinx autodoc layer honor the flag, or correct the docstring to "inline in the JSON schema only."

### BUG-4: `yuio.md` module docstring overclaims CommonMark support

- **Location:** `yuio/md.py:8-11` — "Yuio supports all CommonMark features except tables."
- **Expected:** the docstring lists every unsupported construct.
- **Actual:** beyond tables, `yuio.md` also does not support raw HTML or autolinks (`<m:abc>`, `<a href="...">` render as literal text), ignores CommonMark's two-trailing-space hard break (preserved as literal spaces; only backslash-newline forces a break), and crashes on images (BUG-1). Inline dispatch has no `<` case (`yuio/md.py:856-881`); no trailing-space handling exists in `md.py`.
- **Impact:** authors follow the docstring and write markdown that silently degrades or crashes.
- **Fix direction:** correct the docstring to name the real exclusions (tables, raw HTML, autolinks, images, two-space hard break), or implement the missing features.

---

## P2 — Test-coverage gaps

These are documented, user-facing behaviors with no test. BUG-8 is why BUG-1 stayed latent.

### BUG-5: `App.doc_format` has no test
- **Location:** feature at `yuio/app.py:997-1007` (default `"rst"`) and `:1320-1330` (`_make_help_parser` md/rst/custom dispatch); `grep -rn doc_format test/` → no results.
- **Risk:** the default and the md/rst branch selection are unverified.

### BUG-6: `__yuio_short_help__` has no test
- **Location:** feature at `yuio/config.py:653-662, 1169`; `grep -rn __yuio_short_help__ test/` → no results.
- **Risk:** the first-paragraph CLI cut (and Sphinx using full help) is unverified.

### BUG-7: conditional-content directives have no parser test
- **Location:** `if-sphinx` / `if-not-sphinx` / `if-opt-doc` / `if-not-opt-doc` / `cut-if-not-sphinx`, defined for CLI at `yuio/doc.py:1166-1178` and for Sphinx at `yuio/ext/sphinx/directives.py:17-67`; `grep -rn "if-sphinx\|cut-if-not-sphinx" test/` → no results.
- **Risk:** these directives invert behavior between CLI and Sphinx (CLI keeps `if-not-sphinx`, drops `if-sphinx`; Sphinx reverses it); the opposite semantics are untested.

### BUG-8: `yuio.md` image handling has no test
- **Location:** `grep -n '!\[' test/test_md.py` → no results — which is why BUG-1's crash is undetected by the suite.
- **Risk:** add a case alongside the fix for BUG-1.

---

## P3 — Cosmetic / documented limitations

### BUG-9: unknown-directive fallback renders an RST-syntax title even for MyST input
- **Location:** `yuio/doc.py:1103` — the fallback builds `title=[f".. {name}:: {arg}"]` (RST directive syntax). Both parsers share this path, so a MyST directive written as ` ```{custom} arg ` falls back to a title reading `.. custom:: arg`.
- **Impact:** cosmetic; the rendered fallback title uses the wrong markup language.
- **Fix direction:** format the fallback title in the source syntax, or use a syntax-neutral form.

### BUG-10: RST substitutions and inline internal targets are parsed but inert (known-incomplete)
- **Location:** substitution *definitions* dropped at `yuio/rst.py:632` (`# TODO: save substitution`); substitution *references* echoed without substitution at `yuio/rst.py:1618` (`# TODO: actually substitute things`); inline internal targets `` _`x` `` register no anchor (`yuio/rst.py:1658`).
- **Status:** the module docstring already notes these are "parsed correctly, but they have no effect," so this is a known limitation, not a regression. Listed for completeness — the `TODO`s mark the intended completion points.

---

## Notes for the fixing agent

- The documentation-authoring subsystem is worth understanding as one unit: `yuio.util.find_docs` (extraction), `yuio.doc` (shared AST + directive/role registries + `Cut`), `yuio.rst` / `yuio.md` (the two parsers), and `yuio.ext.sphinx` (the build). `App.doc_format` (default `"rst"`, root-app only) selects the parser for both `--help` and Sphinx.
- BUG-1 + BUG-8 are the highest-value pair: a real crash plus the missing test that would have caught it.
- BUG-2, BUG-3, and BUG-4 are docstring-vs-behavior mismatches; fixing either the docstring or the behavior resolves each, and that is a product decision.
