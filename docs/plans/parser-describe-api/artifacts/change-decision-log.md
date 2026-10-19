# Change Decision Log: Parser describe API

<!--
This file records every decision committed while planning the Parser describe API change.
The plan itself lives in [../change-plan.md](../change-plan.md); this file captures the
question, rationale, evidence, and rejected alternatives behind each decision.
Evidence about the code as it stands today lives in
[current-state-findings.md](current-state-findings.md) as numbered C-N findings.
The investigation that led to the description tree is in
[structured-description-investigation.md](structured-description-investigation.md).
-->

## Trivial decisions

- D-9: Rewrite the `describe` and `describe_value` docstrings by the question each answers; replace the `WithMeta`
  docstring sentence about fixed sets with one saying the label replaces the listing at a plain prompt and that a
  caller names the values in the label or passes `input_description=`; note in the `Secret` docstring that
  `WithMeta(Secret(Int()), desc="<pin>")` gives a specific CLI name while `Secret(WithMeta(...))` shows `<secret>`;
  add one short note to `docs/source/by_example/parsers.rst` on labels versus listings, on `WithMeta(OneOf(...),
  desc=...)` as the way to keep a long list out of `--help`, and on building a `yuio.desc` node in a custom parser;
  add `yuio.desc` to the API docs; record the change in `CHANGELOG.md` (one 💥 entry naming every observer in the
  plan's Behavior Changes section, the two removed methods, and the new module; the unreleased 🐛 line about plain
  prompts loses its `WithMeta` clause). — Referenced in plan: Surface Delta (S-2, S-3, S-6, S-7), Change Units
  (Unit 3, Unit 5, Unit 7).
- D-11: `yuio.io.ask` resolves a missing `input_description` with one call, `parser.describe()`, for both the widget
  and the plain-prompt branch; `_try_describe_choices` goes with the channel it wrapped. — Referenced in plan: Surface
  Delta (S-9), Change Units (Unit 7).
- D-12: The test `test_the_listing_spells_an_option_the_way_the_widget_draws_it` and its `Zones` parser (the only
  parser in the repo that lists choices by overriding `options()` alone) are deleted. Rewritten to override
  `describe()` it would assert a hard-coded string back at itself, and after S-8 nothing links the prompt to the
  widget's option text. — Referenced in plan: Surface Delta (S-8), Change Units (Unit 7), Review Findings (R-8).
- D-14: `Secret` lands before the `OneOf` cutoff is removed. Between the two, `Secret(OneOf(Str(), ten regions))`
  would list its values at a plain prompt and `test_a_secret_prompt_names_none_of_its_values` would fail. —
  Referenced in plan: Change Units (Unit 5, Unit 6), Review Findings (R-1).
- D-17: One rendered-help test in `test/test_app.py`, in the `TestShortHelp` style, runs `--help=all` and asserts by
  substring (after collapsing whitespace) that help shows `region-00` and `region-09` for a ten-value `OneOf` field,
  the alias text `--tags='<str>[,...]'` for a comma-delimited collection field (the bare `[,...]` is also a substring
  of the old long form, so the quote and the flag are part of the assertion), and `<secret>` for a secret field. No
  golden file. — Referenced in plan: Change Units (Unit 7), Risks, Review Findings (R-11).
- D-18: One parametrized test in `test_parse.py` pins that `str(parser.describe())` is non-empty for every in-tree
  leaf and wrapper parser, including an empty `Enum`, `Literal()`, `Path(extensions=[])`, `WithMeta(desc="")`, and
  an empty `OneOf`, and that `is_discardable()` is true exactly for the type-derived metavars, `Secret`, and the
  empty sets. — Referenced in plan: Target State, Change Units (Unit 3), Review Findings (R-12).
- D-23: Only CLI help, usage, and the `--help=all` alias line render a node colorized in single-line mode; the plain
  prompt renders it colorized in multiline mode when it does not fit inline (D-25) and as `str(node)` otherwise. The
  widget help bar receives `str(node.truncate(50))`. `ArgumentError` messages and the `Argument` and `Flag` values
  they carry, `Union._make_error`, the completion serializer, and `Union.completer` group labels use `str(node)`. A
  discardable node (D-20) is what prompts skip: `ask` passes no hint for it; CLI help always shows it. Nowhere is a
  node tested for truthiness: `nth_metavar` checks the raw value for `""` or `()` before wrapping it. — Referenced in
  plan: Target State, Surface Delta (S-9, S-10), Change Units (Unit 2, Unit 3).
- D-24: Tests that pin description text compare `str(parser.describe())`; the `describe_or_def` and `describe_many`
  lines of each trio are deleted with the methods. The per-element derivation gets its own tests in `test_cli.py`
  (a `List` node yields its item, a `Tuple` node its items, anything else itself). Tests whose point is the structure
  (`Union` flattening, truncation, `Desc.of`, multiline rendering) compare nodes or rendered text; nodes are frozen
  dataclasses with value equality, so a parser builds `Choice` from a tuple (`Choice(tuple(values))`), and one
  assertion pins `OneOf(Str(), ["a", "b"]).describe() == Choice(("a", "b"))`. — Referenced in plan: Change Units
  (Unit 1, Unit 3), Risks.

## Full decisions

### D-1: One description channel: `describe()` answers every prompt, and the private listing goes

- **Question:** Should the exhaustive choice listing stay a separate channel (`_describe_choices`, built from
  `options()`), become a public method, or fold into `describe()`?
- **Decision:** `describe()` is the only method a prompt consults. `Parser._describe_choices` and its three overrides
  (`MappingParser`, `Secret`, `CollectionParser`), the module helper `_describe_options`, and `yuio.io._try_describe_choices`
  are removed. No description is derived from `options()`. Contract (return type per D-20):
  ```python
  class Parser(PartialParser, _t.Generic[T_co]):
      @abc.abstractmethod
      def describe(self) -> yuio.desc.Desc: ...
      # Always a node. A parser with a fixed set of accepted values lists them all in a
      # Choice; nothing in a parser truncates it. A node that says nothing a prompt
      # could use is discardable (D-20) and prompts skip it.
  ```
  Worked examples after the change, in plain form: `Str()` → `<str>` (discardable); `Enum` with members a, b, c →
  `{a|b|c}`; `OneOf(Str(), ten region names)` → `{region-00|region-01|...|region-09}`; `List(Enum)` → `{a|b|c}[ ...]`;
  `Secret(OneOf(Str(), ["a", "b"]))` → `<secret>` (discardable); `WithMeta(Literal("a", "b"), desc="a region")` →
  `a region`.
- **Rationale:** The private channel exists only because `describe()` loses information in four places: the `OneOf`
  cutoff, the collection item written twice, the `WithMeta` label winning over a fixed set, and the `Secret`
  fall-through. Once D-4 through D-7 settle those, the two channels return the same text for every in-tree parser, and
  the second one has no reader left. Deriving text from `options()` is what runs user `Map` callbacks and enum source
  lookups during a prompt, which is the only reason the catch-all in `io.py` exists.
- **Evidence:** C-5 (the `XXX` comment and the three repair overrides), C-6 (questions d and e are the same data),
  C-10 (the catch-all), C-13 (no in-tree option sets a prefix or suffix, so the two channels already agree on text),
  C-14 (private name used across modules); user input on Q2 ("The label wins everywhere").
- **Behavior impact:** Changing. A third-party parser that overrides `options()` but not `describe()` no longer gets a
  listing at a plain prompt; it must override `describe()`. The boundary's direction of travel ("Free to change, no
  shims") covers third-party overrides, so this was not escalated. The in-repo instance is the `Zones` test parser
  (D-12).
- **Rejected alternatives:**
  - A public `describe_choices()` (or a flag on `describe()`) — rejected because after D-4 through D-7 only `WithMeta`
    would answer it differently, and the user chose the label-wins rule on Q2, which removes that difference.
  - Callers derive the listing from `options()` — rejected because `Union.options()` returns `None` when any member is
    free-form (so `{a|b|<str>}` cannot be built) and `CollectionParser.options()` is always `None` (so `{...}[,...]`
    cannot be built); both are pinned by `test_io.py` (C-11).
- **Revisit criterion:** A report of a parser whose listing cannot be expressed with the node kinds in D-20.
- **Dissent (if any):** The software architect proposed an "inner first" rule for `WithMeta` to keep listing fixed sets
  under a label; the junior-developer reframing showed it breaks `yuio.ty.PosTimeDelta` (ty.py:298), whose label exists
  to correct the inner hint. Dropped before escalation.
- **Settles delta entry:** S-8, S-9, S-2.
- **Dependent decisions:** D-4, D-5, D-6, D-7, D-11, D-12, D-13, D-20.
- **Referenced in plan:** What Changes In One Paragraph; Target State; Surface Delta (S-2, S-8, S-9); Change Units
  (Unit 7).

### D-2: Two public methods: `describe()` always returns a node and says whether a prompt may skip it; `describe_or_def` and `describe_many` go

- **Question:** With a tree, can `describe_or_def` and `describe_many` be folded away, and what replaces the `None`
  signal and the `<class-name>` fallback?
- **Decision:** `Parser` keeps `describe()` and `describe_value()` as its abstract description methods, plus
  `options()`. `describe()` always returns a node. The former `None` signal becomes the node's own property: a
  discardable node (D-20) is one a prompt skips; CLI help shows every node. The former `<class-name>` fallback is
  `ValueParser.describe()`'s default, `Metavar(dash-cased class name, discardable=True)`. `MappingParser.describe()`
  forwards to `_inner`. `describe_or_def` and `describe_many` are removed; the per-element metavar of a many-valued
  option is derived from the node in `cli.py` (D-21).
  ```python
  class Parser(PartialParser, _t.Generic[T_co]):
      @abc.abstractmethod
      def describe(self) -> yuio.desc.Desc: ...
      @abc.abstractmethod
      def describe_value(self, value: object, /) -> str: ...    # unchanged; raises TypeError for a foreign type

  class ValueParser:
      def describe(self) -> yuio.desc.Desc:
          return yuio.desc.Metavar(_to_dash_case(self.__class__.__name__), discardable=True)

  class MappingParser:
      def describe(self) -> yuio.desc.Desc:
          return self._inner.describe()
  ```
  Which in-tree descriptions are discardable: the `ValueParser` default (`<str>`, `<int>`, `<float>`, `<decimal>`,
  `<fraction>`, `<json>`, `<path>` without extensions, `<config-parser>`, and every leaf that does not override
  `describe`), `Secret`'s `<secret>`, and an empty `Choice`. Not discardable: a custom metavar (`Seconds` → `<seconds>`,
  the git ref parsers → `<commit>`, `<ref>`, `<tag>`, `<branch>`, `<remote>`, a `WithMeta(desc="<commit>")` label, a
  user's `Option(metavar="<shell>")`), every `Choice` with values, every `List`, `Tuple`, and `Text`. That is today's
  rule: those parsers return a string from `describe()` and prompts show it, while the `ValueParser` default returns
  `None` and prompts show nothing.
- **Rationale:** `describe_or_def` existed only to turn `None` into a name; a node that knows it is a bare type name
  carries that information itself, so one method serves both the CLI and the prompts. `describe_many` returned, for
  every in-tree parser, exactly what the node's structure says: a collection's item, a tuple's positions, or the node
  itself. The user asked for fewer methods and confirmed both removals.
- **Evidence:** C-1, C-2 as corrected, C-6, C-7; user input ("we might be able to get rid of describe_or_def, if Desc
  knows if it can be discarded ... bare <type> is discardable, custom metavar is not; same behavior as today"; "Yes,
  derive it from the tree (Recommended)"). Per-element derivation checked against every pinned `describe_many` value:
  `List`/`Set`/`FrozenSet`/`Dict` → the item (`<int>`, `<int>:<str>`), `Tuple` → `("<int>", "<str>")`,
  `WithMeta(Tuple, desc="desc")` → `desc`, `Secret` → `<secret>`, git and config → their metavar; all equal to today's.
- **Behavior impact:** Preserving at every surface for every in-tree parser, with one documented edge: `OneOf` over a
  collection used as a many-valued option gets the value list as its per-element name instead of the inner item
  name (today `<int>`); no in-tree or test parser does this. The earlier review answer "Keep all four abstract" is
  replaced by the user's own later request, so it is not a dissent.
- **Rejected alternatives:**
  - Keep `describe_or_def` with a never-`None` contract beside `describe()` — rejected: with a discard flag the two
    always return the same node.
  - Keep `describe_many` — rejected by the user; the tree already carries the per-element structure.
  - Make the discard rule structural ("a bare `Metavar` is discardable") — rejected by the user: a custom metavar such
    as `<commit>` is shown at prompts today and must stay shown; the flag is set by whoever builds the node.
  - `describe()` returning `Desc | None` — the second revision's shape; rejected because a `None` cannot be stored as
    a CLI metavar and forced the fallback method to exist.
- **Revisit criterion:** A parser whose per-element name cannot be derived from its node (then `describe_many` returns
  as an override hook), or a surface that must show a discardable node where prompts hide it.
- **Dissent (if any):** None.
- **Settles delta entry:** S-2, S-3.
- **Dependent decisions:** D-1, D-20, D-21.
- **Referenced in plan:** Why This Change; What Changes In One Paragraph; Target State; Surface Delta (S-2, S-3).

### D-3: Superseded by D-20

- **Status:** Superseded. No string helper; the `Choice` node carries the "bare for one, braced for more" rule and
  `Union` composes structurally.
- **Question:** The "join with `|`, brace when more than one" rule is written five times. Share it?
- **Decision:** Was: one private helper returning a string. Now: the `Choice` node renders that rule and flattens
  nested choices at construction (D-20), so no string helper exists and `strip_curly_brackets` goes.
- **Rationale:** With a tree, the five copies become five constructions of `Choice`, and the rule lives in one
  `__str__`.
- **Evidence:** C-4; [structured-description-investigation.md](structured-description-investigation.md).
- **Behavior impact:** Preserving for non-empty sets. The empty-set case is D-19's.
- **Rejected alternatives:** A string helper plus brace re-parsing in `Union` — the first plan's choice.
- **Revisit criterion:** —
- **Dissent (if any):** None.
- **Settles delta entry:** —
- **Dependent decisions:** D-20.
- **Referenced in plan:** Review Findings (R-9).

### D-4: `OneOf` lists every value with no cutoff; an empty set describes as `{}`

- **Question:** Keep the 80-character cutoff in `OneOf` (as a parser concern, or in a CLI-only method), or remove it
  so `OneOf` behaves like `Enum`?
- **Decision:** Remove it. `OneOf.describe()` returns a `Choice` over every allowed value; an empty set is
  `Choice(())`, which renders `{}` in CLI help and is discardable, so prompts show nothing.
  ```python
  class OneOf(ValidatingParser[T]):
      def describe(self) -> yuio.desc.Desc:
          return yuio.desc.Choice(tuple(self.describe_value(e) for e in self._allowed_values))
  ```
- **Rationale:** `Enum` and `Literal` already list everything in CLI help; `OneOf` was the one parser with a cap, and
  the cap is what made the plain prompt need a second channel. A program that wants a short CLI name wraps the parser
  in `WithMeta(desc=...)`, which keeps working. An empty `Choice` is forced by the pinned test for a collection over a
  parser that narrowed every value away: forwarding to the inner `Literal` would print `{a|b}`.
- **Evidence:** C-3 (two bodies, two fallbacks), C-8 (`""` today, rendered as `<argument>` by `nth_metavar`), C-11
  (`test_a_collection_of_a_narrowed_away_parser_lists_none_of_them`).
- **Behavior impact:** Changing. A CLI help reader sees `--region {region-00|...|region-09}` where today they see
  `--region <str>`, in the option row, the usage line, the `--help=all` alias line, and the "Missing required
  positional" error; `Union` parse errors print the full list in their "Trying as" line; `Union` completer group labels
  and shell completion specs carry it; an empty `OneOf` shows `{}` in help instead of `<argument>`. The widget help
  bar is covered by D-13. User's answer on Q1, verbatim: "Remove it (Recommended)".
- **Rejected alternatives:**
  - Keep the cutoff for CLI help only — rejected because it keeps two bodies and leaves `OneOf` the only parser whose
    CLI name and prompt hint disagree.
  - Move the cutoff into `cli.py` — rejected because `cli.py` cannot obtain the `<str>` fallback: it lives on the leaf
    behind `MappingParser` (C-1).
- **Revisit criterion:** A report that a long listing makes `--help` unreadable for a program that cannot use
  `WithMeta`.
- **Dissent (if any):** The user-experience review (UX-002) rated long lists in help as degrading the help-scanning
  task once sets reach about fifty values, and noted that `--help=all` wrapped inside a value. The tree's no-wrap
  rendering (D-20) removes the second concern; the first is recorded, with the `WithMeta` escape documented (D-9).
- **Settles delta entry:** S-4.
- **Dependent decisions:** D-1, D-13, D-22.
- **Referenced in plan:** Surface Delta (S-4); Behavior Changes; Change Units (Unit 6).

### D-5: `Secret` says nothing about its input on every surface

- **Question:** `Secret` claims never to list its values but forwards `describe()` to the inner parser. What does a
  secret parser describe?
- **Decision:** `Secret.describe()` returns `Metavar("secret", discardable=True)`: CLI help shows `<secret>`, prompts
  show nothing.
  ```python
  class Secret(Map[SecretValue[T], T]):
      def describe(self) -> yuio.desc.Desc:
          return yuio.desc.Metavar("secret", discardable=True)
  ```
  Composites build from children's `describe()`, so `List(Secret(Str()))` renders `<secret>[ ...]` and
  `Union(Secret(Str()), Int())` renders `{<secret>|<int>}`; the first is pinned in `test_parse.py`.
- **Rationale:** The leak is measured: a short fixed set under `Secret` prints its values in CLI help and at a plain
  prompt. One rule that depends only on the declaration is predictable; a rule that depends on whether the inner parser
  has a hint is not. A program that wants a specific CLI name wraps the secret: `WithMeta(Secret(Int()), desc="<pin>")`
  keeps `is_secret()` true and shows `<pin>` (D-9 documents it).
- **Evidence:** C-9 (measured leak; the one existing test passes only because its list is past the old cutoff).
- **Behavior impact:** Changing. CLI help shows `--token <secret>` where today it shows `--token <str>`; prompts over a
  secret fixed set show no hint; `Union` errors and completion specs carry `<secret>`. User's answer on Q4, verbatim:
  "`<secret>` for every secret (Recommended)".
- **Rejected alternatives:**
  - Show the inner's type name when the inner is free-form (`<str>`), `<secret>` only for fixed sets — rejected because
    the rule turns on whether the inner parser has a hint, which a reader cannot predict from the declaration.
- **Revisit criterion:** A report that `<secret>` hides a type distinction a program needs in help and `WithMeta` is
  not enough.
- **Dissent (if any):** None.
- **Settles delta entry:** S-6.
- **Dependent decisions:** D-1, D-14.
- **Referenced in plan:** Surface Delta (S-6); Behavior Changes; Change Units (Unit 5).

### D-6: A `WithMeta` label replaces the inner description everywhere, fixed sets included

- **Question:** With one channel, a `WithMeta(desc=...)` over a fixed set cannot both show its label and list the
  values at a plain prompt. Which wins?
- **Decision:** The label. `WithMeta.describe()` returns `Desc.of(self._desc)` when a label is set and otherwise
  forwards to the inner parser; `desc` stays a plain string on the constructor. A label spelled `<name>` becomes a
  non-discardable `Metavar` (D-20), so `WithMeta(desc="<commit>")` keeps showing `(<commit>)` at a prompt as it does
  today. The docstring sentence "It does not hide a fixed set of values: selection widgets and prompts without a
  widget still list them" is replaced (D-9). A selection widget still lists its options because it builds them from
  `options()`.
- **Rationale:** Both in-tree uses of `desc` want the label to win: `yuio.ty.PosTimeDelta` corrects the inner
  `[+|-]HH:MM:SS` hint to `HH:MM:SS` because the sign is rejected, and git's `CommitParser` names a `Str`-based map
  `<commit>`. A wrong answer typed at a plain prompt over `OneOf` or `Literal` gets an error that lists the allowed
  values, so the cost of the label is one retry, not a dead end. A caller who wants the list at one prompt passes
  `input_description=`. The listing-through-`WithMeta` behavior sits only in the unreleased changelog, so no released
  user loses it.
- **Evidence:** C-5 and C-11 (the pinned test and the docstring sentence from commit `46c1ece`); `yuio/ty.py:298` and
  `yuio/git.py` `CommitParser`; junior-developer reframing; user input on Q2; UX review Q4 (unreleased).
- **Behavior impact:** Changing. A plain prompt over `WithMeta(Literal("us-east", "eu-west"), desc="a region")` shows
  `> Where? (a region) ` instead of `> Where? ({us-east|eu-west}) `. CLI help and the widget are unchanged. User's
  answer on Q2, verbatim: "The label wins everywhere (Recommended)". A label shaped like `{x|y}` inside a `Union`
  used to have its braces stripped by the text heuristic and now renders as free text `{{x|y}|<str>}`; no in-tree
  label has that shape.
- **Rejected alternatives:**
  - Inner first (`inner.describe() or desc`) — rejected because `PosTimeDelta` prompts would advertise a sign the
    parser rejects. Dropped by the junior-developer reframing before escalation.
  - Keep a separate public listing method — rejected by the user on Q2.
  - Label wins unless the inner is a fixed set — rejected because detecting a fixed set needs `options()`, which runs
    `Map` callbacks and enum source lookups (C-5) and returns `None` for collections.
  - `desc` accepting a node as well as a string — rejected under YAGNI: both in-tree labels are plain text, and
    `Desc.of` already turns a `<name>` label into a metavar and any other text into `Text`.
- **Revisit criterion:** A real user wrapping a fixed set in `WithMeta(desc=...)` who needs the plain prompt to list
  the values and cannot pass `input_description=`.
- **Dissent (if any):** The UX review (UX-001) noted that plain-prompt users include `NO_COLOR`, dumb-terminal, and
  some screen-reader setups, and asked for the docstring to say what the label costs; D-9 carries that wording.
- **Settles delta entry:** S-7.
- **Dependent decisions:** D-1, D-9, D-11.
- **Referenced in plan:** Surface Delta (S-7, S-9); Behavior Changes; Change Units (Unit 7).

### D-7: A collection describes its item once: `<item>[<delim>...]`

- **Question:** `CollectionParser.describe()` writes the item twice (`X[dX[d...]]`) while the listing channel writes
  it once (`X[d...]`). With one channel, which form?
- **Decision:** Once. `CollectionParser.describe()` returns `yuio.desc.List(Desc.of(self._inner.describe()), self._delimiter)`,
  which renders the item followed by `[<delim>...]`, with a space when the delimiter is `None`. The `Tuple` parser
  returns `yuio.desc.Tuple(children, delimiter)`. Worked examples: `List(Int)` → `<int>[ ...]`; `Set(Str, delimiter=",")`
  → `<str>[,...]`; `List(Enum)` → `{a|b|c}[ ...]`; `Dict(Str, Int)` → `<str>:<int>[ ...]`; `List(Tuple(Int, Str))` →
  `<int> <str>[ ...]`.
- **Rationale:** The short form never repeats a fixed-set listing, which is why the private channel used it. The
  plain-prompt tests already pin this form; the per-parser tests pin the long one, so one set of tests changes either
  way. A `List` node has no way to say "item twice" and no reason to.
- **Evidence:** C-5 (`CollectionParser._describe_choices` and its comment), C-11 (`{a|b|c}[,...]` pinned in
  `test_io.py`; `<int>[ <int>[ ...]]` pinned in `test_parse.py`).
- **Behavior impact:** Changing. The short form shows wherever the whole collection is described: the `--help=all`
  alias line (`--tags='<str>[,...]'`), the metavar of an option that takes the collection as one value
  (`parse_one_option` over a collection), the widget help bar, and `Union` members that are collections. An ordinary
  collection option is a many-valued option whose metavar is the item name, so its row and usage line do not change.
  User's answer on Q3, verbatim: "Item once: `<str>[,...]` (Recommended)".
- **Rejected alternatives:**
  - Item twice everywhere — rejected by the user on Q3; fixed sets would print their full list twice at a plain prompt.
- **Revisit criterion:** A report that `<str>[,...]` reads as ambiguous in help, or that `<int> <str>[ ...]` for a list
  of pairs is misread as repeating only the last element.
- **Dissent (if any):** The UX review (UX-003) noted that the usage line prints `[<str> ...]` while the alias line
  prints `<str>[ ...]`, and that a list of pairs loses its grouping. Recorded under the revisit criterion.
- **Settles delta entry:** S-5.
- **Dependent decisions:** D-1, D-20.
- **Referenced in plan:** Surface Delta (S-5); Behavior Changes; Change Units (Unit 4).

### D-10: The error contract of the family is unchanged apart from the removed catch-all

- **Question:** `describe_value` raises `TypeError`; its two callers fall back differently; the listing channel is
  wrapped in `except Exception`; `describe` is unguarded. What does the target promise?
- **Decision:** `describe()` may raise whatever `describe_value` raises on the values it formats, and nothing else;
  the only in-tree path is `OneOf.describe()` over a `Map` whose reverse callback raises. Node construction,
  rendering, and truncation never raise, and composites wrap their children with `Desc.of` so a string returned by a
  third-party override cannot reach `truncate`. `describe_value` raises `TypeError` for a value of a foreign type,
  and `Union.describe_value` keeps relying on that to try the next member. The `str(value)` fallback in `io.py` and
  the `ctx.repr(value)` fallback in `cli.py` stay as they are. The `except Exception` in `io.py` goes with the channel
  (D-1).
- **Rationale:** Once prompts stop deriving text from `options()`, no description method runs a `Map` callback or an
  enum source lookup for an in-tree parser, so the catch-all has nothing left to catch. The two fallbacks render into
  different contexts and changing them is not part of the recorded reason.
- **Evidence:** C-10, C-5; junior-developer second round (JD-020).
- **Behavior impact:** Preserving. The one pinned case, a `Map` whose callback raises, still shows the inner listing
  because `Map.describe()` forwards without calling the callback.
- **Rejected alternatives:**
  - Unify the two `TypeError` fallbacks — rejected as outside the recorded reason; no finding reports a problem with
    either.
- **Revisit criterion:** A third-party parser whose `describe()` runs user code and raises at a prompt.
- **Dissent (if any):** None.
- **Settles delta entry:** S-9 (the removed wrapper).
- **Dependent decisions:** —
- **Referenced in plan:** Target State; Risks; Open Items.

### D-13: `ask` truncates the hint it derived for the widget help bar to fifty characters, by whole values

- **Question:** With the `OneOf` cutoff gone, the "Input Format" entry in a text widget's help bar can be longer than
  the bar. The inline bar drops an entry that does not fit together with every entry after it, so the bar goes blank
  and `f1 help` disappears. An existing test guards against that. What should the widget hint do?
- **Decision:** In `yuio.io.ask`'s widget branch, when the caller passed no `input_description` and the parser's node
  is not discardable, the string handed to `parser.widget(...)` is `str(node.truncate(50))`. A caller-supplied
  `input_description` is passed through untouched, as today. `Parser.widget` keeps its `input_description: str | None`
  signature and `_WidgetResultMapper` is untouched. Truncation follows D-22 so a value is never cut in half; the same
  text appears in the full `f1` help menu, which shares the entry.
  ```python
  # yuio.io.ask, widget branch
  if input_description is None:
      node = parser.describe()
      input_description = None if node.is_discardable() else str(node.truncate(50))
  ```
  Worked example: `List(OneOf(Str(), ten regions))` gives the entry
  `{region-00|region-01|region-02|region-03|…}[ ...]` (49 characters). The cap bounds the entry; a terminal narrower
  than about sixty columns still drops it, so the guarding test runs at width 80.
- **Rationale:** The user removed the cutoff from the parser (D-4) so that every surface gets the full list. The help
  bar is the one surface with a hard width budget, so a display-side cap keeps the `f1 help` entry visible without
  putting a lossy rule back into a parser. `ask` is the one place that knows whether the hint came from the parser or
  from the caller, and converting there keeps the public `widget()` signature and every third-party `widget`
  override on strings.
- **Evidence:** `test_io.py` `test_a_long_list_of_values_does_not_displace_the_format_hint`; `yuio/widget.py` inline
  help layout; `yuio/parse.py` `widget()` signatures (fourteen overrides typed `str | None`); test engineer reviews
  (R-2, R-19); junior-developer second round (JD-011); user input on review Q2 and on re-planning.
- **Behavior impact:** Changing. A widget user over a long fixed set sees a truncated listing in the help bar where
  today they see `<str>[ <str>[ ...]]`; the choice widget for a bare fixed set is unaffected because it never shows the
  hint; a caller-supplied description is never truncated. User's answer on review Q2, verbatim: "Cut the hint at the
  display (Recommended)".
- **Rejected alternatives:**
  - Accept the blank help bar — rejected by the user; it loses `f1 help` on narrow terminals.
  - Change the inline help bar in `yuio.widget` to truncate to its real width — offered as widening the area; the user
    chose the in-area cap. Recorded under Deferred.
  - Truncate in `_WidgetResultMapper.help_data` — rejected because the node cannot reach it without widening the
    public `widget()` signature, and because it would also truncate a caller-supplied string.
- **Revisit criterion:** A report that the truncated text hides the part of a hint a user needed, or a second widget
  surface that needs the same cap.
- **Dissent (if any):** None.
- **Settles delta entry:** S-9.
- **Dependent decisions:** D-22.
- **Referenced in plan:** Target State; Surface Delta (S-9); Behavior Changes; Change Units (Unit 6); Review Findings
  (R-2, R-15).

### D-16: Superseded by D-20

- **Status:** Superseded. `Union` no longer parses text, so there is no `{}` to strip.
- **Question:** What does a union over an emptied `OneOf` describe?
- **Decision:** Was: `strip_curly_brackets` accepts `{}` so the text stays `{|<str>}`. Now: `Choice` flattens an
  empty nested `Choice` to no items, and a `Choice` with one remaining item renders that item bare, so
  `Union(OneOf(Literal("a", "b"), []), Str()).describe()` renders `<str>`. A `Union` whose every member is empty
  renders `{}`.
- **Rationale:** The structural rule is the honest one: a member that accepts nothing contributes nothing.
- **Evidence:** C-4, C-8; junior-developer review (JD-006).
- **Behavior impact:** Changing, for a case nothing in the repo can build: a CLI help reader sees `<str>` instead of
  `{|<str>}`. Listed in the plan's Behavior Changes under empty sets.
- **Rejected alternatives:** Keeping `{|<str>}` by rendering an empty member — rejected because it reproduces a bug
  by design.
- **Revisit criterion:** —
- **Dissent (if any):** None.
- **Settles delta entry:** S-4.
- **Dependent decisions:** D-22.
- **Referenced in plan:** Surface Delta (S-4); Behavior Changes; Change Units (Unit 6).

### D-19: Every empty fixed set describes as `{}` and is discardable

- **Question:** An `Enum` with no members, `Literal()`, `Path(extensions=[])`, and an empty `OneOf` have no values to
  list. With `describe()` never returning `None`, what do they describe?
- **Decision:** `Choice(())`. CLI help shows `{}`; prompts show nothing, because an empty `Choice` is discardable. No
  parser adds a branch for the empty case.
- **Rationale:** One rule for every fixed set. The earlier class-name answer rested on `describe_or_def`'s fallback,
  which no longer exists; keeping `<enum>` would now cost three branches for a case nothing in the repo can build.
- **Evidence:** C-8; junior-developer review (JD-005); user input on the third-revision question ("`{}` for every
  empty fixed set (Recommended)"), replacing the earlier review Q3 answer.
- **Behavior impact:** Changing. A CLI help reader with an empty fixed set sees `{}` instead of `<argument>`; a
  `Union` whose member is empty shows the other members (D-16). Prompts stay silent, as today.
- **Rejected alternatives:**
  - The class name, `<enum>` / `<literal>` / `<path>` — the earlier answer; replaced by the user once its cost
    inverted.
- **Revisit criterion:** A runtime-built fixed set that comes back empty and a report that `{}` misled the reader.
- **Dissent (if any):** The UX review (UX-005) noted that `{}` reads like a placeholder and that the error for an empty
  `OneOf` is cut off ("should be "). The error text lives in `OneOf._validate`, outside the boundary; recorded under
  Cut for Scope.
- **Settles delta entry:** S-4.
- **Dependent decisions:** D-18.
- **Referenced in plan:** Surface Delta (S-4); Behavior Changes; Change Units (Unit 3).

### D-20: `yuio.desc` holds the description tree: five node kinds, a discard flag, and `Desc.of`

- **Question:** What are the node kinds, where do they live, what are they called, and how does a node say it may be
  skipped?
- **Decision:** A new module `yuio/desc.py` with a base and five frozen dataclasses, named after the shapes
  `yuio.complete` and `yuio.json_schema` already use:
  ```python
  class Desc(abc.ABC):
      __slots__ = ()
      def __str__(self) -> str: ...                                   # plain single-line form
      def __colorized_str__(self, ctx: yuio.string.ReprContext, /) -> yuio.string.ColorizedString: ...
      def truncate(self, width: int, /) -> Desc: ...                  # D-22
      def is_discardable(self) -> bool: ...                           # False unless a subclass says otherwise
      @staticmethod
      def of(value: str | Desc, /) -> Desc: ...                       # see below

  @dataclass(frozen=True, slots=True)
  class Metavar(Desc):   name: str; discardable: bool = False         # <name>; keyword-only flag
  @dataclass(frozen=True, slots=True)
  class Text(Desc):      text: str                                    # free text; renders as _format_metavar did
  @dataclass(frozen=True, slots=True)
  class Choice(Desc):    items: tuple[str | Desc, ...]                # a str item is a literal value; nested Choice
                                                                      # flattens at construction; empty is discardable
  @dataclass(frozen=True, slots=True)
  class List(Desc):      item: Desc; delimiter: str | None            # item[d...]; a space when None
  @dataclass(frozen=True, slots=True)
  class Tuple(Desc):     items: tuple[Desc, ...]; delimiter: str      # <int> <str>
  ```
  `Desc.of(value)`: a `Desc` is returned as is; a string matching `^<[^<>]+>$` becomes `Metavar(value[1:-1])`
  (not discardable); any other string becomes `Text(value)`. So `Desc.of("<shell>")` is `Metavar("shell")`,
  `Desc.of("<*.toml>")` is `Metavar("*.toml")`, `Desc.of("a region")` is `Text("a region")`, `Desc.of("")` is
  `Text("")`.

  `is_discardable()`: `Metavar` returns its flag; `Choice` returns `True` when it has no items; `Text`, `List`,
  `Tuple`, and a non-empty `Choice` return `False`.

  Plain rendering (`__str__`), single line:

  | Node | Plain |
  |---|---|
  | `Metavar("str")`, `Metavar("int", discardable=True)` | `<str>`, `<int>` (the flag never shows) |
  | `Text("a region")` | `a region` |
  | `Choice(())` / `Choice(("a",))` / `Choice(("a", "b"))` | `{}` / `a` / `{a\|b}` |
  | `Choice((Metavar("int"), "a", "b", Metavar("str")))` | `{<int>\|a\|b\|<str>}` |
  | `Choice((Choice(("a", "b")), Metavar("str")))` | `{a\|b\|<str>}` (flattened at construction) |
  | `Choice((Choice(()), Metavar("str")))` | `<str>` (one item left renders bare) |
  | `Choice((List(Choice(("a", "b")), None), Metavar("str")))` | `{{a\|b}[ ...]\|<str>}` (a `List` is not flattened) |
  | `List(Choice(("a", "b", "c")), ",")` / `List(Metavar("int"), None)` | `{a\|b\|c}[,...]` / `<int>[ ...]` |
  | `Tuple((Metavar("int"), Metavar("str")), " ")` / `Tuple((Metavar("int"),), " ")` | `<int> <str>` / `<int>` |

  Colorized rendering (`__colorized_str__`), single-line mode (`ctx.multiline` false): a `Metavar` is one token in
  `hl/metavar:sh-usage`, angle brackets included, inside a no-wrap region; a literal `Choice` value is one token in
  `hl/metavar:sh-usage` inside a no-wrap region; braces and bars of `Choice`, the `[`, `...`, `]` and delimiter of
  `List`, and the delimiter of `Tuple` take `hl/punct:sh-usage`; `Text` applies the split `_format_metavar` applies
  today (`[{}()[\]\\;!&|]` and whitespace as punctuation) with no no-wrap region. Multiline mode is D-25.

  What accepts a node: `%s` formatting in `yuio.string.colorize`, `ReprContext.str`, and anything that dispatches on
  `__colorized_str__`. `ColorizedString +=` does not; every `+=` site uses `str(node)` or a rendered string (D-23).

  Parsers construct nodes directly: `Bool` → `Choice(("yes", "no"))`; `_EnumBase` → `Choice(names)`; `Path` with
  extensions → `Choice(tuple(Metavar(f"*{e}") ...))`, without → the `ValueParser` default; `DateTime`, `Date`, `Time`,
  `TimeDelta` → `Text(format)`; `Seconds` → `Metavar("seconds")`; the git ref parsers → `Metavar("commit")` and
  friends; the `Tuple` parser → `yuio.desc.Tuple(children, delimiter)`; `Union` → `Choice(children)` for two or more
  members, the single child otherwise; `WithMeta` → `Desc.of(desc)`; `CollectionParser` → `yuio.desc.List` (D-7);
  `OneOf` → `Choice` (D-4); `Secret` → `Metavar("secret", discardable=True)` (D-5); `ValueParser` default →
  `Metavar(dash-cased class name, discardable=True)` (D-2). Composites (`CollectionParser`, `Tuple`, `Union`) wrap each
  child's result with `Desc.of`, so a third-party child that still returns a string is carried as a node.
- **Rationale:** Every consumer today either re-parses the string to recover structure or cannot. The tree gives four
  readers the structure they need (composition, colorizing, truncation, wrapping) and deletes `_format_metavar`,
  `strip_curly_brackets`, and the blind cut. The flag on `Metavar` carries what `None` carried, so one `describe`
  serves both prompts and help (D-2). The module exists so the nodes can take the names yuio already uses for the
  same shapes: `metavar` is the word `cli.py` uses for `<name>`; `Choice`, `List`, and `Tuple` are what
  `yuio.complete` calls a fixed set, a repeated item, and positions, and `yuio.json_schema` names its shapes the same
  way; inside `yuio.parse` those last two names are parsers. `Desc.of`'s `<name>` rule covers the common case of a
  user supplying a field's CLI metavar as a string. Frozen dataclasses give value equality for tests.
- **Evidence:** [structured-description-investigation.md](structured-description-investigation.md); C-4;
  `yuio/cli.py:3300-3314`; `yuio/string.py:392-399`, `1300-1314`, `2470-2510`; class listings of `yuio/complete.py`,
  `yuio/widget.py`, `yuio/json_schema.py`; user input ("make sure naming is consistent with existing yuio
  terminology"; "`Desc.of` should handle `<metavar>` spelling"; "New module yuio.desc: Desc, Metavar, Text, Choice,
  List, Tuple (Recommended)"); junior-developer second round (JD-014, JD-016, JD-017, JD-022).
- **Behavior impact:** Changing, for CLI help readers at narrow widths: values no longer break across lines, because
  each is a no-wrap region. Plain text at every surface is unchanged. The colon and dash delimiters of `Dict` and
  `Tuple` take the punctuation color where the regex colored them as metavar text; cosmetic and unpinned. For
  third-party parser authors the return type of `describe()` changes; the boundary's direction of travel covers it,
  and `Desc.of` at every consumer and composite keeps a string-returning override working at runtime.
- **Rejected alternatives:**
  - JSON schema types as the tree — rejected on fidelity; full table in the investigation file.
  - Strings everywhere — rejected once the user stated the need and four readers were counted.
  - Nodes in `yuio.parse` named `Placeholder`, `Repeat`, `Concat` — the second revision's shape; rejected by the user
    in favour of yuio's own names, which need a module of their own because `List` and `Tuple` are parsers in
    `yuio.parse`.
  - A structural discard rule ("a bare `Metavar` is discardable") — rejected by the user: a custom metavar is shown at
    prompts today and stays shown; only a type-derived one, `Secret`, and an empty set are skipped.
  - Separate `Choice` and `Alternatives` kinds — rejected on the simpler-version test (JD-017).
  - `describe()` returning `Desc | None` — rejected; see D-2.
  - A node for an optional part or a bound that renders ranges — rejected under YAGNI.
  - A private `_truncate` function instead of a method (JD-018) — rejected: the user asked for a tree that "can then
    be trimmed and rendered independently".
- **Revisit criterion:** A parser whose description cannot be expressed with the five kinds, or a surface that must
  render a closed value set differently from a mixed alternation.
- **Dissent (if any):** None.
- **Settles delta entry:** S-1, S-10.
- **Dependent decisions:** D-2, D-21, D-22, D-23, D-24, D-25.
- **Referenced in plan:** What Changes In One Paragraph; Target State; Surface Delta (S-1, S-10); Change Units
  (Unit 1, Unit 3).

### D-21: CLI metavars carry nodes, per-element metavars are derived from the node, and `_format_metavar` goes

- **Question:** `Option.metavar` is a public field users set with strings, `nth_metavar` returns a string that
  several places store or format, `_format_metavar` colorizes it, and `ParseManyOption` used `describe_many()` for
  per-element names. How do nodes reach CLI help, usage, errors, and completion?
- **Decision:**
  ```python
  class Option:
      metavar: str | Desc | tuple[str | Desc, ...]      # was str | tuple[str, ...]
      def nth_metavar(self, n: int) -> Desc: ...          # "" and () are checked raw and give Metavar("argument");
                                                          # otherwise Desc.of() of the n-th entry, clamped as today
  class _BoundOption:
      def nth_metavar(self, n: int) -> Desc: ...          # forwards
  class Command:
      metavar: str = "<subcommand>"                       # unchanged; rendered through Desc.of

  # yuio/cli.py, private
  def _element_metavars(desc: Desc, nargs: str | int) -> Desc | tuple[Desc, ...]:
      # "+" / "*": a List node's item, else the node.  An int: a Tuple node's items, else the node.
  ```
  `ParseOneOption` stores `parser.describe()`. `ParseManyOption` and `CollectOption` store
  `_element_metavars(parser.describe(), parser.get_nargs())`. Worked examples: `List(Int())` with `+` → `<int>`;
  `Dict(Str(), Int())` with `+` → `<str>:<int>`; `Tuple(Int(), Str())` with `2` → `(<int>, <str>)`;
  `WithMeta(Tuple(...), desc="desc")` with `2` → `desc`; `Secret(List(Str()))` with `+` → `<secret>`. Colorized
  consumers, which call `ctx.str(node)` (or `ctx.str(Desc.of(text))` for `Command.metavar`): `Option.format_metavar`,
  `_HelpArg`, the subcommand metavar in usage, and the `--help=all` alias line (which today does
  `append_str(describe_or_def())` in the string color; it now renders the node, so a long value wraps at a bar there
  too). Plain consumers, which call `str(...)`: `Argument.metavar` (stays `str`, filled with `str(opt.nth_metavar(n))`),
  `_make_flag(str(opt.nth_metavar(0)))`, the `JoinStr` and `<c ...>%s</c>` error messages, `Union._make_error`, and
  the completion serializer, whose annotations widen to accept nodes while `dump` keeps `str(m)`. `_format_metavar`
  is deleted; its punctuation split lives on only inside `Text.__colorized_str__`.
- **Rationale:** The field is public and strings must keep working; `Desc.of` in `nth_metavar` does that, and its
  `<name>` rule means a user's `"<shell>"` becomes a proper metavar node. Error messages wrap the metavar in their own
  color tags, so the plain form keeps them as they are. The alias line is a quoted shell example where the UX review
  saw a value break in two; rendering the node there fixes it. Per-element derivation replaces `describe_many`
  because every pinned value equals what the node's structure says (D-2).
- **Evidence:** `yuio/cli.py:335-353`, `540-544`, `830`, `1024-1070`, `1172-1186`, `1567-1582`, `1636`, `1694`,
  `2154`, `2186`, `2407`, `2538`, `2888-2927`, `2999-3004`, `3064-3086`, `3300-3314`, `3529`, `3581`;
  `yuio/complete.py:1160-1190`, `1370`, `1388`; `test/test_cli.py:59`; test engineer second round (R-16, R-17);
  junior-developer second round (JD-012, JD-013); user input ("Yes, derive it from the tree").
- **Behavior impact:** Preserving for every string metavar, for every error message, and for every per-element
  metavar of an in-tree parser. Changing on the alias line: the quoted value renders in metavar and punctuation
  colors and wraps at bars instead of in the string color. Edge: `OneOf` over a collection as a many-valued option
  (D-2).
- **Rejected alternatives:**
  - Parse user-supplied metavar strings beyond the `<name>` rule — rejected: there is no grammar a user string
    promises to follow.
  - Keep `_format_metavar` for strings and add a second path for nodes — rejected: two renderers for one surface.
  - Widen `Argument.metavar` and `Flag.value` to hold nodes — rejected: both are public, both are read as `str`.
  - Keep the alias line on `str(node)` — rejected: it leaves the one documented in-value break in place.
  - A `Desc.elements()` method instead of a `cli.py` helper — rejected under YAGNI: the derivation depends on `nargs`,
    which only the CLI knows, and has one caller.
- **Revisit criterion:** A user asking to set `Option.metavar` to a node with structure the CLI should wrap or truncate
  differently from a parser's, or a parser whose per-element name is not derivable (then `describe_many` returns).
- **Dissent (if any):** None.
- **Settles delta entry:** S-3, S-10.
- **Dependent decisions:** —
- **Referenced in plan:** Target State; Surface Delta (S-3, S-10); Change Units (Unit 2, Unit 3).

### D-22: Truncation keeps whole values and the structure around them

- **Question:** What does `node.truncate(width)` return?
- **Decision:** A node built by these rules, applied recursively. A node whose plain form already fits is returned as
  is (equal to the input), including at exactly `width`.
  - `Metavar` and `Text` that do not fit become `Text(plain[:width - 1] + "…")`, where `plain` is the rendered form
    (so a cut metavar loses its closing bracket: `Metavar("region-00").truncate(8)` → `Text("<region…")`).
  - `Choice`: the longest prefix of items such that the rendering with a literal `"…"` appended as the last item
    fits; the result is `Choice(prefix + ("…",))`. When no item fits the result is `Choice(("…",))`, which renders
    `…` bare. A `Choice` of two items where only the first fits becomes `{a|…}`, never `a`.
  - `List`: the tail `[<delim>...]` is kept whole and the item is truncated to `width - len(tail)`.
  - `Tuple`: the longest prefix of items such that the rendering with `Text("…")` appended fits; the result is
    `Tuple(prefix + (Text("…"),), delimiter)`.
  - The rules are best effort: when even the minimal form (`…` plus the structure around it) is wider than `width`,
    that minimal form is returned. The one caller uses 50, where every in-tree description either fits or truncates
    cleanly.
  Worked examples: `List(Choice(region-00..09), None).truncate(50)` →
  `List(Choice(("region-00", "region-01", "region-02", "region-03", "…")), None)`, rendering
  `{region-00|region-01|region-02|region-03|…}[ ...]` (49 characters: the item budget is 44, four values with the
  `…` render 43, a fifth would render 53). `Text("YYYY-MM-DD[ HH:MM:SS]").truncate(12)` → `Text("YYYY-MM-DD[…")`.
  `Choice(("a", "b")).truncate(2)` → `Choice(("…",))`. Widths are counted with `len` on the plain form.
- **Rationale:** The whole point of the tree for the widget hint is that a reader never sees half a value. The rules
  are the least that achieve it, need no width-aware rendering context, and return ordinary nodes so tests compare
  them by equality.
- **Evidence:** D-13; test engineer reviews (R-2, R-18); junior-developer second round (JD-016); user request
  ("smarter truncation and wrapping").
- **Behavior impact:** Changing only where D-13 applies (the widget help bar); nothing else truncates.
- **Rejected alternatives:**
  - Character-count cut with `…` (the first plan) — rejected because it cuts inside a value.
  - A hard guarantee of at most `width` characters — rejected because it is false below the minimal form.
  - Width-aware truncation using display width instead of `len` — deferred under YAGNI: every in-tree description is
    ASCII.
  - Taking the ellipsis from the theme's unicode setting — rejected: the plain form has no theme context.
- **Revisit criterion:** A description with wide or combining characters that the widget hint cuts wrongly.
- **Dissent (if any):** None.
- **Settles delta entry:** S-9.
- **Dependent decisions:** —
- **Referenced in plan:** Target State; Surface Delta (S-9); Change Units (Unit 1, Unit 6).

### D-25: Multiline rendering, and a plain prompt that puts a long description under the question

- **Question:** The plain, no-widget prompt wraps a long listing mid-value under the question today. How does a node
  render when the repr context asks for multiline output, and how does `ask` use it?
- **Decision:** `__colorized_str__` honours `ctx.multiline`. When it is false, every node renders on one line as in
  D-20. When it is true and `ctx.width` is set, a node whose single-line plain form is wider than `ctx.width` breaks
  as follows, mirroring how `ReprContext` lays out a list (an opening bracket, one item per line indented by two
  spaces per nesting level, a closing bracket on its own line):
  - `Choice`: `{` on the first line; each item on its own line, indented one level deeper than the brace, followed by
    ` |` on every line but the last; `}` on its own line at the brace's indent. Items render recursively at that
    deeper indent, so a nested `List` or `Tuple` that still does not fit breaks the same way. A `Choice` that fits
    stays on one line.
  - `List`: the item rendered by the same rule, with `[<delim>...]` appended to the item's last line.
  - `Tuple`: items rendered by the same rule, joined by the delimiter on the line where the previous item ends.
  - `Metavar` and `Text` never break; `Text` is left to the wrapper as today.
  Worked example, `Choice(region-00..09)` at width 30 in multiline mode:
  ```
  {
    region-00 |
    region-01 |
    region-02 |
    region-03 |
    region-04 |
    region-05 |
    region-06 |
    region-07 |
    region-08 |
    region-09
  }
  ```
  and `List(Choice(region-00..09), None)` renders the same block with `}[ ...]` as its last line.

  `yuio.io.ask`'s plain branch: it builds the inline form ` (<hint>)` with `str(node)` and, when the question line
  plus that inline form plus the default marker plus the colon fits `ctx.width`, prints the prompt as today. Otherwise
  it prints the question on its own line, then the hint rendered with `multiline=True` and `width = ctx.width - 2`,
  indented two spaces, and then a final prompt line carrying the prompt decoration, the default marker, and the
  colon as today. Worked example at width 40, `OneOf(Str(), ten regions)`, no default:
  ```
  > Where?
    {
      region-00 |
      region-01 |
      region-02 |
      region-03 |
      region-04 |
      region-05 |
      region-06 |
      region-07 |
      region-08 |
      region-09
    }
  > 
  ```
  With `default_interactive="region-00"` the last line is `> [region-00] `. A long `Text` hint (a long `WithMeta`
  label) that does not fit inline goes below the question the same way and wraps at spaces with the two-space indent.
- **Rationale:** The user asked for the multiline flag to be honoured so the plain prompt can format long
  descriptions with line breaks, and chose the one-value-per-line shape. Mirroring the repr context's container
  layout keeps the rule familiar: the same two-space indent and the same bracket placement. Putting the separator at
  line end mirrors the repr context's trailing comma.
- **Evidence:** `yuio/string.py:2378-2400` (`_flush_line`, two-space indent per level); the measured multiline repr of
  a list; `yuio/io.py:1860-1872`; `test_io.py` `test_a_listing_wider_than_the_terminal_wraps` (today's mid-value
  wrap); user input ("we should handle flag for multiline repr so non-widget ask() can format long descriptions with
  line breaks"; "Values one per line under the question (Recommended)").
- **Behavior impact:** Changing. A plain-prompt user with a listing wider than the line sees it one value per line
  under the question instead of wrapped mid-value in parentheses; short descriptions are unchanged. The user chose the
  shape with a preview.
- **Rejected alternatives:**
  - Wrap at bars and keep the parentheses — offered to the user with a preview; not chosen.
  - A leading `|` on continuation lines — rejected for the trailing separator that mirrors the repr context's trailing
    comma.
  - Breaking a `Metavar` or `Text` in multiline mode — rejected: a metavar is atomic, and the wrapper already handles
    free text.
- **Revisit criterion:** A report that the block is too tall for sets of fifty values or more at a plain prompt (then
  a column layout is the next step), or a second consumer of multiline rendering.
- **Dissent (if any):** None.
- **Settles delta entry:** S-9, S-1.
- **Dependent decisions:** D-23.
- **Referenced in plan:** Target State; Surface Delta (S-1, S-9); Behavior Changes; Change Units (Unit 1, Unit 7).
