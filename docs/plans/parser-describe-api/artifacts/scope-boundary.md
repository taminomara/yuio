# Scope Boundary: Parser describe API

## Work Item

No ticket, issue, or pull request exists. The operator's request typed when invoking `plan-a-change` is the only
boundary this run has.

## Stated Scope

Quoted from the operator's request:

> we need to change how parsers describe their input: we have describe, describe_or_def, describe_many,
> describe_value, and recent implementation rolled _describe_choices... that feels like too many functions and at the
> same time too restrictive of an API (why _describe_choices was needed?)

## Stated Exclusions

None stated.

## Operator-Stated Scope

Confirmed in the opening confirmation turn:

- Area: the describe family on `Parser` in `yuio/parse.py` and every parser that overrides it; the callers in
  `yuio/cli.py` (help metavars), `yuio/io.py` (ask prompts), `yuio/git.py` (ref parsers); the tests; and the parsers
  guide at `docs/source/by_example/parsers.rst`. Operator answer: "Yes, that whole area".
- Widget option rendering (`yuio.widget.Option` display text) was offered as a wider area and not chosen. It is outside
  the boundary.

Added after the first plan was presented, quoted from the operator's follow-up request:

> Investigate two more approaches: 1 describe returns a structured AST that encodes representation, which can then be
> trimmed and rendered independently; 2 using json schema types as such AST and dropping describe() in favour of json
> schema. This can help us get rid of _format_metavar, implement smarter truncation and wrapping, etc.: metavar
> renders as colorized string from AST.

The operator then chose "Yes, revise around the tree". This brings `yuio.cli._format_metavar`, `Option.metavar`, and
`Option.nth_metavar` explicitly into the area; they were already inside it as metavar callers.

Added after the tree revision was presented, quoted from the operator's next two messages:

> With this change, we might be able to get rid of describe_or_def, if Desc knows if it can be discarded. I.e., desc
> '<int>' can be discarded, something more complex can't. Also, `Desc.of` should handle `<metavar>` spelling for
> common use-case of user providing field's CLI metavar. Plus, make sure naming is consistent with existing yuio
> terminology

> When implementing __colorized_str__ on descs, we should handle flag for multiline repr so non-widget ask() can
> format long descriptions with line breaks.

> not exactly; bare <type> is discardable, custom metavar is not; same behavior as today

The operator then answered four questions: drop `describe_many` as well and derive per-element metavars from the
tree; `{}` for every empty fixed set (replacing the earlier class-name answer); a new module `yuio.desc` with the
names `Desc`, `Metavar`, `Text`, `Choice`, `List`, `Tuple`; and a plain prompt that puts a long description below the
question, one value per line. The plain prompt's layout in `yuio.io.ask` is therefore inside the area.

## Direction of Travel

Operator answer: "Free to change, no shims". The four public method names (`describe`, `describe_or_def`,
`describe_many`, `describe_value`) and the private `_describe_choices` may be removed, renamed, or merged in one release
without a compatibility layer. The change is noted in `CHANGELOG.md`.

## Visual Material Received

None received.

## Record Provenance

Established by `han-planning:plan-a-change` in this run. Not inherited.
