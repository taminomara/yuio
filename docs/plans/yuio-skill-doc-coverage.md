# Investigation: yuio skill — documentation-authoring coverage gaps

Investigation report. Read the Summary, then approve the Planned Fix or push back.

## Summary

- **Root Cause:** The yuio skill has no home for *how to document* yuio objects. The doc-authoring rules exist in yuio's source: forms, capitalization, the RST-vs-`doc_format="md"` syntax choice, the `cli:*` roles, the supported and unsupported markup, and how enum-member docs reach the JSON schema. But the skill scatters them as asides across its references, or omits them entirely, and one example teaches the wrong capitalization (E10, E30).
- **Fix:** Add one `references/docstrings.md` that owns doc-authoring end to end, route a feature-guide row to it, and fix the lowercase example. Then fill the object-specific gaps: a real field-doc example in `config.md`, enum members → JSON schema in `parse.md`, and `field(help=...)`/`--help=all` coverage in `app-cli.md`.
- **Why Correct:** Every rule the new content states is anchored to the yuio source: `doc_format` default `"rst"` (E4), `find_docs` extraction (E1–E2), enum members → schema `oneOf` (E19), the 11 `cli:` roles (E23), and the RST/MyST support matrix (E26–E29).
- **Validation Outcome:** Adversarial validation confirmed all seven challenged evidence claims, including a live reproduction of the `yuio.md` image crash. It also found three fix-design gaps, now closed in the plan: a stale `SKILL.md:160` row, an unfulfilled `app-cli.md:506` reference, and an inaccurate `io-output.md:193` line (V6, V8–V11).
- **Remaining Risks:** One isolated citation drift was found and fixed. A citation check on the evidence items that have not been independently re-verified is warranted during implementation. See Confidence Assessment.

## Problem Statement

An agent using this skill cannot reliably document a yuio app, config, field, or enum, because the skill does not teach documentation authoring as a topic.

- **Symptom:** Ask the skill "how do I document this flag / config field / enum member, and what markup may I write?" and there is no single place to route to. Coverage is spread as asides inside `app-cli.md` (an app-building section), `util.md` (the `find_docs` entry), and `sphinx.md` (a Sphinx-site section). Several pieces are absent entirely (E30).
- **Expected behavior:** A reader routes to one reference that states the authoring forms and the capitalization convention, the RST-vs-markdown syntax choice, and the `cli:*` roles. That reference also covers the supported and unsupported markup and how documentation reaches `--help` and the JSON schema.
- **Conditions:** Any task that writes or reviews a yuio docstring, `#:` comment, `field(help=...)`, or enum whose members must appear in a generated JSON schema.
- **Impact:** Agents emit lowercase help text against the house convention. The skill's own example does this (E10). They omit enum-member docs that the JSON schema depends on (E18–E19). They guess at markup that yuio's parsers silently drop or crash on (E26–E28). They never learn that `doc_format` selects RST vs markdown (E30).

## Root Cause Analysis

### Root Cause

The skill treats documentation as an incidental property of other topics rather than a first-class authoring task, so its doc-authoring knowledge is scattered, incomplete, and in one place wrong.

### Detailed Analysis

**The authoring mechanics are real and consistent in yuio, but the skill under-covers them.** `yuio.util.find_docs` extracts a field's or parameter's doc from a preceding `#:` comment or a trailing string literal. For classes, the trailing literal wins over a `#:` comment (E1). Function parameters (`@app` callbacks) take the `#:`-only path and cannot use a trailing literal at all, because `@app` pre-parses docs from the function signature (E2). The skill states the `#:`/trailing-literal rule only in `util.md`. `app-cli.md:52-53` forwards readers to `config.md` for the Config-only trailing form, but `config.md` never shows a Config field-doc example (E30).

**The syntax choice is invisible where it matters.** `App.doc_format` is typed `Literal["md","rst"] | DocParser | None` and defaults to `"rst"`. It is set on the root app only. It drives how `description`, `epilog`, and every field's `help`/`#:` text are parsed, for both `--help` and Sphinx (E4–E6). The skill mentions `doc_format` once in `app-cli.md`, but never in `config.md`, where fields are documented. The word "MyST" (or "markdown-as-doc-format") never appears as the alternative surface (E30).

**Enum-member documentation drives the JSON schema, and the skill omits it entirely.** A `#:`/trailing-literal doc on an enum member is read by `find_docs`, trimmed to its first paragraph, and emitted into the JSON schema as a `oneOf` list of `{const, description}` objects, not `enumDescriptions`. When no member is documented, the schema falls back to a bare `{"enum": [...]}` (E18–E19). The enum's own class docstring becomes the `$defs` entry's `description` (E20). `__yuio_doc_inline__` changes only the JSON-schema shape (own `$defs` entry vs. inlined) and is not read by the Sphinx layer, despite its own docstring implying otherwise (E21). None of this is in the skill (E30).

**The markup an author may write is a bounded subset with sharp edges, and the skill documents none of it.** yuio ships its own parsers: `yuio.rst` supports all RST except tables and option lists, and `yuio.md` supports all CommonMark except tables (E26–E27). Both silently degrade unsupported block constructs to plain paragraphs. `yuio.md` also turns raw HTML and autolinks into literal text and ignores the two-trailing-space hard break. It crashes with `AssertionError` on an image `![alt](url)`, a genuine bug (E27–E28). An author needs this matrix to write docstrings the renderer will honor.

**The capitalization convention is real but soft, and the skill's one example violates it.** yuio does not enforce capitalization: there is no normalization code, no pydocstyle/ruff `D` rules, and no test for it (E7). yuio's own sources are inconsistent about it (E9). The strongest signal is yuio's built-in `--help` strings, which are uniformly capitalized, punctuated sentences ("Print this message and exit.") (E8). The skill states a capitalization convention only for `AppError` messages, never for `#:`/docstrings. Its own example at `app-cli.md:35` reads `#: input file`, in lowercase (E10). Stating the convention (anchored to the built-in-help precedent) and fixing the example closes this.

**Related yuio-source issues surfaced but sit outside the scope of this skill change; each is worth a separate yuio issue.** `yuio.md` crashes on `![alt](url)` images (E28). `doc_format`, `__yuio_short_help__`, and the conditional-content directives have no tests. `RstParser`'s class docstring is a copy-paste of `MdParser`'s ("Parses subset of CommonMark/MyST"), while the module documents RST (E-note). The skill fix documents *around* the image crash (it tells authors not to use images in markdown docstrings) but does not fix these issues.

## Planned Fix

### Approach

Add one `references/docstrings.md` that owns documentation authoring, and route to it from the feature guide. Relocate the parser-level role and dual-mode content into it from `sphinx.md`. Then patch the object-specific gaps and the lowercase example in place.

### Changes

#### `references/docstrings.md` (new)

- **Change:** New reference: the single home for documenting yuio objects. Sections:
  1. **Authoring forms**: `#:` comment (contiguous lines, on their own line immediately above the target) for `@app` params, `Config` fields, and enum members; trailing string-literal (`"""..."""`) for class attributes only, which wins over a `#:` on the same field; function docstring → `App.description`; `App.help` = its first paragraph.
  2. **Capitalization**: write docs as capitalized, punctuated sentences, matching yuio's built-in `--help` strings; state that yuio does not enforce it.
  3. **Syntax choice**: RST is the default; set `doc_format="md"` on the **root** app to author in markdown/MyST instead; the chosen format parses `description`, `epilog`, and every field `help`/`#:`, and drives both `--help` and Sphinx.
  4. **Supported vs. unsupported markup**: two compact matrices (`yuio.rst`, `yuio.md`) with the degradations and the `![...]` crash called out.
  5. **Roles**: the `cli:*` xref-role table and the standalone `:flag:` role, with RST (`:cli:flag:`) and markdown (`{cli:flag}`) forms. State the CLI-vs-Sphinx behavior precisely. In `--help`, `yuio.doc` renders the 10 `cli:*` roles (all but `cli:_auto`) as styled, namespace-parsed text with no real link resolution. Only in a Sphinx build do they resolve to links. Truly unregistered roles (e.g. `:py:class:`) fall back to a generic doc reference. Note that the Sphinx site itself is RST-only in yuio's repo.
  6. **Dual-mode docstrings**: `if-sphinx` / `if-not-sphinx` / `cut-if-not-sphinx` / `if-opt-doc` / `if-not-opt-doc` (opposite CLI-vs-Sphinx semantics) and `__yuio_short_help__`.
  7. **Enum members → JSON schema**: document members with `#:`/trailing literal (first paragraph is used); they surface in `--help`/prompts and as schema `oneOf` `{const, description}`; the enum class docstring becomes the `$defs` description; `__yuio_doc_inline__` changes the JSON-schema shape only.
- **Evidence:** (E1)(E2)(E3)(E4)(E5)(E6)(E7)(E8)(E9)(E18)(E19)(E20)(E21)(E22)(E23)(E24)(E25)(E26)(E27)(E28)(E29)
- **Standards:** Han progressive disclosure (domain knowledge belongs in a `references/` file, not the body); DRY across references (relocate, don't duplicate, per an earlier bloat finding); keep the body a router.
- **Details:** Own the parser-level role table and dual-mode directives here (they apply to `--help` and Sphinx alike, authored inside docstrings), relocated from `sphinx.md`. Keep matrices to one line per feature. Cross-reference `app-cli.md` (help-option behavior), `config.md` (fields), `parse.md` (enums), `io-output.md` (`rst`/`md`/`hl` render the same parsers), `sphinx.md` (building the site).

#### `SKILL.md`

- **Change:** (a) Add a feature-guide row in "Packaging, docs & utilities": capability "Document apps/flags/configs/fields/enums; RST vs Markdown (`doc_format`); supported markup; how docs reach `--help`/JSON-schema" → Reference `docstrings.md`, Co-load `app-cli.md, config.md, parse.md`. (b) Leave the existing `SKILL.md:160` Sphinx row unchanged — per the implementation decision, roles and dual-mode directives stay in `sphinx.md`, so the row does not go stale. (c) Add a one-line Foundations pointer that docstrings/`#:` help are RST by default (Markdown via `doc_format`), routing to `docstrings.md`.
- **Evidence:** (E30)(E4)(E23)(E25) · addresses V9
- **Standards:** Feature-guide routing convention; the `references/*.md` citation format made consistent earlier.
- **Details:** One feature-guide row plus the one-line Foundations pointer; no other body rule text. No `:160` edit, since roles/dual-mode content stays in `sphinx.md`.

#### `references/app-cli.md`

- **Change:** (a) Fix `app-cli.md:35`, changing `#: input file` to `#: Input file`. (b) Add a worked `field(help="...")` example; none exists today. (c) Add `--help=all` and the "+N global options, --help=all to show" behavior next to `show_if_inherited`. (d) Clarify `usage=COLLAPSE` (field → omit from usage synopsis, add one `<options>`) vs. `help_group=COLLAPSE` (sub-config only → collapse the group to a `--prefix-*` bullet). State that a collapsed group's title and help are auto-derived from the sub-config field's own docstring: the first paragraph becomes the title, and the rest becomes the help. (e) Add a pointer to `docstrings.md` for authoring syntax, roles, and capitalization; keep the help-option surface here.
- **Evidence:** (E10)(E11)(E13)(E14)(E15) · addresses V10
- **Standards:** House capitalization convention (E8); surgical edits; no negative-space narration.
- **Details:** Keep `default_desc`, `usage`, `help_group`, `metavar`, `show_if_inherited`, `HelpGroup`/`MutuallyExclusiveGroup`/`ARGS_GROUP` where they are. They describe option *behavior*, not doc *syntax*.

#### `references/config.md`

- **Change:** (a) Add a short Config field-doc example showing a `#:` comment and a trailing string-literal on real fields, with the "trailing literal wins" rule, fulfilling the forward-reference from `app-cli.md:52-53`. (b) In the sub-config section, fulfill the second, already-dangling forward-reference at `app-cli.md:506` (`help_group=COLLAPSE` → "see config.md"). Document that a collapsed nested-config group takes its title and help from the sub-config field's docstring: the first paragraph becomes the title, and the rest becomes the help. Note that a field's doc becomes its JSON-schema `description` and the class docstring becomes the config's schema `description`. Point to `docstrings.md` for syntax and `parse.md` for enum members.
- **Evidence:** (E1)(E14)(E22)(E30) · addresses V10
- **Standards:** Fulfill the existing cross-references rather than leaving them dangling; DRY (example here, mechanism in `docstrings.md`/`util.md`).
- **Details:** Keep it to a small code block plus the precedence sentence; do not restate `find_docs` internals.

#### `references/parse.md`

- **Change:** Add enum-member documentation and its JSON-schema effect. Document `#:`/trailing-literal on members (first paragraph used); note that it surfaces in `--help`/prompts and as schema `oneOf` `{const, description}`, with the enum class docstring as the `$defs` `description`. Correct the `__yuio_doc_inline__` line (currently "inline the enum in JSON schema/docs") to "JSON schema only, not read by the Sphinx layer."
- **Evidence:** (E18)(E19)(E20)(E21)
- **Standards:** Accuracy against source (E21 corrects an overstated claim); enums are `parse.md`'s topic.
- **Details:** One worked enum with two documented members and the resulting `oneOf` shape; cross-reference `docstrings.md`.

#### `references/sphinx.md`

- **Change:** Keep the `cli:*` role table and the dual-mode conditional-content directives in `sphinx.md` — they are only needed when building Sphinx docs, which many CLIs never do. Add one "See also" pointer to `docstrings.md` for the authoring forms, capitalization, `doc_format`, and markup matrix.
- **Evidence:** (E23)(E25)(E30)
- **Standards:** Scope by need — Sphinx-only content stays in the Sphinx file; CLI-universal authoring goes in `docstrings.md`. No relocation, so no dangling `SKILL.md:160` row.
- **Details:** IMPLEMENTATION DECISION (post-approval, at the reviewer's direction): this supersedes the earlier plan to relocate roles/dual-mode into `docstrings.md`. `docstrings.md` names the Sphinx-only roles and directives and points here; it does not copy the tables. The V9 finding below (a stale `:160` row) therefore no longer applies.

#### `references/io-output.md`

- **Change:** Correct the inaccurate note at `io-output.md:193`. The line `yuio.io.rst(msg, ...)  # RST subset, no tables/field-lists` is wrong: `yuio.rst` supports field lists; its real exclusions are tables and **option lists**. Change the comment to `# RST subset, no tables/option lists`. Add a pointer to `docstrings.md` for the full markup matrix, since `yuio.io.rst`/`yuio.io.md` run the same parsers `docstrings.md` describes.
- **Evidence:** (E26)(E29) · addresses V11
- **Standards:** Accuracy against `yuio/rst.py:8-18`; avoid shipping a second, contradictory support blurb next to the new matrix.
- **Details:** A one-phrase correction plus a one-line pointer; do not duplicate the matrix here.

## Evidence Summary

### E1: `find_docs` extraction — `#:` comment or trailing string-literal, trailing wins for classes
- **Source:** `yuio/util.py:143-240`; `test/test_utils.py:77-135`
- **Finding:**
  ```
  Class branch: a trailing """literal""" right after a field wins; else contiguous
  #: lines immediately above are used (a blank line breaks the chain).
  Function branch: only a #: line on its own row above the param; inline `x,  #: ...` is ignored.
  ```
- **Relevance:** The authoring rule the new file must state; today only `util.md` carries it.

### E2: `@app` params cannot use trailing literals — pre-parsed from the function signature
- **Source:** `yuio/app.py:1433-1498`; `yuio/config.py:1140-1150`
- **Finding:** `@app` stores `__yuio_pre_parsed_docs__` from the `FunctionDef` (`#:`-only) branch; `Config.__get_fields` skips `find_docs(cls)` when it is present.
- **Relevance:** Distinguishes param docs (`#:`-only) from Config-field docs (`#:` or trailing literal).

### E3: `App.description`/`help`/`epilog` sources
- **Source:** `yuio/app.py:839-902`
- **Finding:** `description` ← command docstring; `help` ← first `\n\n`-paragraph of description (subcommand-listing blurb); `epilog` separate. Docstrings say each is "formatted using Markdown or RST, depending on `doc_format`."
- **Relevance:** Where an app's prose documentation comes from.

### E4: `App.doc_format` — type, default `"rst"`, root-only, parser routing
- **Source:** `yuio/app.py:997-1007, 1320-1330`
- **Finding:**
  ```python
  self.doc_format = doc_format or "rst"   # Literal["md","rst"] | DocParser
  # _make_help_parser(): "md" -> MdParser(); "rst" -> RstParser(); else -> self.doc_format
  # "This attribute should be set in the root app; it is ignored in subcommands."
  ```
- **Relevance:** Confirms RST default and the syntax switch; a load-bearing fact absent from `config.md`.

### E5: Field `help`/`#:` is parsed per `doc_format`
- **Source:** `yuio/config.py:862-871` (field docstring)
- **Finding:** The `:param help:` entry reads "help message ... formatted using RST or Markdown (see `App.doc_format`)."
- **Relevance:** Ties every field's help text to the syntax choice.

### E6: Sphinx uses the same parser for inline markup
- **Source:** `yuio/ext/sphinx/autodoc.py:630-633`
- **Finding:** Sphinx calls `App._make_help_parser()`, the same parser `--help` uses.
- **Relevance:** Inline markup renders identically in `--help` and Sphinx; only directive semantics and cutting differ.

### E7: Capitalization is not enforced
- **Source:** `pyproject.toml:148-169`; grep of `yuio/`+`test/` for `capitalize`
- **Finding:** ruff selects `I, INP, T20, PT, RET, SIM, SLOT, RUF022`, not `D` (pydocstyle). There is no normalization code and no test.
- **Relevance:** The convention is style, not a rule. The plan states it as house style, not a guarantee.

### E8: Built-in `help=` strings are capitalized, punctuated sentences
- **Source:** `yuio/cli.py:1933, 1999, 2222`; `yuio/app.py:1346, 1603`
- **Finding:** `"Print program version and exit."`, `"Print this message and exit."`, `"Increase output verbosity."`, `"Enable or disable ANSI colors."`
- **Relevance:** The strongest precedent for the capitalization convention.

### E9: yuio's own examples apply capitalization inconsistently
- **Source:** `yuio/config.py:17-25` (capitalized); `yuio/app.py:22,26` (lowercase); `examples/docs/configs_define.py:1-8` (lowercase)
- **Finding:** Canonical `#:` examples disagree within the source.
- **Relevance:** Evidence-rule contradiction surfaced; the plan anchors on E8 and states the convention prescriptively.

### E10: Skill defect — lowercase `#: input file` and no stated `#:`/docstring convention
- **Source:** skill `references/app-cli.md:35, 450-453`; `SKILL.md:101` (message-capitalize note)
- **Finding:** `#: input file` (lowercase); the capitalization convention is stated only for `AppError`/`ParsingError` messages (`app-cli.md:450-453`, `SKILL.md:101`), never for `#:`/docstrings.
- **Relevance:** A concrete fix target; the skill currently teaches the wrong form.

### E11: Full `field()` signature — doc-relevant params
- **Source:** `yuio/config.py:840-857`
- **Finding:** `help`, `default_desc`, `usage`, `help_group`, `metavar`, `show_if_inherited`, `flags`, `env`, `completer`, `mutex_group`, `option_ctor`.
- **Relevance:** The option surface an author must know; `help=` has no worked example in the skill.

### E12: `default_desc` — override/hide the shown default
- **Source:** `yuio/config.py:921-924`; `yuio/cli.py:1240-1254, 1105-1109`
- **Finding:** `default_desc` overrides the "Default: " text; `""` hides it; fallback is `parser.describe_value(default)`.
- **Relevance:** Field default descriptions the user called out.

### E13: `usage=COLLAPSE` — synopsis shortening
- **Source:** `yuio/config.py:911-920`; `yuio/cli.py:3420-3455`; `yuio/__init__.py:56-122`
- **Finding:** `usage=yuio.COLLAPSE` (root sentinel `"<group>"`) omits the field from the usage line and adds one `<options>` token; `usage=False` omits with no placeholder.
- **Relevance:** The synopsis-shortening feature; distinct from `help_group=COLLAPSE`.

### E14: `help_group=COLLAPSE` — collapsed group (sub-config only)
- **Source:** `yuio/config.py:664-668, 1359-1368`; `yuio/cli.py:3251-3281`
- **Finding:** Enforced sub-config-only; collapses the nested group to a `--prefix-*` bullet; title/help auto-derived from the sub-config field's docstring (first paragraph = title, rest = help).
- **Relevance:** Group titles/docstrings the user called out; a distinct mechanism from E13.

### E15: `show_if_inherited` and `--help=all`
- **Source:** `yuio/config.py:925-927`; `yuio/cli.py:874-879, 2211-2271, 3238-3247, 3652-3657`
- **Finding:** `show_if_inherited` re-shows an inherited flag in a subcommand's `--help`. `--help=all` is the user-facing flag, with only two levels: `""` and `"all"`. Hidden inherited flags summarize as `"+N global option(s), --help=all to show"`.
- **Relevance:** Inherited-flag help; `--help=all` is absent from the skill.

### E16: Groups — signatures and singletons
- **Source:** `yuio/cli.py:697-722, 750-764, 725-747, 3177, 3235`
- **Finding:** `HelpGroup(title, *, help="", collapse=False)`; `MutuallyExclusiveGroup(*, required=False)` (no title/help); singletons `ARGS_GROUP`/`OPTS_GROUP`/`SUBCOMMANDS_GROUP`/`MISC_GROUP` in `yuio.cli`; default group is `OPTS_GROUP` (flags) / `ARGS_GROUP` (positionals).
- **Relevance:** Group titles and docstrings; the skill already covers this, which confirms accuracy.

### E17: `__yuio_short_help__` cuts auto-derived help in CLI only
- **Source:** `yuio/config.py:653-662, 1169`; `yuio/ext/sphinx/autodoc.py:1181-1183`
- **Finding:** Class attr, default `False`; truncates *auto-derived* (docstring/comment) field help to the first paragraph for `--help`; Sphinx uses `full_help`. No effect when `field(help=...)` is explicit.
- **Relevance:** Short-vs-full help; belongs in the dual-mode section.

### E18: Enum members documented via `find_docs`, first paragraph kept
- **Source:** `yuio/parse.py:2640-2653`
- **Finding:** `Enum._get_docs()` runs `find_docs` over the enum and keeps each member's first paragraph.
- **Relevance:** Enum-member docs the user called out.

### E19: Enum-member docs → JSON schema `oneOf` `{const, description}`
- **Source:** `yuio/parse.py:2407-2425, 2461-2471`; `yuio/json_schema.py:743-777`; `test/test_parse.py:777-803`
- **Finding:** Emitted as `{"oneOf": [{"const": ..., "description": ...}, ...]}`; falls back to `{"enum": [...]}` when undocumented; also shown in `--help`/interactive prompts as each option's comment.
- **Relevance:** The exact JSON-schema shape the user asked to document.

### E20: Enum class docstring → schema `$defs` description
- **Source:** `yuio/parse.py:2658-2674`
- **Finding:** Non-inlined enums register under `$defs` with `title` = class name, `description` = class docstring.
- **Relevance:** Second, distinct schema description an author controls.

### E21: `__yuio_doc_inline__` affects JSON schema only
- **Source:** `yuio/parse.py:2658-2674`; grep `doc_inline` → only `parse.py`
- **Finding:** Controls own-`$defs`-entry vs. inlined schema; not read by `yuio/ext/sphinx/`. The skill's `parse.md:280` ("inline in JSON schema/docs") overstates the Sphinx effect.
- **Relevance:** Corrects an inaccurate skill claim.

### E22: Config docs in JSON schema — per-field and top-level
- **Source:** `yuio/config.py:1866-1897`; `test/test_config.py:878-908`
- **Finding:** Each field's doc → per-field `description`; class docstring → top-level `description`; defaults collected into one top-level `default` dict.
- **Relevance:** How config/field docs reach the schema.

### E23: 11 `cli:` xref roles
- **Source:** `yuio/ext/sphinx/domain.py:768-784`
- **Finding:** `cmd, flag, arg, opt, cli` (cmd ns); `cfg, field, obj` (cfg ns); `env`; `any, _auto`. RST form `` :cli:flag:`target` ``.
- **Relevance:** The role set the user called out.

### E24: Object directives, standalone `:flag:`, and `cli:*` vs. generic role rendering
- **Source:** `yuio/ext/sphinx/domain.py:759-766`; `yuio/ext/sphinx/setup.py:25-36`; `yuio/ext/sphinx/roles.py:28-39`; `yuio/doc.py:1300-1334` (dedicated `cli:*` handlers) and `yuio/doc.py:1206-1217` (generic fallback)
- **Finding:** 6 object directives plus `cli:autoobject`; a plain `:flag:` role (styled literal, not an xref). In `--help` (no Sphinx), `yuio.doc` has dedicated handlers for 10 of the 11 `cli:*` roles (`_process_cli_cfg_role`/`_process_cli_cmd_role`, all but `cli:_auto`). Those roles render as styled, namespace-parsed text without real link resolution; they are not the generic fallback. Only truly unregistered roles (e.g. `:py:class:`) hit the generic doc-reference fallback.
- **Relevance:** Completes the role/directive picture and prevents conflating "no Sphinx build" with "unknown role". MyST role syntax is `{cli:flag}` via `yuio.md`, but yuio's Sphinx site is RST-only (no `myst_parser`).

### E25: Dual-mode directives behave oppositely in CLI vs. Sphinx
- **Source:** `yuio/doc.py:1166-1178`; `yuio/ext/sphinx/directives.py:17-67`
- **Finding:** In CLI, `if-not-sphinx`/`if-opt-doc` keep content and `if-sphinx`/`if-not-opt-doc` drop it; Sphinx reverses this; `cut-if-not-sphinx` truncates CLI output and is a no-op in Sphinx. Registered without a `cli:` prefix.
- **Relevance:** The dual-mode docstring feature; belongs with authoring, not only the Sphinx file.

### E26: `yuio.rst` support matrix
- **Source:** `yuio/rst.py:8-11`; runtime checks; `yuio/doc.py:1092-1105`
- **Finding:** All RST except tables and option lists (both degrade to a paragraph). Substitution references `|x|` and inline internal targets `` _`x` `` parse but are inert. Unknown directive → generic "unknown-dir" admonition. Malformed inline degrades to text.
- **Relevance:** The supported/unsupported RST features the user asked to document.

### E27: `yuio.md` support matrix
- **Source:** `yuio/md.py:8-11, 856-881`; runtime checks
- **Finding:** All CommonMark except tables. No raw HTML, no autolinks (`<...>` → literal text). Two-trailing-space hard break not honored; use `\`+newline. MyST roles are prefix-only `{role}`text``.
- **Relevance:** The supported/unsupported markdown/MyST features.

### E28: BUG — `yuio.md` crashes on images `![alt](url)`
- **Source:** `yuio/md.py:783-816, 867-868, 1005-1016`
- **Finding:** Image tokens are produced but `run()`'s AST switch has no case → `AssertionError`; zero test coverage.
- **Relevance:** The skill must warn authors off markdown images; a yuio bug to file separately.

### E29: Shared registries; parser-specific constructs
- **Source:** `yuio/doc.py:1089-1428`; `yuio/rst.py`; `yuio/md.py`
- **Finding:** Both parsers share the directive and role registries (same names; different invocation syntax). RST-only: footnotes, field/definition lists, line/verse, doctest, overline headings. MD-only: inline math `$...$`, link reference definitions.
- **Relevance:** Lets the matrices state what is common vs. parser-specific.

### E30: Skill coverage audit — the gaps
- **Source:** skill `SKILL.md` + `references/*.md`
- **Finding:** No dedicated doc-authoring home; `config.md` shows no field-doc example though `app-cli.md:52-53` forwards there; "MyST" appears nowhere; enum-member/JSON-schema docs absent; `--help=all` never mentioned; no `field(help=...)` example.
- **Relevance:** The concrete inventory the fix closes.

## Validation Results

An adversarial validator re-checked every load-bearing claim against the current source, reproduced the `yuio.md` crash live, and stress-tested the fix design. All seven challenged evidence claims held. The fix design had gaps, and those are now fixed.

### Counter-Evidence Investigated

#### V1: `doc_format` default and scope
- **Hypothesis:** `App.doc_format` might not default to `"rst"` or might not be root-only.
- **Investigation:** `yuio/app.py:997-1007, 1320-1330`.
- **Result:** Confirmed: `doc_format or "rst"`; the docstring says root-app-only; `_make_help_parser` dispatches md, rst, or custom.
- **Impact:** Supports E4; no change.

#### V2: enum-member docs → JSON schema shape
- **Hypothesis:** Docs might render as `enumDescriptions` rather than `oneOf`.
- **Investigation:** `yuio/parse.py:2461-2471`; `yuio/json_schema.py:764-777`; `test/test_parse.py:777-803`.
- **Result:** Confirmed: `oneOf` of `{const, description}`, with a `{"enum": [...]}` fallback.
- **Impact:** Supports E19; no change.

#### V3: `__yuio_doc_inline__` scope and the `parse.md` overstatement
- **Hypothesis:** Sphinx might read the marker too.
- **Investigation:** `grep doc_inline yuio/` (11 hits, all `parse.py`); skill `parse.md:280`.
- **Result:** Confirmed: JSON-schema only. `parse.md:280` says "in JSON schema/docs," which overstates the effect.
- **Impact:** Supports E21 and the `parse.md` correction; no change.

#### V4: trailing-literal is class-only
- **Hypothesis:** `@app` params might accept a trailing literal.
- **Investigation:** `yuio/util.py:143-240`; `test/test_utils.py:40-135`; `yuio/app.py:1421-1498`; `yuio/config.py:1135-1150`.
- **Result:** Confirmed: the function branch is `#:`-only; `@app` pre-parses via `__yuio_pre_parsed_docs__`.
- **Impact:** Supports E1/E2; no change.

#### V5: `yuio.md` image crash (live repro)
- **Hypothesis:** The crash could be stale or fabricated.
- **Investigation:** Ran `uv run python -c "import yuio.md; yuio.md.MdParser().parse('![a](http://x/y.png)')"`.
- **Result:** Confirmed: `AssertionError: image_start`, with zero test coverage.
- **Impact:** Strongest possible confirmation of E28; supports the `docstrings.md` warning and the out-of-scope yuio-issue note.

#### V6: E10 citation drift
- **Hypothesis:** E10 cited `SKILL.md:67` for the capitalization statement.
- **Investigation:** `SKILL.md:55-101`; `grep -i capital`.
- **Result:** Partially refuted. `SKILL.md:67` is the `#:`→field-help line, not the capitalize note; that is `SKILL.md:101`. The substantive claim, that the convention is stated only for `AppError` and not for `#:`/docstrings, still holds.
- **Impact:** Fixed E10's citation to `SKILL.md:101`.

#### V7: exactly 11 `cli:` roles
- **Investigation:** `yuio/ext/sphinx/domain.py:768-784`.
- **Result:** Confirmed: 5 cmd-ns + 3 cfg-ns + 1 env + 2 any = 11.
- **Impact:** Supports E23; no change.

#### V8: E24 mischaracterized `cli:*` role rendering
- **Hypothesis:** `cli:*` roles might have dedicated handling the evidence omitted.
- **Investigation:** `yuio/doc.py:1300-1334`.
- **Result:** Partially refuted: 10 of 11 `cli:*` roles have dedicated CLI-side handlers (`_process_cli_cfg_role`/`_process_cli_cmd_role`), not the generic fallback E24 originally cited.
- **Impact:** Expanded E24's citation and finding; revised the `docstrings.md` Roles section to describe CLI-mode `cli:*` rendering as styled/namespace-parsed (no link resolution), distinct from the generic fallback.

#### V9: relocation would leave `SKILL.md:160` stale
- **Hypothesis:** Moving roles/dual-mode out of `sphinx.md` orphans a pointer.
- **Investigation:** `grep sphinx.md .agents/skills/yuio/` (`SKILL.md:160`, `config.md:277`); read `sphinx.md`, `SKILL.md:150-165`.
- **Result:** Refuted, revealing a fix gap: `SKILL.md:160`'s row points at `sphinx.md` for "11 xref roles, if-sphinx/…," exactly the relocated content. The plan had only added a new row.
- **Impact:** Added `SKILL.md` change (b): update the `:160` row on relocation.

#### V10: group-title-from-docstring missing; second dangling reference
- **Hypothesis:** E14's group-title fact and the `help_group=COLLAPSE` → config.md reference are not committed to any change.
- **Investigation:** `yuio/config.py:664-668, 1359-1368`; `grep help_group config.md` (zero hits); `app-cli.md:505-506`.
- **Result:** Refuted, revealing a fix gap: `app-cli.md:506` already points to `config.md` for `help_group=COLLAPSE`, but `config.md` never covers it. E14's title/help-from-docstring fact was uncommitted.
- **Impact:** Added the fact to `app-cli.md` (d) and a `config.md` change (b) that fulfills the `app-cli.md:506` reference.

#### V11: `io-output.md` carries a contradictory, inaccurate support blurb
- **Hypothesis:** Another file already states RST/MD support and might disagree with the new matrix.
- **Investigation:** `io-output.md:193`; `yuio/rst.py:8-18`.
- **Result:** Refuted, revealing both a fix gap and a pre-existing bug: `io-output.md:193` says "no tables/field-lists," but `yuio.rst` supports field lists. The real exclusions are tables and option lists.
- **Impact:** Added an `io-output.md` change (correct the line; cross-reference `docstrings.md`) and added `io-output.md` to `docstrings.md`'s cross-references.

#### V12: capitalization prescription is internally consistent
- **Hypothesis:** Calling the convention "unenforced/soft" yet prescribing it might be self-contradictory.
- **Investigation:** `pyproject.toml:148-169`; `grep '^\s*#: [a-z]'` (2, both tutorial code) vs. `'^\s*#: [A-Z]'` (11) in `yuio/`.
- **Result:** Confirmed consistent: real `#:` comments skew capitalized 11 to 2. The two lowercase hits are tutorial code inside a docstring.
- **Impact:** No change; strengthens the `docstrings.md` §2 text.

### Adjustments Made

- **E10 citation** corrected `SKILL.md:67` → `SKILL.md:101` (V6).
- **E24** expanded to cite `yuio/doc.py:1300-1334` and corrected to state `cli:*` roles have dedicated CLI-side handlers; the `docstrings.md` Roles section was rewritten accordingly (V8).
- **`SKILL.md` change (b)** added: update the existing `:160` feature-guide row when roles/dual-mode content relocates (V9).
- **`app-cli.md` (d)** and **`config.md` (b)** added: document the collapsed-group title/help-from-docstring fact and fulfill the `app-cli.md:506` → `config.md` reference (V10).
- **`references/io-output.md` change** added, and `io-output.md` added to `docstrings.md`'s cross-references. This corrects the "no tables/field-lists" line and prevents a contradictory second support blurb (V11).

### Confidence Assessment

- **Confidence:** Medium-High. Every challenged evidence item held against current source, including a live crash reproduction. The fix-design gaps the validator found are now closed.
- **Remaining Risks:**
  - The evidence pass had one confirmed line-number drift (V6). Evidence items not independently re-verified line-for-line (E3, E5, E6, E11–E13, E16–E18, E20, E22, E25–E27, E29) should get a citation check during implementation. The observed pattern suggests the drift is isolated, not systemic.
  - The relocation of roles and dual-mode content from `sphinx.md` to `docstrings.md` is the highest-churn change. If the reviewer prefers, the rejected lighter-touch alternative (keep them in `sphinx.md`, and point to it from `docstrings.md`) avoids the `SKILL.md:160` edit, at the cost of authoring content living in the Sphinx-build file.
  - The plan documents *around* the `yuio.md` image crash (E28) rather than fixing it. That crash, plus the missing tests for `doc_format`, `__yuio_short_help__`, and the conditional directives, and the `RstParser` copy-paste docstring, are separate yuio-source issues to file.

## Coding Standards Reference

| Standard | Source | Applies To |
|----------|--------|------------|
| Progressive disclosure — domain knowledge (matrices, role tables) lives in a `references/` file, the body routes to it | Han plugin-authoring guidance (`progressive-disclosure.md`) | New `docstrings.md`; the `SKILL.md` feature-guide row |
| DRY across references — one home per rule; relocate, do not duplicate | Earlier review's bloat finding (BLOAT-001) + editing-skill guidance | Moving roles/dual-mode from `sphinx.md` to `docstrings.md` |
| Reference-path citation format — bare `name.md`, consistent across columns | Earlier SUGG-001 fix in this skill | New feature-guide row and cross-references |
| House capitalization — docstrings/help as capitalized, punctuated sentences | yuio built-in `--help` strings (E8) | The `app-cli.md:35` fix; the convention text in `docstrings.md` |
| Comment/prose etiquette — describe current state, no history or negative-space narration | `CLAUDE.md` "Comment etiquette"; editing-skill | All edited reference files |
