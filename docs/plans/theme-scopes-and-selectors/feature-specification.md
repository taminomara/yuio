# Feature Specification: Theme Scopes and Selectors

A Yuio theme styles output by where it sits, described as a chain of named scopes, instead of by a fixed path that the
printing code chose. A theme can then restyle anything in one context and leave it alone everywhere else. Colour and
every decoration are typed properties, set by one table of rules.

Scope names in this document's examples follow the naming rules the maintainer accepted after the audit's inventory
([D34](artifacts/decision-log.md#d34-built-in-names-follow-five-rules)). They are a first cut, and the full list is
still owed (OI-1). The names of the theme's tables and of the operations shown are the API the maintainer pinned.

## Outcome

After this work, three things are true.

- **A theme can restyle a thing only where it appears inside something else.** The help bar under a widget can show a
  value description in the bar's own muted palette, while the full help menu keeps the description's highlighting. Today
  the bar has to strip the description's colours to get that look. After this work it strips nothing, and a rule in the
  default theme does the muting
  ([D22](artifacts/decision-log.md#d22-the-help-bar-is-muted-by-a-rule-in-the-default-theme)).
- **A caller says what a line is, once.** A generic widget, such as a line of text with a marker in front, is given one
  scope by its caller. A theme sets the marker's value, the marker's colour and the line's colour by naming that scope.
  Today the caller passes one key for the symbol and a second key for the symbol's colour, and widgets disagree on who
  picks the colour ([D27](artifacts/decision-log.md#d27-a-generic-widget-is-told-what-it-is-by-a-scope)).
- **Decorations are typed properties with enforced requirements.** Each decoration is a slot that states what its value
  must be, such as exactly one cell wide. A value that does not fit is rejected where the theme is written, so it never
  reaches the screen ([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)). Colour
  is one more slot, so a single rule can set a heading's colour and its marker
  ([D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration)).

Colour paths are replaced outright in the next major version
([D1](artifacts/decision-log.md#d1-scopes-and-selectors-replace-colour-paths)). The default theme produces the same
colours and decorations as it does today ([D19](artifacts/decision-log.md#d19-the-default-look-does-not-change)).

## Actors and Triggers

- **Actors**
  - **Theme author** — writes a theme, as a class or as a theme file.
  - **Component author** — writes something that renders: a widget, a document formatter, a syntax highlighter, or an
    object that knows how to print itself. This covers Yuio's own components and third-party ones.
  - **Application author** — prints messages, writes inline colour tags, and passes colour names to Yuio.
  - **End user** — runs a tool built with Yuio and may point it at a theme file.
- **Triggers**
  - Themed text is built for output.
  - A theme class is defined, a theme file is loaded, or a theme is adjusted for a terminal.
  - A test asks a theme to check itself.
- **Preconditions**
  - The theme is fixed before output starts. This rule exists today and does not change.

## Primary Flow

Colour and decorations are both slots: typed properties that rules set on scopes
([D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration)). A slot's value for
a scope is worked out in two levels. First comes the scope's own value, from the rules that match it. Then comes the
final value, which is the own value against the enclosing scope's
([D33](artifacts/decision-log.md#d33-the-value-of-a-slot-has-two-levels-and-each-has-its-own-base-class)). The flow has
two parts, because colour uses both levels in full and a decoration uses neither. Colour stacks across the rules that
match and inherits from the enclosing scope. A decoration takes one rule's value and does not inherit. The first part
gives a piece of text its colour, and applies to any kind that stacks and inherits. The second gives a decoration its
value, and applies to a kind that does neither.

### How a piece of text gets its colour

1. A component opens a scope around the work it renders. A scope has a name and may carry attributes that describe its
   state, such as a log record's level
   ([D2](artifacts/decision-log.md#d2-a-scope-is-a-name-plus-attributes-and-kinds-narrow-by-nesting)).
2. Anything rendered inside opens its own scopes. The scopes open at one moment form a chain from outermost to
   innermost. An object that prints itself renders under the chain of the component that asked for it
   ([D12](artifacts/decision-log.md#d12-rendering-code-opens-scopes-and-reads-slots)).
3. When a piece of text is built, the theme is asked for the style of the chain open at that moment
   ([D3](artifacts/decision-log.md#d3-styles-are-decided-when-text-is-built)).
4. The theme collects every rule that sets a colour and whose selector matches the innermost scope, taking the scopes
   around it into account. A selector's last part always has to match the innermost scope. A selector matches when it
   can fit the chain in any way, and the way it fits does not affect the ranking
   ([D5](artifacts/decision-log.md#d5-the-selector-language-has-five-forms)).
5. The theme ranks the matching rules. A rule with more conditions outranks a rule with fewer. Between equals, the rule
   defined later wins ([D6](artifacts/decision-log.md#d6-more-conditions-win-and-ties-go-to-the-later-rule)).
6. The theme works out the scope's own colour. It stacks the matching colours from the lowest rank to the highest, one
   attribute at a time: foreground, background, and each font style. Each attribute comes from the highest-ranked rule
   that sets it.
7. The theme lays the own colour over the finished colour of the enclosing scope. An attribute no matching rule sets is
   inherited. The outermost scope inherits nothing
   ([D4](artifacts/decision-log.md#d4-colour-inherits-one-attribute-at-a-time),
   [D33](artifacts/decision-log.md#d33-the-value-of-a-slot-has-two-levels-and-each-has-its-own-base-class)).
8. The text is stored with that colour and keeps it from then on. Reducing a colour to what the terminal can show still
   happens at output, as today.

### How a decoration gets its value

1. A component reads a slot while a scope is open. A slot is a typed property that a package declared beforehand, and
   several components may read the same one
   ([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)).
2. The theme collects every rule that sets that slot and whose selector matches the innermost open scope, as in the
   first part. A rule under the wildcard selector `*` matches any scope.
3. The theme ranks those rules as in the first part. The highest-ranked usable value wins whole, and nothing comes from
   the enclosing scope
   ([D33](artifacts/decision-log.md#d33-the-value-of-a-slot-has-two-levels-and-each-has-its-own-base-class)).
4. On a terminal that cannot show Unicode, the theme uses each value's ASCII form and passes over a value that has none
   ([D10](artifacts/decision-log.md#d10-decoration-values-carry-ascii-alternatives)).
5. The component gets the winning value, in the type the slot's kind promises. When nothing sets the slot, it gets the
   kind's unset value. Every component copes with that value, usually by drawing nothing.
6. The component draws the decoration. It colours it with a leaf scope of its own under the open chain, as it would any
   other text. A leaf scope is one that wraps a single piece of text and has nothing nested inside it.
7. The component measures and draws with the same value
   ([D12](artifacts/decision-log.md#d12-rendering-code-opens-scopes-and-reads-slots)).

A value is checked against its slot when the theme is written, not when the slot is read
([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)).

## Alternate Flows and States

### Text that was built earlier

- **Entry condition:** A caller hands a component a string that already carries colours, or a component keeps rendered
  text and shows it again somewhere else.
- **Sequence:** The component places the string and lays the colour of the place under it. A colour attribute the string
  already carries stays as it is. One the string left unset takes the colour of the place. The theme is not asked again
  about the string's own parts ([D39](artifacts/decision-log.md#d39-placed-text-is-laid-over-the-colour-of-the-place)).
- **Exit:** The string shows the colours it was built with, over the colour of the place. Rules that mention its new
  surroundings do not reach its parts. A log line shown under a running task, for example, keeps the colours it got
  where it was built ([D3](artifacts/decision-log.md#d3-styles-are-decided-when-text-is-built)).

### A component whose state changes

- **Entry condition:** A component that keeps its rendered text changes state, such as a task that fails.
- **Sequence:** The component builds the text again under the chain that carries the new state. To know when, it asks
  the context for a key and keeps it beside the text. The key changes when the open chain changes, or when the space to
  draw in does ([D40](artifacts/decision-log.md#d40-a-context-gives-a-key-for-kept-text)).
- **Exit:** The output shows the colours for the new state, as it does today.

### An explicit colour in place of a name

- **Entry condition:** A caller passes a colour value where a colour name is accepted.
- **Sequence:** The colour is laid over the style of the open chain. The theme is not asked about it.
- **Exit:** The text shows that colour. Attributes the colour leaves unset come from the chain.

### An inline colour tag

- **Entry condition:** A message contains an inline colour tag.
- **Sequence:** The tag holds one or more scope names separated by spaces. It opens a scope for each around the tagged
  span, one inside another in the order written
  ([D8](artifacts/decision-log.md#d8-inline-tags-and-colour-names-open-scopes)). A name no rule mentions still opens a
  scope. Only a rule that ends in a wildcard can reach it, and it inherits whatever such rules leave unset.
- **Exit:** The scopes close where the span ends. A rule can restyle the tag by context, as it can any other scope.

### A scope named like a colour

- **Entry condition:** A scope is opened whose name is also the name of a colour, as with a tag for bold text.
- **Sequence:** The text inside gets that colour. It behaves as if a rule for that bare name stood before every written
  rule. It counts as a rule with one condition. A rule made only of wildcards ranks below it. Every written rule that
  matches with at least one condition, such as a rule for the same name, wins over it for what it sets
  ([D24](artifacts/decision-log.md#d24-every-colour-name-is-also-a-scope-name)).
- **Exit:** No entry in the rules table was needed. When a derived theme replaces the colour, the scope gets the new
  one.

### A word inside a value

- **Entry condition:** A colour written in a rule, or an entry of the colours table, contains a word.
- **Sequence:** The theme looks the word up in the colours table. Rules never feed a word. The lookup happens when
  output asks for the colour, against the theme as it finally is
  ([D23](artifacts/decision-log.md#d23-colours-live-in-their-own-table)). Several words combine in the order written.
- **Exit:** The result is the same wherever the rule matched. A rule written in a base class sees a colour that a
  derived theme or a terminal adjustment replaced.

### A derived theme repeats a selector

- **Entry condition:** A derived theme writes a rule with a selector its base also has.
- **Sequence:** Both rules stay, and both match. The derived rule is later, so it wins for what it sets: the colour
  attributes it names and the slots it gives a value. Everything else still comes from the base rule
  ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)).
- **Exit:** To undo an attribute the base rule set, the derived rule sets it again, for example by turning it off. It
  cannot hand the attribute back to the enclosing scope.

### A theme adds to itself at run time

- **Entry condition:** A theme class adds colours or rules while it is created or while it is adjusted for a terminal.
- **Sequence:** Each theme class has a block, which holds everything that class contributes, in order. What a class adds
  joins that class's block, after what the class's own tables hold. An addition made from outside any theme class lands
  after every block. A colour is read from the last block that has it, and from the last entry for it within that block
  ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)). "What later means", under
  User Interactions, gives the order in full.
- **Exit:** A terminal gets an adjusted copy, which carries everything the original held. Additions made to a copy never
  reach the original, as today.

### A theme loaded from a file

- **Entry condition:** The end user points a tool at a theme file.
- **Sequence:** As today, a file is used only when the application sets no theme of its own, and it builds on the
  default theme. The file supplies colours only: it sets entries of the colours table and writes no rules
  ([D36](artifacts/decision-log.md#d36-a-theme-file-sets-colours-only)). The file's entries are additions from outside
  any class. They land after every class's block, so a colour from a file replaces a class's colour of the same name. A
  file's entries come after those of the files it includes
  ([D28](artifacts/decision-log.md#d28-theme-files-do-not-set-decorations-and-their-future-is-open)). A bad entry is
  skipped with a warning.
- **Exit:** The tool starts whether or not the file is sound.

## Edge Cases and Failure Modes

A mistake in a theme class fails where it is written: when the class is defined, or when the theme adds to itself in
code. A problem that can only be found while output is being produced warns and leaves the program running. Anything in
a theme file warns and is skipped, so a file cannot stop a program
([D32](artifacts/decision-log.md#d32-a-theme-mistake-fails-at-definition-and-a-problem-during-output-warns)). A bad name
that code passes where a scope is named is a mistake in that code, not in a theme. It fails at the call that receives
it, even while output is being produced
([D29](artifacts/decision-log.md#d29-scopes-written-as-strings-hold-names-only)).

The first table lists the mistakes that fail where they are written.

| Mistake | Required Behavior |
| ------- | ----------------- |
| A selector cannot be read. | Defining the theme fails. |
| A colour written as text contains something that is not a word or a colour code. | Defining the theme fails. |
| A colour's name is not a plain word. | Defining the theme fails ([D24](artifacts/decision-log.md#d24-every-colour-name-is-also-a-scope-name)). |
| A rule's value is not a colour, a slot value, or a list of those. | Defining the theme fails ([D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration)). |
| A slot is called with a value that does not fit its kind. | The call fails ([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)). |
| An ASCII alternative is not plain ASCII, or is given to a kind that takes none. | The call fails ([D10](artifacts/decision-log.md#d10-decoration-values-carry-ascii-alternatives)). |
| A scope is opened with a name that is not a plain word, such as a colour path or a name holding `>`, in code or in a string passed where a scope is named. | The call that receives the name fails ([D29](artifacts/decision-log.md#d29-scopes-written-as-strings-hold-names-only)). An inline tag is the exception, as the third table says. |

Each error names the selector, text, value or name at fault. A theme class whose definition fails does not exist
afterwards. An addition made in code fails at the call that makes it. An error raised inside a terminal adjustment, for
a theme mistake or for any other reason, surfaces from the first output on that terminal, as it does today
([D32](artifacts/decision-log.md#d32-a-theme-mistake-fails-at-definition-and-a-problem-during-output-warns)).

The second table lists what warns.

| Problem | Required Behavior |
| ------- | ----------------- |
| Colours refer to each other in a loop. | A theme warning names the colours in the loop, in order, when a lookup first runs into it. The word that closes the loop adds nothing, and the rest of each value applies ([D23](artifacts/decision-log.md#d23-colours-live-in-their-own-table)). |
| A theme file holds a malformed colour or a colour name that is not a plain word. | A theme warning names the entry when the file is loaded. The entry is skipped whole and the tool starts ([D28](artifacts/decision-log.md#d28-theme-files-do-not-set-decorations-and-their-future-is-open)). |

A loop is not checked when it is written. There is no moment at which a theme is known to be finished, a later change
can break a loop, and checking on every change would cost too much. The loop warning is issued once for each theme
object, and a copy adjusted for a terminal counts as its own
([D32](artifacts/decision-log.md#d32-a-theme-mistake-fails-at-definition-and-a-problem-during-output-warns)).

The third table lists conditions that are not problems. None of them warns.

| Condition | Required Behavior |
| --------- | ----------------- |
| Two matching rules have the same number of conditions. | The one defined later wins ([D6](artifacts/decision-log.md#d6-more-conditions-win-and-ties-go-to-the-later-rule)). |
| A derived theme writes a rule with a selector its base also has. | Both rules match. The derived one wins for what it sets ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)). |
| One rule sets a colour and a decoration. | Each is ranked and resolved on its own ([D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration)). |
| The same name appears more than once in a chain, as with a list inside a list. | A selector matches when it can fit the chain in any way. A rule for the name alone matches at every level. A rule that repeats the name outranks it at the inner levels ([D5](artifacts/decision-log.md#d5-the-selector-language-has-five-forms)). |
| A matching rule sets only some colour attributes. | The rest come from lower-ranked matching rules, then from the enclosing scope ([D4](artifacts/decision-log.md#d4-colour-inherits-one-attribute-at-a-time)). |
| A rule turns an attribute off, or back to the terminal's default. | That counts as setting it. It wins over an inherited value ([D4](artifacts/decision-log.md#d4-colour-inherits-one-attribute-at-a-time)). |
| A rule is a lone wildcard with no context. | It matches every scope, including the scope of every inline tag. Every scope then has a rule for each attribute it sets, so those attributes are never inherited ([D4](artifacts/decision-log.md#d4-colour-inherits-one-attribute-at-a-time)). |
| A rule names a scope that nothing ever opens. | The rule never matches. |
| A rule's value is an empty list. | The rule says nothing and takes no part in working out any value. It is not a mistake ([D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration)). |
| A colour written as text is empty. | A colour is a run of words, and this one has none. It sets nothing, in a rule or in the colours table. It is not a mistake ([D23](artifacts/decision-log.md#d23-colours-live-in-their-own-table)). |
| A value contains a word that no colour defines. | The word adds nothing to the colour ([D23](artifacts/decision-log.md#d23-colours-live-in-their-own-table)). |
| A scope has the same name as a colour. | The text inside gets that colour, with any written rule for that name on top ([D24](artifacts/decision-log.md#d24-every-colour-name-is-also-a-scope-name)). |
| A decoration value is empty and the slot's kind allows an empty value. | It means "no decoration here". It outranks less specific rules like any other value ([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)). |
| Nothing sets a slot for the open scope. | The component gets the kind's unset value and copes with it, usually by drawing nothing ([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)). |
| Nothing sets a gradient for a part of the progress bar. | The part is drawn in its own colour ([D35](artifacts/decision-log.md#d35-a-gradient-is-a-slot-laid-over-the-scopes-colour)). |
| One end of a gradient is empty. | That end is the colour of the scope the gradient is drawn in ([D35](artifacts/decision-log.md#d35-a-gradient-is-a-slot-laid-over-the-scopes-colour)). |
| A decoration is set on a scope and read in a scope nested inside it. | It is not found there. A decoration value is not inherited. To cover a region, a theme writes the rule for the region and again for everything inside it ([D33](artifacts/decision-log.md#d33-the-value-of-a-slot-has-two-levels-and-each-has-its-own-base-class)). |
| One rule's list sets the same slot twice. | Colours overlay in the order written. For any other slot the last value wins ([D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration)). |
| No scope is open. | Only a rule whose selector is a single wildcard applies. This holds for colour and for every other slot ([D5](artifacts/decision-log.md#d5-the-selector-language-has-five-forms)). |
| A theme adds a colour whose name is also a scope some component opens. | That scope gets the colour, like any scope named after a colour. Nothing reports it ([D24](artifacts/decision-log.md#d24-every-colour-name-is-also-a-scope-name)). |
| A structured decoration value is only partly plain ASCII and has no ASCII alternative. | It has no ASCII form. Parts of two values are never mixed ([D10](artifacts/decision-log.md#d10-decoration-values-carry-ascii-alternatives)). |
| A base class adds a rule with more conditions than a derived class's rule. | The base's rule wins. Order decides only between rules with the same number of conditions ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)). |
| A derived class defines a colour that a base class also sets while it is adjusted for a terminal. | The derived class's colour wins on every terminal ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)). |
| A class inherits from two theme classes. | Blocks follow the class's linearised ancestry, base first, each class once. The base listed first comes later, so it wins ties ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)). |
| A selector is written twice in one class's table. | The language keeps only the last value for a repeated key. The theme never sees the first ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)). |
| A generic widget is given no scope. | It draws no marker, as today ([D27](artifacts/decision-log.md#d27-a-generic-widget-is-told-what-it-is-by-a-scope)). |
| The terminal cannot show Unicode and a decoration value has no ASCII form. | The value is passed over. The next matching rule is tried ([D10](artifacts/decision-log.md#d10-decoration-values-carry-ascii-alternatives)). |
| An attribute value is not a plain word, such as a custom message tag with punctuation. | The scope still opens. The value is never read as selector syntax, and no selector can test it ([D13](artifacts/decision-log.md#d13-fragments-keep-their-spelling-and-become-attributes)). |
| Text between tag brackets is not a list of scope names. | It is not a tag. It is printed as written, as today ([D8](artifacts/decision-log.md#d8-inline-tags-and-colour-names-open-scopes)). |

## User Interactions

This is a library, so the surface is what each kind of author writes.

### What a theme author writes

A theme has two tables. The colours table maps a name to a colour. The rules table maps a selector to what it sets
there: a colour, slot values, or both
([D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration)).

```python
class MyTheme(yuio.theme.DefaultTheme):
    colors = {
        "accent_color": "magenta",
    }
    rules = {
        "note": "bold accent_color",
        "help-bar hint *": "regular low_priority_color_a",
        "heading[level=1]": ["bold accent_color", MARKER("# ")],
        "question msg[tag=error]": MARKER("▲ ", ascii="! "),
        "bar done": GRADIENT("blue", "magenta"),
        "*": [OVERFLOW("…"), SPINNER("⣤⣤⣤⠶⠛⠛⠛⠶", ascii="|/-\\")],
    }
```

The selector language has five forms ([D5](artifacts/decision-log.md#d5-the-selector-language-has-five-forms)).

| Form | Matches | Example |
| ---- | ------- | ------- |
| A name | A scope with that name. | `kbd` |
| `*` | Exactly one scope, whatever its name. A lone `*` also applies when no scope is open. | `help-bar *` |
| `[attribute=value]` after a name or `*` | A scope that also carries the attribute with that value. | `log[level=info]` |
| Two parts separated by a space | The second part anywhere inside the first. | `help-bar kbd` |
| Two parts separated by `>` | The second part directly inside the first. | `task > marker` |

- **Reading a selector.** A selector is a series of parts. Each part is a name or a wildcard, followed by any number of
  attribute tests. The last part always has to match the innermost scope. Names and values are compared as
  case-sensitive text.
- **Counting conditions.** Each name counts one and each attribute test counts one. A wildcard counts nothing, and so
  does the way two parts are joined
  ([D6](artifacts/decision-log.md#d6-more-conditions-win-and-ties-go-to-the-later-rule)).
- **What "later" means.** Within one class's table, later is further down as written. What a class adds while it is
  created or adjusted comes after its table, whichever helper makes the call. Classes are taken in the order of the
  class's linearised ancestry, base first, each class once. A class that writes no table of its own does not repeat its
  base's. An addition from outside any theme class is later than all of them, and stays last in every copy adjusted for
  a terminal. Order decides only between rules with the same number of conditions
  ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)).
- **Rules stack.** No rule replaces another. Every rule that matches takes part, and a later or more specific rule wins
  only for what it sets ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)).
- **What a rule sets.** A rule's value is one declaration or a list of them. A slot value is a declaration. So is a
  plain string or a colour value, which is shorthand for the colour slot. A rule that only sets a colour is therefore
  written as it is today. Declarations in one list apply in the order written
  ([D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration)).
- **Winning by context.** A rule overrides another in one place by naming that place. Writing a built-in rule's own
  selector with a context in front always outranks that built-in rule. Yuio's general rules stay short, so a shorter
  contextual selector usually works too ([D20](artifacts/decision-log.md#d20-built-in-general-rules-stay-short)).
- **Quieting a region.** A rule changes only the attributes it sets. A rule that flattens everything inside a region
  sets them all, turning font styles off as well as setting the colour
  ([D4](artifacts/decision-log.md#d4-colour-inherits-one-attribute-at-a-time)). The rule names the colour to use. It
  cannot say "take the surrounding colour"
  ([D22](artifacts/decision-log.md#d22-the-help-bar-is-muted-by-a-rule-in-the-default-theme)).
- **Colours.** The colours table holds named colours, and a colour's name is a plain word. A derived theme replaces a
  colour by defining the same name. A colour cannot be removed, only replaced
  ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)). A colour, in either table,
  is written as a run of words and colour codes, or given as a colour value. A word names an entry of the colours table,
  and is looked up when output asks ([D23](artifacts/decision-log.md#d23-colours-live-in-their-own-table)).
- **Colour names are scope names.** Text inside a scope with a colour's name gets that colour, so any colour works as an
  inline tag with no rule written for it. It works both ways: a colour whose name matches a scope a component opens
  colours that scope. A written rule for a colour's name restyles the scope and the tag, and leaves the colour itself
  alone ([D24](artifacts/decision-log.md#d24-every-colour-name-is-also-a-scope-name)).
- **Slot values.** A slot value is made by calling the slot with a value. Kinds that hold text also take an ASCII
  alternative of the same type. Every mistake in a slot value fails when the slot is called. The type checkers Yuio's
  own checks run also reject three of them before anything runs: a value of the wrong type for the kind, an ASCII
  alternative given to a kind that takes none, and an alternative of a different type from the value. Width, emptiness
  and whether an alternative is plain ASCII are found only when the slot is called
  ([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)).
- **ASCII forms.** The ASCII form of a slot value is the alternative when one is given, or the value itself when it is
  plain ASCII. A value with several parts has an ASCII form only when every part is plain ASCII or an alternative covers
  it whole ([D10](artifacts/decision-log.md#d10-decoration-values-carry-ascii-alternatives)).
- **Gradients.** A gradient is a slot value made of two colours, a start and an end. Each is written as a colour is
  written anywhere, and a word in it is looked up when output asks. The component lays the gradient over the colour of
  the scope it is drawn in, so an end left empty is that scope's colour. The progress bar draws its done part and its
  pending part this way ([D35](artifacts/decision-log.md#d35-a-gradient-is-a-slot-laid-over-the-scopes-colour)).
- **A decoration for every scope.** The wildcard selector sets a decoration for every scope. Decorations that never vary
  by context are written under it. A colour written under the wildcard is a different matter: it gives every scope that
  colour directly, which stops inheritance.
- **Which slots stack and inherit.** Colour stacks across the rules that match a scope, and inherits from the enclosing
  scope, one attribute at a time. A decoration does neither: the highest-ranked rule's value wins whole, and a component
  reads it for the scope it has open. The reference says which scope that is for each built-in slot. To set a decoration
  for a whole region, a theme writes the rule for the region and again for everything inside it
  ([D33](artifacts/decision-log.md#d33-the-value-of-a-slot-has-two-levels-and-each-has-its-own-base-class)).
- **Changing a theme in code.** A theme can set a colour and add a rule. In the pinned API these are `set_color` and
  `add_rule`. The separate operation that set a colour only when no subclass had overridden it is gone, because the
  blocks give that order by themselves
  ([D25](artifacts/decision-log.md#d25-a-theme-keeps-one-block-per-class-and-rules-stack)).
- **Lookups outside rendering.** A colour can be read from a theme by name. To ask what a chain gets, a test makes a
  rendering context from a theme and a description of a terminal, with no output attached, opens the scopes and asks
  there. The context decides which adjusted copy of the theme is used, and whether Unicode or ASCII forms come back.
  Reading the colour slot returns the finished colour of the open scope, before it is reduced to what the terminal can
  show. These are the operations rendering performs, so the answers are the ones rendering would produce
  ([D21](artifacts/decision-log.md#d21-lookups-outside-rendering-agree-with-rendering)).

### How Yuio names its own scopes

Yuio's built-in names follow five rules ([D34](artifacts/decision-log.md#d34-built-in-names-follow-five-rules)). A theme
author can rely on them when reading the reference, and a component author follows them when adding scopes.

- **A name says what a thing is.** It never says where the thing is drawn or which variant it is, and it means the same
  thing wherever it appears. A word that meant two unrelated things in today's paths is split.
- **A variant, a state and anything from run-time data is an attribute.** A message's tag, a task's status and a
  document role's name are attribute values. A narrower kind that code names nests inside the broader one, as each
  step of a token name does.
- **Place is nesting, and only nesting.** A component opens its own scope and never names its container. So the same
  input is told apart as an answer box or a search row by the chain around it. A container may wrap a child in a scope
  that says what role the child plays.
- **A block's own colour is its text, and its leading glyph is `marker`.** There is no separate scope for a block's
  text.
- **Inline spans reuse the colour names.** A backtick span, a usage token and a document role that are all flags open
  the same scope. No block or part takes a colour's name for something else.

The vocabulary these rules give, and where each entry of today's default theme goes, is in
[artifacts/scope-model.md](artifacts/scope-model.md).

### What a component author does

A component declares its slots, opens scopes around its work, and names a colour where it draws.

```python
OVERFLOW = yuio.theme.CharSlot()
MARKER = yuio.theme.TextSlot()
SPINNER = yuio.theme.FramesSlot()
GRADIENT = yuio.theme.GradientSlot()

with ctx.scope("task", status="running"):
    color = ctx.get_color("marker")
    frames = ctx.get(SPINNER)
    ctx.str(obj)

rc.write(marker, color="marker")
yuio.widget.Text(msg, scope="question")
highlighter.highlight(code, ctx, syntax="py")
```

- **Opens a scope around a block of work**, with a name and attributes. Attribute values become text. Everything
  rendered inside sits under the scope, including objects that print themselves.
- **Asks for the colour of a named leaf under the open chain**, without opening a block. This replaces a lookup by path,
  and is shorthand for reading the colour slot in a leaf scope. The context for building strings and the context for
  drawing widgets both offer these operations
  ([D12](artifacts/decision-log.md#d12-rendering-code-opens-scopes-and-reads-slots)).
- **Names a colour where it draws.** The drawing context keeps no current colour. A write names its colour, as a leaf
  under the open chain or as a colour value. With none, it draws in the open scope's own colour. What is written is laid
  over that colour, so a plain string is drawn in it and a string that carries colours keeps them
  ([D38](artifacts/decision-log.md#d38-the-drawing-context-keeps-no-current-colour),
  [D39](artifacts/decision-log.md#d39-placed-text-is-laid-over-the-colour-of-the-place)).
- **Declares a slot for each decoration the component draws.** A slot is an object of a kind. The kinds for decorations
  are text, a single cell, a run of frames, a ruler's parts and a gradient. A slot has no name and needs no
  registration, and several components may read the same one. Yuio's own slots are public objects, and the reference
  says where each is imported from. Third-party components declare their own slots, and add a kind by subclassing
  ([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)).
- **Says how values combine, for a kind that stacks or inherits.** A slot's value has two levels. A kind that stacks
  says how a lower-ranked value and a higher-ranked value on the same scope become one. A kind that inherits says how
  the enclosing scope's value and the scope's own value become one. These are two separate base classes, and a kind may
  be either, both or neither. Colour is both. A kind that is neither takes the highest-ranked value whole and inherits
  nothing. Each operation is only ever given two real values, already resolved for the theme and the terminal, so
  neither needs a neutral starting value
  ([D33](artifacts/decision-log.md#d33-the-value-of-a-slot-has-two-levels-and-each-has-its-own-base-class)).
- **Reads a slot for the scope that is open.** One operation reads any slot, and the result has the type the slot's kind
  promises, with no cast needed. Reading the colour slot returns the finished colour of the open scope. When nothing
  sets a slot, the read returns the kind's unset value. That is a separate matter from whether a theme may write an
  empty value, which each kind decides
  ([D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes)).
- **Draws a gradient over the scope's colour.** A component that draws a gradient reads the gradient slot for the scope
  it has open. It lays each colour between the two ends over that scope's colour. When nothing sets the gradient, it
  draws in the scope's colour alone
  ([D35](artifacts/decision-log.md#d35-a-gradient-is-a-slot-laid-over-the-scopes-colour)).
- **Colours a decoration with a leaf scope of its own.** Both the slot and that leaf name sit inside the component. The
  reference names the leaf for each built-in slot, so a theme can colour a decoration apart from the text beside it.
- **Takes a scope from its caller in a generic component.** A component that draws a marker on behalf of its caller,
  such as a line of text with a marker in front, opens the scope the caller passed and reads the marker slot there. The
  caller's scope is the innermost one open at that moment. Given no scope, the component draws no marker
  ([D27](artifacts/decision-log.md#d27-a-generic-widget-is-told-what-it-is-by-a-scope)).
- **Writes scopes as strings with names only.** Where a scope is given as a string, the string holds one or more names,
  nested in the order written. Each name sits directly inside the one before, where a space in a selector means
  "anywhere inside". Attributes exist only where code opens a scope
  ([D29](artifacts/decision-log.md#d29-scopes-written-as-strings-hold-names-only)).
- **Receives the rendering context in a syntax highlighter.** A highlighter renders inside the chain of whatever asked
  for it, so a theme can restyle code by where it appears. Each step of a token name opens a nested scope. Custom
  highlighters written for version 2 must be updated
  ([D14](artifacts/decision-log.md#d14-highlighters-render-inside-the-chain-of-their-caller)).

### What an application author sees change

- **Inline colour tags keep their spelling.** A tag now opens scopes, so a theme can restyle it by context. A tag that
  spells a colour path no longer works ([D8](artifacts/decision-log.md#d8-inline-tags-and-colour-names-open-scopes)).
- **A string that named a colour now names scopes.** This holds wherever such a string is accepted today: default
  colours, base colours, and the colour of joined items. A colour's name still works there, because every colour name is
  a scope name ([D24](artifacts/decision-log.md#d24-every-colour-name-is-also-a-scope-name)). A colour value passed in
  the same place still works.
- **A colour code is no longer accepted where a colour is named.** Such a string names scopes now, and a code is not a
  name. Where a colour itself is wanted, the caller passes a colour value
  ([D29](artifacts/decision-log.md#d29-scopes-written-as-strings-hold-names-only)).
- **Fragments keep their spelling and become attributes.** These are the message tag, heading level, ruler weight,
  syntax name, option colour tag and task status. A custom message tag keeps working
  ([D13](artifacts/decision-log.md#d13-fragments-keep-their-spelling-and-become-attributes)).
- **Parameters that took a colour path or a decoration path are gone.** A widget that draws a marker takes a scope
  ([D27](artifacts/decision-log.md#d27-a-generic-widget-is-told-what-it-is-by-a-scope)).

### Feedback and error states

- **Errors.** A mistake in a theme class fails where it is written, with an error that names the selector, text, value
  or name at fault
  ([D32](artifacts/decision-log.md#d32-a-theme-mistake-fails-at-definition-and-a-problem-during-output-warns)).
- **Warnings.** A loop among colours is reported once for each theme object, when a lookup first runs into it. A bad
  entry in a theme file is reported when the file is loaded.
- **The self-check.** A theme checks itself on request, for the application's tests. It looks for a loop among the
  colours of the theme it is asked about, which may be a copy adjusted for a terminal. It raises the loop as an error
  that names the colours in order, whatever the warning settings. When there is no loop it returns nothing and warns
  about nothing
  ([D32](artifacts/decision-log.md#d32-a-theme-mistake-fails-at-definition-and-a-problem-during-output-warns)).
- **Reference documentation.** The reference shows, for each component, the scopes it opens, their attributes, and how
  they nest. It lists every built-in slot with its kind, where it is imported from, the scope it is read in, and the
  leaf it is coloured with. It says that content rendered inside a component sits under that component's chain. It
  replaces today's list of colour paths and decoration keys
  ([D15](artifacts/decision-log.md#d15-scope-and-slot-names-come-from-an-audit)).
- **Release notes.** The release notes describe the new model and name what replaces each removed parameter. They carry
  no path-by-path table for old themes ([D18](artifacts/decision-log.md#d18-no-compatibility-layer-for-v2-themes)).

## Coordinations

| Coordinating System | Direction | Interaction | Ordering / Consistency Requirement |
| ------------------- | --------- | ----------- | ---------------------------------- |
| Message printing | outbound | Opens a scope for each message, carrying the message tag as an attribute. | The scope is open before any part of the message is built. |
| Widgets | outbound | Each widget opens its scope while it lays out and draws. Objects it renders sit under that scope. | A widget measures and draws with the same chain and the same slot value ([D12](artifacts/decision-log.md#d12-rendering-code-opens-scopes-and-reads-slots)). |
| Syntax highlighting | outbound | A highlighter renders under the chain of its caller. Each token opens a scope. | None beyond the chain being open. |
| Document formatting | outbound | Headings, lists, quotes, notices and inline roles open scopes. Bullets and markers are read from slots. | None beyond the chain being open. |
| Terminal capabilities | inbound | Whether the terminal shows Unicode decides which form of a decoration value is used. The terminal's colours feed the adjusted theme. | Known before the theme is adjusted for that terminal. |
| Theme file loading | inbound | A theme file supplies colours only ([D36](artifacts/decision-log.md#d36-a-theme-file-sets-colours-only)). | None. Whether theme files stay is undecided ([D28](artifacts/decision-log.md#d28-theme-files-do-not-set-decorations-and-their-future-is-open)). |
| Reference documentation | outbound | The record of scopes and slots is published with the release. | It matches what the components open. |
| Yuio's own tests | outbound | The audit's record of equivalents is the baseline for the default look. Rendering tests check that components open the chains the record names. | Both checks pass before release ([D19](artifacts/decision-log.md#d19-the-default-look-does-not-change)). |

The default look is checked in two parts ([D19](artifacts/decision-log.md#d19-the-default-look-does-not-change)).

- **The theme.** For every colour and every decoration today's default theme produces, the new default theme produces
  the same one for the equivalent chain. The audit's record gives each entry's whole chain, from the outermost scope to
  the leaf, with its attributes. It also gives what today's default theme produces for it, captured before the change,
  and for a decoration the scope the slot is read in. The check covers exactly the chains the record lists. It compares
  finished colours, before they are reduced to what a terminal can show. It runs on the copy adjusted for each kind of
  terminal the default theme tells apart: one that reported no colours, and one that did, with or without full colour
  support and with a dark, light or unknown background. Unicode and ASCII results are compared separately. An entry the
  record marks as removed is one that no output uses
  ([D15](artifacts/decision-log.md#d15-scope-and-slot-names-come-from-an-audit)).
- **The components.** Yuio's rendering tests draw with a small test theme, not the default one. That test theme is
  rewritten by the same record, and the recorded output stays as it is. The recorded output of documents and highlighted
  code includes colours. Screen tests of widgets and messages record colours in only a few places, so for most of them
  nothing checks automatically that a component opens the chain the record names.

The muting rule belongs to the default theme. A theme that derives from the default theme inherits it. A theme built
from scratch shows a description's own colours in the help bar unless it adds such a rule itself. Under the default
theme, a description's value inside the help bar gets the bar's colour, and outside the bar it keeps its highlighting.
Code does this today, so the record lists it as a chain of its own
([D22](artifacts/decision-log.md#d22-the-help-bar-is-muted-by-a-rule-in-the-default-theme)).

In the default theme the muting rule and the bar's own rule share one named colour. A derived theme that replaces that
colour recolours both. One that recolours the bar with a rule of its own leaves the description in the shared colour
unless it adds a muting rule too.

One existing test fixes the help bar's behaviour, and its theme changes. That theme derives from Yuio's test theme, not
from the default theme. It recolours a description's values with a general rule and sets the bar's own colour. The theme
gains a muting rule, and the help bar then shows the description in the bar's own colour. The muting rule meets four
conditions:

- It ends in a part that matches the scopes inside the description.
- It has more conditions than every rule that colours those scopes, or as many and a later place.
- It sets every attribute those rules set ([D4](artifacts/decision-log.md#d4-colour-inherits-one-attribute-at-a-time)).
- It names the bar's colour, because a rule cannot say "take the surrounding colour".

A rule with more conditions than the muting rule, or as many and a later place, reaches into the bar.

## Out of Scope

- **A changed default look.** This work changes how output is addressed, not how it looks
  ([D19](artifacts/decision-log.md#d19-the-default-look-does-not-change)).
- **Any handling of version 2 themes.** None are in use. Old tables and paths get no translation, no warning and no
  migration table ([D18](artifacts/decision-log.md#d18-no-compatibility-layer-for-v2-themes)).
- **Restyling text after it is built.** A string keeps the colours it was built with
  ([D3](artifacts/decision-log.md#d3-styles-are-decided-when-text-is-built)).
- **Theme-controlled placement.** A theme cannot insert a decoration where no component draws one. Placement affects
  width, wrapping and indentation, so it stays with the component.
- **Values that point at a rule.** A word in a value names a colour only. "The colour of this thing inside that thing"
  cannot be referred to ([D23](artifacts/decision-log.md#d23-colours-live-in-their-own-table)).
- **Rules and decorations from a theme file.** A file sets colours only
  ([D36](artifacts/decision-log.md#d36-a-theme-file-sets-colours-only)).
- **Relocating the theme file loader.** That is work item U-15.
- **The full list of built-in scopes, colour names and slots.** The rules they follow are settled
  ([D34](artifacts/decision-log.md#d34-built-in-names-follow-five-rules)). The list itself comes from the audit's record
  ([D15](artifacts/decision-log.md#d15-scope-and-slot-names-come-from-an-audit)).

## Deferred (YAGNI)

This is work no evidence supports yet, not work the work item excludes. Every entry carries the trigger that would
justify revisiting it.

### A run-time view of the chain behind a piece of text

- **Why deferred:** Evidence test. Nothing in the request asks for it. The reference documentation shows each
  component's chain.
- **Reopen when:** A theme author reports that they could not work out the chain for some output from the reference.
- **Source:** Raised during the interview as a possible aid. Finding F13 asked how authors find a chain.

### Attributes in scopes written as strings

- **Why deferred:** Evidence test. No inline tag, scope parameter or test needs one. Adding attributes later breaks
  nothing, because every string valid now stays valid
  ([D29](artifacts/decision-log.md#d29-scopes-written-as-strings-hold-names-only)).
- **Reopen when:** A caller needs to give a generic widget a state that nested names cannot express, or a message needs
  a tag that carries an attribute.
- **Source:** Interview, while settling how tags open scopes, and the API revision.

### A colour value that means "take the surrounding colour"

- **Why deferred:** Simpler-version test. The default theme's muting rule and the help bar's own rule can share one
  named colour, which gives the same look.
- **Reopen when:** A theme that recolours a region with a rule has to repeat that colour in a second rule often enough
  to be a burden.
- **Source:** Second review round. Finding F26.

### A neutral starting value for a slot that stacks or inherits

- **Why deferred:** Evidence test. The theme gives each of the two operations two real values, so nothing needs a
  starting value
  ([D33](artifacts/decision-log.md#d33-the-value-of-a-slot-has-two-levels-and-each-has-its-own-base-class)).
- **Reopen when:** A kind needs its stacking or its inheriting to start from a value of its own. It can then arrive as a
  further base class, with the existing ones unchanged.
- **Source:** API revision. The maintainer asked for this to be recorded as deferred.

### A selector form that tests only that an attribute is present

- **Why deferred:** Simpler-version test. A test for a stated value covers every attribute found so far.
- **Reopen when:** The audit produces an attribute whose value has no natural spelling.
- **Source:** Proposed in the interview's first description of the selector language.

### One rule for a list of selectors

- **Why deferred:** Simpler-version test. Two rules that share a named colour say the same thing.
- **Reopen when:** The audited default theme repeats the same value across enough selectors to obscure it.
- **Source:** Proposed in the interview's first description of the selector language.

### Quoted attribute values in selectors

- **Why deferred:** Evidence test. Every attribute value Yuio itself produces is a plain word. No case was found where a
  theme has to test a value that is not.
- **Reopen when:** A theme author needs to style by a custom message tag, syntax name or similar value that is not a
  plain word.
- **Source:** Draft specification. Finding F9 found no example that needs it.

### Reporting a misspelled colour name

- **Why deferred:** Evidence test. A word no colour defines adds nothing today as well, and nothing reports it.
- **Reopen when:** A theme author reports a misspelled colour name that went unnoticed.
- **Source:** Draft specification. Finding F7 asked for the self-check's list to be fixed either way.

### A name on a slot, for theme files

- **Why deferred:** Evidence test. Only a theme file would need it, and a theme file sets colours only
  ([D36](artifacts/decision-log.md#d36-a-theme-file-sets-colours-only)).
- **Reopen when:** Theme files are confirmed to stay and a file needs to change a decoration.
- **Source:** API revision.

### More than two colours in a gradient

- **Why deferred:** Evidence test. Today's progress bar blends two colours, and nothing asks for a third.
- **Reopen when:** A theme needs a gradient with a colour between its ends.
- **Source:** The maintainer's request for a gradient slot, after the audit.

### Rules in a theme file

- **Why deferred:** Evidence test. The theme files in use set colours only, and whether theme files stay is undecided
  ([D36](artifacts/decision-log.md#d36-a-theme-file-sets-colours-only)).
- **Reopen when:** Theme files are confirmed to stay and a file needs to restyle something in one context only.
- **Source:** The maintainer, during implementation planning.

### A slot kind for a table's parts

- **Why deferred:** Evidence test. Nothing on the main line draws a table, so the kind would have no reader
  ([D37](artifacts/decision-log.md#d37-the-slot-kind-for-a-tables-parts-waits-for-the-table)).
- **Reopen when:** The table renderer lands.
- **Source:** The maintainer, during implementation planning.

### Numeric theme settings as rule values

- **Why deferred:** Evidence test. Nothing asks for the progress bar width or the spinner rate to vary by context.
- **Reopen when:** A component needs one of those settings to differ by where it is drawn.
- **Source:** Interview, while deciding what joins the new system.

## Open Items

- **OI-1:** The full list of built-in scopes, attributes, colour names and slots is not settled yet. The audit's
  inventory has run, the naming rules are accepted
  ([D34](artifacts/decision-log.md#d34-built-in-names-follow-five-rules)), and every entry of today's default theme has
  a place in a family-level table ([artifacts/scope-model.md](artifacts/scope-model.md)). Still owed are the
  entry-by-entry record with today's output captured for each kind of terminal, and for each slot its kind, the scope it
  is read in and the leaf it is coloured with.
  - **Resolves when:** The audit in [D15](artifacts/decision-log.md#d15-scope-and-slot-names-come-from-an-audit) meets
    its completion criteria and the maintainer has reviewed it.
  - **Blocks implementation:** Yes, for every change to rendering code. No, for the matching and ranking themselves.
- **OI-2:** Resolved by the implementation plan. It fixes the kind classes and their names, the two base classes, each
  kind's unset value, a ruler's value type and the error a theme mistake raises
  ([feature-implementation-plan.md](feature-implementation-plan.md#slot-kinds-and-what-each-reads-as)).
- **OI-3:** Whether theme files stay is undecided. The documentation build loads theme files today, to give its recorded
  terminal sessions fixed colours.
  - **Resolves when:** The maintainer decides. If they go, the rule that a file's bad entries only warn goes with them
    ([D32](artifacts/decision-log.md#d32-a-theme-mistake-fails-at-definition-and-a-problem-during-output-warns)).
  - **Blocks implementation:** No.
- **OI-4:** Resolved by the implementation plan. One rule covers scope names and colour names, with a narrower one for
  attribute names and a wider one for attribute values
  ([feature-implementation-plan.md](feature-implementation-plan.md#names-selectors-and-colour-text)).

## Summary

- **Outcome delivered:** A theme styles output by the chain of scopes it sits in. Colour and decorations are typed
  properties set by one table of rules.
- **Primary actors:** Theme authors, component authors, application authors and end users who supply a theme file.
- **Decisions settled by evidence:** 14 — see [artifacts/decision-log.md](artifacts/decision-log.md)
- **Decisions settled by user input:** 26 — see [artifacts/decision-log.md](artifacts/decision-log.md)
- **Sub-agents consulted:** junior-developer, edge-case-explorer, test-engineer — see
  [artifacts/team-findings.md](artifacts/team-findings.md)
- **Key adjustments from review:** The check on the default look was rebuilt, because the recorded test output draws
  with a test theme. The help bar's muting became a rule in the default theme. After the review, the maintainer pinned
  the public API: colours moved to their own table, rules stack in one block per class, and colour and decorations
  became typed properties in one rules table. A mistake in a theme class now fails where it is written. A second review
  round then pinned the order of blocks, when colour words are looked up, and what the default-look check compares — see
  [artifacts/team-findings.md](artifacts/team-findings.md). The audit's inventory then gave the naming rules for
  built-in scopes and a gradient slot for the progress bar — see
  [artifacts/scope-model.md](artifacts/scope-model.md)
- **Remaining open items:** 2
