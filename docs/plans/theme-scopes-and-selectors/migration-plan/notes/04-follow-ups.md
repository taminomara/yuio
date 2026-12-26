# Planning Notes: Follow-ups to Unit 4

These notes record what the tasks of [`../04-follow-ups.md`](../04-follow-ups.md) rest on: the interfaces between units, the record items, the entries deleted, the decisions made while planning and the probes that back them. They were written against the tree at commit `2461a1d` and against the other unit plans. A probe result is evidence for a choice, not a gate; each task's own steps are the gates.

**Interfaces produced:**

- `test/test_theme.py`: `_SCOPED: tuple[str, ...] = ()`; `_is_scoped(entry) -> bool` (removed entries never; plain colour names always; an item ending in `/` is an id prefix, any other item a whole id); `_drawn(color: Color | str) -> str`; `_read(ctx, read)` returns a drawn repr for colour and gradient reads, a `str` for text and ruler fields, a `tuple` of frames for `FramesSlot` reads; `_expected` matches that.
- Running totals. `test_scoped_entries_look_as_recorded[<kind>-<unicode|ascii>]` asserts `len(moved) == 39`, the running count of moved entries, once per case and not doubled; each unit raises it by the entries its `_SCOPED` items select. `test_every_theme_entry_is_recorded_once` asserts `len(ids) == 285 + 77 + <extras>` (3 today) and the exact set of `extra:` ids; each unit that adds extras raises `<extras>` by its count and adds its ids to the set. The overview's table gives the totals.
- `test/conftest.py`: `_slot_rules(rules, /) -> dict[str, list[SlotValue]]` and `_merge_rules(*tables) -> dict[str, list[object]]`. `TestTheme.rules = _merge_rules(_slot_rules(yuio.theme.DefaultTheme.rules), {...})`. Each unit adds `TestTheme`'s colour rules to the second table, written as plain `"selector": "color text"` pairs. A selector that also carries slots, such as unit 10's `question`, keeps both.
- `scripts/capture_theme_record --check`. `poe test` runs it through `TestThemeRecord.test_the_record_matches_the_default_theme`, so it checks every surviving entry against the record before and after a unit deletes paths.
  - A plain entry is checked while its key is in today's tables.
  - An extra is checked while every key of its recorded `reads` is in today's `colors`, and skipped from the first task that deletes any of them. `reads` is every key its baseline was read from: each key today's lookup reads for a word of its expression, followed through values that name other paths.
  - An `EXTRAS` expression may hold several space-separated paths and names. It is passed whole to today's `Theme.get_color`, which merges them left to right.
- **A unit that adds an extra** appends `(id, chain, expression)` to `EXTRAS` before its own deletions, and runs `uv run --no-sync python scripts/capture_theme_record` with no argument. The script adds the entry with its baseline and `reads` and changes nothing else. The unit commits `test/theme_record.json` with the row.
- **A unit that renames a colour key** adds `new key → recorded id` to `RENAMED` in the same task. Task 9.6 adds 18 rows of the form `"term_black": "colors:term/black"`. The script and `test_every_theme_entry_is_recorded_once` then treat the new key as the recorded entry, with the chain and read the record already holds and the baseline read from the new key. `RENAMED` covers `colors` keys only.
- unit 11 deletes the script, the `capture_script` fixture, the four script tests of `TestThemeRecord` and the `reads` check in `test_entries_are_well_formed`.
- `RenderContext.get_color(spec, /)`: same dispatch as `ReprContext.get_color`. unit 9 can rely on `rc.get_color("task/log")`; unit 11 deletes both overrides with `names_scopes`.
- Slots: identity across `copy`, `deepcopy` and `pickle`; `yuio.theme._slot_at(module, name, /)`; `TypeError` from `_declare` for a value-comparing kind.
- `with ctx.scope(...)` raises `ValueError` for a bad scope or attribute name on entering, not at the call. `yuio.theme._ATTR_NAME`.

**Interfaces consumed:** none from other parts. I assumed later units write `DefaultTheme`'s rules in `DefaultTheme.rules` itself, not in `BaseTheme`: `_slot_rules` reads that one class's table.

**Record:** `_SCOPED` gains no items; the count of moved entries stays 39 (checked by running the new test). No extras are added. The three existing extras gain a `reads` list in Task 4.2, and their baselines do not change.

**Path entries deleted:** none, from either theme.

**Decisions made:**

- Slots stay keyed by identity in the same mappings; `Slot` gains `__copy__`, `__deepcopy__` and a by-reference `__reduce__`, and `_declare` rejects a kind that defines `__eq__` or `__hash__`. Rejected: keying by `id(slot)`, which adds an `id()` call and a liveness check to every slot read, the hot path from unit 9, and still needs `__reduce__` for pickle. A third-party kind written as `@dataclass(frozen=True)` now raises `TypeError` ("pass eq=False") at its first `__call__`; with `eq=False` it works and equal-field slots stay distinct (pinned). A slot that is not a module global (made in a function, or a class attribute) cannot be pickled: `TypeError`, where today the rule is silently lost. The check is in `_declare`, not `__new__`, because pyright strict flags `reportInconsistentConstructor` on every kind with its own `__init__` (verified on a sketch).
- Scope names are checked in `_Node.child` on a cache miss. `ctx.scope("Bad")` without `with` no longer raises; `test_a_scope_name_must_be_a_name` is changed to enter the block. This changes an unreleased docstring only, so no changelog entry; the same holds for every name this part touches, all new under `[Unreleased]`.
- `_Rule.__hash__` is deleted rather than set to `None`, which pyright strict rejects.
- `RenderContext.get_color` mirrors `ReprContext.get_color` rather than moving the dispatch into `_StyleContext`. The base holds no theme: `ReprContext.theme` is an attribute and `RenderContext.theme` a property, so a shared annotation fails strict checking. `_Compiled._lookup` reads one path and does not reach a `Theme.get_color` override.
- `_drawn` also takes a repr string, and both sides of every colour comparison go through it. The record itself holds `bold=False ...` in 4 entries, among them `colors:regular`, which is already moved.
- The look test keeps its name and is parametrized over the Unicode setting; it collects every mismatch.
- `--check` compares whole entries, so an edit to the script's mapping rows also shows. Write mode became append-only: the frozen record must take new extras after units have deleted paths. The old write mode would have dropped every deleted key's entry. This departs from the frame's "each unit runs the check before it deletes path entries": the check now runs in `poe test`, so it also runs after the deletion, which is where a deletion that changes a surviving key shows.
- The extras gate is as settled after the plan's review: an extra stores the keys it was read from as `reads`, and it is skipped once any of them is gone.
  - The first ruling's gate, "every word still has some candidate key", kept the help-bar extras live after Task 9.2. It is replaced.
  - `reads` is the union over the base table and the seven `for_term` copies. `for_term` replaces some values with plain colours, which cuts alias chains, so the union is a superset of what any one terminal reads.
  - `--check` compares `reads` as part of the whole entry. If a surviving key's value starts naming other paths, the check reports the extra as differing; it does not keep silently computing from a different set of keys.
  - The candidate set includes the empty prefixes (`""`, `":heading"`), because today's lookup reads the root node and its context children too. Neither is a key of `DefaultTheme`.
- The three recorded extras get their `reads` by a hand edit in Task 4.2, normalised by one no-argument run of the script. A write-mode branch that fills a missing `reads` would run once and never again. `--check` compares `reads`, so a mistyped list fails at once.
- `live_entries` takes the theme class and the rename table as parameters, so the skip rule and the rename are pinned with made-up themes rather than by editing `DefaultTheme`.
- `TestTheme.rules` is built with `_merge_rules`, as settled while planning, so a colour rule on a selector with slots keeps the slots. The pin `test_the_test_theme_takes_the_default_themes_slot_rules` checks that each selector's rules start with its slot declarations, so it stays true as units add colours.

**Carried items not planned here:** the uncapped `names_scopes` memo and the direct `resolve_color` path memo with repeated warnings end in unit 11 with the bridge. The `Theme.get_color` override not reached for words inside a path's value ends with paths in unit 11. The `__slots__` deep-copy item is accepted: `Theme` objects keep their state in `__dict__`, and a fix differs between 3.10 and 3.11. The documentation items belong to unit 11.

**Open questions:**

- None blocking. If the maintainer wants class-attribute slots to pickle, `Slot.__set_name__` could record the owner; I recommend not doing it until a user asks.

**Verified by running:**

- Probes against today's engine (all scratch, nothing in the repository edited): deep copy and pickle of a theme drop an `add_rule` slot rule (`''`), and two `@dataclass(frozen=True)` slots compare equal and merge. A malformed table raises `AttributeError` for `["a"]`, `"a"`, `None` and `{5: ...}`. `ctx.scope("msg", Tag="info")` opens. `RenderContext.get_color` reads nothing for `task` and raises for `task/log`, `msg/text:info` and `#ff8800`.
- A scope open and close: 551 ns with the name check and 374 ns without; with one attribute, 727 ns and 573 ns (unpinned, 3.15).
- The new pinned tests (backtracking, rank across named and wildcard rules, the implicit rule, the `direct` reset, the stacking and inheriting kind, the threads test) pass on today's engine, on 3.15 and on 3.15t with the GIL off. No engine fault was found.
- Every test the plan expects to fail (Task 4.3 Step 3, Task 4.4 Step 2) fails on today's engine with the stated error, in the plan's exact form. A runtime patch with the planned `Slot` methods and `_declare` check made the identity, dataclass and duplicate cases pass. A pyright-strict sketch of the planned `Slot` is clean; the same sketch with the check in `__new__` failed with `reportInconsistentConstructor`.
- The three clean typing lines pass pyright, ty and pyrefly.
- In a scratch copy of `test/`: `test_desc.py` and `test_cli.py::TestMetavarNodes` with `set_color` moved before the context, 124 passed; `test_theme.py` with the rewritten `TestDefaultLook`, plus `test_desc.py` and `test_widget.py` with `_slot_rules` and `TestTheme.rules`, 678 passed. Tampering two baselines fails exactly the two `256-dark` cases, each listing both ids.
- A scratch version of the planned script, with Step 4's `reads` in a copy of the record:
  - `--check` reports `365 checked, 0 skipped, 0 differ, 0 not recorded`, in 0.22 s for the version without `reads`.
  - The no-argument run after the hand edit gives `365 entries, 0 added`. The diff against today's record is the three lists only (27 insertions, 3 deletions), with every baseline byte for byte.
  - Against a tampered record it reports `1 differ, 1 not recorded` and exits 1.
  - The six `TestThemeRecord` tests of Task 4.2 pass against it. Against today's script they fail as Step 2 says, and `test_entries_are_well_formed` fails on today's record.
- `candidate_keys` against the lookup: for 5 paths (`msg/text:heading/2`, `msg`, `msg/text`, `text:2`, `msg:heading`), I built a theme holding one key set to red for each of 961 keys over a small alphabet. The keys whose theme colours the path red are exactly `candidate_keys(path)`, for all 5.
- **The replay** (`ptest/replay.py` in the scratch directory). It runs the planned check, with stored `reads` and `RENAMED`, after every task that deletes entries: 4.2, 5.4, 6.3, 6.4, 6.6, 7.1, 7.2, 7.3, 8.1, 8.5, 9.2 to 9.6, and 10.1 to 10.4.
  - **Inputs.** The deletion order is review r6's ledger: 246 colour paths and 77 decoration keys, with each task's deletions taken from the unit plans. It includes Task 9.6's rename of the 18 `term/<name>` keys to `term_<name>` (value `Color.NONE`, set by `for_term`), with the matching `RENAMED` rows.
  - **Extras.** All 37 extras, with the expressions the unit plans give. Each is added in its task, before that task's deletions, with its baseline and `reads` computed on the tables at that point.
  - **Comparison.** The check runs before and after each task's deletions and compares whole entries.
  - **Result:** no plain entry and no extra differs at any point; nothing is "not recorded". No extra added later records a baseline other than today's look. The run ends at 10.4 with `57 checked, 342 skipped`.
  - The three extras' `reads`, as computed, are the lists in Task 4.2 Step 4.
  - **Controls.** With the old any-candidate gate, the same replay reports the help-bar and option extras as differing, as r6 found: 66 problems. Without the `RENAMED` rows it reports 18 `not recorded: colors:term_<name>` from 9.6 on.
- `_SCOPED` empty selects 39 entries.
- `_merge_rules` and the revised `TestDefaultLook` pass in the scratch copy (19 passed). A merged `[MARKER("> "), "blue"]` rule reads both the marker and the colour.
