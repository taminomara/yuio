# Theme Scopes and Selectors, Follow-ups to Unit 4: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the default-look test, the test theme and the record script what every later unit needs, and close the engine items the first plan's reviews carried over, without changing anything Yuio draws.

**Architecture:** Four tasks on the engine in `yuio/theme.py`, its tests and `scripts/capture_theme_record`. The default-look test learns which record entries have moved, the test theme takes its decorations from `DefaultTheme.rules`, the record script gains a check mode that runs in the suite, slots keep their identity across copies, and scopes and rule tables check what they are given.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` and `docs/plans/theme-scopes-and-selectors/feature-specification.md`, with the decision logs under `artifacts/`, the vocabulary in `artifacts/scope-model.md` and the record in `test/theme_record.json`. This is one of eight unit plans; [`00-overview.md`](00-overview.md) says how they fit together and where they depart from the feature plan.

**Planning notes:** [`notes/04-follow-ups.md`](notes/04-follow-ups.md) records the interfaces between this unit and the others, its record items, the entries it deletes, the decisions made while planning and the probes behind them.

## Global Constraints

The section "Global Constraints" of [`00-overview.md`](00-overview.md) binds every task of this plan. Read it before the first task, and hand it to every implementer and reviewer. Its "Record bookkeeping" table gives the value the two counts in `test/test_theme.py` must have after each task.

## Review Focus

Inputs and conditions in this unit's area that the spec implies and that are most likely to bite, each with the test that pins it.

1. A theme deep-copied or pickled keeps slot rules added with `add_rule`; today it silently drops them. Pinned by `TestCopyAndForTerm::test_a_duplicate_keeps_slot_rules_added_with_add_rule`.
2. `ctx.scope("msg", Tag="info")` raises naming the attribute and leaves the context at its scope; today it opens a scope no selector can test. Pinned by `TestScopes::test_an_attribute_name_must_be_an_attribute_name`.
3. A widget reading `rc.get_color("task/log")` during units 5 to 10 gets today's colour; today it raises `ValueError`. Pinned by `TestRenderContextScopes::test_a_color_path_goes_to_the_theme_lookup`.

---

## Follow-ups to unit 4

This part runs before unit 5. It builds the test and tooling scaffolding every later unit uses, and it closes the engine
items the first plan's reviews carried over. It starts from head `2461a1d`: the engine is in place, `DefaultTheme` and
`TestTheme` have no rules, and `TestDefaultLook` checks the 39 plain colour names through `_is_scoped(entry)`. Nothing in
this part changes what Yuio draws, and no entry moves: `_SCOPED` starts empty and the default-look count stays 39.

### Task 4.1: The default-look test and the test theme are ready for moved entries

**Files:**
- Modify: `test/test_theme.py` (`_is_scoped` line 742, `_read` line 750, `_expected` line 763, `TestDefaultLook` lines 772-794; the import from `.conftest` line 32)
- Modify: `test/conftest.py` (new `_slot_rules` and `_merge_rules` above `TestTheme` line 41; `TestTheme.rules`)
- Modify: `test/test_desc.py` (fixture `ctx` lines 185-191), `test/test_cli.py` (`TestMetavarNodes.ctx` lines 1738-1745)
- Test: `test/test_theme.py` (`TestDefaultLook`)

**Interfaces:**
- Consumes: `test/theme_record.json`, `terminal_kinds()`, `ReprContext.make_dummy`, `themed()` (`test/test_theme.py:1724`).
- Produces: `_SCOPED: tuple[str, ...]`, `_is_scoped(entry) -> bool`, `_drawn(color: Color | str) -> str` in `test/test_theme.py`; `_slot_rules(rules: Mapping[str, object], /) -> dict[str, list[SlotValue]]` and `_merge_rules(*tables: Mapping[str, object]) -> dict[str, list[object]]` in `test/conftest.py`; `TestTheme.rules = _merge_rules(_slot_rules(DefaultTheme.rules), {...})`, whose second table holds `TestTheme`'s colour rules. `test_scoped_entries_look_as_recorded` runs once per terminal kind and Unicode setting and asserts `len(moved) == 39`.

- [ ] **Step 1: Write the failing tests**

`contextlib`, `re` and `sys` are already imported. Import `_merge_rules` and `_slot_rules` beside `make_palette, terminal_kinds`, and `from .conftest import TestTheme as _TestTheme`, as `test/test_widget.py:16` does: under its own name pytest tries to collect the class and warns. Replace `_is_scoped`, `_read`, `_expected` and `TestDefaultLook` with:

```python
# Record ids the engine answers besides the plain color names. An item that
# ends in "/" is a prefix of ids; any other item is one whole id.
_SCOPED: tuple[str, ...] = ()


def _is_scoped(entry) -> bool:
    if "removed" in entry:
        return False
    entry_id = entry["id"]
    table, _, key = entry_id.partition(":")
    if table == "colors" and entry["chain"] == [[key, {}]]:
        return True
    return any(
        entry_id.startswith(item) if item.endswith("/") else entry_id == item
        for item in _SCOPED
    )


_OFF_FLAG = re.compile(r" (?:bold|dim|italic|underline|inverse|blink)=False")


def _drawn(color: Color | str) -> str:
    # `Color.as_code` resets every flag first, so a flag that is off draws
    # like an unset one. A string is a color's repr, as the record holds them.
    return _OFF_FLAG.sub("", color if isinstance(color, str) else repr(color))


def _slot(read) -> yuio.theme.Slot[object]:
    return getattr(yuio.theme, read["slot"].removeprefix("yuio.theme."))


def _read(ctx, read):
    if read == "color":
        return _drawn(ctx.get(yuio.theme.COLOR))
    value = ctx.get(_slot(read))
    field = read.get("field")
    if field in ("start", "end"):
        # A gradient end is laid over the color of the scope it is drawn in.
        return _drawn(ctx.get(yuio.theme.COLOR) | value[("start", "end").index(field)])
    if field is not None:
        return getattr(value, field)
    return value if isinstance(value, str) else tuple(value)


def _expected(entry, kind, is_unicode):
    baseline = entry["baseline"]
    if kind in baseline:
        return _drawn(baseline[kind])
    value = baseline["unicode" if is_unicode else "ascii"]
    if isinstance(_slot(entry["read"]), FramesSlot):
        # Today's patterns hold one frame per character.
        return tuple(value)
    return value


class TestDefaultLook:
    @pytest.mark.parametrize("is_unicode", [True, False], ids=["unicode", "ascii"])
    @pytest.mark.parametrize("kind", list(terminal_kinds()))
    def test_scoped_entries_look_as_recorded(self, record, kind, is_unicode):
        support, palette = terminal_kinds()[kind]
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.DefaultTheme(),
            is_unicode=is_unicode,
            color_support=support,
            palette=palette,
        )
        moved = [entry for entry in record["entries"] if _is_scoped(entry)]
        wrong = []
        for entry in moved:
            with contextlib.ExitStack() as stack:
                for name, attrs in entry["chain"]:
                    stack.enter_context(ctx.scope(name, **attrs))
                drawn = _read(ctx, entry["read"])
            if drawn != (recorded := _expected(entry, kind, is_unicode)):
                wrong.append(f"{entry['id']}: drew {drawn!r}, recorded {recorded!r}")
        assert not wrong, "\n".join(wrong)
        assert len(moved) == 39

    def test_an_item_ending_in_a_slash_covers_every_id_under_it(self, monkeypatch):
        monkeypatch.setattr(
            sys.modules[__name__], "_SCOPED", ("colors:hl/", "unicode+ascii:overflow")
        )

        def entry(entry_id, chain=(("x", {}),)):
            return {"id": entry_id, "chain": [list(link) for link in chain]}

        assert _is_scoped(entry("colors:hl/kwd"))
        assert _is_scoped(entry("colors:hl/str/esc"))
        assert not _is_scoped(entry("colors:hl"))
        assert _is_scoped(entry("unicode+ascii:overflow"))
        assert not _is_scoped(entry("unicode+ascii:overflow/x"))
        assert _is_scoped(entry("colors:note", [("note", {})]))
        assert not _is_scoped({"id": "colors:hl/x", "removed": "nothing reads it"})

    def test_a_flag_that_is_off_draws_like_an_unset_one(self):
        off = Color(fore=Color.FORE_RED.fore, bold=False, underline=False)
        support = yuio.term.ColorSupport.ANSI_256
        assert off.as_code(support) == Color.FORE_RED.as_code(support)
        assert _drawn(off) == _drawn(Color.FORE_RED) == "<Color fore=<RED>>"
        assert _drawn(repr(Color.STYLE_NORMAL)) == "<Color>"
        assert _drawn(Color.STYLE_BOLD) == "<Color bold=True>"

    def test_frames_are_compared_one_by_one(self, record):
        (entry,) = [
            e for e in record["entries"] if e["id"] == "unicode+ascii:spinner/pattern"
        ]
        recorded = _expected(entry, "no-palette", True)
        for frames, matches in [(["⣤⣤⣤⠶", "⠛⠛⠛⠶"], False), ("⣤⣤⣤⠶⠛⠛⠛⠶", True)]:
            theme = themed({"task[status=running]": yuio.theme.SPINNER(frames)})()
            ctx = yuio.string.ReprContext.make_dummy(theme=theme)
            with ctx.scope("task", status="running"):
                drawn = _read(ctx, entry["read"])
            assert "".join(drawn) == entry["baseline"]["unicode"]
            assert (drawn == recorded) is matches

    def test_the_test_theme_takes_the_default_themes_slot_rules(self):
        marker, spinner = yuio.theme.MARKER("> "), yuio.theme.SPINNER("⣤")
        assert _slot_rules(
            {"a": "red", "b": [marker, "bold"], "c": spinner, "d": Color.FORE_RED}
        ) == {"b": [marker], "c": [spinner]}
        for selector, slots in _slot_rules(yuio.theme.DefaultTheme.rules).items():
            assert list(_TestTheme.rules[selector])[: len(slots)] == slots

    def test_merged_tables_keep_every_declaration_of_a_selector(self):
        marker, spinner = yuio.theme.MARKER("> "), yuio.theme.SPINNER("⣤")
        merged = _merge_rules(
            {"q": marker, "a": [spinner]}, {"b": "red", "q": "blue", "a": ("bold",)}
        )
        assert merged == {"q": [marker, "blue"], "a": [spinner, "bold"], "b": ["red"]}
        assert list(merged) == ["q", "a", "b"]
        theme = themed({"q": merged["q"]})()
        assert chain(theme, "q").slot(yuio.theme.MARKER, True) == "> "
        assert chain(theme, "q").color == BLUE
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestDefaultLook`
Expected: ERROR collecting `test/test_theme.py`: `ImportError: cannot import name '_merge_rules' from 'test.conftest'`.

- [ ] **Step 3: Add `_slot_rules` and `_merge_rules`, and give `TestTheme` its rules**

In `test/conftest.py`, above `TestTheme`, add two helpers. Both read a value that is a list or tuple as its declarations and any other value as one declaration.

- `_slot_rules(rules: _t.Mapping[str, object], /) -> dict[str, list[yuio.theme.SlotValue]]` keeps the `SlotValue` declarations of each selector in order, and keeps a selector only when at least one is left.
- `_merge_rules(*tables: _t.Mapping[str, object]) -> dict[str, list[object]]` returns one table. A selector keeps its place of first appearance, and its declarations from every table, in table order.

Make these the first lines of `TestTheme`:

```python
    rules = _merge_rules(
        _slot_rules(yuio.theme.DefaultTheme.rules),
        {
            # color rules, added unit by unit
        },
    )
```

`Theme.rules` read on a class is that class's own table (`_ThemeMeta.__new__`, `yuio/theme.py:2329-2337`), which is where later units write `DefaultTheme`'s rules. Today both tables are empty, so `TestTheme.rules` is `{}`.

- [ ] **Step 4: Move the two late `set_color` calls before their context is built**

A context keeps the rule tree it started with. In both fixtures, build a `yuio.theme.Theme()`, call `set_color` on it with the same keys and colours as today, and return `yuio.string.ReprContext.make_dummy(theme=theme)`. Add `import yuio.theme` to both files. The fixtures are `test/test_desc.py::ctx` (calls at lines 188-190) and `test/test_cli.py::TestMetavarNodes.ctx` (calls at lines 1741-1744). `test/test_hl.py` and `test/test_string_314.py` set colours from autouse fixtures, which run before any context fixture; they need no change.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest test/test_theme.py test/test_desc.py test/test_cli.py -x -q`
Expected: PASS. `TestDefaultLook` runs 14 cases of the look test, each checking 39 entries, and 5 helper tests.

- [ ] **Step 6: Prove the look test reports every mismatch and its setting**

Set the `256-dark` baselines of `colors:note` and `colors:code` in `test/theme_record.json` to `"<Color>"` and run `uv run pytest test/test_theme.py -q -k test_active_entries`. Expected: exactly `[256-dark-unicode]` and `[256-dark-ascii]` fail, and each message lists both ids, as `colors:code: drew '<Color bold=True>', recorded '<Color>'`. Restore with `git checkout test/theme_record.json`.

- [ ] **Step 7: Run the gates**

Run: `poe lint`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 8: Commit**

```bash
git add test/test_theme.py test/conftest.py test/test_desc.py test/test_cli.py
git commit -m "Check moved record entries per Unicode setting and frame by frame"
```

### Task 4.2: The capture script checks the record against today's tables

**Files:**
- Modify: `scripts/capture_theme_record` (module docstring lines 3-7; `main` lines 252-304; new `RENAMED`, `candidate_keys`, `reads_of`, `live_entries`)
- Modify: `test/theme_record.json` (a `reads` list on each of the three extras; nothing else changes)
- Test: `test/test_theme.py` (`TestThemeRecord`: new fixture `capture_script`, four new tests, and `test_every_theme_entry_is_recorded_once` line 668 and `test_entries_are_well_formed` line 683 changed)

**Interfaces:**
- Consumes: the record and the script as Task 3 of the first plan left them.
- Produces:
  - `scripts/capture_theme_record --check`, an append-only write mode, and a suite test that runs the check, so every later unit's `poe test` checks the surviving entries.
  - In the script:
    - `RENAMED: dict[str, str]`, empty;
    - `candidate_keys(path: str) -> set[str]`;
    - `reads_of(expression: str, tables: Iterable[Mapping[str, object]]) -> list[str]`;
    - `live_entries(recorded, theme=DefaultTheme, renamed=None) -> dict[str, dict]`.
  - Every `extra:` entry of the record carries `reads`, the sorted keys its baseline was read from.

- [ ] **Step 1: Write the failing tests**

Add `import runpy`, and above `TestThemeRecord`:

```python
_SCRIPT = pathlib.Path(__file__).parents[1] / "scripts" / "capture_theme_record"


@pytest.fixture(scope="module")
def capture_script():
    return runpy.run_path(str(_SCRIPT))
```

In `test_every_theme_entry_is_recorded_once`, take `capture_script` and build the expected colour ids as `{capture_script["RENAMED"].get(key, f"colors:{key}") for key in theme.colors}`. In `test_entries_are_well_formed`, replace `assert set(entry) == {"id", "chain", "read", "baseline"}` with:

```python
            extra = entry["id"].startswith("extra:")
            fields = {"id", "chain", "read", "baseline"} | ({"reads"} if extra else set())
            assert set(entry) == fields, entry["id"]
            if extra:
                assert entry["reads"] == sorted(set(entry["reads"])), entry["id"]
```

Add to `TestThemeRecord`:

```python
    def test_the_record_matches_the_default_theme(self):
        result = subprocess.run(
            [sys.executable, str(_SCRIPT), "--check"],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert re.fullmatch(
            r"\d+ checked, \d+ skipped, 0 differ, 0 not recorded\n", result.stdout
        )

    def test_an_extra_records_the_keys_it_is_read_from(self, capture_script):
        candidate_keys = capture_script["candidate_keys"]
        reads_of = capture_script["reads_of"]
        assert candidate_keys("msg/text:heading/2") == {
            "",
            "msg",
            "msg/text",
            ":heading",
            ":heading/2",
            "msg:heading",
            "msg:heading/2",
            "msg/text:heading",
            "msg/text:heading/2",
        }
        assert candidate_keys("code") == {"", "code"}
        table = {
            "a": "bold",
            "a/b:c": "x/y",
            "x": Color.FORE_RED,
            "x/y": "#ff0000",
            "a/b/c": "z",
            "z": "q",
            "q": "z",
        }
        assert reads_of("a/b:c/d", [table]) == ["a", "a/b:c", "x", "x/y"]
        assert reads_of("a/b/c #00ff00", [table]) == ["a", "a/b/c", "q", "z"]
        assert reads_of("a/b:c", [{"a": "bold"}, {"a/b:c": "x"}]) == ["a", "a/b:c"]

    def test_an_extra_is_skipped_once_a_key_it_was_read_from_is_gone(
        self, record, capture_script
    ):
        recorded = {entry["id"]: entry for entry in record["entries"]}
        colors = dict(yuio.theme.DefaultTheme.colors)
        del colors["menu/text/help_info:help"]
        assert "menu/text" in colors
        shrunk = type("Shrunk", (yuio.theme.Theme,), {"colors": colors})
        live = capture_script["live_entries"](recorded, shrunk)
        assert "extra:help-bar-hint-is-muted" not in live
        marker = "extra:marker-ignores-message-color"
        assert live[marker] == recorded[marker]

    def test_a_renamed_key_continues_its_recorded_entry(self, record, capture_script):
        recorded = {entry["id"]: entry for entry in record["entries"]}
        colors = dict(yuio.theme.DefaultTheme.colors)
        colors["note_color"] = colors.pop("note")
        renamed = type("Renamed", (yuio.theme.Theme,), {"colors": colors})
        live = capture_script["live_entries"](
            recorded, renamed, {"note_color": "colors:note"}
        )
        assert "colors:note_color" not in live
        assert live["colors:note"] == recorded["colors:note"]
```

The skip test is the case that matters to unit 9. Task 9.2 deletes `menu/text/help_info:help` but keeps `menu/text` until Task 10.2, and today's lookup then falls back to `menu/text`.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_theme.py -q -k TestThemeRecord`
Expected: 6 FAIL.
- `test_the_record_matches_the_default_theme` fails on the `re.fullmatch` line; stdout is `365 entries: 285 colors, 77 decorations, 3 extras; 1 removed`. Today's script ignores `--check` and rewrites the record with identical content: `git status --short test/theme_record.json` prints nothing.
- `test_entries_are_well_formed` fails on the first extra, which has no `reads`.
- The other four fail with `KeyError`: `'RENAMED'`, `'candidate_keys'`, and `'live_entries'` twice. `runpy.run_path` runs the script's top level only, not `main`.

- [ ] **Step 3: Split computing from writing, record what an extra reads, and add `--check`**

Move the body of `main` that builds entries into `live_entries(recorded, theme=yuio.theme.DefaultTheme, renamed=None)`. `renamed=None` means `RENAMED`. The function returns entries keyed by id, passed through `json.loads(json.dumps(...))` so chains compare as the lists the file holds. It builds them from `theme` and its `for_term` copies, as today:

- A key of today's `colors` gives the id `renamed.get(key, f"colors:{key}")`. Its chain and read come from `expand(COLORS, …)` of that id's key, and its baseline from today's lookup of `key`. `RENAMED` maps keys of `colors` only: `task`, for one, is both a colour key and a decoration key.
- A key of today's decoration tables gives its entry as today.
- An `EXTRAS` row passes its expression whole to today's `Theme.get_color`, which lays its space-separated paths over each other, left to right. The entry adds `"reads": reads_of(expression, tables)`, where `tables` are the `colors` of `theme()` and of its seven `for_term` copies. A row whose id is recorded is computed only while every key of its recorded `reads` is still a key of `theme().colors`; otherwise it is skipped.

The two helpers:

- `candidate_keys(path)` holds exactly the keys today's lookup reads for one path.
  - Split the path at its first colon, as `Theme.__parse_path` does.
  - Join each `/`-prefix of the part before the colon, the empty one included, with each `/`-prefix of the part after it, again including the empty one. A non-empty second prefix follows a `:`, so a plain name `code` gives `{"", "code"}`.
  - The lookup (`Theme.__get_color_in_loc` and `__get_color_in_ctx`, `yuio/theme.py:2991-3021`) reads the node of every loc prefix and, under each, every ctx prefix.
- `reads_of(expression, tables)` returns, sorted, every candidate key of every word that is a key of some table. When such a key's value in a table is a string, it does the same for that value's words, visiting each word once. A colour code has no key among its candidates, so it adds nothing.

`main` compares `live_entries(recorded)` with the file's entries by id, whole entries (chain, read, baseline and `reads`):

- `--check` prints `differs: <id>` for each id in both whose entries differ, `not recorded: <id>` for each live id the file lacks, then `{n} checked, {m} skipped, {d} differ, {u} not recorded`. Skipped counts recorded ids that today's tables no longer give. It exits 1 when `d` or `u` is not zero.
- With no argument, an existing file is never changed or shrunk: when any entry differs, the script exits 1 and writes nothing; otherwise it adds the entries the file lacks, sorted by id as today, writes the file in today's layout, and prints `{total} entries, {u} added`. With no file, it writes every entry, as today.

Update the docstring: the script checks the record with `--check`, adds entries the record lacks (an extra added to `EXTRAS`), and never changes a recorded entry.

- [ ] **Step 4: Give the three recorded extras their `reads`**

Add a `"reads"` list after `"baseline"` in each of the three `extra:` entries of `test/theme_record.json`:

- `extra:admonition-title-ignores-quote`: `["blue", "bold", "heading_color", "msg/text:admonition/title", "msg/text:admonition/title/warning", "normal", "primary_color", "warning_color", "yellow"]`
- `extra:help-bar-hint-is-muted`: `["low_priority_color_a", "menu/text", "menu/text/help_info:help", "muted", "normal", "primary_color"]`
- `extra:marker-ignores-message-color`: `["msg/decoration", "muted", "secondary_color"]`

Then run `uv run --no-sync python scripts/capture_theme_record`. Expected: `365 entries, 0 added`, and the file is rewritten in the script's layout. `git diff --stat test/theme_record.json` shows 27 insertions and 3 deletions: the three lists, and a comma after each `"baseline"` block. No baseline changes.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest test/test_theme.py -x -q -k "TestThemeRecord or TestDefaultLook"`
Expected: PASS. `uv run --no-sync python scripts/capture_theme_record --check` prints `365 checked, 0 skipped, 0 differ, 0 not recorded`.

- [ ] **Step 6: Prove the check can fail**

Copy `test/theme_record.json` to a scratch file; `git checkout` would also drop Step 4's lists. Set the `256-dark` baseline of `colors:note` to `"<Color>"`, and delete the `extra:help-bar-hint-is-muted` entry. Run `uv run --no-sync python scripts/capture_theme_record --check`. Expected: exit 1, with `differs: colors:note`, `not recorded: extra:help-bar-hint-is-muted` and `364 checked, 0 skipped, 1 differ, 1 not recorded`. Run the script with no argument: it exits 1 and the file keeps both edits. Copy the scratch file back.

- [ ] **Step 7: Run the gates**

Run: `poe lint`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing, and `git diff test/theme_record.json` shows only Step 4's lists.

- [ ] **Step 8: Commit**

```bash
git add scripts/capture_theme_record test/test_theme.py test/theme_record.json
git commit -m "Check the theme record against today's tables in the test suite"
```

### Task 4.3: The engine's matching cases are pinned, and slots keep their identity

**Files:**
- Modify: `yuio/theme.py` (`Slot` lines 991-1040: docstring, `_declare`; new `__copy__`, `__deepcopy__`, `__reduce__`; new module function `_slot_at`; `import sys`)
- Test: `test/test_theme.py` (`TestGrammar.test_selectors` line 1054, `TestSlots` line 1149, `TestSlotTyping` line 1280, `TestCopyAndForTerm` line 800, `TestChains` line 1736, `TestSlotsOnChains` line 1903)

**Interfaces:**
- Consumes: `themed`, `chain`, `M`, `DEPTH`, `DIGITS`, `DUPLICATES` in `test/test_theme.py`.
- Produces: `copy.copy(slot) is slot`, `copy.deepcopy(slot) is slot`, and `pickle.loads(pickle.dumps(slot)) is slot` for a slot held by a module global. Pickling any other slot raises `TypeError`. `Slot._declare` raises `TypeError` for a kind that defines `__eq__` or `__hash__`. A theme's deep copy or pickle keeps slot rules added with `add_rule`.

- [ ] **Step 1: Pin the matching cases the suite does not cover**

These pass on today's engine; they guard the engine edits in this task and the next. Add `("a > b c", (P("a", ()), P("b", (), True), P("c", ())))` to the cases of `TestGrammar.test_selectors`. Add three lines to the snippet of `TestSlotTyping.test_three_mistakes_are_rejected_before_anything_runs`, after line 5, which every checker must pass cleanly:

```python
            TextSlot()("x", ascii="y")
            GradientSlot()("blue", "magenta")
            RulerSlot()(RulerParts(), ascii=RulerParts())
```

Add to `TestChains`:

```python
    def test_a_space_backtracks_over_every_enclosing_scope(self):
        theme = themed({"a > b > c d": "red"})()
        assert chain(theme, "a", "b", "c", "x", "b", "c", "d").color == RED
        assert chain(theme, "a", "x", "b", "c", "d").color == Color.NONE

    def test_named_and_wildcard_rules_rank_together(self):
        later_wildcard = themed({"a": "red", "*[k=v]": "green"})()
        assert chain(later_wildcard, ("a", {"k": "v"})).color == GREEN
        later_name = themed({"*[k=v]": "green", "a": "red"})()
        assert chain(later_name, ("a", {"k": "v"})).color == RED

    def test_the_implicit_color_rule_ranks_below_written_ones(self):
        colors = {**PALETTE, "note": Color.FORE_CYAN}
        assert chain(themed({"note": "red"}, colors=colors)(), "note").color == RED
        wildcard = themed({"*": "red"}, colors=colors)()
        assert chain(wildcard, "note").color == Color.FORE_CYAN

    def test_a_space_after_an_angle_means_anywhere_inside_again(self):
        theme = themed({"a > b c": "red"})()
        assert chain(theme, "a", "b", "x", "c").color == RED
        assert chain(theme, "a", "x", "b", "c").color == Color.NONE
```

Add a module-level kind beside `Digits` and `Depth`:

```python
class Trail(yuio.theme.StackingSlot[str], yuio.theme.InheritingSlot[str]):
    @property
    def unset(self) -> str:
        return ""

    def stack(self, lower: str, higher: str, /) -> str:
        return f"{lower}+{higher}"

    def inherit(self, outer: str, own: str, /) -> str:
        return f"{outer}/{own}"

    def __call__(self, value: str, /) -> yuio.theme.SlotValue:
        return self._declare(value, value)


TRAIL = Trail()
```

Add two tests to `TestSlotsOnChains`:

```python
    def test_a_kind_that_stacks_and_inherits_does_both(self):
        rules = {"a": TRAIL("1"), "a[x=1]": TRAIL("2"), "b": TRAIL("3"), "a b": TRAIL("4")}
        theme, a = themed(rules)(), ("a", {"x": "1"})
        assert chain(theme, a).slot(TRAIL, True) == "1+2"
        assert chain(theme, a, "b").slot(TRAIL, True) == "1+2/3+4"
        assert chain(theme, a, "c").slot(TRAIL, True) == "1+2"
        assert chain(theme, "b").slot(TRAIL, True) == "3"

    def test_threads_reading_one_tree_at_once_agree(self):
        rules = {
            "msg[tag=error]": ["red", M("▲ ", ascii="! ")],
            "msg > marker": "bold",
            "task": ["dim", DEPTH(1)],
            "task task": DEPTH(2),
        }
        error = ("msg", {"tag": "error"})
        chains = [
            (error,),
            (error, "marker"),
            (("msg", {"tag": "info"}), "marker"),
            ("task", "task", "task"),
            ("task", error),
        ]
        expected = [
            (RED, "▲ ", -1),
            (RED | BOLD, "", -1),
            (BOLD, "", -1),
            (DIM, "", 122),
            (DIM | RED, "▲ ", 1),
        ]
        for _ in range(20):
            theme = themed(rules)()
            theme._compiled()
            term = yuio.term.Term(io.StringIO(), is_unicode=True)
            barrier = threading.Barrier(8)
            seen, errors = [], []

            def read(shift, theme=theme, term=term, barrier=barrier, seen=seen, errors=errors):
                ctx = yuio.string.ReprContext(term=term, theme=theme)
                barrier.wait()
                try:
                    for step in range(len(chains) * 4):
                        i = (step + shift) % len(chains)
                        with contextlib.ExitStack() as stack:
                            for scope in chains[i]:
                                name, attrs = (scope, {}) if isinstance(scope, str) else scope
                                stack.enter_context(ctx.scope(name, **attrs))
                            got = (ctx.get(COLOR), ctx.get(M), ctx.get(DEPTH))
                            seen.append((i, ctx._node, got))
                except BaseException as error:
                    errors.append(error)

            threads = [threading.Thread(target=read, args=(n,)) for n in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            assert errors == []
            assert len(seen) == 8 * len(chains) * 4
            for i, node, got in seen:
                assert node is chain(theme, *chains[i])
                assert got == expected[i], chains[i]
```

The expected values were worked out by hand and match the engine: in `task task task`, `DEPTH` is 1, then 2 laid under 1 (12), then 2 under 12 (122); `msg[tag=info] > marker` gets only `bold`.

Run: `uv run pytest test/test_theme.py -x -q -m "" -k "TestGrammar or TestChains or TestSlotsOnChains or TestSlotTyping"`
Run: `uv run --isolated --no-default-groups --group test --python 3.15t pytest test/test_theme.py -x -q -k "TestChains or TestSlotsOnChains"`
Expected: PASS on both. The second run is the free-threaded build, where the threads test matters most.

- [ ] **Step 2: Write the failing tests for slot identity**

Add `import dataclasses` to `test/test_theme.py`. Add to `TestSlots`:

```python
    def test_a_slot_is_itself_after_a_copy_or_a_pickle(self):
        for slot in [yuio.theme.MARKER, COLOR, yuio.theme.BAR_TRANSITION, DIGITS]:
            assert copy.copy(slot) is slot
            assert copy.deepcopy(slot) is slot
            assert pickle.loads(pickle.dumps(slot)) is slot

    def test_a_slot_that_is_not_a_module_global_cannot_be_pickled(self):
        with pytest.raises(TypeError, match="module global"):
            pickle.dumps(TextSlot())

    def test_a_dataclass_kind_must_compare_by_identity(self):
        class Tagged(yuio.theme.Slot[str]):
            @property
            def unset(self) -> str:
                return ""

            def __call__(self, value: str, /) -> yuio.theme.SlotValue:
                return self._declare(value, value)

        @dataclasses.dataclass(frozen=True)
        class ByValue(Tagged):
            tag: str = ""

        @dataclasses.dataclass(frozen=True, eq=False)
        class ByIdentity(Tagged):
            tag: str = ""

        with pytest.raises(TypeError, match="eq=False"):
            ByValue("x")("1")
        first, second = ByIdentity("x"), ByIdentity("x")
        theme = themed({"q": [first("1"), second("2")]})()
        assert chain(theme, "q").slot(first, True) == "1"
        assert chain(theme, "q").slot(second, True) == "2"
```

Add to `TestCopyAndForTerm`:

```python
    @pytest.mark.parametrize("duplicate", DUPLICATES, ids=["deepcopy", "pickle"])
    def test_a_duplicate_keeps_slot_rules_added_with_add_rule(self, duplicate):
        theme = yuio.theme.Theme()
        theme.add_rule("q", [yuio.theme.MARKER("> "), yuio.theme.SPINNER("⣤⠶")])
        ctx = yuio.string.ReprContext.make_dummy(theme=duplicate(theme))
        with ctx.scope("q"):
            assert ctx.get(yuio.theme.MARKER) == "> "
            assert ctx.get(yuio.theme.SPINNER) == ("⣤", "⠶")
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest test/test_theme.py -q -k "is_itself or not_a_module_global or compare_by_identity or keeps_slot_rules"`
Expected: 5 FAIL: `copy.copy(slot) is slot` is false; `DID NOT RAISE` twice; the duplicate reads `''` where it expects `'> '`, for both `deepcopy` and `pickle`.

- [ ] **Step 4: Give `Slot` identity across copies and pickles**

In `yuio/theme.py`, on `Slot`:

- `__copy__(self) -> _t.Self` and `__deepcopy__(self, memo: dict[int, object], /) -> _t.Self` return `self`.
- `__reduce__(self) -> tuple[object, ...]` returns `(_slot_at, (module_name, global_name))` for the first module global that is this slot. It looks in the module of the slot's class first, then in the other loaded modules, with `__main__` and `__mp_main__` last, iterating over snapshots of `sys.modules` and of each module's namespace. It skips entries of `sys.modules` that are not modules: an entry may be `None`, which blocks an import, and `vars(None)` raises. With none found it raises `TypeError(f"cannot pickle {self!r}: it is not a module global")`.
- `_declare` first raises `TypeError` when `type(self).__eq__ is not object.__eq__` or `type(self).__hash__ is not object.__hash__`, with a message that names the kind and says slots are told apart by identity, so a dataclass kind needs `eq=False`.

Add `_slot_at(module: str, name: str, /) -> Slot[_t.Any]`, which imports `module` and returns its attribute `name`, and `import sys`. The check sits in `_declare`, not in `__new__`: pyright strict reports `reportInconsistentConstructor` for any kind whose `__init__` differs from a `__new__(*args, **kwargs)`, `FramesSlot` and third-party kinds included.

Give `_declare`'s docstring a `:raises:` entry for the `TypeError`. Extend the paragraph of the `Slot` docstring that says how to make a kind: slots are told apart by identity, so a kind must not define `__eq__` or `__hash__` (write a dataclass kind with `eq=False`), and `_declare` raises `TypeError` for one that does; a copy of a slot is the slot itself, and a pickle refers to the module global that holds it.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest test/test_theme.py test/test_string.py -x -q`
Expected: PASS.

- [ ] **Step 6: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 7: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Keep a slot's identity across copies and pickles"
```

### Task 4.4: Scopes and rule tables check what they get, and the drawing context reads paths

**Files:**
- Modify: `yuio/theme.py` (`_SELECTOR_TEST` line 807 and a new `_ATTR_NAME`; `_parse_selector` line 876; `_Rule.__hash__` lines 1594-1595; `_Node.child` lines 1822-1827; `_StyleContext.scope` lines 1976-2014; `_ThemeMeta.__new__` lines 2327-2337; `Theme.rules` docstring line 2506)
- Modify: `yuio/widget.py` (`RenderContext`, new `get_color` after the `theme` property at line 597; module docstring line 46)
- Test: `test/test_string.py` (`TestScopes` line 7195), `test/test_theme.py` (`TestRulesTable` line 1309), `test/test_widget.py` (`TestRenderContextScopes` line 612)

**Interfaces:**
- Consumes: `ReprContext.get_color` (`yuio/string.py:2339-2358`) as the model for the dispatch.
- Produces: `RenderContext.get_color(spec: str | Color, /) -> Color`: a string that `self._node._compiled.names_scopes(spec)` accepts goes to the engine; any other string goes to `self.theme.get_color(spec)`. `with ctx.scope(name, **attrs)` raises `ValueError` on entering when `name` is not a `name` or an attribute name is not an `attr-name`, and checks nothing when the node already exists. A `rules` table that is not a mapping, or a selector that is not a string, raises `ThemeError` naming the class (or `add_rule`) and the selector. `_Rule` is unhashable.

- [ ] **Step 1: Write the failing tests**

In `test/test_string.py::TestScopes`, make `test_a_scope_name_must_be_a_name` enter the block (`with pytest.raises(ValueError): with make_ctx({}).scope(name): pass`), since names are now checked when the node is created, and add:

```python
    @pytest.mark.parametrize("attr", ["Tag", "a-b", "_x", "1a"])
    def test_an_attribute_name_must_be_an_attribute_name(self, attr):
        ctx = make_ctx({})
        with ctx.scope("msg"):
            outer = ctx._node
            with pytest.raises(ValueError, match="attribute name"):
                with ctx.scope("note", **{attr: "x"}):
                    pass
            assert ctx._node is outer

    def test_reopening_a_scope_runs_no_pattern(self, monkeypatch):
        ctx = make_ctx({})
        with ctx.scope("msg", tag="info"):
            pass
        patterns = []
        regex = yuio.theme._regex
        monkeypatch.setattr(yuio.theme, "_regex", lambda p: patterns.append(p) or regex(p))
        with ctx.scope("msg", tag="info"):
            pass
        assert patterns == []
```

In `test/test_theme.py::TestRulesTable`:

```python
    @pytest.mark.parametrize("table", [["note"], "note", None])
    def test_a_table_that_is_not_a_mapping_fails_where_the_class_is_written(self, table):
        with pytest.raises(ThemeError, match=r"Broken\.rules: expected a mapping"):

            class Broken(yuio.theme.Theme):
                rules = table

    def test_a_selector_that_is_not_text_fails_where_it_is_written(self):
        with pytest.raises(ThemeError, match=r"Broken\.rules\[5\]"):

            class Broken(yuio.theme.Theme):
                rules = {5: "bold"}

        with pytest.raises(ThemeError, match=r"add_rule\(5\)"):
            yuio.theme.Theme().add_rule(5, "bold")  # type: ignore

    def test_a_rule_cannot_be_hashed(self):
        assert yuio.theme._Rule.__hash__ is None
```

In `test/test_widget.py::TestRenderContextScopes`:

```python
    def test_a_color_path_goes_to_the_theme_lookup(self, term):
        red, green = yuio.color.Color.FORE_RED, yuio.color.Color.FORE_GREEN
        blue, dim = yuio.color.Color.FORE_BLUE, yuio.color.Color.STYLE_DIM
        colors = {"msg/text:info": red, "note": green, "task": blue, "task/log": dim}
        theme = type("Themed", (yuio.theme.Theme,), {"colors": colors})()
        rc = yuio.widget.RenderContext(term, theme)
        assert rc.get_color("msg/text:info") == red
        assert rc.get_color("note") == green
        assert rc.get_color("task") == blue
        assert rc.get_color("task/log") == blue | dim
        assert rc.get_color("note msg/text:info") == green | red
        assert rc.get_color("#ff8800") == yuio.color.Color.fore_from_hex("#ff8800")
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_string.py test/test_theme.py test/test_widget.py -q -k "attribute_name or runs_no_pattern or not_a_mapping or not_text or cannot_be_hashed or old_path_still"`
Expected: 11 FAIL: `DID NOT RAISE ValueError` for the four attribute names; `patterns == ['[a-z][a-z0-9_-]*']`; `AttributeError: 'list' object has no attribute 'items'` (and `'str'`, `'NoneType'`); `AttributeError: 'int' object has no attribute 'strip'`; `_Rule.__hash__` is a function; `ValueError: invalid names 'msg/text:info'` from `RenderContext.get_color`. The `-k` also selects `test_string.py::TestScopes::test_a_color_path_goes_to_the_theme_lookup`, which passes.

- [ ] **Step 3: Check scope names when a node is created**

Add `_ATTR_NAME = r"[a-z][a-z0-9_]*"` and build `_SELECTOR_TEST` from it. In `_Node.child`, when the key is not in `children`, raise `ValueError` before building the node: `invalid scope name {name!r}: it is not a name` when `_is_name(name)` fails, and `invalid attribute name {attr!r} of scope {name!r}: it is not an attribute name` when `_regex(_ATTR_NAME).fullmatch(attr)` fails. Remove the `_is_name` check from `_StyleContext.scope` (line 2002); the `bool` check stays there. In the `scope` docstring, say the `ValueError` is raised on entering the block and covers attribute names. A failed open leaves the context where it was, because `_Scope.__enter__` assigns `context._node` only after `child` returns.

- [ ] **Step 4: Name the class and selector for a malformed table, and make `_Rule` unhashable**

In `_ThemeMeta.__new__`, after `rules = ns.pop("rules", {})`, raise `ThemeError(f"{qualname}.rules: expected a mapping of selectors to rule values, not {type(rules).__name__}")` when `rules` is not an `_t.Mapping`. In `_parse_selector`, raise `ThemeError(f"invalid selector {text!r}: it is not a string")` when `text` is not a `str`; the class and `add_rule` wrappers then name where it was written. Extend the `Theme.rules` docstring: a table that is not a mapping also raises `ThemeError`. Delete `_Rule.__hash__`: a class that defines `__eq__` and no `__hash__` gets `__hash__ = None`. Writing `__hash__ = None` instead fails pyright strict with `reportAssignmentType`.

- [ ] **Step 5: Give `RenderContext` the bridge's `get_color`**

Add `RenderContext.get_color(self, spec: str | _Color, /) -> _Color` with the docstring and body of `ReprContext.get_color`, calling `self._theme.get_color(spec)` for a string `names_scopes` rejects. In the module docstring, change `:exclude-members: cache_key` to `:exclude-members: get_color, cache_key`, as `yuio/string.py` does, so Sphinx does not document it twice.

- [ ] **Step 6: Run the tests**

Run: `uv run pytest test/test_string.py test/test_theme.py test/test_widget.py -x -q`
Expected: PASS.

- [ ] **Step 7: Run the unit gate**

Run: `poe lint`, `poe type`, `poe test`, `poe doc`.
Run: `uv run --isolated --no-default-groups --group test --python 3.10 pytest test/test_theme.py test/test_string.py test/test_widget.py test/test_desc.py test/test_cli.py -x -q`, and the same with `--python 3.15t`.
Run: `git diff --stat <unit base> -- test/regression_data`, where `<unit base>` is the commit before Task 4.1.
Expected: all green; the diff prints nothing. Where `vhs` is missing, say so in the task report.

Run the benchmark as `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md` describes: three pinned runs per interpreter, alternating, `taskset -c 4 uv run --no-sync python scripts/bench_theme --repeat 15` and `taskset -c 4 uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme --repeat 15`, with the machine idle. Expected: the median of each workload is inside or below its baseline band; no rendering code opens scopes yet, so this part should not move them. Report the import lines without gating on them.

- [ ] **Step 8: Commit**

```bash
git add yuio/theme.py yuio/widget.py test/test_string.py test/test_theme.py test/test_widget.py
git commit -m "Reject bad scope names and rule tables early, and read old paths in widgets"
```
