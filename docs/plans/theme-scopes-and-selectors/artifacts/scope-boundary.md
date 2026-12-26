# Scope Boundary: Theme scopes and selectors

## Work Item

U-19, "Widget colour-path composition", in `docs/plans/yuio-source-bugs-units.md`, reached by reading that file. It
descends from SMELL-A18 in `docs/plans/yuio-io-source-bugs.md`, which was read only far enough to confirm it exists and
to see the two symptoms it describes. The operator widened U-19 with a typed request when invoking the skill; that
request is recorded under Operator-Stated Scope.

## Stated Scope

U-19, word for word:

> Scope: the help bar strips a `Desc` node's colours (`yuio/widget.py:1804-1823`); `Line`/`Text` take
> `decoration_color_path` (`:2607-2623, 2666-2683`) while `Input` hardcodes `menu/decoration:input` (`:3391-3392`) and
> `yuio/io.py:1815-1827` passes paths by hand. Wants a theme-level answer: derive decoration colour from the decoration
> path, or a "quiet" rendering mode for `Desc`.

## Stated Exclusions

None stated.

## Operator-Stated Scope

The operator's request, word for word:

> U-19, and general uselessness of color paths in themes. The main issue: it's impossible to override colors only in
> certain context (e.g. color of desc decorations in widget help line). So, I'm thinking about some system similar to
> CSS: we have scopes (aka CSS classes) such as `widget>help>key`, scopes can have attributes such as `log[level=info]`,
> themes can match on scopes using some simple version of selectors. This is a major refactoring, so I'm concentrating
> on system's architecture even when defining behavior of this thing.

### Added for implementation planning

The operator's request when moving on from the specification, word for word:

> Looks good, let's move on to implementation planning. I want to focus on clear APIs and efficient scope resolution

## Direction of Travel

Asked about two things the work item names.

- **Colour paths** (the keys of the theme's colour table, the lookups by path, and the parameters that take a path):
  being replaced outright. The operator's answer, word for word: "replace, v3 can break things freely."
- **Decoration symbols** (the two symbol tables keyed by decoration paths): they join the same system, so one place
  supplies both a symbol and its colour. The operator's answer to that recommendation, word for word: "I'm ok with
  this."

## Visual Material Received

None received

## Record Provenance

Established by `plan-a-feature` on 2026-11-18. No earlier record existed in this folder. The folder name was proposed in
the confirmation turn and the operator raised no objection to it.
