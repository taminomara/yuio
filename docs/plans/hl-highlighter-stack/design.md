# Design: a state stack for `ReSyntaxHighlighter`

`ReSyntaxHighlighter` tokenizes with one combined regular expression, so it can't follow
nesting: brackets nested to any depth, an f-string expression that contains strings, a
`$(...)` inside a quoted Bash string, or text that ends at a delimiter captured earlier, such as a
heredoc. This design lets a rule hand control to another highlighter and get it back, with a
stack. It targets v3, so it may break compatibility.

Motivating cases, all checked against the current code:

- **YAML flow collections.** These currently use a hand-unrolled regex that stops at three levels
  of nesting (`_YAML_FLOW_COLLECTION` in `yuio/hl.py`).
- **YAML block scalars.** These end by indentation and need the `_YamlHighlighter` wrapper class.
- **Python f-strings.** `f"{d["k"]} done"` ends at the inner quote. `f"{x:{width}}"` ends at the
  first `}`. The text of a replacement field gets one escape color instead of Python highlighting.
  Tracebacks show source lines, so this is visible there.
- **Bash.** In `echo "$(cat "a b") done"` the string ends at the inner quote. The command inside
  `"$(date)"` is not highlighted. Heredocs are not supported.

## Decisions

**D1. A rule pushes a whole highlighter; there is no `states` dict.** A `ReSyntaxHighlighter` is
already used as a value: a rule can say "color this captured group with highlighter H". Pushing
reads as "color from here on with H, until H pops". The escape highlighters that already exist
(`_PY_STRING_ESCAPES`, `_JSON_STRING_ESCAPES` and others) are effectively states already.
`base_color=` already gives each state its own color. References are objects, so pyright checks
them. A named `states` dict would be the same mechanism with string names and a wrapper type
for the base color.

**D2. Rules gain a dataclass, and tuples still work.**
`Rule(pattern, highlight=None, *, pop=0, push=None)`. A plain `(pattern, highlight)` tuple
means `Rule(pattern, highlight)`, so only rules with transitions need the new type.

**D3. `push` takes a highlighter or a callable.** The callable receives the rule's own capture
groups as positional arguments (`str | None`) and returns the highlighter to push. Two things
follow from this:

- **Parametrized states.** A heredoc body is built from its captured delimiter, and a YAML block
  scalar from its captured indent.
- **Recursion.** A lambda's body runs only when the rule fires, so `push=lambda: _FLOW` can refer
  to a highlighter defined later, or to itself.

The engine passes the rule's own groups rather than the raw match, because rules are joined into
one regex and their group numbers are internal. Factories that build highlighters should be
wrapped in `functools.lru_cache`, because every new highlighter compiles a regex.

**D4. `pop` is a count, and it's applied before `push`.** The pushed highlighter already closed
over the captures it needs, so a pop rule can include them in its pattern (`^EOF$`). It doesn't
need captures of its own. Pop followed by push in one rule switches states, which heredoc needs:
the rest of the `<<EOF` line is still Bash, and the body starts on the next line. A pop that
would remove the bottom frame removes nothing.

**D5. Only an `ReSyntaxHighlighter` can be pushed.** The engine steps a pushed highlighter rule
by rule to see where it pops. A general `SyntaxHighlighter` only offers
`highlight(code) -> ColorizedString` and can't report where it stopped. Applying any
`SyntaxHighlighter` to a captured group still works: a non-`Re` highlighter gets the substring, as
it does today. If a case for pushing one ever appears, an opaque frame can be added later. It
would use a protected `_highlight(...) -> int` that returns where it stopped. Widening the
accepted `push` type wouldn't break callers.

**D6. Zero-width rules are allowed.** They are how a state ends at a line without consuming it,
for example a YAML block scalar that ends at the first line indented no deeper than its header.
- **Without a stack change:** a zero-width match that doesn't change the stack doesn't loop. The
  engine emits one character as unmatched text and searches again. So a zero-width rule
  shadows later rules that would match at the same position.
- **Cycles:** zero-width pushes and pops can cycle at one position (A pushes B, B pops) without
  growing the stack. After `_MAX_DEPTH` zero-width transitions at one position, the engine
  advances one character.

**D7. Depth is limited to `_MAX_DEPTH = 32`.** The limit is shared by pushes and by highlighters
applied to groups, because both can recurse through late-bound references. A push over the limit
is skipped, but its rule still colors its text. A highlighter applied to a group over the limit
is replaced by the current frame's color. Highlighting degrades instead of stopping.

**D8. `base_color` applies only to the highlighter's own rules and unmatched text.** Pushed
highlighters and highlighters applied to groups start from the root color: the caller's
`default_color` combined with `msg/text:code/{syntax}`. An f-string expression or a `$(...)`
command must not come out string-colored. Every highlighter currently applied to a group sets
its own `base_color`, so no current output changes. The caller's `default_color` still applies
everywhere; the traceback highlighter relies on it.

**D9. Highlighting runs through a context.** `ReSyntaxHighlighter._highlight(ctx, pos, endpos)`
takes a private `_HighlightContext` that holds:
- the whole input, never sliced;
- the theme and syntax;
- the root color;
- the output `ColorizedString`, which every level appends to;
- the shared depth;
- a cache of token colors.

The public `highlight()` keeps its signature: it builds a context, calls `_highlight`, and
returns the output.

A highlighter applied to a group becomes a bounded call on the full string. `re` semantics,
checked: with `search(code, pos, endpos)`, lookbehind sees text before `pos`. `^` matches only at
real line starts, not at `pos`. `$` matches at `endpos`, and lookahead can't see past it.

Pushes run in one loop over an explicit stack, so `_highlight` doesn't return a position. A
bounded call always ends at its `endpos`, and any states still open there are dropped.

## Out of scope

- Converting the traceback and doctest highlighters to rules. They are only applied to whole
  blocks, never pushed.
- Several heredocs started on one line (`cat <<A <<B`).
- Pushing a non-`Re` highlighter (see D5).
- Theme path changes, which are planned separately.
