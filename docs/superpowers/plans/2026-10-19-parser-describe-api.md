# Parser Describe API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the four string-returning `describe*` methods and the private `_describe_choices` channel on `yuio.parse.Parser` with one `describe()` that returns a description tree from a new `yuio.desc` module, which every surface renders, truncates, and wraps itself.

**Architecture:** `yuio/desc.py` holds five frozen dataclass nodes (`Metavar`, `Text`, `Choice`, `List`, `Tuple`) under a `Desc` base that renders plain and colorized (single-line and multiline), truncates by whole values, and knows whether a prompt may skip it. Parsers build nodes; `yuio/cli.py` stores them as metavars and derives per-element metavars from their structure; `yuio/io.py`'s `ask` skips discardable nodes, truncates the widget hint, and lays a long plain-prompt hint out one value per line. The change lands in seven green steps so the secret leak and the `OneOf` cutoff never overlap.

**Tech Stack:** Python >=3.10, `dataclasses`, `yuio.string.ReprContext` / `ColorizedString`, pytest (`poe test`), ruff + file-header check (`poe lint`), pyright strict (`tox -e type-pyright`), Sphinx (`poe doc`).

**Spec:** `docs/plans/parser-describe-api/change-plan.md`, with `docs/plans/parser-describe-api/artifacts/change-decision-log.md` (D-N) and `docs/plans/parser-describe-api/artifacts/current-state-findings.md` (C-N). Line numbers below are from the working tree at `b5e2b75`; read the current code before editing.

## Global Constraints

- Every new `.py` file starts with the six-line yuio header that `yuio/complete.py` starts with (`# Yuio project, MIT license.` ... `just keep this copyright line please :3`); `poe lint` fails without it.
- Node names inside `yuio/parse.py` are always module-qualified (`yuio.desc.List`, `yuio.desc.Tuple`), because `List` and `Tuple` are parsers in that module.
- Nodes are never tested for truthiness; emptiness is checked on the raw string or tuple before `Desc.of`, or on `str(node)`.
- `ColorizedString +=` does not accept a node; use `str(node)` or `ctx.str(node)`.
- Colors: `hl/metavar:sh-usage` for metavars, choice values, and `Text`; `hl/punct:sh-usage` for braces, bars, list brackets, `...`, and delimiters (D-20).
- `truncate` counts characters with `len` on the plain form (D-22). The one cap value is 50 (D-13).
- The multiline indent unit is two spaces per nesting level, the separator is ` |` at line end (D-25).
- Comments follow CLAUDE.md: implementation detail in comments, nothing about history; cut anything obvious.
- Each task ends with `poe test`, `poe lint`, and `tox -e type-pyright` green, then a commit.

## Review Focus

- A user-supplied metavar with spaces or several placeholders (`metavar="<a> <b>"`, `"user name"`) must render through `Text` exactly as `_format_metavar` rendered it, with no no-wrap region. Test added to Task 6.
- `WithMeta(desc="")` must behave as no label (forward to the inner parser), as `self._desc or ...` does today. Test added to Task 8.
- A `Choice` value that itself contains `|`, `{`, or a space (a `OneOf` over values such as `"a|b"` or `"us east"`) must render literally and stay one no-wrap token. Test added to Task 1.
- At a plain prompt with no known terminal width (`ctx.width is None`) the hint must stay inline, never multiline. Test added to Task 13.
- A many-valued option whose node is neither `List` nor `Tuple` (a `Union(List(Int()), Str())` field, a `WithMeta(desc=...)` over a list) must get the whole node as its per-element metavar, with no exception. Test added to Task 6.

---

### Task 1: `yuio.desc` nodes, plain form, `Desc.of`, `is_discardable`

**Files:**
- Create: `yuio/desc.py`
- Create: `test/test_desc.py`
- Create: `docs/source/main_api/desc.rst` (mirror `docs/source/main_api/secret.rst`; add to the toctree in `docs/source/main_api/index.rst`)

**Interfaces:**
- Produces:
  ```python
  class Desc(abc.ABC):
      __slots__ = ()
      def __str__(self) -> str: ...
      def is_discardable(self) -> bool: ...          # base: False
      @staticmethod
      def of(value: str | Desc, /) -> Desc: ...

  @dataclass(frozen=True, slots=True)
  class Metavar(Desc):
      name: str
      discardable: bool = dataclasses.field(default=False, kw_only=True)
  @dataclass(frozen=True, slots=True)
  class Text(Desc):   text: str
  @dataclass(frozen=True, slots=True)
  class Choice(Desc): items: tuple[str | Desc, ...]     # __post_init__ flattens nested Choice
  @dataclass(frozen=True, slots=True)
  class List(Desc):   item: Desc; delimiter: str | None
  @dataclass(frozen=True, slots=True)
  class Tuple(Desc):  items: tuple[Desc, ...]; delimiter: str
  ```
  `Desc.of`: a `Desc` is returned as is; a string matching `^<[^<>]+>$` becomes `Metavar(value[1:-1])`; any other string becomes `Text(value)`.

- [ ] **Step 1: Write the failing tests**

```python
# test/test_desc.py
import pytest
from yuio.desc import Choice, Desc, List, Metavar, Text, Tuple

@pytest.mark.parametrize(
    "node, plain, discardable",
    [
        (Metavar("int", discardable=True), "<int>", True),
        (Metavar("commit"), "<commit>", False),
        (Text("a region"), "a region", False),
        (Text(""), "", False),
        (Choice(()), "{}", True),
        (Choice(("a",)), "a", False),
        (Choice(("a", "b")), "{a|b}", False),
        (Choice((Metavar("int"), "a", "b", Metavar("str"))), "{<int>|a|b|<str>}", False),
        (Choice((Choice(("a", "b")), Metavar("str"))), "{a|b|<str>}", False),
        (Choice((Choice(()), Metavar("str"))), "<str>", False),
        (Choice((List(Choice(("a", "b")), None), Metavar("str"))), "{{a|b}[ ...]|<str>}", False),
        (Choice(("a|b", "us east")), "{a|b|us east}", False),
        (List(Choice(("a", "b", "c")), ","), "{a|b|c}[,...]", False),
        (List(Metavar("int"), None), "<int>[ ...]", False),
        (Tuple((Metavar("int"), Metavar("str")), " "), "<int> <str>", False),
        (Tuple((Metavar("int"),), " "), "<int>", False),
    ],
)
def test_plain_form_and_discardable(node: Desc, plain: str, discardable: bool):
    assert str(node) == plain
    assert node.is_discardable() is discardable

def test_nested_choice_flattens_at_construction():
    assert Choice((Choice(("a", "b")), Metavar("str"))) == Choice(("a", "b", Metavar("str")))
    assert Choice((Metavar("int"), Choice((Choice(("a",)), "b")))) == Choice((Metavar("int"), "a", "b"))

@pytest.mark.parametrize(
    "value, expected",
    [("<shell>", Metavar("shell")), ("<*.toml>", Metavar("*.toml")), ("a region", Text("a region")),
     ("", Text("")), ("<a> <b>", Text("<a> <b>")), ("<>", Text("<>"))],
)
def test_of_parses_metavar_spelling(value: str, expected: Desc):
    assert Desc.of(value) == expected
    assert not Desc.of(value).is_discardable()

def test_of_returns_a_node_as_is():
    node = Metavar("int", discardable=True)
    assert Desc.of(node) is node
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_desc.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'yuio.desc'`

- [ ] **Step 3: Implement the nodes in `yuio/desc.py`**

File header first, then a module docstring that lists the five classes with `.. autoclass::` entries (follow `yuio/secret.py`'s docstring style). `Choice.__post_init__` replaces every `Choice` item by its items, recursively, via `object.__setattr__` because the dataclass is frozen. `__str__` is the plain single-line form from the table above: `Choice` with one item renders that item bare, with none renders `{}`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_desc.py -v`
Expected: PASS

- [ ] **Step 5: Add the docs page and build**

Create `docs/source/main_api/desc.rst` with `.. automodule:: yuio.desc` in the same shape as `secret.rst`, add it to the toctree in `docs/source/main_api/index.rst`.
Run: `poe doc`
Expected: build succeeds with no warning naming `yuio.desc`.

- [ ] **Step 6: Lint, type-check, commit**

Run: `poe lint && tox -e type-pyright`
Expected: both clean.

```bash
git add yuio/desc.py test/test_desc.py docs/source/main_api/desc.rst docs/source/main_api/index.rst
git commit -m "Add yuio.desc: a description tree for parsers"
```

---

### Task 2: Single-line colorized rendering with no-wrap values

**Files:**
- Modify: `yuio/desc.py`
- Test: `test/test_desc.py`

**Interfaces:**
- Produces: `Desc.__colorized_str__(self, ctx: yuio.string.ReprContext, /) -> yuio.string.ColorizedString`, so `ctx.str(node)`, `yuio.string.colorize("%s", node, ctx=ctx)`, and `%s` in messages render a node.
- Consumes: `ctx.get_color("hl/metavar:sh-usage")`, `ctx.get_color("hl/punct:sh-usage")`, `yuio.string.NO_WRAP_START` / `NO_WRAP_END`, `ColorizedString.start_no_wrap()` / `end_no_wrap()`.

- [ ] **Step 1: Write the failing tests**

```python
import yuio.string
from yuio.string import NO_WRAP_END, NO_WRAP_START

@pytest.fixture
def ctx() -> yuio.string.ReprContext:
    return yuio.string.ReprContext.make_dummy()

def _texts(rendered: yuio.string.ColorizedString) -> str:
    return "".join(p for p in rendered if isinstance(p, str))

@pytest.mark.parametrize("node", [<every node from test_plain_form_and_discardable>])
def test_colorized_text_equals_plain(node: Desc, ctx: yuio.string.ReprContext):
    assert _texts(ctx.str(node)) == str(node)

def test_metavar_is_one_nowrap_token_in_metavar_color(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Metavar("int")))
    assert parts.index(NO_WRAP_START) < parts.index("<int>") < parts.index(NO_WRAP_END)
    assert ctx.get_color("hl/metavar:sh-usage") in parts

def test_choice_values_are_nowrap_and_punctuation_is_punct_colored(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Choice(("us-east", "eu-west"))))
    assert parts.count(NO_WRAP_START) == 2
    assert ctx.get_color("hl/punct:sh-usage") in parts
    assert "|" in parts and "{" in parts and "}" in parts

def test_text_keeps_the_legacy_split_and_wraps_freely(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Text("YYYY-MM-DD[ HH:MM:SS]")))
    assert NO_WRAP_START not in parts
    assert "[ " in parts  # punctuation run, punct colored
    assert parts[parts.index("[ ") - 1] == ctx.get_color("hl/punct:sh-usage")

def test_a_wrapped_choice_breaks_only_at_bars(ctx: yuio.string.ReprContext):
    lines = ctx.str(Choice(("us-west-2", "us-east-1", "eu-west-1"))).wrap(14)
    assert [str(line) for line in lines] == ["{us-west-2|", "us-east-1|", "eu-west-1}"]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_desc.py -k "colorized or nowrap or punct or legacy or wrapped" -v`
Expected: FAIL (the dummy context falls back to `str()` / `repr()` output without `__colorized_str__`, so part lists differ)

- [ ] **Step 3: Implement `__colorized_str__` on each node**

`Text` reproduces `yuio/cli.py:3300-3314` (`_format_metavar`) verbatim: split on `((?:[{}()[\]\\;!&|]|\s)+)`, alternating metavar and punct colors, no no-wrap markers. `Metavar` and each literal `Choice` value: metavar color, `start_no_wrap()`, text, `end_no_wrap()`. Structural characters in punct color. Nested nodes render recursively. The exact wrap expectation in the last test may need a `|` placed so that the break falls after it; adjust the expected list only if the wrapper puts the bar on the next line, and record which.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_desc.py -v`
Expected: PASS

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/desc.py test/test_desc.py
git commit -m "Render description nodes colorized with no-wrap values"
```

---

### Task 3: `truncate`

**Files:**
- Modify: `yuio/desc.py`
- Test: `test/test_desc.py`

**Interfaces:**
- Produces: `Desc.truncate(self, width: int, /) -> Desc` per D-22.

- [ ] **Step 1: Write the failing tests**

```python
REGIONS = tuple(f"region-{i:02}" for i in range(10))

@pytest.mark.parametrize(
    "node, width, expected",
    [
        (Metavar("int"), 5, Metavar("int")),                                  # fits exactly
        (Metavar("region-00"), 8, Text("<region…")),
        (Text("YYYY-MM-DD[ HH:MM:SS]"), 12, Text("YYYY-MM-DD[…")),
        (Choice(("a", "b")), 5, Choice(("a", "b"))),
        (Choice(("a", "b")), 4, Choice(("a", "…"))),
        (Choice(("a", "b")), 2, Choice(("…",))),
        (List(Choice(REGIONS), None), 50,
         List(Choice(REGIONS[:4] + ("…",)), None)),
        (Tuple((Metavar("int"), Metavar("str"), Metavar("bool")), " "), 12,
         Tuple((Metavar("int"), Text("…")), " ")),
    ],
)
def test_truncate(node: Desc, width: int, expected: Desc):
    assert node.truncate(width) == expected

def test_truncated_list_renders_the_worked_example():
    assert str(List(Choice(REGIONS), None).truncate(50)) == "{region-00|region-01|region-02|region-03|…}[ ...]"
    assert len(str(List(Choice(REGIONS), None).truncate(50))) == 49
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_desc.py -k truncate -v`
Expected: FAIL with `AttributeError: ... has no attribute 'truncate'`

- [ ] **Step 3: Implement `truncate` on each node**

Rules from D-22: a node whose `len(str(node)) <= width` is returned as is; `Metavar`/`Text` → `Text(str(node)[:width - 1] + "…")`; `Choice` → longest item prefix such that `Choice(prefix + ("…",))` fits, else `Choice(("…",))`; `List` → `List(item.truncate(width - len(tail)), delimiter)` with the tail `[<delim>...]` kept whole; `Tuple` → longest prefix such that `Tuple(prefix + (Text("…"),), delimiter)` fits. Best effort below the minimal form.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_desc.py -v`
Expected: PASS

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/desc.py test/test_desc.py
git commit -m "Truncate description nodes by whole values"
```

---

### Task 4: Multiline rendering

**Files:**
- Modify: `yuio/desc.py`
- Test: `test/test_desc.py`

**Interfaces:**
- Produces: `__colorized_str__` honours `ctx.multiline` and `ctx.width` per D-25.
- Consumes: `ctx.with_settings(multiline=True, width=N)` (`yuio/string.py:2435`), `ctx.multiline`, `ctx.width`.

- [ ] **Step 1: Write the failing tests**

```python
MULTILINE_REGIONS = (
    "{\n"
    + "".join(f"  {r} |\n" for r in REGIONS[:-1])
    + f"  {REGIONS[-1]}\n"
    + "}"
)

def test_multiline_choice_breaks_one_value_per_line(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=True, width=30):
        assert str(ctx.str(Choice(REGIONS))) == MULTILINE_REGIONS

def test_multiline_list_appends_its_tail_to_the_last_line(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=True, width=30):
        assert str(ctx.str(List(Choice(REGIONS), None))) == MULTILINE_REGIONS + "[ ...]"

def test_multiline_choice_that_fits_stays_on_one_line(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=True, width=30):
        assert str(ctx.str(Choice(("a", "b")))) == "{a|b}"

def test_multiline_nested_choice_indents_one_level_deeper(ctx: yuio.string.ReprContext):
    node = Tuple((Choice(REGIONS), Metavar("int")), " ")
    with ctx.with_settings(multiline=True, width=30):
        rendered = str(ctx.str(node))
    assert rendered.startswith("{\n  region-00 |\n")
    assert rendered.endswith("\n} <int>")

def test_multiline_is_off_without_a_width(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=True, width=None):
        assert str(ctx.str(Choice(REGIONS))) == str(Choice(REGIONS))
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_desc.py -k multiline -v`
Expected: FAIL (single-line output)

- [ ] **Step 3: Implement the multiline branch**

In `Choice.__colorized_str__`: when `ctx.multiline` and `ctx.width is not None` and `len(str(self)) > ctx.width`, emit `{`, newline, each item at the current indent plus two spaces (rendered recursively, so a nested node compares its own width against `ctx.width` minus its indent), ` |` after every item but the last, newline, `}` at the current indent. Carry the indent as an argument of a private `_render(ctx, indent)` that `__colorized_str__` calls with 0. `List` appends `[<delim>...]` after the item's output; `Tuple` joins items with its delimiter on the line where the previous item ended. `Metavar` and `Text` ignore the flag.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_desc.py -v`
Expected: PASS

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/desc.py test/test_desc.py
git commit -m "Render long choices one value per line in multiline mode"
```

---

### Task 5: Per-element metavars from a node

**Files:**
- Modify: `yuio/cli.py` (new private function near `_format_metavar`, `cli.py:3300`)
- Test: `test/test_cli.py`

**Interfaces:**
- Produces: `yuio.cli._element_metavars(desc: yuio.desc.Desc, nargs: str | int) -> yuio.desc.Desc | tuple[yuio.desc.Desc, ...]`: for `"+"` or `"*"`, a `List` node's `item`, otherwise the node; for an `int`, a `Tuple` node's `items`, otherwise the node.

- [ ] **Step 1: Write the failing tests**

```python
from yuio.desc import Choice, List, Metavar, Text, Tuple
from yuio.cli import _element_metavars

@pytest.mark.parametrize(
    "desc, nargs, expected",
    [
        (List(Metavar("int"), None), "+", Metavar("int")),
        (List(Tuple((Metavar("str"), Metavar("int")), ":"), " "), "+", Tuple((Metavar("str"), Metavar("int")), ":")),
        (Tuple((Metavar("int"), Metavar("str")), " "), 2, (Metavar("int"), Metavar("str"))),
        (Text("desc"), 2, Text("desc")),
        (Metavar("secret", discardable=True), "+", Metavar("secret", discardable=True)),
        (Choice((List(Metavar("int"), None), Metavar("str"))), "+", Choice((List(Metavar("int"), None), Metavar("str")))),
    ],
)
def test_element_metavars(desc, nargs, expected):
    assert _element_metavars(desc, nargs) == expected
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_cli.py -k element_metavars -v`
Expected: FAIL with `ImportError: cannot import name '_element_metavars'`

- [ ] **Step 3: Implement `_element_metavars` in `yuio/cli.py`**

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_cli.py -k element_metavars -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add yuio/cli.py test/test_cli.py
git commit -m "Derive per-element metavars from a description node"
```

---

### Task 6: The CLI stores nodes; `_format_metavar` goes

**Files:**
- Modify: `yuio/cli.py` — `Option.metavar` (`:830`), `nth_metavar` (`:1172-1186`), `_BoundOption.nth_metavar` (`:2538`), `Option.format_metavar` (`:1024-1070`), the usage renderer (`:1438-1450` stays; `:3529` subcommand metavar), `_HelpArg` (`:3581`), the `--help=all` alias line (`:1636`), `Argument.metavar` fills (`:2888`, `:2904`, `:2927`), `_make_flag` calls (`:2999`, `:3004`), error messages (`:3069`, `:3086`), serializer calls (`:2154`, `:2186`), `ParseOneOption` (`:1508`), `ParseManyOption` (`:1582`), `CollectOption` (`:1694`); delete `_format_metavar` (`:3300-3314`)
- Modify: `yuio/complete.py` — `_OptionSerializer` annotations (`:1160`, `:1370`, `:1388`)
- Test: `test/test_cli.py`

**Interfaces:**
- Produces:
  ```python
  class Option:
      metavar: str | yuio.desc.Desc | tuple[str | yuio.desc.Desc, ...]
      def nth_metavar(self, n: int) -> yuio.desc.Desc: ...
  ```
  `nth_metavar`: if `not self.metavar` (raw check, before wrapping) → `Metavar("argument")`; a tuple is indexed and clamped to its last entry as today; the entry goes through `Desc.of`. Colorized render sites call `ctx.str(node)` (and `ctx.str(Desc.of(cmd.metavar))` for `Command.metavar`, which stays `str`). Plain sites (`Argument.metavar`, `_make_flag`, the two error messages, the serializer calls) use `str(...)`. `ParseOneOption` stores `parser.describe_or_def()` for now (Task 8 switches it); `ParseManyOption` and `CollectOption` store `_element_metavars(Desc.of(parser.describe_many()), nargs)` when `describe_many()` returns a string, and `tuple(Desc.of(m) for m in ...)` when it returns a tuple, for now.
- Consumes: Task 5's `_element_metavars`.

- [ ] **Step 1: Write the failing tests**

```python
import yuio.cli, yuio.string
from yuio.desc import Desc, Metavar, Text

@pytest.mark.parametrize(
    "metavar, n, expected",
    [("", 0, Metavar("argument")), ((), 0, Metavar("argument")), (("", "<x>"), 1, Metavar("x")),
     (("", "<x>"), 0, Text("")), ("<n>", 0, Metavar("n")), (Text(""), 0, Text("")),
     (("<a>", "<b>"), 5, Metavar("b"))],
)
def test_nth_metavar_wraps_and_clamps(metavar, n, expected):
    opt = int_option()          # the helper at the top of this file; Option is a mutable dataclass
    opt.metavar = metavar
    assert opt.nth_metavar(n) == expected

LEGACY_PARTS = <paste: list(_format_metavar("<a> <b>", ReprContext.make_dummy())) captured before deletion>

def test_a_string_metavar_renders_as_the_legacy_colorizer_did():
    ctx = yuio.string.ReprContext.make_dummy()
    opt = int_option()
    opt.metavar = "<a> <b>"
    parts = list(opt.format_metavar(ctx))
    assert "".join(p for p in parts if isinstance(p, str)) == " <a> <b>"
    assert yuio.string.NO_WRAP_START not in parts
    assert parts[parts.index("<a>") - 1 :] == LEGACY_PARTS[LEGACY_PARTS.index("<a>") - 1 :]

def test_many_valued_option_over_a_union_keeps_the_whole_node():
    opt = yuio.cli.ParseManyOption(
        flags=["--xs"], dest="xs",
        parser=yuio.parse.Union(yuio.parse.List(yuio.parse.Int()), yuio.parse.Str()),
    )
    assert isinstance(opt.nth_metavar(0), Desc)
```

Before deleting `_format_metavar`, run `list(_format_metavar("<a> <b>", yuio.string.ReprContext.make_dummy()))` once and paste the result as `LEGACY_PARTS`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_cli.py -k "nth_metavar or legacy_colorizer or whole_node" -v`
Expected: FAIL (`nth_metavar` returns `str`)

- [ ] **Step 3: Make the edits listed under Files**

- [ ] **Step 4: Run the whole suite**

Run: `poe test`
Expected: PASS, including `test/regression_data/completers/test_fish.yml` (the fish completer test, if `fish` is installed) and every `test_app.py` help rendering.

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/cli.py yuio/complete.py test/test_cli.py
git commit -m "Store description nodes as CLI metavars and drop the regex colorizer"
```

---

### Task 7: `ask` and `Union.completer` accept nodes

**Files:**
- Modify: `yuio/io.py` — `ask` hint resolution (`:1809-1817`), the plain-prompt append (`:1863-1866`)
- Modify: `yuio/parse.py` — `Union.completer` (`:4950-4960`)
- Test: `test/test_io.py` (no new tests; the existing prompt strings are the check)

**Interfaces:**
- Produces: `ask` passes `str(Desc.of(x))` wherever it passed `x` before, for both branches, and only when `x` is non-empty; `Union.completer` labels a group with `None if d is None else str(Desc.of(d))`.

- [ ] **Step 1: Make the edits**

Both branches of the hint resolution in `ask` wrap the parser's answer: `hint = parser.describe()` (or the `_try_describe_choices(...) or parser.describe()` fall-through) → `input_description = None if not hint else str(Desc.of(hint))`. No discard check, no truncation yet.

- [ ] **Step 2: Run the suite**

Run: `poe test`
Expected: PASS with no test change.

- [ ] **Step 3: Lint, type-check, commit**

```bash
git add yuio/io.py yuio/parse.py
git commit -m "Let ask and Union.completer accept description nodes"
```

---

### Task 8: Parsers return nodes from one method

**Files:**
- Modify: `yuio/parse.py` — `Parser.describe` (`:1152`), delete `Parser.describe_or_def` (`:1167`) and `Parser.describe_many` (`:1181`) and every override of them; `ValueParser` (`:1463-1470`); `MappingParser` (`:1641-1648`); `Bool` (`:2277`); `_EnumBase` (`:2419-2427`); `DateTime`/`Date`/`Time`/`TimeDelta` (`:3114`, `:3187`, `:3255`, `:3402`); `Seconds` (`:3456-3463`); `Path` (`:3516`); `CollectionParser` (`:3853-3860`); `Tuple` (`:4461-4467`); `Union` (`:4894`, `:4905-4920`, delete `strip_curly_brackets`); `OneOf` (`:5582-5598`); `WithMeta` (`:5699-5706`); the module docstring `automethod` list (`:260-266`)
- Modify: `yuio/git.py` — `_RefParserImpl` (`:1411-1424`)
- Modify: `yuio/cli.py` — `ParseOneOption` stores `parser.describe()`; `ParseManyOption` and `CollectOption` store `_element_metavars(parser.describe(), nargs)`
- Modify: `yuio/io.py` — `ask` skips a discardable node: `node = parser.describe(); hint = None if node.is_discardable() else str(node)` on both branches (the plain branch keeps its `_try_describe_choices(...) or` fall-through in front until Task 12)
- Test: `test/test_parse.py`, `test/test_git.py`, `test/test_config.py`

**Interfaces:**
- Produces:
  ```python
  class Parser:
      @abc.abstractmethod
      def describe(self) -> yuio.desc.Desc: ...
  class ValueParser:
      def describe(self) -> yuio.desc.Desc:           # Metavar(_to_dash_case(cls.__name__), discardable=True)
  class MappingParser:
      def describe(self) -> yuio.desc.Desc:           # self._inner.describe()
  ```
  Overrides: `Bool` → `Choice(("yes", "no"))`; `_EnumBase` → `Choice(tuple(names))`; `DateTime` and friends → `Text(<their format string>)`; `Seconds` → `Metavar("seconds")`; `Path` → `Choice(tuple(Metavar(f"*{e}") ...))` when extensions are set, else `super().describe()`; `CollectionParser` → `Text(<today's long form built from str(self._inner.describe())>)` for now (Task 9 replaces it); `Tuple` parser → `yuio.desc.Tuple(tuple(Desc.of(p.describe()) for p in self._inner), delimiter)`; `Union` → `Choice(tuple(Desc.of(p.describe()) for p in self._inner))` for two or more members, the single child's node otherwise, and `Union._make_error` formats `str(parser.describe())`; `OneOf` → `Choice(values)` when `len("|".join(values)) < 80`, else `super().describe()` for now (Task 11 drops the branch); `WithMeta` → `Desc.of(self._desc) if self._desc else self._inner.describe()`; `_RefParserImpl` → `Metavar(<class name without "Parser", lowercased>)`. `Secret` keeps forwarding for now (Task 10).

- [ ] **Step 1: Write the failing tests**

In `test/test_parse.py` add, next to the existing describe assertions:

```python
from yuio.desc import Choice, Metavar, Text

def test_value_parser_default_is_a_discardable_metavar():
    assert yuio.parse.Str().describe() == Metavar("str", discardable=True)
    assert yuio.parse.Int().describe().is_discardable()

def test_custom_metavars_are_not_discardable():
    assert yuio.parse.Seconds().describe() == Metavar("seconds")
    assert yuio.parse.WithMeta(yuio.parse.Str(), desc="<commit>").describe() == Metavar("commit")
    assert yuio.parse.WithMeta(yuio.parse.Str(), desc="HH:MM:SS").describe() == Text("HH:MM:SS")

def test_an_empty_label_forwards_to_the_inner_parser():
    assert yuio.parse.WithMeta(yuio.parse.Int(), desc="").describe() == Metavar("int", discardable=True)

def test_short_one_of_is_a_choice():
    assert yuio.parse.OneOf(yuio.parse.Str(), ["a", "b"]).describe() == Choice(("a", "b"))
    assert str(yuio.parse.Union(yuio.parse.OneOf(yuio.parse.Str(), ["a", "b"]), yuio.parse.Int()).describe()) == "{a|b|<int>}"

@pytest.mark.parametrize("parser", [<every leaf and wrapper the file already instantiates, plus an empty Enum, Literal(), Path(extensions=[]), WithMeta(desc="")>])
def test_describe_is_never_empty(parser):
    assert str(parser.describe())
```

Then convert every existing trio: delete the `describe_or_def()` and `describe_many()` lines; change `assert parser.describe() == "X"` to `assert str(parser.describe()) == "X"`; change `assert parser.describe() is None` to `assert parser.describe().is_discardable()` plus `assert str(parser.describe()) == "<the old describe_or_def value>"`. The `Tuple` tests at `:2807-2829` lose their tuple assertions (the per-element shape is Task 5's). Same in `test_git.py:724-727`, `:790-793` and `test_config.py:1403-1405`. In `test_cli.py` add a per-element test against real parsers: `List(Int())` → `Metavar("int", discardable=True)`, `Dict(Str(), Int())` → `Tuple((...), ":")`, `Tuple(Int(), Str())` → two nodes, `WithMeta(Tuple(...), desc="desc")` → `Text("desc")`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_parse.py test/test_git.py test/test_config.py test/test_cli.py -x -q`
Expected: FAIL at the first converted assertion (`describe()` still returns a string or `None`)

- [ ] **Step 3: Make the edits listed under Files**

Delete the two methods and their docstrings; rewrite the `describe` docstring: what the user can type, as a node; which nodes a prompt skips. Update the module docstring's `automethod` list (`:260-266`) to `describe` and `describe_value`.

- [ ] **Step 4: Run the whole suite**

Run: `poe test`
Expected: PASS. `test_io.py` is unchanged: every prompt string is the same, the union flatten prompt `({us-east|eu-west|<str>})` passes through `Choice`, and `Str`/`Int`/empty-`OneOf` prompts show nothing because the node is discardable. An empty `Enum` or `Literal()` now describes as `{}`; nothing pinned `""`.

- [ ] **Step 5: Lint, type-check, docs, commit**

Run: `poe lint && tox -e type-pyright && poe doc`
Expected: all clean; `grep -rn "describe_or_def\|describe_many" yuio/ test/ docs/` is empty.

```bash
git add yuio/parse.py yuio/git.py yuio/cli.py yuio/io.py test/test_parse.py test/test_git.py test/test_config.py test/test_cli.py
git commit -m "Describe parsers with one method returning a description node"
```

---

### Task 9: Collections write their item once

**Files:**
- Modify: `yuio/parse.py` — `CollectionParser.describe`
- Test: `test/test_parse.py`, `test/test_io.py`

**Interfaces:**
- Produces: `CollectionParser.describe()` returns `yuio.desc.List(Desc.of(self._inner.describe()), self._delimiter)`.

- [ ] **Step 1: Change the expectations**

In `test_parse.py` the `describe` assertions of `TestMap.test_basics_collection` (`:2372`), `TestApply.test_basics_collection` (`:2465`), `TestSimpleCollections.test_parse` (`:2567`) and `test_delim` (`:2600` → `<int>[,...]`), `TestDict.test_parse` (`:2709` → `<int>:<str>[ ...]`) and `test_delim` (`:2729` → `<int>-<str>[,...]`), `TestOptional.test_basics_collection` (`:2961`) become the short form. In `test_io.py`: `TestAsk.test_type_hint_and_parser` (`:4605-4606`) shows `(<int>[ ...]):`; `test_a_long_list_of_values_does_not_displace_the_format_hint` (`:5323`) shows `<str>[ ...] • f1 help`; `test_a_set_over_a_free_form_union_gets_a_text_input` shows `{us-east|eu-west|<str>}[ ...]`; `test_a_collection_of_a_narrowed_away_parser_lists_none_of_them` expects `([ ...])`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_parse.py test/test_io.py -x -q`
Expected: FAIL at the first changed expectation

- [ ] **Step 3: Implement the `List` node in `CollectionParser.describe`**

- [ ] **Step 4: Run the whole suite**

Run: `poe test`
Expected: PASS

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/parse.py test/test_parse.py test/test_io.py
git commit -m "Describe a collection as its item once"
```

---

### Task 10: Secrets describe nothing

**Files:**
- Modify: `yuio/parse.py` — `Secret` (`:3690-3701`), `Secret` docstring
- Test: `test/test_parse.py`, `test/test_io.py`

**Interfaces:**
- Produces: `Secret.describe()` returns `yuio.desc.Metavar("secret", discardable=True)`.

- [ ] **Step 1: Write the failing tests**

```python
# test_parse.py, TestSecret
def test_describe_hides_the_inner_parser():
    assert yuio.parse.Secret(yuio.parse.OneOf(yuio.parse.Str(), ["a", "b"])).describe() == Metavar("secret", discardable=True)
    assert str(yuio.parse.List(yuio.parse.Secret(yuio.parse.Str())).describe()) == "<secret>[ ...]"
```

```python
# test_io.py, TestPlainPromptChoices
def test_a_short_secret_set_is_not_listed(self, answers, ostream):
    answers.write("a\n"); answers.seek(0)
    yuio.io.ask("Where?", parser=yuio.parse.Secret(yuio.parse.OneOf(yuio.parse.Str(), ["a", "b"])))
    assert ostream.getvalue() == "Warning: Password input may be echoed.\n> Where? "
```

Update the existing `TestSecret.test_basics` describe assertion (`:3239`) to `<secret>` and discardable.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_parse.py -k Secret test/test_io.py -k secret -v`
Expected: FAIL (the inner `{a|b}` shows)

- [ ] **Step 3: Implement `Secret.describe` and add the docstring note**

The note: `WithMeta(Secret(Int()), desc="<pin>")` names the argument `<pin>` and stays secret; `Secret(WithMeta(...))` shows `<secret>`.

- [ ] **Step 4: Run the whole suite**

Run: `poe test`
Expected: PASS, including `test_a_secret_prompt_names_none_of_its_values` unchanged.

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/parse.py test/test_parse.py test/test_io.py
git commit -m "Hide a secret's input on every description surface"
```

---

### Task 11: OneOf lists everything; the widget hint truncates by value

**Files:**
- Modify: `yuio/parse.py` — `OneOf.describe` (drop the 80-character branch)
- Modify: `yuio/io.py` — `ask` widget branch: `input_description = None if node.is_discardable() else str(node.truncate(50))` for a parser-derived hint only
- Test: `test/test_parse.py`, `test/test_io.py`

**Interfaces:**
- Produces: `OneOf.describe()` is always `Choice(tuple(values))`; `ask`'s widget hint is truncated to 50 by D-22.

- [ ] **Step 1: Write the failing tests and change expectations**

```python
# test_parse.py
def test_one_of_lists_every_value():
    regions = [f"region-{i:02}" for i in range(10)]
    assert str(yuio.parse.OneOf(yuio.parse.Str(), regions).describe()) == "{" + "|".join(regions) + "}"
    assert yuio.parse.OneOf(yuio.parse.Literal("a", "b"), []).describe() == Choice(())
    assert str(yuio.parse.Union(yuio.parse.OneOf(yuio.parse.Literal("a", "b"), []), yuio.parse.Str()).describe()) == "<str>"
```

In `test_io.py`: `test_a_collection_of_a_narrowed_away_parser_lists_none_of_them` expects `({}[ ...])`; `test_a_long_list_of_values_does_not_displace_the_format_hint` is parametrized to `width=80` (`@pytest.mark.parametrize("width", [80], indirect=True)`), its screen rows become 80 wide, the help line reads `{region-00|region-01|region-02|region-03|…}[ ...] • f1 help` padded to 80, and its comment says the cap keeps `f1 help` visible; rename `test_the_prompt_lists_choices_the_parser_describes_none_of` to `test_the_prompt_lists_every_choice_of_a_long_set`; rewrite both `regions` fixture comments (`:5000`, `:5311`) to "Ten, so the listing is longer than a narrow terminal." Add:

```python
def test_a_caller_supplied_hint_is_never_truncated(self, io_mocker):
    long_hint = "x" * 60
    io_mocker.expect_screen([... a row containing long_hint ...])
    ...
    yuio.io.ask("Q?", parser=yuio.parse.Str(), input_description=long_hint)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_parse.py -k one_of test/test_io.py -k "narrowed or displace or truncated" -v`
Expected: FAIL

- [ ] **Step 3: Make the two edits**

- [ ] **Step 4: Run the whole suite**

Run: `poe test`
Expected: PASS

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/parse.py yuio/io.py test/test_parse.py test/test_io.py
git commit -m "List every OneOf value and truncate the widget hint by whole values"
```

---

### Task 12: One channel

**Files:**
- Modify: `yuio/parse.py` — delete `Parser._describe_choices` (`:1249-1252`), `MappingParser._describe_choices` (`:1650-1656`), `Secret._describe_choices`, `CollectionParser._describe_choices` (`:3872-3879`), `_describe_options` with its `XXX` comment (`:780-790`)
- Modify: `yuio/io.py` — delete `_try_describe_choices` (`:1559-1565`); the plain branch resolves the hint exactly like the widget branch minus truncation
- Modify: `yuio/parse.py` — `WithMeta` docstring (`:5637-5653`)
- Test: `test/test_io.py`

**Interfaces:**
- Produces: `ask` calls `parser.describe()` once; no `_describe_choices` anywhere.

- [ ] **Step 1: Change the expectations**

`test_a_metavar_on_the_parser_does_not_hide_its_choices` (`:5183`) is renamed `test_a_label_replaces_the_listing_at_a_plain_prompt` and expects `"> Where? (a region) "`. Delete `test_the_listing_spells_an_option_the_way_the_widget_draws_it` (`:5225-5251`) and its `Zones` class. Rename `test_a_failing_value_mapping_falls_back_to_the_description` to `test_a_failing_value_mapping_still_describes`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -k "label_replaces" -v`
Expected: FAIL (the listing still shows)

- [ ] **Step 3: Make the deletions and the docstring edit**

The `WithMeta` docstring sentence becomes: the label replaces the inner description at every surface, including a plain prompt over a fixed set; to show the values there, name them in the label or pass `input_description=`.

- [ ] **Step 4: Run the whole suite**

Run: `poe test`
Expected: PASS. `grep -rn "_describe_choices\|_describe_options\|_try_describe_choices\|_format_metavar\|strip_curly_brackets" yuio/ test/` is empty.

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/parse.py yuio/io.py test/test_io.py
git commit -m "Describe prompts through one channel"
```

---

### Task 13: A long plain-prompt hint goes under the question

**Files:**
- Modify: `yuio/io.py` — `ask` plain branch (`:1860-1872`)
- Test: `test/test_io.py`

**Interfaces:**
- Produces: when `ctx.width` is not `None` and the one-line prompt (question, ` (<hint>)`, ` [<default>]`, colon or space) is wider than `ctx.width`, `ask` prints the question line, then the hint rendered with `ctx.with_settings(multiline=True, width=ctx.width - 2)` indented two spaces, then a final line of the prompt decoration plus the default marker and the colon or space. Otherwise the prompt is unchanged.

- [ ] **Step 1: Write the failing tests**

```python
# TestPlainPromptChoices
@pytest.mark.parametrize("width", [40], indirect=True)
def test_a_listing_wider_than_the_terminal_goes_under_the_question(self, regions, answers, ostream):
    answers.write("region-03\n"); answers.seek(0)
    yuio.io.ask("Where?", parser=yuio.parse.OneOf(yuio.parse.Str(), regions))
    assert ostream.getvalue() == (
        "> Where?\n"
        "  {\n"
        + "".join(f"    {r} |\n" for r in regions[:-1])
        + f"    {regions[-1]}\n"
        "  }\n"
        "> "
    )

@pytest.mark.parametrize("width", [40], indirect=True)
def test_the_default_marker_follows_a_multiline_hint(self, regions, answers, ostream):
    answers.write("\n"); answers.seek(0)
    assert yuio.io.ask("Where?", parser=yuio.parse.OneOf(yuio.parse.Str(), regions), default_interactive="region-00") == "region-00"
    assert ostream.getvalue().endswith("  }\n> [region-00] ")

def test_an_unknown_width_keeps_the_hint_inline(self, regions, answers, ostream, monkeypatch):
    # conftest supplies the width by patching os.get_terminal_size (test/conftest.py:436);
    # an OSError from it is what a non-terminal gives, and the channel's width becomes None.
    def no_size(*_, **__):
        raise OSError
    monkeypatch.setattr(os, "get_terminal_size", no_size)
    answers.write("region-03\n"); answers.seek(0)
    yuio.io.ask("Where?", parser=yuio.parse.OneOf(yuio.parse.Str(), regions))
    assert ostream.getvalue().startswith("> Where? ({region-00|")
```

Replace `test_a_listing_wider_than_the_terminal_wraps` (`:5287-5302`) with the first test above. `test_a_default_is_described_beside_the_choices` (width 200) stays unchanged.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -k "under_the_question or follows_a_multiline or unknown_width" -v`
Expected: FAIL

- [ ] **Step 3: Implement the layout in `ask`**

Measure the one-line form with `yuio.string.line_width` on the plain strings. Render the multiline hint with `ctx.str(node)` inside `ctx.with_settings(multiline=True, width=ctx.width - 2)` and prefix each line with two spaces. Keep `str(node)` for the inline form so its appearance is unchanged.

- [ ] **Step 4: Run the whole suite**

Run: `poe test`
Expected: PASS

- [ ] **Step 5: Lint, type-check, commit**

```bash
git add yuio/io.py test/test_io.py
git commit -m "Lay a long plain-prompt hint out one value per line"
```

---

### Task 14: Help regression test, guide, changelog

**Files:**
- Test: `test/test_app.py` (new test in the `TestShortHelp` style, `:1655-1832`)
- Modify: `docs/source/by_example/parsers.rst`
- Modify: `CHANGELOG.md` (`[Unreleased]`)

**Interfaces:**
- Consumes: everything above.

- [ ] **Step 1: Write the help test**

```python
class _DescribeHelpConfig(yuio.config.Config):      # module level, as FullHelpConfig is, because find_docs reads source
    region: Annotated[str, yuio.parse.OneOf(yuio.parse.Str(), [f"region-{i:02}" for i in range(10)])] = "region-00"
    tags: Annotated[set[str], yuio.parse.Set(yuio.parse.Str(), delimiter=",")] = set()
    token: yuio.secret.SecretString = ...

def test_help_shows_the_full_set_the_short_collection_form_and_secret(self, stdout, width):
    ... run ["--help=all"] as TestShortHelp does ...
    text = " ".join(rendered_help(stdout, width).split())
    assert "region-00" in text and "region-09" in text
    assert "--tags='<str>[,...]'" in text
    assert "<secret>" in text
```

- [ ] **Step 2: Run it against the pre-Task-9 code to see it fail, then against HEAD**

Run: `git stash && git checkout <Task 8 commit> -- yuio/ && uv run pytest test/test_app.py -k describe_help -v; git checkout HEAD -- yuio/ && git stash pop`
Expected: FAIL on the old tree (`<str>` and `[,<str>[,...]]`), then PASS on HEAD.

- [ ] **Step 3: Guide and changelog**

In `docs/source/by_example/parsers.rst`, next to the `WithMeta` material, add one short paragraph: a label replaces the inner description everywhere, `WithMeta(OneOf(...), desc="<region>")` keeps a long set out of `--help`, and a custom parser returns a `yuio.desc` node from `describe()` (module-qualified references). In `CHANGELOG.md` under `[Unreleased]`: drop the `WithMeta` clause from the plain-prompt 🐛 line; add one 💥 entry covering `describe()` returning a `yuio.desc` node, the removal of `describe_or_def`, `describe_many`, and `_describe_choices`, and every visible change in the spec's Behavior Changes section (full `OneOf` lists, `{}` for empty sets, `<item>[d...]`, `<secret>`, the label at plain prompts, the widget cut, the multiline prompt, no-wrap values, alias-line colors).

- [ ] **Step 4: Run everything**

Run: `poe test && poe lint && tox -e type-pyright && poe doc`
Expected: all clean. `grep -rn "describe_or_def\|describe_many\|_describe_choices" yuio/ test/ docs/source` is empty.

- [ ] **Step 5: Commit**

```bash
git add test/test_app.py docs/source/by_example/parsers.rst CHANGELOG.md
git commit -m "Pin rendered help and document the description tree"
```
