# Decision Log: Theme Scopes and Selectors

This file records every decision settled while specifying theme scopes and selectors. The behaviour itself is in
[../feature-specification.md](../feature-specification.md). This file keeps the history: the question, the rationale,
the evidence and the alternatives that lost.

Two words recur. The *operator* is the maintainer who asked for this work and answered the interview. The *inventory* is
a read-only survey of the package made during discovery, which mapped every place a colour path or decoration key is
consumed. File references below are to the repository as it stood when the survey ran.

## Trivial decisions

None. Every decision has at least one signal for full treatment: a driving finding, a dependent decision, evidence
from the code, or a rejected alternative a reasonable engineer could have picked. D14 rests on the highlighter code, and
D18 rejected a migration warning that a major release often carries. Every decision is also cited from the
specification, so each keeps its heading and its anchor.

## Full decisions

### D1: Scopes and selectors replace colour paths

- **Question:** Does the theme keep addressing output by colour path, with a narrow fix for the two symptoms in U-19, or
  does a new addressing model replace paths?
- **Decision:** Every piece of themed output sits in a chain of named scopes, and a theme addresses output with
  selectors over that chain. Colour paths are removed outright in the next major version.
- **Rationale:** A path is chosen by the code that prints, and the lookup sees only that string. A theme therefore
  cannot restyle a thing only where it appears inside something else, which is the operator's main complaint. Keeping
  paths alongside selectors would leave two precedence orders in one theme.
- **Evidence:**
  - Operator request: "it's impossible to override colors only in certain context", and the proposal of scopes,
    attributes and "some simple version of selectors".
  - Operator, on direction of travel: "replace, v3 can break things freely."
  - Codebase: the lookup resolves one path against one table and has no notion of surroundings
    (`yuio/theme.py:1176-1256`). The help bar strips a description's colours because it has no other way to quiet them
    (`yuio/widget.py:1804-1823`).
- **Rejected alternatives:**
  - Keep paths and add selectors beside them — rejected because one theme would then carry two precedence orders.
  - The narrow fixes U-19 itself suggests, deriving a decoration's colour from its key or adding a quiet mode for
    descriptions — rejected by the operator's wider request, which calls colour paths generally useless for contextual
    overrides.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** D2, D3, D5, D7, D9, D12, D18
- **Referenced in spec:** Outcome

### D2: A scope is a name plus attributes and kinds narrow by nesting

- **Question:** What identifies a scope, and how does a narrower kind of thing relate to a broader one?
- **Decision:** A scope has one name and optional attributes. A narrower kind is a scope nested inside the broader one.
  A scope has no dotted name and no second name.
- **Rationale:** Today's paths already work this way. Each `/` step nests, and a colour set at one step flows to the
  steps below it. The part after `:` varies with state, which is what an attribute is. Nesting plus inheritance
  reproduces today's behaviour with one concept.
- **Evidence:**
  - Codebase: the lookup walks a path from root to leaf and lays each step's colour over the last
    (`yuio/theme.py:1224-1256`). The documented rule is "A color at a certain path is propagated to all sub-paths"
    (`yuio/theme.py:855-906`).
  - Inventory: every varying part after the colon is a state or a variant, namely log level, task status, choice status
    and colour tag, syntax name, heading level and notice type.
  - Operator's examples: `widget>help>key` and `log[level=info]`.
- **Rejected alternatives:**
  - Dotted names matched by prefix, as editor colour schemes do — rejected because nothing in today's paths needs a
    second way to narrow a kind.
  - Several names on one scope — rejected for the same reason, and because unrelated meanings would share one flat
    namespace.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** D4, D5, D13, D14
- **Referenced in spec:** Primary Flow

### D3: Styles are decided when text is built

- **Question:** Is a style decided when a string is built or when it is printed?
- **Decision:** A style is decided when the text is built, from the chain open at that moment. A string that was built
  earlier keeps its colours wherever it is placed later. Reducing a colour to what the terminal can show still happens
  at output. A component that keeps rendered text builds it again when its own state changes.
- **Rationale:** Every nested render already passes one rendering context down, so the chain can travel with it.
  Deciding at print time would mean strings carry unresolved marks until they are printed, which is a rewrite of the
  styled-string type that measuring and wrapping depend on. No case in the inventory needs it.
- **Evidence:**
  - Codebase: a styled string holds resolved colours (`yuio/string.py:612`, `:996-1040`). Objects that print themselves
    receive the rendering context (`yuio/string.py:401-406`, `:2975-3000`).
  - Inventory, nesting points: every case where one component renders another goes through the shared context or
    through an object that is rendered late.
  - Codebase: a task rebuilds its text per status, and a log line shown under a task is built by the task's own log
    channel (`yuio/widget.py:4870-4940`, `yuio/io.py:4495-4530`).
  - Proposed to the operator in the first description of the model. No objection.
- **Rejected alternatives:**
  - Strings that stay unstyled until printed — rejected because the cost is a rewrite of the styled-string type and no
    current case needs it.
- **Linked technical notes:** —
- **Driven by findings:** F18
- **Dependent decisions:** D12, D14
- **Referenced in spec:** Primary Flow; Alternate Flows and States; Out of Scope

### D4: Colour inherits one attribute at a time

- **Question:** What does a scope get when no rule sets part of its colour?
- **Status:** Stands. The layering it describes is now how the colour slot combines values, under D31.
- **Decision:** Colour is assembled one attribute at a time. An attribute set by a rule that matches the scope wins. An
  attribute no matching rule sets is inherited from the finished colour of the enclosing scope. The outermost scope
  inherits nothing. A rule that turns an attribute off, or back to the terminal's default, counts as setting it. A rule
  changes only the attributes it sets, so a rule that flattens a region sets them all.
- **Rationale:** This is how an outer colour combines with an inner one today, so nested output keeps its look.
- **Evidence:**
  - Codebase: combining two colours takes each attribute from the inner one when it is set and from the outer one
    otherwise (`yuio/color.py:383-393`). Base colours are applied this way throughout (`yuio/string.py:996-1040`).
  - Codebase: named colours that turn font styles off and reset the foreground exist today
    (`yuio/theme.py:1360`, `:1367`). The help bar's flattening removes bold and underline as well as colour
    (`yuio/widget.py:1813-1821`).
  - Proposed to the operator in the first description of the model. No objection.
- **Rejected alternatives:**
  - Whole-colour replacement, where a matching rule discards everything inherited — rejected because bold text inside a
    coloured region would lose the region's colour, which it keeps today.
- **Linked technical notes:** —
- **Driven by findings:** F2, F17
- **Dependent decisions:** D6, D19
- **Referenced in spec:** Primary Flow; Edge Cases and Failure Modes; User Interactions; Coordinations

### D5: The selector language has five forms

- **Question:** How much of a selector language does a theme need?
- **Status:** Stands, except that two selectors no longer need to be recognised as the same. Rules stack under D25, so
  nothing replaces anything.
- **Decision:** Five forms: a name, a wildcard, a test for an attribute's value, "anywhere inside" and "directly
  inside". A selector is a series of parts. Each part is a name or a wildcard, followed by any number of attribute
  tests. A wildcard stands for exactly one scope. A selector matches when it can fit the chain in any way, and how it
  fitted does not affect ranking. Names and values are compared as case-sensitive text. Two selectors that differ only
  in spacing, or in the order of attribute tests on one scope, are the same selector. A value that is not a plain word
  cannot be tested.
- **Refined in round two:** A selector's last part always has to match the innermost scope. With no scope open, only a
  selector that is a single wildcard applies, for colour and for every other slot.
- **Rationale:** The operator asked for "some simple version of selectors". Each of the five forms appears in the
  operator's own examples. Two further forms from the first proposal are deferred because a simpler spelling covers
  them.
- **Evidence:**
  - Operator's examples: `widget>help>key`, `log[level=info]`, `widget help usage *` and `widget help usage punct`.
  - Codebase, for "directly inside": a task shows log lines, and a logged message can hold a document with headings.
    The default theme styles a task's own heading and a document heading separately (`yuio/theme.py:1575`, `:1672`,
    `yuio/io.py:4495-4530`). "A heading anywhere inside a task" would match both, so the task's heading needs
    "directly inside".
  - Codebase: every attribute value Yuio itself produces is a plain word, so quoting has no current use.
  - YAGNI, simpler-version test: a test that an attribute is merely present is covered by a test for its value. One
    rule for a list of selectors is covered by two rules that share a named colour.
- **Rejected alternatives:**
  - Presence tests, selector lists and quoted attribute values — deferred, not rejected. See the specification's
    deferred section.
  - An attribute test standing alone as a part — rejected because a wildcard followed by the test says the same thing
    and keeps one shape for every part.
  - A full stylesheet language with its own text format — rejected because a table of selectors does the same job
    without a second parser.
- **Linked technical notes:** —
- **Driven by findings:** F9, F14, F16, F30
- **Dependent decisions:** D6, D9
- **Referenced in spec:** Primary Flow; Edge Cases and Failure Modes; User Interactions

### D6: More conditions win and ties go to the later rule

- **Question:** When several rules match the same scope, which one wins?
- **Status:** The counting stands. The meaning of "later" is now given by D25, and for theme files by D28, which puts a
  file's entries after every class's block.
- **Decision:** The rule with more conditions wins. Each name counts one and each attribute test counts one. A wildcard
  counts nothing. Between equals, the rule defined later wins. Within one table, later is further down as written. A
  derived theme's rules are later than its base's. A theme file's entries are later than the default theme's, and a
  file's entries are later than those of the files it includes.
- **Rationale:** This is the counting web stylesheets use, so it needs no new mental model. A contextual override wins
  by naming its context, which adds conditions.
- **Evidence:**
  - Operator: "A sounds confusing, B is familiar. But selector can end up bein `widget help usage *`, with
    `widget help usage punch` hichlights -- that sounds reasonable".
  - Codebase, for the order of theme files: an including file is applied after the files it includes, onto a default
    theme (`yuio/theme.py:1925-1955`).
- **Rejected alternatives:**
  - The rule that reaches further out along the chain wins — rejected by the operator as confusing. It also had an odd
    case, where a blanket rule on an outer region beat a blanket rule on an inner one.
  - The last matching rule wins, with no counting — rejected because a derived theme's plain general rule would then
    override every contextual rule in its base.
- **Linked technical notes:** —
- **Driven by findings:** F1, F15
- **Dependent decisions:** D16, D17, D20
- **Referenced in spec:** Primary Flow; Edge Cases and Failure Modes; User Interactions

### D7: One rules table where a bare name doubles as a named colour

- **Question:** Where do named colours such as an accent colour live, and how does a rule refer to one?
- **Status:** Replaced by D23 and D24. Kept for the history.
- **Decision:** A theme has one rules table. A rule whose selector is a single bare name also serves as a named colour.
  A word in a rule's value is resolved through the one rule whose selector is exactly that name. A rule with context,
  an attribute test or a wildcard never feeds a word, and a word cannot carry context or attributes. When named colours
  refer to each other in a loop, only the word that closes the loop adds nothing. A bare-name rule also styles every
  scope of that name, wherever it is opened.
- **Rationale:** Today's entries that are not paths, such as the accent colours and the font styles, carry over
  unchanged. A custom inline tag stays one entry. Resolving a word through one exact rule keeps a rule's value the
  same wherever the rule matched, and keeps blanket rules out of every named colour.
- **Evidence:**
  - Operator, on the one-table option: "A looks ok".
  - Codebase: named colours and paths already share one table, and a value is already a run of names
    (`yuio/theme.py:1336-1376`, `:1184-1193`).
  - Codebase: a loop today drops only the re-entered name and keeps the rest of the value (`yuio/theme.py:1195-1222`).
  - Codebase: about 26 entries in today's default theme point one path at another path
    (`yuio/theme.py:1529-1823`). Under this decision each becomes a rule that shares a named colour with its target,
    which the audit arranges.
- **Rejected alternatives:**
  - A separate table of named colours — rejected because every inline tag would then need a named colour and a rule
    that points at it.
  - Resolving a word as the style a lone scope of that name would get by matching — this was the wording shown to the
    operator. It was narrowed after review because a lone wildcard rule would then leak into every named colour.
  - Values that point at a rule with context — rejected because it brings back references from rule to rule, and
    loops that run through matching.
- **Linked technical notes:** —
- **Driven by findings:** F6, F11
- **Dependent decisions:** D8
- **Referenced in spec:** — (replaced by D23 and D24)

### D8: Inline tags and colour names open scopes

- **Question:** What does an inline colour tag do, and what does a string mean where a colour name is accepted?
- **Status:** Stands. Colour names are scopes automatically under D24, and strings hold names only under D29.
- **Decision:** An inline tag holds one or more scope names separated by spaces. It opens a scope for each around the
  tagged span, one inside another in the order written. A name no rule mentions still opens a scope, which inherits
  the surrounding style. Text between tag brackets that is not a list of scope names is not a tag and is printed as
  written. A string passed where a colour name is accepted names scopes the same way. A colour value passed in the
  same place is laid over the chain's style without asking the theme.
- **Rationale:** A tag that opens a scope can be restyled by context like anything else. Treating every colour-name
  string the same way leaves one rule to learn.
- **Evidence:**
  - Operator accepted this as part of the one-table option.
  - Inventory: about 100 inline tags in Yuio's own messages, mostly two names. Colour-name strings are accepted by the
    default-colour, base-colour and joined-item parameters (`yuio/string.py:1665-1775`, `:3958-3990`, `:3237-3362`).
  - Codebase: the tag pattern accepts the characters of a colour path today, and text it does not accept is printed
    as written (`yuio/string.py:1652-1660`). 14 tags in the package and its examples spell a colour path. They are
    rewritten as part of this work.
- **Rejected alternatives:**
  - Tags that look up a named colour directly — rejected because a theme could not restyle a tag by context.
- **Linked technical notes:** —
- **Driven by findings:** F12
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States; Edge Cases and Failure Modes; User Interactions

### D9: Decorations are declared typed slots in their own table

- **Question:** How does a theme supply decoration text once decoration keys are gone?
- **Status:** The choice of typed slots stands. They no longer have a table of their own: under D30 slot values sit in
  the one rules table. How a slot is declared, matched and checked is now given by D26.
- **Decision:** A decoration is a slot. The component that draws it declares it, with a kind that states its
  requirement. A theme fills slots in a decorations table of its own, keyed by selector. The value is checked against
  the kind. Variants use attributes, given when the slot is drawn or carried by an enclosing scope. A slot is also a
  scope, so its colour comes from the rules table, and a component names the slot once. Slots do not inherit: a slot
  uses only entries whose selector ends in the slot's name. A slot name has one kind, and declaring it again with a
  different kind is an error for the component author. Each kind says whether empty text fits it. A generic component
  that draws a marker for its caller draws the slot the caller declared. Whether a slot is declared is not checked when
  a theme is defined, so a slot declared later is honoured from then on. An entry that does not end in a declared slot
  is never looked at by any slot, so only the self-check reports it. Third-party components declare their own slots and
  pick from Yuio's kinds.
- **Rationale:** The operator values decorations as a known list with known requirements and found today's handling
  loose. Typed slots keep the list closed and turn the requirements from prose into checks. Making the slot a scope
  removes the second parameter that U-19 complains about.
- **Evidence:**
  - Operator: "right now decorations have known 'slots' with known requirements and behaviours, which mixing of colors
    and symbols blurries", and "Some of them are required to be 1-cell wide, some are not, and some (as you noted) are
    not symbols at all."
  - Operator, on typed slots in their own table: "Like this idea".
  - Codebase: width requirements exist only as prose (`yuio/theme.py:385-407`). Two widgets take a decoration key and a
    separate colour path while a third hard-codes the colour (`yuio/widget.py:2607-2623`, `:2666-2683`, `:3388-3389`).
  - Codebase: empty text is a meaningful value for some decorations today and would break others that are tiled
    (`yuio/theme.py:385-414`, `:1392-1397`).
  - Codebase: a custom widget can read any decoration key today, so third-party slots keep an existing ability
    (`yuio/widget.py:850-857`).
- **Rejected alternatives:**
  - Text as a value any rule can set — rejected by the operator because it blurs which slots exist and what each
    requires.
  - Colours only, with decoration tables left as they are — rejected because the operator dislikes how decorations work
    today.
- **Linked technical notes:** —
- **Driven by findings:** F3, F4, F5
- **Dependent decisions:** D10, D15
- **Referenced in spec:** — (carried by D26)

### D10: Decoration values carry ASCII alternatives

- **Question:** How does a theme supply text for terminals that cannot show Unicode?
- **Status:** The rules for ASCII forms stand. The alternative is now given where a slot is called, and both forms are
  checked there, under D26. There is no decorations table under D30. A form that does not fit fails the call, so it no
  longer leaves the other form in use.
- **Decision:** There is one decorations table. A value may carry an ASCII alternative. An entry's Unicode form is its
  text. Its ASCII form is the alternative when one is given, or the text when the text is plain ASCII. On a terminal
  that cannot show Unicode, an entry with no ASCII form is passed over and the next matching entry is tried. Each form
  is checked against the slot's kind on its own, so a form that does not fit leaves the other form usable.
- **Refined in round two:** A value with several parts has an ASCII form only when every part is plain ASCII or an
  alternative covers it whole, and parts of two values are never mixed. An ASCII alternative that is not plain ASCII, or
  one given to a kind that takes none, is an error where the slot is called.
- **Rationale:** With two tables, a derived theme that overrides one leaves the base's value in force in the other, so
  the override applies on some terminals and not on others. One table makes an override apply everywhere. It also
  removes entries that are the same in both tables.
- **Evidence:**
  - Codebase: the Unicode and ASCII tables are separate and are looked up separately (`yuio/theme.py:826-846`,
    `:1072-1081`). Many entries are identical in both (`yuio/theme.py:1390-1524`).
  - Stated to the operator when recording D9. No objection.
- **Rejected alternatives:**
  - Two tables, as today — rejected for the reason above.
- **Linked technical notes:** —
- **Driven by findings:** F5, F32
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow; Edge Cases and Failure Modes; User Interactions

### D11: Theme problems warn and never stop the program

- **Question:** What happens when a theme contains a selector that cannot be read, or a value that does not fit?
- **Status:** Replaced by D32. Kept for the history.
- **Decision:** The problem produces a theme warning and the offending rule or entry is ignored. The program keeps
  running. This holds for theme classes and theme files alike. Each distinct problem warns once per theme, no later
  than the first time the rule or entry would have been used. The problems are a fixed list: a selector that cannot be
  read, an empty rule value, a part of a value that is not a word or a colour, a loop among named colours, a decoration
  entry that does not end in a declared slot, and a form that does not fit its slot's kind. No lookup reaches an entry
  that does not end in a declared slot, so only the self-check reports that one. A theme's self-check reports exactly
  these as theme warnings, checking both forms of every entry for the slots declared so far. It raises a loop as an
  error that names the loop, as today, after it has reported every other problem.
- **Rationale:** A theme can come from a file the end user wrote, and a bad file must not stop the tool.
- **Evidence:**
  - Operator: "B, because they can come from external json files, and that shouldn't break a program".
  - Codebase: bad colour codes and loops already warn instead of raising, and the self-check exists for tests
    (`yuio/theme.py:1195-1222`, `:1273-1326`). Today the self-check warns on empty keys and values first and raises on
    a loop last.
- **Rejected alternatives:**
  - Fail when the theme class is defined — rejected by the operator.
  - Warning on every lookup that meets the problem — rejected because a widget that redraws would repeat the warning
    on each draw. Today a problem warns once per path, because results are cached.
  - Reporting a word that no rule defines — deferred, not rejected. See the specification's deferred section.
- **Linked technical notes:** —
- **Driven by findings:** F7, F8
- **Dependent decisions:** D16
- **Referenced in spec:** — (replaced by D32)

### D12: Rendering code opens scopes and reads slots

- **Question:** What does rendering code do in place of looking up a path?
- **Status:** Stands. A generic component now takes a scope from its caller, under D27. A component reads a slot
  object, under D26, and no longer names a slot.
- **Decision:** Rendering code can do three things. It opens a scope, with a name and attributes, around a block of
  work. It asks for the style of a named leaf under the open chain. It draws a slot by naming it. An object that prints
  itself renders under the chain of whatever asked for it, and a context made inside a widget starts from the widget's
  open chain. A component measures and draws with the same chain and the same slot text.
- **Refined in round two:** Reading the colour slot returns the finished colour of the open scope. The reference names,
  for each built-in slot, the scope it is read in and the leaf it is coloured with.
- **Refined during implementation planning:** The drawing context keeps no current colour, under D38. Placed text is
  laid over the colour of the place, under D39. A context gives a key for kept text, under D40.
- **Rationale:** These three operations replace every lookup the inventory found. The nesting rule is what lets a rule
  that names the help bar reach a value description drawn inside it.
- **Evidence:**
  - Inventory: about 170 lookups outside the theme module, all of them one of three shapes: a block that shares a
    prefix, a single leaf, or a decoration.
  - Codebase: a widget's drawing context already creates the context that objects are rendered with
    (`yuio/widget.py:1085-1110`).
- **Rejected alternatives:**
  - Passing a full chain on every lookup — rejected because the caller would have to know its own surroundings, which
    is the fault in paths.
- **Linked technical notes:** —
- **Driven by findings:** F21, F25
- **Dependent decisions:** D14
- **Referenced in spec:** Primary Flow; User Interactions; Coordinations

### D13: Fragments keep their spelling and become attributes

- **Question:** What happens to the values application code passes today that end up inside a path?
- **Decision:** They keep their spelling and become attribute values: message tag, heading level, ruler weight, syntax
  name, option colour tag and task status. A custom value keeps working, because an attribute accepts any text.
  Values are compared as case-sensitive text and are never read as selector syntax. A value that is not a plain word
  still opens its scope, but no selector can test it.
- **Rationale:** Application code does not change, and the open-ended values that are spliced into paths today stay
  open-ended.
- **Evidence:**
  - Inventory, public parameters: message tags (`yuio/io.py:3110-3145`), heading level and ruler weight
    (`yuio/string.py:4041-4080`), syntax names (`yuio/hl.py:291-316`), option colour tags
    (`yuio/widget.py:3522`, `:3949-3998`), task status (`yuio/widget.py:4873-4936`).
- **Rejected alternatives:**
  - Turning each fragment into a scope name — rejected because a selector could then not tell a tag from the thing that
    carries it.
- **Linked technical notes:** —
- **Driven by findings:** F9
- **Dependent decisions:** —
- **Referenced in spec:** Edge Cases and Failure Modes; User Interactions

### D14: Highlighters render inside the chain of their caller

- **Question:** How does highlighted code take part in the chain?
- **Decision:** A syntax highlighter receives the rendering context instead of a bare theme, and renders under the
  chain of whatever asked for it. Token names keep their spelling, and each step of a token name opens a nested scope.
  Custom highlighters written for version 2 must be updated.
- **Rationale:** A theme can only restyle code by where it appears if the highlighter knows where it is. A bare theme
  carries no chain.
- **Evidence:**
  - Codebase: highlighters take a theme and build paths from a token name and a syntax name
    (`yuio/hl.py:291-316`, `:583-585`).
- **Rejected alternatives:**
  - Leave highlighters on a bare theme — rejected because highlighted code could then never be restyled by context,
    which is the first symptom in U-19.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions

### D15: Scope and slot names come from an audit

- **Question:** Which scopes and slots does Yuio itself define?
- **Status:** Stands. Slots are objects with kinds under D26, so the naming criterion covers scopes, inline tags,
  token names and colour names. The audit also names the colour entries of D23.
- **Decision:** This specification does not name them. An audit of today's entries produces the list of built-in
  scopes, their attributes, the built-in slots and the slot kinds. The maintainer reviews the audit before any
  rendering code changes. The audit is complete when all of these hold:
  - Every colour entry and decoration entry in today's default theme has a recorded equivalent chain, or a recorded
    removal whose reason shows that no output uses the entry. For each entry the record also holds what today's
    default theme produces on each kind of terminal D19 names, captured before the change. The record is in a form a
    test can read.
  - Every slot has a kind, and every kind says whether empty text fits it.
  - No built-in name carries two unrelated meanings. This covers scopes, inline tags, token names, named colours and
    slots, which share one set of names.
  - Each built-in contextual rule has more conditions than every built-in general rule it has to beat, and sets every
    attribute it has to flatten.
  - Built-in general rules are as short as D20 asks.
  - The result is published as the reference, showing for each component the scopes it opens and how they nest.
- **Refined after the audit:** The inventory has run, and its reports are in [scope-audit/](scope-audit/). The rules
  the names follow are in D34, and the vocabulary and a family-level table of equivalents are in
  [scope-model.md](scope-model.md). The entry-by-entry record, the slots' kinds and the check on rule conditions are
  still owed.
- **Refined in round two:** The record gives each entry's whole chain, from the outermost scope to the leaf, with its
  attributes, and for a decoration the scope the slot is read in. It lists the help bar's muting as a chain of its own,
  because code does that today. The audit also settles, for each slot, the leaf it is coloured with and where it is
  imported from, and it renames today's colour names that are not plain words.
- **Rationale:** The names are the public vocabulary of the new model, and the operator wants to choose them
  deliberately. Accounting for every existing entry is also what lets the default look stay the same.
- **Evidence:**
  - Operator, withdrawing a scope name from the decisions: "we'll need to audit existing rules and figure out which
    scopes we want, exactly".
  - Inventory: the default theme holds roughly 230 colour entries and two decoration tables of about 70 entries each
    (`yuio/theme.py:1390-1823`).
  - Codebase, for the naming criterion: one name already serves as both a highlighter token and an inline tag, and
    another as both a token and a help-bar part (`yuio/hl.py:1162`, `yuio/theme.py:1345`, `:1686`).
- **Rejected alternatives:**
  - Naming the scopes in this specification — rejected by the operator.
- **Linked technical notes:** —
- **Driven by findings:** F1, F2, F10, F11, F13, F20, F25, F31, F35
- **Dependent decisions:** D19, D20, D34
- **Referenced in spec:** User Interactions; Coordinations; Out of Scope; Open Items

### D16: Theme files use the same tables

- **Question:** Does a theme loaded from a file follow the new model?
- **Status:** Narrowed by D28, then by D36: a theme file sets colours only. D28 also places a file's entries after every
  class's block, not only after the default theme's.
- **Decision:** A theme file supplies rules and decoration entries in the same selector language a theme class uses. A
  bad entry is skipped with a warning. A file's entries count as later than the default theme's, and later than those
  of the files it includes.
- **Rationale:** The operator expects themes to come from files, and gave that as the reason for D11.
- **Evidence:**
  - Operator: "they can come from external json files, and that shouldn't break a program".
  - Codebase: the loader passes a file's tables straight into the theme and already warns on a file it cannot read
    (`yuio/theme.py:1879-1954`). It is marked as not ready for use, and its import cycle is tracked as U-15.
- **Rejected alternatives:**
  - Leave the loader on the old tables — rejected because the old tables no longer exist.
- **Linked technical notes:** —
- **Driven by findings:** F15
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States

### D17: Terminal adaptation keeps set unless overridden

- **Question:** How does a theme adjust itself to a terminal under the new model?
- **Status:** Replaced by D25. Kept for the history.
- **Decision:** A theme may add rules when it is adjusted for a terminal. An added rule counts as defined by the theme
  class that added it. A rule with the same selector in a more derived theme replaces it, and one in a less derived
  theme loses to it.
- **Rationale:** This facility exists today and the default theme depends on it. Keying it by selector is the direct
  translation.
- **Evidence:**
  - Codebase: the facility and its use for terminal colours and low-priority colours
    (`yuio/theme.py:1083-1105`, `:1825-1876`). A value set this way is recorded against the class that set it and
    yields to a more derived class (`yuio/theme.py:651-664`).
- **Rejected alternatives:**
  - Terminal facts as attributes on an outermost scope, so that rules could test them — rejected because the default
    theme computes colours from the terminal's palette, which a rule cannot express.
- **Linked technical notes:** —
- **Driven by findings:** F15
- **Dependent decisions:** —
- **Referenced in spec:** — (replaced by D25)

### D18: No compatibility layer for v2 themes

- **Question:** What does a theme written for version 2 get?
- **Decision:** Nothing. Old tables and paths are not translated, produce no dedicated warning, and get no path-by-path
  migration table. The release notes describe the new model and name what replaces each removed parameter.
- **Rationale:** No version 2 themes are in use, so handling them would serve nobody.
- **Evidence:**
  - Operator: "replace, v3 can break things freely", and later "Don't care about v2 themes. There aren't any in the
    wild".
- **Rejected alternatives:**
  - A warning that names the replacement tables — proposed during the interview and rejected by the operator.
  - A path-by-path migration table — dropped for the same reason.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions; Out of Scope

### D19: The default look does not change

- **Question:** Does output look different after this work, and what shows that it does not?
- **Decision:** The default theme produces the same colours and decoration text as it does today. Two checks show the
  default look holds. First, for every colour and decoration text today's
  default theme produces, the new default theme produces the same one for the equivalent chain. This holds on Unicode
  and ASCII terminals, with and without full colour support, and with a dark, light or unknown background or no
  reported colours. The audit's record supplies the equivalent chain and today's result, captured before the change.
  Second, Yuio's rendering tests keep their recorded output after their shared test theme is rewritten by the same
  record, which shows that components open the chains the record names. Where no test records colours, as for most
  widgets and messages, nothing checks this automatically.
- **Refined in round two:** The check covers exactly the chains the record lists, and compares finished colours before
  they are reduced to what a terminal can show. It runs on the copy adjusted for each kind of terminal the default theme
  tells apart: one that reported no colours, and one that did, with or without full colour support and with a dark,
  light or unknown background. Unicode and ASCII results are compared separately. Under the default theme a
  description's value inside the help bar gets the bar's colour, and outside the bar it keeps its highlighting.
- **Rationale:** The work changes how output is addressed. A changed look would be an unrequested second change. The
  check needs two parts because the rendering tests do not draw with the default
  theme, so on their own they say nothing about the default look. Today's result has to be captured before the change
  because colour paths are removed outright (D1). The terminal cases are the ones the default theme tells apart when it
  adjusts itself.
- **Evidence:**
  - Work item: U-19 records "Impact: none for the defaults".
  - Codebase: the recorded suites and the screen tests draw with a small test theme that does not derive from the
    default theme (`test/conftest.py:40-150`). Roughly 1,050 recorded outputs cover documents, Markdown,
    reStructuredText, highlighting and tracebacks, colours included (`test/regression_data/`). Messages, tasks, logs and
    widgets are drawn by screen tests, which record colours in about fifteen assertions: three in
    `test/test_widget.py` and the rest in `test/test_io.py`.
  - Codebase: the default theme adjusts itself by whether the terminal has full colour support, whether it reported
    its colours, and whether its background is dark, light or unknown (`yuio/theme.py:1825-1876`).
  - Codebase: the help bar strips a description's colours in code, whatever the theme (`yuio/widget.py:1813-1821`).
    The test that fixes this (`test/test_widget.py:4623-4689`) uses a theme derived from the test theme, which derives
    from the base theme and not from the default theme (`test/conftest.py:41`). Under D22 that theme gains a rule
    that names the help bar. By the audit criterion on contextual rules in D15, the default theme's own muting rule
    has more conditions than every built-in general rule it has to beat.
- **Rejected alternatives:**
  - Recorded output alone as the check — this was the draft's claim. It was withdrawn after review, because that
    output is drawn with the test theme.
  - Revising default colours while the entries are being audited — rejected because nothing asks for it.
- **Linked technical notes:** —
- **Driven by findings:** F1, F10, F35
- **Dependent decisions:** D22
- **Referenced in spec:** Outcome; Coordinations; Out of Scope

### D20: Built-in general rules stay short

- **Question:** What keeps a theme author's contextual override from losing to a default rule under D6?
- **Decision:** Writing a built-in rule's own selector with a context in front always outranks that rule. Beyond that
  guarantee, Yuio's own general rules use the shortest selector that identifies the thing, so a shorter contextual
  selector usually works too. The audit applies this to every built-in rule.
- **Rationale:** Under counting, a default rule with many conditions would beat a shorter override. Keeping defaults
  short is what makes the operator's own example work. "Short" has no fixed number, so the guarantee is stated
  separately from the guidance.
- **Evidence:**
  - Operator's example: `widget help usage *` for the blanket, `widget help usage punct` for a highlight on top.
- **Rejected alternatives:**
  - A flag that lets one rule override all others — rejected because short defaults solve the same problem with no new
    concept.
  - A fixed ceiling on the conditions in a built-in selector — rejected because the right number is not known before
    the audit.
- **Linked technical notes:** —
- **Driven by findings:** F1, F20
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions

### D21: Lookups outside rendering agree with rendering

- **Question:** How does a theme author, or a test, find out what a theme gives a piece of output without drawing it?
- **Status:** Rewritten in round two. The first form let a theme be asked about a chain written as text. That needs
  attributes in strings, which D29 deferred.
- **Decision:** A colour can be read from a theme by name. To ask what a chain gets, a test makes a rendering context
  from a theme and a description of a terminal, with no output attached, opens the scopes and asks there. The context
  decides which adjusted copy of the theme is used, and whether Unicode or ASCII forms come back. Reading the colour
  slot returns the finished colour of the open scope, before it is reduced to what the terminal can show.
- **Rationale:** Under the new model a lookup needs a chain, and attributes exist only where code opens a scope. A
  rendering context is therefore the one place a chain can be built. Asking there is the operation rendering performs,
  so the answer cannot drift from what is drawn.
- **Evidence:**
  - Codebase: about 100 direct lookups in the theme tests (`test/test_theme.py`), and direct lookups in the examples
    (`examples/io_colored_output.py:91`).
  - Codebase: a rendering context can already be made over a terminal description with no output attached
    (`yuio/string.py:2340-2349`).
- **Rejected alternatives:**
  - A lookup on the theme that takes a chain written as text — the first form of this decision. Dropped under D29.
- **Linked technical notes:** —
- **Driven by findings:** F19, F36
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions

### D22: The help bar is muted by a rule in the default theme

- **Question:** Does the help bar show a description in the bar's own colour under every theme, or only where a theme
  says so?
- **Decision:** The muting is a rule in the default theme. A theme that derives from the default theme inherits it. A
  theme built from scratch shows a description's own colours in the help bar unless it adds such a rule. The help bar
  itself strips nothing under any theme.
- **Refined in round two:** The muting rule names the colour to use. In the default theme it shares a named colour with
  the bar's own rule. A rule cannot say "take the surrounding colour", and a colour value that means that is deferred.
  The existing test's theme gains a muting rule that ends in a part matching the scopes inside the description, has more
  conditions than the general rule it has to beat or as many and a later place, sets every attribute that rule sets,
  and names the bar's colour.
- **Rationale:** U-19 asks for a theme-level answer to the stripping. Muting under every theme would need Yuio's base
  theme to carry a rule that every theme inherits, and the bar's colour to be a named colour in every theme so that the
  rule has something to refer to. That keeps part of the workaround in a different place.
- **Evidence:**
  - Operator, asked whether a from-scratch theme that colours a description's values shows them in that colour in the
    help bar or in the bar's own colour: "A", the option under which muting is a rule in the default theme and a
    from-scratch theme decides for itself.
  - Work item: U-19 "Wants a theme-level answer". SMELL-A18 expects "a theme-level answer ... so neither the stripping
    nor the second parameter is needed".
  - Codebase: today the help bar strips a description's colours in code, whatever the theme
    (`yuio/widget.py:1813-1821`). One test fixes that behaviour with a theme that does not derive from the default
    theme (`test/test_widget.py:4623-4689`, `test/conftest.py:41`). That theme gains a rule that names the help bar.
- **Rejected alternatives:**
  - Muting under every theme, as today — the synthesis pass wrote this into the specification, and the operator
    rejected it. It needs a rule in the base theme and a named colour for the bar in every theme.
- **Linked technical notes:** —
- **Driven by findings:** F1, F26, F35
- **Dependent decisions:** —
- **Referenced in spec:** Outcome; User Interactions; Coordinations

## API revision

The operator asked to pin the public API before implementation planning. The decisions below were settled in that
conversation, after the review round. They replace parts of earlier decisions, and each one says which. Each earlier
decision they touch carries a status line that points here. The specification was rewritten to match.

### D23: Colours live in their own table

- **Question:** Do named colours share the rules table, as D7 had it, or live apart?
- **Decision:** A theme has a table of colours, separate from its rules. It maps a name to a colour value. A word in
  any value names an entry of this table, by plain lookup. A derived theme replaces an entry by defining the same name.
  This replaces D7's single table and its "a bare name doubles as a named colour".
- **Refined in round two:** A word is looked up when output asks for the colour, against the theme as it finally is. A
  rule written in a base class therefore sees a colour that a derived theme or a terminal adjustment replaced. A
  colour's name is a plain word, and a name that is not one fails when the theme is defined.
- **Refined after round two:** An empty colour text names no colours and sets nothing, in a rule or in the colours
  table. It is not a mistake, under D32.
- **Rationale:** A colour is looked up by exact name, so order means nothing and replacing by key is what an author
  wants. A rule takes part in ranking, where order matters and replacing by key puts a derived entry at its base's
  position. One table cannot do both. The split also removes four things the review had to patch: a lone wildcard
  leaking into named colours, a scope name colliding with a colour name through one rule, the need to decide when two
  selectors are the same, and "set unless overridden" for rules.
- **Evidence:**
  - Operator: "we'll lose ordering if a key is overridden by a theme's descendant. Sometimes overrides are desired,
    e.g. when overriding color token such as `magenta`, and sometimes they aren't. Maybe we need to split off color
    tokens from color rules? I.e. tokens are more similar to css variables in this model".
  - Codebase: merging a class's table into its base's keeps an overridden key at the base's position
    (`yuio/theme.py:804-812`).
  - Codebase: a path is resolved at first lookup today, not when it is written (`yuio/theme.py:1184-1256`). The theme
    files of the documentation build use colour names with a slash, which the audit renames
    (`docs/source/_tapes/theme.json`).
- **Rejected alternatives:**
  - One table, as in D7 — rejected by the operator for the ordering problem above.
- **Linked technical notes:** —
- **Driven by findings:** F30, F31
- **Dependent decisions:** D24, D25
- **Referenced in spec:** Alternate Flows and States; Edge Cases and Failure Modes; User Interactions; Out of Scope

### D24: Every colour name is also a scope name

- **Question:** With colours in their own table, how does an inline tag such as one for bold text get its colour?
- **Decision:** Every colour name is also a scope name, with no entry needed in the rules table. Text inside a scope
  with a colour's name gets that colour. It behaves as a rule for that bare name placed before every written rule, so a
  written rule for the same name stacks on top of it.
- **Refined in round two:** The automatic rule counts as a rule with one condition. A rule made only of wildcards ranks
  below it. Every written rule that matches with at least one condition wins over it for what it sets: by count when it
  has more, and by position when it has one, as a written rule for the same bare name does. It follows the colour when a
  derived theme replaces it. A colour whose name matches a scope a component opens colours that scope, and nothing
  reports it.
- **Rationale:** Without this, the base theme would need a rule beside each colour, about 25 pairs. With it, any colour
  works as an inline tag, as it does today, and a custom tag stays one entry.
- **Evidence:**
  - Operator: "Maybe creating scopes from colors can be done automatically?"
  - Codebase: any entry of today's colour table works as an inline tag (`yuio/string.py:1742-1750`).
- **Rejected alternatives:**
  - A written rule beside every colour in the base theme — rejected as repetition with no benefit.
- **Linked technical notes:** —
- **Driven by findings:** F30, F31
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States; Edge Cases and Failure Modes; User Interactions

### D25: A theme keeps one block per class, and rules stack

- **Question:** What happens when a derived theme writes a selector its base also has, and where do rules added at run
  time go?
- **Decision:** Everything a theme class contributes belongs to that class's block: its class body first, then what
  its initialiser and its terminal adjustment add. Blocks are ordered from base to derived and are never merged by key.
  A call made from outside any class lands in a final block after all of them. Rules stack: a later rule with the same
  selector does not remove an earlier one, so both match and the later one wins only for the attributes it sets. A
  colour is read from the most derived block that has it. This replaces D17, the meaning of "later" in D6, and the
  rows about a derived rule replacing a base rule and about two selectors being the same.
- **Refined in round two:** Order decides only between rules with the same number of conditions. Blocks follow the
  class's linearised ancestry, base first, each class once, so with two bases the one listed first comes later. A class
  that writes no table of its own does not repeat its base's. An addition belongs to the class whose creation or
  adjustment is running, whichever helper makes the call. The outside block is last in the original and in every
  adjusted copy. It is copied with the theme, and additions to a copy never reach the original. A colour is read from
  the last block that has it, and from the last entry for it within that block, so a derived class's colour wins on
  every terminal over one a base class sets while it is adjusted. A colour cannot be removed, only replaced. A selector
  written twice in one class's table is the language's repeated key: only the last value exists.
- **Rationale:** With blocks, a subclass's rule is later than anything its base added at run time, which is the order
  the operator wanted. Reading a colour from the most derived block makes a separate "set unless a subclass defines
  it" operation unnecessary: an ordinary set made inside a base class already yields to a subclass. Stacking needs no
  notion of two selectors being the same.
- **Evidence:**
  - Operator: "I guess it can append a rule to the block for a class that's being initialized, so subclasses can
    override rules that are set in init/for_term?"
  - Stated to the operator: a derived theme's rule that sets only a colour, over a base rule that sets bold and a
    colour, gives bold in the new colour. No objection.
  - Codebase: the theme already records which class's initialiser or terminal adjustment is running
    (`yuio/theme.py:766-799`, `:915-927`).
  - Codebase: tables are collected over the class's linearised ancestry, base first, reading each class's own table and
    never a table it inherited (`yuio/theme.py:804-812`). A copy made for a terminal carries the original's tables and
    leaves the original alone (`yuio/theme.py:932-988`).
- **Rejected alternatives:**
  - The same selector replaces the base's rule — rejected because it needs a test for two selectors being the same and
    a choice of where the replacement sits, and a differently spelled selector that matches the same scope would stack
    anyway.
  - A list of pairs in place of a table per class — offered as the stricter spelling. The table per class is kept as
    the way one block is written, because repeating a selector inside one class is pointless.
- **Linked technical notes:** —
- **Driven by findings:** F29
- **Dependent decisions:** D26
- **Referenced in spec:** Alternate Flows and States; Edge Cases and Failure Modes; User Interactions

### D26: A slot is a typed property that rules set on scopes

- **Question:** What is a slot, and how does a theme give it a value?
- **Status:** Stands, except that the separate decorations table is gone. Slot values are declarations in the one
  rules table, under D30, and whether a slot inherits is given by D31. When a mistake fails and when it warns is given
  by D32.
- **Decision:** A slot is a property with a typed value, the counterpart of a property in a stylesheet. Slot kinds are
  classes, one per value type: text, a single cell, a run of frames, a ruler's parts, a table's parts. Whoever draws a
  decoration declares a slot object for it. A theme's decorations table maps a selector to a list of slot values, each
  made by calling the slot with a value and an optional ASCII alternative of the same type. The selector for
  "everywhere" is the wildcard, which also applies when no scope is open. A slot value is not inherited by nested
  scopes: a component reads a slot for the scope it has open. A slot opens no scope of its own, has no string
  identifier and needs no registry. The component colours the decoration with a leaf scope it chooses. A value that
  does not fit fails when the slot is called, which for a theme class is when the class is defined. Third parties add
  slots by declaring them and add kinds by subclassing. This replaces D9's declaration and matching rules, the tuple
  form in D10, and the part of D11 about a decoration value that does not fit.
- **Refined after the audit:** A gradient is one more kind, under D35. The kind for a table's parts is deferred,
  under D37.
- **Refined in round two:** Several components may read one slot. Yuio's own slots are public objects, and the reference
  says where each is imported from. When nothing sets a slot, a read returns the kind's unset value, and every component
  copes with it, as components cope with a missing decoration today. Whether a theme may write an empty value is a
  separate matter that each kind decides. Type checkers reject a value of the wrong type for the kind, an ASCII
  alternative given to a kind that takes none, and an alternative of a different type from the value. Width, emptiness
  and whether an alternative is plain ASCII are checked when the slot is called. A read needs no cast.
- **Rationale:** Seeing a slot as a property gives the table the shape of a stylesheet rule and lets one mechanism
  cover both the decorations that vary by context and the ones that never do. Calling the slot binds a value to its
  type where the theme is written, so a type checker checks the entry and the requirement is declared once. Structured
  values let a ruler or a table be one slot instead of a family of keys.
- **Evidence:**
  - Operator: "Stating requirement at the read risks drift."
  - Operator: "I'd say B, and target decorations by slot's id. This will let us give hr and table their own slots",
    with a sketch of a generic slot class, kinds as subclasses, and a slot called with a value.
  - Operator: "Changing decorations per context is a known case, but I never needed to change hr/table/spinner/etc.
    per context", and on excluding third parties from creating slots: "ugh!"
  - Operator: "how slot maps onto css? Is it a property? If so, B sounds better. And I'm not convinced that slot needs
    a stable string id".
  - Codebase: one decoration is read in three places today, which is where a requirement stated at each read would
    drift (`yuio/string.py:3932`, `:4092`, `yuio/desc.py:573`). Spinner frames and the bar's transition are indexed by
    character (`yuio/widget.py:4986-5021`).
  - Codebase: components already guard against a decoration that is missing or empty (`yuio/widget.py:4980-4996`,
    `yuio/desc.py:573`).
- **Rejected alternatives:**
  - No slot object, with the requirement stated at each read — rejected by the operator for drift.
  - Slots used only by readers, with plain values in themes — rejected by the operator in favour of typed values in
    theme definitions.
  - A flat list of entries that each carry their own selector — replaced by the table grouped by selector once the
    slot was understood as a property.
  - A string identifier on every slot — rejected by the operator. Nothing in Python needs it.
  - Global decorations in a separate place — rejected because the wildcard selector covers them and third parties
    keep the ability to add slots.
- **Linked technical notes:** —
- **Driven by findings:** F25, F32, F34
- **Dependent decisions:** D27, D28
- **Referenced in spec:** Outcome; Primary Flow; Edge Cases and Failure Modes; User Interactions

### D27: A generic widget is told what it is by a scope

- **Question:** How does a generic widget, such as a line of text with a marker in front, know which marker to draw?
- **Decision:** Its caller passes a scope. The widget opens that scope, reads its own marker slot there, and colours
  the marker with a leaf scope of its own. The caller passes nothing else.
- **Refined in round two:** The caller's scope is the innermost one open when the component reads its slot. Given no
  scope, the component draws no marker, which is what a missing decoration key means today.
- **Rationale:** One parameter says what the line is, and the marker's text, the marker's colour and the line's colour
  all follow from it. This is U-19's second symptom.
- **Evidence:**
  - Stated to the operator twice, as the recommended option and then as settled. No objection.
  - Codebase: today the caller passes a decoration key and a colour path by hand (`yuio/io.py:1833-1844`).
  - Codebase: a line or a text block given no decoration key draws no marker (`yuio/widget.py:2640-2646`).
- **Rejected alternatives:**
  - The caller passes a slot it declared — rejected because the line's text colour would still need a second
    parameter.
- **Linked technical notes:** —
- **Driven by findings:** F25
- **Dependent decisions:** —
- **Referenced in spec:** Outcome; Edge Cases and Failure Modes; User Interactions

### D28: Theme files do not set decorations, and their future is open

- **Question:** Can a theme file set a decoration?
- **Status:** Narrowed by D36: a theme file sets colours only and writes no rules. Before that, with one rules table
  under D30, a rule in a theme file could set a colour only. If theme files are
  removed, the rule in D32 that a file's bad entries only warn goes with them.
- **Decision:** Not for now. A theme file sets colours and rules only. Whether theme files stay at all is undecided.
  This narrows D16.
- **Refined in round two:** A file's entries are additions from outside any class. They land after every class's block,
  so a colour from a file replaces a class's colour of the same name. A file's entries come after those of the files it
  includes. An entry whose value is not a colour is skipped whole, with a warning, when the file is loaded.
- **Rationale:** A file cannot refer to a slot object, so setting decorations from a file would force every slot to
  carry a name. The loader is still marked as not ready for use, so nothing in use loses this.
- **Evidence:**
  - Operator: "not for now; I'm not sure we'll keep theme file at all".
  - Codebase: the documentation build loads theme files today, to give its recorded terminal sessions fixed colours.
    Those files set colours only (`docs/source/_tapes/theme.json`, `docs/source/_tapes/theme_custom.json`,
    `docs/source/_tapes/_config.tape:11`).
- **Rejected alternatives:**
  - An optional name on a slot, used only by files — deferred until theme files are confirmed to stay.
- **Linked technical notes:** —
- **Driven by findings:** F37
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States; Edge Cases and Failure Modes; Coordinations; Out of Scope; Deferred (YAGNI)

### D29: Scopes written as strings hold names only

- **Question:** Where a scope is given as a string, such as a widget's scope parameter or an inline tag, can the string
  carry attributes?
- **Decision:** No. Such a string holds one or more names, nested in the order written. Attributes exist only where
  code opens a scope. A variant that a string has to express is a nested name. A test that asks what a chain with
  attributes gets opens those scopes in a rendering context and asks there. Opening a scope with a name that is not a
  plain word is an error.
- **Refined in round two:** In such a string each name sits directly inside the one before, where a space in a selector
  means "anywhere inside". A string that is not a list of plain words fails at the call that receives it. An inline tag
  is the exception and is printed as written. A colour code is no longer accepted where a colour is named, so the caller
  passes a colour value there. No such use of a code was found in the package, its examples or its documentation.
- **Rationale:** Nothing needs attributes in strings yet. A chain written as text would be the selector syntax without
  the wildcard and without "directly inside", read by the same parser, so the choice is about need and not cost. Every
  string valid now stays valid if attributes are added later.
- **Evidence:**
  - Operator: "Probably A, although I don't see why we need a second grammar if we already have grammar for queries;
    is it any different?" The answer given: it is not a different grammar. The differences are that a space would mean
    "directly inside" in a chain, and that a chain supplies values where a selector tests them.
  - Codebase: inline tags already hold names separated by spaces (`yuio/string.py:1652-1660`, `:1742-1750`).
- **Rejected alternatives:**
  - Attributes in strings now — deferred, not rejected. See the specification's deferred section.
- **Linked technical notes:** —
- **Driven by findings:** F27, F31
- **Dependent decisions:** —
- **Referenced in spec:** Edge Cases and Failure Modes; User Interactions; Deferred (YAGNI)

### D30: Colour is a slot, and one rules table holds every declaration

- **Question:** With colours in their own table and slots as typed properties, do colour rules and decoration rules
  still need separate tables?
- **Decision:** No. Colour is a slot like any other, and a theme has one rules table. A rule's value is one declaration
  or a list of them. A slot value is a declaration, and so is a plain string or a colour value, which is shorthand for
  the colour slot. Each slot a rule sets is ranked and resolved on its own. One operation reads any slot for the scope
  that is open, and asking for the colour of a named leaf is shorthand for reading the colour slot in a leaf scope. The
  ASCII alternative belongs to the kinds that hold text, because each kind defines its own call. This removes the
  separate decorations table of D26.
- **Refined in round two:** Declarations in one rule's list apply in the order written: colours overlay in order, and
  for any other slot the last value wins. A rule's value that is not a colour, a slot value or a list of those fails
  when the theme is defined. An empty list is not a mistake: it is a rule that says nothing, and it takes no part in
  working out any value. The synthesis pass had made it fail at definition, and the operator overturned that: "I'd say
  it's a rule that says nothing. We can skip it from resolving, but it's not an error."
- **Rationale:** A rule in a stylesheet is a selector with a list of declarations, and colour is one of the
  properties. The operator rejected this shape earlier, when a marker was an untyped extra that any rule could carry.
  A typed slot is what makes it sound, because every declaration names the property it sets. The shorthand keeps a
  rule that only sets a colour as short as it is today, which matters for the couple of hundred such rules in the
  default theme.
- **Evidence:**
  - Operator: "with color tokens being separate, what if color is a slot?", with a sketch of one rule that sets a
    colour and a marker, and: "We can add a function on Slot (or SlotValue) to resolve final value. That will also get
    rid of awkward `ascii` present where it's not needed".
  - The shorthand, the single read operation and the per-kind call were stated to the operator. No objection.
  - Codebase: about 230 colour entries in today's default theme set a colour and nothing else
    (`yuio/theme.py:1529-1823`).
- **Rejected alternatives:**
  - Two tables, one for colours by selector and one for decorations — the shape D26 had. Replaced once colour was
    seen as one more property.
  - Requiring the colour slot to be spelled out in every rule — rejected because most rules set only a colour.
- **Linked technical notes:** —
- **Driven by findings:** F27, F30
- **Dependent decisions:** D31
- **Referenced in spec:** Outcome; Primary Flow; Edge Cases and Failure Modes; User Interactions

### D31: A slot that inherits says how values combine

- **Question:** Colour inherits from the enclosing scope and layers across matching rules, and a decoration does
  neither. How does a slot say which it is?
- **Status:** Replaced by D33, which splits the single combining operation into two and drops the neutral starting value
  this decision's round-two refinement had added. Kept for the history.
- **Decision:** There are two sorts of slot. A plain slot takes the highest-ranked usable value whole and takes nothing
  from the enclosing scope. An inheritable slot states how a lower value and a higher value combine into one. Its value
  for a scope is the enclosing scope's value, combined in turn with each matching rule's value from the lowest rank to
  the highest. Colour is the built-in inheritable slot, and its combining is today's overlay, one attribute at a time.
  Each value is first resolved for the theme and the terminal: colour words are looked up, and a text value takes the
  form the terminal can show.
- **Refined in round two:** Combining takes the lower value first and the higher value second. The outermost scope
  starts from the kind's unset value, and combining the unset value with a value gives that value. Values are resolved
  for the theme and the terminal before they are combined. Reviewers called the extension point a candidate for
  deferral, since colour is the only inheritable kind today. It stays, because the operator's own sketch makes it an
  abstract method on a public class.
- **Rationale:** One combining step covers both things that set colour apart, layering across rules and inheriting
  from the enclosing scope. A plain slot needs neither, so it carries no extra method.
- **Evidence:**
  - Operator: "I'd say we need `class InheritableSlot(Slot): @abstractmethod def combine(self, lhs, rhs): ...` that
    handles layering."
  - Codebase: an outer colour and an inner colour combine by overlay today, taking each attribute from the inner one
    when it is set (`yuio/color.py:383-393`).
- **Rejected alternatives:**
  - One slot class with a flag for inheriting and a default way to combine — rejected by the operator's sketch, which
    keeps the plain slot free of the method.
  - Decorations that inherit — rejected in D26: a component reads a decoration for the scope it has open.
- **Linked technical notes:** —
- **Driven by findings:** F32, F33
- **Dependent decisions:** —
- **Referenced in spec:** — (replaced by D33)

### D32: A theme mistake fails at definition, and a problem during output warns

- **Question:** When does a theme mistake stop the program, and when does it only warn?
- **Decision:** A mistake found while a theme is being defined fails there. That covers a selector that cannot be read,
  a colour written as text that is empty or malformed, and a slot value that does not fit its kind, in a theme class's
  tables and in what the class adds in code. A problem that can only be found while output is being produced warns
  once per theme, and the program carries on. A loop among colours is the one such problem, because a derived theme
  can close a loop. Anything in a theme file warns and is skipped. The self-check raises a loop as an error that names
  it, as today, and has nothing else to report. This replaces D11.
- **Refined in round two:** A loop stays a warning, and the reason is corrected. The first reason given, that a loop can
  only be seen during output, was wrong. The operator's reasons stand in its place: there is no moment at which a theme
  is known to be finished, a later change can break a loop, and checking on every change costs too much. The warning
  names the colours in order and is issued once for each theme object, with a copy adjusted for a terminal counting as
  its own. The self-check looks at the theme it is asked about, which may be an adjusted copy. It raises the loop
  whatever the warning settings, and is silent when there is none. Each error names the text at fault. A theme class
  whose definition fails does not exist afterwards, and an addition made in code fails at the call. An error raised
  inside a terminal adjustment surfaces from the first output on that terminal, as today, with no special handling.
- **Refined after round two:** An empty colour text is not a mistake. A colour is written as a run of words, and an
  empty text is a run of none, so it sets nothing. The operator's rule: "do we allow specifying multiple colors in a
  string? if yes, "" means no colors. if no, "" is an error". Several words are allowed, so the empty text is allowed.
  The same reasoning makes an empty declaration list a rule that says nothing, which D30 records.
- **Rationale:** This is what the rest of Yuio already does: definitions fail, and output degrades with a warning.
  Themes warned for everything because colours are resolved at first lookup, which can be in the middle of drawing,
  where failing would break output. In the new design a theme's selectors, colour text and slot values can all be
  checked when the theme class is defined, so that reason is gone for them. The operator's original concern, that a
  theme file must not stop a program, is kept by the rule for files.
- **Evidence:**
  - Operator, on having no clear policy for warnings: "We don't have clear policy on warnings, and I'm not sure which
    to adopt here". After the survey below: "Ok, agree. Hold adding this rule, though, I'm still not entirely
    certain." The rule is therefore recorded for themes in this specification only. It is not written into the
    project's conventions.
  - Codebase: the package has 11 warning sites, 8 of them in the theme module (`yuio/theme.py:1200-1286`,
    `:1919-1927`). The other three are a flag that shadows a parent's flag (`yuio/cli.py:2606`), an unknown syntax
    name that falls back to no highlighting (`yuio/hl.py:376`), and a pending deprecation (`yuio/config.py:980`).
  - Codebase: definitions fail with an error in about 90 places across configuration, command-line, parser and
    highlighter definitions (for example `yuio/config.py:534-587`, `yuio/hl.py:531-555`).
  - Codebase: the test configuration does not turn warnings into errors, so a theme warning does not fail a test
    (`pytest.toml:12-15`).
  - Operator, on checking loops when they are written: "yes, but we don't know when to check. What if some theme
    adjustment updates colors; it creates a loop, then breaks it in the next call. Plus, we don't want to run this
    "heavy"-ish check on every color change."
  - Operator, on a mistake that appears only during a terminal adjustment: "Where this malformity comes from? And what
    kind of malformity?" The answer from the code: the default theme's adjustment sets colours from typed values, which
    cannot be malformed text (`yuio/theme.py:1836-1874`). The one realistic case is an ordinary bug in a branch that
    runs on some terminals, so no special rule was added. An adjustment runs at first output today, and an error in it
    surfaces there (`yuio/io.py:771-790`).
- **Rejected alternatives:**
  - Every theme problem warns, as D11 first had it — replaced, because most theme mistakes can now be found at
    definition and a warning can ship unnoticed.
  - Selectors and colour text warn while other slot values fail — rejected because it leaves two rules with a
    boundary inside one table.
- **Linked technical notes:** —
- **Driven by findings:** F27, F28
- **Dependent decisions:** —
- **Referenced in spec:** Edge Cases and Failure Modes; User Interactions; Open Items

### D33: The value of a slot has two levels and each has its own base class

- **Question:** How is a slot's value for a scope worked out, and how does a kind say which parts of that it takes
  part in?
- **Decision:** The value has two levels. First comes the scope's own value, from the rules that match the scope,
  taken in rank order. Then comes the final value: the own value against the enclosing scope's final value. A plain
  slot takes the highest-ranked usable value as its own value and takes nothing from the enclosing scope. A slot that
  stacks says how a lower-ranked value and a higher-ranked value become one, and that operation folds the matching
  rules' values into the own value. A slot that inherits says how the enclosing scope's value and the own value become
  one. These are two separate base classes, and a kind may be either, both or neither. Colour is both, and both of its
  operations are today's overlay, one attribute at a time. The theme gives each operation two real values only. A scope
  that no rule matches takes the enclosing scope's value as it is, for a slot that inherits, and the unset value
  otherwise. The outermost scope has no enclosing value. So neither operation has a neutral starting value. Values are
  resolved for the theme and the terminal before either operation. This replaces D31.
- **Rationale:** The two operations differ in kind. For colour they are the same overlay today, and because that
  overlay gives the same result however it is grouped, one fold that starts from the enclosing scope's value would
  agree with the two levels. It would stop agreeing if a colour could say "take the surrounding colour", which is
  deferred: that would act as a set value at the first level and as unset at the second. Keeping the levels apart now
  means that can be added later without changing what anything means. Separate classes also let the theme tell from a
  slot's type whether it has to look at the enclosing scope at all.
- **Evidence:**
  - Operator, checking the model: "color for scope `a b` is effectively `theme.color('a') | theme.color('a b')`", where
    the colour of one scope is a fold over the rules that match it.
  - Operator: "Then we need two base classes: one to encode fold's operation in `own`, another in `final`".
  - Operator, on a neutral value: "record absence of neutral value as yagni; if something needs it later, we can add
    new sub-classes, e.g. `DefaultStackingSlot` (name to be revised)".
  - Codebase: overlaying colours takes each attribute from the later one when it is set, which gives the same result
    however the overlays are grouped (`yuio/color.py:383-393`).
- **Rejected alternatives:**
  - One class with one combining operation, as in D31 — replaced, because one fold cannot keep the two levels apart.
  - Two operations with defaults on the plain slot — rejected because the theme could not tell from a slot's type
    whether it inherits.
  - A neutral starting value for either operation — deferred, not rejected. See the specification's deferred section.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow; Edge Cases and Failure Modes; User Interactions; Deferred (YAGNI)

## After the audit

The inventory half of the audit in D15 ran after the first commit of this plan. Five surveys mapped every place the
package draws something, what it is drawn inside, and what changes its look. Their reports are in
[scope-audit/](scope-audit/). The decisions below came out of the conversation about them.

### D34: Built-in names follow five rules

- **Question:** What rules do Yuio's own scope names, attribute names and span names follow?
- **Decision:** Five rules, with the vocabulary they give recorded in [scope-model.md](scope-model.md).
  1. A name says what a thing is, never where it is drawn or which variant it is, and means the same thing wherever it
     appears.
  2. A variant, a state and anything from run-time data is an attribute. A narrower kind that code names nests inside
     the broader one, as D2 and D14 already say for the steps of a token name.
  3. Place is nesting, and only nesting. A component opens its own scope and never names its container. A container
     may wrap a child in a scope that says what role the child plays.
  4. A block's own colour is its text, and its leading glyph is the `marker` part. There is no `text` part.
  5. Inline spans reuse the colour names of D24. No block or part takes a colour's name for something else.

  A word that means two unrelated things today is split, and one of the two gets a new name.
- **Refined after acceptance:** The proposal the operator accepted wrote the sub-kinds of a token as an attribute, such
  as `lit[kind=hex]`. That contradicted D2 and D14, which nest them. The vocabulary nests them, as `lit num hex`. Told
  of the change and asked whether nesting was right, the operator answered: "Looks good".
- **Rationale:** Today's paths mix what a thing is with where it is drawn, and the inventory shows the cost. A
  component cannot tell what it is drawn inside, one thing is styled through several paths, and values from callers
  and documents are pasted into paths. Under these rules each of the three has one home: the name, the chain and the
  attributes. One meaning for each word matters because a one-word rule and the automatic rule for a colour's name both
  apply everywhere.
- **Evidence:**
  - Operator, on the proposal with the five rules, the vocabulary, the split words and the recommendation of one
    meaning for each word: "all sounds good".
  - Inventory: the input widget reads the same paths whether it is an answer box, a search row or the footer of the
    help screen (`yuio/widget.py:3360-3389`, `:1678-1680`, `:4083`).
  - Inventory: a question is styled through one family of paths when a widget draws it and another in plain form
    (`yuio/io.py:1946-1957`, `:1990-2009`).
  - Inventory: a flag is styled four ways that all end at one colour (`yuio/cli.py:3358`, `:529`,
    `yuio/string.py:1757`, `yuio/doc.py:1249-1293`).
  - Inventory: a log record's level name is pasted into a path, so a name with a space becomes extra lookups
    (`yuio/io.py:5088-5104`).
  - Check: every entry of today's default theme matches a family in the model's table. That is 285 colour entries and
    77 decoration keys, with none left over.
- **Rejected alternatives:**
  - Part names that repeat with unrelated meanings, told apart by the parent in the selector — rejected because a
    one-word rule would then reach unrelated things unless the default theme overrode each one.
  - Sub-kinds of a token as attributes — replaced, as the refinement says. An attribute also cannot select every
    number at once, and nesting can.
  - An umbrella name kept for every widget part, as `menu` is today — replaced by `widget`, because `menu` also names a
    document role.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** D35
- **Referenced in spec:** User Interactions; Out of Scope; Open Items

### D35: A gradient is a slot, laid over the scope's colour

- **Question:** How does a theme give the progress bar its gradient?
- **Decision:** A gradient is one more kind of slot. Its value is two colours, a start and an end, each written as a
  colour is written anywhere. A word in either is looked up when output asks, as D23 says for every colour. The bar
  reads the gradient for its done part and again for its pending part. It lays each colour between the two ends over
  the colour of that part's scope. So when no rule sets a gradient, or an end is empty, the bar is drawn in the part's
  own colour. A gradient neither stacks nor inherits, and takes no ASCII alternative. Which terminals get a gradient
  stays where it is today: the default theme sets one only while it is adjusted for a terminal with full colour that
  reported its colours.
- **Rationale:** The two ends are read as a unit, which makes them a property and not two things with colours of their
  own. Laying the ends over the part's colour is what today's lookup does through path prefixes, so the fallback is
  the same one and the default look does not move.
- **Evidence:**
  - Operator: "`task > bar > done, pending` will need a slot for a gradient, with fallback to color."
  - Codebase: the bar blends a colour for each cell between two paths that end in `start` and `end`
    (`yuio/widget.py:5007-5031`).
  - Codebase: both ends of the done part default to terminal colours that stay empty unless the terminal has full
    colour and reported a palette, so on other terminals both resolve to the done part's own colour
    (`yuio/theme.py:1668-1670`, `:1760`, `:1836-1841`).
  - Codebase: the pending part's ends are read but no theme entry defines them, so the pending part is flat
    (`yuio/widget.py:5025-5026`, `yuio/theme.py:1671`).
- **Rejected alternatives:**
  - Two leaf scopes, `start` and `end`, under each part of the bar — rejected because the operator asked for a slot,
    and a pair that is only meaningful together is one value.
  - The bar deciding from the terminal whether to draw a gradient — not adopted. The theme makes that choice today
    while it is adjusted for a terminal, and nothing asks to move it.
  - More than two colours — deferred. See the specification's deferred section.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Edge Cases and Failure Modes; User Interactions; Deferred (YAGNI)

## During implementation planning

The operator settled these while the planning team's first round was running. Both narrow what the specification
commits to.

### D36: A theme file sets colours only

- **Question:** What can a theme file set?
- **Decision:** Colours only. A file sets entries of the colours table and writes no rules. This narrows D16 and D28.
  Where a file's entries land, and that a bad entry is skipped with a warning, stay as D28 and D32 have them.
- **Rationale:** No theme file in use sets anything but colours, and whether theme files stay at all is undecided. A
  loader that reads rules would need the selector parser and its warnings for something nobody uses.
- **Evidence:**
  - Operator, on the planning team's finding that the only theme files in use set colours: "colours only in theme
    files".
  - Codebase: the two theme files the documentation build loads set colours only (`docs/source/_tapes/theme.json`,
    `docs/source/_tapes/theme_custom.json`).
- **Rejected alternatives:**
  - Rules that set colours, as D28 had it — deferred. See the specification's deferred section.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States; Coordinations; Out of Scope; Deferred (YAGNI)

### D37: The slot kind for a table's parts waits for the table

- **Question:** Does this work build the slot kind that holds a table's parts?
- **Decision:** No. The kind is deferred until the table renderer lands. The kinds this work builds are text, a single
  cell, a run of frames, a ruler's parts and a gradient.
- **Rationale:** A kind with no reader cannot be checked against a real use, and the table work is on a branch that
  merges after this one.
- **Evidence:**
  - Operator: "defer the table slot kind", and on the unmerged branches: "branches will land after this change is fully
    implemented".
  - Codebase: nothing on the main line reads the table symbols the theme module already carries
    (`yuio/theme.py:1957-2045`). The table renderer is on `feat/string-table-colorable`.
- **Rejected alternatives:**
  - Building the kind now so the table branch finds it ready — rejected because its value type would be guessed.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions; Deferred (YAGNI); Open Items

### D38: The drawing context keeps no current colour

- **Question:** How does a widget say what colour it draws in?
- **Decision:** A write names its colour. The drawing context's write operations take the colour as a keyword
  argument, which is a leaf under the open chain or a colour value. With none, the write draws in the open scope's own
  colour. The operations that set, set by path and reset a current colour are removed, and a frame no longer saves and
  restores one. The top-level widget run opens the `widget` scope once, and nested widgets do not reopen it. This
  replaces the drawing-context operation that D12's examples showed as `rc.set_color`.
- **Rationale:** A colour is set and then used at once nearly everywhere, so the state between the two calls carries
  nothing. Without it the open chain is the context's only style state, and the name `set_color` keeps one meaning,
  on the theme.
- **Evidence:**
  - Operator: "`rc.set_color` is usually pretty local: we call it, then write a few strings right away; we could remove
    `set_color` and instead accept additional colors in writing method."
  - Operator, on the spelling: "Better `rc.write(marker, scope="marker")` (or `color=`?)". `color=` was recommended
    and the operator raised no objection.
  - Codebase: 45 of the 46 calls that set a colour in `yuio/widget.py` are followed directly by a write.
  - Finding F31 of the review rounds had flagged that `set_color` meant two things.
- **Rejected alternatives:**
  - Opening a scope sets the current colour — rejected because it keeps the state the operator wanted removed.
  - `scope=` as the argument's name — not chosen, because the argument also takes a colour value, and `scope=` on a
    generic widget means the widget opens that scope and reads its marker there (D27).
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** D39
- **Referenced in spec:** User Interactions

### D39: Placed text is laid over the colour of the place

- **Question:** What happens to the colours of a string that is put inside other text or drawn by a widget?
- **Decision:** The colour of the place is laid under it. An attribute the string carries stays, and one it left unset
  takes the colour of the place. The same rule holds for what a string context returns and for what a drawing context
  writes. The theme is not asked again about the string's own parts, so D3 stands.
- **Rationale:** One rule for both contexts. For a string built under the right chain it changes nothing, because that
  string already carries what the chain sets. For any other string it fills what was left unset, where today that part
  falls back to the terminal's default.
- **Evidence:**
  - Operator, choosing between drawing a coloured string as built and laying it over the colour of the place: "ok. I
    was hoping to get rid of "base color" concept, but not today, it seems."
  - Operator: "colorized strings are prepared via repr context that gets its scope from rendering context, so most
    colorized strings handed to rc are already properly colored; however, we still need to be careful."
  - Codebase: a string that carries colours discards the colour set before it is written, and a part with no colour
    draws in the terminal's default (`yuio/string.py:719-721`, `:837-839`; `yuio/widget.py:910-938`).
  - Codebase: overlaying colours gives the same result however the overlays are grouped (`yuio/color.py:383-393`).
- **Rejected alternatives:**
  - Drawn as built — rejected because every component would then have to make sure each string it is handed is
    complete.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States; User Interactions

### D40: A context gives a key for kept text

- **Question:** How does a component that keeps rendered text know when to build it again?
- **Decision:** A context gives a key. On the drawing context it covers the open chain and the width and height of the
  space being drawn in. On the string context it covers the open chain and the width, because that context assumes a
  terminal that scrolls. A component keeps the key beside what it rendered and builds again when the key differs.
- **Rationale:** State that changes a look is an attribute of a scope, so a change of state is a change of chain. One
  key then covers state, surroundings and size, and no component tracks them separately.
- **Evidence:**
  - Operator: "maybe render context can carry some helper that produces cache key?", and on its content: "I was
    thinking cache key already includes scope, width and height. Repr context doesn't know about height because it
    assumes output to scrollable terminal; widgets, though, use height to cache grid layout."
  - Codebase: three components keep coloured text across draws. One keeps a task's message from its first status and
    never refreshes it (`yuio/widget.py:4893-4900`, `:2648-2650`, `:2700`).
- **Rejected alternatives:**
  - Each component tracking its own state, chain and size — rejected because one of the three already gets it wrong.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States
