# Planning Notes: Unit 5, Highlighters

These notes record what the tasks of [`../05-highlighters.md`](../05-highlighters.md) rest on: the interfaces between units, the record items, the entries deleted, the decisions made while planning and the probes that back them. They were written against the tree at commit `2461a1d` and against the other unit plans. A probe result is evidence for a choice, not a gate; each task's own steps are the gates.

**Interfaces produced:**

- `yuio.hl.SyntaxHighlighter.highlight(self, code: str, ctx: yuio.string.ReprContext, /, *, syntax: str) ->
  yuio.string.ColorizedString` opens `hl[syntax=…]` and calls `_highlight_code(self, code, ctx, /, *, syntax)`, the
  abstract hook. `highlight` is not final: `_PyHighlighter` overrides it for doctests.
- `ReSyntaxHighlighter`: `ValueError` at definition for a token or `base_color` step that is not a name; a token reads
  the leaf `"<base names> <token names>"`; text with no token reads the base, or the colour of `hl`.
- Traceback, inside `hl[syntax=tb]`: `traceback` > `heading`, `message`; `traceback frame[origin=usr|lib]` > `path`,
  `lineno`, `func`, `error`, `hl[syntax=py]`. Indentation and text outside a traceback stay `Color.NONE`.
- Tints for later units to remove: `ReprContext.hl` and `_print_plain` open `self.scopes(self._base_color)` (unit 6);
  `doc.Formatter._format_Code` opens `self.ctx.scopes(self._text_color())` (unit 7).
- `DefaultTheme.rules`: these 26 selectors, exactly as written, with their values.
  - Highlighted code (Task 5.2): `hl` (`primary_color`), `kwd` (`bold`), `str` (`yellow`), `str esc`
    (`accent_color`), `punct` (`secondary_color`), `comment` (`green`), `lit` (`blue`), `type` (`cyan`), `key`
    (`bold`), `anchor` (`accent_color`), `prog` (`bold underline`), `meta` (`accent_color`), `added` (`green`),
    `removed` (`red`), `error` (`bold error_color`), `doctest_marker` (`accent_color`), `doctest_marker continue`
    (`secondary_color`), `hl[syntax=sh-usage] metavar` (`bold`), `hl[syntax=sh-usage] value` (`normal`).
  - Tracebacks (Task 5.3): `traceback heading` (`bold error_color`), `traceback message` (`bold error_color`),
    `frame[origin=lib]` (`dim`), `frame > func` (`accent_color`), `frame > lineno` (`accent_color`), `frame > path`
    (`accent_color` and `Color(underline=False)`), `frame > error` (`error_color` and `Color(bold=False)`).
  - Token rules carry no `hl` part: the rule is `punct`, never `hl punct`; `error`, never `hl error`. Quote them that
    way. Unit 6 relies on `punct` and `type` for repr punctuation and class names; unit 9 on `punct` for
    `widget grid option aside punct` (`colors:menu/decoration/comment`).
  - Consequence for the overview: a token rule applies to a scope of the same name anywhere, inside `hl` or not. An
    inline tag such as `<c error>`, `<c comment>` or `<c str>` opens that scope once unit 6 lands, and then draws in the
    token's colour (`bold error_color`, `green`, `yellow`), where today such a tag names no colour and adds none. No
    tag in the repository uses these names.
- `test/test_theme.py`: `_LAID_UNDER`, `_overlay_repr(lower, higher)`, `_expected_drawn(by_id, entry, kind,
  is_unicode)`; `TestClassBlocks.test_importing_the_module_builds_no_block`.

**Interfaces consumed:**

- From the follow-ups: `_SCOPED`, `_is_scoped`, `_drawn`; `_expected(entry, kind, is_unicode)` with that signature; a per-kind count
  in `test_scoped_entries_look_as_recorded` that a unit raises; `--check` exits non-zero on a mismatch. the follow-ups adds no rule
  to `DefaultTheme`, so unit 5 creates its `rules` table.
- From unit 4: `make_dummy(theme=)` builds the context on `theme.for_term(...)`, a copy that keeps `add_rule` and
  `set_color` additions; a context keeps the tree it was built with, so tests add rules first. The attribute names
  `syntax` and `origin` pass the follow-ups' check when a scope opens.

**Record:**

- `_SCOPED` items: `"colors:hl/"` (19 entries) and `"colors:msg/text:code"` (1) in Task 5.2; `"colors:tb/"` (13) in
  Task 5.3. 33 in all; none is marked removed.
- No extras. The scopes named like colours, `hl flag` and `frame path`, already have entries (`colors:hl/flag`,
  `colors:tb/frame/{usr,lib}/file/path`). The two places that ignore their surroundings are not reads of a chain:
  traceback indentation is `Color.NONE` written literally (`test_indentation_keeps_no_color`), and doctest output takes
  the colour outside `hl` (`test_doctest_output_takes_the_color_outside_hl`).

**Path entries deleted:**

- `DefaultTheme` (24): `hl/kwd`, `hl/str/esc`, `hl/comment`, `hl/lit`, `hl/key`, `hl/anchor`, `hl/meta`, `hl/added`,
  `hl/removed`, `hl/doctest_marker`, `hl/doctest_marker/continue`, `tb/heading`, `tb/message`,
  `tb/frame/usr/file/{module,line,path}`, `tb/frame/usr/{code,highlight}`, `tb/frame/lib`,
  `tb/frame/lib/file/{module,line,path}`, `tb/frame/lib/{code,highlight}`. `TestTheme`: none.
- Kept (9), with their readers after this unit (established by `grep -rn 'hl/\|tb/\|msg/text:code'` over `yuio`,
  `examples`, `docs/source`, `test`):

| Entry | Still read by |
| --- | --- |
| `msg/text:code` | `string.py:2298`; `cli.py` colour tags and `color=` arguments (529-3085); `cli.py:353, 379, 1087, 3354, 3744`; `parse.py:6082-6083, 6215, 6218, 6238, 6250, 6253` |
| `hl/flag` | `cli.py` colour tags and `color=` arguments; `cli.py:379, 1015, 1136, 1411, 1619, 1827, 3358, 3746`; `app.py:1716` |
| `hl/punct` | `desc.py:76`; `app.py:1719`; `cli.py:1043, 1439, 1622, 3356, 3745`; `parse.py:6083, 6215, 6218`; `string.py:2419` |
| `hl/str` | `cli.py:1624, 1629` |
| `hl/prog` | `cli.py:3355` |
| `hl/type` | `string.py:2419` (`_push_color("type")`) |
| `hl/error` | `parse.py:6231, 6243, 6251, 6254` |
| `hl/metavar:sh-usage` | `desc.py:262`; `cli.py:3357` |
| `hl/value:sh-usage` | `desc.py:83, 289` |

  Unit 6 can drop `hl/type` and `hl/value:sh-usage`; the rest also wait for unit 8 (`cli.py` code, `app.py`,
  `parse.py`).

**Decisions made:**

1. **Departs from the overview's comparison.** The record's baselines for `colors:hl/{token}` are the path's own colour
   (`get_color("hl/kwd")`), but today's code draws every token over `msg/text:code/{syntax}`, and the chain `hl kwd`
   inherits `hl`'s colour. Four entries cannot match as recorded: `colors:hl/kwd`, `colors:hl/key`, `colors:hl/prog`
   and `colors:hl/metavar:sh-usage` finish as `fore=9 | bold…`, recorded as `bold…`. `_LAID_UNDER` lays
   `colors:msg/text:code`'s baseline under every `colors:hl/` baseline, which is exactly today's drawing. Rejected:
   leaving the four out of `_SCOPED`, which moves the failure to unit 11; extras, which leave the originals failing.
2. Token rules carry no `hl` part (`kwd`, not `hl kwd`), as the scope model writes them, so a theme's own `kwd` rule
   overrides them and unit 9's `option aside punct` takes `punct`. Rejected `hl kwd`: a user's `kwd` would lose to it on
   conditions.
3. **Departs from "a token's colour is `ctx.get_color`".** `_HighlightContext` binds
   `yuio.theme._StyleContext.get_color` to the context once per call and reads the no-token colour once. The bridge's
   dispatch in `ReprContext.get_color` costs 513 ns a read on 3.10 against 143 ns for today's cached pair: about +1.8
   ms of 45 ms, above the 3.10 band (45.02-46.62). The bound base read costs 235 ns, and token names never need the
   dispatch. Third-party highlighters still call `ctx.get_color`; unit 11 can switch back once the bridge goes.
4. **Departs from "`highlight` opens `hl` and calls the hook" for doctests.** `_PyHighlighter` overrides `highlight`
   so that expected-output lines take the colour outside `hl`, as today's `default_color` without `msg/text:code`;
   otherwise `DefaultTheme` output lines would gain `FORE_NORMAL`. Prompts are read inside `hl`, as the record's chain
   `hl doctest_marker` says; under `DefaultTheme` and `TestTheme` they draw as today.
5. `test/test_hl.py` draws with an empty `yuio.theme.Theme()`. With `TestTheme` and the fixture as rules, 11 inline
   tests fail because the label `b` takes `TestTheme`'s colour `b` (bold). The empty theme also keeps `flag` and `path`
   away from the goldens. Rejected: renaming labels, since the overview prescribes a theme change.
6. The traceback moves in Task 5.3. Task 5.2 leaves it reading `tb/` paths with `D = ctx.get(COLOR)` and the source
   line tinted, so both tasks stay green and reviewable.
7. Traceback indentation and outside text stay `Color.NONE` written literally; no extra, since no chain is read.
8. **Departs from the feature plan's unit 5 row**, which says every `hl/*`, `tb/*` and `msg/text:code/*` entry is gone
   from both themes. This unit deletes the 24 entries only highlighters read. The 9 others each have a live reader
   outside `hl.py` (the table under "Path entries deleted") and go with their last reader in unit 6 or unit 8. The
   overview's "Where this plan departs" should carry one bullet for it.
9. The new tests in `test/test_hl.py` build their own `yuio.theme.Theme()` instead of taking the `theme` fixture,
   because the module's autouse `setup_hl_colors` writes the fixture's rules into that fixture. Rejected: choosing
   label colours the fixture does not use, which breaks again whenever the fixture gains a rule.

**Open questions:**

1. Decision 1 changes how the follow-ups' default-look test reads `colors:hl/` entries. Recommended: accept `_LAID_UNDER` and keep
   it for unit 11. Other units may need rows of their own wherever a baseline is a path's own colour drawn over
   another path.
2. `TestClassBlocks.test_importing_the_module_parses_nothing` fails once `DefaultTheme` has rules. Task 5.2 relaxes it to
   "builds no block". If the follow-ups already changes it, drop that step.
3. Token rules reach scopes of the same name elsewhere (see the consequence under "Interfaces produced"). Recommended
   checks: unit 6, the changelog line that a tag such as `<c error>` now draws in the token's colour; unit 7, a
   `heading` rule reaches
   `traceback heading` (`colors:tb/heading` is already moved, so the default-look test catches a change); unit 9,
   `widget input error` takes `error`'s bold red and must add the underline, and `extra:help-bar-hint-is-muted` must
   switch off the bold that `hl[syntax=sh-usage] metavar` now gives.
4. Prose that still names `hl/` and `tb/` after this unit: `yuio/theme.py` (347-414, 2456, 2481), `theming.md` (17, 55)
   and the changelog entry for `hl/value:sh-usage` (327-330). Recommended: unit 11, and unit 6 for the `hl/value` entry.
5. Under `TestTheme`, which has no highlighter rules, `sh` and `sh-usage` flag tokens now draw in its `flag` (cyan) and
   traceback paths in its `path` (magenta), where they drew in no colour. No golden file and no assertion records them.
   Recommended: accept.

**Verified by running:**

- A prototype of the unit in a scratch copy of the tree. Highlighting 14 inputs (all of `yuio/hl.py`, doctests, repr,
  two tracebacks, sh, sh-usage, diff, json, yaml, toml, text, an unknown and an empty syntax) under four default colours
  with `DefaultTheme`: identical to today once flags that are off are dropped. With `TestTheme`: different only at
  traceback paths (magenta) and sh flags (cyan).
- On the prototype: `test/test_hl.py` with the fixture as rules passed all 344 tests and left the 261 goldens
  identical with an empty theme, and failed 11 with `TestTheme` (label `b`).
- Correction after review r1. The first draft said the plan's tests passed on the prototype. That run put them in a
  module of their own with its own `theme` fixture, where `test/test_hl.py`'s autouse `setup_hl_colors` did not apply.
  Placed in a copy of the converted `test/test_hl.py`, three of them failed, as the review found:
  `test_a_rule_for_an_alias_matches_nothing` (the fixture's `hl[syntax=py] kwd` is red),
  `test_frames_and_leaves_open_by_origin` (`File ` took the fixture's white, `f` its magenta, the lib leaves its
  three-condition black) and `test_a_source_line_is_python_inside_its_frame` (the heading, the message and both
  `return` tokens took the fixture's red). Every new test now builds its own `Theme()`. Re-run the same way:
  - final prototype (Tasks 5.1 to 5.4): all 20 new `test_hl.py` tests pass with the autouse fixture applying, and so
    do `test_overlay_repr_lays_fields_over`, `test_default_colors_hold_no_highlighter_paths` and the rewritten
    `test_config_highlighter_colors`; `test`, `examples` and `yuio` pass in full (6580);
  - the tree as Task 5.2 leaves it (transitional traceback, `tb/` fixture lines still paths, hl rules only): `test`,
    `examples` and `yuio` pass in full (6578), the 261 goldens are unchanged, and of the new tests only
    `test_frames_and_leaves_open_by_origin` and `test_a_source_line_is_python_inside_its_frame` fail, as Task 5.3
    Step 2 expects;
  - today's tree: the 8 rejection tests of Task 5.1 fail with `DID NOT RAISE ValueError` and the empty-token test
    passes; the Task 5.2 and 5.3 tests fail with `TypeError` (`_Probe` cannot be instantiated; `highlight()` takes 2
    positional arguments).
- Before the deletions, `test`, `examples` and `yuio` passed except `test_importing_the_module_parses_nothing`.
- The same 14 inputs with the 24 entries deleted: still identical under `DefaultTheme`.
- The 33 record entries, 7 kinds by 2: 56 mismatches (the four entries of decision 1) without `_LAID_UNDER`, none with
  it and `_drawn`. The `_SCOPED` items select 19, 1 and 13 entries.
- Per read, pinned, best of 7: today's cached pair 143 ns on 3.10 and 81 ns on 3.15; `ReprContext.get_color` 513 and
  228; the base read bound with `functools.partial` 235 and 129; `_Node.path(...).color` 165 and 76.
- The `highlight` workload: 4680 token reads, 896 base-only reads and 2217 reads with no names, from 14 distinct
  pairs. Interleaved pinned runs with the bound base read stayed within about 1 ms of today on 3.10 and 3.15; through
  `ReprContext.get_color` it was about 4% slower on 3.10. The machine was busy, so the unit's own run decides.
- The path-table cap: the most distinct leaf reads a built-in highlighter makes on one `hl` node is 17 (`py`), then 14
  (`sh`, `yaml`) and 12 (`toml`); `traceback` reads 2 leaves and `frame` 4. Built-ins cannot reach the 256 of `_cache_node`; a
  custom highlighter past it reads correctly, walking `child()` once per name.
- Ranking: no theme or test in the repository sets `hl` or `hl:{syntax}`, the only keys today's two-walk lookup applies
  twice after a state's base. Every other pair keeps its order, because a deeper step is a deeper node and a
  syntax-qualified rule has two more conditions than its context-free twin.
- Greps: every caller of `.highlight(` (7 in `yuio/` outside `hl.py`, 3 inside it, 2 docstring examples, 1 guidance
  line, 53 in `test/test_hl.py`); every reader of the kept entries (the table above); no `DefaultTheme` value aliases a
  deleted entry. Task 5.4 Step 5's grep on the final prototype hits only `yuio/theme.py` (374-414, 2456, 2481, 2484),
  `theming.md:55` and the test that names the deleted paths.
