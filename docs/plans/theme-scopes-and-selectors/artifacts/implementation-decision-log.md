# Implementation Decision Log: Theme Scopes and Selectors

This file records every implementation decision committed while planning theme scopes and selectors. The plan itself is
[../feature-implementation-plan.md](../feature-implementation-plan.md); this file keeps the question, rationale,
evidence and rejected alternatives for each decision. Round-by-round history lives in
[implementation-iteration-history.md](implementation-iteration-history.md).

Implementation decisions are numbered `D-1` to `D-22`, with a hyphen. The specification's own decisions are numbered
`D1` to `D40`, without one, and live in [decision-log.md](decision-log.md); this plan inherits them rather than deciding
them again. Finding identifiers follow the iteration history: `ARCH-` is the software architect, `CON-` the concurrency
analyst, `JD-` the junior developer, and `E1` to `E12` are the maintainer's answers in its escalation register. `C1` to
`C9` are the corrections made to the architect's report after the rounds.

The architect's measurements come from a throwaway prototype in the planning session's scratch space. It is not kept in
the repository; its figures are quoted where they are used.

## Trivial decisions

- D-19: The theme loader sets colours only — the loader calls `set_color` for each entry of a theme file and needs no
  selector parser; a bad entry is skipped with a `ThemeWarning`, as
  [spec D36](decision-log.md#d36-a-theme-file-sets-colours-only) and
  [spec D28](decision-log.md#d28-theme-files-do-not-set-decorations-and-their-future-is-open) have it (E4). — Referenced
  in plan: Work Units and Sequencing.
- D-20: Generic widgets take a scope and lose their decoration paths — `Line(text, *, scope: str | None = None)` and
  `Text(text, *, scope: str | None = None)` check the scope when constructed, raising `ValueError`, and read `MARKER`
  under it; every `*_decoration_path` and `decoration_color_path` parameter goes, as
  [spec D27](decision-log.md#d27-a-generic-widget-is-told-what-it-is-by-a-scope) has it (ARCH-A6). — Referenced in plan:
  Work Units and Sequencing.
- D-21: Documentation deliverables ride with the last unit — the AI guidance, `docs/source/by_example/themes.rst`, the
  reference replacing the path list in the theme module's docstring, the examples, the changelog entry, and the
  `term/*` colours renamed to `term_*` in the documentation's theme files all change in unit 11, because each documents
  or uses paths and the documentation build breaks without the rename (JD-019). — Referenced in plan: Work Units and
  Sequencing; Definition of Done.
- D-22: The default theme explains rule order without plan identifiers — a comment that says why the order of the
  option rules matters describes the current state and cites no plan or review identifier, per the comment etiquette in
  `AGENTS.md` (JD-020). — Referenced in plan: Definition of Done.

## Full decisions

### D-1: A theme declares two tables and compiles itself lazily

- **Question:** What does a theme author write, when is it checked, how does a theme change in code, and what does a
  theme mistake raise? The specification's OI-2 left the error type to this plan.
- **Decision:** A theme class declares `colors` and `rules`. Both are parsed when the class is created, into one block
  per class, and each table becomes a read-only mapping. Additions from `set_color` and `add_rule` go to the running
  class's block or to an outside block, and drop the compiled state. The compiled state is built lazily on the first
  read after construction or a change, and a copy starts without one. A mistake raises `ThemeError(ValueError)`.
  Reading a colour by name is `resolve_color`, which replaces `Theme.get_color` and `to_color`. The signatures, the
  removed names and the table of what each mistake raises are pinned in the plan's
  [The theme's public API](../feature-implementation-plan.md#the-themes-public-api).
- **Rationale:** Blocks make class order structural, so the ordering the specification pins needs no record of which
  class set a key, and `_set_color_if_not_overridden` goes. Parsing once at class creation is both the check the
  specification asks for and the input to the compiled form, with no second pass. A separate error type lets the
  theme-file loader catch theme mistakes and nothing else. A new name for the read makes the type checkers flag each
  existing call instead of letting its meaning change silently.
- **Evidence:**
  - ARCH-A1; `yuio/theme.py:689-813` (today's metaclass merges every table into one dictionary with a source class per
    key), `:804-812` (it already reads each base's own `__dict__`), `:940-950` (a copy shares today's cache).
  - `scope-audit/string-hl.md` §3.11: 21 call sites call `get_color` on a theme object.
  - JD-009: under the new model `ctx.get_color("note")` gives the leaf's finished colour while `theme.get_color("note")`
    would give the table entry.
  - C9: `resolve_color` was shown to the maintainer as the replacement and drew no objection.
  - Prototype: parsing 400 selectors, 274 colour texts and 400 rule values takes 0.69 ms; compiling takes 0.05 ms.
  - [spec D25](decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack),
    [spec D32](decision-log.md#d32-a-theme-mistake-fails-at-definition-and-a-problem-during-output-warns).
- **Rejected alternatives:**
  - Raising plain `ValueError` for theme mistakes — rejected because the loader would then also swallow unrelated bugs
    (ARCH-A1).
  - Keeping `Theme.get_color` — rejected because the same name and argument would give a different answer from
    `ctx.get_color` (JD-009).
  - One merged table with a source class per key, as today — rejected because it needs `_set_color_if_not_overridden`
    to approximate class order, which the specification's review found left six ordering cases open (F29).
- **Specialist owner:** software-architect; the maintainer builds it.
- **Revisit criterion:** Parsing at class creation pushes the import of `yuio.theme` past the 1 ms budget of D-16, or a
  feature needs to read the rules table by key while output runs.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** D-9, D-11, D-19
- **Referenced in plan:** Implementation Approach (How the pieces fit together); Implementation Approach (The theme's
  public API); Definition of Done; Open Items

### D-2: Names, selectors and colour text follow one grammar

- **Question:** Which characters may a name or a testable value hold, and how are selectors and colour text written?
  The specification's OI-4 left the spelling to this plan.
- **Decision:** One grammar, pinned in the plan's
  [Names, selectors and colour text](../feature-implementation-plan.md#names-selectors-and-colour-text):

  ```text
  name        = [a-z][a-z0-9_-]*
  attr-name   = [a-z][a-z0-9_]*
  value       = [A-Za-z0-9_:-]+
  selector    = part (comb part)*          comb = WS+ | WS* ">" WS*
  part        = (name | "*") ("[" attr-name "=" value "]")*
  color-text  = [item (SP+ item)*]         item = name | "#" HEX{6} | "bg#" HEX{6}; empty sets nothing
  names       = name (SP+ name)*
  ```

  A value outside `value` still opens a scope; no selector can test it.
- **Rationale:** One rule for every name means no name can be opened that a selector cannot match. Values need upper
  case and `:` because run-time data carries them. Attribute names arrive as keyword arguments, so they must be
  identifiers.
- **Evidence:**
  - `yuio/io.py:5098-5106`: log record fields such as `funcName`, `levelno` and `colMessage` become attribute values.
  - `yuio/doc.py:1298-1320`: ten roles are named `cli:…`, so ten default rules test `role[name=cli:…]` (JD-012).
  - `yuio/string.py:1654`: today's tag pattern is lower case, and every built-in name fits `name` (ARCH-A1).
  - R1 ledger, claim 2: the correction that attribute names cannot hold `-`.
- **Rejected alternatives:**
  - One rule for names and values — rejected because the `cli:` roles and the log fields could not be tested.
  - `-` in attribute names — rejected because an attribute name is passed as a keyword argument.
- **Specialist owner:** software-architect.
- **Revisit criterion:** A built-in name or value appears that the grammar cannot spell, or a theme author needs to test
  a value outside `value`, which is the trigger of the specification's deferred quoted values.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** D-4, D-8, D-9, D-15
- **Referenced in plan:** Implementation Approach (Names, selectors and colour text); Definition of Done; Open Items

### D-3: Slot kinds carry a Slot suffix and fixed read types

- **Question:** What are the kind classes and the two base classes called, what does each kind read as, what is its
  unset value, and what is a ruler's value type? The specification's OI-2 left these to this plan.
- **Decision:** `Slot[T]` with the abstract property `unset`; `StackingSlot` with `stack(lower, higher)`;
  `InheritingSlot` with `inherit(outer, own)`; an opaque, non-generic `SlotValue`; `TextSlot`, `CharSlot`,
  `FramesSlot`, `RulerSlot` and `GradientSlot`; the final `ColorSlot` and its object `COLOR`. Frames read as
  `Sequence[str]` with every frame the same width, and `FramesSlot(width=1)` fixes the width. A ruler reads as the
  frozen dataclass `RulerParts` with seven string fields. The signatures, the table of read types and unset values,
  the ASCII rule and the third-party contract are pinned in the plan's
  [Slot kinds and what each reads as](../feature-implementation-plan.md#slot-kinds-and-what-each-reads-as).
- **Rationale:** The maintainer's convention is a bare name when the module makes the meaning obvious and a suffix
  otherwise, and `theme.Text` does not say what it is. Frames as a sequence let a spinner have frames wider than one
  cell, while a string of single-cell characters stays a valid value. A `__call__` typed per kind lets the type
  checkers reject the three mistakes the specification promises.
- **Evidence:**
  - E7: "`theme.Text` is nonsense, so we need to add namespace or go with a suffix; I vote suffix, like in cli."
  - C1, the maintainer when the API was pinned: "spinner is actually `Sequence[str]`, multi-char spinners can work".
  - R2 ledger, claim 29: 17 names repeat across modules; `yuio.parse` suffixes its abstract bases only; `yuio.cli`
    suffixes concrete option classes.
  - `yuio/widget.py:4986-5021`: the bar's transition draws one cell per frame. `:4979-4983`: the bar falls back to the
    spinner when a part is empty.
  - ARCH-A2 for the hierarchy, the unset values and the ASCII rule.
- **Rejected alternatives:**
  - Bare names such as `theme.Text` — rejected by the maintainer (E7).
  - A namespace for kinds — not chosen; the maintainer voted for the suffix (E7).
  - Frames read as `str`, as ARCH-A2 had it — rejected because frames wider than one cell could not be written (C1).
  - One `TextSlot` with a width argument in place of separate kinds — rejected because
    [spec D26](decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes) makes the requirement the kind,
    and the spinner and the bar's transition index per frame (ARCH-A2).
  - A generic `SlotValue[T]` — deferred; nothing reads the type parameter.
- **Specialist owner:** software-architect; the maintainer owns the names.
- **Revisit criterion:** The table renderer lands and needs its own kind, or a third-party kind needs colour words
  resolved; both are deferred with those triggers.
- **Dissent (if any):** None.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-9, D-13, D-15, D-18, D-20
- **Referenced in plan:** Implementation Approach (Slot kinds and what each reads as); Definition of Done; Open Items

### D-4: Both contexts inherit one private base that carries the chain

- **Question:** How do the string context and the drawing context offer the same scope operations, how do attribute
  values become text, and how does a chain pass from a drawing context to a string context it makes?
- **Decision:** A private base in `yuio/theme.py` holds the pointer to the open chain's node and offers
  `scope(name, /, **attrs)`, `scopes(spec)`, `get_color(spec)`, `get(slot)` and `cache_key`. `ReprContext` and
  `RenderContext` inherit it. `scope` takes exactly one name; an attribute value becomes `str(value)`, `None` leaves it
  out, and a `bool` raises `TypeError`. A string context made by a drawing context starts at its node through a private
  constructor argument. `ReprContext.make_dummy` gains `theme=`, `color_support=` and `palette=`. All of it is pinned in
  the plan's [Opening scopes and reading slots](../feature-implementation-plan.md#opening-scopes-and-reading-slots).
- **Rationale:** The specification requires both contexts to offer the same operations, and one base gives one place to
  make them fast and safe. A positional-only name lets `name=` be an attribute, as `role[name=…]` needs. Raising on a
  `bool` catches a value that would otherwise never match, because the vocabulary spells on-off states `yes` and `no`.
- **Evidence:**
  - ARCH-A3; `yuio/widget.py:1085-1125` (`make_repr_context`), `yuio/string.py:2351-2375` (today's forwarding to the
    theme).
  - JD-006: `ctx.scope("role", name="menuselection")` fails unless the scope name is positional-only.
  - `scope-model.md`, "What the mapping exposed": `active` and `selected` are spelled `yes` and `no`.
  - CON-C6: each context already has one owner thread.
  - `yuio/doc.py:242-257`: the document formatter keeps a private colour stack today.
- **Rejected alternatives:**
  - Each context holding a separate chain object by composition — rejected because a drawing context makes many string
    contexts per frame, which would have to share a chain object anyway (ARCH-A3).
  - `scope("a b")` opening several names — rejected because a name that is not a plain word fails, and the attributes
    would have no clear owner (ARCH-A3).
  - Turning `True` into the text `"True"` — rejected because no rule would ever match it (JD-006).
  - A public base context — deferred; no API accepts either context.
- **Specialist owner:** software-architect.
- **Revisit criterion:** An API needs to accept either context, which reopens the public base.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** D-5, D-6, D-7, D-8, D-12
- **Referenced in plan:** Implementation Approach (How the pieces fit together); Implementation Approach (Opening scopes
  and reading slots)

### D-5: A write names its colour and the drawing context keeps none

- **Question:** How does a widget say what colour it draws in once paths go?
- **Decision:** `rc.write(text, /, *, color=None, max_width=None)` and `rc.write_text(lines, /, *, color=None,
  max_width=None)`, where `color` is `str | Color | None`. With no colour the place takes the finished colour of the
  open scope, `rc.get(COLOR)`; with names, the finished colour of that leaf under the open chain; with a `Color`, that
  colour laid over the open scope's colour. `set_color`, `set_color_path`, `reset_color` and `get_msg_decoration` leave
  the drawing context, frames save and restore no colour, and `Widget.run` opens `widget` once. The contract and its
  worked example are pinned in the plan's [How a widget names its colour when it
  draws](../feature-implementation-plan.md#how-a-widget-names-its-colour-when-it-draws).
- **Rationale:** A colour is set and then used at once nearly everywhere, so the state between the two calls carried
  nothing. Without it the open chain is the context's only style state. The specification's phrase "the open scope's
  own colour" is read as the colour `rc.get(COLOR)` returns, which includes what the scope inherits, because a colour
  without inheritance would drop every attribute the enclosing scopes set; this matches ARCH-A6, which closes text with
  `rc.get(COLOR)`.
- **Evidence:**
  - E8: "`rc.set_color` is usually pretty local: we call it, then write a few strings right away; we could remove
    `set_color` and instead accept additional colors in writing method." On the spelling: "Better
    `rc.write(marker, scope="marker")` (or `color=`?)"; `color=` was recommended and drew no objection.
  - R2 ledger, claim 30: 45 of the 46 calls that set a colour in `yuio/widget.py` are followed directly by a write.
  - [spec D38](decision-log.md#d38-the-drawing-context-keeps-no-current-colour); finding F31 of the specification's
    review.
  - `yuio/widget.py:858`, `:1021`: today's `write` and `write_text` already take `max_width` as a keyword.
- **Rejected alternatives:**
  - Opening a scope sets the current colour — rejected because it keeps the state the maintainer wanted removed (D38).
  - `scope=` as the argument's name — rejected because the argument also takes a `Color`, and `scope=` on a generic
    widget means "open this scope and read the marker there" (D38).
  - A positional second argument, as first proposed — rejected by the maintainer in favour of a keyword (E8).
  - Every widget opening `widget` — rejected because nested widgets would give `widget widget input` (JD-007).
- **Specialist owner:** the maintainer.
- **Revisit criterion:** The benchmark's `Choice` or task workload is slower than its baseline because of the colour
  read per write.
- **Dissent (if any):** None.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-6, D-20
- **Referenced in plan:** Implementation Approach (How a widget names its colour when it draws); Work Units and
  Sequencing

### D-6: Rendered and placed text is laid over the colour of its place

- **Question:** What happens to the colours of a string put inside other text or drawn by a widget, and what replaces
  the base-colour and path parameters of the string helpers?
- **Decision:** The colour of the place is laid under the text, and only what the text left unset takes it. The string
  context's `str`, `repr`, `convert` and `hl` close what they return with the open scope's colour; `colorize` becomes
  one pass that renders `%` arguments while a tag's scopes are open; `percent_format` on a built string keeps today's
  behaviour; `default_color=`, `base_color=` and `color=` keep their names and take names or a colour value; the
  document formatter's stack becomes scopes. The seven rules and the worked example are pinned in the plan's
  [How text takes the colour of its place](../feature-implementation-plan.md#how-text-takes-the-colour-of-its-place).
  Two public document regions change form, completed in synthesis from ARCH-A4's prose:
  `HighlightedRegion(*args, color: str, role: str | None = None)` and `DecorationRegion(slot: Slot[str])`.
- **Rationale:** One rule covers both contexts. Overlaying colours gives the same result however the overlays are
  grouped, so a string built under the right chain does not change, and anything else gains the colour of its place
  where today it falls back to the terminal's default. One-pass `colorize` lets a tag's own colour win over the chain
  around it.
- **Evidence:**
  - E9: "ok. I was hoping to get rid of "base color" concept, but not today, it seems." (laid over the colour of the
    place).
  - [spec D39](decision-log.md#d39-placed-text-is-laid-over-the-colour-of-the-place).
  - ARCH-A4 and its worked example; `yuio/string.py:1398-1420`, `:1773` (today `%` arguments are formatted after tags
    are parsed); `yuio/color.py:383-393` (overlay).
  - The five built-string sites: `yuio/cli.py:3414`, `yuio/parse.py:6093`, `yuio/io.py:5095`, `:5112`,
    `yuio/string.py:3833`. The base colours at `yuio/doc.py:302` and `yuio/io.py:4526`.
  - `yuio/doc.py:668-700`: `HighlightedRegion.color` holds a path and `DecorationRegion.decoration_path` a decoration
    key today; both classes are public.
- **Rejected alternatives:**
  - Drawing a coloured string as built — rejected because every component would then have to make sure each string it
    is handed is complete (D39).
  - Keeping two-pass `colorize` with the active colour laid under the arguments — rejected because `<c red>%s</c>`
    inside a cyan message would come out cyan (ARCH-A4).
- **Specialist owner:** software-architect; the maintainer.
- **Revisit criterion:** Removing the base-colour concept, which the maintainer said they hoped for, becomes a work
  item.
- **Dissent (if any):** None. The maintainer accepted the rule while noting a wish to drop base colours later.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (How the pieces fit together); Implementation Approach (How text takes
  the colour of its place); Work Units and Sequencing

### D-7: A context gives a cache key built from its chain node

- **Question:** How does a component that keeps rendered text know when to build it again?
- **Decision:** `ctx.cache_key` is an opaque hashable value, compared for equality only. On a string context it covers
  the chain node and the width; on a drawing context, the chain node, the width and the height. `Line`, `Text` and
  `Task` keep it beside their text and rebuild when it differs. A node past the cap of 256 children is not kept, so its
  key differs on every draw. Pinned in the plan's
  [How kept text knows when to rebuild](../feature-implementation-plan.md#how-kept-text-knows-when-to-rebuild).
- **Rationale:** State that changes a look is an attribute of a scope, so a change of state is a change of chain, and
  the node already stands for the chain. One key then covers state, surroundings and size.
- **Evidence:**
  - E10: "maybe render context can carry some helper that produces cache key?"
  - E11: "I was thinking cache key already includes scope, width and height. Repr context doesn't know about height
    because it assumes output to scrollable terminal; widgets, though, use height to cache grid layout."
  - `yuio/widget.py:4893-4900`: `Task` keeps the message from its first status and never refreshes it;
    `:2648-2650` and `:2700`: `Line` and `Text` keep text.
  - [spec D40](decision-log.md#d40-a-context-gives-a-key-for-kept-text).
- **Rejected alternatives:**
  - Each component tracking its own state, chain and size — rejected because one of the three already gets it wrong
    (D40).
  - A key of chain and width on both contexts — rejected by the maintainer, because widgets cache grid layout by
    height (E11).
- **Specialist owner:** the maintainer.
- **Revisit criterion:** A component needs to rebuild on something that is neither the chain nor the space it draws in.
- **Dissent (if any):** None.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (How kept text knows when to rebuild); Work Units and Sequencing;
  Definition of Done

### D-8: A highlighter is a template method that opens its own scope

- **Question:** Who opens `hl[syntax=…]`, how do token names become scopes, and when are they checked?
- **Decision:** `SyntaxHighlighter.highlight(code, ctx, /, *, syntax)` opens `hl[syntax=…]` and calls the abstract hook
  `_highlight_code(code, ctx, /, *, syntax)`. `syntax` is the canonical name from `get_highlighter`, as today. Token
  names are converted when rules compile, each `/` step becoming a nested name, and checked against `name` with a
  `ValueError` at definition. A token's colour is a leaf read with no block per token, and the per-call colour cache
  goes. Pinned in the plan's
  [How a highlighter opens its scope](../feature-implementation-plan.md#how-a-highlighter-opens-its-scope).
- **Rationale:** The template method means a custom highlighter cannot forget the scope. Checking names at definition
  keeps checks off the path that runs per token. A leaf read on a chain already seen is one dictionary lookup, so a
  cache in front of it buys nothing.
- **Evidence:**
  - ARCH-A5; `yuio/hl.py:603-619` (token compilation), `:531-555` (checks at definition today).
  - Architect's measurement: highlighting the 1900-line `yuio/hl.py` produces 7794 coloured runs from 14 distinct pairs
    and takes 30.9 ms; a leaf read on a seen chain costs 75 ns.
  - Five implementations and six call sites in `yuio/hl.py`.
  - `yuio/hl.py:288-300` and `:343-382`: `highlight` takes the canonical syntax, and `get_highlighter` returns it. The
    specification's component-author example passed `syntax="python"`, which would open `hl[syntax=python]`; the plan
    follows the registry, which gives `py`, and the specification's example was corrected to match. Settled in synthesis
    by reading the code.
  - C7: the per-call cache goes.
- **Rejected alternatives:**
  - Callers opening `hl` themselves — rejected because it repeats at six sites and custom callers would miss it
    (ARCH-A5).
  - A `with` block per token — rejected because a leaf read gives the same colour without 7794 opens (JD-005).
  - Keeping the per-call colour cache — rejected under the simpler-version test (C7); deferred with a trigger.
- **Specialist owner:** software-architect.
- **Revisit criterion:** The benchmark's highlight workload is slower than its baseline.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (How a highlighter opens its scope); Work Units and Sequencing

### D-9: Chains resolve through a rule index and a tree of seen chains

- **Question:** How does a theme answer "what does this chain get" quickly enough that opening scopes everywhere costs
  less than today's lookups?
- **Decision:** One compiled state per theme object, built lazily. Rules are indexed by the name of their last part,
  plus a list for `*`. Matching runs right to left and backtracks for the "anywhere inside" form. A tree of seen chains
  caches on each node the matching rules, the finished colour, and slot values for Unicode and for other terminals. A
  node keeps at most 256 children and 256 path entries. A copy starts with no compiled state. The field layout of
  `_Part`, `_Rule`, `_Compiled` and `_Node`, the seven steps that fill a node and the worked example are pinned in the
  plan's [How a chain is resolved and cached](../feature-implementation-plan.md#how-a-chain-is-resolved-and-cached).
- **Rationale:** Matching happens once per distinct chain, and every read after that is attribute reads and dictionary
  lookups. Workloads see few distinct chains against tens of thousands of reads. The cap bounds memory where attribute
  values come from run-time data on a theme that lives as long as the process.
- **Evidence:**
  - ARCH-B1 and ARCH-B2. Prototype: a read on a seen chain 75 ns; open and close a scope 0.30 µs, 0.41 µs with one
    attribute; first sight 10.9 µs per node; compile 0.05 ms; an empty node about 232 bytes.
  - Discovery notes, Measurements: at most 16 distinct keys in any workload; today's cached lookup 894 ns (757 ns on
    the architect's machine).
  - `yuio/io.py:5098-5106`: log `extra` keys are arbitrary; nine of the fourteen attributes in `scope-model.md` take
    open values.
- **Rejected alternatives:**
  - A per-path cache keyed by the chain's text, like today's — rejected because a scope's colour depends on the whole
    chain, and a node gives the same cache with no key to build (JD-004, ARCH-B1).
  - Ancestor filters or a selector automaton — deferred; no miss budget is exceeded.
  - A global node limit or eviction — deferred; the per-node cap suffices.
  - Compiled state shared with copies — deferred; a compile measured 0.05 ms.
  - An escape-code cache on each node — deferred; no profile shows the cost.
- **Specialist owner:** software-architect.
- **Revisit criterion:** The benchmark misses its pass, a theme passes 2,000 rules or chains run deeper than 20, or a
  memory report traces growth to the tree.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** D-7, D-10
- **Referenced in plan:** Implementation Approach (How the pieces fit together); Implementation Approach (How a chain is
  resolved and cached)

### D-10: Loop state travels on the call stack and warns once per theme

- **Question:** Which word closes a loop reached from either side, what is cached while a loop is cut, and how does the
  warning fire exactly once?
- **Decision:** Loop detection passes a tuple of the names being visited down the call stack. Only finished values enter
  the shared cache; a value computed while a loop was cut is not stored. (An earlier wording stored the name the lookup started from; that made an asymmetric loop's result depend on read order, against this decision, and was dropped during implementation.)
  With `a = "b"` and `b = "a bold"`, `a` and `b` both give bold, in either order and from any thread. The warning names
  the loop in order and fires once per theme object through a latch each object owns, a copy getting its own, using a
  lock taken only on the loop path or an atomic `dict.setdefault`. Pinned in the plan's [Colours that refer to each
  other in a loop](../feature-implementation-plan.md#colours-that-refer-to-each-other-in-a-loop).
- **Rationale:** A marker in a shared cache is visible to other threads, and a value cached under a cut depends on which
  name was asked first. Keeping the loop state on the stack fixes both, and the stored-value rule makes the answer
  independent of order. A flag checked and then set lets two threads both warn.
- **Evidence:**
  - CON-C1: on a free-threaded Python 3.14 build, 300 fresh default themes read by 8 threads gave 7475 false loop
    warnings; none with one thread; none on 3.15 with the global interpreter lock. This is BUG-33.
  - CON-C7: today a loop's cached colours depend on which name was asked first (`yuio/theme.py:1195-1222`).
  - Specification Edge Cases, "Colours refer to each other in a loop": "The word that closes the loop adds nothing, and
    the rest of each value applies."
  - C5 and C6; R1 resolution of OQ-4 by evidence.
- **Rejected alternatives:**
  - A shared `None` marker, as today — rejected because it causes BUG-33.
  - Caching every value computed under a cut — rejected because the result then depends on call order and thread timing
    (CON-C7).
  - A plain flag, or a set of warned names checked and then added to — rejected because two threads can both pass the
    check (CON, recommended pattern step 6).
- **Specialist owner:** concurrency-analyst.
- **Revisit criterion:** A loop created by a later change has to warn again. The latch keeps it silent, which matters
  only if themes may change after hand-over.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (Colours that refer to each other in a loop); Definition of Done

### D-11: Themes are read without locks and not changed after hand-over

- **Question:** What may run concurrently on a theme, and what must a change to a theme do?
- **Decision:** Reading is safe from any thread at any time, first reads included, with no lock on the read path and
  none around compiling. A theme is not changed after it is handed to Yuio, and changing it is not thread-safe.
  `set_color` and `add_rule` drop the compiled state and do nothing more. A copy owns its compiled state and its latch.
  Contexts belong to one thread at a time. The contract text is pinned in the plan's
  [What is safe across threads](../feature-implementation-plan.md#what-is-safe-across-threads).
- **Rationale:** With no change after hand-over, a reader never meets a half-updated theme, so the snapshot machinery
  the analyst proposed has nothing to protect. A doubled compile on two threads gives equal results at 0.05 ms, which
  is cheaper than a lock and its ordering against the output lock.
- **Evidence:**
  - E1: "We can just declare that themes should not be mutated after they've been passed to yuio, and that mutation is
    not thread safe."
  - `yuio/theme.py:910-912`: the docstring already says a theme must not change after it is passed to
    `yuio.io.setup`.
  - CON-C2 (a change can publish a stale tree), CON-C3 (a copy shares today's cache), CON-C4 and CON-C6 (adaptation and
    contexts are already safe), CON-Y1 (a doubled build is benign).
  - `docs/plans/yuio-io-source-bugs.md`, BUG-A8: the only change in Yuio's own code runs while the theme is built.
- **Rejected alternatives:**
  - An immutable snapshot swapped on change, with a writer lock — rejected under the simpler-version test; deferred
    with a trigger.
  - A lock around lazy compilation — deferred (CON-Y1).
  - Sharing compiled state with copies — deferred; a compile measured 0.05 ms, and the latch stays per object either
    way.
- **Specialist owner:** concurrency-analyst.
- **Revisit criterion:** A feature needs a theme changed while output runs, a second thread writes to one theme, or
  compiling gains a side effect or takes longer than a frame.
- **Dissent (if any):** None recorded. The analyst recommended the snapshot swap before the maintainer's rule existed;
  the rule removes the problem the swap solved.
- **Driven by rounds:** R1
- **Dependent decisions:** D-9, D-10
- **Referenced in plan:** Implementation Approach (What is safe across threads)

### D-12: A scope guard restores its node unconditionally

- **Question:** What happens when a scope closes, and does Yuio guard against code that suspends inside one?
- **Decision:** Opening a scope saves the current node and closing it puts that node back in a `finally`,
  unconditionally. The guard is a small class, not a `contextlib` generator. There is no check for an unbalanced exit,
  no assertion in `RenderContext.prepare()`, and no rule or documentation note about `yield` inside
  `with ctx.scope(...)`.
- **Rationale:** Restoring in a `finally` already covers an exception inside the block. Nothing in Yuio suspends inside
  a scope, and the same hazard carries no rule for the other ambient state a context holds. The class guard is more than
  twice as fast as a generator.
- **Evidence:**
  - E2: "drop it entirely".
  - CON Q3: no existing generator holds a context frame; the analyst did not search every renderer.
  - The maintainer's explanation in R1: `ctx.with_settings`, widget frames and the document formatter's colour stack
    carry the same hazard and no rule.
  - Prototype: 0.41 µs to open and close a scope with one attribute through a class, 0.95 µs through `contextlib`.
- **Rejected alternatives:**
  - A `RuntimeError` when the node on exit is not the one the guard set (ARCH-A3) — dropped by the maintainer (E2).
  - `prepare()` asserting or resetting the chain to the root (ARCH-A3, CON Q3) — dropped (E2); the `finally` covers
    the exception case.
  - A rule for component authors against `yield` inside a scope (CON Q3) — dropped (E2).
- **Specialist owner:** the maintainer.
- **Revisit criterion:** A miscoloured output is traced to code that suspended inside an open scope.
- **Dissent (if any):** None recorded. The concurrency analyst recommended the rule; the maintainer asked why, heard the
  reason, and dropped it.
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (How the pieces fit together); Implementation Approach (Opening scopes
  and reading slots)

### D-13: Everything new lives in the theme module

- **Question:** Where do the engine and the built-in slots live, given that the default theme's rules reference the
  slots and `yuio.theme` cannot import a component?
- **Decision:** The grammar, `ThemeError`, the slot kinds and every built-in slot, blocks, the compiled index, nodes,
  the resolver and the private context base live in `yuio/theme.py`. `line_width` moves to `yuio/util.py` and is
  re-exported from `yuio.string`. Every public kind, base class and built-in slot is listed in `__all__`. Pinned in the
  plan's [Where the new code lives](../feature-implementation-plan.md#where-the-new-code-lives).
- **Rationale:** The default theme's rules call the slots when its class is created, so the slots must import from where
  the default theme lives, and no component can be imported there without a cycle. The width check runs during that
  same class body, and `yuio.string` imports `yuio.theme`, so the helper must sit below both.
- **Evidence:**
  - ARCH-A7: the import direction `color ← term ← theme ← string ⇄ hl ← desc, doc ← widget ← io`.
  - JD-002, and JD's answer to Q6: `yuio/theme.py` imports only `yuio.color` and `yuio.term`.
  - `yuio/string.py:252` imports `yuio.theme`; `line_width` is defined at `yuio/string.py:336` and depends only on
    `unicodedata`.
  - `AGENTS.md` and `test/test_public_exports.py`: public symbols of public modules are listed in `__all__`.
- **Rejected alternatives:**
  - Built-in slots in the components that read them, as a reading of the specification's "Both the slot and that leaf
    name sit inside the component" suggests — rejected because the default theme's class body could not reach them
    without a cycle; the specification also says the reference names where each slot is imported from, which this
    satisfies.
  - Moving the default theme out of `yuio/theme.py` — rejected because it moves a public class for an import-order
    reason, where moving one private helper is enough.
  - The engine in its own module — deferred; it has a single consumer.
- **Specialist owner:** software-architect.
- **Revisit criterion:** A module that must not import `yuio.theme` needs the engine.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** D-14
- **Referenced in plan:** Implementation Approach (Slot kinds and what each reads as); Implementation Approach (Where
  the new code lives); Work Units and Sequencing; Definition of Done

### D-14: The work lands in eleven units behind a transitional bridge

- **Question:** Does the change land in one step, or in stages, and in what order?
- **Decision:** Eleven units: the architect's ten, plus a benchmark unit beside the record unit and before any rendering
  change. Each unit leaves the suite green and the recorded outputs byte-identical. A transitional bridge lets old paths
  and new names work side by side until the last unit removes it. The default-look test lands with the engine, because
  it opens chains through `make_dummy(theme=, palette=)`, which the engine adds; each later unit turns on the record's
  entries whose reader it moves. The units are in the plan's Work Units and Sequencing, and the bridge in [Landing in
  units behind a transitional bridge](../feature-implementation-plan.md#landing-in-units-behind-a-transitional-bridge).
- **Rationale:** Recorded output is the only automatic check on components, so each unit must leave it unchanged, and a
  regression found within one module family is easy to trace. Overlay is associative, so mixing migrated and unmigrated
  code gives exact colours.
- **Evidence:**
  - E12: "Units are ok."
  - About 1,050 recorded outputs draw with the test theme (`test/conftest.py:41`).
  - ARCH-C1 for the units, the bridge and their exit checks; JD-001 (nothing sequenced the work, and today's output can
    be captured only once).
  - Amendments made in aggregation after the rounds: the benchmark unit, the record's extra lists, the widget unit's
    contents, and the last unit's documentation deliverables.
- **Rejected alternatives:**
  - One step with no temporary code — rejected because one regression across ten modules and 1,050 golden files would be
    hard to trace (ARCH-C1); the maintainer chose units (E12).
  - Coordination units with the two unmerged branches — not needed; see D-17.
  - Writing the default-look test in the record unit, as ARCH-C1 placed it — moved to the engine unit, because the test
    cannot open a chain before the engine exists.
- **Specialist owner:** the maintainer.
- **Revisit criterion:** A unit cannot keep the recorded outputs unchanged without the next unit's change; merge the
  two.
- **Dissent (if any):** None.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (Landing in units behind a transitional bridge); Definition of Done

### D-15: The current look is recorded first in one JSON file

- **Question:** In what form is today's look recorded, what must it list, and when is it captured?
- **Decision:** One JSON file under `test/`, captured on `main` from today's default theme before any rendering change,
  on seven terminal kinds and in Unicode and ASCII. Each entry gives today's table and key, the replacing chain, what is
  read there, and the baseline, or marks the entry removed with a reason. The field layout and worked example are pinned
  in the plan's [The record of the current look](../feature-implementation-plan.md#the-record-of-the-current-look). Two
  details were completed in synthesis for value shapes the architect's example does not show: an optional `"field"`
  in `read` names one part of a structured value, a `RulerParts` field or a gradient's `start` or `end`, and a frames
  read compares frame by frame with the characters of today's string. The record also lists the chains that ignore
  their surroundings today, every built-in scope that shares a colour's name with its full expected attributes, and the
  full table of built-in slots.
- **Rationale:** The specification asks for the record "in a form a test can read" and describes it only in prose; two
  units and the reference read it, so its layout is a contract. Today's look can be captured only while paths exist.
  Each built-in decoration today is a string under one key, so recording today's string per key and naming the part
  read keeps every entry comparable.
- **Evidence:**
  - [spec D15](decision-log.md#d15-scope-and-slot-names-come-from-an-audit),
    [spec D19](decision-log.md#d19-the-default-look-does-not-change), and OI-1.
  - ARCH-C1's JSON layout; the resolutions adopt it as the schema.
  - Discovery notes: 285 colour entries and 77 decoration keys.
  - JD-013: `frame path` would pick up the underline of the colour `path` (`yuio/theme.py:1344`, `:1702`).
  - The architect's list of places that ignore their surroundings: `scope-audit/cli-doc.md` §4.2,
    `scope-audit/widget.md` §4.1, `scope-audit/string-hl.md` §4.3, and the `Hr` message.
- **Rejected alternatives:**
  - A prose description only — rejected because two units and a test must read the same form (JD-017).
  - The family-level table in `scope-model.md` — rejected because it does not give each entry's chain.
  - Capturing after the engine lands — rejected because the capture must run against today's code, before any unit
    changes rendering (JD-001).
- **Specialist owner:** software-architect for the layout; the maintainer reviews the content.
- **Revisit criterion:** An entry needs a value the layout cannot hold.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** D-14
- **Referenced in plan:** Implementation Approach (The record of the current look); Work Units and Sequencing;
  Definition of Done

### D-16: Efficient means no workload slower than main

- **Question:** What must "efficient scope resolution" pass, and how is it checked?
- **Decision:** A script under `scripts/`, not wired into CI, runs six workloads on `main` before the work and again at
  the end, on Python 3.10 and 3.15. It passes when no workload is slower than its baseline beyond noise and the import
  of `yuio.theme` grows by at most 1 ms. The script repeats each workload enough to show its run-to-run spread, which is
  what "beyond noise" is judged against. Pinned in the plan's
  [What "efficient" has to pass](../feature-implementation-plan.md#what-efficient-has-to-pass), with the unit costs
  and the derived workload totals.
- **Rationale:** The maintainer's focus named efficiency, and the specification sets no bar. A bar of "no slower" is
  checkable by one script. Workload totals under the new design are derived from unit costs and are not measured until
  the benchmark unit runs.
- **Evidence:**
  - E6: "Go with A."
  - The maintainer's focus: "I want to focus on clear APIs and efficient scope resolution" (`scope-boundary.md`).
  - JD-003: "efficient" had no pass criterion, and no benchmark harness exists (discovery notes, Gaps).
  - Discovery notes, Measurements: the wall times were taken through a counting wrapper, so they are not a baseline.
- **Rejected alternatives:**
  - Option B, option A plus a target for improvement — not chosen by the maintainer (E6).
  - Option C, no script and one measurement by hand — not chosen by the maintainer (E6).
  - The benchmark in CI — deferred; the maintainer chose a hand run.
  - The discovery notes' wall times as the baseline — rejected because the counting wrapper inflates them.
- **Specialist owner:** the maintainer.
- **Amended during implementation:** The import half of the criterion is dropped after units 1 to 4, by the maintainer:
  "Ok, keep as is. Optimizing import timings is out of scope here." The whole-branch review had measured that parsing
  a rules table shaped like the record when the default theme's class is created costs 1.0 to 1.2 ms on 3.15 and 1.7
  to 1.8 ms on 3.10, more than the 1 ms budget on its own. The workload half stands.
- **Revisit criterion:** A regression slips past a hand run, which reopens the CI deferral.
- **Dissent (if any):** None.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-14
- **Referenced in plan:** Outcome; Implementation Approach (What "efficient" has to pass); Work Units and Sequencing;
  Definition of Done

### D-17: The plan targets main and the two open branches land after

- **Question:** In what order does this work merge with `feat/string-table-colorable` and
  `feat/io-devices-and-channels`, both of which touch the same files?
- **Decision:** The plan is made against `main`. Both branches land after this work is fully implemented, and the plan
  carries no coordination units.
- **Rationale:** With the order fixed, the branches adapt to the new API once, instead of this work tracking two moving
  targets.
- **Evidence:**
  - E5: "branches will land after this change is fully implemented".
  - Discovery notes, Recent activity: the table branch is 70 commits ahead and touches `yuio/io.py`, `yuio/string.py`
    and `yuio/theme.py`; the channels branch touches six of the same modules.
- **Rejected alternatives:**
  - Merging either branch first — not chosen by the maintainer (E5).
  - Coordination units in this plan — rejected because the order makes them unnecessary.
- **Specialist owner:** the maintainer.
- **Revisit criterion:** Either branch has to land before this work is complete.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** D-14
- **Referenced in plan:** Constraints and Boundaries

### D-18: Type-checker rejections are tested with the existing fixture

- **Question:** How are the three mistakes the specification says the type checkers reject tested?
- **Decision:** With the existing `assert_types` fixture and its `expect=` argument, which maps each checker to the
  exact line and rule code it must report, as `TestAskTyping` does. The three snippets are pinned in the plan's [Slot
  kinds and what each reads as](../feature-implementation-plan.md#slot-kinds-and-what-each-reads-as).
- **Rationale:** The fixture already runs pyright, ty and pyrefly over a snippet and fails if an expected error moves,
  changes code, disappears or gains a neighbour.
- **Evidence:**
  - The maintainer: "check typing tests for `ask`, I remember adding something for this."
  - `test/conftest.py:722-733`: the fixture, parametrised over the three checkers, running on Python 3.14 and later,
    with pyright only under the `full` mark.
  - `test/test_io.py:4271`: `TestAskTyping` uses it.
  - R2 ledger, claim 28, which refutes JD-018's "no static-typing tests".
- **Rejected alternatives:**
  - No test, on JD-018's premise that the repository had no way to check — rejected because the fixture exists.
  - A new harness — rejected because it would duplicate the fixture.
- **Specialist owner:** the maintainer.
- **Revisit criterion:** A checker changes the rule code it reports for one of the three mistakes.
- **Dissent (if any):** None.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (Slot kinds and what each reads as); Definition of Done
