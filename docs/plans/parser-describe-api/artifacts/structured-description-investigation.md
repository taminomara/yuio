# Investigation: a structured description instead of strings

> This file is the record of the investigation as it was done. The plan and decision log supersede its sketch where
> they differ: `Choice` and `Alternatives` became one `Choice`; the nodes moved to a module `yuio.desc` and took
> yuio's own names (`Metavar`, `Text`, `Choice`, `List`, `Tuple`); fields are tuples; `describe()` never returns
> `None` and a `Metavar` carries a discard flag instead, which let `describe_or_def` and `describe_many` go. See
> D-2 and D-20 in [change-decision-log.md](change-decision-log.md).

The user asked, after the plan was presented, to weigh two further approaches: (1) `describe()` returns a small
syntax tree that each surface renders, trims, and colorizes itself; (2) the existing JSON schema output serves as that
tree and `describe()` goes away. Both were measured against the code at `b5e2b75` plus the decisions already in
[change-decision-log.md](change-decision-log.md).

**Verdict.** Approach 1 is worth re-planning around: it has a user-stated need, four in-tree readers of the
structure, and it removes two string-parsing hacks the string design can only paper over. Approach 2 fails on
fidelity: the schema is a projection of *JSON config values* and omits, by design, most of what CLI text needs, so
using it would mean rebuilding the tree inside the schema as vendor extensions.

## What the surfaces do with a description today

| Consumer | What it does with the string | Evidence |
|---|---|---|
| `cli._format_metavar` | Colorizes by splitting on a punctuation regex `[{}()[\]\\;!&\|]` and whitespace: punctuation gets `hl/punct:sh-usage`, everything else `hl/metavar:sh-usage`. Nothing stops a wrap inside a value. | `yuio/cli.py:3300-3314` |
| `Option.format_metavar`, `_HelpArg`, usage | Append the colorized metavar; only flags are wrapped in no-wrap markers. The UX review saw `--help=all` break `us-west-2` across lines. | `yuio/cli.py:1024-1070`, `1438-1450`, `3581` |
| `ArgumentError` messages | Pass `nth_metavar(n)` through `%s`, which honours `__colorized_str__` on any object. | `yuio/cli.py:3064-3072`; `yuio/string.py:392-399` |
| Shell completion specs | `str(m)` with spaces escaped, one entry per metavar. | `yuio/complete.py:1168-1190` |
| `Union.describe` | Re-parses children's braces with `strip_curly_brackets`. | `yuio/parse.py:4908-4917` (C-4) |
| Widget help bar | Takes `msg: str`, colorizes it, drops the entry if it does not fit (D-13 cuts it to 49 + `…`). | `yuio/widget.py:2185-2194`, `1720-1732` |
| Plain prompt | `prompt += input_description` on a `ColorizedString`, which accepts anything with `__colorized_str__`. | `yuio/io.py:1860-1866`; `yuio/string.py:1300-1314` |

So every consumer either re-parses the string to recover structure, or cannot recover it and gives up (wrapping,
truncation). The string is the lossy step.

## Approach 2: JSON schema as the tree

Measured `to_json_schema()` output for the parsers the plan's worked-examples table uses:

| Parser | `describe()` today | Schema | What the schema lacks for CLI text |
|---|---|---|---|
| `Bool()` | `{yes\|no}` | `Boolean()` | The spellings `yes`/`no` |
| `OneOf(Str(), ["a","b"])` | `{a\|b}` | `String(pattern=None)` | The allowed values. The docstring says `OneOf` and `Regex` do not affect the schema by design |
| `OneOf(Literal("a","b","c"), ["a","b"])` | `{a\|b}` | `Enum(["a","b","c"])` | Names a value the parser rejects |
| `List(Int(), delimiter=",")` | `<int>[,<int>[,...]]` | `Array(item=Integer())` | The delimiter |
| `Path(extensions=[".toml"])` | `<*.toml>` | `String(pattern=None)` | The extension filter |
| `WithMeta(Literal("a","b"), desc="a region")` | `a region` | `Enum(["a","b"])` | The label |
| `Secret(Str())` | `None` / `<str>` | `String()` | Nothing to hide here, but `Secret(Literal(...))` would expose its constants |
| `DateTime()` | `YYYY-MM-DD[ HH:MM:SS]` | `Ref` → `Meta(String(pattern=<regex>), title="DateTime", description="ISO 8601 datetime.")` | The human format; only a regex and a sentence |
| `Gt(Int(), 0)` | `None` / `<int>` | `AllOf([Integer(), Opaque({"exclusiveMinimum": 0})])` | Carries a bound the text never shows (a feature, but a second source of truth) |
| `Json()` | `None` / `<json>` | `Any()` | A name |
| `Enum(C)` defined without a source file | `{1\|2}` | raises `OSError: source code not available` | `Enum.to_json_schema` reads enum docs from source (`yuio/parse.py:2487-2497`); the plan cut that failure from scope for the widget path, and this would put it into CLI option construction |
| A config parser | `None` / `<config-parser>` | `Object(properties={...})` | Any sensible metavar |

Three structural problems follow:

1. **Different projection.** The schema answers "what JSON value is valid", for IDEs. CLI text answers "what do I type
   on one line". Delimiters, spellings, labels, narrowing, hiding, and format hints are exactly the facts that differ,
   and every row above drops at least one. Carrying them would mean `Meta`/`Opaque` vendor extensions on every node,
   which is the tree of approach 1 stored inside a JSON document.
2. **Context and references.** `to_json_schema` takes a `JsonSchemaContext` and returns `Ref`s to shared `$defs`;
   rendering a metavar would first dereference, and option construction would build a schema context per option.
3. **Coupling the two features.** A change to make a config schema better for an IDE (say, adding `description`
   sentences) would change `--help`, and vice versa. The user's own docstring keeps them apart on purpose.

Rejected. Nothing in it is reusable for the text surfaces beyond the idea of a tree.

## Approach 1: a description tree

### Shape

Six node kinds cover every description the repo produces today. They live in `yuio/parse.py` next to the parsers
that build them, implement `__colorized_str__` so `%s` formatting, `ColorizedString +=`, and `colorize()` all accept
them, and implement `__str__` for the plain form.

```python
class Desc:                       # base; __str__, __colorized_str__(ctx), truncate(width) -> Desc
class Placeholder(Desc):          # name: str            -> <name>
class Text(Desc):                 # text: str            -> free text: "a region", "YYYY-MM-DD[ HH:MM:SS]"
class Choice(Desc):               # values: Sequence[str]-> a | {a|b} ; empty renders as nothing
class Alternatives(Desc):         # items: Sequence[Desc]-> {<int>|a|b|<str>}, flattening nested Choice/Alternatives
class Repeat(Desc):               # item: Desc, delimiter: str | None -> item[d...]
class Sequence(Desc):             # items: Sequence[Desc], delimiter: str -> <int> <str>
```

Contracts that replace the string ones in the plan:

```python
def describe(self) -> Desc | None: ...
def describe_or_def(self) -> Desc: ...          # ValueParser default: describe() or Placeholder(dash-cased class name)
def describe_many(self) -> Desc | tuple[Desc, ...]: ...
# describe_value is unchanged: values are plain strings.
```

Worked examples (plain form, from `str(node)`):

| Parser | Tree | Plain |
|---|---|---|
| `Str()` | `None` / `Placeholder("str")` | `<str>` |
| `Bool()` | `Choice(["yes", "no"])` | `{yes\|no}` |
| `OneOf(Str(), region-00..09)` | `Choice([...10...])` | `{region-00\|...\|region-09}` |
| `List(Enum, delimiter=",")` | `Repeat(Choice([a, b, c]), ",")` | `{a\|b\|c}[,...]` |
| `Tuple(Int(), Str())` | `Sequence([Placeholder("int"), Placeholder("str")], " ")` | `<int> <str>` |
| `Union(Int(), Literal("a","b"), Str())` | `Alternatives([Placeholder("int"), Choice([a, b]), Placeholder("str")])` | `{<int>\|a\|b\|<str>}` |
| `WithMeta(Literal("a","b"), desc="a region")` | `Text("a region")` | `a region` |
| `Secret(...)` | `None` / `Placeholder("secret")` | `<secret>` |
| `DateTime()` | `Text("YYYY-MM-DD[ HH:MM:SS]")` | unchanged |

### What each reader gets from the structure

- **Colorizing without the regex.** `Placeholder` and each `Choice` value render in `hl/metavar:sh-usage`; braces,
  bars, brackets, and delimiters in `hl/punct:sh-usage`; `Text` keeps today's split as its own rendering. `_format_metavar`
  goes; `Option.format_metavar`, `_HelpArg`, the subcommand metavar, and usage call the node.
- **Wrapping that never breaks a value.** The renderer wraps each value and placeholder in no-wrap markers, so a
  long `Choice` wraps only at `|`. That is the `us-` / `west-2` break the UX review found (R-13), fixed at the source.
- **Truncation that keeps meaning.** `Choice.truncate(w)` drops trailing values and ends with `…` inside the braces:
  `{region-00|region-01|region-02|…}`. `Repeat` keeps its tail. `Text` cuts with `…`. D-13's blind 49-character cut
  becomes a call to `truncate(50)` in `_WidgetResultMapper.help_data`, and the help bar could later take the node and
  truncate to its real width (out of this boundary; the hook is there).
- **Composition without parsing.** `Union.describe` builds `Alternatives` and flattens nested `Choice`/`Alternatives`
  nodes structurally. `strip_curly_brackets` goes, and so does the `_describe_alternatives` helper (D-3) and the
  `{}`-stripping rule (D-16): an empty `Choice` inside `Alternatives` simply contributes nothing.
- **Completion specs and errors unchanged in effect.** `str(node)` gives the text the serializer escapes today;
  `%s` in `ArgumentError` renders it colorized through the protocol.

### What stays as decided

Every content decision holds: one channel (D-1), four abstract names (D-2), no cutoff in `OneOf` (D-4), `<secret>`
(D-5), the label wins (D-6), item once (D-7), the error contract (D-10), the unit order (D-14), empty sets (D-19). The
tree changes the *form* of what those methods return, not the text a user sees, except that the widget cut (D-13)
becomes structure-aware and the alias-line wrapping stops breaking values.

### Costs

- **Every `describe` override changes its return type.** Seventeen in `parse.py` and `git.py`. For the twelve the
  plan does not already touch the change is mechanical: `"<seconds>"` → `Placeholder("seconds")`, `"{yes|no}"` →
  `Choice(["yes", "no"])`, format strings → `Text(...)`.
- **Public types widen.** `Option.metavar` is a public field users set with strings (`"<shell>"`, `"<subcommand>"`,
  the test helper's `"<n>"`). It becomes `str | Desc | tuple[str | Desc, ...]`; one `_to_desc()` at the consumer wraps
  a bare string in `Text`, which also keeps a third-party `describe()` that still returns a string working at runtime.
  `nth_metavar` returns `str | Desc`. `ask(input_description: str | None)` stays a string on the outside; the
  internal variable becomes `str | Desc`. `WithMeta(desc: str)` stays a string and wraps in `Text`.
- **Test churn.** Roughly 140 assertion lines in `test_parse.py` compare `describe()` to a string. They change to
  `str(parser.describe())`, or to node equality where the structure is the point (`Union`, `Tuple`). Mechanical, but
  it is the largest single edit in the change.
- **New code.** About 150 to 200 lines for six node classes with `__str__`, `__colorized_str__`, and `truncate`. Two
  color paths already exist (`hl/metavar:sh-usage`, `hl/punct:sh-usage`); the help bar and plain prompt would use the
  same two or fall back to the base color.
- **Direction of travel.** Already answered: the describe surface is free to change in one release with no shims.

### YAGNI check

The plan deferred "a structured alternatives channel" because it had two readers. That count was wrong once the
whole tree is in view, and the user has now stated the need directly (evidence category 1). Readers of the
structure in the tree: `Union` composition, the colorizer, the truncation in the widget hint, and the no-wrap
wrapping of values. Four, with `_format_metavar`, `strip_curly_brackets`, `_describe_alternatives`, and the D-13 cut
deleted in exchange. The simpler-version test: a string cannot carry what the two deleted parsers recover, so there
is no strictly simpler structure that satisfies the same evidence.

What would still be YAGNI inside approach 1: a `Optional` node (the `Optional` parser forwards and needs none), a
`Bound` node that renders ranges (no finding asks for ranges in help), and letting the widget help bar truncate to its
real width (outside the boundary; the `truncate` hook makes it a later one-liner).

## If the plan is revised around approach 1

Entries that change: S-1 becomes "the `Desc` node kinds — Added" and D-3 is superseded; S-11 keeps its decision but
the cut becomes `truncate(50)`; D-16 is superseded by structural flattening; a new entry removes `cli._format_metavar`
and re-scopes `Option.metavar` and `nth_metavar`; the contracts table in Target State carries the node set and the
plain-form examples above. Units: the tree lands as the new Unit 1 (nodes plus `_to_desc` at every consumer, strings
still flowing), then each existing unit converts its parsers; the test conversion is spread across units rather than
done at once. Nothing else in the decision log reopens.
