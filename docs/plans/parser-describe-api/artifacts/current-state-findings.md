# Current State Findings: Parser describe API

## Provenance

Produced by this run's own discovery round. `han-core:structural-analyst` and `han-core:behavioral-analyst` were
dispatched in parallel over the area recorded in [scope-boundary.md](scope-boundary.md): the describe family on
`Parser` in `yuio/parse.py` and every override, the callers in `yuio/cli.py`, `yuio/io.py`, `yuio/git.py`, and the
tests. No concurrency analyst ran: the area holds no shared mutable state or async coordination. The orchestrator
verified three findings by running the parsers directly (C-8, C-9, C-13) and swept the project context below.

Line numbers refer to the working tree at commit `b5e2b75` on branch `feat/term-theme-policy-split`.

## Project Context

- **Stack:** Python >=3.10, single runtime dependency (`typing-extensions`). pytest with pytest-regressions and sybil
  doctests; pyright strict, ty, pyrefly; ruff; poethepoet tasks (`poe test`, `poe lint`, `tox -e type-pyright`).
- **Conventions source:** `CLAUDE.md` (project discovery and comment etiquette). No `project-discovery.md`.
- **ADRs found:** none found under `docs/adr/`; the directory does not exist.
- **Coding standards found:** `CLAUDE.md` comment etiquette only (implementation detail in comments, not docstrings;
  cut comments that describe history or absence). No `.han/` directory.
- **Changelog convention:** `CHANGELOG.md` has an `[Unreleased]` section with emoji prefixes; breaking changes are
  marked 💥 and written as "what is true now" plus the migration. The section already carries a 🐛 entry: "A plain
  line prompt ... now lists the values its parser accepts when the set is fixed, including through `Optional`, `Map`,
  `Apply`, `WithMeta`, `Union` and `Set`."
- **Recent churn (90 days, area files):** `yuio/io.py` 30 commits, `yuio/parse.py` 6, `yuio/git.py` 4,
  `test/test_parse.py` 4, `yuio/cli.py` 3, `docs/source/by_example/parsers.rst` 1. `_describe_choices` and
  `_describe_options` were introduced in one commit, `46c1ece` "IO devices and channels", together with the
  `TestPlainPromptChoices` tests.

## Gaps

- No ADR or design note records why the describe family has its current shape. The only recorded intent is the
  `XXX` comment above `_describe_options` (C-5) and the docstrings (C-12).
- No golden file pins rendered CLI help text; `test/regression_data/` holds completers, doc, hl, md, and rst only
  (C-11).
- No test asserts that `describe_value` raises `TypeError`, or exercises the `TypeError` fallbacks in `io.py` and
  `cli.py` (C-10).
- No in-repo caller passes a `yuio.widget.Option` with a non-empty `display_text_prefix` or `display_text_suffix`
  (C-13). Whether third-party parsers do is unknowable from the repo.
- Neither analyst ran the test suite or rendered CLI help end to end. Parser outputs were measured by calling the
  methods directly; prompt and help strings are derived from those outputs plus the caller code.

## Findings

### C-1: Five abstract description methods on `Parser`, plus a private sixth; defaults live on `ValueParser` only

- **Claim:** `Parser` declares `describe`, `describe_or_def`, `describe_many`, `describe_value`, and `options` as
  abstract; `_describe_choices` is the one concrete, private member of the family. Leaf defaults are supplied by
  `ValueParser`; wrapper forwarding by `MappingParser`. A `Parser` subclass that uses neither base gets no default.
- **Location:** `yuio/parse.py:1152-1252` (`Parser`), `1463-1477` (`ValueParser`), `1641-1656` (`MappingParser`).
- **Evidence:**
  ```python
  # ValueParser
  def describe(self) -> str | None:
      return None

  def describe_or_def(self) -> str:
      return self.describe() or f"<{_to_dash_case(self.__class__.__name__)}>"

  def describe_many(self) -> str | tuple[str, ...]:
      return self.describe_or_def()

  def describe_value(self, value: object, /) -> str:
      assert self.assert_type(value)
      return str(value) or "<empty>"
  ```
  ```python
  # Parser
  def _describe_choices(self) -> str | None:
      # Like `describe`, but lists all options without a length limit.
      # `yuio.io` shows it in prompts that have no widget.
      return _describe_options(self.options())
  ```
  `MappingParser` forwards `describe`, `describe_or_def`, `describe_many` to `_inner` but not `describe_value` or
  `options`, so `Map`, `Apply`, `Optional`, `Secret`, and `WithMeta` each restate those two.
- **Raised by:** structural-analyst S1, S2.
- **Confidence:** Verified.
- **Bears on:** S-9, S-10; D-1, D-2

### C-2: `describe`, `describe_or_def`, and `describe_many` carry one value for every leaf; only composites separate them

- **Claim:** For every leaf parser, `describe_many()` equals `describe_or_def()`, and `describe_or_def()` equals
  `describe()` whenever `describe()` is non-empty. The methods separate only in composites: `Tuple.describe_many`
  returns a tuple, and every `CollectionParser` returns the item's name from `describe_many()` while `describe()`
  and `describe_or_def()` return the whole-collection form (`List(Int)` → `<int>[ <int>[ ...]]` versus `<int>`).
  Overrides that restate the same value under all three names: `Seconds` (three copies of `"<seconds>"`),
  `_RefParserImpl` in `git.py` (three returns of one cached string), `WithMeta` (applies `_desc` three times),
  `_EnumBase.describe_many` (byte-identical to the inherited default).
- **Location:** `yuio/parse.py:2426`, `3456-3463`, `5699-5706`; `yuio/git.py:1416-1424`.
- **Evidence:**
  ```python
  # _EnumBase
  def describe_many(self) -> str | tuple[str, ...]:
      return self.describe_or_def()
  ```
  ```python
  # git.py _RefParserImpl
  def describe(self) -> str | None:
      return self._description

  def describe_or_def(self) -> str:
      return self._description

  def describe_many(self) -> str | tuple[str, ...]:
      return self._description
  ```
  Measured outputs (behavioral-analyst): `Str` → `None` / `<str>` / `<str>`; `Enum(C)` → `{1|2|3}` three times;
  `List(Int)` → `<int>[ <int>[ ...]]` / same / `<int>`; `Tuple(Int, Str)` → `<int> <str>` / same /
  `('<int>', '<str>')`.
- **Raised by:** structural-analyst S1, S7; behavioral-analyst measured-outputs table.
- **Confidence:** Verified.
- **Bears on:** S-6, S-9; D-2, D-8

### C-3: `OneOf` writes its description body twice with an 80-character cutoff, and the two fallbacks differ

- **Claim:** `OneOf.describe` and `OneOf.describe_or_def` share a verbatim body; when the joined values reach 80
  characters, `describe` falls back to the inner parser's `describe()` (often `None`) and `describe_or_def` to the
  inner `describe_or_def()` (`<str>`). `OneOf` does not override `describe_many`, which therefore returns the inner
  parser's answer (`<str>`) even for a two-value list.
- **Location:** `yuio/parse.py:5582-5598`.
- **Evidence:**
  ```python
  def describe(self) -> str | None:
      desc = "|".join(self.describe_value(e) for e in self._allowed_values)
      if len(desc) < 80:
          if len(self._allowed_values) > 1:
              desc = f"{{{desc}}}"
          return desc
      else:
          return super().describe()

  def describe_or_def(self) -> str:
      desc = "|".join(self.describe_value(e) for e in self._allowed_values)
      if len(desc) < 80:
          if len(self._allowed_values) > 1:
              desc = f"{{{desc}}}"
          return desc
      else:
          return super().describe_or_def()
  ```
  Measured: `OneOf(Str, ["a","b"])` → `{a|b}` / `{a|b}` / `<str>`; `OneOf(Str, 8 long values)` → `None` / `<str>` /
  `<str>`, while `_describe_choices()` returns the full list. `Enum` and `Literal` have no cutoff.
- **Raised by:** structural-analyst S1; behavioral-analyst B4.
- **Confidence:** Verified.
- **Bears on:** S-2; D-4

### C-4: The "join with `|`, wrap in braces when more than one" rule is written five times, and `Union` parses it back

- **Claim:** The same alternatives-formatting logic appears in `_describe_options`, `_EnumBase.describe`,
  `Path.describe`, and both `OneOf` bodies, with no shared helper. `Union.describe` strips the braces off each
  member's `describe_or_def()` with a string heuristic before re-wrapping.
- **Location:** `yuio/parse.py:786-790`, `2420-2424`, `3517-3521`, `5582-5598`, `4909-4920`.
- **Evidence:**
  ```python
  # Union.describe
  desc = "|".join(
      strip_curly_brackets(parser.describe_or_def()) for parser in self._inner
  )
  ```
  ```python
  # _describe_options
  return f"{{{desc}}}" if len(options) > 1 else desc
  ```
- **Raised by:** structural-analyst S1, S7.
- **Confidence:** Verified.
- **Bears on:** S-1; D-3

### C-5: `_describe_choices` exists because `describe()` is lossy by design, and it is computed from `options()` rather than from the describe family

- **Claim:** The plain-text prompt in `ask` needs the exact, uncapped set of accepted values. `describe()` cannot
  supply it: `OneOf` caps at 80 characters (C-3), `WithMeta` replaces it with `_desc`, and `CollectionParser.describe`
  repeats the item twice. So `_describe_choices` builds its text from `options()` display fields instead. Because
  `Map.options()` runs the user's mapping callback on every option, and `Enum.options()` reads enum docs from source,
  the only caller wraps it in a catch-all. Three overrides exist solely to patch the derivation: `MappingParser`
  prefers its own narrowed `options()`, `Secret` returns `None`, `CollectionParser` lists the item once with a
  `[delim...]` tail.
- **Location:** `yuio/parse.py:780-790`, `1249-1252`, `1650-1656`, `1786-1795`, `3699-3701`, `3872-3879`;
  `yuio/io.py:1559-1565`, `1812-1814`.
- **Evidence:**
  ```python
  # XXX: I don't like that we're building something that should be handled by existing describe_* methods.
  def _describe_options(
      options: _t.Collection[yuio.widget.Option[_t.Any]] | None,
  ) -> str | None:
      if not options:
          return None
      desc = "|".join(
          option.display_text_prefix + option.display_text + option.display_text_suffix
          for option in options
      )
      return f"{{{desc}}}" if len(options) > 1 else desc
  ```
  ```python
  # io.py
  def _try_describe_choices(parser: yuio.parse.Parser[_t.Any]) -> str | None:
      # Listing choices runs caller code (`Map` callbacks); a failure there
      # drops the listing instead of crashing.
      try:
          return parser._describe_choices()
      except Exception:
          return None
  ```
  ```python
  # CollectionParser
  def _describe_choices(self) -> str | None:
      # Unlike `describe`, the item is listed once: the full list is too long
      # to repeat.
      value = self._inner._describe_choices()
      if value is None:
          return None
      return f"{value}[{self._delimiter or ' '}...]"
  ```
  Measured: `Map(Enum, lambda x: 1/0, rev)._describe_choices()` raises `ZeroDivisionError`; the mapped value is
  never read by `_describe_options`.
- **Raised by:** structural-analyst S3; behavioral-analyst B2, B4.
- **Confidence:** Verified.
- **Bears on:** S-3, S-5, S-7, S-8; D-1, D-6, D-7, D-10

### C-6: Callers ask five distinct questions through four public names and one private one

- **Claim:** The in-repo consumers ask: (a) a metavar for one CLI argument, (b) a per-element metavar for a
  multi-valued argument, (c) a rendering of a value, (d) a short hint beside a widget that already shows its own
  options, (e) an exhaustive listing of accepted values for a prompt with no widget. `describe()` returning `None` is
  the "nothing to say" signal for (d); `describe_or_def` invents `<class-name>` for (a).
- **Location:** `yuio/cli.py:1250`, `1508`, `1582`, `1636`, `1694`; `yuio/io.py:1554`, `1593`, `1811`, `1814`,
  `1817`, `1849`; `yuio/parse.py:4894`, `4916`, `4953`.
- **Evidence:**

  | Question | Method | Call sites |
  |---|---|---|
  | (a) metavar, one argument | `describe_or_def()` | `cli.py:1508` (`ParseOneOption`), `cli.py:1636` (`--help=all` alias `--flag='<desc>'`) |
  | (b) metavar, many arguments | `describe_many()` | `cli.py:1582` (`ParseManyOption`), `cli.py:1694` (`CollectOption`) |
  | (c) value rendering | `describe_value(v)` | `cli.py:1250` (default in help), `io.py:1554` (default, result line, skip notice) |
  | (d) widget hint | `describe()` | `io.py:1811`; also `parse.py:4953` as a `Union` completer group label |
  | (e) full choice listing | `_describe_choices()` | `io.py:1814`, via `_try_describe_choices` |
  | internal composition | `describe_or_def()` | `Tuple`, `CollectionParser`, `Union` building child text; `Union._make_error` (`parse.py:4894`) |

  ```python
  # io.py ask()
  if not input_description:
      if use_widget:
          input_description = parser.describe()
      else:
          # A plain prompt has no widget to show the choices in.
          input_description = _try_describe_choices(parser) or parser.describe()
  ```
  `ParseManyOption` calls both `describe_many()` (metavar) and `describe_or_def()` (alias line) on one parser.
- **Raised by:** structural-analyst S4; behavioral-analyst B1.
- **Confidence:** Verified.
- **Bears on:** S-8, S-9; D-1, D-11

### C-7: The `describe_many` tuple form is produced only by `Tuple`, consumed by `nth_metavar`, and collapsed by `WithMeta`

- **Claim:** `describe_many` is typed `str | tuple[str, ...]`. Only `Tuple` returns a tuple; `Dict` and any
  collection over a `Tuple` get the joined string instead. `cli.py` consumes a tuple through `nth_metavar`, which
  clamps to the last element past the tuple's length. `WithMeta` with a `desc` replaces the whole tuple by one string.
  The docstring's promised `RuntimeError` for non-collection parsers is raised nowhere.
- **Location:** `yuio/parse.py:1181-1198`, `4466-4467`, `5705-5706`; `yuio/cli.py:830`, `1172-1186`, `2154`, `2186`.
- **Evidence:**
  ```python
  # Tuple
  def describe_many(self) -> str | tuple[str, ...]:
      return tuple(parser.describe_or_def() for parser in self._inner)
  ```
  ```python
  # cli.py
  def nth_metavar(self, n: int) -> str:
      if not self.metavar:
          return "<argument>"
      if isinstance(self.metavar, tuple):
          if n >= len(self.metavar):
              return self.metavar[-1]
          else:
              return self.metavar[n]
      else:
          return self.metavar
  ```
  Pinned: `test/test_parse.py:2809`, `2819`, `2829` assert `("<int>",)`, `("<int>", "<str>")`,
  `("<int>", "<str>", "{yes|no}")`; `test_parse.py:3170` asserts `WithMeta(...).describe_many() == "desc"`. The
  metavar is also serialized into shell completion data unchanged (`cli.py:2154`, `2186`).
- **Raised by:** structural-analyst S6; behavioral-analyst B5.
- **Confidence:** Verified.
- **Bears on:** S-10; D-2

### C-8: The "guaranteed non-empty" contract of `describe_or_def` is violated by empty choice sets, and `or` fall-throughs hide it

- **Claim:** An empty `OneOf` or empty `Enum` returns `""` from `describe()` and `describe_or_def()`. `nth_metavar`
  treats `""` as no metavar and prints `<argument>`; `ask` treats it as falsy and falls through. `WithMeta` uses `or`,
  so `desc=""` and `desc=None` both mean "no override".
- **Location:** `yuio/parse.py:2419-2424`, `5582-5598`, `5699-5706`; `yuio/cli.py:1178`.
- **Evidence:** Measured by the orchestrator: `OneOf(Literal("a","b"), []).describe_or_def()` → `''`.
  ```python
  # WithMeta
  def describe_or_def(self) -> str:
      return self._desc or self._inner.describe_or_def()
  ```
  Pinned oddity: `test_io.py` `test_a_collection_of_a_narrowed_away_parser_lists_none_of_them` asserts the prompt
  `"> Where? ([ [ ...]]) ..."`, which is `CollectionParser.describe` composed over an empty inner description.
- **Raised by:** behavioral-analyst B3. Verified by orchestrator.
- **Confidence:** Verified.
- **Bears on:** S-1, S-2; D-4, D-18, D-19

### C-9: `Secret`'s `_describe_choices` override is bypassed for short lists; the values show in the plain prompt and in CLI help

- **Claim:** `Secret._describe_choices` returns `None` with the comment "Never list a secret's values", but
  `Secret.describe()` and `describe_or_def()` forward to the inner parser through `MappingParser`. The plain prompt's
  `_try_describe_choices(parser) or parser.describe()` and the CLI metavar both therefore list a short fixed set. The
  one secret test uses a list past the 80-character cutoff, where `describe()` happens to be `None`.
- **Location:** `yuio/parse.py:3699-3701`, `1641-1648`; `yuio/io.py:1814`; `test/test_io.py` ~5170
  (`test_a_secret_prompt_names_none_of_its_values`).
- **Evidence:** Measured by the orchestrator: `Secret(OneOf(Str(), ["a","b"]))` → `_describe_choices()` `None`,
  `describe()` `{a|b}`, `describe_or_def()` `{a|b}`.
  ```python
  # Secret
  def _describe_choices(self) -> str | None:
      # Never list a secret's values.
      return None
  ```
- **Raised by:** behavioral-analyst B7. Verified by orchestrator.
- **Confidence:** Verified.
- **Bears on:** S-4; D-5

### C-10: Exception handling differs per method and per caller

- **Claim:** `describe_value` raises `TypeError` by contract; `io.py` catches it and falls back to `str(value)`,
  `cli.py` catches it and falls back to `ctx.repr(value)`. `_describe_choices` is wrapped in `except Exception`.
  `describe`, `describe_or_def`, `describe_many` are unguarded at every call site, including CLI option construction.
  `OneOf.describe` calls `describe_value` per allowed value and can raise `TypeError` itself.
- **Location:** `yuio/io.py:1551-1565`; `yuio/cli.py:1240-1254`; `yuio/parse.py:4923-4932`, `5583`.
- **Evidence:**
  ```python
  # io.py
  try:
      return parser.describe_value(value)
  except TypeError:
      return str(value)
  ```
  ```python
  # cli.py
  try:
      return ctx.hl(self.parser.describe_value(self.default)).with_base_color(
          ctx.get_color("code")
      )
  except TypeError:
      return ctx.repr(self.default)
  ```
  `test_io.py` `test_a_failing_value_mapping_falls_back_to_the_description` pins the catch-all: a `Map` whose
  callback raises still gets `({us-east|eu-west})` from `describe()`.
- **Raised by:** behavioral-analyst B2.
- **Confidence:** Verified.
- **Bears on:** S-8; D-10

### C-11: Tests pin the trio per parser and the plain-prompt listing format; no golden file pins CLI help

- **Claim:** `test/test_parse.py` asserts `describe()`, `describe_or_def()`, `describe_many()` as a trio for nearly
  every parser class (141 lines mention describe), and `describe_value` for about forty values. `test_io.py`
  `TestPlainPromptChoices` pins the exact plain-prompt strings, including `{a|b|c}[,...]` for a delimited
  collection, `{...|<str>}` for a free-form union member, and `({us-east|eu-west})` for a `WithMeta`-wrapped
  parser. `test_git.py` and `test_config.py` pin the trio for ref parsers and `ConfigParser`. No regression golden
  file holds rendered help.
- **Location:** `test/test_parse.py` (e.g. 303-306, 580-584, 2807-2829, 3168-3170, 3239-3242); `test/test_io.py`
  4978-5300; `test/test_git.py:724-727`, `790-793`; `test/test_config.py:1403-1405`; `test/regression_data/`.
- **Evidence:**
  ```python
  assert parser.describe() == "{yes|no}"
  assert parser.describe_or_def() == "{yes|no}"
  assert parser.describe_many() == "{yes|no}"
  assert parser.describe_value(True) == "yes"
  ```
  ```python
  assert ostream.getvalue() == "> Where? ({us-east|eu-west}) "   # WithMeta(Literal(...), desc="a region")
  ```
- **Raised by:** structural-analyst S6; behavioral-analyst B6.
- **Confidence:** Verified.
- **Bears on:** every S entry; Unit sequencing; D-14, D-17, D-18

### C-12: Docstrings assign each method one surface, and the code uses them elsewhere

- **Claim:** `describe` is documented as "used to describe expected input in widgets"; `describe_or_def` and
  `describe_many` "in CLI help"; `describe_value` "in error messages, and to describe returned input in widgets".
  In practice `describe` also feeds the plain prompt and `Union` completer labels, and `describe_or_def` feeds the
  `--help=all` alias, `Union` error messages, and child composition in `Tuple`, `CollectionParser`, and `Union`.
  The public docs list the four methods as `automethod` entries and the parsers guide shows `describe_value` only.
- **Location:** `yuio/parse.py:1152-1218`, `260-266`; `docs/source/by_example/parsers.rst:426`, `447`.
- **Evidence:**
  ```python
  @abc.abstractmethod
  def describe_many(self) -> str | tuple[str, ...]:
      """
      Return a human-readable description of a container element.

      Used to describe expected input in CLI help.
      ...
      :raises:
          :class:`RuntimeError` if trying to call this method on a parser
          that doesn't supports parsing collections of objects.
      """
  ```
- **Raised by:** behavioral-analyst B9; structural-analyst S4.
- **Confidence:** Verified.
- **Bears on:** S-9, S-10; D-9

### C-13: No in-tree parser sets an option display prefix or suffix

- **Claim:** `yuio.widget.Option.display_text_prefix` and `display_text_suffix` default to `""`, and the only
  non-widget reader is `_describe_options`. `Enum.options()` sets `display_text` and `comment` only; `Map.options()`
  replaces `value` only. So for every bundled parser the choice listing and `describe()` agree on text.
- **Location:** `yuio/widget.py:3403-3411`; `yuio/parse.py:786-790`, `2433-2451`, `1786-1795`.
- **Evidence:** `grep -n "display_text_prefix\|display_text_suffix" yuio/*.py` outside `widget.py` hits
  `parse.py:787` and two docstring references in `theme.py` only.
- **Raised by:** structural-analyst S5 (left unverified); verified by orchestrator.
- **Confidence:** Verified.
- **Bears on:** S-7; D-1

### C-14: `_describe_choices` is private by name and a cross-module, cross-instance contract in practice

- **Claim:** `yuio/io.py` calls `parser._describe_choices()` on any parser it is handed, including third-party ones,
  and `MappingParser` and `CollectionParser` call `self._inner._describe_choices()`. A third-party `Parser` subclass
  that neither extends `ValueParser` nor `MappingParser` still inherits the base implementation, so the contract is
  silently part of the public surface.
- **Location:** `yuio/io.py:1563`; `yuio/parse.py:1654`, `3875`.
- **Evidence:**
  ```python
  # MappingParser
  def _describe_choices(self) -> str | None:
      options = self.options()
      if options is None:
          # Inner parser may still list choices (e.g. a collection of them).
          return self._inner._describe_choices()
      # A wrapper that narrows options (e.g. `OneOf`) lists what's left.
      return _describe_options(options)
  ```
- **Raised by:** structural-analyst S7.
- **Confidence:** Verified.
- **Bears on:** S-7; D-1

### C-15: Describe results are recomputed per call; the CLI captures them once at option construction

- **Claim:** No base mechanism memoizes descriptions. `_RefParserImpl` caches one class-name-derived string. The CLI
  evaluates `describe_or_def()`/`describe_many()` once in the option constructor and stores the result as `metavar`.
  `ask` wraps a parser in `Optional` before describing it when `default_interactive` is `None`.
- **Location:** `yuio/git.py:1411-1414`; `yuio/cli.py:1508`, `1582`, `1694`; `yuio/io.py:1801-1802`.
- **Evidence:**
  ```python
  if default_interactive is None and not yuio.parse._is_optional_parser(parser):
      parser = yuio.parse.Optional(parser)
  ```
- **Raised by:** behavioral-analyst B8.
- **Confidence:** Verified.
- **Bears on:** Risks (Unit 5 blast radius)

## Findings No Agent Could Audit

- End-to-end rendered CLI help and live `ask()` prompts were not executed by either analyst; every "what the user
  sees" claim is derived from measured parser outputs plus the caller code. The `TestPlainPromptChoices` suite in
  `test_io.py` does drive `ask()` and pins the prompt strings, so the plain-prompt claims rest on those tests.
- Third-party parsers outside this repository: whether any override the trio, rely on the `describe_many` tuple
  form, or set option prefixes. Nothing in the repo can answer this; the operator's direction of travel ("free to
  change, no shims") settles how it is treated.
