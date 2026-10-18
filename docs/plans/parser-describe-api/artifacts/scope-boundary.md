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

## Direction of Travel

Operator answer: "Free to change, no shims". The four public method names (`describe`, `describe_or_def`,
`describe_many`, `describe_value`) and the private `_describe_choices` may be removed, renamed, or merged in one release
without a compatibility layer. The change is noted in `CHANGELOG.md`.

## Visual Material Received

None received.

## Record Provenance

Established by `han-planning:plan-a-change` in this run. Not inherited.
