# Planning Notes: Unit 6, Strings and Descriptions

These notes record what the tasks of [`../06-strings-and-descriptions.md`](../06-strings-and-descriptions.md) rest on: the interfaces between units, the record items, the entries deleted, the decisions made while planning and the probes that back them. They were written against the tree at commit `2461a1d` and against the other unit plans. A probe result is evidence for a choice, not a gate; each task's own steps are the gates.

**Interfaces produced:**

- `ReprContext.str`, `repr`, `convert`, `hl` return their result laid over `self.get(yuio.theme.COLOR)`.
  `ReprContext._convert(...)` is `convert` unlaid (used by `%` formatting and template fields only).
- `ReprContext._color_scope(spec: str | Color | None, /) -> ContextManager[None]`: names → `scopes`; `Color`/`None` →
  `scopes`; any other string → a tint of `theme.get_color(spec)`. It is both of unit 6's bridge branches (tags, backtick
  spans, `default_color=`, `base_color=`, `color=`). Unit 11 deletes it and calls `ctx.scopes(spec)`; `names_scopes` and
  `theme.get_color(` find it.
- `colorize(template, /, *args, ctx, default_color: str | Color | None = None)`, one pass; `_PercentFormatter(args, ctx,
  /)` with `format(res, text, /)` and `finish()`.
- `WithBaseColor(msg, /, *, base_color: str | Color | None)`; `JoinStr`/`JoinRepr`/`And`/`Or`/`.or_`/`.and_` keep
  `color: str | Color | None = "code"`; both open their colour around what they render.
- Chains: repr tokens `hl[syntax=repr] {type|punct|param|more|space}`; description nodes `hl[syntax=sh-usage]
  {metavar|value|punct}`; rulers `hr[weight=…]` (`COLOR`, `RULER`); `OVERFLOW` read by `Wrap`, `Hr` (in the place) and
  `yuio.desc.Ellipsis` (under `hl[syntax=sh-usage]`).
- `yuio/cli.py`: 14 `<c flag>` tags; the 2 metavar tags are gone.

**Interfaces consumed:**

- Unit 5: `highlight(code, ctx, /, *, syntax)` opens `hl[syntax=…]`; `ReprContext.hl` and `_print_plain` call it inside
  `with self.scopes(self._base_color)`; `DefaultTheme.rules` holds `"hl": "primary_color"`, token rules with no `hl`
  part (`"punct": "secondary_color"`, `"type": "cyan"`, `"kwd": "bold"`, …), and `"hl[syntax=sh-usage] metavar":
  "bold"` and `"hl[syntax=sh-usage] value": "normal"`; `TestTheme` has no `hl` rule; the paths `msg/text:code`,
  `hl/flag`, `hl/punct`, `hl/type`, `hl/metavar:sh-usage`, `hl/value:sh-usage` are still in `DefaultTheme`; the
  `setup_repr_hl` fixtures hold the highlighter rows as rules and keep `set_color` for `hl/punct:repr`, `hl/type:repr`
  and `hl/more:repr`; `_LAID_UNDER` lays `colors:msg/text:code` under the `colors:hl/` entries in the default-look test.
  None of unit 6's reasoning depends on whether the token rules carry an `hl` part: a bare `punct` or `type` matches
  the repr's and the description nodes' leaves all the same.
- the follow-ups: `_SCOPED`/`_is_scoped`, `_slot_rules` and `TestTheme.rules = _merge_rules(_slot_rules(DefaultTheme.rules), {...})`,
  the theme-first `ctx` fixtures in `test_desc.py` and `TestMetavarNodes`, `capture_theme_record` append mode and
  `--check` in `poe test` (an extra is recomputed while the keys stored with it exist), names checked when a scope is
  entered.

**Record:**

- `_SCOPED` items: `"unicode+ascii:hr/"` (14), `"unicode+ascii:overflow"` (1), `"extra:ruler-is-muted"` (1): 16 entries
  (the first two counted by a script over `test/theme_record.json`).
- Extra: `extra:ruler-is-muted`, chain `hr[weight=1]`, read `color`, from `msg/decoration:hr/1`; the script stores
  `msg/decoration` with it and stops recomputing it once units 7 and 10 delete that key. Baseline
  `<Color fore=<ColorValue '2'>>` on all seven kinds. The ruler's colour had no entry; the
  `Hr` message needs none, because it renders outside `hr`.

**Path entries deleted:**

- `DefaultTheme.colors`: `hl/type` (Task 6.3), `hl/value:sh-usage` (Task 6.4). Greps in each task.
- `DefaultTheme.msg_decorations_ascii` and `_unicode`: `overflow`, `hr/1/{7 parts}`, `hr/2/{7 parts}` (Task 6.6).
- `TestTheme`: no path entry (its decoration tables follow `DefaultTheme`'s).
- Kept for unit 8, which still reads them in `cli.py`, `app.py`, `parse.py`: `msg/text:code`, `hl/flag`, `hl/punct`,
  `hl/metavar:sh-usage`; and `msg/decoration` (units 7 and 10).
- No test unit 6 adds reads a path that a later unit deletes. Their expectations are colour names
  (`primary_color`, `secondary_color`, `heading_color error_color flag`, …) or rules of their own themes. Two tests pin
  the bridge on purpose and go with it in unit 11: `TestPlacement::test_a_helper_color_path_is_laid_over_the_open_scope` and
  `TestColorizeScopes::test_a_path_tag_is_laid_over_the_open_scope`; their themes hold a path key, which unit 11 rejects.
- Left for unit 8: `TestMetavarNodes.ctx` keeps `set_color` for `hl/punct:sh-usage` and `hl/str:sh-usage`, which
  `cli.py` reads until unit 8 moves it; and the `JoinStr(..., color="msg/text:code/sh-usage")` at `cli.py:3085` wraps
  description nodes, so its replacement is `color=None`, as Task 6.5 dropped the tag at 3063.

**Decisions made:**

- The bridge is one private method, `ReprContext._color_scope`, not an override of `ReprContext.scopes`: `scopes` keeps
  rejecting a path (pinned by `TestScopes`), and unit 11 has one thing to delete. Backtick spans go through it too, so a
  theme with keys under `code/` keeps today's colour.
- `ReprContext._convert` keeps one lay per `%` argument and template field. Rejected: calling `convert` there, which lays
  twice inside a tag (2.7 µs per argument, measured).
- The 14 flag tags become `<c flag>`, the 2 metavar tags are dropped. Rejected: a helper rendering under
  `hl[syntax=sh-usage] flag` (same colours in both themes as `<c flag>`, more code); `Hl`-style highlighting (tokenises a
  subcommand name as `prog`). **Departs from the planning brief's "exact under both themes"**: under `TestTheme` the 14 sites
  draw cyan instead of the surrounding colour. No form that opens `flag` can avoid it; no test pins it.
- `Hr` renders its message outside `hr[weight]` and reads its `OVERFLOW` there. The colour rule is `hr`, not per weight.
- Repr tokens and the multiline line break open `hl[syntax=repr]` per read; nested objects render outside. The
  multiline quirk (text after the first break stays in the `hl` colour) is kept.
- A description node reads all its leaves in one `hl[syntax=sh-usage]` block, children outside; `Ellipsis` reads
  `OVERFLOW` inside the `hl[syntax=sh-usage]` scope it opens, so a theme can set a usage-only mark.
- `OVERFLOW` readers: `Wrap`, `Hr`, `Ellipsis`. Literals kept: repr `...`, `List`'s `...]`, the joined lists'
  `, +N more`.
- `colorize(default_color=)` defaults to `None` instead of `Color.NONE`.
- A tag opens a scope, and unit 5's token rules are bare, so after this unit a user's `<c punct>`, `<c type>`,
  `<c error>` or `<c str>` takes the highlighter's colour where today it draws nothing. Task 6.2's changelog line says
  so.
- The `hr/…` and `overflow` decorations stop being read in this unit, not unit 11; the changelog and two migration
  rows say so. This unit also fixes the docstrings at `io.py:1407` and `string.py:4021` that unit 11 lists as candidates.

**Open questions:**

- Settled by unit 5: it owns `colors:hl/value:sh-usage` (with its rule), checks `colors:hl/metavar:sh-usage` and the
  other `hl` entries through `_LAID_UNDER`, and keeps `hl/type` and `hl/punct` for `_push_color`'s f-string.
- With unit 5's `hl` rule (`primary_color`, a foreground) a metavar drawn with no base under it (only the widget help
  menu) gains SGR 39: same on screen, different bytes. Every other caller lays `msg/text:code/sh-usage` or the
  question colour, both `fore=NORMAL`. Recommend accepting.
- If unit 5 drops `flag` from `TestTheme` (only `test_colorize[code-flags]` depends on it, and it could draw with a
  theme that keeps it), `<c flag>` becomes exact under `TestTheme` too.
- The `messages` band has about 7% headroom on 3.15 after the engine. If it is exceeded, the first suspects are the
  per-token scope in `_push_color` (about 0.12 µs over today per token) and the tag scopes; keeping the
  `hl[syntax=repr]` node for one `_print` call is the cheap fix.

**Verified by running:**

- Today's colours, both themes: `msg/text:code/sh-usage hl/flag:sh-usage` = `fore=CYAN` (Default), `Color.NONE` (Test);
  `flag` = `fore=CYAN` in both; `msg/text:code/sh-usage` = `msg/text:code` = `msg/text:code/repr` = `fore=NORMAL`
  (Default), `NONE` (Test); `hl/metavar:sh-usage` = `bold`; `hl/more|param|space:repr` = `NONE`;
  `msg/decoration:hr/{0,1}` = `msg/decoration` (`fore='2'` Default, `MAGENTA` Test); `menu/text/help_msg:help` =
  `fore='2'`. The equalities hold on all seven terminal kinds.
- The whole suite with the 14 flag tags read as `flag`: 6305 passed (7 such lookups ran). With `TestTheme` lacking `flag`:
  only `test_string.py::test_colorize[code-flags]` fails.
- `ArgumentError(...).to_colorable()` with `<c flag>` equals the old tag in `DefaultTheme` on all seven kinds.
- On all seven kinds, `DefaultTheme`'s `hl/value:sh-usage` equals `resolve_color("normal")` and `hl/type` equals
  `resolve_color("cyan")`, so the deleted entries' rules give the same colour.
- The name expectations of the rewritten tests, on all seven kinds (0 mismatches): `msg/text:code/sh-usage` =
  `primary_color`, `hl/punct:sh-usage` = `secondary_color`, `hl/metavar:sh-usage` = `bold`; the flag in today's
  rendered `ArgumentError` = `heading_color error_color flag`; the metavar under the old tag = `heading_color
  error_color primary_color bold`. Under `TestTheme` the metavar is `bold red`, with no colour part of its own, hence
  `_color_before` rather than the part just before the text.
- Today's part lists: highlighted dataclass repr; multiline repr (`[NONE, "[", code colour, "\n", "  ", "1", "\n", "]"]`);
  a nested colorized object in a highlighted list drawn in `NONE`; `<c red>%5s</c>` pads in red; `100\%s` is not
  formatted; rulers with custom parts, overrides, unknown weight; `Wrap`/`Hr`/`Ellipsis` overflow marks.
- Timings (3.15, unpinned): today's repr token lookup 893 ns, scoped leaf read 1017 ns; `with_base_color` on a one-part
  string 2679 ns, 86 ns with `NONE`; `get(COLOR)` 102 ns; `scopes("note")` and a read 640 ns.
- `test/theme_record.json` round-trips byte-identically through `json.dumps(indent=1, ensure_ascii=False)`.
