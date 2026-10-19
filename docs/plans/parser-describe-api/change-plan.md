# Change Plan: Parser describe API

## Why This Change

The way a parser describes its expected input has grown to five methods plus a private sixth, and the sixth exists
because the public five could not answer a plain question: "list every value this parser accepts." That is friction the
user reported directly, in their own words: "we have describe, describe_or_def, describe_many, describe_value, and
recent implementation rolled _describe_choices... that feels like too many functions and at the same time too
restrictive of an API (why _describe_choices was needed?)" Of the six reason classes this is friction the user
reports. The request is recorded in [scope-boundary.md](artifacts/scope-boundary.md). The code agrees: the helper that
builds the private listing carries an `XXX` comment saying it should be handled by the existing describe methods
([C-5](artifacts/current-state-findings.md#c-5-_describe_choices-exists-because-describe-is-lossy-by-design-and-it-is-computed-from-options-rather-than-from-the-describe-family)).

After the first plan was presented the user added a second need: the description should be a small tree that each
surface renders, wraps, and truncates itself, so that the metavar colorizer in `cli.py` can go and a long listing is
never cut inside a value. The investigation that weighed that against using JSON schema as the tree is in
[structured-description-investigation.md](artifacts/structured-description-investigation.md); the user chose the tree,
and then asked for the tree to carry what `describe_or_def` carried, so that method and `describe_many` could go, for
`Desc.of` to understand the `<name>` spelling, for names that match yuio's own, and for multiline rendering at the
plain prompt.

Both halves of the request are answered. The public description surface is `describe()` and `describe_value()`
([D-2](artifacts/change-decision-log.md#d-2-two-public-methods-describe-always-returns-a-node-and-says-whether-a-prompt-may-skip-it-describe_or_def-and-describe_many-go)).

## What Changes, In One Paragraph

After this change, a parser describes its input with one method, `describe()`, which returns a small tree from a new
module, `yuio.desc`. The node knows whether a prompt may skip it: a metavar derived from a type name, a secret, or an
empty set is discardable, so prompts show nothing for them while CLI help still names the argument. CLI help renders
the tree colorized with each value in a no-wrap region, derives per-element metavars from its structure, and the
widget help bar gets a version truncated by whole values; the plain prompt puts a description that does not fit on
the line under the question, one value per line. The private listing channel, the helper that built it from widget
options, the catch-all that guarded it, the regex colorizer, the brace re-parser in `Union`, `describe_or_def`, and
`describe_many` are gone. To make one channel possible, `describe()` stops losing information in the four places
that forced a second one: `OneOf` lists every value with no length cutoff, a collection writes its item once,
`Secret` says nothing about its input, and a `WithMeta` label replaces the inner description everywhere
([D-1](artifacts/change-decision-log.md#d-1-one-description-channel-describe-answers-every-prompt-and-the-private-listing-goes),
[D-2](artifacts/change-decision-log.md#d-2-two-public-methods-describe-always-returns-a-node-and-says-whether-a-prompt-may-skip-it-describe_or_def-and-describe_many-go),
[D-20](artifacts/change-decision-log.md#d-20-yuiodesc-holds-the-description-tree-five-node-kinds-a-discard-flag-and-descof)).

## Current State

`Parser` declares four abstract description methods and one concrete private one. Leaf defaults live on `ValueParser`
and wrapper forwarding on `MappingParser`
([C-1](artifacts/current-state-findings.md#c-1-five-abstract-description-methods-on-parser-plus-a-private-sixth-defaults-live-on-valueparser-only)).
For every leaf parser the three input-description methods return one value under three names; only composites separate
them, because a collection names its item in `describe_many()` and the whole collection in the other two, and `Tuple`
returns one name per position
([C-2](artifacts/current-state-findings.md#c-2-describe-describe_or_def-and-describe_many-carry-one-value-for-every-leaf-only-composites-separate-them)).
`describe()` returning `None` is the signal that a prompt has nothing to show; `describe_or_def()` turns that `None`
into the class name for CLI help.

The private listing channel exists because `describe()` is lossy. `OneOf` writes its description body twice and gives
up past 80 characters, with two fallbacks that disagree
([C-3](artifacts/current-state-findings.md#c-3-oneof-writes-its-description-body-twice-with-an-80-character-cutoff-and-the-two-fallbacks-differ)).
A collection repeats its item. `WithMeta` lets its label win. `Secret` claims to hide its values and then forwards to
the inner parser, so a short fixed set under `Secret` prints its values in CLI help and at a plain prompt
([C-9](artifacts/current-state-findings.md#c-9-secrets-_describe_choices-override-is-bypassed-for-short-lists-the-values-show-in-the-plain-prompt-and-in-cli-help)).
So the plain prompt asks a second question. It is built from `options()` display text rather than from the describe
family. That runs user `Map` callbacks whose results it never reads, so it is wrapped in `except Exception`
([C-5](artifacts/current-state-findings.md#c-5-_describe_choices-exists-because-describe-is-lossy-by-design-and-it-is-computed-from-options-rather-than-from-the-describe-family),
[C-10](artifacts/current-state-findings.md#c-10-exception-handling-differs-per-method-and-per-caller)).

Every consumer of the string recovers structure by parsing it or cannot recover it at all. The metavar colorizer in
`cli.py` splits on a punctuation regex; `Union` strips braces back off each member
([C-4](artifacts/current-state-findings.md#c-4-the-join-with--wrap-in-braces-when-more-than-one-rule-is-written-five-times-and-union-parses-it-back)).
Nothing stops a line wrap inside a value. The widget help bar drops an entry that does not fit, and the plain prompt
wraps a long listing mid-value. An empty choice set describes itself as `""`, which CLI help renders as `<argument>`
([C-8](artifacts/current-state-findings.md#c-8-the-guaranteed-non-empty-contract-of-describe_or_def-is-violated-by-empty-choice-sets-and-or-fall-throughs-hide-it)).
The docstrings assign each method one surface, and the callers use them elsewhere
([C-12](artifacts/current-state-findings.md#c-12-docstrings-assign-each-method-one-surface-and-the-code-uses-them-elsewhere)).

What pins today's behavior: `test_parse.py` asserts the three input methods as a trio per parser class, and
`test_io.py` pins the exact plain-prompt strings. No golden file pins rendered CLI help
([C-11](artifacts/current-state-findings.md#c-11-tests-pin-the-trio-per-parser-and-the-plain-prompt-listing-format-no-golden-file-pins-cli-help)).

## Target State

A parser answers two questions.

- **"What can the user type?"** is `describe() -> yuio.desc.Desc`. Always a node. A parser with a fixed set of
  accepted values lists them all in a `Choice`; nothing in a parser truncates it. The node says whether a prompt may
  skip it: a metavar derived from the type name, `Secret`'s `<secret>`, and an empty set are discardable; a custom
  metavar such as `<commit>`, a label, a list, a tuple, and a non-empty choice are not. That is today's rule, carried
  by the node instead of by `None`. CLI help shows every node; the widget help bar and the plain prompt skip
  discardable ones.
- **"How is this value written?"** is `describe_value(value) -> str`, raising `TypeError` for a value of a foreign
  type. Unchanged.

`describe_or_def` and `describe_many` do not exist. The CLI name of an argument is `describe()`; the per-element name
of a many-valued option is derived in `cli.py` from the node's structure. `options()` stays, read by widgets,
completers, and `Union.options()` only. No description is derived from it
([D-1](artifacts/change-decision-log.md#d-1-one-description-channel-describe-answers-every-prompt-and-the-private-listing-goes),
[D-2](artifacts/change-decision-log.md#d-2-two-public-methods-describe-always-returns-a-node-and-says-whether-a-prompt-may-skip-it-describe_or_def-and-describe_many-go)).

The defaults stay where they are. `ValueParser.describe()` returns a discardable `Metavar` of the dash-cased class
name, and `MappingParser.describe()` forwards to `_inner`, so a `ValueParser` leaf author overrides `describe()` and
`describe_value()` only, and a wrapper overrides nothing unless it renames (`WithMeta`), hides (`Secret`), narrows
(`OneOf`), or composes (`CollectionParser`, `Tuple`).

### The contracts every part agrees on

The `Parser` surface that `cli.py`, `io.py`, `git.py`, and third-party parsers implement or call:

```python
class Parser(PartialParser, _t.Generic[T_co]):
    @abc.abstractmethod
    def describe(self) -> yuio.desc.Desc: ...
    @abc.abstractmethod
    def describe_value(self, value: object, /) -> str: ...
```

The description tree, in the new module `yuio.desc`
([D-20](artifacts/change-decision-log.md#d-20-yuiodesc-holds-the-description-tree-five-node-kinds-a-discard-flag-and-descof)):

```python
class Desc(abc.ABC):
    __slots__ = ()
    def __str__(self) -> str: ...                                   # plain single-line form
    def __colorized_str__(self, ctx: yuio.string.ReprContext, /) -> yuio.string.ColorizedString: ...
    def truncate(self, width: int, /) -> Desc: ...
    def is_discardable(self) -> bool: ...
    @staticmethod
    def of(value: str | Desc, /) -> Desc: ...     # "<name>" -> Metavar("name"); other str -> Text; a node as is

class Metavar(Desc):   name: str; discardable: bool = False          # <name>
class Text(Desc):      text: str                                     # free text
class Choice(Desc):    items: tuple[str | Desc, ...]                 # str items are literal values; nested Choice
                                                                     # flattens at construction; empty is discardable
class List(Desc):      item: Desc; delimiter: str | None             # item[d...]
class Tuple(Desc):     items: tuple[Desc, ...]; delimiter: str       # <int> <str>
```

| Node | Plain form | Discardable |
|---|---|---|
| `Metavar("int", discardable=True)` (the `ValueParser` default) | `<int>` | yes |
| `Metavar("commit")`, `Desc.of("<shell>")` | `<commit>`, `<shell>` | no |
| `Text("a region")`, `Desc.of("a region")` | `a region` | no |
| `Choice(())`, `Choice(("a",))`, `Choice(("a", "b"))` | `{}`, `a`, `{a\|b}` | yes, no, no |
| `Choice((Metavar("int"), "a", "b", Metavar("str")))` | `{<int>\|a\|b\|<str>}` | no |
| `Choice((Choice(("a", "b")), Metavar("str")))` | `{a\|b\|<str>}` (flattened at construction) | no |
| `Choice((Choice(()), Metavar("str")))` | `<str>` (one item left renders bare) | no |
| `Choice((List(Choice(("a", "b")), None), Metavar("str")))` | `{{a\|b}[ ...]\|<str>}` (a `List` is not flattened) | no |
| `List(Choice(("a", "b", "c")), ",")`, `List(Metavar("int"), None)` | `{a\|b\|c}[,...]`, `<int>[ ...]` | no |
| `Tuple((Metavar("int"), Metavar("str")), " ")`, `Tuple((Metavar("int"),), " ")` | `<int> <str>`, `<int>` | no |

Single-line colorized form: a `Metavar` is one token in `hl/metavar:sh-usage`, brackets included, in a no-wrap
region; a literal `Choice` value is one token in `hl/metavar:sh-usage` in a no-wrap region; braces, bars, list
brackets, the `...`, and delimiters take `hl/punct:sh-usage`; `Text` keeps the punctuation split the deleted
`_format_metavar` applied and has no no-wrap region. A wrap inside a node can only fall at a bar, a delimiter, a
space between tokens, or inside `Text`.

Multiline colorized form, when the repr context's `multiline` flag is set and the node is wider than its width
([D-25](artifacts/change-decision-log.md#d-25-multiline-rendering-and-a-plain-prompt-that-puts-a-long-description-under-the-question)):
a `Choice` opens with `{`, puts each item on its own line one level deeper with ` |` on every line but the last, and
closes with `}` at the brace's indent; a `List` appends `[<delim>...]` to its item's last line; a `Tuple` joins items
on the line where the previous one ends; `Metavar` and `Text` never break. The indent unit is two spaces, as in the
repr context's list layout.

```
{
  region-00 |
  region-01 |
  region-09
}
```

What accepts a node: `%s` formatting, `ReprContext.str`, and anything that dispatches on `__colorized_str__`.
`ColorizedString +=` does not, so every `+=` site uses `str(node)` or a rendered string.

Truncation ([D-22](artifacts/change-decision-log.md#d-22-truncation-keeps-whole-values-and-the-structure-around-them)):
a node that fits is returned as is; `Choice` and `Tuple` keep the longest prefix of items that fits with a trailing
`…` item; `List` keeps its tail whole and truncates the item; a `Metavar` or `Text` that does not fit becomes
`Text(plain[:width - 1] + "…")`. `List(Choice(region-00..09), None).truncate(50)` renders
`{region-00|region-01|region-02|region-03|…}[ ...]`. The rules are best effort below the minimal form; the one caller
uses 50.

CLI plumbing ([D-21](artifacts/change-decision-log.md#d-21-cli-metavars-carry-nodes-per-element-metavars-are-derived-from-the-node-and-_format_metavar-goes)):

```python
class Option:
    metavar: str | Desc | tuple[str | Desc, ...]
    def nth_metavar(self, n: int) -> Desc: ...     # "" and () checked raw -> Metavar("argument"); else Desc.of(entry)

def _element_metavars(desc: Desc, nargs: str | int) -> Desc | tuple[Desc, ...]:
    # "+" / "*": a List node's item, else the node.  An int: a Tuple node's items, else the node.
```

`ParseOneOption` stores `parser.describe()`; `ParseManyOption` and `CollectOption` store
`_element_metavars(parser.describe(), parser.get_nargs())`: `List(Int())` → `<int>`, `Dict(Str(), Int())` →
`<str>:<int>`, `Tuple(Int(), Str())` → two nodes, `WithMeta(Tuple(...), desc="desc")` → `desc`. Colorized consumers,
calling `ctx.str(node)`: `Option.format_metavar`, `_HelpArg`, the subcommand metavar in usage (through
`Desc.of(Command.metavar)`), and the `--help=all` alias line. Plain consumers, calling `str(...)`: `Argument.metavar`
(stays `str`), `_make_flag`, the `JoinStr` and `<c ...>%s</c>` error messages, `Union._make_error`, and the completion
serializer, whose annotations widen while `dump` keeps `str(m)`.

Which form each surface uses ([D-23](artifacts/change-decision-log.md#trivial-decisions)): CLI help, usage, and the
alias line render colorized single-line; the plain prompt renders inline as `str(node)` when it fits and multiline
under the question otherwise; the widget help bar receives `str(node.truncate(50))` computed in `ask`; completion
specs and `Union` completer labels use `str(node)`. `ask` skips a discardable node on both branches. No node is ever
tested for truthiness: `nth_metavar` checks the raw value.

The plain-prompt layout ([D-25](artifacts/change-decision-log.md#d-25-multiline-rendering-and-a-plain-prompt-that-puts-a-long-description-under-the-question)):
when the question, the inline ` (<hint>)`, the default marker, and the colon fit the width, the prompt is as today.
Otherwise the question stands alone, the hint renders multiline at the width minus two, indented two spaces, and a
final line carries the prompt decoration, the default marker, and the colon. At width 40 with ten regions and no
default:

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

The invariant "`str(parser.describe())` is non-empty for every in-tree parser, and `is_discardable()` is true exactly
for type-derived metavars, `Secret`, and empty sets" is pinned by one parametrized test
([D-18](artifacts/change-decision-log.md#trivial-decisions)).

In the table, "choice list" means the widget draws its options itself from `options()` and never shows the hint; the
help bar is shown only by text-input widgets.

| Parser | CLI help metavar | Widget | Plain-prompt hint |
|---|---|---|---|
| `Str()` | `<str>` | help bar: none | none |
| `Seconds()`, git `CommitParser` | `<seconds>`, `<commit>` | help bar: `<seconds>`, `<commit>` | `<seconds>`, `<commit>` (as today) |
| `Bool()` | `{yes\|no}` | choice list | `{yes\|no}` |
| `Enum` with a, b, c | `{a\|b\|c}` | choice list | `{a\|b\|c}` |
| `OneOf(Str(), region-00..09)` | `{region-00\|...\|region-09}` | choice list | one value per line under the question |
| `List(OneOf(Str(), region-00..09))` | element `<str>`; alias line `'{region-00\|...\|region-09}[ ...]'` | help bar: `{region-00\|region-01\|region-02\|region-03\|…}[ ...]` | one value per line, `}[ ...]` last |
| `List(Enum)` | element `{a\|b\|c}`; alias line `'{a\|b\|c}[ ...]'` | help bar: `{a\|b\|c}[ ...]` | `{a\|b\|c}[ ...]` |
| `Tuple(Int(), Str())` | `<int> <str>` (metavar: two nodes) | help bar: `<int> <str>` | `<int> <str>` |
| `Secret(OneOf(Str(), ["a", "b"]))` | `<secret>` | help bar: none | none |
| `WithMeta(Literal("a", "b"), desc="a region")` | `a region` | choice list | `a region` |
| `ty.PosTimeDelta` | `HH:MM:SS` | help bar: `HH:MM:SS` | `HH:MM:SS` |
| `Set(OneOf(Literal("a", "b"), []))`, empty `Enum`, `Literal()` | element `{}` / `{}`; alias line `'{}[ ...]'` | help bar: `{}[ ...]` / none | `{}[ ...]` / none |
| `Union(Int(), Enum)` | `{<int>\|a\|b\|c}` | help bar: `{<int>\|a\|b\|c}` | `{<int>\|a\|b\|c}` |
| `Union(OneOf(Literal("a", "b"), []), Str())` | `<str>` | help bar: none | none |

An ordinary collection field becomes a many-valued option, so its row and usage line show the item name, and the
whole-collection form appears on the `--help=all` alias line. `yuio.io.ask` fills a missing `input_description` with
one call to `describe()` for both the widget and the plain-prompt branch
([D-11](artifacts/change-decision-log.md#trivial-decisions)).

The error contract: `describe()` may raise whatever `describe_value` raises on the values it formats, and nothing
else; node construction, rendering, and truncation never raise, and composites wrap their children with `Desc.of`.
`describe_value` raises `TypeError` for a foreign value; the two `TypeError` fallbacks in `io.py` and `cli.py` stay
([D-10](artifacts/change-decision-log.md#d-10-the-error-contract-of-the-family-is-unchanged-apart-from-the-removed-catch-all)).

## Surface Delta

### S-1: The module `yuio.desc` (`Desc`, `Metavar`, `Text`, `Choice`, `List`, `Tuple`) — Added

**Target state.** A new module holds the base and five frozen dataclasses. Each renders a plain form through
`__str__`, a colorized form through `__colorized_str__` that honours the repr context's `multiline` flag, truncates
through `truncate(width)`, and answers `is_discardable()`. `Choice` flattens nested choices at construction.
`Desc.of` turns `"<name>"` into a `Metavar` and any other string into `Text`. The nodes are the return type of
`describe()` and the type `cli.py` stores as a metavar. The module is listed in the API docs.

**Behavior.** Changing for CLI help readers at narrow widths: a value never breaks across lines, because each metavar
and choice value is a no-wrap region. Plain single-line text at every surface is unchanged. Settled by the user's
re-planning and naming answers.

**Why.** Every consumer re-parses the string or cannot recover its structure
([C-4](artifacts/current-state-findings.md#c-4-the-join-with--wrap-in-braces-when-more-than-one-rule-is-written-five-times-and-union-parses-it-back));
the user asked for a tree that renders, wraps, and truncates on its own, with yuio's own names.

**Decision.** [D-20](artifacts/change-decision-log.md#d-20-yuiodesc-holds-the-description-tree-five-node-kinds-a-discard-flag-and-descof),
[D-25](artifacts/change-decision-log.md#d-25-multiline-rendering-and-a-plain-prompt-that-puts-a-long-description-under-the-question)

### S-2: `Parser.describe` — Re-scoped

**Target state.** `describe()` returns `yuio.desc.Desc`, never `None`, and is the sole answer to "what can the user
type" for CLI help, the widget help bar, and the plain prompt. `ValueParser.describe()` returns
`Metavar(dash-cased class name, discardable=True)`; `MappingParser.describe()` forwards to `_inner`. The docstring
says which nodes a prompt skips.

**Behavior.** Changing, through S-4 to S-7, each settled on its own entry. For every other in-tree parser the plain
form of `describe()` is byte-identical to today's `describe()` or, where that was `None`, to today's
`describe_or_def()`, and prompts skip exactly the parsers whose `describe()` returns `None` today.

**Why.** One method can serve both surfaces once the node carries the "nothing to show" signal
([C-1](artifacts/current-state-findings.md#c-1-five-abstract-description-methods-on-parser-plus-a-private-sixth-defaults-live-on-valueparser-only),
[C-12](artifacts/current-state-findings.md#c-12-docstrings-assign-each-method-one-surface-and-the-code-uses-them-elsewhere)).

**Depends on.** S-1.

**Decision.** [D-2](artifacts/change-decision-log.md#d-2-two-public-methods-describe-always-returns-a-node-and-says-whether-a-prompt-may-skip-it-describe_or_def-and-describe_many-go),
[D-1](artifacts/change-decision-log.md#d-1-one-description-channel-describe-answers-every-prompt-and-the-private-listing-goes),
[D-9](artifacts/change-decision-log.md#trivial-decisions)

### S-3: `Parser.describe_or_def` and `Parser.describe_many` — Removed

**Target state.** Neither method exists on `Parser` or any parser. The CLI name of an argument is `describe()`. The
per-element name of a many-valued option is derived in `cli.py` from the node: a `List` node's item for `+` and `*`,
a `Tuple` node's items for a fixed count, the node itself otherwise.

**Behavior.** Preserving for every in-tree parser: every pinned `describe_or_def` and `describe_many` value equals
the derived one. One edge: `OneOf` over a collection as a many-valued option gets the value list as its per-element
name instead of the inner item name; nothing in the repo does this.

**Why.** The user asked for fewer methods; the tree carries both answers
([C-2](artifacts/current-state-findings.md#c-2-describe-describe_or_def-and-describe_many-carry-one-value-for-every-leaf-only-composites-separate-them),
[C-7](artifacts/current-state-findings.md#c-7-the-describe_many-tuple-form-is-produced-only-by-tuple-consumed-by-nth_metavar-and-collapsed-by-withmeta)).

**Depends on.** S-1, S-10.

**Migration.** A parser that overrode `describe_or_def` returns that node from `describe()`; one that overrode
`describe_many` builds a `List` or `Tuple` node so the CLI can derive it.

**Decision.** [D-2](artifacts/change-decision-log.md#d-2-two-public-methods-describe-always-returns-a-node-and-says-whether-a-prompt-may-skip-it-describe_or_def-and-describe_many-go),
[D-21](artifacts/change-decision-log.md#d-21-cli-metavars-carry-nodes-per-element-metavars-are-derived-from-the-node-and-_format_metavar-goes)

### S-4: `OneOf.describe` and the fixed-set constructions — Re-scoped

**Target state.** `OneOf.describe()` returns a `Choice` over every allowed value with no length limit; `_EnumBase`,
`Path` with extensions, and `Union` build `Choice` nodes directly. An empty fixed set is `Choice(())`: `{}` in CLI
help, nothing at a prompt. `Union` over an emptied member renders the other members.

**Behavior.** Changing. A CLI help reader sees the full value list for a long `OneOf` in the option row, the usage
line, the `--help=all` alias line, and the "Missing required positional" error, where today they see the inner
parser's name. `Union` parse errors print it in their "Trying as" line, and `Union` completer group labels and shell
completion specs carry it. Every empty fixed set shows `{}` where today it shows `<argument>`, and a union over an
emptied member shows the other member bare instead of `{|<str>}`. Settled by the user on Q1 and on the third-revision
empty-set question.

**Why.** The cutoff is what made the plain prompt need a second channel, and `OneOf` was the only parser with one
([C-3](artifacts/current-state-findings.md#c-3-oneof-writes-its-description-body-twice-with-an-80-character-cutoff-and-the-two-fallbacks-differ),
[C-8](artifacts/current-state-findings.md#c-8-the-guaranteed-non-empty-contract-of-describe_or_def-is-violated-by-empty-choice-sets-and-or-fall-throughs-hide-it)).

**Depends on.** S-1, S-6, S-9.

**Decision.** [D-4](artifacts/change-decision-log.md#d-4-oneof-lists-every-value-with-no-cutoff-an-empty-set-describes-as-),
[D-16](artifacts/change-decision-log.md#d-16-superseded-by-d-20),
[D-19](artifacts/change-decision-log.md#d-19-every-empty-fixed-set-describes-as--and-is-discardable)

### S-5: `CollectionParser.describe` and `Tuple.describe` — Re-scoped

**Target state.** A collection describes itself as `yuio.desc.List(item, delimiter)`: the item's description followed
by `[<delim>...]`, with a space when there is no delimiter. The `Tuple` parser describes itself as
`yuio.desc.Tuple(children, delimiter)`.

**Behavior.** Changing. The `--help=all` alias line, the metavar of an option that takes a whole collection as one
value, the widget help bar, and a `Union` member that is a collection show the short form instead of
`<item>[<delim><item>[<delim>...]]`. An ordinary collection option's row and usage line show the item name and do not
change. Settled by the user on Q3.

**Why.** One form for every surface; the short form never repeats a fixed-set listing
([C-5](artifacts/current-state-findings.md#c-5-_describe_choices-exists-because-describe-is-lossy-by-design-and-it-is-computed-from-options-rather-than-from-the-describe-family)).

**Depends on.** S-1.

**Decision.** [D-7](artifacts/change-decision-log.md#d-7-a-collection-describes-its-item-once-itemdelim)

### S-6: `Secret.describe` — Re-scoped

**Target state.** `Secret.describe()` returns `Metavar("secret", discardable=True)`: `<secret>` in CLI help, nothing
at a prompt. `List(Secret(Str()))` renders `<secret>[ ...]`. A program that wants a specific CLI name wraps the
secret: `WithMeta(Secret(Int()), desc="<pin>")`.

**Behavior.** Changing. CLI help shows `<secret>` where today it shows the inner name such as `<str>` or `{a|b}`; a
plain prompt over a short secret fixed set shows no hint; `Union` errors and completion specs carry `<secret>`.
Settled by the user on Q4.

**Why.** The values of a short secret fixed set leak today
([C-9](artifacts/current-state-findings.md#c-9-secrets-_describe_choices-override-is-bypassed-for-short-lists-the-values-show-in-the-plain-prompt-and-in-cli-help)).

**Depends on.** S-1.

**Decision.** [D-5](artifacts/change-decision-log.md#d-5-secret-says-nothing-about-its-input-on-every-surface)

### S-7: `WithMeta` description contract — Re-scoped

**Target state.** `desc` replaces the inner parser's description at every surface. `WithMeta.describe()` returns
`Desc.of(desc)` when a label is set and forwards otherwise, so a `<name>` label is a custom metavar that prompts show
and any other label is text. A selection widget still lists its options because it builds them from `options()`. The
docstring says so and names the two ways to get the values back at a plain prompt.

**Behavior.** Changing. A plain prompt over `WithMeta(Literal("us-east", "eu-west"), desc="a region")` shows
`(a region)` where today it shows `({us-east|eu-west})`. That text has never shipped. A label shaped like `{x|y}`
inside a `Union` is no longer brace-stripped. Settled by the user on Q2.

**Why.** With one channel the label and the listing cannot both win, and both in-tree uses of `desc` need the label
([C-5](artifacts/current-state-findings.md#c-5-_describe_choices-exists-because-describe-is-lossy-by-design-and-it-is-computed-from-options-rather-than-from-the-describe-family),
[C-11](artifacts/current-state-findings.md#c-11-tests-pin-the-trio-per-parser-and-the-plain-prompt-listing-format-no-golden-file-pins-cli-help)).

**Depends on.** S-1.

**Decision.** [D-6](artifacts/change-decision-log.md#d-6-a-withmeta-label-replaces-the-inner-description-everywhere-fixed-sets-included)

### S-8: `Parser._describe_choices` and `yuio.parse._describe_options` — Removed

**Target state.** No `_describe_choices` exists on `Parser`, `MappingParser`, `Secret`, or `CollectionParser`, and
`_describe_options` does not exist. Listing accepted values is `describe()`'s responsibility (S-2). Nothing derives a
description from `options()`.

**Behavior.** Changing for one observer: a third-party parser that lists choices by overriding `options()` alone no
longer gets a listing at a plain prompt. The boundary's direction of travel covers this. In the repo the only such
parser is the `Zones` class in `test_io.py`; its test is deleted
([D-12](artifacts/change-decision-log.md#trivial-decisions)).

**Why.** The channel's reason to exist is gone once S-4 through S-7 land
([C-5](artifacts/current-state-findings.md#c-5-_describe_choices-exists-because-describe-is-lossy-by-design-and-it-is-computed-from-options-rather-than-from-the-describe-family),
[C-14](artifacts/current-state-findings.md#c-14-_describe_choices-is-private-by-name-and-a-cross-module-cross-instance-contract-in-practice)).

**Depends on.** S-4, S-5, S-6, S-7.

**Decision.** [D-1](artifacts/change-decision-log.md#d-1-one-description-channel-describe-answers-every-prompt-and-the-private-listing-goes)

### S-9: `yuio.io.ask` hint resolution and plain-prompt layout — Re-scoped

**Target state.** When the caller passes no `input_description`, `ask` calls `parser.describe()` once. A discardable
node gives no hint on either branch. Otherwise the widget branch passes `str(node.truncate(50))` to `parser.widget`,
whose parameter stays `str | None`, and the plain branch prints the hint inline when it fits or under the question
one value per line when it does not. A caller-supplied string is passed through untouched and never truncated.
`_try_describe_choices` does not exist.

**Behavior.** Changing, through S-4, S-6, S-7, and S-8, and on its own for long descriptions: a plain-prompt user
with a listing wider than the line sees it one value per line under the question instead of wrapped mid-value; the
widget help bar gets a truncated hint. Every other plain-prompt string pinned in `test_io.py` is unchanged. Settled by
the user on Q2, review Q2, and the multiline question.

**Why.** One question, one call, one place that knows where the hint came from, and the multiline flag the user asked
to be followed
([C-6](artifacts/current-state-findings.md#c-6-callers-ask-five-distinct-questions-through-four-public-names-and-one-private-one),
[C-10](artifacts/current-state-findings.md#c-10-exception-handling-differs-per-method-and-per-caller)).

**Depends on.** S-1, S-8.

**Decision.** [D-11](artifacts/change-decision-log.md#trivial-decisions),
[D-13](artifacts/change-decision-log.md#d-13-ask-truncates-the-hint-it-derived-for-the-widget-help-bar-to-fifty-characters-by-whole-values),
[D-23](artifacts/change-decision-log.md#trivial-decisions),
[D-25](artifacts/change-decision-log.md#d-25-multiline-rendering-and-a-plain-prompt-that-puts-a-long-description-under-the-question)

### S-10: `Option.metavar`, `Option.nth_metavar`, `cli._format_metavar`, and the metavar consumers — Re-scoped

**Target state.** `Option.metavar` is `str | Desc | tuple[str | Desc, ...]`; parser-built options store nodes, and
users may still pass strings, which `Desc.of` turns into a `Metavar` for the `<name>` spelling or `Text` otherwise.
`nth_metavar(n)` returns a `Desc`, checking the raw value for `""` or `()` first. `ParseManyOption` and
`CollectOption` derive per-element metavars with `_element_metavars`. `_format_metavar` does not exist.
`Option.format_metavar`, `_HelpArg`, the subcommand metavar, usage, and the `--help=all` alias line render nodes with
`ctx.str(node)`. `Argument.metavar` stays `str`; `_make_flag`, the error messages, `Union._make_error`, and the
completion serializer use the plain form, with the serializer's annotations widened.

**Behavior.** Preserving for every string metavar, which renders through `Metavar` or `Text` exactly as the regex
rendered it, and for every error message. Changing on the alias line: the quoted value takes metavar and punctuation
colors instead of the string color and wraps at bars. The no-wrap change for parser-built nodes in rows and usage is
S-1's.

**Why.** The regex colorizer re-derives structure the node already has; the user asked for it to go; the alias line
is where the UX review saw a value break in two.

**Depends on.** S-1.

**Decision.** [D-21](artifacts/change-decision-log.md#d-21-cli-metavars-carry-nodes-per-element-metavars-are-derived-from-the-node-and-_format_metavar-goes)

## Behavior Changes

Nine changes are visible to people who never read the code. The user decided each one.

- **Long fixed sets appear in full in CLI help (S-4).** An option whose value must be one of ten region names shows
  `--region {region-00|...|region-09}` instead of `--region <str>`, in its row, in usage, on the `--help=all` alias
  line, in the "Missing required positional" error, in `Union` parse errors, in completer group labels, and in shell
  completion specs. Decision: remove the cutoff.
- **Every empty fixed set shows `{}` in help (S-4).** An empty `OneOf`, an `Enum` with no members, `Literal()`, or
  `Path(extensions=[])` shows `{}` instead of `<argument>`; a union over an emptied member shows the other member
  bare. Prompts stay silent. Nothing in the repo can build these. Decision: `{}` for every empty fixed set, replacing
  the earlier class-name answer.
- **Collections write their item once (S-5).** The `--help=all` alias line shows `--tags='<str>[,...]'` instead of
  `--tags='<str>[,<str>[,...]]'`; an option that takes a whole collection as one value, the widget help bar, and
  collection members of a `Union` show the same short form. An ordinary collection option's row is unchanged.
  Decision: item once.
- **Secrets describe nothing (S-6).** `--token <secret>` instead of `--token <str>`; a prompt over a secret fixed set
  shows no hint instead of listing the values; `Union` errors and completion specs carry `<secret>`. Decision:
  `<secret>` for every secret.
- **A WithMeta label wins at plain prompts (S-7, S-9).** `> Where? (a region) ` instead of
  `> Where? ({us-east|eu-west}) `. A wrong answer still gets an error listing the values. Nothing released shows the
  old text. Decision: the label wins everywhere.
- **The widget help bar truncates a long hint by whole values (S-9).**
  `{region-00|region-01|region-02|region-03|…}[ ...]` beside `f1 help` instead of `<str>[ <str>[ ...]]`. A description
  the caller supplies is never truncated. Decision: cut the hint at the display, with the tree's truncation.
- **A long description at a plain prompt goes under the question, one value per line (S-9).** Instead of
  `> Where? (` followed by a listing wrapped mid-value, the question stands alone, the values follow one per line with
  a trailing bar, and the prompt repeats on its own line. Short descriptions are unchanged. Decision: values one per
  line under the question.
- **Values never break across lines in CLI help (S-1, S-10).** At a width that forced `us-west-2` onto two lines, the
  wrap now falls at the bar before it, in option rows, usage, and the alias line. Decision: the user's re-planning
  request.
- **The alias line colors its value by node kind (S-10).** `--region='{a|b}'` under `--help=all` shows the braces in
  the punctuation color and the values in the metavar color instead of the whole quoted text in the string color;
  the `:` and `-` delimiters of `Dict` and `Tuple` take the punctuation color everywhere. Cosmetic. Decision: the
  user's request that the metavar render as a colorized string from the tree.

Prompts for `Seconds`, the git ref parsers, and a `WithMeta(desc="<commit>")` label keep showing their custom metavar,
as today; only a type-derived metavar is skipped. That rule is the user's: "bare <type> is discardable, custom metavar
is not; same behavior as today".

Changes visible only to a third-party parser author (S-2, S-3, S-8): `describe()` returns a node and never `None`,
`describe_or_def` and `describe_many` are gone, and a parser that lists choices by overriding `options()` alone must
override `describe()` instead. A string-returning override keeps working at runtime through `Desc.of` at every
consumer and composite. A label shaped like `{x|y}` inside a `Union` is no longer brace-stripped. The boundary's
direction of travel ("free to change, no shims") settled these; the removal of the two methods is the user's own
request.

## Change Units

Seven units, in order. Each leaves `poe test`, `poe lint`, and `tox -e type-pyright` green on its own; the builder
runs all three after each one. `Secret` lands before the `OneOf` cutoff goes, because between the two a secret over a
long fixed set would list its values at a plain prompt and the existing secret test would fail
([D-14](artifacts/change-decision-log.md#trivial-decisions)).

### Unit 1: The module `yuio.desc`

**What it does.** Adds `yuio/desc.py` with the base and five node kinds, `Desc.of`, `is_discardable`, `truncate`,
single-line and multiline colorized rendering, and the module's API docs page. Nothing imports it yet.

Node tests, one parametrized test each where rows fit: plain form and `is_discardable` over every row of the node
table; flattening of nested `Choice` including one that keeps a `List` member braced; `Desc.of("<x>") ==
Metavar("x")`, `Desc.of("x") == Text("x")`, `Desc.of("") == Text("")`, and `Desc.of(node) is node`; colorized span
colors per token kind plus `str(ctx.str(node)) == str(node)` in single-line mode; a wrap at a width that breaks a
hyphenated value only at a bar, with `Text` still breakable; `Text` parity against the deleted regex for
`"YYYY-MM-DD[ HH:MM:SS]"` with the old spans hard-coded; every truncation rule of D-22 including the 49-character
worked example, `Choice(("a", "b")).truncate(2)`, a cut `Metavar`, and a node returned unchanged at exactly its
width; multiline rendering of the ten-region `Choice` and `List` at width 30, and of a `Choice` that fits (one line).

**Delta entries.** S-1.

**How you know it worked.** The new tests pass; the existing suite is untouched because nothing uses the module yet.
`poe doc` builds with the new page.

### Unit 2: The CLI and `ask` accept nodes

**What it does.** Widens `Option.metavar`, makes `nth_metavar` return a node (raw emptiness check first), deletes
`_format_metavar`, and renders nodes in `Option.format_metavar`, `_HelpArg`, the subcommand metavar, usage, and the
alias line; switches `Argument.metavar`, `_make_flag`, the error messages, and the completion serializer to the plain
form, widening the serializer's annotations. Adds `_element_metavars` with its `test_cli.py` tests and makes
`ParseManyOption` and `CollectOption` use it on `Desc.of(parser.describe_many())` for now. Makes `ask` and
`Union.completer` pass whatever `describe()` returns through `Desc.of` and `str()` on both branches (no discard
check, no truncation, no multiline yet). Parsers still return strings.

It also adds `nth_metavar` tests for `""`, `()`,
`("", "<x>")`, and `Text("")`, and a `Text` parity test for `"<n>"` through `format_metavar` (which is now
`Metavar("n")`).

**Delta entries.** S-10.

**Ordering constraint.** After Unit 1.

**How you know it worked.** Every existing test passes unchanged. That check is weaker than it sounds: no existing
test renders a string metavar or pins an error message's metavar, which is why the parity and `nth_metavar` tests
exist. The fish completer golden file (`test/regression_data/completers/test_fish.yml`, lines 453-464) carries
`Union.completer` labels `{option_1|option_2|other_option}` and passes unchanged.

### Unit 3: Parsers return nodes from one method

**What it does.** Converts every `describe` override in `parse.py`, `git.py`, and `config.py` to return a node,
keeping today's plain text: `Bool` → `Choice`, `_EnumBase` and `Path` → `Choice`, the date and time parsers → `Text`,
`Seconds` and the git ref parsers → a non-discardable `Metavar`, the `Tuple` parser → `yuio.desc.Tuple`, `Union` →
`Choice` of children (deleting `strip_curly_brackets`), `WithMeta` → `Desc.of(desc)`, `ValueParser` default →
`Metavar(dash-cased class name, discardable=True)`, `MappingParser` forwarding. `OneOf` keeps its cutoff for now:
under it a `Choice`, over it the inner node. `CollectionParser` keeps the long form for now by building it as `Text`.
Composites wrap each child with `Desc.of`. Deletes `describe_or_def` and `describe_many` from `Parser` and every
override; `ParseOneOption` stores `describe()` and the many-valued options derive from it. `ask` and `Union.completer`
skip a discardable node.

It also deletes the `describe_or_def` and `describe_many` lines of every trio in `test_parse.py`,
`test_git.py`, and `test_config.py` and converts the `describe` lines to `str(parser.describe())`; where a trio's
`describe()` was `None` the assertion becomes `is_discardable()` plus the plain form. Adds the invariant test, the
`Seconds` and short-`OneOf` pins, `str(Union(OneOf(Str(), ["a", "b"]), Int()).describe()) == "{a|b|<int>}"`, and
`OneOf(Str(), ["a", "b"]).describe() == Choice(("a", "b"))`.

**Delta entries.** S-2, S-3, S-4 (the empty `Enum`, `Literal`, `Path` constructions only).

**Ordering constraint.** After Unit 2.

**How you know it worked.** Every description assertion passes with the same text. The per-element tests in
`test_cli.py` pass against real parsers (`List(Int())`, `Dict`, `Tuple`, `WithMeta(Tuple)`). `test_io.py` is
unchanged: every prompt string is the same, the `Union` flatten test `({us-east|eu-west|<str>})` passes through
`Choice`, the empty-`OneOf` prompt still shows no hint because the node is discardable, and the prompts for
`Str`/`Int` show nothing for the same reason. An empty `Enum` or `Literal()` now describes as `{}`; nothing pinned the
old `""`. The fish golden file passes.

### Unit 4: Collections write their item once

**What it does.** Changes `CollectionParser.describe()` to return `yuio.desc.List(item, delimiter)`.
`CollectionParser._describe_choices` stays until Unit 7.

**Delta entries.** S-5.

**Ordering constraint.** After Unit 3.

**How you know it worked.** Seven `test_parse.py` tests change their `describe` assertion to the short form:
`TestMap.test_basics_collection` (2372), `TestApply.test_basics_collection` (2465), `TestSimpleCollections.test_parse`
(2567) and `test_delim` (2600, `<int>[,...]`), `TestDict.test_parse` (2709) and `test_delim` (2729,
`<int>-<str>[,...]`), `TestOptional.test_basics_collection` (2961). In `test_io.py`: `TestAsk.test_type_hint_and_parser`
(4605-4606) shows `(<int>[ ...]):`; `test_a_long_list_of_values_does_not_displace_the_format_hint` (5323) shows
`<str>[ ...] • f1 help`; `test_a_set_over_a_free_form_union_gets_a_text_input` shows `{us-east|eu-west|<str>}[ ...]`;
and `test_a_collection_of_a_narrowed_away_parser_lists_none_of_them` expects `([ ...])`. Every other plain-prompt
string is unchanged.

### Unit 5: Secrets describe nothing

**What it does.** Applies the `Secret.describe` override and adds the `Secret` docstring note about
`WithMeta(Secret(Int()), desc="<pin>")`.

**Delta entries.** S-6.

**Ordering constraint.** After Unit 3 and before Unit 6.

**How you know it worked.** The `Secret` assertion in `test_parse.py` (around line 3239) expects `<secret>` and
`is_discardable()`, and a new assertion pins `str(List(Secret(Str())).describe())` as `<secret>[ ...]`. A new
`test_io.py` plain-prompt test over `Secret(OneOf(Str(), ["a", "b"]))` expects no hint. The existing
`test_a_secret_prompt_names_none_of_its_values` passes unchanged.

### Unit 6: OneOf lists everything, and the widget help bar truncates by value

**What it does.** Removes the cutoff so `OneOf.describe()` always returns its `Choice`, and makes `ask`'s widget
branch pass `str(node.truncate(50))` for a parser-derived, non-discardable hint.

**Delta entries.** S-4 (the `OneOf` part), S-9 (the widget part).

**Ordering constraint.** After Units 1 through 5.

**How you know it worked.** `test_a_collection_of_a_narrowed_away_parser_lists_none_of_them` expects `({}[ ...])`.
`test_a_long_list_of_values_does_not_displace_the_format_hint` switches to width 80 by indirect parametrization,
rewrites its screen rows, expects `{region-00|region-01|region-02|region-03|…}[ ...] • f1 help`, and gets a new
comment, because the old one ("An entry too wide... takes itself and every later entry off it") describes what the
cap now prevents. `test_the_prompt_lists_choices_the_parser_describes_none_of` is renamed, and both `regions` fixture
comments ("so OneOf gives up describing the list", at about lines 5000 and 5311) are rewritten. New `test_parse.py`
assertions pin a ten-value `OneOf` and an empty one (`{}`, discardable), and
`str(Union(OneOf(Literal("a", "b"), []), Str()).describe()) == "<str>"`. A new `test_io.py` test passes a
60-character `input_description=` to a widget prompt and expects it untruncated.
`test_a_parser_that_narrowed_its_values_away_lists_none_of_them` passes unchanged.

### Unit 7: One channel, and the multiline prompt

**What it does.** Deletes `_describe_choices` from `Parser`, `MappingParser`, `Secret`, and `CollectionParser`;
deletes `_describe_options` with its `XXX` comment; deletes `_try_describe_choices` and makes `ask` call `describe()`
on both branches. Gives the plain prompt its multiline layout. Rewrites the `describe` and `describe_value`
docstrings and the `WithMeta` docstring sentence. Deletes `test_the_listing_spells_an_option_the_way_the_widget_draws_it`
and its `Zones` parser. Renames `test_a_failing_value_mapping_falls_back_to_the_description` to say what it still
checks. Adds the rendered-help test in `test_app.py`. Adds the parsers-guide note on labels versus listings, on
`WithMeta(OneOf(...), desc=...)` for long lists, and on building a `yuio.desc` node in a custom parser. Amends
`CHANGELOG.md`.

**Delta entries.** S-7, S-8, S-9 (the plain-prompt part).

**Ordering constraint.** After Units 4, 5, and 6. Before they land, deleting the channel breaks the plain-prompt tests
for long `OneOf`, unions, sets, and secrets.

**How you know it worked.** `test_a_metavar_on_the_parser_does_not_hide_its_choices` is renamed and expects
`> Where? (a region) `. `test_a_listing_wider_than_the_terminal_wraps` (width 40) expects the block in Target State
with `> ` as its last line; `test_a_default_is_described_beside_the_choices` (width 200) is unchanged because the
listing fits inline; a new width-40 test with `default_interactive="region-00"` expects `> [region-00] ` as the last
line. The rendered-help test runs `--help=all` and asserts, after collapsing whitespace, that help shows `region-00`
and `region-09` for a ten-value `OneOf` field, `--tags='<str>[,...]'` for a comma-delimited collection field, and
`<secret>` for a secret field; the builder runs it once against the pre-Unit-4 code to see it fail.
`grep -rn "_describe_choices\|_describe_options\|_try_describe_choices\|_format_metavar\|strip_curly_brackets\|describe_or_def\|describe_many" yuio/ test/ docs/`
is empty. `poe doc` builds.

## Risks

- **Test churn in Unit 3.** About 140 assertion lines change: two thirds are deleted with the two methods, the rest
  become `str(parser.describe())`. The builder lands it as one commit and relies on the unchanged expected strings as
  the check.
- **Unit 2's green suite proves little about the plumbing.** No existing test renders a string metavar, pins an error
  message's metavar, or dumps completions for a node. The parity and `nth_metavar` tests in Unit 2 and the fish golden
  file are the only checks; the builder renders `--help` once for an app with a string metavar before and after.
- **The multiline block is tall for large sets.** Fifty values make fifty lines at a plain prompt. D-25's revisit
  criterion names a column layout as the next step; nothing in the repo has such a set.
- **Rendered CLI help is pinned only by substrings.** The one help test in Unit 7 catches the three visible changes;
  it does not pin layout, and no golden file does
  ([C-11](artifacts/current-state-findings.md#c-11-tests-pin-the-trio-per-parser-and-the-plain-prompt-listing-format-no-golden-file-pins-cli-help)).
  A full snapshot was rejected while the theme split churns layout
  ([D-17](artifacts/change-decision-log.md#trivial-decisions)).
- **No-wrap regions and very narrow widths.** A single choice value longer than the help column cannot wrap at all;
  the text wrapper's `break_long_nowrap_words` default is `False`, so the line overflows. Today the value broke
  mid-word instead. The builder renders `--help` at 40 columns for the ten-region field once, and the plan accepts
  overflow for a value wider than the column.
- **Lists of pairs lose their grouping.** `List(Tuple(Int(), Str()))` renders `<int> <str>[ ...]`, where a reader
  cannot tell whether the tail repeats the pair or the last element. Recorded under D-7's revisit criterion.
- **Third-party parsers.** Any parser outside the repo that overrides `describe_or_def`, `describe_many`, or
  `_describe_choices`, relies on the listing being read from `options()`, or returns `None` from `describe()` changes
  behavior; a string-returning `describe()` keeps working through `Desc.of`, and a `None` return raises at the first
  consumer. The CHANGELOG entry in Unit 7 is the only notice.
- **Blast radius of Unit 7.** It touches `parse.py`, `io.py`, three test files, the guide, and the changelog.
  Everything before it is reversible one unit at a time; Unit 7 is reversible as a whole.
- **The third revision was not reviewed by specialists.** The two review rounds the medium band allows ran on the
  string plan and the first tree revision. The removal of `describe_many`, the discard flag, `Desc.of`'s `<name>` rule,
  the module layout, and the multiline contract were pinned by the planner from the evidence above and the user's
  answers. `iterative-plan-review` is the way to put a third pair of eyes on them.

## Deferred (YAGNI)

### The widget help bar truncating to its real width

**Why deferred:** Evidence test. With `truncate(width)` on every node, the inline help bar in `yuio.widget` could
truncate the "Input Format" entry to the columns it has instead of the fixed fifty. The bar is outside the boundary,
and D-13's fixed cap already keeps `f1 help` visible at sixty columns and up.
**Reopen when:** A report of a blank help bar on a terminal narrower than sixty columns, or a second entry that needs
width-aware truncation.
**Source:** D-13; the re-planning investigation.

### Width-aware truncation

**Why deferred:** Evidence test. `truncate` counts characters with `len`; every in-tree description is ASCII.
**Reopen when:** A parser describes with wide or combining characters and the widget hint cuts it wrongly.
**Source:** D-22.

### A column layout for very large sets at the plain prompt

**Why deferred:** Evidence test. One value per line is what the user chose; no in-tree set is large enough to make
the block unwieldy.
**Reopen when:** A report that a plain prompt's listing is too tall to read.
**Source:** D-25.

### Naming the delimiter in the `--help=all` alias comment

**Why deferred:** Evidence test. The alias comment reads "can be given as a single argument with delimiter-separated
list." and the UX review suggested "comma-separated" or "space-separated". No finding or user task supports it, and the
comment is outside the describe family.
**Reopen when:** A report that a user could not tell which delimiter a collection option takes.
**Source:** user-experience-designer (UX-003).

### A `<json>` hint at prompts for `Json`

**Why deferred:** Evidence test. `Json`'s metavar is discardable, so a plain prompt gives no hint; no finding or
reported task supports adding one.
**Reopen when:** A user reports not knowing a prompt wanted JSON.
**Source:** user-experience-designer.

## Cut for Scope

- **Enum source lookup failure in the widget path.** `Enum.options()` raises `OSError` for an enum whose source file
  cannot be read (for example one defined under `python -c`), and the widget path still calls it. After this change
  the plain prompt no longer touches `options()`, so that path is unaffected, but the widget path keeps the failure.
  Cut because the boundary names the describe family and its callers, and `options()` and widget construction are
  outside it ([scope-boundary.md](artifacts/scope-boundary.md), Operator-Stated Scope). The user can reinstate it.
- **The error for an empty `OneOf` is cut off.** Typing anything at an empty `OneOf` yields "Can't parse 'a', should
  be " with nothing after it. The text lives in `OneOf._validate`, which parses rather than describes. Cut for the
  same boundary reason. The user can reinstate it.

## Open Items

- **Non-blocking: `describe_value` type checks under `python -O`.** Six implementations check the value's type with
  `assert self.assert_type(value)`. With assertions stripped, `Int().describe_value("x")` returns `"x"` instead of
  raising, and `Union.describe_value` stops falling through to the next member. Whether yuio supports `-O` is not
  recorded anywhere. What would settle it: the user saying whether `-O` is supported; if yes, the asserts become plain
  `if not self.check_type(value): raise TypeError(...)` in a follow-up ([D-10](artifacts/change-decision-log.md#d-10-the-error-contract-of-the-family-is-unchanged-apart-from-the-removed-catch-all)).

## Review Findings

Two rounds ran, the medium band's cap. The first, on the string plan, used `han-core:junior-developer`,
`han-core:test-engineer`, and `han-core:user-experience-designer`; the second, on the first tree revision, used the
first two. The third revision (one method, a discard flag, `yuio.desc`, multiline) was not reviewed; see Risks.
Findings raised by more than one specialist are merged. Each decision they produced is in
[change-decision-log.md](artifacts/change-decision-log.md). Where a finding referred to `describe_or_def` or
`describe_many`, the third revision removed those methods and the finding's resolution moved with them.

First round:

- **R-1 (test-engineer).** With the `OneOf` cutoff removed before `Secret` was fixed, a secret over a long fixed set
  would list its values at a plain prompt and the existing secret test would fail between the two units. Units
  reordered: D-14.
- **R-2 (test-engineer, user-experience-designer).** The full listing in the widget help bar displaces the hint and
  `f1 help`; an existing test guards against it. Escalated; the user chose a display-side cap: D-13, by whole values
  through D-22.
- **R-3 (junior-developer).** The "too many functions" half of the request was settled by the planner without the
  user. Escalated; the user first kept all four methods abstract, then asked for `describe_or_def` to go and agreed to
  derive `describe_many`: D-2.
- **R-4 (test-engineer, junior-developer, user-experience-designer).** Empty `Enum`, `Literal`, and `Path` changed
  from `""` silently. Escalated twice; the final answer is `{}` for every empty fixed set: D-19.
- **R-5 (junior-developer, user-experience-designer).** The collection example named a change an ordinary list option
  never shows. S-5 and Behavior Changes corrected.
- **R-6 (junior-developer).** `Union` over an emptied `OneOf` would show `{{}|<str>}`. With the tree, flattening makes
  it `<str>`: D-16.
- **R-7 (junior-developer, user-experience-designer).** `Union` parse errors, "Missing required positional" errors,
  completer group labels, and shell completion specs also carry the changed text. Added to S-4, S-6, and Behavior
  Changes. Unverified: whether bash, zsh, or fish show the metavar to users.
- **R-8 (junior-developer).** The rewritten `Zones` test would assert a hard-coded string back at itself. Deleted:
  D-12.
- **R-9 (junior-developer).** Throwaway routing through a string helper. The helper is gone with the tree: D-3.
- **R-10 (test-engineer).** Missed test screens, unpinned `Seconds` and short `OneOf`, stale fixture comments, a test
  that lost its meaning, unpinned `List(Secret)`. All folded into the units.
- **R-11 (test-engineer, user-experience-designer).** No test pins rendered help. A substring test is added; a golden
  snapshot was rejected: D-17.
- **R-12 (junior-developer, test-engineer).** The error contract said "well-formed" without defining it, and the
  non-empty contract had no test. Reworded (D-10) and pinned (D-18).
- **R-13 (user-experience-designer).** Docstring and guide wording; `--help=all` wrapped inside a value. Folded into
  D-9; the wrap is fixed by the tree's no-wrap rendering. Long lists in help rated as degrading the help-scanning task
  for about fifty values; unverified, measured with an `Enum` stand-in; recorded under D-4's revisit criterion.
- **R-14 (test-engineer, user-experience-designer).** S-2 was labelled preserving while `describe()` changes for four
  parser classes. Relabelled.

Second round, on the first tree revision:

- **R-15 (junior-developer, test-engineer).** The node had no path to the widget help bar without widening the public
  `widget()` signature. Resolved by converting in `ask`: D-13, D-23.
- **R-16 (junior-developer, test-engineer).** Five more consumers read `nth_metavar`, one of which would raise on a
  node. All listed in D-21 with the plain form for errors.
- **R-17 (junior-developer).** The alias line was not a listed render site. It now renders the node: D-21.
- **R-18 (junior-developer).** `ColorizedString +=` does not accept a node. Corrected: D-20, D-23.
- **R-19 (junior-developer, test-engineer).** Nodes are always truthy. Resolved by never testing a node for
  truthiness: D-23.
- **R-20 (test-engineer).** A short `OneOf` wrapped as text would not flatten inside `Union` during the interim unit.
  `OneOf` returns a `Choice` under the cutoff in Unit 3, with a new assertion; tuple fields pinned: D-24.
- **R-21 (test-engineer).** The test helper, the 49-character example, the width-80 test, and the help test's alias
  assertion. All folded in: D-17, D-24, Unit 6.
- **R-22 (junior-developer, test-engineer).** Node shapes were unpinned. All pinned as worked examples: D-20, D-22.
- **R-23 (junior-developer).** `Choice` and `Alternatives` merged: D-20. `truncate` stays a method.
- **R-24 (junior-developer).** Composites wrap children with `Desc.of`: D-10, D-20.
- **R-25 (junior-developer).** Stale counts and names; name collisions with `yuio.widget`, `yuio.complete`, and
  `yuio.doc`. Resolved by the user's choice of a module with yuio's own names: D-20, D-9.

No finding named a specialist domain the rounds did not cover.
