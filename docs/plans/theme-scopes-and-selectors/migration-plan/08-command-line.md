# Theme Scopes and Selectors, Unit 8, Command Line, App and Parsing: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move command-line help, command-line errors, the usage line, the config-path renderer and the source echo of a parsing error onto scopes.

**Architecture:** The help screen renders under `cli-help` and an error under `cli-error`, with usage tokens read as leaves of `hl[syntax=sh-usage]`. Messages are handed to `yuio.io`, which is not moved yet, so message colours stay on the bridge until unit 10.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` and `docs/plans/theme-scopes-and-selectors/feature-specification.md`, with the decision logs under `artifacts/`, the vocabulary in `artifacts/scope-model.md` and the record in `test/theme_record.json`. This is one of eight unit plans; [`00-overview.md`](00-overview.md) says how they fit together and where they depart from the feature plan.

**Planning notes:** [`notes/08-command-line.md`](notes/08-command-line.md) records the interfaces between this unit and the others, its record items, the entries it deletes, the decisions made while planning and the probes behind them.

## Global Constraints

The section "Global Constraints" of [`00-overview.md`](00-overview.md) binds every task of this plan. Read it before the first task, and hand it to every implementer and reviewer. Its "Record bookkeeping" table gives the value the two counts in `test/test_theme.py` must have after each task.

## Review Focus

Inputs and conditions in this unit's area that the spec implies and that are most likely to bite, each with the test that pins it.

1. A help section's heading must not take `heading[level=1]`'s accent colour or its `⣿ `/`# ` marker, on either
   terminal. Pinned by `TestHelpScopes::test_help_screen_parts_take_their_rules` ("Options:" red, not cyan),
   `test_a_level_rule_does_not_reach_help_sections`, and `TestDefaultColors::test_help_screen`.
2. The option help shown in the "Help:" note of an error keeps its dim tail, and its default value keeps the normal
   foreground, although the note around it is green. A default value has no foreground of its own, so the note's green
   reaches it unless the tail sets one: from Task 8.3 if the tail renders inside `help` before its hooks move, and from
   Task 8.4 if `cli-error help tail` is only `"dim"`. Pinned at every task by
   `TestDefaultColors::test_argument_error` ("Alias: ", "--number", "5."), and by `extra:error-help-tail-is-dim`.
3. A described key in a config path keeps the colour of its surroundings, not the path's code colour. Pinned by
   `test_parse.py::TestDefaultColors::test_a_described_key_keeps_the_surrounding_color`.

---

## Unit 8: Command line, app and parsing

This unit moves the command-line help screen, command-line errors, parsing errors and the option hooks onto scopes. It
starts from unit 7's tree: highlighters open `hl[syntax=…]`, string helpers apply names and colours through
`ctx.scopes()`, `ctx.str` lays the open scope's colour under what it returns, the 16 path tags in `yuio/cli.py` hold
names, and the document formatter's `format` opens `doc` around the whole tree and a scope per block. Unit 7 left two
tints in `_CliFormatter._format_Heading` (cli.py:3362 and :3376, `self.ctx.scopes(self.ctx.get_color("msg/text:…"))`)
in place of its colour stack. What is left in `yuio/cli.py`, `yuio/app.py` and `yuio/parse.py` is about 60 lookups
that still name paths, mostly `msg/text:code/sh-usage` and `hl/{token}:sh-usage`.

The chains, outermost first:

- Help screen: `cli-help`, then what the document formatter opens (`doc`), then `usage`, `heading` (no `level`), or
  `row`; inside them `hl[syntax=sh-usage]` with the leaves `prog`, `punct`, `metavar`, `flag`, `str`; an option's
  `tail` with `code` around its default value. Option documentation renders inside `row`, so a paragraph of it is at
  `cli-help doc row … paragraph`.
- Command-line error: `cli-error` with `echo`, `msg[tag=failure]` (the location heading), `msg[tag=error]` (the
  message), and `help` (the "Help:" note, whose option help renders at `cli-error help doc …`).
- Parsing error: `echo` (leaf `marker`, `hl[syntax=text]` with leaf `error`, leaf `error` for the underline) and the
  config path in `hl[syntax=repr]` with leaf `punct`.

Output reaches the terminal through `yuio.io`, which moves in unit 10. `HelpOption.process` (cli.py:2276) calls
`yuio.io.stdout.raw(formatter, add_newline=True)` and `App.run` (app.py:1300-1302) calls
`yuio.io.raw(e, add_newline=True, wrap=True)`, both with no tag: `Channel.raw` (io.py:3105-3166) makes a context at the
root, resolves no colour, and `ctx.str` calls `__colorized_str__`, which opens `cli-help` or `cli-error` itself. No tint
is needed there. `App.run` prints a `ParsingError` with `yuio.io.failure(e)` (app.py:1303-1305): the channel wraps it in
`WithBaseColor(msg, base_color=ctx.get_color("msg/text:failure"))`, a resolved `Color` that unit 6 applies as a tint, so
`echo` and `hl[syntax=repr]` open inside the tint. That is the tint rule at this boundary, and the unmoved side already
satisfies it. On the moved side, the one colour still taken the old way is a command-line error's message colour:
`yuio.cli._as_message` opens `msg[tag=…]` with `yuio.string._InScope` and keeps
`WithBaseColor(…, base_color=f"msg/text:{tag}")` inside it as a tint until unit 10 adds message rules.

Line numbers are today's; find the named symbol.

### Task 8.1: Pin today's command-line colours and record three extras

**Files:**
- Modify: `test/conftest.py` (new helpers `color_at`, `colored_ctx`)
- Modify: `scripts/capture_theme_record` (`EXTRAS`, line 175), `test/theme_record.json` (three entries)
- Test: `test/test_cli.py` (new `TestDefaultColors`, helpers `_sample_command`, `_help_screen`, `_argument_error`,
  `_code`), `test/test_parse.py` (new `TestDefaultColors`), `test/test_theme.py`
  (`TestThemeRecord.test_every_theme_entry_is_recorded_once`)

**Interfaces:**
- Consumes: the default theme's rules from units 5 and 7: unit 5's `hl`, `hl[syntax=sh-usage] metavar` and `value`,
  and its token rules, which have no `hl` part (`punct`, `error`, `prog`, `str`, …); unit 7's `marker`, `heading`,
  `heading[level=1]` and `heading > marker`. the follow-ups' append-only `scripts/capture_theme_record` and its `--check`.
- Produces: `color_at(text: ColorizedString, needle: str, nth: int = 0) -> str`, the escape code drawn where the
  `nth` occurrence of `needle` starts; `colored_ctx(theme: Theme | None = None) -> ReprContext`, a dummy context on a
  true-colour terminal without a palette, width 80, `DefaultTheme()` unless given. Record entries
  `extra:echo-prompt-is-muted`, `extra:echo-underline-is-error`, `extra:error-help-tail-is-dim`.

- [ ] **Step 1: Write the tests that pin today's colours**

In `test/conftest.py`:

```python
def color_at(text: yuio.string.ColorizedString, needle: str, nth: int = 0) -> str:
    plain = ""
    colors: list[yuio.color.Color] = []
    color = yuio.color.Color.NONE
    for part in text:
        if isinstance(part, yuio.color.Color):
            color = part
        elif isinstance(part, str):
            plain += part
            colors += [color] * len(part)
    pos = -1
    for _ in range(nth + 1):
        pos = plain.index(needle, pos + 1)
    return colors[pos].as_code(yuio.color.ColorSupport.ANSI_TRUE)


def colored_ctx(theme: yuio.theme.Theme | None = None) -> yuio.string.ReprContext:
    ctx = yuio.string.ReprContext.make_dummy(
        theme=yuio.theme.DefaultTheme() if theme is None else theme,
        color_support=yuio.term.ColorSupport.ANSI_TRUE,
    )
    ctx.width = 80
    return ctx
```

In `test/test_cli.py` (imports `from .conftest import color_at, colored_ctx`, `yuio.term`, `yuio.theme`):

```python
_C = yuio.color.Color
_N, _MUTED, _NONE = _C.FORE_NORMAL, _C.FORE_NORMAL_DIM, _C.NONE
_GREEN, _CYAN, _RED = _C.FORE_GREEN, _C.FORE_CYAN, _C.FORE_RED
_B, _D, _U = _C.STYLE_BOLD, _C.STYLE_DIM, _C.STYLE_UNDERLINE


def _code(color: yuio.color.Color) -> str:
    return color.as_code(yuio.color.ColorSupport.ANSI_TRUE)


def _sample_command():
    count = int_option(["-c", "--count", "--number"], default=5, help="How many.")
    file = str_option(yuio.POSITIONAL, dest="file", help="Input file.")
    return make_command(
        "prog", options=[count, file], subcommands={"sub": make_command("sub")}
    )


def _help_screen(ctx):
    formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
    formatter.add_command("prog", _sample_command(), [])
    return ctx.str(formatter)


def _argument_error(ctx, command, args, *, allow_abbrev=False):
    parser = yuio.cli.CliParser(
        command, allow_abbrev=allow_abbrev, help_parser=yuio.rst.RstParser()
    )
    with pytest.raises(yuio.cli.ArgumentError) as excinfo:
        parser.parse(args)
    return ctx.str(excinfo.value)


class TestDefaultColors:
    @pytest.mark.parametrize(("needle", "nth", "color"), [
        ("Usage:", 0, _GREEN | _B), ("prog", 0, _N | _B | _U), ("[", 0, _MUTED),
        ("-c", 0, _CYAN), ("<int>", 0, _N | _B), ("<subcommand>", 0, _N | _B),
        ("...", 0, _N | _B), ("Arguments:", 0, _GREEN | _B), ("<str>", 1, _N | _B),
        ("Input file.", 0, _NONE), ("sub\n", 0, _CYAN), ("Options:", 0, _GREEN | _B),
        ("-c", 1, _CYAN), (", ", 0, _MUTED), ("<int>", 1, _N | _B),
        ("Alias: ", 0, _N | _D), ("--number", 0, _CYAN | _D),
        ("Default: ", 0, _N | _D), ("5.", 0, _N | _B | _D),
    ])
    def test_help_screen(self, needle, nth, color):
        assert color_at(_help_screen(colored_ctx()), needle, nth) == _code(color)

    @pytest.mark.parametrize(("needle", "nth", "color"), [
        ("$ ", 0, _MUTED), ("--count", 0, _CYAN), ("x f", 0, _RED | _B),
        ("~", 0, _RED | _B), ("Error in flag", 0, _RED | _B), ("--count", 1, _CYAN | _B),
        ("<int>", 0, _N | _B), ("Can't parse", 0, _RED), ("'x'", 0, _RED | _B),
        ("Help: ", 0, _GREEN | _B), ("--count", 2, _CYAN), (", ", 1, _MUTED),
        ("<int>", 1, _N | _B), ("How many.", 0, _GREEN), ("Alias: ", 0, _N | _D),
        ("--number", 0, _CYAN | _D), ("5.", 0, _N | _B | _D),
    ])
    def test_argument_error(self, needle, nth, color):
        text = _argument_error(colored_ctx(), _sample_command(), ["--count", "x", "f"])
        assert color_at(text, needle, nth) == _code(color)

    def test_candidates_look_like_the_unknown_flag(self):
        command = make_command(
            "prog",
            options=[int_option(["--count"], dest="a"), int_option(["--counter"], dest="b")],
        )
        text = _argument_error(colored_ctx(), command, ["--cou"], allow_abbrev=True)
        assert color_at(text, "--cou", 1) == _code(_CYAN | _B)
        assert color_at(text, "--counter") == _code(_CYAN | _B)
        assert color_at(text, " or ") == _code(_RED | _B)

    def test_missing_positionals_look_like_metavars(self):
        pair = yuio.cli.ParseManyOption(
            flags=yuio.POSITIONAL,
            dest="pair",
            parser=yuio.parse.Tuple(yuio.parse.Int(), yuio.parse.Str(), yuio.parse.Int()),
        )
        text = _argument_error(colored_ctx(), make_command("prog", options=[pair]), ["1"])
        assert color_at(text, "Missing") == _code(_RED | _B)
        assert color_at(text, "<str>") == _code(_N | _B)
```

In `test/test_parse.py`, with the same colour constants and `_code`:

```python
def _parse_error(parse):
    with pytest.raises(yuio.parse.ParsingError) as excinfo:
        parse()
    return colored_ctx().str(excinfo.value)


class TestDefaultColors:
    @pytest.mark.parametrize(("needle", "color"), [
        ("> ", _MUTED), ('"10', _N), ("xx", _RED | _B), ("~", _RED | _B), ("Can't parse", _NONE),
    ])
    def test_source_echo(self, needle, color):
        text = _parse_error(lambda: yuio.parse.List(yuio.parse.Int()).parse("10 xx 30"))
        assert color_at(text, needle) == _code(color)

    @pytest.mark.parametrize(("needle", "color"), [("$", _N | _B), (".", _MUTED | _B), ("key", _N | _B)])
    def test_config_path(self, needle, color):
        parser = yuio.parse.Dict(yuio.parse.Str(), yuio.parse.Int())
        text = _parse_error(lambda: parser.parse_config({"key": "x"}))
        assert color_at(text, needle) == _code(color)

    def test_a_described_key_keeps_the_surrounding_color(self):
        path = [("x", None), ("foo", "key of element #%(key)r")]
        text = colored_ctx().str(
            yuio.string.Format("In `%s`:", yuio.parse._PathRenderer(path))
        )
        assert color_at(text, "x,") == _code(_N | _B)
        assert color_at(text, ", ") == _code(_MUTED | _B)
        assert color_at(text, "key of") == _code(_B)
```

- [ ] **Step 2: Run them**

Run: `uv run pytest test/test_cli.py test/test_parse.py -x -q -k TestDefaultColors`
Expected: PASS, 47 cases. They pin today's look and must stay green to the end of the unit. A failure here, before
any change in this unit, means an earlier unit moved the look: stop and report it.

- [ ] **Step 3: Add the three extras to `EXTRAS`**

```python
    ("extra:echo-prompt-is-muted", "cli-error echo marker", "msg/text:code/sh-usage hl/punct:sh-usage"),
    ("extra:echo-underline-is-error", "echo error", "msg/text:code/text hl/error:text"),
    (
        "extra:error-help-tail-is-dim",
        "cli-error help tail hl[syntax=sh-usage]",
        "msg/text:help/tail msg/text:code/sh-usage",
    ),
```

The first reads `marker` where today the prompt reads `hl/punct`; the second is an underline that sits in `echo` and no
longer in `hl`; the third is the help tail inside the green "Help:" note, which today ignores the note's colour.

- [ ] **Step 4: Write the three entries into the record**

Run: `uv run --no-sync python scripts/capture_theme_record`
Expected: the script is append-only and adds the three new entries; each baseline is today's `Theme.get_color` of the
row's whole expression, and the script stores with each extra the keys it was computed from.
`git diff --stat test/theme_record.json` shows three added entries and nothing removed.

Then add the three ids to the set of extras in `test_every_theme_entry_is_recorded_once` and 3 to its count.

Run: `uv run --no-sync python scripts/capture_theme_record --check`, then
`uv run pytest test/test_theme.py -x -q -k TestThemeRecord`
Expected: both pass. `--check` (which `poe test` also runs) recomputes each of these extras until any key it was
computed from is gone, and skips it from then on: all three stop being recomputed in Task 8.5, which deletes
`msg/text:code`, `hl/punct`, `hl/error` and `msg/text:help/tail`.

- [ ] **Step 5: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 6: Commit**

```bash
git add test/conftest.py test/test_cli.py test/test_parse.py test/test_theme.py test/theme_record.json scripts/capture_theme_record
git commit -m "Pin the colours of command-line help and errors before they move onto scopes"
```

### Task 8.2: The source echo and the config path open scopes

**Files:**
- Modify: `yuio/parse.py` (`_PathRenderer.__colorized_str__` 6079-6130, `_CodeRenderer.__colorized_str__` 6139-6260)
- Test: `test/test_parse.py` (new `TestEchoScopes`), `test/test_theme.py` (`_SCOPED`, the count in
  `test_scoped_entries_look_as_recorded`)

| Site | Today | Now |
| --- | --- | --- |
| `_PathRenderer` :6082 | `msg/text:code/repr hl:repr` | `hl[syntax=repr]`, `ctx.get(COLOR)` |
| `_PathRenderer` :6083 | `msg/text:code/repr hl/punct:repr` | `hl[syntax=repr]`, leaf `punct` |
| `_PathRenderer` :6089-6094 | `colorize(desc).percent_format({"key": key}, ctx=ctx)` | unchanged, outside `hl[syntax=repr]` |
| `_CodeRenderer` :6213-6218 | prompt in `msg/text:code/{sh-usage,text} hl/punct:{…}` | `echo`, leaf `marker` |
| `_CodeRenderer` :6228-6234 | `Hl(…, WithBaseColor(center, base_color="hl/error:sh-usage"), syntax="sh-usage")` | under `echo`; `base_color="error"` |
| `_CodeRenderer` :6238, :6243 | `msg/text:code/text`, and `hl/error:text` laid over it | `echo hl[syntax=text]`: `ctx.get(COLOR)`, leaf `error` |
| `_CodeRenderer` :6250-6254 | underline in `hl/error:{…}` laid over `msg/text:code/{…}` | `echo`, leaf `error` |
| `_CodeRenderer` :6247 | `Color.NONE` before the line break | unchanged |

**Interfaces:**
- Consumes: `colored_ctx`, `color_at` (Task 8.1); `ctx.scope`, `ctx.get_color`, `ctx.get(COLOR)`; unit 6's
  `WithBaseColor(base_color=names)` and `Hl`; unit 5's `hl`, `error` and `punct` rules and unit 7's `marker`, which
  already give these chains today's colours, so this task adds no rule.
- Produces: the chains above. `_CodeRenderer` opens `echo` under whatever is open, so inside a command-line error it is
  `cli-error echo` once Task 8.3 lands.

- [ ] **Step 1: Write the failing test**

```python
class _EchoTheme(yuio.theme.Theme):
    rules = {
        "echo > marker": yuio.color.Color.FORE_BLUE,
        "echo > hl[syntax=text]": yuio.color.Color.FORE_GREEN,
        "echo hl[syntax=text] error": yuio.color.Color.FORE_MAGENTA,
        "echo > error": yuio.color.Color.FORE_RED,
        "hl[syntax=repr]": yuio.color.Color.FORE_YELLOW,
        "hl[syntax=repr] punct": yuio.color.Color.FORE_CYAN,
    }


class TestEchoScopes:
    def test_the_source_echo_opens_its_parts(self):
        text = colored_ctx(_EchoTheme()).str(yuio.parse._CodeRenderer("10 xx 30", (3, 5)))
        assert color_at(text, "> ") == _code(yuio.color.Color.FORE_BLUE)
        assert color_at(text, "10") == _code(yuio.color.Color.FORE_GREEN)
        assert color_at(text, "xx") == _code(yuio.color.Color.FORE_MAGENTA)
        assert color_at(text, "~") == _code(yuio.color.Color.FORE_RED)

    def test_the_command_line_echo_reads_the_same_marker_and_underline(self):
        echo = yuio.parse._CodeRenderer("prog --x", (5, 8), as_cli=True)
        text = colored_ctx(_EchoTheme()).str(echo)
        assert color_at(text, "$ ") == _code(yuio.color.Color.FORE_BLUE)
        assert color_at(text, "~") == _code(yuio.color.Color.FORE_RED)

    def test_a_config_path_is_highlighted_as_a_repr(self):
        path = yuio.parse._PathRenderer([("a", None), (1, None)])
        text = colored_ctx(_EchoTheme()).str(path)
        assert color_at(text, "$") == _code(yuio.color.Color.FORE_YELLOW)
        assert color_at(text, ".") == _code(yuio.color.Color.FORE_CYAN)
        assert color_at(text, "a") == _code(yuio.color.Color.FORE_YELLOW)
        assert color_at(text, "[") == _code(yuio.color.Color.FORE_CYAN)
```

Append to `_SCOPED` in `test/test_theme.py` and add 2 to the count in `test_scoped_entries_look_as_recorded`:

```python
    "extra:echo-prompt-is-muted",
    "extra:echo-underline-is-error",
```

These two pass before any change: unit 7's `marker` rule gives `cli-error echo marker` today's muted prompt, and unit
5's bare `error` rule gives `echo error` today's bold red underline. Moving them here holds the theme to the leaves this
task starts reading.

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest test/test_parse.py test/test_theme.py -x -q -k "TestEchoScopes or TestDefaultLook"`
Expected: FAIL in all three `TestEchoScopes` tests, which read `\x1b[m` everywhere: today's renderers take their
colours from `ctx.theme.get_color` paths, which `_EchoTheme` lacks, so no rule on a scope reaches them. The default-look
test passes.

- [ ] **Step 3: Open the scopes in both renderers**

`_PathRenderer`: read `code_color = ctx.get(COLOR)` and `punct_color = ctx.get_color("punct")` inside
`with ctx.scope("hl", syntax="repr")`, and build the string after the block closes, so `colorize(desc, …)` runs in the
surrounding colour as today (`test_a_described_key_keeps_the_surrounding_color` pins it).

`_CodeRenderer`: after the trimming, which is unchanged, build the string inside `with ctx.scope("echo")`. The prompt
is `ctx.get_color("marker")`. For `as_cli=True` the line is `ctx.str(Hl(…))` as today, with `base_color="error"`. For
`as_cli=False`, read `text_color = ctx.get(COLOR)` and `error_color = ctx.get_color("error")` inside
`with ctx.scope("hl", syntax="text")`. The underline line is `ctx.get_color("error")` read in `echo`. Both renderers stop
calling `ctx.theme.get_color`.

- [ ] **Step 4: Run the tests**

Neither theme gains a rule. Under `DefaultTheme` the prompt reads unit 7's `marker` (muted), the echoed text unit 5's
`hl` (`primary_color`), and the offending span and the underline unit 5's bare `error` (bold red), as today. Under
`TestTheme` none of them has a colour, as today: its `doc marker` does not reach `echo`.

Run: `uv run pytest test/test_parse.py test/test_cli.py test/test_theme.py -x -q`
Expected: PASS, including both `TestDefaultColors` classes.

- [ ] **Step 5: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 6: Commit**

```bash
git add yuio/parse.py test/test_parse.py test/test_theme.py
git commit -m "Draw the source echo and the config path under scopes"
```

### Task 8.3: A command-line error opens `cli-error`

**Files:**
- Modify: `yuio/string.py` (new private `_InScope`, beside `WithBaseColor` at 3972)
- Modify: `yuio/cli.py` (new `_as_message`, `_UsageColors`; the sites below; `import yuio.color`, `import yuio.theme`)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`), `test/conftest.py` (`TestTheme.rules`)
- Test: `test/test_string.py` (new `TestInScope`), `test/test_cli.py` (new `TestErrorScopes`), `test/test_theme.py`
  (`_SCOPED`, the count)

| Site | Today | Now |
| --- | --- | --- |
| `Argument.__colorized_str__` :351-354 | `_format_metavar(…)` re-based on `msg/text:code/sh-usage` | `_format_metavar` inside `hl[syntax=sh-usage]` |
| `Flag.__colorized_str__` :377-381 | `msg/text:code/sh-usage hl/flag:sh-usage` | `hl[syntax=sh-usage]`, leaf `flag` |
| `ArgumentError.to_colorable` :519-522 | `WithBaseColor(msg, base_color="msg/text:error")` | `_as_message(msg, "error")` |
| `ArgumentError.to_colorable` :556-567 | `WithBaseColor(…, base_color="msg/text:failure")`, twice | `_as_message(…, "failure")`, twice |
| `ArgumentError.to_colorable` :581 | returns the stack | returns `yuio.string._InScope(stack, "cli-error")` |
| `Or(color=…)` :2255-2257, :2471-2478, :2717-2720, :2805-2807 | `"msg/text:code/sh-usage hl/flag:sh-usage"` | `color="flag"`, as unit 6's tag at :2253 |
| `JoinStr(color=…)` :3080-3086 | `"msg/text:code/sh-usage"` | `color=None`: each item is a `_CappedMetavar`, whose node opens `hl[syntax=sh-usage]` |
| `_CappedMetavar.__colorized_str__` :3315-3316 | `_format_metavar` | the same inside `hl[syntax=sh-usage]` |
| `_ShortUsageFormatter.__colorized_str__` :3741-3786 | `msg/text:error/note`, `msg/text:heading/note`, `msg/text:code/sh-usage`, `hl/punct:sh-usage`, `hl/flag:sh-usage` (:3742-3746); re-bases at :3767, :3783 | `_parse_option_help` (:3774) called first, outside any scope; the rest in `help`: `ctx.get(COLOR)`, leaf `heading`, `_UsageColors.read(ctx)`; the same re-bases on those colours |

**Interfaces:**
- Consumes: Task 8.2's `echo`; unit 6's `WithBaseColor` taking a path as a tint during the bridge.
- Produces:
  - `yuio.string._InScope(msg: Colorable, name: str, /, **attrs: str | int | None)`, a private `_StrBase` like
    `WithBaseColor`, with a `__rich_repr__`; its `__colorized_str__` is
    `with ctx.scope(name, **attrs): return ctx.str(msg)`. Unit 10 reuses it for messages.
  - `yuio.cli._as_message(msg: Colorable, tag: str, /) -> Colorable`, returning
    `yuio.string._InScope(yuio.string.WithBaseColor(msg, base_color=f"msg/text:{tag}"), "msg", tag=tag)`: the one place
    in `yuio/cli.py` that still reads a `msg/…` path.
  - `_UsageColors(base, prog, punct, metavar, flag)`, a frozen dataclass of `Color` with
    `_UsageColors.read(ctx, /)`: opens `hl[syntax=sh-usage]` and reads `ctx.get(COLOR)` and the four leaves.
  - `_format_metavar(node, ctx)` is unchanged and is called with `hl[syntax=sh-usage]` open.
  - Default rules `"cli-error help": "green"` and `"cli-error help heading": "green"`; `TestTheme` rule
    `"cli-error help heading": "bold"`.

- [ ] **Step 1: Write the failing test**

In `test/test_string.py` (add `color_at`, `colored_ctx` to its `from .conftest import …`):

```python
class _BoxTheme(yuio.theme.Theme):
    rules = {"box[kind=a]": Color.FORE_BLUE, "box[kind=a] note": Color.FORE_RED}


def _drawn(color: Color) -> str:
    return color.as_code(yuio.term.ColorSupport.ANSI_TRUE)


class TestInScope:
    def test_renders_its_message_inside_the_scope(self):
        ctx = colored_ctx(_BoxTheme())
        node = ctx._node
        msg = yuio.string.Format("y <c note>x</c>")
        text = ctx.str(yuio.string._InScope(msg, "box", kind="a"))
        assert color_at(text, "y") == _drawn(Color.FORE_BLUE)
        assert color_at(text, "x") == _drawn(Color.FORE_RED)
        assert ctx._node is node

    def test_an_attribute_no_rule_tests_matches_nothing(self):
        text = colored_ctx(_BoxTheme()).str(yuio.string._InScope("y", "box", kind="b"))
        assert color_at(text, "y") == _drawn(Color.NONE)

    def test_str_is_the_plain_message(self):
        assert str(yuio.string._InScope("text", "box", kind="a")) == "text"
```

In `test/test_cli.py`:

```python
class _ErrorTheme(yuio.theme.Theme):
    rules = {
        "cli-error msg[tag=failure]": yuio.color.Color.FORE_YELLOW | yuio.color.Color.STYLE_BOLD,
        "cli-error msg[tag=error]": yuio.color.Color.FORE_RED,
        "cli-error echo > marker": yuio.color.Color.FORE_BLUE,
        "cli-error help": yuio.color.Color.FORE_GREEN,
        "cli-error help heading": yuio.color.Color.FORE_MAGENTA,
        "cli-error help hl flag": yuio.color.Color.FORE_CYAN,
    }


class TestErrorScopes:
    def test_an_error_with_a_location_opens_its_parts(self):
        text = _argument_error(colored_ctx(_ErrorTheme()), _sample_command(), ["--count", "x", "f"])
        assert color_at(text, "$ ") == _code(_C.FORE_BLUE)
        assert color_at(text, "Error in flag") == _code(_C.FORE_YELLOW | _B)
        assert color_at(text, "Can't parse") == _code(_C.FORE_RED)
        assert color_at(text, "Help: ") == _code(_C.FORE_MAGENTA)
        assert color_at(text, "--count", 2) == _code(_C.FORE_CYAN)
        assert color_at(text, "How many.") == _code(_C.FORE_GREEN)

    def test_a_message_without_a_location_sits_inside_failure(self):
        command = make_command("prog", options=[int_option(["--count"])])
        text = _argument_error(colored_ctx(_ErrorTheme()), command, ["--x"])
        assert color_at(text, "Unknown flag") == _code(_C.FORE_RED | _B)
```

`_ErrorTheme` has no colours, so the path tints that stay in `to_colorable` are `Color.NONE` and hide no rule.

Append to `_SCOPED` and add 2 to the count:

```python
    "colors:msg/text:error/note",
    "colors:msg/text:heading/note",
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest test/test_string.py test/test_cli.py test/test_theme.py -x -q -k "TestInScope or TestErrorScopes or TestDefaultLook"`
Expected: FAIL. `TestInScope` fails with `AttributeError` (`_InScope` does not exist). Every assertion in
`TestErrorScopes` reads `\x1b[m`: nothing opens `cli-error` yet, and every rule of `_ErrorTheme` names it. The
default-look test fails on `colors:msg/text:error/note`.

- [ ] **Step 3: Open the scopes**

Add `_InScope` to `yuio/string.py` after `WithBaseColor`; it stays out of `__all__`. In `yuio/cli.py`, add
`_as_message` and `_UsageColors` near `_CappedMetavar`, and change the sites in the table. `to_colorable` keeps its
structure: the message is `_as_message(super().to_colorable(), "error")`; the location heading, and the message when
there is no heading, go through `_as_message(…, "failure")`; the stack of echo, message and note is wrapped in
`yuio.string._InScope(…, "cli-error")`. The `WithBaseColor` inside `_as_message` carries the `msg/text:{tag}` colour as
a tint until message rules exist; one short comment says the message colour comes from that colours-table entry.

`_ShortUsageFormatter.__colorized_str__` first calls `_parse_option_help(self.option, self.parser, ctx)` (today at
:3774), before it opens anything, then runs the rest of its body in `with ctx.scope("help")`. That call renders the
option's help tail at once (cli.py:3789-3799), and the hooks that draw the tail are not moved until Task 8.4: inside
`help`, unit 6's `ctx.hl` would lay the note's green under the default value, and the tail's base, laid under it after,
could not take the green back. Rendered at `cli-error`, the tail keeps today's colours. In `help`, the label and the
newline after the signature use `ctx.get_color("heading")`; the flags, `, ` and the metavar's base use
`_UsageColors.read(ctx)`; each line of the option help is re-based on `ctx.get(COLOR)` read in `help`, as it is
re-based on the note colour today, so the indent spaces keep it.

The four `Or(…)` calls take `color="flag"`, the body Task 6.5 gave the flag tags. `JoinStr(…)` takes `color=None`: its
default, `"code"`, would turn the metavars magenta under `TestTheme`, and Task 6.5 drops the metavar tag at :3063
because a description node opens `hl[syntax=sh-usage]` itself. `test_candidates_look_like_the_unknown_flag` and
`test_missing_positionals_look_like_metavars` pin the result.

- [ ] **Step 4: Add the rules**

In `DefaultTheme.rules`, under `# Command line`:

```python
"cli-error help": "green",
# `heading` sets a foreground, which would hide the note's green.
"cli-error help heading": "green",
```

`TestTheme` gains one colour rule, in the second table of `_merge_rules(_slot_rules(...), {...})`:
`"cli-error help heading": "bold"`. Its heading rule after unit 7 is `doc heading`, and the "Help:" label sits outside
`doc`; today the label is bold there. `TestTheme` gets no `cli-error help` rule; see the notes for why.

Run: `uv run pytest test/test_string.py test/test_cli.py test/test_parse.py test/test_app.py test/test_theme.py -x -q`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 6: Commit**

```bash
git add yuio/string.py yuio/cli.py yuio/theme.py test/conftest.py test/test_string.py test/test_cli.py test/test_theme.py
git commit -m "Open cli-error around a command-line error and its parts"
```

### Task 8.4: The help screen opens `cli-help`, and option hooks read colours in their scopes

**Files:**
- Modify: `yuio/cli.py` (the sites below), `yuio/app.py` (`_PreScannedOption.format_alias_flags` 1703-1723)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`)
- Test: `test/test_cli.py` (new `TestHelpScopes`; fixture `TestMetavarNodes.ctx`, 1739-1745),
  `test/test_theme.py` (`_SCOPED`, the count)

Option hooks open `hl[syntax=sh-usage]` around their own reads and call other hooks outside that block:

| Site | Today | Now |
| --- | --- | --- |
| `Option.format_usage` :1015 | `hl/flag:sh-usage` | `hl[syntax=sh-usage]`, leaf `flag`; `format_metavar` called after the block |
| `Option.format_metavar` :1043-1067 | `hl/punct:sh-usage`; `_format_metavar` at :1050, :1055, :1064 | whole body in `hl[syntax=sh-usage]`, leaf `punct` |
| `Option.format_help_tail` :1087-1110 | `msg/text:help/tail msg/text:code/sh-usage` | `tail`; labels `ctx.get(COLOR)` in `tail hl[syntax=sh-usage]`; alias and default hooks called in `tail` |
| `Option.format_alias_flags` :1136 | `hl/flag:sh-usage` | `hl[syntax=sh-usage]`, leaf `flag` |
| `format_default` :1163, :1242, :1248-1250, :1449 | `ctx.hl(…)` re-based on `get_color("code")` | `with ctx.scope("code"): return ctx.hl(…)`; :1252 unchanged |
| `BoolOption.format_alias_flags` :1411, :1439, :1441 | `hl/flag:sh-usage`, `hl/punct:sh-usage`, `ctx.str(Choice)` | body in `hl[syntax=sh-usage]`, leaves `flag`, `punct` |
| `ParseManyOption.format_alias_flags` :1619-1629 | `hl/flag`, `hl/punct`, `hl/str` (`:sh-usage`) | the `if flag:` block in `hl[syntax=sh-usage]`, leaves `flag`, `punct`, `str` |
| `CountOption.format_metavar` :1827 | `hl/flag:sh-usage` | `hl[syntax=sh-usage]`, leaf `flag` |
| `app.py` `_PreScannedOption.format_alias_flags` :1716, :1719, :1722 | `hl/flag:sh-usage`, `hl/punct:sh-usage`, `ctx.str(values)` | body in `hl[syntax=sh-usage]`, leaves `flag`, `punct` |

The formatter:

| Site | Today | Now |
| --- | --- | --- |
| `_HelpFormatter.format` :3151-3162 | — | `cli-help` around `_CliFormatter(…).format(…)` |
| `_CliFormatter.__init__` :3354-3358 | five colours read once | removed; containers call `_UsageColors.read` |
| `_format_Heading` :3360-3385 | after unit 7: tints of `msg/text:paragraph` (:3362) and `msg/text:heading/section` (:3376); decoration `heading/section` (:3373); `_with_indent("msg/decoration:heading/section", …)` (:3375) | `paragraph` when headings are off; else `heading` with no `level`: `MARKER`, `_with_indent("marker", …)`, text in the scope's colour; the `:` and the level-1 indent unchanged |
| `_format_Usage` :3393-3424 | `msg/text:heading/section`; `self.base_color` | `usage`: prefix leaf `heading`, space `_UsageColors.read(ctx).base`; the custom usage highlighted under `usage`, `percent_format` at :3414 unchanged |
| `_build_usage` :3426-3554 | `self.*_color` | one `_UsageColors.read` under `usage`; `format_usage` called under `usage`; the subcommand metavar :3541-3545 inside `hl[syntax=sh-usage]` |
| `_format_HelpOpt` :3556-3591, `_format_HelpArg` :3593-3611 (`_format_metavar` inside `hl[syntax=sh-usage]`), `_format_HelpSubCommand` :3613-3637, `_format_CollapsedOpt` :3639-3665 (when it has flags) | `self.*_color` | whole method in `row`, one `_UsageColors.read` |
| `_make_lead_padding` :3681-3683 | `self.base_color` | `_make_lead_padding(lead, base)` |
| `_format_InheritedOpts` :3670 | `secondary_color` | unchanged: a colour name read as a leaf |
| `_ShortUsageFormatter.__colorized_str__` (after Task 8.3) | `_parse_option_help` called before `help` opens | called inside `help`, so the tail renders at `cli-error help tail` |

Every `with_base_color(self.base_color)` on a hook's output stays, with the container's `base`: an override that
returns uncoloured text still draws in the usage colour.

**Interfaces:**
- Consumes: `_UsageColors` (Task 8.3); unit 7's `Formatter.format` opening `doc` around the whole tree, `_format_Text`
  drawing in the open scope's colour, `_format_Raw` laying `ctx.get(COLOR)` under a raw node, and
  `_with_indent(color: str | None, s, /, *, continue_with_spaces=True)`, which reads `color` with `self.ctx.get_color`.
- Produces: the hook contract: `format_usage`, `format_metavar`, `format_alias_flags` read their token colours as
  leaves of `hl[syntax=sh-usage]` inside the open scope; `format_help_tail` opens `tail`; `format_default` opens `code`.
  Default rules `"cli-help heading": ["green", MARKER("")]`, `"cli-help tail": "dim"`,
  `"cli-error help tail": "primary_color dim"`.

- [ ] **Step 1: Write the failing test**

```python
class _HelpTheme(yuio.theme.Theme):
    rules = {
        "cli-help heading": yuio.color.Color.FORE_RED,
        "cli-help usage hl flag": yuio.color.Color.FORE_BLUE,
        "cli-help row hl flag": yuio.color.Color.FORE_MAGENTA,
        "cli-help row paragraph": yuio.color.Color.FORE_GREEN,
        "cli-help tail": yuio.color.Color.STYLE_DIM,
        "cli-help tail code": yuio.color.Color.FORE_YELLOW,
        # Last, so it would win the tie with `cli-help heading` if it matched.
        "heading[level=1]": [yuio.color.Color.FORE_CYAN, yuio.theme.MARKER("# ")],
    }


class TestHelpScopes:
    def test_help_screen_parts_take_their_rules(self):
        text = _help_screen(colored_ctx(_HelpTheme()))
        assert "Options:" in str(text).splitlines()
        assert color_at(text, "Usage:") == _code(_C.FORE_RED)
        assert color_at(text, "Options:") == _code(_C.FORE_RED)
        assert color_at(text, "-c", 0) == _code(_C.FORE_BLUE)
        assert color_at(text, "-c", 1) == _code(_C.FORE_MAGENTA)
        assert color_at(text, "How many.") == _code(_C.FORE_GREEN)
        assert color_at(text, "Alias: ") == _code(_D)
        assert color_at(text, "5.") == _code(_C.FORE_YELLOW | _D)

    @pytest.mark.parametrize("is_unicode", [True, False])
    def test_a_level_rule_does_not_reach_help_sections(self, is_unicode):
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.DefaultTheme(), is_unicode=is_unicode
        )
        lines = str(_help_screen(ctx)).splitlines()
        assert "Options:" in lines
        assert "Arguments:" in lines

    def test_an_uncolored_metavar_override_takes_the_usage_color(self):
        class Plain(yuio.cli.ParseOneOption[int]):
            def format_metavar(self, ctx, /):
                return yuio.string.ColorizedString(" <n>")

        class UsageTheme(yuio.theme.Theme):
            rules = {"cli-help usage hl": yuio.color.Color.FORE_BLUE}

        option = Plain(flags=["--n"], dest="n", parser=yuio.parse.Int(), required=True)
        formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
        formatter.add_command("prog", make_command("prog", options=[option]), [])
        text = colored_ctx(UsageTheme()).str(formatter)
        assert color_at(text, " <n>") == _code(_C.FORE_BLUE)
```

Replace the body of the fixture `TestMetavarNodes.ctx` with rules, so the hooks find their colours in
`hl[syntax=sh-usage]`; the tests that use it keep their assertions:

```python
theme = yuio.theme.Theme()
theme.add_rule("hl[syntax=sh-usage] metavar", self.METAVAR_C)
theme.add_rule("hl[syntax=sh-usage] punct", self.PUNCT_C)
theme.add_rule("hl[syntax=sh-usage] str", self.STR_C)
theme.add_rule("hl[syntax=sh-usage] value", self.VALUE_C)
return yuio.string.ReprContext.make_dummy(theme=theme)
```

Append to `_SCOPED` and add 4 to the count:

```python
    "colors:msg/text:heading/section",
    "colors:msg/text:help/tail",
    "unicode+ascii:heading/section",
    "extra:error-help-tail-is-dim",
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest test/test_cli.py test/test_theme.py -x -q -k "TestHelpScopes or TestMetavarNodes or TestDefaultLook"`
Expected: FAIL. `TestHelpScopes` reads `\x1b[m`; `TestMetavarNodes` reads the hooks' path colours as `Color.NONE`; the
default-look test fails on `colors:msg/text:heading/section`. `test_a_level_rule_does_not_reach_help_sections` passes
already: after unit 7, help headings open no `heading` scope, only a tint.

- [ ] **Step 3: Move the hooks**

Change the hook sites in the first table. `format_help_tail` keeps its body and only changes how it gets the base:

```python
with ctx.scope("tail"):
    with ctx.scope("hl", syntax="sh-usage"):
        base_color = ctx.get(yuio.theme.COLOR)
    res = _ColorizedString(base_color)
    # aliases and default as today, each re-based on base_color
```

The default value is not under `hl[syntax=sh-usage]`, so a rule for a usage token does not reach the tokens of its
repr. Now that the tail opens its own scopes, `_ShortUsageFormatter.__colorized_str__` moves its
`_parse_option_help` call back inside `help`, where Task 8.3 could not have it.

- [ ] **Step 4: Move the formatter**

Change the formatter sites in the second table. In `_format_Heading`, the paragraph tint at :3362 becomes
`with self.ctx.scope("paragraph"):`, and :3373-3376 (the decoration lookup, the `msg/decoration:heading/section`
indent and the `msg/text:heading/section` tint) become the block below. It opens `heading` with no `level` for every
heading, whatever `node.level` is:

```python
with self.ctx.scope("heading"):
    with self._with_indent("marker", self.ctx.get(yuio.theme.MARKER)):
        self._format_Text(node)
```

`_with_indent` reads `marker` as a leaf directly inside `heading`, which is what unit 7's `heading > marker` rule
matches.

- [ ] **Step 5: Add the rules**

In `DefaultTheme.rules`, under `# Command line`:

```python
"cli-help heading": ["green", MARKER("")],
"cli-help tail": "dim",
# A default value has no foreground of its own, so the note's green would reach it.
"cli-error help tail": "primary_color dim",
```

`cli-help heading` has two conditions and beats `heading`; help headings carry no `level`, so `heading[level=1]` never
matches them. `cli-help tail` stays `"dim"`, the record's baseline for that chain: nothing above it on the help screen
sets a foreground, and the tail's base (`primary_color` from `hl`) fills the default value's. Inside the note, `help`
sets green, and the default value, read at `cli-error help tail code`, would keep it: with `"dim"` alone
`TestDefaultColors::test_argument_error` fails on `"5."` with `\x1b[;32;1;2m` where today draws `\x1b[;39;1;2m`. `TestTheme` gains no colour rule here: its `doc heading` (bold) reaches help headings and "Usage:",
which sit inside `cli-help doc`, and it takes `MARKER("")` through `_slot_rules`.

Run: `uv run pytest test/test_cli.py test/test_parse.py test/test_app.py test/test_theme.py -x -q`
Expected: PASS, including every `TestDefaultColors` row.

- [ ] **Step 6: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 7: Commit**

```bash
git add yuio/cli.py yuio/app.py yuio/theme.py test/test_cli.py test/test_theme.py
git commit -m "Open cli-help around the help screen and read usage colours in their scopes"
```

### Task 8.5: Remove the paths nothing reads, and the unit gate

**Files:**
- Modify: `yuio/theme.py` (`DefaultTheme.colors`, `DefaultTheme.msg_decorations_ascii` and `_unicode`)
- Modify: `yuio/ext/ai/_data/guidance/references/theming.md` (line 96), and `io-output.md` (line 238) if unit 5 left it
- Modify: `CHANGELOG.md` (`## [Unreleased]` and the "Migrating to 3.0" table)
- Test: no new test; `TestDefaultColors` and the default-look test show that nothing read the deleted entries

**Interfaces:**
- Consumes: Tasks 8.1 to 8.4.
- Produces: `DefaultTheme` without the paths below.

- [ ] **Step 1: Check the record against today's tables**

Run: `uv run --no-sync python scripts/capture_theme_record --check`
Expected: passes.

- [ ] **Step 2: Confirm nothing reads the paths**

Run: `grep -rn -E 'msg/text:(code|heading/section|heading/note|error/note|help/tail)|hl/(punct|flag|prog|str|error|metavar|value)\b|heading/section' yuio examples test docs/source --include='*.py' --include='*.md' --include='*.rst' --exclude=theme_record.json`
Expected: only these hits, none of which reads one of the keys from `DefaultTheme`:

- `yuio/theme.py`: the `DefaultTheme.colors` entries and the two `heading/section` decorations Step 3 deletes, and the
  module docstring's path reference (`msg/decoration:heading/section`, `msg/text:code/{syntax}`,
  `.. decoration-path:: heading/section`, and the `hl/str/esc:python` example, which `hl/str\b` also matches). Unit 11
  rewrites that reference.
- `test/test_theme.py`: record ids, not keys: this unit's `_SCOPED` items (`colors:msg/text:heading/section` and the
  rest) and unit 5's `_LAID_UNDER = {"colors:hl/": "colors:msg/text:code"}`; unit 5's `_HL_COLOR_PATHS` list (its
  `hl/str/esc` matches `hl/str\b`), which asserts that those keys are absent; and the follow-ups'
  `is_readable("msg/text:code/sh-usage hl/punct:sh-usage", …)` cases, which test the script's function on key sets they
  build themselves.
- `yuio/ext/ai/_data/guidance/references/theming.md:96` and, if unit 5 left it, `io-output.md:238`: Step 4 fixes both.

Unit 6 writes `test_cli.py::TestErrorTags::test_a_flag_in_an_error_keeps_its_color` and
`test_desc.py::test_the_default_theme_colors_a_node_over_its_base` against colour names, so neither appears. Unit 6
converts the `setup_repr_hl` fixtures in `test/test_string.py` and `test/test_string_314.py` to rules, and Task 8.4
replaces `TestMetavarNodes.ctx`, so no test theme sets these keys any more. Any other hit is a reader: move it before
Step 3.

- [ ] **Step 3: Delete the entries**

From `DefaultTheme.colors`, each of these that is still present: `msg/text:code`, `msg/text:heading/section`,
`msg/text:heading/note`, `msg/text:error/note`, `msg/text:help/tail`, `hl/punct`, `hl/flag`, `hl/prog`, `hl/str`,
`hl/error`, `hl/metavar:sh-usage`, `hl/value:sh-usage`. From both decoration tables: `heading/section`. `TestTheme` has
none of them. `msg/text:heading`, `msg/text:error`, `msg/text:failure`, `msg/decoration` and
`msg/decoration:heading` stay: `yuio.io` and `ArgumentError.to_colorable` still read them.

- [ ] **Step 4: Fix the guidance**

In `theming.md:96`, drop "`heading/section` and" from the list of keys mapped to `""`. If `io-output.md:238` still
says a highlighter's canonical name looks up `msg/text:code/{syntax}` (unit 5 owns that passage, with the old
`highlight(…, theme=…)` call above it), make it say `hl[syntax={syntax}]`.

- [ ] **Step 5: Changelog**

Add to `## [Unreleased]`:

```markdown
- 💥 Command-line help and errors draw through theme scopes. The help screen
  opens `cli-help`, with the document formatter's `doc` inside it, then
  `usage`, `heading` (with no `level`) and `row`, and `tail` for an option's
  aliases and default value. Usage tokens read `flag`, `punct`, `metavar`,
  `prog` and `str` under `hl[syntax=sh-usage]`. A command-line error opens
  `cli-error`, with `echo`, `msg[tag=…]` and `help` for its "Help:" note. A
  parsing error's echo opens `echo`, and a config path in an error
  `hl[syntax=repr]`. The colors `msg/text:heading/section`,
  `msg/text:heading/note`, `msg/text:error/note`, `msg/text:help/tail`,
  `msg/text:code`, `hl/punct`, `hl/flag`, `hl/prog`, `hl/str`, `hl/error` and
  `hl/metavar:sh-usage`, and the decoration `heading/section`, are gone; set
  them with rules. An `Option` subclass that colors its usage by reading
  `ctx.get_color("hl/flag:sh-usage")` and the like draws no color now; read
  the leaf names under `ctx.scope("hl", syntax="sh-usage")`.
```

Add rows to the "Migrating to 3.0" table:

- `removed` | the colors `msg/text:heading/section`, `msg/text:heading/note`, `msg/text:error/note` and
  `msg/text:help/tail`, and the decoration `heading/section` | rules on `cli-help heading` (with `yuio.theme.MARKER` for
  the glyph), `cli-error help heading`, `cli-error help`, `cli-help tail` and `cli-error help tail`.
- `changed` | `ctx.get_color("hl/flag:sh-usage")`, `"hl/punct:sh-usage"` and the like in an `Option.format_usage`,
  `format_metavar` or `format_alias_flags` override | `with ctx.scope("hl", syntax="sh-usage"):` and
  `ctx.get_color("flag")`, `"punct"`, `"metavar"`, `"str"`.

- [ ] **Step 6: Run the unit gate**

Run:
- `poe lint`, `poe type`, `poe test`
- `uv run --isolated --no-default-groups --group test --python 3.10 pytest test/test_cli.py test/test_parse.py test/test_app.py test/test_string.py test/test_theme.py -x -q`
- the same with `--python 3.15t`
- `poe doc` (it needs `vhs`; if missing, say so in the report and carry on)
- `git diff --stat <unit base> -- test/regression_data`, where `<unit base>` is the commit before Task 8.1

Expected: all green; the last command prints nothing.

- [ ] **Step 7: Run the benchmark**

With `NO_COLOR`, `FORCE_COLOR`, `FORCE_NO_COLOR` and `YUIO_THEME_PATH` unset and CPUs 4 and 5 idle, run three times each,
alternating:

```bash
taskset -c 4 uv run --no-sync python scripts/bench_theme --repeat 15
taskset -c 4 uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme --repeat 15
```

Expected: no workload's median of three runs above the top of its band in
`docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md`. `help_screen` is the one to watch (bands
60.82–63.82 ms on 3.15, 99.55–101.43 ms on 3.10). If it is above, count `ctx.scope` calls per screen first: a hook that
opens `hl[syntax=sh-usage]` inside a caller's block, or a container that reads `_UsageColors` more than once, is the
likely cause.

- [ ] **Step 8: Commit**

```bash
git add yuio/theme.py yuio/ext/ai/_data/guidance/references/ CHANGELOG.md
git commit -m "Remove the help, error and usage paths nothing reads any more"
```
