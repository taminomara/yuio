# Theme Scopes and Selectors: Foundations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record today's default look, take a performance baseline, and land the new theme engine (scopes, selectors, typed slots, the resolver and the context operations) without changing anything Yuio draws.

**Architecture:** This plan covers units 1 to 4 of the feature plan. The engine is added beside today's path lookup in `yuio/theme.py`. A theme gains a `rules` table and one block per theme class, and compiles lazily into a rule index plus a tree of the chains it has seen. Both rendering contexts gain `scope`, `scopes`, `get_color`, `get` and `cache_key`. A temporary bridge keeps every colour path working, and `DefaultTheme` writes no rules yet, so recorded outputs stay byte-identical. Units 5 to 11, which move each module onto scopes and then delete paths, get a second plan once the maintainer has reviewed the record that Task 3 produces.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` (contracts under "Implementation Approach", units under "Work Units and Sequencing") and `docs/plans/theme-scopes-and-selectors/feature-specification.md`. Decisions: `artifacts/implementation-decision-log.md` (D-1 to D-22) and `artifacts/decision-log.md` (spec D1 to D40). Vocabulary: `artifacts/scope-model.md`.

## Global Constraints

- Python `>=3.10`. No new runtime dependency. Import `typing_extensions as _t` under `TYPE_CHECKING` and `from yuio import _typing as _t` otherwise, as every module does. Dataclasses may use `slots=True`.
- Nothing Yuio draws with its own themes changes in this plan. Every file under `test/regression_data/` stays byte-identical. `DefaultTheme` and `test/conftest.py::TestTheme` gain no rules.
- Three things do change for themes outside the repository once Task 10 lands, because colour names are then read through blocks, as the specification intends. No theme, test or example in the repository is affected.
  - A name set with `set_color` inside `__init__` or `for_term` loses to a derived class's table entry for the same name. Today the setter wins.
  - A name set with `set_color` from outside any class stays set when `for_term` sets it too. Today `for_term` wins, which is what happens to a colour that `yuio.theme.load()` reads from a theme file.
  - An empty-string key in `colors` no longer colours every lookup.
- The bridge: `Theme.get_color`, `to_color`, `get_msg_decoration`, the decoration tables and setters, `_set_color_if_not_overridden`, `RenderContext.set_color_path`, `set_color`, `reset_color` and every `*_decoration_path` parameter stay and keep working. Deleting them belongs to the second plan.
- While the bridge exists, a key of `colors` is an *old path* when it contains `/` or `:`, or when another key starts with it followed by `/` or `:` (today only `task`). Every other key that matches `name` is a *colour name*. Three rules follow, and each task that touches them repeats the one it needs:
  - Colour names are judged against the keys of the theme object's whole `colors` table, once each time the theme compiles. A class cannot judge them when it is created, because a derived class or a later `set_color` can add a path under a name.
  - A word in a colour's text that is not a colour name of the theme goes to today's lookup when the theme has it as a key or when it is not a `name`. Otherwise it adds nothing. So `resolve_color("task")` gives today's colour for `task`.
  - `colors`, `set_color` and `_set_color_if_not_overridden` raise no `ThemeError` in this plan. They parse colour text with the bridge on.
- Grammars, verbatim from the feature plan:

  ```text
  name        = [a-z][a-z0-9_-]*          scope names, color names, token steps, tag names
  attr-name   = [a-z][a-z0-9_]*           an attribute name, passed as a keyword argument
  value       = [A-Za-z0-9_:-]+           an attribute value a selector can test
  selector    = part (comb part)*
  comb        = WS+ | WS* ">" WS*         a space means "anywhere inside"; ">" means "directly inside"
  part        = (name | "*") ("[" attr-name "=" value "]")*
  color-text  = [item (SP+ item)*]        item = name | "#" HEX{6} | "bg#" HEX{6}; empty sets nothing
  names       = name (SP+ name)*          a scope written as a string: each name directly inside the one before
  ```

- Everything new lives in `yuio/theme.py`. `yuio.theme` imports only `yuio.color`, `yuio.term` and `yuio.util`. Every new public name goes into that module's `__all__` (`test/test_public_exports.py` enforces it; `poe lint` keeps the list in order) and gets a docstring.
- Identifiers and docstrings use the codebase's spelling, `color`. Plan prose uses `colour`.
- A theme is not changed after it is handed to Yuio. The read path takes no lock. Loop detection keeps its state on the call stack, and a shared cache holds finished values only.
- Comment etiquette from `AGENTS.md`: implementation detail in comments, not docstrings; no history, decisions or plan identifiers in comments; cut what a reader would call obvious.
- Each task ends with `poe lint` green and a commit, and each task that changes `yuio/` also with `poe type` green. `prek` skips untracked files, so a task that creates a file runs `git add -N` on it before linting. Commit messages are one imperative sentence, as in the repository's history.
- Line numbers in this plan refer to the code before Task 1. Earlier tasks move them, so find the named symbol.
- `poe doc` needs the `vhs` tool. Where it is missing, say so in the task report and carry on; do not count the step as passed.

## Review Focus

Inputs the spec implies and that are most likely to bite, each with the task whose tests pin it.

1. A selector with loose spacing, such as `"task>marker"` or `"  task  >  marker "`, parses the same as `"task > marker"`, while `"heading[level = 1]"` is rejected. Pinned in Task 4 (`test_spacing_round_a_joiner_does_not_matter`, `test_malformed_selectors_are_rejected`).
2. A theme class with no tables of its own between two classes that have them, and a class with two theme bases, still give one block per class, base first. Pinned in Task 7 (`test_a_class_without_tables_adds_no_block`, `test_two_bases_follow_the_linearized_ancestry`).
3. The same name twice in a chain, as with a list inside a list: `list` matches at both levels, `list list` only the inner one. Pinned in Task 8 (`test_a_repeated_name_matches_at_every_level`).
4. A decoration read on an ASCII terminal when the highest-ranked value has no ASCII form passes over to the next-ranked rule, and to the unset value when none has one. Pinned in Task 9 (`test_a_value_with_no_ascii_form_is_passed_over`).
5. An attribute value that looks like selector syntax, such as `"a b]"`, opens its scope without error and matches no attribute test; an integer value matches its text. Pinned in Task 10 (`test_an_odd_attribute_value_opens_a_scope_no_test_matches`, `test_an_integer_attribute_matches_its_text`).

## File Structure

No production module is created. Responsibilities after this plan:

| File | Change |
| --- | --- |
| `yuio/util.py` | Gains `line_width`, moved from `yuio/string.py`. |
| `yuio/string.py` | Re-exports `line_width`. `ReprContext` inherits the context base, dispatches `get_color` between the engine and the old lookup, gains `cache_key`, and `make_dummy` takes a theme and a terminal description. |
| `yuio/theme.py` | Gains the grammar parsers, `ThemeError`, the slot kinds and built-in slots, the `rules` table and blocks, `add_rule`, `resolve_color`, the compiled state, the node tree and the private context base. |
| `yuio/widget.py` | `RenderContext` inherits the context base, hands its chain to the string contexts it makes, and gains `cache_key`. |
| `scripts/bench_theme` | New. The hand-run benchmark. |
| `scripts/capture_theme_record` | New. Captures today's look into the record. It reads today's tables, so the second plan deletes it with them. |
| `test/theme_record.json` | New. The record of today's look. |
| `test/conftest.py` | Gains `terminal_kinds()`, shared by the capture script and the default-look test. |
| `test/test_utils.py`, `test/test_theme.py`, `test/test_string.py`, `test/test_widget.py` | New test classes, named in each task. |
| `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md` | New. The benchmark's numbers on `main` and after the engine lands. |
| `CHANGELOG.md` | One entry for the new public names. |

Names this plan fixes that the feature plan left open:

- The built-in slots: `MARKER`, `CHECK_MARK`, `KEY_LABEL`, `SEPARATOR`, `BREAK`, `OVERFLOW`, `SPINNER`, `SPINNER_STATIC`, `BAR_START`, `BAR_END`, `BAR_DONE`, `BAR_PENDING`, `BAR_TRANSITION`, `GRADIENT`, `RULER`. Task 5 gives each one's kind.
- `SPINNER_STATIC` is a second slot for the glyph a task shows when it is not running. Today that glyph (`⣿`) and the marker of a printed task line (`> `) differ, so one slot cannot hold both.
- A selector's leading and trailing whitespace is ignored.
- `Theme.rules`, read on a class, is that class's own table and not a merge with its bases.

Where this plan departs from what the feature plan pins:

- The bridge treats a plain-word key with paths under it, such as `task`, as an old path. The feature plan says a plain-word key is a colour to both lookups.
- `_Rule` carries `conditions`, where the feature plan shows one `rank` pair. A rule's sequence number is given when the theme compiles and is kept in the compiled index, never on the `_Rule`: one class's rules are shared by every theme object of that class, and the same rule can have a different number in each. `_Node` exposes `tint` as a method and `rules` and `color` as properties.
- `scopes("")` does nothing, like `scopes(None)`.
- The record gains a top-level `slots` object and entries with an `extra:` id, and `leaf` is optional in `read`.
- The record lists three surroundings cases as extras. The feature plan also names the ruler's message, widget frames and traceback text written in no colour; those are added when the maintainer reviews the record, since each needs a chain the owning unit has not chosen yet.

---

### Task 0: Branch

**Files:** none.

- [ ] **Step 1: Switch to the working branch**

```bash
git switch feat/theme-scopes-and-selectors
```

If the branch does not exist, create it from `main` with `git switch -c feat/theme-scopes-and-selectors main`.

- [ ] **Step 2: Make sure the planning documents are committed**

Run: `git status --short docs/plans/theme-scopes-and-selectors`
Expected: no output. If it lists anything, commit it first, so that a fresh worktree has this plan, the feature plan and the decision logs:

```bash
git add docs/plans/theme-scopes-and-selectors
git commit -m "Plan the implementation of theme scopes and selectors"
```

- [ ] **Step 3: Confirm the gate is green before any change**

Run: `poe test`
Expected: all passed. This pins the starting point; if it is red, stop and report.

---

## Unit 1: The width helper moves

### Task 1: `line_width` lives in `yuio.util`

**Files:**
- Modify: `yuio/util.py` (`__all__` at line 43, new function)
- Modify: `yuio/string.py:336-380` (the definition), `:210` (its `autofunction` entry), `:330` (`__all__`)
- Test: `test/test_utils.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `yuio.util.line_width(s: str, /) -> int`. `yuio.string.line_width` is the same object and stays in `yuio.string.__all__`.

- [ ] **Step 1: Write the failing test**

Add to `test/test_utils.py`:

```python
import yuio.string
import yuio.util


def test_line_width_lives_in_util_and_string_reexports_it():
    assert yuio.string.line_width is yuio.util.line_width
    assert yuio.util.line_width("abc") == 3
    assert yuio.util.line_width("🌍") == 2
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest test/test_utils.py -x -q -k line_width`
Expected: FAIL with `AttributeError: module 'yuio.util' has no attribute 'line_width'`.

- [ ] **Step 3: Move `line_width(s: str, /) -> int` into `yuio/util.py`**

Move the function with its docstring and comments, plus any private helper only it uses. `yuio/util.py` must not import `yuio.string`. In `yuio/string.py`, import it with `from yuio.util import line_width` and keep `"line_width"` in `__all__`. Add `"line_width"` to `yuio.util.__all__`, and list it wherever that module's docstring lists its functions. Keep the `autofunction` entry in `yuio/string.py`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_utils.py test/test_string.py test/test_public_exports.py test/test_widget.py yuio/util.py yuio/string.py -x -q`
Expected: PASS. The two module paths run the doctest that moves with the function.

Run: `poe lint && poe type && poe doc`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add yuio/util.py yuio/string.py test/test_utils.py
git commit -m "Move line_width to yuio.util"
```

---

## Unit 3: The benchmark and its baseline

Units 2 and 3 do not depend on each other. The benchmark comes first here because it is the smaller task.

### Task 2: A hand-run benchmark and its numbers on today's code

**Files:**
- Create: `scripts/bench_theme` (executable, shebang `#! /usr/bin/env python`, like `scripts/check_file_headers`)
- Create: `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md`

**Interfaces:**
- Consumes: public API, plus `rc._override_wh` as the test fixtures use it, so the script keeps running as later units change internals.
- Produces: `scripts/bench_theme [--repeat N]`. It prints one line per workload, `name | median ms | min ms | max ms`, and a last line `import yuio.theme | median self ms`. `N` defaults to 15. Task 10a adds one more line after it, `import yuio.theme (gc off)`, taken with the collector disabled.

This task has no test cycle: the script is the measuring tool. Its check is that it runs on both interpreters.

- [ ] **Step 1: Write the script with these six workloads**

Each workload is a function that takes a terminal and a theme and returns nothing. The harness builds a fresh `DefaultTheme()` per run, times each workload `N` times with `time.perf_counter`, and prints the median, the minimum and the maximum.

```python
def make_term() -> yuio.term.InteractiveTerm:
    return yuio.term.InteractiveTerm(
        io.StringIO(), io.StringIO(),
        color_support=yuio.term.ColorSupport.ANSI_TRUE,
        ostream_is_tty=True, istream_is_tty=True, is_same_device=True, is_unicode=True,
    )

def ctx_for(term, theme):
    return yuio.string.ReprContext(term=term, theme=theme, width=100)

def highlight(term, theme):                       # 1. highlight the 1900-line yuio/hl.py
    ctx_for(term, theme).str(yuio.string.Hl(HL_SOURCE, syntax="python"))

def markdown(term, theme):                        # 2. CONTRIBUTING.md and README.md as Markdown
    ctx_for(term, theme).str(yuio.string.Md(MD_SOURCE))

def messages(term, theme):                        # 3. 1000 messages: a tag, a backtick span, a highlighted repr
    ctx = ctx_for(term, theme)
    for _ in range(1000):
        yuio.string.colorize(
            "Processing <c note>%s</c>: `%s` took %#r",
            "item", "--flag", {"a": [1, 2, 3], "b": "x"}, ctx=ctx,
        )

def choice(term, theme):                          # 4. a 60-option Choice, 100 frames
    rc = yuio.widget.RenderContext(term, theme)
    rc._override_wh = (100, 30)
    widget = yuio.widget.Choice(
        [yuio.widget.Option(i, f"option {i}", comment="note") for i in range(60)]
    )
    for _ in range(100):
        rc.prepare()
        widget.layout(rc)
        widget.draw(rc)
        rc.render()

def tasks(term, theme):                           # 5. five tasks with progress bars, 300 frames
    rc = yuio.widget.RenderContext(term, theme)
    rc._override_wh = (100, 30)
    items = [yuio.widget.Task("Downloading %s", f"file-{i}") for i in range(5)]
    for item in items:
        item.status = yuio.widget.Task.Status.RUNNING
        item.progress(3, 10)
    layout = yuio.widget.VerticalLayout(*items)
    for _ in range(300):
        rc.prepare()
        layout.layout(rc)
        layout.draw(rc)
        rc.render()

def help_screen(term, theme):                     # 6. a command-line help screen, 20 times
    sink = io.StringIO()
    with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        for _ in range(20):
            try:
                HELP_APP.run(["--help"])
            except SystemExit:
                pass
```

`HL_SOURCE` is the text of `yuio/hl.py`. `MD_SOURCE` is `CONTRIBUTING.md` followed by `README.md`. `HELP_APP` is a `yuio.app.app` function with a docstring that holds a paragraph, a backtick span and a two-item list, and with twelve keyword parameters of types `str`, `int`, `bool` and `pathlib.Path`; none may be named `verbose`, `help`, `color`, `interactive` or `completions`, which Yuio already defines. Resolve the three paths from the script's own location so it runs from any directory.

The import line runs `sys.executable -X importtime -c "import yuio.theme"` in a subprocess `N` times, reads the self time on the `yuio.theme` line from stderr, and prints the median in milliseconds.

The script writes its lines with `sys.stdout.write`; the repository's lint rules ban `print` outside `test/`, `examples/` and `docs/`.

- [ ] **Step 2: Run it on both interpreters**

Run: `uv run --no-sync python scripts/bench_theme`
Expected: seven lines, one per workload and one for the import, each with a number greater than zero.

Run: `uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme`
Expected: the same seven lines under Python 3.10.

- [ ] **Step 3: Record the baseline**

Write `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md` with: the commit the numbers were taken at (`git rev-parse --short HEAD`), the machine's CPU model, and one table per interpreter holding the script's output under the heading `## Baseline on main`. State the pass criteria from the feature plan below the tables: no workload slower than its baseline beyond the spread these runs show, and the import of `yuio.theme` at most 1 ms above its baseline.

- [ ] **Step 4: Lint the new files**

```bash
git add -N scripts/bench_theme docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md
poe lint
```

Expected: green.

- [ ] **Step 5: Commit**

```bash
git add scripts/bench_theme docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md
git commit -m "Add a hand-run benchmark for theme lookups and record its baseline"
```

---

## Unit 2: The record of today's look

### Task 3: Capture every entry of today's default theme and the chain that replaces it

**Files:**
- Create: `scripts/capture_theme_record` (executable, shebang `#! /usr/bin/env python`)
- Create: `test/theme_record.json` (written by the script)
- Modify: `test/conftest.py` (new function `terminal_kinds`)
- Test: `test/test_theme.py` (new class `TestThemeRecord`)

**Interfaces:**
- Consumes: today's `DefaultTheme` tables and `Theme.get_color`; `make_palette` from `test/conftest.py`.
- Produces:
  - `test.conftest.terminal_kinds() -> dict[str, tuple[yuio.term.ColorSupport, yuio.term.TerminalPalette | None]]`, with exactly these keys in this order: `no-palette`, `256-dark`, `256-light`, `256-unknown`, `true-dark`, `true-light`, `true-unknown`.
  - `test/theme_record.json`: an object with `terminals` (those seven names), `slots` (built-in slot name to kind), and `entries`, each of one of these shapes:

    ```json
    {"id": "colors:msg/text:info", "chain": [["msg", {"tag": "info"}]], "read": "color",
     "baseline": {"no-palette": "<Color fore=<ColorValue 9>>", "256-dark": "..."}}
    {"id": "colors:task/progressbar/done/start", "chain": [["task", {}], ["bar", {}], ["done", {}]],
     "read": {"slot": "yuio.theme.GRADIENT", "field": "start"}, "baseline": {"no-palette": "...", "256-dark": "..."}}
    {"id": "unicode+ascii:heading/1", "chain": [["heading", {"level": "1"}]],
     "read": {"slot": "yuio.theme.MARKER", "leaf": "marker"}, "baseline": {"unicode": "⣿ ", "ascii": "# "}}
    {"id": "unicode+ascii:hr/2/left_end", "chain": [["hr", {"weight": "2"}]],
     "read": {"slot": "yuio.theme.RULER", "field": "left_end"}, "baseline": {"unicode": "╸", "ascii": " "}}
    {"id": "colors:msg/text:thematic_break", "removed": "nothing reads it"}
    ```

    A colour baseline is `repr()` of today's finished colour for each terminal kind. A decoration baseline is today's string from each table, `""` when a table lacks the key.

- [ ] **Step 1: Add `terminal_kinds` to `test/conftest.py`**

```python
def terminal_kinds() -> dict[
    str, tuple[yuio.term.ColorSupport, yuio.term.TerminalPalette | None]
]:
    dark = make_palette()
    light = dataclasses.replace(
        dark,
        background=yuio.color.ColorValue.from_hex("#FFCFCF"),
        foreground=yuio.color.ColorValue.from_hex("#00240A"),
        lightness=yuio.term.Lightness.LIGHT,
    )
    unknown = make_palette(lightness=yuio.term.Lightness.UNKNOWN)
    c256 = yuio.term.ColorSupport.ANSI_256
    true = yuio.term.ColorSupport.ANSI_TRUE
    return {
        "no-palette": (true, None),
        "256-dark": (c256, dark),
        "256-light": (c256, light),
        "256-unknown": (c256, unknown),
        "true-dark": (true, dark),
        "true-light": (true, light),
        "true-unknown": (true, unknown),
    }
```

The light palette is the one `test/test_theme.py` builds as `palette_light`; make that module use `terminal_kinds()["true-light"][1]` so the two cannot drift.

- [ ] **Step 2: Write the failing tests**

Add to `test/test_theme.py` (it needs `import json` and `import re`, and `terminal_kinds` from `.conftest`):

```python
@pytest.fixture(scope="module")
def record():
    path = pathlib.Path(__file__).parent / "theme_record.json"
    return json.loads(path.read_text(encoding="utf-8"))


class TestThemeRecord:
    def test_terminals(self, record):
        assert record["terminals"] == list(terminal_kinds())

    def test_slots(self, record):
        assert record["slots"] == {
            "MARKER": "TextSlot",
            "CHECK_MARK": "TextSlot",
            "KEY_LABEL": "TextSlot",
            "SEPARATOR": "TextSlot",
            "BREAK": "TextSlot",
            "OVERFLOW": "CharSlot",
            "SPINNER": "FramesSlot",
            "SPINNER_STATIC": "CharSlot",
            "BAR_START": "TextSlot",
            "BAR_END": "TextSlot",
            "BAR_DONE": "CharSlot",
            "BAR_PENDING": "CharSlot",
            "BAR_TRANSITION": "FramesSlot(width=1)",
            "GRADIENT": "GradientSlot",
            "RULER": "RulerSlot",
        }

    def test_every_theme_entry_is_recorded_once(self, record):
        ids = [entry["id"] for entry in record["entries"]]
        assert len(ids) == len(set(ids))
        theme = yuio.theme.DefaultTheme()
        decorations = {*theme.msg_decorations_unicode, *theme.msg_decorations_ascii}
        expected = {f"colors:{key}" for key in theme.colors}
        expected |= {f"unicode+ascii:{key}" for key in decorations}
        assert expected <= set(ids)
        assert {i for i in ids if i.startswith("extra:")} == {
            "extra:help-bar-hint-is-muted",
            "extra:admonition-title-ignores-quote",
            "extra:marker-ignores-message-color",
        }
        assert len(ids) == 285 + 77 + 3

    def test_entries_are_well_formed(self, record):
        name = re.compile(r"[a-z][a-z0-9_-]*\Z")
        attr_name = re.compile(r"[a-z][a-z0-9_]*\Z")
        value = re.compile(r"[A-Za-z0-9_:-]+\Z")
        chains = []
        for entry in record["entries"]:
            if "removed" in entry:
                assert set(entry) == {"id", "removed"}
                continue
            assert set(entry) == {"id", "chain", "read", "baseline"}
            for scope, attrs in entry["chain"]:
                assert name.match(scope), entry["id"]
                for key, val in attrs.items():
                    assert attr_name.match(key), entry["id"]
                    assert value.match(val), entry["id"]
            read = entry["read"]
            per_terminal = read == "color" or read["slot"] == "yuio.theme.GRADIENT"
            if per_terminal:
                assert list(entry["baseline"]) == record["terminals"], entry["id"]
            else:
                assert set(entry["baseline"]) == {"unicode", "ascii"}, entry["id"]
            if read != "color":
                assert read["slot"].removeprefix("yuio.theme.") in record["slots"]
            chains.append(json.dumps([entry["chain"], read], sort_keys=True))
        assert len(chains) == len(set(chains))

    def test_spot_checks(self, record):
        by_id = {entry["id"]: entry for entry in record["entries"]}
        assert by_id["colors:msg/text:thematic_break"] == {
            "id": "colors:msg/text:thematic_break",
            "removed": "nothing reads it",
        }
        assert by_id["colors:note"]["chain"] == [["note", {}]]
        assert by_id["colors:term/bright_blue"]["chain"] == [["term_bright_blue", {}]]
        assert by_id["colors:menu/text/comment:choice/active/original"]["chain"] == [
            ["widget", {}],
            ["grid", {}],
            ["option", {"active": "yes", "kind": "original"}],
            ["aside", {}],
        ]
        heading = by_id["unicode+ascii:heading/1"]
        assert heading["chain"] == [["heading", {"level": "1"}]]
        assert heading["read"] == {"slot": "yuio.theme.MARKER", "leaf": "marker"}
        assert heading["baseline"] == {"unicode": "⣿ ", "ascii": "# "}
        ruler = by_id["unicode+ascii:hr/2/left_end"]
        assert ruler["read"] == {"slot": "yuio.theme.RULER", "field": "left_end"}
        assert ruler["baseline"] == {"unicode": "╸", "ascii": " "}
        overflow = by_id["unicode+ascii:overflow"]
        assert overflow["chain"] == []
        assert overflow["read"] == {"slot": "yuio.theme.OVERFLOW"}
        start = by_id["colors:task/progressbar/done/start"]
        assert start["chain"] == [["task", {}], ["bar", {}], ["done", {}]]
        assert start["read"] == {"slot": "yuio.theme.GRADIENT", "field": "start"}
        assert "0000FF" in start["baseline"]["true-dark"]
        assert start["baseline"]["256-dark"] == start["baseline"]["no-palette"]
        muted = by_id["extra:help-bar-hint-is-muted"]
        assert muted["baseline"] == by_id["colors:menu/text/help_info:help"]["baseline"]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestThemeRecord`
Expected: FAIL with `FileNotFoundError` for `test/theme_record.json`.

- [ ] **Step 4: Write `scripts/capture_theme_record`**

The script puts the repository root first on `sys.path`, imports `terminal_kinds` from `test.conftest`, and builds one adapted theme per terminal kind:

```python
theme = yuio.theme.DefaultTheme().for_term(yuio.term.Term(io.StringIO(), color_support=support), palette)
```

For each key of `DefaultTheme().colors` it expands the first matching row of `COLORS`, and for each key of either decoration table the first matching row of `DECORATIONS`. A pattern must match the whole key. `{1}` and `{2}` stand for the pattern's groups. A template is one of:

```text
removed: REASON                     the entry is recorded as removed
CHAIN                               read "color"
CHAIN -> SLOT                       read {"slot": "yuio.theme.SLOT"}
CHAIN -> SLOT.FIELD                 the same, plus "field": FIELD
CHAIN -> SLOT @LEAF                 the same, plus "leaf": LEAF
CHAIN  = PART (" " PART)*           may be empty
PART   = name ("[" attr-name "=" value "]")*
```

A colour or gradient baseline is `repr(theme.get_color(key))` for each kind, in the order of `terminal_kinds()`. A decoration baseline is the key's string in each table. Each row of `EXTRAS` becomes an entry with that id, that chain, `"read": "color"`, and the baseline of the old path in its third column.

The tables, which are the decisions this task records:

```python
NAME = r"[a-z][a-z0-9_-]*"

COLORS = [
    (r"term/(\w+)", "term_{1}"),
    (r"msg/decoration", "marker"),
    (r"msg/decoration:heading", "heading marker"),
    (r"msg/decoration:thematic_break", "doc break"),
    (r"msg/text:thematic_break", "removed: nothing reads it"),
    (r"msg/text:code", "hl"),
    (r"msg/text:heading", "heading"),
    (r"msg/text:heading/1", "heading[level=1]"),
    (r"msg/text:heading/section", "cli-help heading"),
    (r"msg/text:heading/note", "cli-error help heading"),
    (r"msg/text:error/note", "cli-error help"),
    (r"msg/text:help/tail", "cli-help tail"),
    (r"msg/text:question", "question"),
    (r"menu/text:question", "widget question"),
    (r"msg/text/details:question", "question details"),
    (r"menu/text/details:question", "widget question details"),
    (r"msg/text:(error|warning|success|failure|info)", "msg[tag={1}]"),
    (r"msg/text:admonition/(title|body)", "doc admonition {1}"),
    (r"msg/text:admonition/(title|body)/([\w-]+)", "doc admonition[kind={2}] {1}"),
    (r"log/(\w+)", "log field[name={1}]"),
    (r"log/(\w+):(\w+)", "log[level={2}] field[name={1}]"),
    (r"task", "task sep"),
    (r"task/heading", "task"),
    (r"task/decoration", "task marker"),
    (r"task/decoration:(\w+)", "task[status={1}] marker"),
    (r"task/progress", "task progress"),
    (r"task/comment", "task aside"),
    (r"task/log", "task pane"),
    (r"task/progressbar/(done|pending)", "task bar {1}"),
    (r"task/progressbar/done/(start|end)", "task bar done -> GRADIENT.{1}"),
    (r"hl/(kwd|str|punct|comment|lit|type|key|anchor|prog|flag|meta|added|removed|error|doctest_marker)", "hl {1}"),
    (r"hl/str/esc", "hl str esc"),
    (r"hl/doctest_marker/continue", "hl doctest_marker continue"),
    (r"hl/(metavar|value):sh-usage", "hl[syntax=sh-usage] {1}"),
    (r"tb/heading", "traceback heading"),
    (r"tb/message", "traceback message"),
    (r"tb/frame/lib", "traceback frame[origin=lib]"),
    (r"tb/frame/(usr|lib)/file/module", "traceback frame[origin={1}] func"),
    (r"tb/frame/(usr|lib)/file/line", "traceback frame[origin={1}] lineno"),
    (r"tb/frame/(usr|lib)/file/path", "traceback frame[origin={1}] path"),
    (r"tb/frame/(usr|lib)/code", "traceback frame[origin={1}] hl[syntax=py]"),
    (r"tb/frame/(usr|lib)/highlight", "traceback frame[origin={1}] error"),
    (r"menu/text", "widget"),
    (r"menu/text/heading", "widget help-menu heading"),
    (r"menu/text:question/error", "widget question msg[tag=error]"),
    (r"menu/text/help_info:help", "widget help-bar hint"),
    (r"menu/text/help_msg:help", "widget help-bar action"),
    (r"menu/text/help_key:help", "widget help-bar action kbd"),
    (r"menu/text/help_sep:help", "widget help-bar action sep"),
    (r"menu/text/help_key:help_menu", "widget help-menu action kbd"),
    (r"menu/text/help_sep:help_menu", "widget help-menu action sep"),
    (r"menu/text/esc", "widget input esc"),
    (r"menu/text/error", "widget input error"),
    (r"menu/text/placeholder", "widget input placeholder"),
    (r"menu/text/comment", "widget grid option aside"),
    (r"menu/text/comment:choice/normal/(\w+)", "widget grid option[kind={1}] aside"),
    (r"menu/text/comment:choice/active/(\w+)", "widget grid option[active=yes][kind={1}] aside"),
    (r"menu/text:choice/active", "widget grid option[active=yes]"),
    (r"menu/text:choice/active/selected", "widget grid option[active=yes][selected=yes]"),
    (r"menu/text:choice/normal/selected", "widget grid option[selected=yes]"),
    (r"menu/text:choice/normal/(\w+)", "widget grid option[kind={1}]"),
    (r"menu/text/(prefix|suffix):choice/normal", "widget grid option {1}"),
    (r"menu/text/(prefix|suffix):choice/normal/selected", "widget grid option[selected=yes] {1}"),
    (r"menu/text/(prefix|suffix):choice/active", "widget grid option[active=yes] {1}"),
    (r"menu/text/(prefix|suffix):choice/active/selected", "widget grid option[active=yes][selected=yes] {1}"),
    (r"menu/text:choice/status_line", "widget grid status"),
    (r"menu/text:choice/status_line/number", "widget grid status number"),
    (r"menu/decoration", "widget marker"),
    (r"menu/decoration/comment", "widget grid option aside punct"),
    (r"menu/decoration:question", "widget question marker"),
    (r"menu/decoration:question/error", "widget question msg[tag=error] marker"),
    (r"menu/decoration:choice/normal", "widget grid option marker"),
    (r"menu/decoration:choice/normal/selected", "widget grid option[selected=yes] marker"),
    (r"menu/decoration:choice/active/selected", "widget grid option[active=yes][selected=yes] marker"),
    (r"role/unknown", "doc role"),
    (r"role/cli/(\w+)", "doc role[name=cli:{1}]"),
    (r"role/(\w+)/(accelerator|variable)", "doc role[name={1}] {2}"),
    (r"role/(\w+)", "doc role[name={1}]"),
    (rf"({NAME})", "{1}"),
]

DECORATIONS = [
    (r"heading/section", "cli-help heading -> MARKER @marker"),
    (r"heading/(\d+)", "heading[level={1}] -> MARKER @marker"),
    (r"question", "question -> MARKER @marker"),
    (r"menu/question/decoration", "widget question -> MARKER @marker"),
    (r"menu/question/decoration_error", "widget question msg[tag=error] -> MARKER @marker"),
    (r"task", "task -> MARKER @marker"),
    (r"task/log", "task pane -> MARKER @marker"),
    (r"thematic_break", "doc break -> BREAK"),
    (r"list", "doc list item -> MARKER @marker"),
    (r"quote", "doc quote -> MARKER @marker"),
    (r"code", "doc codeblock -> MARKER @marker"),
    (r"admonition/(title|body)", "doc admonition {1} -> MARKER @marker"),
    (r"overflow", "-> OVERFLOW"),
    (r"progress_bar/start_symbol", "task bar -> BAR_START"),
    (r"progress_bar/end_symbol", "task bar -> BAR_END"),
    (r"progress_bar/done_symbol", "task bar -> BAR_DONE @done"),
    (r"progress_bar/pending_symbol", "task bar -> BAR_PENDING @pending"),
    (r"progress_bar/transition_pattern", "task bar -> BAR_TRANSITION @done"),
    (r"spinner/pattern", "task[status=running] -> SPINNER @marker"),
    (r"spinner/static_symbol", "task -> SPINNER_STATIC @marker"),
    (r"menuselection_separator", "doc role[name=menuselection] -> SEPARATOR @sep"),
    (r"hr/(\d+)/(\w+)", "hr[weight={1}] -> RULER.{2}"),
    (r"menu/choice/decoration/active_item", "widget grid option[active=yes] -> MARKER @marker"),
    (r"menu/choice/decoration/selected_item", "widget grid option[selected=yes] -> CHECK_MARK @marker"),
    (r"menu/choice/decoration/deselected_item", "widget grid option[selected=no] -> CHECK_MARK @marker"),
    (r"menu/input/decoration", "widget input -> MARKER @marker"),
    (r"menu/input/decoration_search", "widget search input -> MARKER @marker"),
    (r"menu/help/decoration", "widget help-menu -> MARKER @marker"),
    (r"menu/help/key/(\w+)", "kbd[key={1}] -> KEY_LABEL"),
]

# id, chain, the old path whose color today's code shows there
EXTRAS = [
    ("extra:help-bar-hint-is-muted", "widget help-bar hint hl[syntax=sh-usage] metavar", "menu/text/help_info:help"),
    ("extra:admonition-title-ignores-quote", "doc quote admonition[kind=warning] title", "msg/text:admonition/title/warning"),
    ("extra:marker-ignores-message-color", "msg[tag=error] marker", "msg/decoration:error"),
]
```

`SLOTS` is the mapping `test_slots` asserts. The script writes the file as UTF-8 with `ensure_ascii=False`, `indent=1`, entries sorted by id, and a trailing newline. It fails with a message naming the key when a key matches no row. It writes one summary line with `sys.stdout.write`.

- [ ] **Step 5: Capture the record**

Run: `uv run --no-sync python scripts/capture_theme_record`
Expected: `365 entries: 285 colors, 77 decorations, 3 extras; 1 removed`, and `test/theme_record.json` exists.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest test/test_theme.py -x -q`
Expected: PASS.

```bash
git add -N scripts/capture_theme_record test/theme_record.json
poe lint
```

Expected: green.

- [ ] **Step 7: Commit**

```bash
git add scripts/capture_theme_record test/theme_record.json test/conftest.py test/test_theme.py
git commit -m "Record today's default look and the chain that replaces each theme entry"
```

- [ ] **Step 8: Hand the record to the maintainer**

Tell the maintainer that `test/theme_record.json` and the tables in `scripts/capture_theme_record` are ready for review. This is open item OI-1 of the specification. Say that the review should also add the surroundings cases the record does not list yet: the ruler's message, widget frames, and traceback text written in no colour. This plan does not wait for the review; the second plan does.

---

## Unit 4: The engine

### Task 4: Grammar and `ThemeError`

**Files:**
- Modify: `yuio/theme.py` (new code after the warning classes at line 579; `__all__` at line 561)
- Test: `test/test_theme.py` (new class `TestGrammar`)

**Interfaces:**
- Consumes: `yuio.color.Color.fore_from_hex`, `back_from_hex`.
- Produces:
  - `class ThemeError(ValueError)`, public.
  - `_Part`, a frozen dataclass with slots: `name: str | None` (`None` is `*`), `tests: tuple[tuple[str, str], ...]` (attribute name and value, sorted by name), `direct: bool = False` (`>` on its left).
  - `_parse_selector(text: str, /) -> tuple[_Part, ...]`, raising `ThemeError`.
  - `_conditions(parts: tuple[_Part, ...], /) -> int`: one per name and one per attribute test.
  - `_ColorText = tuple[str | yuio.color.Color, ...]`: colour names to look up, and colour values for codes.
  - `_parse_color_text(text: str, /, *, allow_paths: bool = False) -> _ColorText`, raising `ThemeError`. With `allow_paths=True` a word that is neither a name nor a code is kept as a string for the old lookup.
  - `_parse_names(text: str, /) -> tuple[str, ...]`, raising `ValueError`. It splits on any run of whitespace, so leading, trailing and repeated spaces do not matter, and empty or blank text gives an empty tuple.
  - `_is_name(text: str, /) -> bool`.

- [ ] **Step 1: Write the failing tests**

```python
P = yuio.theme._Part


class TestGrammar:
    def test_theme_error_is_a_value_error(self):
        assert issubclass(yuio.theme.ThemeError, ValueError)

    @pytest.mark.parametrize(
        ("text", "parts"),
        [
            ("kbd", (P("kbd", ()),)),
            ("*", (P(None, ()),)),
            ("help-bar hint *", (P("help-bar", ()), P("hint", ()), P(None, ()))),
            ("task > marker", (P("task", ()), P("marker", (), True))),
            (
                "log[level=info] field[name=asctime]",
                (P("log", (("level", "info"),)), P("field", (("name", "asctime"),))),
            ),
            ("role[name=cli:cmd]", (P("role", (("name", "cli:cmd"),)),)),
            ("*[level=1]", (P(None, (("level", "1"),)),)),
            (
                "option[selected=yes][active=yes]",
                (P("option", (("active", "yes"), ("selected", "yes"))),),
            ),
        ],
    )
    def test_selectors(self, text, parts):
        assert yuio.theme._parse_selector(text) == parts

    @pytest.mark.parametrize("text", ["task>marker", "  task  >  marker ", "task\t>\tmarker"])
    def test_spacing_round_a_joiner_does_not_matter(self, text):
        assert yuio.theme._parse_selector(text) == yuio.theme._parse_selector("task > marker")

    @pytest.mark.parametrize(
        "text",
        ["", " ", "help-bar >", "> a", "a > > b", "msg/text:info", "heading[level = 1]",
         "a[b]", "a[=c]", "a[b=]", "A", "a b[", "a,b", "a[b-c=1]", "a[b=c d]", "**"],
    )
    def test_malformed_selectors_are_rejected(self, text):
        with pytest.raises(yuio.theme.ThemeError):
            yuio.theme._parse_selector(text)

    def test_conditions_count_names_and_attribute_tests(self):
        count = lambda text: yuio.theme._conditions(yuio.theme._parse_selector(text))
        assert count("*") == 0
        assert count("help-bar hint *") == 2
        assert count("task > marker") == 2
        assert count("option[selected=yes][active=yes]") == 3

    def test_color_text(self):
        parse = yuio.theme._parse_color_text
        assert parse("bold accent_color") == ("bold", "accent_color")
        assert parse("") == ()
        assert parse("  bold  ") == ("bold",)
        assert parse("#ff8800 bg#202020") == (
            yuio.color.Color.fore_from_hex("#ff8800"),
            yuio.color.Color.back_from_hex("#202020"),
        )

    @pytest.mark.parametrize("text", ["bold;red", "msg/text:info", "#ff88", "bg#zzzzzz", "Bold"])
    def test_malformed_color_text_is_rejected(self, text):
        with pytest.raises(yuio.theme.ThemeError):
            yuio.theme._parse_color_text(text)

    def test_allow_paths_keeps_a_color_path_as_a_word(self):
        assert yuio.theme._parse_color_text("msg/text:info bold", allow_paths=True) == (
            "msg/text:info",
            "bold",
        )

    def test_names(self):
        assert yuio.theme._parse_names("help-bar hint") == ("help-bar", "hint")
        assert yuio.theme._parse_names("  help-bar \t hint ") == ("help-bar", "hint")
        assert yuio.theme._parse_names("") == ()
        assert yuio.theme._parse_names("  ") == ()
        for text in ["msg/text", "a[b=c]", "A", "#ff0000", "a > b"]:
            with pytest.raises(ValueError):
                yuio.theme._parse_names(text)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestGrammar`
Expected: FAIL with `AttributeError: module 'yuio.theme' has no attribute '_Part'`.

- [ ] **Step 3: Implement the grammar in `yuio/theme.py`**

Add `ThemeError` with the docstring "A mistake in a theme, raised where it is written.", then `_Part`, `_ColorText` and the five functions with the signatures above. Compile each regular expression once at module level. A `ThemeError` from a parser quotes the text and says what is wrong with it; the caller adds where the text was written. Add `"ThemeError"` to `__all__`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_theme.py test/test_public_exports.py -x -q`
Expected: PASS.

Run: `poe lint && poe type`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Add the selector, color text and name grammars for themes"
```

---

### Task 5: Slot kinds and the built-in slots

**Files:**
- Modify: `yuio/theme.py` (after the grammar; `__all__`)
- Test: `test/test_theme.py` (new class `TestSlots`)

**Interfaces:**
- Consumes: `ThemeError`, `_ColorText`, `_parse_color_text` from Task 4; `yuio.util.line_width` from Task 1.
- Produces, all public unless marked:

  ```python
  T = _t.TypeVar("T")

  class Slot(abc.ABC, _t.Generic[T]):
      @property
      @abc.abstractmethod
      def unset(self) -> T: ...
      def _declare(self, value: object, ascii_form: object | None, /) -> SlotValue: ...
      def _resolve(self, value: _t.Any, color_of: _t.Callable[[_ColorText], yuio.color.Color], /) -> T: ...

  class StackingSlot(Slot[T]):
      @abc.abstractmethod
      def stack(self, lower: T, higher: T, /) -> T: ...

  class InheritingSlot(Slot[T]):
      @abc.abstractmethod
      def inherit(self, outer: T, own: T, /) -> T: ...

  @_t.final
  class SlotValue:              # private fields: _slot, _value, _ascii (None when there is no ASCII form)
      ...

  class TextSlot(Slot[str]):
      def __call__(self, value: str, /, *, ascii: str | None = None) -> SlotValue: ...
  class CharSlot(Slot[str]):
      def __call__(self, value: str, /, *, ascii: str | None = None) -> SlotValue: ...
  class FramesSlot(Slot[_t.Sequence[str]]):
      def __init__(self, *, width: int | None = None) -> None: ...
      def __call__(self, value: _t.Sequence[str], /, *, ascii: _t.Sequence[str] | None = None) -> SlotValue: ...
  class RulerSlot(Slot[RulerParts]):
      def __call__(self, value: RulerParts, /, *, ascii: RulerParts | None = None) -> SlotValue: ...
  class GradientSlot(Slot[tuple[yuio.color.Color, yuio.color.Color]]):
      def __call__(self, start: str | yuio.color.Color, end: str | yuio.color.Color, /) -> SlotValue: ...

  @_t.final
  class ColorSlot(StackingSlot[yuio.color.Color], InheritingSlot[yuio.color.Color]): ...   # no __call__
  COLOR: _t.Final[ColorSlot]

  @dataclass(frozen=True, slots=True)
  class RulerParts:
      left_start: str = ""
      left_middle: str = ""
      left_end: str = ""
      middle: str = ""
      right_start: str = ""
      right_middle: str = ""
      right_end: str = ""
  ```

  - `Slot._resolve` returns `value` unchanged. `GradientSlot` keeps its two ends as `_ColorText` and its `_resolve` returns `(color_of(start), color_of(end))`.
  - A frames value is stored and read as a tuple of strings; a string is split into its characters.
  - The built-in slots, each a module-level object in `yuio/theme.py`:

    | Name | Kind |
    | --- | --- |
    | `MARKER`, `CHECK_MARK`, `KEY_LABEL`, `SEPARATOR`, `BREAK`, `BAR_START`, `BAR_END` | `TextSlot()` |
    | `OVERFLOW`, `SPINNER_STATIC`, `BAR_DONE`, `BAR_PENDING` | `CharSlot()` |
    | `SPINNER` | `FramesSlot()` |
    | `BAR_TRANSITION` | `FramesSlot(width=1)` |
    | `GRADIENT` | `GradientSlot()` |
    | `RULER` | `RulerSlot()` |

- [ ] **Step 1: Write the failing tests**

```python
from yuio.color import Color
from yuio.theme import (
    COLOR, CharSlot, FramesSlot, GradientSlot, RulerParts, RulerSlot, TextSlot, ThemeError,
)


class TestSlots:
    def test_unset_values(self):
        assert TextSlot().unset == ""
        assert CharSlot().unset == ""
        assert FramesSlot().unset == ()
        assert RulerSlot().unset == RulerParts()
        assert GradientSlot().unset == (Color.NONE, Color.NONE)
        assert COLOR.unset == Color.NONE

    def test_a_slot_call_makes_an_opaque_value(self):
        value = TextSlot()("▲ ", ascii="! ")
        assert type(value) is yuio.theme.SlotValue
        with pytest.raises(AttributeError):
            value._value = "x"

    @pytest.mark.parametrize(
        "call",
        [
            lambda: TextSlot()("a\nb"),
            lambda: TextSlot()("x", ascii="é"),
            lambda: TextSlot()("x", ascii="a\nb"),
            lambda: CharSlot()("ab"),
            lambda: CharSlot()("\n"),
            lambda: CharSlot()("🌍"),
            lambda: CharSlot()("…", ascii="..."),
            lambda: FramesSlot()(["ab", "c"]),
            lambda: FramesSlot()("⣤🌍"),
            lambda: FramesSlot(width=1)(["ab"]),
            lambda: FramesSlot()("⣤", ascii=["|", "é"]),
            lambda: RulerSlot()(RulerParts(middle="─\n")),
            lambda: RulerSlot()(RulerParts(middle="─"), ascii=RulerParts(middle="─")),
            lambda: GradientSlot()("bold;red", ""),
        ],
    )
    def test_a_value_that_does_not_fit_fails_at_the_call(self, call):
        with pytest.raises(ThemeError):
            call()

    def test_values_that_fit(self):
        values = [
            TextSlot()(""),
            CharSlot()(""),
            CharSlot()("…", ascii="~"),
            FramesSlot()(()),
            FramesSlot()("⣤⣤⠶", ascii="|/-\\"),
            FramesSlot()(["ab", "cd"]),
            FramesSlot(width=1)("⣤⠶"),
            RulerSlot()(RulerParts(middle="─"), ascii=RulerParts(middle="-")),
            GradientSlot()("blue", ""),
            GradientSlot()(Color.FORE_BLUE, "#ff00ff"),
        ]
        assert all(type(value) is yuio.theme.SlotValue for value in values)

    def test_the_color_slot_overlays_both_ways(self):
        a, b = Color.STYLE_BOLD | Color.FORE_RED, Color.FORE_GREEN
        assert COLOR.stack(a, b) == a | b
        assert COLOR.inherit(a, b) == a | b
        assert not callable(COLOR)

    def test_a_third_party_kind(self):
        class CountSlot(yuio.theme.Slot[int]):
            @property
            def unset(self) -> int:
                return 0

            def __call__(self, value: int, /) -> yuio.theme.SlotValue:
                if value < 0:
                    raise ThemeError("a count is not negative")
                return self._declare(value, value)

        assert type(CountSlot()(3)) is yuio.theme.SlotValue
        with pytest.raises(ThemeError):
            CountSlot()(-1)

    def test_builtin_slots_are_the_ones_the_record_names(self, record):
        for name, kind in record["slots"].items():
            assert type(getattr(yuio.theme, name)).__name__ == kind.partition("(")[0], name
            assert name in yuio.theme.__all__

    def test_the_bars_transition_draws_one_cell_per_frame(self):
        with pytest.raises(ThemeError):
            yuio.theme.BAR_TRANSITION(["ab"])
        yuio.theme.BAR_TRANSITION("")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestSlots`
Expected: FAIL with `ImportError: cannot import name 'COLOR' from 'yuio.theme'`.

- [ ] **Step 3: Implement the kinds and the built-in slots**

What each call checks, raising `ThemeError` with a message that says which rule the value breaks:

| Kind | A value fits when | An `ascii=` alternative fits when |
| --- | --- | --- |
| `TextSlot` | it has no line break | the same, and `isascii()` |
| `CharSlot` | it has no line break, and it is `""` or `line_width` is exactly 1 | the same, and `isascii()` |
| `FramesSlot` | every frame has no line break, all frames have one width, and that width equals `width` when the slot fixes it | the same, and every frame `isascii()` |
| `RulerSlot` | no part has a line break | the same, and every part `isascii()` |
| `GradientSlot` | each end is a `Color` or strict colour text | takes none |

The ASCII form is fixed at the call: the alternative when one is given, otherwise the value when every part of it is plain ASCII, otherwise `None`. A gradient's ASCII form is its value. `ColorSlot.stack` and `ColorSlot.inherit` both return `lower | higher`. `SlotValue` rejects attribute assignment after it is made.

Add every public name above to `__all__`. `poe lint` puts the list in the order ruff keeps.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_theme.py test/test_public_exports.py -x -q`
Expected: PASS.

Run: `poe lint && poe type`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Add typed slots for theme decorations"
```

### Task 6: The `rules` table, blocks and `add_rule`

**Files:**
- Modify: `yuio/theme.py:689-813` (`_ThemeMeta`), `:815-950` (`Theme` attributes, `__init__`, `__copy__`), `:1083-1125` (`_set_color_if_not_overridden`, `set_color`)
- Test: `test/test_theme.py` (new class `TestRulesTable`)

**Interfaces:**
- Consumes: `_parse_selector`, `_conditions`, `_parse_color_text`, `_Part`, `_ColorText`, `ThemeError` (Task 4); `Slot`, `SlotValue` (Task 5).
- Produces:
  - `_Rule`, a frozen dataclass with slots: `parts: tuple[_Part, ...]`, `conditions: int`, `color: _ColorText | None` (the rule's colour declarations joined in the order written, `None` when it sets no colour), `slots: _t.Mapping[Slot[_t.Any], SlotValue]` (the last value per slot).
  - `_Block`, a dataclass with slots: `colors: dict[str, _ColorText]`, `rules: list[_Rule]`.
  - `_Declaration = str | yuio.color.Color | SlotValue` and `_RuleValue = _Declaration | _t.Sequence[_Declaration]`, private aliases used in signatures.
  - `_parse_rule(selector: str, value: object, /) -> _Rule`, raising `ThemeError`. A value is a `str`, a `Color`, a `SlotValue`, or a `list` or `tuple` of those. Colour text in a rule is strict: no bridge.
  - `Theme.rules`: on a class and on an instance, a read-only mapping of the table that class wrote, empty for a class that wrote none.
  - `Theme.add_rule(self, selector: str, value: _RuleValue, /) -> None`. A `ThemeError` it raises starts with `f"add_rule({selector!r}): "`.
  - `Theme._blocks(self) -> list[_Block]`, in compile order: for each theme class of `type(self).__mro__` reversed, that class's table block and then what the instance added while that class was running; last, what was added from outside any class. A class or addition with nothing in it contributes no block.
  - `Theme.set_color` and `Theme._set_color_if_not_overridden` keep their old effect and also record the entry in the running class's block, or in the outside block for `set_color` with no class running, whenever the key matches `name`. They parse the text with the bridge on and raise no `ThemeError`.
  - A block's `colors` therefore holds every entry whose key matches `name`, old path roots such as `task` included. Which of them are colour names is decided when the theme compiles (Task 7), against the theme object's whole `colors` table.
  - `_is_color_name(key: str, keys: _t.Collection[str], /) -> bool`: true when `key` matches `name` and no member of `keys` starts with `key` followed by `/` or `:`.

- [ ] **Step 1: Write the failing tests**

```python
class TestRulesTable:
    def test_a_malformed_selector_fails_where_the_class_is_written(self):
        with pytest.raises(ThemeError, match=r"Broken\.rules\['help-bar >'\]"):

            class Broken(yuio.theme.Theme):
                rules = {"help-bar >": "bold"}

    @pytest.mark.parametrize(
        "value", [123, None, ["bold", 5], "bold;red", "msg/text:info", {"a": 1}]
    )
    def test_a_malformed_value_fails_where_the_class_is_written(self, value):
        with pytest.raises(ThemeError, match=r"Broken\.rules\['note'\]"):

            class Broken(yuio.theme.Theme):
                rules = {"note": value}

    def test_values_a_rule_accepts(self):
        class Fine(yuio.theme.Theme):
            rules = {
                "note": "bold accent_color",
                "a": Color.FORE_RED,
                "b": yuio.theme.MARKER("# "),
                "c": ["bold", yuio.theme.MARKER("# "), Color.FORE_RED],
                "d": [],
                "e": "",
                "f": ("bold", "dim"),
            }

        assert set(Fine.rules) == {"note", "a", "b", "c", "d", "e", "f"}

    def test_rules_read_on_a_class_are_its_own_table(self):
        class Base(yuio.theme.Theme):
            rules = {"a": "bold"}

        class Derived(Base):
            rules = {"b": "dim"}

        class Bare(Base):
            pass

        assert dict(Base.rules) == {"a": "bold"}
        assert dict(Derived.rules) == {"b": "dim"}
        assert dict(Bare.rules) == {}
        assert dict(Derived().rules) == {"b": "dim"}

    def test_rules_are_read_only(self):
        with pytest.raises(TypeError):
            yuio.theme.Theme.rules["a"] = "bold"
        with pytest.raises(TypeError, match=r"Theme\.rules is immutable"):
            yuio.theme.Theme().rules = {}

    def test_add_rule_checks_what_it_is_given(self):
        theme = yuio.theme.Theme()
        assert theme.add_rule("task > marker", "bold") is None
        with pytest.raises(ThemeError):
            theme.add_rule("task >", "bold")
        with pytest.raises(ThemeError):
            theme.add_rule("task", 5)

    def test_colors_the_engine_cannot_read_raise_nothing(self):
        class Odd(yuio.theme.Theme):
            colors = {
                "": "bold",
                "a/b": "bold;red",
                "x": "bold;red",
                "task": "bold",
                "task/log": "dim",
            }

        theme = Odd()
        theme.set_color("x", "bold;red")
        theme.set_color("a/b", "c:d")
        assert {key for block in theme._blocks() for key in block.colors} == {"x", "task"}

    def test_which_keys_are_color_names(self):
        keys = {"note", "task", "task/log", "msg/text:info", "", "Odd"}
        names = {key for key in keys if yuio.theme._is_color_name(key, keys)}
        assert names == {"note"}
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestRulesTable`
Expected: FAIL: the class with a malformed selector is created without an error.

- [ ] **Step 3: Implement the table and the blocks**

- `_ThemeMeta.__new__` takes `rules` out of the class namespace, parses each entry with `_parse_rule`, and re-raises a `ThemeError` prefixed with `f"{qualname}.rules[{selector!r}]: "`. It builds the class's table block from those rules and from the class's own `colors` entries whose key matches `name`, parsing their text with `allow_paths=True`. A value that is a `Color` and not text becomes the colour text `(color,)`. Any other colour entry is left out of the block without error.
- `rules` is exposed through a read-only descriptor, as `colors` is, with the message `Theme.rules is immutable`. It is not merged over the bases.
- The instance keeps additions per class in a private mapping from `type[Theme] | None` to `_Block`. `add_rule`, `set_color` and `_set_color_if_not_overridden` append to the block of `__expected_source`, with `None` standing for "no class running". `_set_color_if_not_overridden` still raises `TypeError` outside `__init__` and `for_term`.
- `__copy__` gives the copy its own additions: a new mapping with a new `_Block` per key, so neither object sees what the other adds later.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_theme.py -x -q`
Expected: PASS, including every test that existed before this task.

Run: `poe lint && poe type`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Give themes a rules table and one block per theme class"
```

### Task 7: Reading a colour by name, block order, and loops

**Files:**
- Modify: `yuio/theme.py` (`Theme`; new private class `_Compiled`)
- Test: `test/test_theme.py` (new class `TestResolveColor`)

**Interfaces:**
- Consumes: `Theme._blocks`, `_Block`, `_ColorText`, `_parse_color_text` (Tasks 4 and 6); today's private path lookup for bridged words.
- Produces:
  - `Theme.resolve_color(self, color: str, /) -> yuio.color.Color`, public: the finished colour of a run of colour names and codes.
  - `Theme._compiled(self) -> _Compiled`: built on the first call after construction, a copy or a change, and dropped by `set_color`, `_set_color_if_not_overridden` and `add_rule`.
  - `_Compiled.colors: dict[str, _ColorText]`: merged over the blocks, the last block and the last entry winning, and then reduced to the keys `_is_color_name` accepts against the keys of the theme object's whole `colors` table.
  - `_Compiled.color_of(self, text: _ColorText, /) -> yuio.color.Color`: overlays the items in order. A colour name is looked up in `colors`. Any other word goes to today's lookup when the theme's `colors` table has it as a key or when it is not a `name`, and adds nothing otherwise.

- [ ] **Step 1: Write the failing tests**

```python
import threading


class TestResolveColor:
    class Loop(yuio.theme.Theme):
        colors = {"bold": Color.STYLE_BOLD, "a": "b", "b": "a bold"}

    def test_a_color_is_read_by_name(self, theme):
        assert theme.resolve_color("note") == Color.FORE_CYAN
        assert theme.resolve_color("bold red") == Color.STYLE_BOLD | Color.FORE_RED
        assert theme.resolve_color("") == Color.NONE
        assert theme.resolve_color("no_such_color bold") == Color.STYLE_BOLD
        assert theme.resolve_color("#ff8800") == Color.fore_from_hex("#ff8800")

    def test_a_derived_class_replaces_a_color(self):
        class Base(yuio.theme.Theme):
            colors = {"x": Color.FORE_RED}

        class Derived(Base):
            colors = {"x": Color.FORE_GREEN}

        assert Derived().resolve_color("x") == Color.FORE_GREEN

    def test_a_class_without_tables_adds_no_block(self):
        class Base(yuio.theme.Theme):
            colors = {"x": Color.FORE_RED}

        class Other(Base):
            colors = {"x": Color.FORE_GREEN}

        class Bare(Base):
            pass

        class Both(Bare, Other):
            pass

        # Ancestry: Both, Bare, Other, Base. Were Bare to repeat Base's table, red would win.
        assert Both().resolve_color("x") == Color.FORE_GREEN

    def test_two_bases_follow_the_linearized_ancestry(self):
        class Root(yuio.theme.Theme):
            colors = {"x": Color.FORE_RED}

        class Left(Root):
            colors = {"x": Color.FORE_GREEN}

        class Right(Root):
            colors = {"x": Color.FORE_BLUE}

        class Both(Left, Right):
            pass

        assert Both().resolve_color("x") == Color.FORE_GREEN

    def test_an_addition_made_while_adapting_loses_to_a_derived_table(self):
        class Base(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("x", Color.FORE_RED)
                return theme

        class Derived(Base):
            colors = {"x": Color.FORE_GREEN}

        adapted = Derived().for_term(yuio.term.Term(io.StringIO()), None)
        assert adapted.resolve_color("x") == Color.FORE_GREEN

    def test_an_outside_addition_stays_last_in_an_adapted_copy(self):
        class Base(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("x", Color.FORE_RED)
                return theme

        theme = Base()
        theme.set_color("x", Color.FORE_BLUE)
        adapted = theme.for_term(yuio.term.Term(io.StringIO()), None)
        assert adapted.resolve_color("x") == Color.FORE_BLUE

    def test_a_copy_and_its_source_do_not_see_each_others_additions(self):
        source = yuio.theme.Theme()
        source.set_color("x", Color.FORE_RED)
        clone = copy.copy(source)
        clone.set_color("x", Color.FORE_GREEN)
        source.set_color("y", Color.FORE_BLUE)
        assert source.resolve_color("x") == Color.FORE_RED
        assert clone.resolve_color("x") == Color.FORE_GREEN
        assert clone.resolve_color("y") == Color.NONE

    def test_a_word_that_is_a_color_path_resolves_through_the_path_lookup(self):
        class PathInText(yuio.theme.Theme):
            colors = {"bold": Color.STYLE_BOLD, "a/b": Color.FORE_RED, "x": "a/b bold"}

        assert PathInText().resolve_color("x") == Color.FORE_RED | Color.STYLE_BOLD
        assert PathInText().resolve_color("a/b") == Color.FORE_RED

    def test_a_name_with_paths_under_it_resolves_through_the_path_lookup(self):
        class Rooted(yuio.theme.Theme):
            colors = {"t": Color.FORE_RED, "t/x": Color.STYLE_DIM, "y": "t"}

        assert Rooted().resolve_color("t") == Color.FORE_RED
        assert Rooted().resolve_color("y") == Color.FORE_RED

    def test_a_path_added_by_a_derived_class_turns_a_name_into_a_color_path(self):
        class Base(yuio.theme.Theme):
            colors = {"t": Color.FORE_RED}

        class Derived(Base):
            colors = {"t/x": Color.STYLE_DIM}

        assert "t" in Base()._compiled().colors
        assert "t" not in Derived()._compiled().colors
        assert Derived().resolve_color("t") == Color.FORE_RED

    @pytest.mark.parametrize(("first", "second"), [("a", "b"), ("b", "a")])
    def test_a_loop_resolves_the_same_from_either_end(self, first, second):
        theme = self.Loop()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            assert theme.resolve_color(first) == Color.STYLE_BOLD
            assert theme.resolve_color(second) == Color.STYLE_BOLD
            assert theme.resolve_color(first) == Color.STYLE_BOLD
        assert [w.category for w in caught] == [yuio.theme.RecursiveThemeWarning]
        assert f"{first} -> {second} -> {first}" in str(caught[0].message)

    def test_a_copy_warns_about_a_loop_on_its_own(self):
        theme = self.Loop()
        with pytest.warns(yuio.theme.RecursiveThemeWarning):
            theme.resolve_color("a")
        clone = copy.copy(theme)
        with pytest.warns(yuio.theme.RecursiveThemeWarning):
            clone.resolve_color("a")

    def test_first_reads_from_many_threads_never_report_a_loop(self):
        names = ["note", "code", "flag", "accent_color", "heading_color", "critical_color"]
        with warnings.catch_warnings():
            warnings.simplefilter("error", yuio.theme.RecursiveThemeWarning)
            for _ in range(50):
                theme = yuio.theme.DefaultTheme()
                barrier = threading.Barrier(8)
                errors: list[BaseException] = []

                def read(theme=theme, barrier=barrier, errors=errors):
                    barrier.wait()
                    try:
                        for name in names:
                            theme.resolve_color(name)
                    except BaseException as error:
                        errors.append(error)

                threads = [threading.Thread(target=read) for _ in range(8)]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join()
                assert errors == []

    def test_a_loop_read_from_many_threads_warns_once(self):
        for _ in range(50):
            theme = self.Loop()
            barrier = threading.Barrier(8)

            def read(theme=theme, barrier=barrier):
                barrier.wait()
                theme.resolve_color("a")

            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                threads = [threading.Thread(target=read) for _ in range(8)]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join()
            assert [w.category for w in caught] == [yuio.theme.RecursiveThemeWarning]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestResolveColor`
Expected: FAIL with `AttributeError: 'TestTheme' object has no attribute 'resolve_color'`.

- [ ] **Step 3: Implement `resolve_color` and `_Compiled`**

- `resolve_color` parses its argument with `_parse_color_text(color, allow_paths=True)` and returns `self._compiled().color_of(...)`.
- Loop detection passes the names being resolved down the recursion as a tuple. Nothing is written to shared state until a colour is finished.
- A name met again while it is being resolved adds nothing. A value computed while such a cut happened below it is not stored, the name the lookup started from included. Every name in a loop, or leading into one, is therefore worked out again on each read, which only a theme that has already warned pays for. Storing the starting name would make a loop's result depend on which name was read first.
- The loop warning is a `RecursiveThemeWarning` whose message holds the names in order joined by ` -> `, ending where it began. It is emitted at most once per theme object, decided by `vars(self).setdefault(...)` returning the caller's own fresh token, which is atomic on both the standard and the free-threaded build. `__copy__` drops the token and the compiled state from the copy.
- Two threads may build the compiled state at once. Both results are equal; keep whichever is stored last and take no lock.
- `check()` and the old lookup keep today's behaviour.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_theme.py -x -q`
Expected: PASS.

Run the thread tests on a free-threaded build as well: `uv run --isolated --no-default-groups --group test --python 3.15t pytest test/test_theme.py -x -q -k many_threads`
Expected: PASS. If that interpreter is not installed, say so in the task report; do not skip silently. The first of the two tests can catch the fault it guards against: pointed at today's `get_color` on 3.15t, a test of the same shape reports a false loop in 50 rounds of 50.

Run: `poe lint && poe type`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Read a color by name through blocks, with loop state on the call stack"
```

---

### Task 8: The rule index, the tree of chains, and a chain's colour

**Files:**
- Modify: `yuio/theme.py` (`_Compiled`; new private class `_Node`)
- Test: `test/test_theme.py` (new class `TestChains`, helpers `PALETTE`, `themed`, `chain`)

**Interfaces:**
- Consumes: `Theme._blocks`, `_Rule`, `_Part`, `_Compiled.colors`, `_Compiled.color_of` (Tasks 4, 6, 7).
- Produces:
  - `_Compiled.by_name: dict[str, tuple[tuple[int, int, _Rule], ...]]` (rules by the name of their last part), `_Compiled.wild: tuple[tuple[int, int, _Rule], ...]` (rules whose last part is `*`). Each entry is `(conditions, sequence, rule)`, and both are in rank order: fewer conditions first, then block order, then the order written. `_Compiled.root: _Node`, the chain with no scope open.
  - `_Node`:

    ```python
    class _Node:
        parent: _Node | None
        match_parent: _Node | None                 # nearest named ancestor, skipping tints; None for the root
                                                   # and for an outermost scope
        name: str | None                           # None for the root and for a tint
        attrs: tuple[tuple[str, str], ...]         # sorted by attribute name
        children: dict[object, _Node]              # at most 256 kept
        paths: dict[str, _Node]                    # names string -> descendant; at most 256 kept
        def child(self, name: str, attrs: tuple[tuple[str, str], ...] = (), /) -> _Node: ...
        def tint(self, color: yuio.color.Color, /) -> _Node: ...
        def descendant(self, names: str, /) -> _Node: ...            # the node itself for blank text; ValueError unless names
        @property
        def rules(self) -> tuple[_Rule, ...]: ...              # matching rules, lowest rank first
        @property
        def color(self) -> yuio.color.Color: ...               # the finished color
    ```

- [ ] **Step 1: Write the failing tests**

```python
RED, GREEN, BLUE = Color.FORE_RED, Color.FORE_GREEN, Color.FORE_BLUE
BOLD, DIM, REGULAR = Color.STYLE_BOLD, Color.STYLE_DIM, Color.STYLE_NORMAL
PALETTE = {"red": RED, "green": GREEN, "blue": BLUE, "bold": BOLD, "dim": DIM, "regular": REGULAR}


def themed(rules, /, *, colors=PALETTE, base=yuio.theme.Theme):
    return type("Themed", (base,), {"rules": rules, "colors": colors})


def chain(theme, *scopes):
    node = theme._compiled().root
    for scope in scopes:
        name, attrs = (scope, {}) if isinstance(scope, str) else scope
        node = node.child(name, tuple(sorted(attrs.items())))
    return node


class TestChains:
    def test_a_name_matches_a_scope(self):
        theme = themed({"note": "red"})()
        assert chain(theme, "note").color == RED
        assert chain(theme, "other").color == Color.NONE

    def test_a_space_means_anywhere_inside(self):
        theme = themed({"a c": "red"})()
        assert chain(theme, "a", "b", "c").color == RED
        assert chain(theme, "c").color == Color.NONE

    def test_an_angle_means_directly_inside(self):
        theme = themed({"a > c": "red"})()
        assert chain(theme, "a", "c").color == RED
        assert chain(theme, "a", "b", "c").color == Color.NONE

    def test_an_attribute_test(self):
        theme = themed({"msg[tag=error]": "red"})()
        assert chain(theme, ("msg", {"tag": "error"})).color == RED
        assert chain(theme, ("msg", {"tag": "error", "extra": "1"})).color == RED
        assert chain(theme, ("msg", {"tag": "info"})).color == Color.NONE
        assert chain(theme, "msg").color == Color.NONE

    def test_a_wildcard_is_exactly_one_scope(self):
        theme = themed({"a *": "red"})()
        assert chain(theme, "a", "b").color == RED
        assert chain(theme, "a").color == Color.NONE

    def test_a_lone_wildcard_applies_with_no_scope_open(self):
        theme = themed({"*": "bold", "a *": "red"})()
        assert chain(theme).color == BOLD
        assert chain(theme, "x").color == BOLD

    def test_the_last_part_must_match_the_innermost_scope(self):
        theme = themed({"b": "green", "a": "red"})()
        assert chain(theme, "b").color == GREEN
        assert chain(theme, "a", "b").color == GREEN

    def test_more_conditions_win_and_ties_go_to_the_later_rule(self):
        base = themed({"h": "red", "h[level=1]": "blue"})
        theme = themed({"h": "green"}, base=base)()
        assert chain(theme, "h").color == GREEN
        assert chain(theme, ("h", {"level": "1"})).color == BLUE
        tie = themed({"h": "red", "* > h": "green"})()
        assert chain(tie, "a", "h").color == GREEN
        assert chain(tie, "h").color == RED

    def test_rules_stack(self):
        theme = themed({"h": "bold"}, base=themed({"h": "red"}))()
        assert chain(theme, "h").color == RED | BOLD

    def test_a_derived_rule_stacks_with_base_rules_by_rank(self):
        colors = {**PALETTE, "accent_color": Color.FORE_MAGENTA}
        base = themed({"heading": "bold", "heading[level=1]": "accent_color"}, colors=colors)
        theme = themed({"heading": "regular"}, base=base, colors={})()
        node = chain(theme, "doc", ("heading", {"level": "1"}))
        assert node.color == BOLD | REGULAR | Color.FORE_MAGENTA

    def test_a_scope_named_like_a_color_takes_it(self):
        colors = {**PALETTE, "note": Color.FORE_CYAN, "task": RED, "task/log": "dim"}
        plain = themed({}, colors=colors)()
        assert chain(plain, "note").color == Color.FORE_CYAN
        assert chain(plain, "task").color == Color.NONE
        ruled = themed({"note": "bold"}, colors=colors)()
        assert chain(ruled, "note").color == Color.FORE_CYAN | BOLD
        assert ruled.resolve_color("note") == Color.FORE_CYAN

    def test_color_inherits_one_attribute_at_a_time(self):
        theme = themed({"a": "bold red", "a b": "green", "a c": "regular"})()
        assert chain(theme, "a", "b").color == BOLD | RED | GREEN
        assert chain(theme, "a", "c").color == BOLD | RED | REGULAR
        assert chain(theme, "a", "d").color == BOLD | RED

    def test_empty_color_text_sets_nothing(self):
        theme = themed({"a": "bold", "a[x=1]": ""})()
        assert chain(theme, ("a", {"x": "1"})).color == BOLD

    def test_a_repeated_name_matches_at_every_level(self):
        theme = themed({"list": "bold", "list list": "red", "list > list": "dim"})()
        assert chain(theme, "list").color == BOLD
        assert chain(theme, "list", "list").color == BOLD | RED | DIM
        assert chain(theme, "list", "item", "list").color == BOLD | RED

    def test_a_tint_is_laid_over_the_chain_and_selectors_do_not_see_it(self):
        theme = themed({"a": "bold", "a > b": "dim"})()
        tint = chain(theme, "a").tint(RED)
        assert tint.color == BOLD | RED
        assert tint.child("b").color == BOLD | RED | DIM

    def test_a_string_of_names_is_one_lookup(self):
        theme = themed({"str esc": "red"})()
        root = theme._compiled().root
        assert root.descendant("str esc") is chain(theme, "str", "esc")
        assert root.descendant("  str \t esc ") is chain(theme, "str", "esc")
        assert root.descendant("") is root
        assert root.descendant("str esc").color == RED
        with pytest.raises(ValueError):
            root.descendant("msg/text")

    def test_a_node_keeps_at_most_256_children(self):
        theme = themed({"k[i=7]": "red", "k[i=299]": "green"})()
        parent = chain(theme, "p")
        nodes = [parent.child("k", (("i", str(i)),)) for i in range(300)]
        assert nodes[7].color == RED
        assert nodes[299].color == GREEN
        assert nodes[8].color == Color.NONE
        assert len(parent.children) <= 256
        assert parent.child("k", (("i", "0"),)) is nodes[0]
        assert parent.child("k", (("i", "299"),)) is not nodes[299]

    def test_a_value_outside_the_grammar_still_opens_a_scope(self):
        theme = themed({"msg": "red"})()
        assert chain(theme, ("msg", {"tag": "a b]"})).color == RED

    def test_a_rule_added_later_is_seen(self):
        theme = themed({})()
        assert chain(theme, "a").color == Color.NONE
        theme.add_rule("a", "red")
        assert chain(theme, "a").color == RED

    def test_a_rule_added_while_adapting_loses_a_tie_to_a_derived_table(self):
        class Base(themed({})):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.add_rule("a", "red")
                return theme

        derived = themed({"a": "green"}, base=Base)()
        term = yuio.term.Term(io.StringIO())
        assert chain(derived.for_term(term, None), "a").color == GREEN
        outside = Base()
        outside.add_rule("a", "blue")
        assert chain(outside.for_term(term, None), "a").color == BLUE
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestChains`
Expected: FAIL with `AttributeError: '_Compiled' object has no attribute 'root'`.

- [ ] **Step 3: Implement the index and the node tree**

How a node is filled the first time it is asked for its rules or its colour:

1. Candidates are `by_name[node.name]` and `wild`. The root has no name, and only a rule that is a single `*` with no attribute test applies to it. No part of any other rule matches the root, so a left-hand `*` needs a named scope.
2. A candidate is tested from its last part to its first. The last part must match the node: its name, or `*`, and every attribute test present in `node.attrs` with the same value. When a part has `direct` set, the part on its left must match the `match_parent` of the scope it matched. Otherwise the part on its left tries each named ancestor in turn and backtracks, so a selector matches when it can fit the chain in any way.
3. Matching rules are ordered by `(conditions, sequence)`, where the sequence numbers rules in block order and then in the order written.
4. A scope whose name is a colour name gets one more rule, ranked before every written rule with one condition: that colour.
5. The own colour overlays the matching rules' colour texts from the lowest rank to the highest, each through `color_of`. The finished colour is the parent's finished colour with the own colour laid over it; the root's is its own; a scope no rule colours takes its parent's.
6. A tint's finished colour is its parent's with the tint laid over it. A tint has no name, so no selector matches it and `match_parent` skips it.
7. `child`, `tint` and `path` look in `children` or `paths` first. On a miss they build the node and keep it only while the dictionary holds fewer than 256 entries. `path` looks its argument up as given, and on a miss walks `child` over `_parse_names(names)`.

Values are computed on first use and stored on the node. Two threads may compute the same value at once; the results are equal.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_theme.py -x -q`
Expected: PASS.

Run: `poe lint && poe type`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Match theme rules against a chain of scopes and cache the result per chain"
```

### Task 9: Slot values on a chain

**Files:**
- Modify: `yuio/theme.py` (`_Node`)
- Test: `test/test_theme.py` (new class `TestSlotsOnChains`)

**Interfaces:**
- Consumes: `_Node.rules`, `_Node.parent`, `_Node.match_parent` (Task 8); `Slot._resolve`, `SlotValue`, `StackingSlot`, `InheritingSlot` (Task 5); `_Compiled.color_of` (Task 7).
- Produces: `_Node.slot(self, slot: Slot[T], is_unicode: bool, /) -> T`. `_Node.slot(COLOR, ...)` returns `_Node.color`.

- [ ] **Step 1: Write the failing tests**

```python
M = yuio.theme.MARKER


class Digits(yuio.theme.StackingSlot[int]):
    @property
    def unset(self) -> int:
        return -1

    def stack(self, lower: int, higher: int, /) -> int:
        return lower * 10 + higher

    def __call__(self, value: int, /) -> yuio.theme.SlotValue:
        return self._declare(value, value)


class Depth(yuio.theme.InheritingSlot[int]):
    @property
    def unset(self) -> int:
        return -1

    def inherit(self, outer: int, own: int, /) -> int:
        return outer * 10 + own

    def __call__(self, value: int, /) -> yuio.theme.SlotValue:
        return self._declare(value, value)


DIGITS, DEPTH = Digits(), Depth()


class TestSlotsOnChains:
    def test_the_highest_ranked_value_wins_whole(self):
        theme = themed({"a": M("> "), "a[x=1]": M("# ")})()
        assert chain(theme, "a").slot(M, True) == "> "
        assert chain(theme, ("a", {"x": "1"})).slot(M, True) == "# "

    def test_a_slot_is_not_inherited(self):
        theme = themed({"a": M("> ")})()
        assert chain(theme, "a", "b").slot(M, True) == ""

    def test_a_lone_wildcard_sets_a_slot_everywhere(self):
        theme = themed({"*": yuio.theme.OVERFLOW("…", ascii="~")})()
        assert chain(theme).slot(yuio.theme.OVERFLOW, True) == "…"
        assert chain(theme, "a", "b").slot(yuio.theme.OVERFLOW, False) == "~"

    def test_an_empty_value_means_no_decoration_here(self):
        theme = themed({"a": M("> "), "a[x=1]": M("")})()
        assert chain(theme, ("a", {"x": "1"})).slot(M, True) == ""

    def test_ascii_forms(self):
        theme = themed({"a": M("▲ ", ascii="! "), "b": M("> "), "c": M("▲ ")})()
        assert chain(theme, "a").slot(M, False) == "! "
        assert chain(theme, "b").slot(M, False) == "> "
        assert chain(theme, "c").slot(M, False) == ""

    def test_a_value_with_no_ascii_form_is_passed_over(self):
        theme = themed({"a": M("! "), "a[x=1]": M("▲ ")})()
        node = chain(theme, ("a", {"x": "1"}))
        assert node.slot(M, True) == "▲ "
        assert node.slot(M, False) == "! "

    def test_one_rule_setting_a_slot_twice_keeps_the_last(self):
        theme = themed({"a": [M("1"), "red", M("2"), "bold"]})()
        assert chain(theme, "a").slot(M, True) == "2"
        assert chain(theme, "a").color == RED | BOLD

    def test_a_gradient_looks_its_words_up_when_read(self):
        theme = themed({"bar": yuio.theme.GRADIENT("red", "")})()
        assert chain(theme, "bar").slot(yuio.theme.GRADIENT, True) == (RED, Color.NONE)
        theme.set_color("red", GREEN)
        assert chain(theme, "bar").slot(yuio.theme.GRADIENT, True) == (GREEN, Color.NONE)

    def test_frames_and_ruler_parts(self):
        parts = yuio.theme.RulerParts(middle="─")
        theme = themed(
            {"t": yuio.theme.SPINNER("⣤⠶", ascii="|/"), "hr": yuio.theme.RULER(parts)}
        )()
        assert chain(theme, "t").slot(yuio.theme.SPINNER, True) == ("⣤", "⠶")
        assert chain(theme, "t").slot(yuio.theme.SPINNER, False) == ("|", "/")
        assert chain(theme, "hr").slot(yuio.theme.RULER, True) == parts
        assert chain(theme, "hr").slot(yuio.theme.RULER, False) == yuio.theme.RulerParts()

    def test_a_stacking_slot_folds_from_the_lowest_rank(self):
        theme = themed({"*": DIGITS(4), "a": DIGITS(1), "a[x=1]": DIGITS(2)})()
        assert chain(theme, ("a", {"x": "1"})).slot(DIGITS, True) == 412
        assert chain(theme, "b").slot(DIGITS, True) == 4
        assert chain(themed({"a": DIGITS(1)})(), "b").slot(DIGITS, True) == -1

    def test_an_inheriting_slot_combines_with_the_enclosing_scope(self):
        theme = themed({"a": DEPTH(1), "a b": DEPTH(2)})()
        assert chain(theme, "a").slot(DEPTH, True) == 1
        assert chain(theme, "a", "b").slot(DEPTH, True) == 12
        assert chain(theme, "a", "c").slot(DEPTH, True) == 1
        assert chain(theme, "c").slot(DEPTH, True) == -1

    def test_a_tint_reads_slots_from_the_nearest_named_scope(self):
        theme = themed({"a": [M("> "), "bold"]})()
        tint = chain(theme, "a").tint(RED)
        assert tint.slot(M, True) == "> "
        assert tint.slot(yuio.theme.COLOR, True) == BOLD | RED

    def test_the_color_slot_is_the_finished_color(self):
        theme = themed({"a": "bold", "a b": "red"})()
        assert chain(theme, "a", "b").slot(yuio.theme.COLOR, True) == BOLD | RED
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestSlotsOnChains`
Expected: FAIL with `AttributeError: '_Node' object has no attribute 'slot'`.

- [ ] **Step 3: Implement `_Node.slot(self, slot: Slot[T], is_unicode: bool, /) -> T`**

- A value's form for this read is `_value` on a Unicode terminal and `_ascii` otherwise. A value whose form is `None` takes no part.
- A plain slot takes the highest-ranked matching rule that has a form, resolved through `slot._resolve(form, color_of)`, or `slot.unset`. Nothing comes from the enclosing scope.
- A `StackingSlot` folds `stack(lower, higher)` over the forms from the lowest rank to the highest. With one form it returns that form, and with none it returns `unset`. `stack` is never given `unset`.
- An `InheritingSlot` combines with the enclosing node: the `match_parent`, or the root for an outermost scope. With a value on both sides it returns `inherit(outer, own)`. With only one it returns that one unchanged, and with neither it returns `unset`. `inherit` is never given `unset`.
- An `InheritingSlot`'s own value is its plain value, or its folded value when the kind is also a `StackingSlot`. Every form passes through `slot._resolve(form, color_of)` before it is stacked, inherited or returned.
- The colour slot at a tint is the tint's own `color`. Every other read at a tint is the read at its `match_parent`, or at the root when it has none.
- Results are stored on the node, one dictionary per terminal form.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_theme.py -x -q`
Expected: PASS.

Run: `poe lint && poe type`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Resolve slot values for a chain of scopes"
```

### Task 10: Both contexts open scopes and read slots

**Files:**
- Modify: `yuio/theme.py` (new private class `_StyleContext`)
- Modify: `yuio/string.py:2247-2375` (`ReprContext`: base class, constructor, `get_color`)
- Modify: `yuio/widget.py:470-500` (`RenderContext`: base class), `:1085-1125` (`make_repr_context`)
- Test: `test/test_string.py` (new class `TestScopes`), `test/test_widget.py` (new class `TestRenderContextScopes`)

**Interfaces:**
- Consumes: `Theme._compiled`, `_Node.child`, `_Node.tint`, `_Node.path`, `_Node.color`, `_Node.slot`, `_parse_names`, `_is_name`, `Slot`, `COLOR` (Tasks 4 to 9).
- Produces:

  ```python
  class _StyleContext:                       # yuio/theme.py, private
      _node: _Node
      def __init__(self, theme: Theme, is_unicode: bool, node: _Node | None, /) -> None: ...
      def scope(self, name: str, /, **attrs: str | int | None) -> _t.ContextManager[None]: ...
      def scopes(self, spec: str | yuio.color.Color | None, /) -> _t.ContextManager[None]: ...
      def get_color(self, spec: str | yuio.color.Color, /) -> yuio.color.Color: ...
      def get(self, slot: Slot[T], /) -> T: ...
      @property
      def cache_key(self) -> _t.Hashable: ...
  ```

  - The base keeps what it needs from its constructor arguments and declares neither `term` nor `theme`, which the two contexts hold in different ways. With no node it starts at `theme._compiled().root`.
  - `ReprContext(_StyleContext)`. Its constructor gains a keyword-only `_node: _Node | None = None`, which it hands to the base. `cache_key` is `(self._node, self.width)`.
  - `RenderContext(_StyleContext)`. It starts at the root. `cache_key` is `(self._node, self.width, self.height)`. `make_repr_context` passes its own `_node`.
  - A context keeps the tree it started with. A theme changed after a context was made is read as it was, which fits the rule that a theme does not change after hand-over.
  - `ReprContext.get_color` given a string: when every word is a name and none is an old path of this theme, the engine answers; otherwise today's lookup does. `to_color` and `get_msg_decoration` are untouched.

- [ ] **Step 1: Write the failing tests**

In `test/test_string.py`:

```python
import io

import yuio.theme
from yuio.color import Color
from yuio.theme import COLOR, MARKER

from .conftest import make_term

RED, GREEN, BLUE = Color.FORE_RED, Color.FORE_GREEN, Color.FORE_BLUE
BOLD, DIM = Color.STYLE_BOLD, Color.STYLE_DIM
PALETTE = {"red": RED, "green": GREEN, "blue": BLUE, "bold": BOLD, "dim": DIM}


def make_ctx(rules, /, *, colors=PALETTE, is_unicode=True):
    theme = type("Themed", (yuio.theme.Theme,), {"rules": rules, "colors": colors})()
    term = make_term(io.StringIO(), io.StringIO(), is_unicode=is_unicode)
    return yuio.string.ReprContext(term=term, theme=theme, width=80)


class TestScopes:
    def test_a_scope_opens_and_closes(self):
        ctx = make_ctx({"msg[tag=info]": "red"})
        assert ctx.get(COLOR) == Color.NONE
        with ctx.scope("msg", tag="info"):
            assert ctx.get(COLOR) == RED
        assert ctx.get(COLOR) == Color.NONE

    def test_an_exception_closes_the_scope(self):
        ctx = make_ctx({"a": "red"})
        with pytest.raises(RuntimeError):
            with ctx.scope("a"):
                raise RuntimeError
        assert ctx.get(COLOR) == Color.NONE

    def test_an_integer_attribute_matches_its_text(self):
        ctx = make_ctx({"heading[level=1]": "red"})
        with ctx.scope("heading", level=1):
            assert ctx.get(COLOR) == RED

    def test_none_leaves_an_attribute_out(self):
        ctx = make_ctx({"option": "bold", "option[selected=no]": "red"})
        with ctx.scope("option", selected=None):
            assert ctx.get(COLOR) == BOLD
        with ctx.scope("option", selected="no"):
            assert ctx.get(COLOR) == BOLD | RED

    def test_a_bool_attribute_is_rejected(self):
        ctx = make_ctx({})
        with pytest.raises(TypeError):
            ctx.scope("option", active=True)

    def test_name_can_be_an_attribute(self):
        ctx = make_ctx({"role[name=kbd]": "red"})
        with ctx.scope("role", name="kbd"):
            assert ctx.get(COLOR) == RED

    @pytest.mark.parametrize("name", ["msg/text", "a b", "", "A"])
    def test_a_scope_name_must_be_a_name(self, name):
        with pytest.raises(ValueError):
            make_ctx({}).scope(name)

    def test_an_odd_attribute_value_opens_a_scope_no_test_matches(self):
        ctx = make_ctx({"msg": "bold", "msg[tag=x]": "red"})
        with ctx.scope("msg", tag="a b]"):
            assert ctx.get(COLOR) == BOLD

    def test_a_string_of_names_opens_them_nested(self):
        ctx = make_ctx({"help-bar > hint": "red"})
        with ctx.scopes("help-bar hint"):
            assert ctx.get(COLOR) == RED
        with ctx.scopes(None):
            assert ctx.get(COLOR) == Color.NONE
        with ctx.scopes(""):
            assert ctx.get(COLOR) == Color.NONE
        with pytest.raises(ValueError):
            ctx.scopes("msg/text")

    def test_a_color_is_laid_over_the_chain_and_selectors_do_not_see_it(self):
        ctx = make_ctx({"a": "bold", "a > b": "dim"})
        with ctx.scope("a"), ctx.scopes(RED):
            assert ctx.get(COLOR) == BOLD | RED
            with ctx.scope("b"):
                assert ctx.get(COLOR) == BOLD | RED | DIM

    def test_get_color_reads_a_leaf_without_opening_it(self):
        ctx = make_ctx({"task marker": "red", "task": "bold"})
        with ctx.scope("task"):
            assert ctx.get_color("marker") == BOLD | RED
            assert ctx.get(COLOR) == BOLD
            assert ctx.get_color(GREEN) == BOLD | GREEN

    def test_get_reads_a_slot_in_the_terminals_form(self):
        rules = {"q": MARKER("▲ ", ascii="! ")}
        for is_unicode, expected in [(True, "▲ "), (False, "! ")]:
            ctx = make_ctx(rules, is_unicode=is_unicode)
            assert ctx.get(MARKER) == ""
            with ctx.scope("q"):
                assert ctx.get(MARKER) == expected

    def test_a_color_path_goes_to_the_theme_lookup(self):
        colors = {"msg/text:info": RED, "note": GREEN, "task": BLUE, "task/log": DIM}
        ctx = make_ctx({}, colors=colors)
        assert ctx.get_color("msg/text:info") == RED
        assert ctx.get_color("note") == GREEN
        assert ctx.get_color("task") == BLUE
        assert ctx.get_color("note msg/text:info") == GREEN | RED
        assert ctx.get_color("#ff8800") == Color.fore_from_hex("#ff8800")

    def test_loose_spacing_in_a_color_string_does_not_matter(self):
        ctx = make_ctx({})
        assert ctx.get_color(" bold  red ") == BOLD | RED
        assert ctx.get_color("bold\tred") == BOLD | RED
        assert ctx.get_color("") == Color.NONE
        assert ctx.get_color("  ") == Color.NONE
        assert str(yuio.string.colorize("<c  bold >x</c><c red>y</c>", ctx=ctx)) == "xy"

    def test_the_key_follows_the_chain_and_the_width(self):
        ctx = make_ctx({})
        root = ctx.cache_key
        hash(root)
        with ctx.scope("task", status="running"):
            running = ctx.cache_key
            assert running != root
        with ctx.scope("task", status="running"):
            assert ctx.cache_key == running
        with ctx.scope("task", status="done"):
            assert ctx.cache_key != running
        with ctx.with_settings(width=40):
            assert ctx.cache_key != root
        assert ctx.cache_key == root
```

In `test/test_widget.py`:

```python
class TestRenderContextScopes:
    @pytest.fixture
    def rc(self, term):
        rules = {"task[status=running]": "red"}
        colors = {"red": yuio.color.Color.FORE_RED}
        theme = type("Themed", (yuio.theme.Theme,), {"rules": rules, "colors": colors})()
        rc = yuio.widget.RenderContext(term, theme)
        rc._override_wh = (20, 5)
        rc.prepare()
        return rc

    def test_a_string_context_starts_at_the_drawing_contexts_chain(self, rc):
        red = yuio.color.Color.FORE_RED
        assert rc.make_repr_context().get(yuio.theme.COLOR) == yuio.color.Color.NONE
        with rc.scope("task", status="running"):
            assert rc.get(yuio.theme.COLOR) == red
            assert rc.make_repr_context().get(yuio.theme.COLOR) == red
            assert rc.make_repr_context().cache_key[0] is rc.cache_key[0]

    def test_the_key_covers_width_and_height(self, rc):
        whole = rc.cache_key
        hash(whole)
        with rc.frame(0, 0, width=10):
            narrow = rc.cache_key
        with rc.frame(0, 0, height=2):
            short = rc.cache_key
        assert len({whole, narrow, short}) == 3
        assert rc.cache_key == whole
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_string.py test/test_widget.py -x -q -k "TestScopes or TestRenderContextScopes"`
Expected: FAIL with `AttributeError: 'ReprContext' object has no attribute 'get'`.

- [ ] **Step 3: Implement `_StyleContext` and wire both contexts to it**

- `scope` checks its arguments at the call: `ValueError` for a name `_is_name` rejects, `TypeError` for a `bool` value. It drops a `None` value, turns every other value into `str(value)`, and sorts the attributes by name. It returns a guard object. `__enter__` moves the context to `self._node.child(name, attrs)`, and `__exit__` puts back the node it saved, whether or not the block raised. The guard is a small class, not a generator-based context manager.
- `scopes` works the same way. Given a string, the guard moves to `self._node.descendant(spec)`, and a string `path` rejects raises `ValueError` at the call. Given a `Color`, it moves to `self._node.tint(spec)`. Given `None` or blank text, it moves nowhere.
- `get_color` given a string returns `self._node.descendant(spec).color`; given a `Color`, `self._node.color | spec`.
- `get` returns `self._node.slot(slot, is_unicode)` with the flag the base was given.
- `ReprContext.get_color` splits a string with `str.split()`. The engine answers when every word is a colour name of the theme, or is a name the theme's `colors` table does not have as a key. Otherwise today's lookup answers the whole string. It decides once per distinct string and remembers the answer on the compiled state.

- [ ] **Step 4: Run the whole suite**

Run: `poe test`
Expected: all passed, and `git status --short test/regression_data` prints nothing. Word-shaped lookups such as `code` and `note` now go through the engine, so an unchanged suite is the evidence that the engine and the old lookup agree. If a recorded output changes, stop and report the first differing test; do not regenerate it.

Run: `poe lint && poe type`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add yuio/theme.py yuio/string.py yuio/widget.py test/test_string.py test/test_widget.py
git commit -m "Let both rendering contexts open scopes and read slots"
```

### Task 10a: Bring the import of `yuio.theme` back inside its budget

This task was added during execution. The benchmark run after Task 10 showed that importing `yuio.theme` had grown from about 1.0 ms to about 5.1 ms of self time, against a budget of at most 1 ms above the baseline. Nothing in Tasks 4 to 10 measured it, so it is fixed here, before the remaining tasks build on the engine.

**Files:**
- Modify: `yuio/theme.py`
- Test: `test/test_theme.py` (only where a deferred step needs a test of its own)

**Measured, on Python 3.15, median of 15 `-X importtime` self times, pinned to one core:**

| Commit | Import self time |
| --- | --- |
| `421ff71` (before the engine) | 1.00 ms |
| `f1b7d9c` (Task 4, grammar) | 1.61 ms |
| `83a9fd2` (Task 5, slot kinds) | 2.81 ms |
| `1a401f5` (Task 6, rules table and blocks) | 4.92 ms |
| `27faa4c` (Task 10) | 5.10 ms |

The recorded baseline bands are 1.053–1.129 ms on 3.15 and 0.976–0.992 ms on 3.10 (`docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md`).

**Target:** the `import yuio.theme` line of `scripts/bench_theme`, taken the way the baseline was taken (the commands are under "How these numbers were taken" in the baseline file), is at most 2.1 ms on 3.15 and at most 1.95 ms on 3.10. Lower is better when it costs nothing in clarity.

**Target as ruled during this task's review:** the review showed that the collector-on line reads about 2.0 ms or about 3.5 ms on 3.15 depending on whether one collector pass lands inside the import, not on the code. The budget is therefore judged on the collector-off self time: the head must be at most 1 ms above the pre-engine commit `421ff71`, both measured in the same session, pinned and interleaved. The collector-on line is reported beside it. The task ended at +0.86 to +0.88 ms on 3.15 and +0.81 to +0.83 ms on 3.10.

**Interfaces:**
- Consumes: everything Tasks 4 to 10 put in `yuio/theme.py`.
- Produces: nothing new. Every public and private name, signature and return type that Tasks 4 to 10 produced stays as it is, because Tasks 11 to 13 and the tests use them.

- [ ] **Step 1: Find where the time goes**

Do not guess. Measure the import with `python -X importtime -c "import yuio.theme"` (self time of the `yuio.theme` line) and attribute the cost to constructs, for example by profiling the import with `cProfile` or by timing the module with one construct at a time stubbed out in a scratch copy. Candidates to check, not a list of conclusions:

- regular expressions compiled when the module is imported (Task 4);
- classes created with `@dataclass`, most of all with `slots=True` or `frozen=True` (Tasks 4 to 8);
- generic and subscripted base classes and other `typing` machinery evaluated at import (Task 5);
- the fifteen built-in slot objects and their checks (Task 5);
- what the theme metaclass does for every theme class when it is created, most of all for `DefaultTheme` with its 285 colours: parsing colour text into the class's block, the descriptors (Task 6).

Put a table in your report: construct, cost before, what you did, cost after.

- [ ] **Step 2: Move the cost off the import, largest first, measuring after each change**

Techniques that fit, in the order to prefer them:

1. Defer work to first use. A class's colour block can be built the first time the theme's blocks are asked for, because colour text is parsed with the bridge on and raises nothing in this plan. Rules are different: a malformed `rules` table must still raise `ThemeError` when the class is created, so rules are still parsed in the metaclass. `DefaultTheme` has no rules, so that costs nothing at import.
2. Compile a regular expression the first time it is needed, when it is not needed to import the module.
3. Replace a dataclass with a small hand-written class only when the measurement shows the dataclass machinery is a large share, and only with the same fields, the same `__slots__`, the same immutability and the same equality. `_Part` equality is used by tests. `_Rule` equality is relied on by the node tree, where two threads that fill the same node must store equal tuples. `SlotValue` stays final and frozen.

Rules for anything made lazy:

- The read path takes no lock. A lazily built value is finished before it is stored, and it is stored with one attribute or item store. Two threads may both build it; their results must be equal, and whichever is stored last stays.
- A class-level value built lazily is built once per class, never once per theme object.
- No behaviour changes. Every existing test passes unchanged. Do not edit an existing test. Where a deferred step has a property worth pinning (for example that a class's block is built once and holds the same entries as before), add a test for it.
- Public API, names, signatures and docstrings stay as they are.

- [ ] **Step 3: Check that the cost did not move somewhere worse**

Deferring work moves it to the first use. Measure and report, on 3.15 and 3.10:

- the `import yuio.theme` line, three pinned runs each, against the target;
- a fresh `yuio.theme.DefaultTheme()._compiled()` (it was about 44–49 µs on 3.15 and 52–56 µs on 3.10 before this task), separating the first compile in the process, which now pays for anything deferred, from later ones;
- one pinned run of `scripts/bench_theme` on 3.15, beside the baseline's bands.

If the target cannot be met without changing behaviour or a name another task uses, stop at the best behaviour-neutral result, and report the numbers and what remains as a concern.

- [ ] **Step 4: Gates**

Run: `uv run pytest test/test_theme.py test/test_string.py test/test_widget.py test/test_public_exports.py -x -q`
Expected: PASS. Run `test/test_theme.py` on 3.10 and on the free-threaded 3.15t as well.

Run: `poe lint && poe type`
Expected: green.

Run: `poe test`
Expected: all passed, with every file under `test/regression_data/` unchanged.

- [ ] **Step 5: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Keep theme parsing work off the import of yuio.theme"
```

### Task 11: A dummy context built from a theme and a terminal description

**Files:**
- Modify: `yuio/string.py:2339-2349` (`ReprContext.make_dummy`)
- Test: `test/test_string.py` (new class `TestMakeDummy`)

**Interfaces:**
- Consumes: `Theme.for_term`, `Theme.resolve_color`, the context operations of Task 10.
- Produces:

  ```python
  @staticmethod
  def make_dummy(
      *,
      theme: yuio.theme.Theme | None = None,
      is_unicode: bool = True,
      color_support: yuio.term.ColorSupport = yuio.term.ColorSupport.NONE,
      palette: yuio.term.TerminalPalette | None = None,
  ) -> ReprContext: ...
  ```

  With a theme, the context uses `theme.for_term(term, palette)`. Without one, it uses an empty `Theme()` unadapted, as today. Every existing caller passes `is_unicode` by keyword or nothing.

- [ ] **Step 1: Write the failing tests**

```python
from .conftest import make_palette


class TestMakeDummy:
    def test_with_no_theme_everything_is_unset(self):
        ctx = yuio.string.ReprContext.make_dummy()
        assert type(ctx.theme) is yuio.theme.Theme
        assert ctx.get_color("note") == Color.NONE
        assert ctx.get(MARKER) == ""
        assert ctx.width is None

    def test_a_theme_is_adapted_for_the_described_terminal(self):
        theme = yuio.theme.DefaultTheme()
        ctx = yuio.string.ReprContext.make_dummy(
            theme=theme,
            color_support=yuio.term.ColorSupport.ANSI_TRUE,
            palette=make_palette(),
        )
        assert ctx.theme is not theme
        assert ctx.term.color_support is yuio.term.ColorSupport.ANSI_TRUE
        assert ctx.theme.resolve_color("low_priority_color_a") == Color.fore_from_hex("#655151")
        assert theme.resolve_color("low_priority_color_a") == Color.FORE_NORMAL_DIM

    def test_an_ascii_terminal_reads_ascii_forms(self):
        theme = type("Themed", (yuio.theme.Theme,), {"rules": {"q": MARKER("▲ ", ascii="! ")}})()
        ctx = yuio.string.ReprContext.make_dummy(theme=theme, is_unicode=False)
        with ctx.scope("q"):
            assert ctx.get(MARKER) == "! "
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_string.py -x -q -k TestMakeDummy`
Expected: FAIL with `TypeError: make_dummy() got an unexpected keyword argument 'theme'`, from the second test. The first test passes already and pins the path with no theme.

- [ ] **Step 3: Implement the new signature**

Build the terminal as today, adding `color_support`. Adapt a given theme with `for_term(term, palette)`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest test/test_string.py test/test_desc.py test/test_cli.py test/test_parse.py test/test_io.py test/test_ext_sphinx.py -x -q`
Expected: PASS.

Run: `poe lint && poe type`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add yuio/string.py test/test_string.py
git commit -m "Let a dummy context take a theme and a terminal description"
```

### Task 12: The default-look test reads the record

**Files:**
- Test: `test/test_theme.py` (new class `TestDefaultLook`, helpers `_is_scoped`, `_read`, `_expected`)

**Interfaces:**
- Consumes: `test/theme_record.json` and `terminal_kinds` (Task 3); `ReprContext.make_dummy` (Task 11); `scope`, `get`, `COLOR` and the built-in slots (Tasks 5 and 10).
- Produces: `_is_scoped(entry) -> bool`, the one place that says which record entries the engine already answers. The second plan widens it unit by unit.

- [ ] **Step 1: Write the test**

`test/test_theme.py` needs `import yuio.string` for this.

```python
import contextlib


def _is_scoped(entry) -> bool:
    # Entries the engine answers: colors whose chain is one scope of the color's own name.
    if "removed" in entry:
        return False
    table, _, key = entry["id"].partition(":")
    return table == "colors" and entry["chain"] == [[key, {}]]


def _read(ctx, read):
    if read == "color":
        return repr(ctx.get(yuio.theme.COLOR))
    value = ctx.get(getattr(yuio.theme, read["slot"].removeprefix("yuio.theme.")))
    field = read.get("field")
    if field in ("start", "end"):
        # A gradient end is laid over the color of the scope it is drawn in.
        return repr(ctx.get(yuio.theme.COLOR) | value[("start", "end").index(field)])
    if field is not None:
        return getattr(value, field)
    return value if isinstance(value, str) else "".join(value)


def _expected(entry, kind, is_unicode):
    baseline = entry["baseline"]
    return baseline[kind] if kind in baseline else baseline["unicode" if is_unicode else "ascii"]


class TestDefaultLook:
    @pytest.mark.parametrize("kind", list(terminal_kinds()))
    def test_scoped_entries_look_as_recorded(self, record, kind):
        support, palette = terminal_kinds()[kind]
        checked = 0
        for is_unicode in (True, False):
            ctx = yuio.string.ReprContext.make_dummy(
                theme=yuio.theme.DefaultTheme(),
                is_unicode=is_unicode,
                color_support=support,
                palette=palette,
            )
            for entry in record["entries"]:
                if not _is_scoped(entry):
                    continue
                with contextlib.ExitStack() as stack:
                    for name, attrs in entry["chain"]:
                        stack.enter_context(ctx.scope(name, **attrs))
                    assert _read(ctx, entry["read"]) == _expected(
                        entry, kind, is_unicode
                    ), entry["id"]
                checked += 1
        assert checked == 39 * 2
```

The count is the 40 plain-word keys of today's default theme less `task`, which the bridge treats as an old path and whose chain is `task sep`.

- [ ] **Step 2: Run the test**

Run: `uv run pytest test/test_theme.py -x -q -k TestDefaultLook`
Expected: PASS for all seven kinds. A failure names an entry where the engine and today's lookup disagree. Fix the engine, never the record.

- [ ] **Step 3: Prove the test can fail**

Change the `256-dark` baseline of `colors:note` in `test/theme_record.json` to `"<Color>"`, run the same command, and confirm it fails naming `colors:note`. Then restore the file with `git checkout test/theme_record.json`.

- [ ] **Step 4: Lint**

Run: `poe lint`
Expected: green.

- [ ] **Step 5: Commit**

```bash
git add test/test_theme.py
git commit -m "Check the engine against the record of today's look"
```

### Task 13: Typing checks, the changelog, and the numbers after the engine

**Files:**
- Test: `test/test_theme.py` (new class `TestSlotTyping`)
- Modify: `yuio/theme.py` (module docstring), `yuio/string.py` and `yuio/widget.py` (the documented members of `ReprContext` and `RenderContext`), `CHANGELOG.md` (under `## [Unreleased]`)
- Modify: `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md`

**Interfaces:**
- Consumes: the `assert_types` fixture (`test/conftest.py:728`), which type-checks a snippet with pyright, ty and pyrefly, and takes `expect=` as a mapping from checker name to the exact `(line, rule)` pairs it must report; `scripts/bench_theme` (Task 2).
- Produces: nothing later tasks use.

- [ ] **Step 1: Write the typing tests**

```python
class TestSlotTyping:
    def test_reads_have_the_type_the_kind_promises(self, assert_types):
        assert_types(
            """
            from collections.abc import Sequence

            import yuio.color
            import yuio.string
            import yuio.theme
            from typing_extensions import assert_type

            ctx = yuio.string.ReprContext.make_dummy()
            assert_type(ctx.get(yuio.theme.MARKER), str)
            assert_type(ctx.get(yuio.theme.OVERFLOW), str)
            assert_type(ctx.get(yuio.theme.SPINNER), Sequence[str])
            assert_type(ctx.get(yuio.theme.RULER), yuio.theme.RulerParts)
            assert_type(
                ctx.get(yuio.theme.GRADIENT), tuple[yuio.color.Color, yuio.color.Color]
            )
            assert_type(ctx.get(yuio.theme.COLOR), yuio.color.Color)
            assert_type(ctx.get_color("marker"), yuio.color.Color)
            """
        )

    def test_three_mistakes_are_rejected_before_anything_runs(self, assert_types):
        assert_types(
            """
            from yuio.theme import GradientSlot, RulerParts, RulerSlot, TextSlot

            TextSlot()(1)
            GradientSlot()("blue", "magenta", ascii="x")
            RulerSlot()(RulerParts(), ascii="-")
            """,
            expect={},
        )
```

- [ ] **Step 2: Pin what each checker reports**

Run: `uv run pytest test/test_theme.py -q -m "" -k TestSlotTyping`
Expected: the first test passes for all three checkers. The second fails once per checker, and each failure message lists the diagnostics that checker produced as `(line, rule)` pairs. The command has no `-x`, so all three checkers report.

Each checker must report exactly one diagnostic on each of lines 3, 4 and 5 of the snippet. Copy the three pairs per checker into `expect=`, keyed `"pyright"`, `"ty"` and `"pyrefly"`. If a checker reports nothing for one of the three lines, the signature from Task 5 does not reject that mistake: fix the signature, not the expectation.

- [ ] **Step 3: Run the typing tests to verify they pass**

Run: `uv run pytest test/test_theme.py -x -q -m "" -k TestSlotTyping`
Expected: PASS for all three checkers.

- [ ] **Step 4: Document the new public names**

Add a section to the module docstring of `yuio/theme.py`, titled "Scopes, rules and slots", that lists with autodoc directives: `ThemeError`, `Slot`, `StackingSlot`, `InheritingSlot`, `SlotValue`, the five kinds, `RulerParts`, `ColorSlot`, `COLOR`, the fifteen built-in slots, `Theme.rules`, `Theme.add_rule` and `Theme.resolve_color`. Say in one sentence that colour paths still work and are removed later. The four context operations are defined on a private base, so list `scope`, `scopes`, `get` and `cache_key` with `automethod` and `autoattribute` entries under both `ReprContext` and `RenderContext`, list `get_color` under `RenderContext` too, which did not have it, and write their docstrings on the base.

Add to `CHANGELOG.md` under `## [Unreleased]`:

```markdown
- [added] Themes gain a `rules` table that matches chains of scopes with
  selectors, typed slots for decorations (`yuio.theme.TextSlot` and friends),
  `Theme.add_rule` and `Theme.resolve_color`. `ReprContext` and `RenderContext`
  gain `scope`, `scopes`, `get` and `cache_key`, and `RenderContext` gains
  `get_color`. Color paths still work; a later change moves Yuio's own output
  onto scopes and removes them.

- [changed] A color name such as `note` is now read through the theme's class
  order. A name set with `Theme.set_color` in `__init__` or `for_term` no longer
  overrides a derived class's table entry, and a name set on a theme instance
  from outside any class, as `yuio.theme.load` does for a theme file, is no
  longer replaced when `for_term` sets it too. An empty-string key in `colors`
  no longer colors every lookup.
```

`poe lint` rewrites the `[added]` prefix.

- [ ] **Step 5: Run the whole gate**

Run: `poe test && poe lint && poe type && poe doc`
Expected: all green.

Run: `git diff --stat main -- test/regression_data`
Expected: no output.

- [ ] **Step 6: Take the numbers after the engine**

Run: `uv run --no-sync python scripts/bench_theme` and `uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme`

Append both outputs to `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md` under `## After the engine`, with the commit they were taken at. Compare each line with the baseline in the same file. Only word-shaped colour lookups and the building of a context go through the engine so far, so the workloads should sit inside the baseline's bands. Take three pinned runs per interpreter, the way the baseline file says its numbers were taken, on a machine with no CPU-heavy job running. A workload counts as slower when the median of its three runs is above the top of its baseline band. The import budget is judged on the `import yuio.theme (gc off)` line: measure it at the head and at the pre-engine commit `421ff71` in the same session, pinned and interleaved, and the head must be at most 1 ms above. Report the collector-on line, and the recorded collector-off baseline, beside it. If a workload is slower, or the import is over budget, stop and report the numbers; the feature plan hands that case to a software architect before anything is changed.

- [ ] **Step 7: Commit**

```bash
git add yuio/theme.py yuio/string.py yuio/widget.py test/test_theme.py CHANGELOG.md docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md
git commit -m "Document the theme engine and record its cost"
```

---

## What comes after this plan

The second plan is written: [`migration-plan/00-overview.md`](migration-plan/00-overview.md) and the eight unit plans beside it. The maintainer looked over the record first: "Very brief look at theme record looks fine, and we can tune anything later."

The second plan covers units 5 to 11 of the feature plan: highlighters; strings and descriptions; documents; command line, app and parsing; widgets; messages, logging and tasks; and the removal of paths with the documentation. It is written once the maintainer has reviewed `test/theme_record.json`, because each of those units adds the default theme's rules for the entries it moves and widens `_is_scoped` to cover them.

Three engine behaviours wait for that plan's last unit, because they cannot hold while old paths live in `colors`:

- A malformed colour name or colour text in a class's `colors` table raising `ThemeError` when the class is created.
- `Theme.check()` raising `ThemeError` for a loop, in place of today's `RecursiveThemeWarning`.
- A colour code no longer being accepted where a colour is named.

Import time is not a gate for that plan. The maintainer dropped the import criterion after the engine landed: "Optimizing import timings is out of scope here." The engine's own import cost, about 0.9 ms with the collector off, stays as it is, rules stay parsed when a theme class is created, and units 5 to 11 do not gate on import time. The benchmark still prints both import lines, and the workload half of the criterion stands: no workload slower than its baseline band.

One note for that plan's tests. A context keeps the rule tree it started with, so a test that builds a context and
then calls `ctx.theme.set_color(...)` reads the old tree once the key it sets is a colour name. Two tests do this
today, at `test/test_desc.py:187-190` and `test/test_cli.py:1740-1744`. They pass under this plan only because every
key they set is a path, so the second plan moves each `set_color` call before the context is built.

### Carried from this plan's reviews

The reviews of this plan's tasks and of the whole branch left these for the second plan. None changes what Yuio draws
today.

Engine and contexts:

- `RenderContext.get_color` does not send a path, or a name with paths under it, to today's lookup the way
  `ReprContext.get_color` does: `rc.get_color("task")` reads no colour and `rc.get_color("task/log")` raises. Dispatch
  the same way while the bridge exists, or settle it in the widget unit.
- Slots are told apart by identity, but stored in a mapping keyed by `==`. A third-party kind written as a frozen
  dataclass merges distinct slots, and a deep copy or pickle of a theme drops slot rules added with `add_rule`. Give
  slots identity-based hashing and `__deepcopy__`/`__reduce__`, or key them another way, and say so in the guide for
  writing a kind.
- Attribute names are not checked when a scope opens, so `ctx.scope("msg", Tag="info")` opens an attribute no selector
  can test. Check names when a node is created; that also takes the name pattern off the path of every scope open, which
  measured about 170 ns of a 560 ns open and close.
- The memo that decides whether a colour string goes to the engine has no size limit. Cap it like the node tables, or
  let it go with the bridge.
- A malformed `rules` table (not a mapping, or a selector that is not text) raises `AttributeError`, not `ThemeError`
  with the class and selector named. `_Rule.__hash__` can never succeed; `__hash__ = None` says so.
- A deep copy or pickle drops `__slots__` attributes of a `Theme` subclass, and an override of `Theme.get_color` is not
  reached for the words inside a path's value on engine reads.
- A direct `Theme.resolve_color` call with an old path keeps no memo (about 14 to 46 µs a call) and repeats its
  warnings. Both end when paths are deleted.

Tests:

- One theme's node tree read from many threads at once: contexts opening the same chains and reading `COLOR` and slots,
  on the free-threaded build.
- Matching cases the suite does not pin: backtracking (`a > b > c d` on `a b c x b c d`), rank across named and
  wildcard rules (`{"a": "red", "*[k=v]": "green"}` on `a[k=v]`), the implicit colour rule against a written one, the
  `direct` reset after `>` (`a > b c`), and a kind that both stacks and inherits.
- The default-look test: `_read` joins frames into one string, so a rule with multi-character spinner frames could
  match the record while drawing differently; and the test stops at the first mismatch per terminal kind and does not
  say which Unicode setting failed. Fix both before `_is_scoped` widens.
- Check each entry a unit moves against today's lookup while that lookup still exists; nothing recomputes the record's
  baselines from live code.
- The typing fixture compares sets of `(line, rule)`, so a second error of the same rule on one line is invisible; add
  a line that must type-check cleanly.

Documentation:

- The thread contract ("a theme can be read from any thread at any time, and is not changed after it is handed to
  Yuio") is not in the `Theme` documentation.
- `yuio/ext/ai/_data/guidance/references/theming.md` does not mention rules, scopes or slots.
- Private parameters show in two rendered signatures, `ReprContext(_node=...)` and `SlotValue(_slot, _value, _ascii)`;
  the documentation build has no way to hide them yet.
- A lone `*` rule on an inheriting kind applies once more at every level. That is harmless for colour, the only
  built-in inheriting kind; say so on `InheritingSlot`.
