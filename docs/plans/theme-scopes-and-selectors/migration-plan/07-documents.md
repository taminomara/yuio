# Theme Scopes and Selectors, Unit 7, Documents: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the document formatter and the regions the Markdown and reStructuredText parsers build onto scopes and slots.

**Architecture:** `yuio.doc.Formatter` opens `doc` and one scope per block, and reads glyphs from `MARKER`, `BREAK` and `SEPARATOR`; its private colour stack goes. `HighlightedRegion` names scopes and may name a role, and `DecorationRegion` names a slot.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` and `docs/plans/theme-scopes-and-selectors/feature-specification.md`, with the decision logs under `artifacts/`, the vocabulary in `artifacts/scope-model.md` and the record in `test/theme_record.json`. This is one of eight unit plans; [`00-overview.md`](00-overview.md) says how they fit together and where they depart from the feature plan.

**Planning notes:** [`notes/07-documents.md`](notes/07-documents.md) records the interfaces between this unit and the others, its record items, the entries it deletes, the decisions made while planning and the probes behind them.

## Global Constraints

The section "Global Constraints" of [`00-overview.md`](00-overview.md) binds every task of this plan. Read it before the first task, and hand it to every implementer and reviewer. Its "Record bookkeeping" table gives the value the two counts in `test/test_theme.py` must have after each task.

## Review Focus

Inputs and conditions in this unit's area that the spec implies and that are most likely to bite, each with the test that pins it.

1. A notice nested inside a notice of another kind, such as a warning inside an RST definition list, keeps its own
   title colour and lays its body over the outer one. Pinned by `TestDefaultLook::test_scoped_entries_look_as_recorded`
   through `extra:admonition-title-ignores-outer-kind`, `extra:admonition-body-inside-another-kind` and
   `extra:admonition-title-inside-definition`.
2. A role name outside the attribute value grammar, such as RST's `:a+b:`, still opens its scope and is drawn as
   `code`. Pinned by `TestInlineScopes::test_inline_regions_open_their_scopes[role-name-no-selector-tests]`.
3. A rule for `role code` restyles every unknown role and no known one. Pinned by
   `TestInlineScopes::test_a_rule_for_code_in_a_role_restyles_unknown_roles_only`.

---

## Unit 7: Documents

Unit 7 moves the document formatter in `yuio/doc.py`, and the regions that `yuio/md.py` and `yuio/rst.py` build for
it, onto scopes. It starts after units 5 and 6. `_format_Code` already calls
`highlighter.highlight(code, self.ctx, syntax=…)` inside a tint for `self._text_color()`, and `ReprContext.str` already
lays the open scope's colour under what it returns. Everything else in the formatter still works the old way: it pushes
path colours on its private stack `_colors`, reads glyphs by decoration key, and stores colour paths in
`HighlightedRegion.color`. When the unit ends, `Formatter.format` opens `doc` and one scope per block. Glyphs come from
`MARKER`, `BREAK` and `SEPARATOR`, roles open `role[name=…]`, and the `role/…` and `msg/text:admonition/…` entries and
the document decoration keys are gone.

The 789 document golden files under `test/regression_data/test_doc`, `test_md` and `test_rst` hold AST dumps and plain
text, not colours. Only `test_doc/test_raw_colorized_string.txt` shows a `Color`, inside a `Raw` node's dump. Today
three things check document colours: the record, the inline `Color` lists in `test/test_string.py::TestMd` and
`TestRst`, and the screen in `test/test_io.py::TestMessage::test_md`. None of them checks a role's colour, so Task 7.3
first pins roles under `DefaultTheme`. The AST dumps record `HighlightedRegion.color`, so 142 of them change when roles
stop being paths. Task 7.3 regenerates those, with a check that every difference is the new region repr.

Notices and lists nest. A rule written for one block's parts uses `>` wherever a descendant selector would also reach
the parts of a block nested inside it.

### Task 7.1: Record what documents show where today's code ignores their surroundings

**Files:**
- Modify: `scripts/capture_theme_record` (`COLORS` row for `role/unknown`, line 123; `EXTRAS`, lines 175-191)
- Modify: `test/theme_record.json` (the chain of `colors:role/unknown`, lines 5940-5949; fourteen added entries)
- Test: `test/test_theme.py` (`TestThemeRecord.test_every_theme_entry_is_recorded_once`, lines 668-681;
  `TestThemeRecord.test_spot_checks`, lines 709-737)

**Interfaces:**
- Consumes: the follow-ups' `scripts/capture_theme_record`. Run with no argument, it adds the entries of new `EXTRAS` rows and
  changes nothing else. Its `--check` mode compares whole entries, and recomputes an extra while every key of its
  recorded `reads` still exists.
- Produces: fourteen `extra:` entries that Tasks 7.2 and 7.3 add to `_SCOPED`. `colors:role/unknown` re-mapped to the
  chain `doc role code`, which Task 7.3's unknown roles open.

- [ ] **Step 1: Write the failing tests**

In `test_every_theme_entry_is_recorded_once`, add the fourteen ids of Step 4's table to the expected set of
extras, and raise the count by fourteen: `assert len(ids) == 285 + 77 + 18` (the record holds four extras when this
unit starts, unit 6's `extra:ruler-is-muted` among them). In `test_spot_checks`, add:

```python
        assert by_id["colors:role/unknown"]["chain"] == [
            ["doc", {}],
            ["role", {}],
            ["code", {}],
        ]
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_theme.py -q -k TestThemeRecord`
Expected: two failures. `test_every_theme_entry_is_recorded_once` fails because the set of extras lacks the
fourteen new ids. `test_spot_checks` fails because the chain of `colors:role/unknown` is `doc role`.

- [ ] **Step 3: Re-map the unknown role**

This is the one existing record entry whose chain changes. Today `role/unknown` colours a role that no handler knows.
From Task 7.3 such a role opens `role[name=…]` and then the span `code` inside it, so the entry's chain becomes
`doc role code`. Change the `COLORS` row at line 123 to `(r"role/unknown", "doc role code"),`. In
`test/theme_record.json`, add `["code", {}]` after `["role", {}]` in that entry's chain, in the file's layout, and
leave its baseline alone. `--check` compares whole entries, so the row and the entry must agree.

- [ ] **Step 4: Add the rows to `EXTRAS`**

Each row is the id, the chain, and the old path or paths whose colour today's code shows there. Several paths are
merged left to right, as today's formatter merges a role's colour over the text around it.

| Id | Chain | Old path |
| --- | --- | --- |
| `extra:heading-marker-ignores-heading` | `doc heading[level=2] marker` | `msg/decoration:heading/2` |
| `extra:list-marker-ignores-admonition-body` | `doc admonition[kind=warning] body list item marker` | `msg/decoration:list` |
| `extra:admonition-body-marker-ignores-body` | `doc admonition[kind=danger] body marker` | `msg/decoration:admonition/body/danger` |
| `extra:admonition-title-marker-ignores-title` | `doc admonition[kind=warning] title marker` | `msg/decoration:admonition/title/warning` |
| `extra:admonition-title-ignores-admonition-body` | `doc admonition[kind=note] body admonition[kind=warning] title` | `msg/text:admonition/title/warning` |
| `extra:break-ignores-admonition-body` | `doc admonition[kind=tip] body break` | `msg/decoration:thematic_break` |
| `extra:wide-footnote-marker-is-a-marker` | `doc footnote marker` | `role/footnote` |
| `extra:admonition-title-ignores-outer-kind` | `doc admonition[kind=warning] body admonition[kind=danger] title` | `msg/text:admonition/title/danger` |
| `extra:admonition-body-inside-another-kind` | `doc admonition[kind=danger] body admonition[kind=note] body` | `msg/text:admonition/body/danger msg/text:admonition/body/note` |
| `extra:admonition-title-inside-definition` | `doc admonition[kind=definition] body admonition[kind=warning] title` | `msg/text:admonition/title/warning` |
| `extra:list-marker-in-a-heading-is-a-marker` | `heading[level=1] doc list item marker` | `msg/text:heading/1 msg/decoration:list` |
| `extra:menuselection-sep-takes-role-color` | `doc role[name=menuselection] sep` | `role/menuselection/separator` |
| `extra:role-in-heading-keeps-heading-bold` | `doc heading[level=2] role[name=literal]` | `msg/text:heading/2 role/literal` |
| `extra:role-in-admonition-title-keeps-bold` | `doc admonition[kind=warning] title role[name=flag]` | `msg/text:admonition/title/warning role/flag` |

Every path here still exists. Tasks 7.2 and 7.3 delete them, so this task runs first. `--check` keeps recomputing
each row until one of the keys in its recorded `reads` is deleted.

The four rows after the footnote pin nesting, and each fails under a descendant selector. A notice's title ignores the
notice around it today, and its body is laid over the outer body. The last row is a document drawn inside an
`io.heading` (unit 10): its list marker stays a marker, laid over the heading's colour.

- [ ] **Step 5: Write the fourteen entries into the record**

Run: `uv run --no-sync python scripts/capture_theme_record`, then `git diff test/theme_record.json | grep '^-[^-]'`
Expected: the script adds the fourteen entries. The second command prints only the one line of the `colors:role/unknown`
chain that Step 3 changed (`    ]` becoming `    ],`).

- [ ] **Step 6: Run the tests and the check**

Run: `uv run pytest test/test_theme.py -x -q -k TestThemeRecord`, then
`uv run --no-sync python scripts/capture_theme_record --check`
Expected: PASS; the check reports no difference.

- [ ] **Step 7: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 8: Commit**

```bash
git add scripts/capture_theme_record test/theme_record.json test/test_theme.py
git commit -m "Record what documents show around their glyphs and roles, and map unknown roles to code"
```

### Task 7.2: Blocks open scopes and read their glyphs from slots

**Files:**
- Modify: `yuio/doc.py` (`Formatter` docstring 186-196; `__init__` 197-210; `format` 219-240; `_with_color` 242-251 and
  `_text_color` 253-257, both deleted; `_with_indent` 259-291; `_format_Raw` 301; `_format_Text` 310;
  `_format_ThematicBreak` 334; `_format_Heading` 339; `_format_Paragraph` 359; `_format_ListItem` 363;
  `_format_Quote` 383; `_format_Admonition` 393; `_format_Footnote` 427; `_format_Code` 451; `_format_List` 472)
- Modify: `yuio/cli.py` (`_CliFormatter._format_Heading`, lines 3362 and 3376)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`; `DefaultTheme.colors` lines 3351, 3365, 3367-3398;
  `msg_decorations_ascii` lines 3180-3185; `msg_decorations_unicode` lines 3259-3264)
- Modify: `test/conftest.py` (`TestTheme.rules`), `test/test_string.py` (lines 6014 and 6130)
- Modify: `CHANGELOG.md`, `yuio/ext/ai/_data/guidance/references/theming.md` (lines 95-96 and 157-158)
- Test: `test/test_doc.py` (helper `_runs`, theme `_Blocks`, class `TestFormatterScopes`), `test/test_theme.py`
  (`_SCOPED`)

**Interfaces:**
- Consumes: Task 7.1's extras; the follow-ups' `_SCOPED`, `_drawn`, `_slot_rules` and `_merge_rules`; unit 5's
  `highlight(code, ctx, /, *, syntax)` and the tint it put around that call in `_format_Code`.
- Produces: `Formatter.format(node)` renders inside `doc`. `Formatter._with_indent(color: str | None, s, /, *,
  continue_with_spaces=True)` reads `color` with `self.ctx.get_color`: a leaf name such as `"marker"`, or, while the
  bridge exists, the colour path the command-line formatter passes; `None` colours nothing. `_with_color` and
  `_text_color` are gone. `DefaultTheme.rules` gains `marker`, `heading`, `heading[level=1]` and `heading > marker`, which
  units 8 and 10 reuse.

Sites, each with the chain it opens and what it reads:

| Site | Opens | Reads |
| --- | --- | --- |
| `format` | `doc`, around the whole node | — |
| `_format_Raw`, `_format_Text` | — | `COLOR`, in place of `_text_color()` |
| `_format_ThematicBreak` | `break` | `BREAK`, drawn in `COLOR` |
| `_format_Heading` | `heading[level=N]`; `paragraph` when headings are off | `MARKER`, drawn in the leaf `marker` |
| `_format_Paragraph` | `paragraph` | — |
| `_format_List` / `_format_ListItem` | `list` / `item` | `MARKER` at `item` (the bullet, or the width a number pads to), leaf `marker` |
| `_format_Quote` | `quote` | `MARKER`, leaf `marker` |
| `_format_Admonition` | `admonition[kind=T]`, then `title` and `body` in turn | `MARKER` and leaf `marker` in each; `COLOR` at `title` for the title's text |
| `_format_Footnote` | `footnote` | leaf `marker` for a narrow marker (as the indent) and a wide one (on its own line) |
| `_format_Code` | `codeblock`, which replaces unit 5's tint | `MARKER`, leaf `marker`; the highlighter opens `hl[syntax=…]` inside |

- [ ] **Step 1: Write the failing tests**

Add to `test/test_doc.py`, with `import yuio.theme` and `from yuio.color import Color`:

```python
def _runs(lines):
    # (text, color) for each run of text, line by line; adjacent runs of one color merge.
    runs = []
    for line in lines:
        color, first = Color.NONE, len(runs)
        for part in line:
            if isinstance(part, Color):
                color = part
            elif isinstance(part, str) and part:
                if len(runs) > first and runs[-1][1] == color:
                    runs[-1] = (runs[-1][0] + part, color)
                else:
                    runs.append((part, color))
    return runs


class _Blocks(yuio.theme.Theme):
    colors = {
        "red": Color.FORE_RED,
        "green": Color.FORE_GREEN,
        "blue": Color.FORE_BLUE,
        "yellow": Color.FORE_YELLOW,
        "magenta": Color.FORE_MAGENTA,
        "cyan": Color.FORE_CYAN,
        "bold": Color.STYLE_BOLD,
    }
    rules = {
        "doc > paragraph": "red",
        "heading": "green",
        "heading[level=2]": yuio.theme.MARKER("## "),
        "heading > marker": "blue",
        "list > item": yuio.theme.MARKER("- "),
        "item > marker": "yellow",
        "item > paragraph": "magenta",
        "quote": ["bold", yuio.theme.MARKER("| ")],
        "quote > marker": "cyan",
        "break": ["cyan", yuio.theme.BREAK("~~~")],
        "codeblock": yuio.theme.MARKER(": "),
        "codeblock > marker": "yellow",
        "admonition[kind=tip] > title": "magenta",
        "admonition[kind=tip] > body": yuio.theme.MARKER("! "),
        "body > marker": "red",
        "footnote > marker": "green",
    }


def _format(node, **kwargs):
    ctx = yuio.string.ReprContext.make_dummy(theme=_Blocks())
    return yuio.doc.Formatter(ctx, **kwargs).format(node)


_BLOCKS = (
    "## Title\n\ntext\n\n- item\n\n> quoted\n\n---\n\n"
    "```text\ncode\n```\n\n```{tip}\nhint\n```\n"
)


class TestFormatterScopes:
    @pytest.mark.parametrize(
        "run",
        [
            ("## ", Color.FORE_BLUE),
            ("Title", Color.FORE_GREEN),
            ("text", Color.FORE_RED),
            ("- ", Color.FORE_YELLOW),
            ("item", Color.FORE_MAGENTA),
            ("| ", Color.FORE_CYAN | Color.STYLE_BOLD),
            ("quoted", Color.STYLE_BOLD),
            ("~~~", Color.FORE_CYAN),
            (": ", Color.FORE_YELLOW),
            ("Tip", Color.FORE_MAGENTA),
            ("! ", Color.FORE_RED),
        ],
    )
    def test_blocks_open_their_scopes(self, run):
        assert run in _runs(_format(yuio.md.parse(_BLOCKS)))

    def test_headings_off_render_as_paragraphs(self):
        lines = _format(yuio.md.parse("## Title"), allow_headings=False)
        assert _runs(lines) == [("Title", Color.FORE_RED)]

    def test_a_heading_with_no_marker_rule_has_no_marker(self):
        lines = _format(yuio.doc.Heading(items=["Deep"], level=7))
        assert _runs(lines) == [("Deep", Color.FORE_GREEN)]

    def test_both_footnote_markers_take_the_marker_color(self):
        text = yuio.doc.Paragraph(items=["a"])
        node = yuio.doc.FootnoteContainer(
            items=[
                yuio.doc.Footnote(marker="1", items=[text]),
                yuio.doc.Footnote(marker="[long]", items=[text]),
            ]
        )
        runs = _runs(_format(node))
        assert ("1   ", Color.FORE_GREEN) in runs
        assert ("[long]", Color.FORE_GREEN) in runs

    def test_a_document_renders_inside_the_open_scope(self):
        class _Outer(yuio.theme.Theme):
            colors = {"red": Color.FORE_RED}
            rules = {"outer doc paragraph": "red"}

        ctx = yuio.string.ReprContext.make_dummy(theme=_Outer())
        with ctx.scope("outer"):
            node = ctx._node
            lines = yuio.doc.Formatter(ctx).format(yuio.doc.Paragraph(items=["text"]))
            assert ctx._node is node
        assert _runs(lines) == [("text", Color.FORE_RED)]
```

In `test/test_theme.py`, append 29 items to `_SCOPED` and raise the count that `test_scoped_entries_look_as_recorded`
asserts by the 61 entries they select:

- prefixes `colors:msg/text:admonition/` and `unicode+ascii:admonition/`;
- whole ids `colors:msg/decoration`, `colors:msg/decoration:heading`, `colors:msg/decoration:thematic_break`,
  `colors:msg/text:heading`, `colors:msg/text:heading/1`, `unicode+ascii:code`, `unicode+ascii:heading/1` to
  `unicode+ascii:heading/6` (six items, since `heading/section` is unit 8's), `unicode+ascii:list`,
  `unicode+ascii:quote` and `unicode+ascii:thematic_break`;
- `extra:admonition-title-ignores-quote` and the first eleven extras of Task 7.1's table, through
  `extra:list-marker-in-a-heading-is-a-marker`.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_doc.py test/test_theme.py -q -k "TestFormatterScopes or TestDefaultLook"`
Expected: every `TestFormatterScopes` test fails on its assertion. For example, `test_blocks_open_their_scopes[run0]`
finds no `"## "` run, because `_Blocks` has no decoration tables. `test_scoped_entries_look_as_recorded` fails on all
seven terminal kinds at `colors:msg/decoration`, the first of this task's entries in the record's order, which reads
`<Color>`.

- [ ] **Step 3: Check the record against today's tables**

Run: `uv run --no-sync python scripts/capture_theme_record --check`
Expected: no difference. This must pass before Step 7 deletes entries.

- [ ] **Step 4: Move the formatter onto scopes**

Change the sites in the table above. `format` opens `doc` with `self.ctx.scope("doc")`, and every block method opens its
scope with `self.ctx.scope(...)`. `_colors`, `_with_color` and `_text_color` go. Their readers use `self.ctx.get(COLOR)`.
A glyph is read with `self.ctx.get(yuio.theme.MARKER)` (or `BREAK`) in the block's scope, and is coloured by passing
`"marker"` to `_with_indent`. `_with_indent` reads its colour with `self.ctx.get_color(color)`. That call sends a name
to the engine and a path to today's lookup, so the command-line formatter's `"msg/decoration:heading/section"` keeps
its old colour. `None` gives `Color.NONE`, as today. The admonition title's inline text takes `self.ctx.get(COLOR)` in
`title`; nothing is passed from outside. `_format_inline` and its region methods keep `default_color` in this task.
Paths still in `HighlightedRegion.color` resolve by today's lookup and are merged as before, and Task 7.3 changes them.
Add one sentence to the `Formatter` docstring naming the scopes it opens and saying a block's glyph is the
`yuio.theme.MARKER` slot of its scope, drawn in the colour of `marker` inside it.

- [ ] **Step 5: Hand the command-line formatter's colours over as tints**

`_CliFormatter._format_Heading` is unit 8's code, and it called the deleted `_with_color` twice. Under the tint rule, it
now hands over the colour it resolves the old way. Change `cli.py:3362` to
`with self.ctx.scopes(self.ctx.get_color("msg/text:paragraph")):`. Change `cli.py:3376` to
`self.ctx.scopes(self.ctx.get_color("msg/text:heading/section")),`. Its `_with_indent` calls stay as they are.

- [ ] **Step 6: Add the rules**

`DefaultTheme.rules` gains one section for the shared marker and heading rules and one for documents. Each colour
comes from today's entry: the selector is the record's chain, with `>` where the parts of a nested block must not
match, and the value is the entry's text. Every rule except the one cancelling bold is that kind of one-to-one rewrite:

```python
"marker": "secondary_color",
"heading": "heading_color",
"heading[level=1]": ["accent_color", MARKER("⣿ ", ascii="# ")],
"heading > marker": "heading_color accent_color",
"break": ["secondary_color", BREAK("╌╌╌╌╌╌╌╌", ascii="--------")],
"list > item": MARKER("•   ", ascii="*   "),
"quote": MARKER(">   "),
"codeblock": MARKER("    "),
"admonition title": "heading_color blue",
"admonition > title > marker": yuio.color.Color(bold=False),
"admonition body": ["blue", MARKER("    ")],
# then one rule per `msg/text:admonition/{part}/{kind}` entry:
# "admonition[kind={kind}] > {part}": "<that entry's text>", 30 rules
```

Hazards:

- Notices nest. Written `admonition[kind=K] title`, a kind rule would also match the title and body of every notice
  inside a K notice. An inner `note` would take the outer colour, and between two kinds with rules the later one in the
  table would win, so every notice inside a definition list would draw in `primary_color`. `>` keeps each kind rule on
  its own notice's parts. The general `admonition title` and `admonition body` can stay descendant, because every
  `title` and `body` sits directly in its own notice anyway.
- `heading > marker` keeps the heading glyph's colour off the markers of a document drawn inside a heading, such as
  `io.heading(Md("- x"))` once unit 10 opens `heading`. `admonition > title > marker` and `list > item` say the same
  for clarity; titles hold no blocks, and items sit directly in their list.
- A marker now inherits its block's colour; today it is looked up alone. Blocks set only a foreground, which the
  marker's own foreground replaces, so only the bold of a heading or a title can reach a marker. `heading > marker` sets
  bold itself; `admonition > title > marker` switches it off (nothing draws there by default, but a theme that sets a
  title `MARKER` gets today's colour). Task 7.1's extras pin each case, nesting included.
- `heading` is general because io headings and help sections share it, and `heading[level=1]` because io headings do.
  Help sections open `heading` with no level, so `heading[level=1]` never reaches them. Unit 5's `traceback heading`
  sets bold and a foreground, so the general rule changes nothing there.
- `heading[level=2]` to `[level=6]` and the title need no `MARKER` rule: today's value is `""`, the unset value.

`TestTheme.rules` is `_merge_rules(_slot_rules(yuio.theme.DefaultTheme.rules), {...})`, and these colour rules go into
its second table (slot values arrive through `_slot_rules`):

```python
"doc marker": "magenta",
"doc heading": "bold",
"doc heading > marker": yuio.color.Color(bold=False),
"doc break": "magenta",
```

They stay under `doc`. A bare `marker` would reach widget and message markers before units 9 and 10 move them, and their
foreground could not be cancelled later. A bare `heading` is left to unit 10, which adds the message-level heading
rules itself.

- [ ] **Step 7: Delete the entries nothing reads**

From `DefaultTheme.colors`, delete `msg/decoration:thematic_break` (line 3351), `msg/text:thematic_break` (line 3365,
marked removed in the record) and the 32 `msg/text:admonition/…` entries (lines 3367-3398). From both decoration
tables, delete `thematic_break`, `list`, `quote`, `code`, `admonition/title` and `admonition/body`. `TestTheme` spreads
those tables, so it loses the keys too. Keep `msg/decoration`, `msg/decoration:heading`, `msg/text:heading`,
`msg/text:heading/1` and the decorations `heading/1` to `heading/6`. io headings, the help screen, the widget aliases
and the ruler still read them (see the notes).

Run: `git grep -nE "msg/text:admonition|msg/decoration:thematic_break|msg/text:thematic_break" -- yuio examples docs test ':(exclude)docs/plans' ':(exclude)docs/research' ':(exclude)test/theme_record.json'`
Expected: only `yuio/theme.py:334`, in the path list of the module docstring that unit 11 replaces, and the record
spot check at `test/test_theme.py:711-712`.

Run: `git grep -nE "get_msg_decoration\(\"(thematic_break|list|quote|code|admonition/)" -- yuio`
Expected: nothing.

- [ ] **Step 8: Update the two inline heading expectations**

In `TestMd` (`test/test_string.py:6014`) and `TestRst` (`:6130`), the heading marker's `Color.FORE_MAGENTA` becomes
`Color(fore=Color.FORE_MAGENTA.fore, bold=False)`. Under `TestTheme`, the marker inherits the heading's bold, and the
only way to undo that is `bold=False`. It draws exactly like today, and `test_io.py::TestMessage::test_md`, which
compares the screen, does not change. The overview lists this change as accepted.

- [ ] **Step 9: Changelog and guidance**

Add to `## [Unreleased]`:

```markdown
- 💥 Documents draw through theme scopes. `yuio.doc.Formatter` opens `doc` and
  one scope per block: `heading[level=…]`, `paragraph`, `list` and `item`,
  `quote`, `admonition[kind=…]` with `title` and `body`, `codeblock`, `break`
  and `footnote`. A block's glyph is the `yuio.theme.MARKER` slot of its scope,
  drawn in the color of `marker` inside it; a thematic break is
  `yuio.theme.BREAK`. The `msg/text:admonition/…` and `msg/decoration:thematic_break`
  colors and the `list`, `quote`, `code`, `thematic_break` and `admonition/…`
  decorations are gone; set them with rules. The colors `msg/decoration`,
  `msg/decoration:heading`, `msg/text:heading` and `msg/text:heading/1` and the
  decorations `heading/1` to `heading/6` stay for now, but style only messages
  and command-line help: documents read rules on `marker`, `heading`,
  `heading[level=…]` and `heading > marker`.
```

Add a row to the "Migrating to 3.0" table: `removed` | the decorations `list`, `quote`, `code`, `thematic_break`,
`admonition/title`, `admonition/body` and the colors `msg/text:admonition/…` | rules that set `yuio.theme.MARKER` on
`list > item`, `quote`, `codeblock` or `admonition body`, `yuio.theme.BREAK` on `break`, and colors on
`admonition[kind=…] > title` and `> body`. In `theming.md`, drop `` `list`, `quote`, `code` `` from the two lists of
decoration keys at lines 95-96 and 157-158.

- [ ] **Step 10: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green, including `test_doc`, `test_md`, `test_rst`, `TestMd`, `TestRst`, `TestMessage::test_md` and the
command-line help tests; `git status --short test/regression_data` prints nothing.

- [ ] **Step 11: Commit**

```bash
git add yuio/doc.py yuio/cli.py yuio/theme.py test/conftest.py test/test_doc.py test/test_theme.py test/test_string.py CHANGELOG.md yuio/ext/ai/_data/guidance/references/theming.md
git commit -m "Draw document blocks through scopes and read their glyphs from slots"
```

### Task 7.3: Inline regions name scopes, and roles open `role[name=…]`

**Files:**
- Modify: `yuio/doc.py` (`_format_inline` 524-542 and its region methods 544-584; `_format_Text` and
  `_format_Admonition`, which call it; `HighlightedRegion` 667-683; `DecorationRegion` 685-700; `_process_role`
  1203-1214, `_process_simple_role` 1272, `_process_ref_role` 1292, `_process_cli_cfg_role` 1305,
  `_process_cli_cmd_role` 1323, `_process_gui_label_role` 1334, `_process_menuselection_role` 1354,
  `_process_samp_role` 1385)
- Modify: `yuio/rst.py` (`_InlineParser.run`, line 1204)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`; `DefaultTheme.colors` lines 3542-3593; the `menuselection_separator`
  decorations, lines 3194 and 3287)
- Modify: 142 files under `test/regression_data/test_doc` (81), `test_md` (30) and `test_rst` (31), the AST dumps
  that record a role's region
- Modify: `CHANGELOG.md`
- Test: `test/test_doc.py` (`test_the_default_theme_colors_each_role`, theme `_Roles`, class
  `TestInlineScopes`), `test/test_theme.py` (`_SCOPED`)

**Interfaces:**
- Consumes: Task 7.2's formatter; Task 7.1's chain `doc role code` for `colors:role/unknown`; `yuio.theme._is_name`;
  `ReprContext.get_color`'s routing of paths.
- Produces: `HighlightedRegion(*args: str | TextRegion, color: str, role: str | None = None)` with the fields `color`
  (scope names separated by spaces, or `""`) and `role`. Its repr is
  `HighlightedRegion(content=[…], color='…')`, with `, role='…'` added when `role` is set.
  `DecorationRegion(slot: yuio.theme.Slot[str])` has the field `slot`, and its repr is
  `DecorationRegion(content=[], slot=yuio.theme.SEPARATOR)` for a public slot of `yuio.theme`, or the slot's own repr
  otherwise. `Formatter._format_inline(items, /)` takes no colour. A known role opens `role[name=R]`; a role no handler
  knows opens `role[name=R]` and then the span `code` inside it.

Sites:

| Site | Opens | Reads |
| --- | --- | --- |
| `_format_inline` | — | `COLOR` for each run of plain text |
| `_format_inline_HighlightedRegion` | `role[name=R]` when `role` is set, then the `color` names | a `DecorationRegion` child: its slot on the scope the role opened, drawn in the colour of the `color` leaf |
| `_format_inline_LinkRegion` | `link` | `COLOR` for the ` [url]` suffix |
| `_format_inline_DecorationRegion` (outside a highlighted region) | — | its slot and `COLOR` on the open scope |
| `_process_role`, unknown name | region with `color="code"`, `role=` the name as written (`py:class` keeps its `:`) | — |
| simple, ref, `cli:` roles | `color=""`, `role=name` | — |
| `guilabel`, `menuselection` | label `color=""`; accelerator `color="accelerator"`; separator `HighlightedRegion(DecorationRegion(SEPARATOR), color="sep", role=name)`; each split part copies `color` and `role` | — |
| `file`, `samp` | text `color=""`; `{variable}` `color="variable"` | — |
| `rst.py:1204` | `color="", role="footnote"` | — |
| `md.py:783`, `936`, `962`; `rst.py:1189`, `1191`, `1383`, `1490` | unchanged: names already, or through `_process_role` | — |

- [ ] **Step 1: Pin today's role colours under the default theme**

This test checks today's look, so it passes before the change and must still pass after it. Without it, nothing
outside the record checks a role's colour on rendered output. The literals are what today's formatter draws.

```python
_ROLES_RST = (
    ":flag:`--x` :foo:`y` :menuselection:`A --> B` :literal:`l`\n\n"
    ":flag:`--d`\n   Defined.\n"
)


@pytest.mark.parametrize(
    "run",
    [
        ("--x", Color.FORE_CYAN),
        ("y", Color.STYLE_BOLD),
        ("A → B", Color.FORE_CYAN),
        ("l", Color.STYLE_ITALIC),
        ("--d", Color.FORE_CYAN | Color.STYLE_BOLD),
    ],
)
def test_the_default_theme_colors_each_role(run):
    ctx = yuio.string.ReprContext.make_dummy(
        theme=yuio.theme.DefaultTheme(), color_support=yuio.term.ColorSupport.ANSI_TRUE
    )
    assert run in _runs(yuio.doc.Formatter(ctx).format(yuio.rst.parse(_ROLES_RST)))
```

Run: `uv run pytest test/test_doc.py -q -k test_the_default_theme_colors_each_role`
Expected: PASS, five cases. The last one is a role in a definition-list term, which is bold today.

- [ ] **Step 2: Write the failing tests**

```python
class _Roles(yuio.theme.Theme):
    colors = {
        "red": Color.FORE_RED,
        "green": Color.FORE_GREEN,
        "blue": Color.FORE_BLUE,
        "yellow": Color.FORE_YELLOW,
        "magenta": Color.FORE_MAGENTA,
        "cyan": Color.FORE_CYAN,
        "underline": Color.STYLE_UNDERLINE,
        "code": Color.STYLE_BOLD,
    }
    rules = {
        "role[name=flag]": "red",
        "role[name=foo]": "yellow",
        "role[name=guilabel] > accelerator": "underline",
        "role[name=samp] > variable": "green",
        "role[name=menuselection]": yuio.theme.SEPARATOR(" > ", ascii=" / "),
        "role[name=menuselection] > sep": "yellow",
        "link": "magenta",
        "paragraph em": "cyan",
    }


def _render_rst(theme, rst, **kwargs):
    ctx = yuio.string.ReprContext.make_dummy(theme=theme, **kwargs)
    return yuio.doc.Formatter(ctx).format(yuio.rst.parse(rst))


class TestInlineScopes:
    @pytest.mark.parametrize(
        ("rst", "run"),
        [
            pytest.param(":flag:`--x`", ("--x", Color.FORE_RED), id="known-role"),
            pytest.param(":bar:`y`", ("y", Color.STYLE_BOLD), id="unknown-role-is-code"),
            pytest.param(
                ":foo:`y`",
                ("y", Color.FORE_YELLOW | Color.STYLE_BOLD),
                id="unknown-role-with-a-rule",
            ),
            pytest.param(":a+b:`y`", ("y", Color.STYLE_BOLD), id="role-name-no-selector-tests"),
            pytest.param(":guilabel:`&File`", ("F", Color.STYLE_UNDERLINE), id="accelerator"),
            pytest.param(":samp:`a{b}`", ("{b}", Color.FORE_GREEN), id="variable"),
            pytest.param(":menuselection:`A --> B`", (" > ", Color.FORE_YELLOW), id="separator"),
            pytest.param(
                "`link <https://x.y>`_", ("link [https://x.y]", Color.FORE_MAGENTA), id="link"
            ),
            pytest.param("*e*", ("e", Color.FORE_CYAN), id="emphasis"),
        ],
    )
    def test_inline_regions_open_their_scopes(self, rst, run):
        assert run in _runs(_render_rst(_Roles(), rst))

    def test_an_unknown_role_is_code_over_its_surroundings(self):
        class _Around(yuio.theme.Theme):
            colors = {"blue": Color.FORE_BLUE, "code": Color.STYLE_BOLD}
            rules = {"paragraph": "blue"}

        runs = _runs(_render_rst(_Around(), ":bar:`y`"))
        assert ("y", Color.FORE_BLUE | Color.STYLE_BOLD) in runs

    def test_a_rule_for_code_in_a_role_restyles_unknown_roles_only(self):
        class _Unknown(yuio.theme.Theme):
            colors = {"red": Color.FORE_RED, "green": Color.FORE_GREEN}
            rules = {"role code": "green", "role[name=flag]": "red"}

        runs = _runs(_render_rst(_Unknown(), ":bar:`y` :flag:`--x`"))
        assert ("y", Color.FORE_GREEN) in runs
        assert ("--x", Color.FORE_RED) in runs

    def test_the_menu_separator_has_an_ascii_form(self):
        lines = _render_rst(_Roles(), ":menuselection:`A --> B`", is_unicode=False)
        assert str(lines[0]) == "A / B"

    def test_a_region_naming_a_color_path_colors_its_text(self):
        class _Path(yuio.theme.Theme):
            colors = {"my/path": Color.FORE_RED, "underline": Color.STYLE_UNDERLINE}
            rules = {"role[name=flag]": "underline"}

        ctx = yuio.string.ReprContext.make_dummy(theme=_Path())
        region = yuio.doc.HighlightedRegion("x", color="my/path", role="flag")
        lines = yuio.doc.Formatter(ctx).format(yuio.doc.Paragraph(items=[region]))
        assert _runs(lines) == [("x", Color.FORE_RED | Color.STYLE_UNDERLINE)]

    def test_region_reprs(self):
        assert (
            repr(yuio.doc.HighlightedRegion("x", color="em"))
            == "HighlightedRegion(content=['x'], color='em')"
        )
        assert (
            repr(yuio.doc.HighlightedRegion("x", color="", role="cli:flag"))
            == "HighlightedRegion(content=['x'], color='', role='cli:flag')"
        )
        assert yuio.doc._process_role("x", "py:class") == yuio.doc.NoWrapRegion(
            yuio.doc.HighlightedRegion("x", color="code", role="py:class")
        )
        assert (
            repr(yuio.doc.DecorationRegion(yuio.theme.SEPARATOR))
            == "DecorationRegion(content=[], slot=yuio.theme.SEPARATOR)"
        )
```

Append to `_SCOPED` and raise the asserted count by the 55 entries these select:

```python
    "colors:role/",
    "unicode+ascii:menuselection_separator",
    "extra:menuselection-sep-takes-role-color",
    "extra:role-in-heading-keeps-heading-bold",
    "extra:role-in-admonition-title-keeps-bold",
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest test/test_doc.py test/test_theme.py -q -k "TestInlineScopes or TestDefaultLook"`
Expected: every new test fails.
- Each `test_inline_regions_open_their_scopes` case fails on its assertion. For example, in `[known-role]` the path
  `role/flag` resolves to `<Color>` under `_Roles`, so there is no red `--x`.
- `test_region_reprs` and `test_a_region_naming_a_color_path_colors_its_text` fail with `TypeError`, because
  `HighlightedRegion` takes no `role=`.
- The other three fail on their assertions.
- `test_scoped_entries_look_as_recorded` fails on all seven terminal kinds at `colors:role/abbr`, the first of this
  task's entries in the record's order. `colors:role/unknown`, read at `doc role code`, already passes through the
  implicit rule for `code`.

- [ ] **Step 4: Change the region types**

Give `HighlightedRegion` the signature and repr above, with the docstrings: `color` holds the names of scopes, separated
by spaces, that the contents render in; `role` names a document role, and the contents render inside `role[name=…]`
outside those scopes. `DecorationRegion(slot)` replaces `decoration_path`. Its repr finds the slot by identity among
the names in `yuio.theme.__all__`, because a slot's own repr carries a memory address and would make the AST dumps
differ from run to run.

- [ ] **Step 5: Build names and roles in the parsers**

Change each site in the table. Drop the `name.replace(":", "/")` in the two `cli:` handlers and in `_process_role`.

- [ ] **Step 6: Open the inline scopes**

`_format_inline(items, /)` draws plain text in `self.ctx.get(COLOR)`. `_format_inline_HighlightedRegion` works in this
order:

1. Open `role[name=…]` when `role` is set, and `contextlib.nullcontext()` otherwise.
2. Take `spec = node.color` when every word is a name (`yuio.theme._is_name`). Otherwise `node.color` is an old path:
   take `spec = self.ctx.get_color(node.color)`, a `Color` from today's lookup that opens as a tint. This is the
   bridge, and unit 11 removes it.
3. A `DecorationRegion` child reads its slot right away, on the role (or the surrounding scope). It is drawn in
   `self.ctx.get_color(spec)`, or in `self.ctx.get(COLOR)` when `spec` is empty.
4. Every other child is formatted under `self.ctx.scopes(spec)`.

The decoration is read this way to match the record, which reads `SEPARATOR` on `role[name=menuselection]` and colours
it with the leaf `sep`. `_format_inline_LinkRegion` opens `link`, and the URL suffix sits inside it.

- [ ] **Step 7: Add the role rules**

There is one rule per known role's entry, each the record's chain with the entry's text. The menu separator adds a
slot:

```python
"role[name=flag]": "flag",
"role[name=literal]": "em",
"role[name=cli:cmd]": "flag",
"role[name=guilabel] > accelerator": "underline",
"role[name=menuselection]": ["note", SEPARATOR(" → ", ascii="->")],
# ... one rule per `role/…` entry: `role/cli/{k}` is `role[name=cli:{k}]`, and
# `role/{name}/{part}` is `role[name={name}] > {part}`
```

- There is no rule for `role`. A rule for `role` would match every role, and colours stack attribute by attribute, so
  a general bold rule would reach roles that have a rule of their own. An unknown role draws as `code` instead, and the
  record's `doc role code` is met by the implicit rule for the colour `code`. Under `DefaultTheme` that is exactly
  today's `role/unknown` (`code`), laid over the text around it.
- `role/unknown` and the commented-out `role/menuselection/separator` get no rule. `sep` inherits the role's colour, as
  the path fell back to `role/menuselection`.
- The four part rules use `>`, because a role's parts sit directly in it.
- Under `TestTheme`, `code` is magenta, so an unknown role now draws magenta where today it draws uncoloured. No test
  draws an unknown role (see the notes).

- [ ] **Step 8: Delete the entries nothing reads**

Run `scripts/capture_theme_record --check` first. Then delete the 51 `role/…` entries and the commented-out line
(theme.py 3542-3593), and `menuselection_separator` from both decoration tables.

Run: `git grep -nE "role/|menuselection_separator" -- yuio examples docs test ':(exclude)docs/plans' ':(exclude)docs/research' ':(exclude)test/theme_record.json' ':(exclude)test/regression_data'`
Expected: nothing.

- [ ] **Step 9: Bring the AST dumps up to date and prove nothing else moved**

These files record the parser's tree, whose region fields change by design; the overview accepts regenerating
them. The check below proves that every difference is the region-repr rewrite and that no rendered-text section
moved.

1. Copy `test/regression_data/test_doc`, `test_md` and `test_rst` to a scratch directory, here `OLD`.
2. Run `uv run pytest test/test_doc.py test/test_md.py test/test_rst.py -q --force-regen`, then the same without
   `--force-regen`; the second run passes.
3. Save the script below in the scratch directory and run it from the repository root as
   `uv run --no-sync python <scratch>/check_region_dumps.py OLD`. It is a one-off check: do not commit it.

Expected: `142 changed, 0 unexpected`. `git status --short test/regression_data` lists exactly 142 modified files (81 in
`test_doc`, 30 in `test_md`, 31 in `test_rst`) and no added or deleted ones.

```python
import pathlib, re, sys


def new_args(color):
    if m := re.fullmatch(r"role/unknown/(.+)", color):
        return f"color='code', role='{m[1].replace('/', ':')}'"
    if m := re.fullmatch(r"role/cli/(\w+)", color):
        return f"color='', role='cli:{m[1]}'"
    if color == "role/menuselection/separator":
        return "color='sep', role='menuselection'"
    if m := re.fullmatch(r"role/(\w+)/(accelerator|variable)", color):
        return f"color='{m[2]}', role='{m[1]}'"
    if m := re.fullmatch(r"role/(\w+)", color):
        return f"color='', role='{m[1]}'"
    return f"color='{color}'"


old_root, new_root = pathlib.Path(sys.argv[1]), pathlib.Path("test/regression_data")
changed = unexpected = 0
for old in sorted(old_root.glob("*/*.txt")):
    before = old.read_text(encoding="utf-8")
    want = before.replace("decoration_path='menuselection_separator'", "slot=yuio.theme.SEPARATOR")
    want = re.sub(r", color='([^']*)'\)", lambda m: f", {new_args(m[1])})", want)
    got = (new_root / old.relative_to(old_root)).read_text(encoding="utf-8")
    changed += got != before
    if got != want:
        unexpected += 1
        print("unexpected:", old.relative_to(old_root))
print(f"{changed} changed, {unexpected} unexpected")
```

- [ ] **Step 10: Changelog**

Extend Task 7.2's entry:

```markdown
  Inline roles open `role[name=…]`, with the parts `accelerator`, `variable`
  and `sep`, and links open `link`. A role Yuio doesn't know draws as `code`
  inside `role[name=…]`, so a rule for `role code` restyles every such role.
  `yuio.theme.SEPARATOR` on `role[name=menuselection]` is the menu separator.
  The `role/…` colors and the `menuselection_separator` decoration are gone.
  `yuio.doc.HighlightedRegion` takes scope names in `color=` and a new `role=`,
  and `yuio.doc.DecorationRegion` takes a slot.
```

Add three rows to the "Migrating to 3.0" table:

- `changed` | `yuio.doc.HighlightedRegion(text, color="role/flag")` |
  `yuio.doc.HighlightedRegion(text, color="", role="flag")`; `color` holds scope names.
- `changed` | `yuio.doc.DecorationRegion("menuselection_separator")` and `.decoration_path` |
  `yuio.doc.DecorationRegion(yuio.theme.SEPARATOR)` and `.slot`.
- `removed` | the colors `role/…`, `role/unknown` and the decoration `menuselection_separator` | rules on
  `role[name=…]`, a rule on `role code` for roles Yuio doesn't know, and `yuio.theme.SEPARATOR` on
  `role[name=menuselection]`.

- [ ] **Step 11: Run the unit gate**

Run: `poe lint`, `poe type`, `poe test`
Expected: green.

Run: `uv run --isolated --no-default-groups --group test --python 3.10 pytest test/test_doc.py test/test_md.py test/test_rst.py test/test_string.py test/test_io.py test/test_cli.py test/test_theme.py -x -q`,
then the same with `--python 3.15t`
Expected: PASS on both.

Run: `poe doc`
Expected: the build succeeds. If `vhs` is missing, say so in the task report and do not count the step as passed.

Run: `git diff --stat <unit base> -- test/regression_data`, then Step 9's check against a copy of those directories taken
from `main`
Expected: exactly the 142 files Step 9 rewrote, none outside `test_doc`, `test_md` and `test_rst`, and the check prints
`142 changed, 0 unexpected`. This is unit 7's form of the golden-file gate.

Run the benchmark as `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md` describes: three runs on
each interpreter, alternating, pinned to the fastest core, with
`taskset -c 4 uv run --no-sync python scripts/bench_theme --repeat 15` and
`taskset -c 4 uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme --repeat 15`.
Expected: no workload's median lies above its band. Watch `markdown` (3.40–3.60 ms on 3.15, 5.84–6.00 ms on 3.10) and
`help_screen` (60.82–63.82 ms, 99.55–101.43 ms). A workload above its band blocks the unit (open question 1).

- [ ] **Step 12: Commit**

```bash
git add yuio/doc.py yuio/rst.py yuio/theme.py test/test_doc.py test/test_theme.py test/regression_data CHANGELOG.md
git commit -m "Open role and inline scopes in documents and drop the role color paths"
```
