# Team Findings: Theme Scopes and Selectors

This file records every finding the review team raised on the specification for theme scopes and selectors, and how
each was resolved. The behaviour is in [../feature-specification.md](../feature-specification.md). The decisions the
findings affected are in [decision-log.md](decision-log.md).

Three reviewers read the draft: a junior developer (identifiers `JD-`), an edge-case explorer (`EC-`) and a test
engineer (`TE-`). Findings that said the same thing are merged and carry every reviewer's identifier. The code and the
operator's earlier answers settled every first-round finding but one. That one question went to the operator and is in
the escalation register at the end. A second round, after the API revision, is recorded under "Round two".

The synthesis pass checked every reviewer identifier against these findings and the files. Where a resolution was not
fully applied, or a reviewer point was not carried, the entry says what was done under "At synthesis". Points that are
implementation detail are recorded as inputs for implementation planning and do not change the specification.

## Major findings

### F1: Nothing guaranteed that the help bar's rule outranks a description's own rules

- **Agent:** junior-developer
- **Reviewer identifiers:** JD-1
- **Finding:** The Outcome promised a muted help bar, but under counting a wildcard adds nothing. The bar's rule wins
  only if it has more conditions than every token rule that can appear under it. The draft did not require that, did
  not say the bar stops stripping colours, and did not say what happens when a derived theme recolours tokens. An
  existing test fixes that last case.
- **Unverified:** The reviewer could not inspect the audited built-in selectors, because the audit has not run. The
  finding therefore does not block the specification.
- **Resolution:** The specification now says the bar strips nothing and a rule does the muting. The audit gained a
  completion criterion: each built-in contextual rule has more conditions than every built-in general rule it has to
  beat. The existing help-bar test is named as staying valid: a derived theme that recolours a description's values
  with a general rule of the built-in form leaves the bar's look alone. A derived rule with as many conditions as the
  bar's rule does reach into the bar, which is the counting the operator chose in D6.
- **At synthesis:** The test's theme derives from the test theme, which derives from the base theme, not from the
  default theme (`test/test_widget.py:4623-4630`, `test/conftest.py:41`). The claim that the test stays valid
  therefore needs the bar's muting under every theme. Today's code strips under any theme
  (`yuio/widget.py:1813-1821`), and D19's rationale counts a changed look as an unrequested second change. The
  specification and D19 now say the muting applies under every theme, and the specification states that a derived
  rule with at least as many conditions reaches into the bar. Where the rule lives is for implementation planning.
- **After escalation:** The operator rejected muting under every theme (E1). The muting is a rule in the default theme,
  and a theme built from scratch decides for itself. The specification and D19 were changed back, D22 records the
  decision, and the existing test's theme gains a rule that names the help bar.
- **Resolved by:** evidence, then user input
- **Affected decisions:** D6, D15, D19, D20, D22
- **Changed in spec:** Outcome; Coordinations; User Interactions

### F2: Quieting a region needs every attribute set, and the draft did not say so

- **Agent:** junior-developer
- **Reviewer identifiers:** JD-2
- **Finding:** Colour is assembled one attribute at a time. A bar rule that sets only a foreground leaves the bold and
  underline that token rules set. Today's bar removes those too.
- **Resolution:** The specification states that a rule changes only the attributes it sets, and that a rule which
  flattens a region sets them all. The example shows the reset. The audit criterion on contextual rules covers the
  built-in case.
- **Resolved by:** evidence
- **Affected decisions:** D4, D15
- **Changed in spec:** User Interactions

### F3: Slot variants, slot ownership and the example selector were undefined

- **Agent:** junior-developer
- **Reviewer identifiers:** JD-3
- **Finding:** The draft did not say whether drawing a slot can carry attributes, who declares a slot that a generic
  widget draws for its caller, or what sits between a prompt and its marker. Its own example used "directly inside"
  and would fail if a widget opened a scope in between.
- **Resolution:** A slot is drawn with any attributes that pick a variant. A generic component draws the slot its
  caller declared. The examples now use "anywhere inside", since the scopes in between are not known before the audit.
- **Resolved by:** evidence
- **Affected decisions:** D9
- **Changed in spec:** Primary Flow; User Interactions

### F4: Slot declaration had no stated lifecycle

- **Agent:** junior-developer, edge-case-explorer
- **Reviewer identifiers:** JD-5, EC-13, EC-21 (its YAGNI note on decoration selectors)
- **Finding:** The draft assumed every slot is declared before a theme is defined or checked. A third-party slot
  declared later would make a correct theme look wrong. Two declarations of one name with different kinds, and kinds
  added by third parties, were not covered.
- **Resolution:** Nothing is checked when a theme is defined. Whether an entry ends in a declared slot is decided when
  a slot looks it up and when the self-check runs. A slot name has one kind, and a conflicting declaration is an error
  for the component author. Kinds defined by third parties are deferred. EC-21 found two overlapping rows, one for a
  selector that ends in a wildcard and one for a name that is not a declared slot. Its simpler version is taken: one
  problem, a decoration selector that does not end in a declared slot.
- **At synthesis:** "Nothing is checked when a theme is defined" is narrowed to the slot check. As written it could be
  read as forbidding any warning when a theme is defined or a theme file is loaded, which D11 and D16 allow. The
  specification and D9 now say that
  only the self-check reports an entry that does not end in a declared slot, because no slot ever looks at it. The
  warnings bullet in User Interactions no longer claims a run-time warning for that case.
- **Resolved by:** evidence
- **Affected decisions:** D9
- **Changed in spec:** Edge Cases and Failure Modes; User Interactions; Deferred (YAGNI)

### F5: Empty text and the ASCII form conflicted with slot kinds

- **Agent:** junior-developer, edge-case-explorer
- **Reviewer identifiers:** JD-4, EC-11, EC-12
- **Finding:** One row said empty text means "no decoration". Another said a value that does not fit its kind is
  passed over. For a kind that requires one cell the two rows disagreed. The draft also did not say which form is
  checked on a terminal that cannot show Unicode.
- **Unverified:** EC-11 and EC-12 rest on the specification text alone. The reviewer did not read the decoration
  lookup code.
- **Resolution:** Each kind says whether empty text fits it. Empty text means "no decoration" only where the kind
  allows it. Each entry has a Unicode form and may have an ASCII form, and each form is checked against the kind on its
  own. A component measures and draws with whatever text resulted.
- **Input for implementation planning:** EC-12 notes that a contextual entry with no ASCII form has no effect on a
  terminal that cannot show Unicode. The reference should say so.
- **Resolved by:** evidence
- **Affected decisions:** D9, D10
- **Changed in spec:** Primary Flow; Edge Cases and Failure Modes; User Interactions

### F6: How a word in a rule's value resolves was loose in five ways

- **Agent:** edge-case-explorer, junior-developer, test-engineer
- **Reviewer identifiers:** EC-3, EC-8, EC-9, EC-10, JD-7, JD-10, TE-4 (its lone-wildcard row)
- **Finding:** The draft resolved a word as the style a lone scope of that name would get. A lone wildcard rule then
  leaked into every named colour. The draft also left open whether a word sees rules with context, said a loop
  resolves to no colour when today only the closing word is dropped, claimed an unknown word behaves "as today" when an
  unknown path partly matches today, and called today's value forms unchanged although about 26 default entries point
  at another path.
- **Resolution:** A word resolves through the one rule whose selector is exactly that name. Rules with context,
  attribute tests or wildcards never feed a word, and a word cannot carry either. In a loop only the closing word adds
  nothing. An unknown word adds nothing, with no claim about today. Values that point at a rule with context are now
  listed as out of scope, and the audit turns today's path-to-path entries into shared named colours.
- **At synthesis:** JD-10's point about inheritance was still open. Narrowing word resolution stops a lone wildcard
  from feeding named colours, but the wildcard still matches every scope, inline tags' scopes included. Under D4 an
  attribute it sets is then never inherited. The edge-case row now says so, as TE-4 also asked.
- **Resolved by:** evidence
- **Affected decisions:** D7
- **Changed in spec:** Alternate Flows and States; Edge Cases and Failure Modes; User Interactions; Out of Scope

### F7: The self-check's verb and list of problems were not fixed

- **Agent:** test-engineer, edge-case-explorer
- **Reviewer identifiers:** TE-3, TE-4, TE-9, EC-20
- **Finding:** The draft said the self-check "reports every problem it can see". It did not say whether that means a
  warning, an error or a returned list, and the list of problems was open. Several edge-case rows bundled two or three
  behaviours, and one row committed to nothing.
- **Resolution:** The edge cases are split into a table of problems and a table of conditions that are not problems.
  The self-check reports exactly the first table as theme warnings, and raises a loop as an error as it does today.
  Reporting a misspelled colour name is deferred. The row about changing a theme after output starts is gone, because
  the precondition already covers it. EC-20 asked to keep that row as written. Its content, unsupported as today,
  survives in the precondition.
- **At synthesis:** Two of TE-3's points were added. Only the self-check reports an entry that does not end in a
  declared slot. The self-check reports every other problem before it raises a loop, which keeps today's order: empty
  keys and values warn first and a loop raises last (`yuio/theme.py:1273-1326`).
- **Resolved by:** evidence
- **Affected decisions:** D11
- **Changed in spec:** Edge Cases and Failure Modes; User Interactions; Deferred (YAGNI)

### F8: When and how often a problem warns was unstated

- **Agent:** edge-case-explorer, junior-developer
- **Reviewer identifiers:** EC-17, JD-11
- **Finding:** Lookups now depend on a chain, so one bad entry could warn on every draw. The draft also did not say
  whether a problem is found when a theme is defined, on first use or at draw time.
- **Resolution:** Each distinct problem warns once per theme, no later than the first time the rule or entry would
  have been used. The self-check checks both forms of every entry for the slots declared so far. One implementation
  input goes to the next stage: a warning raised while output is being built must not itself be drawn through the
  theme.
- **Resolved by:** evidence
- **Affected decisions:** D11
- **Changed in spec:** Edge Cases and Failure Modes; User Interactions

### F9: Quoted attribute values had no case that needs them

- **Agent:** junior-developer, edge-case-explorer
- **Reviewer identifiers:** JD-14, EC-16
- **Finding:** YAGNI candidate. The draft promised that a selector can match any attribute value by quoting it, with no
  example that needs it. The draft also did not say how values are compared.
- **Resolution:** Replaced by the simpler version. A value that is not a plain word still opens its scope, and no
  selector can test it. Quoting is deferred. Values are compared as case-sensitive text and are never read as selector
  syntax.
- **At synthesis:** "Never read as selector syntax" had not reached the specification or D13. Both now say it.
- **Resolved by:** evidence
- **Affected decisions:** D5, D13
- **Changed in spec:** Edge Cases and Failure Modes; User Interactions; Deferred (YAGNI); Open Items

### F10: The check on the default look did not exercise the default theme

- **Agent:** test-engineer, junior-developer
- **Reviewer identifiers:** TE-1, TE-2, JD-9
- **Finding:** The draft named the recorded regression output as the proof that the default look is unchanged. That
  output is drawn with a small test theme, so it says nothing about the default theme.
- **Resolution:** Confirmed in the code. The check now has two parts. The default theme is compared entry by entry
  against today's, using the audit's record of equivalent chains, on each kind of terminal the theme distinguishes.
  The rendering tests keep their recorded output after the test theme is rewritten by the same record, which shows that
  components open the chains the record names. Output no test draws has no automatic check, and the specification says
  so.
- **At synthesis:** Three gaps were closed. TE-1 asked to name the baseline. The record now holds what today's default
  theme produces for each entry, captured before the change, because colour paths are removed outright. The terminal
  cases omitted full colour support, which the default theme adjusts by (`yuio/theme.py:1825-1876`). The limit was
  stated as "output no test draws", but screen tests draw widgets and messages and record colours in only about
  fifteen assertions. The specification now says that for most widgets and messages nothing checks the chain
  automatically.
- **Input for implementation planning:** JD-9 and TE-2 name the widgets this work changes most: the help bar and the
  question, choice and input markers. Whether to add colour assertions for them is for the test plan.
- **Resolved by:** evidence
- **Affected decisions:** D15, D19
- **Changed in spec:** Outcome; Coordinations

### F11: One flat set of names makes collisions likely

- **Agent:** edge-case-explorer, junior-developer
- **Reviewer identifiers:** EC-2, JD-6
- **Finding:** Scopes, inline tags, token names, named colours and slots share one set of names. A bare-name rule
  styles every scope of that name and is also a named colour. Two existing names already carry two meanings each.
- **Unverified:** JD-6 could not inspect the final names, because the audit has not run.
- **Resolution:** The specification states the consequence: a bare-name rule styles every scope of that name, wherever
  it is opened. The audit gained a completion criterion that no built-in name carries two unrelated meanings.
  Two further proposals were not adopted. EC-2's self-check report on a name that is both a scope and a named colour
  was not adopted, because a bare-name rule that styles its own scope is the behaviour D7 intends. EC-13's rejection
  of a slot whose name some component opens as a scope was not adopted either. Any tag can open a scope of any name,
  so there is no list to check a declaration against.
- **Resolved by:** evidence
- **Affected decisions:** D7, D15
- **Changed in spec:** User Interactions

### F12: Inline tags that spell a colour path had no defined meaning

- **Agent:** edge-case-explorer
- **Reviewer identifiers:** EC-1
- **Finding:** The tag pattern accepts the characters of a colour path today, and 14 tags in Yuio spell one. The draft
  said tags keep their spelling, which cannot hold for those.
- **Resolution:** A tag holds one or more scope names separated by spaces. Text between tag brackets that is not such a
  list is not a tag and is printed as written, which is what happens today to text the pattern rejects. A name no rule
  mentions opens a scope that inherits. The 14 tags are rewritten as part of the work.
- **At synthesis:** EC-1 also warned that a tag could be written that no selector can match. OI-4 now says one
  spelling rule covers a name in a selector, an inline tag and a rule's value.
- **Resolved by:** evidence
- **Affected decisions:** D8
- **Changed in spec:** Alternate Flows and States; Edge Cases and Failure Modes; User Interactions; Open Items

### F13: The reference listed scopes, but a theme author needs chains

- **Agent:** junior-developer
- **Reviewer identifiers:** JD-12
- **Finding:** Chains are assembled at run time, so a flat list of scopes does not show an author what to write. The
  deferred run-time view leaned on that list.
- **Unverified:** The reviewer could not inspect the interview where the run-time view was raised.
- **Resolution:** The reference now shows, for each component, the scopes it opens and how they nest, and says that
  content rendered inside a component sits under that component's chain. The run-time view stays deferred. JD-12
  noted that no v2 theme authors exist to report trouble. The trigger concerns v3 authors, and the maintainer writing
  the audited default theme is the first of them.
- **Resolved by:** evidence
- **Affected decisions:** D15
- **Changed in spec:** User Interactions; Deferred (YAGNI)

### F14: The selector language left four readings open

- **Agent:** edge-case-explorer, junior-developer
- **Reviewer identifiers:** EC-4, EC-5, EC-19, JD-16
- **Finding:** The draft did not say what happens when a selector can fit a chain in more than one way, when two
  selectors count as the same, whether an attribute test can stand alone or repeat, or whether a wildcard between two
  names requires a scope there.
- **Resolution:** A selector matches when it can fit in any way, and how it fitted does not affect ranking. Two
  selectors that differ only in spacing or in the order of attribute tests on one scope are the same. Each part is a
  name or a wildcard followed by any number of attribute tests. A wildcard stands for exactly one scope.
- **At synthesis:** EC-4 asked what styles one level of a repeated name. The row now says that a rule repeating the
  name outranks the name alone at the inner levels.
- **Resolved by:** evidence
- **Affected decisions:** D5
- **Changed in spec:** Primary Flow; Edge Cases and Failure Modes; User Interactions

### F15: "Later" had no meaning outside a theme class

- **Agent:** junior-developer, edge-case-explorer
- **Reviewer identifiers:** JD-8, EC-6, EC-18
- **Finding:** Ties go to the later rule, but the draft did not define later for a theme file, for the files a file
  includes, or for rules added when a theme is adjusted for a terminal.
- **Unverified:** EC-6 rests on the specification text alone.
- **Resolution:** Within one table, later is further down as written. A derived theme is later than its base. A theme
  file is later than the default theme, and later than the files it includes, which is today's order. A rule added
  during adjustment counts as defined by the theme class that added it, which is how such values are recorded today.
- **Input for implementation planning:** EC-18 notes that a theme file can repeat a key. Later-wins covers the result.
  Whether the loader warns is part of the file layout in OI-3.
- **Resolved by:** evidence
- **Affected decisions:** D6, D16, D17
- **Changed in spec:** Alternate Flows and States; User Interactions

### F16: The "directly inside" form lacked a stated need

- **Agent:** junior-developer
- **Reviewer identifiers:** JD-13
- **Finding:** YAGNI candidate. The only source for the form was the operator's first example, which could be read as
  path notation.
- **Unverified:** The reviewer could not inspect what the operator meant.
- **Resolution:** Evidence cited, and the form is kept. A task shows log lines, and a logged message can hold a
  document with headings. The default theme styles a task's own heading and a document heading differently. "A heading
  anywhere inside a task" would match both.
- **Resolved by:** evidence
- **Affected decisions:** D5
- **Changed in spec:** User Interactions

### F17: Inheritance did not cover switched-off attributes or the outermost scope

- **Agent:** edge-case-explorer
- **Reviewer identifiers:** EC-7
- **Finding:** Today some named colours turn a font style off or reset the foreground. The draft's "an attribute no
  rule sets" was unclear for them. It also did not say what the outermost scope inherits.
- **Resolution:** A rule that turns an attribute off, or back to the terminal's default, counts as setting it.
  Inheritance takes the finished colour of the enclosing scope. The outermost scope inherits nothing.
- **Resolved by:** evidence
- **Affected decisions:** D4
- **Changed in spec:** Primary Flow; Edge Cases and Failure Modes

### F18: Text built earlier left colour depth and state changes open

- **Agent:** edge-case-explorer
- **Reviewer identifiers:** EC-15
- **Finding:** The draft said a built string keeps its colours. It did not say whether reducing colours for a weaker
  terminal still happens at output, or what a component that keeps rendered text does when its state changes.
- **Resolution:** Reducing a colour to what the terminal can show still happens at output. A component whose state
  changes builds its text again, so the output shows the new state's colours as it does today. A log line under a task
  is given as the example of text that keeps the colours it was built with.
- **Input for implementation planning:** EC-15 asks which components keep rendered text. Each of them must build it
  again under the new state's chain. The list comes from the code, not from this specification.
- **Resolved by:** evidence
- **Affected decisions:** D3
- **Changed in spec:** Primary Flow; Alternate Flows and States

### F19: Lookups outside rendering said too little to test a theme

- **Agent:** test-engineer
- **Reviewer identifiers:** TE-5
- **Finding:** The draft promised direct lookups but did not say how a chain with attributes is given, whether the
  question is about text or a slot, or which terminal applies.
- **Resolution:** A theme can be asked about a chain written as scopes and attributes, for the colour text would get
  and for the text a slot would draw. The answer agrees with rendering, for the theme as adjusted to a given terminal
  and for Unicode or ASCII.
- **Resolved by:** evidence
- **Affected decisions:** D21
- **Changed in spec:** User Interactions

### F20: The audit's completion and the short-rules guideline could not fail

- **Agent:** test-engineer
- **Reviewer identifiers:** TE-6, TE-7
- **Finding:** The audit was complete "when every entry has a recorded equivalent", which only a reviewer could judge.
  "Short" in the guideline on built-in rules had no threshold.
- **Resolution:** The audit's record must be in a form a test can read, and the completion criteria are listed in D15.
  The guideline is split: writing a built-in rule's selector with a context in front always wins, which follows from
  counting, and shortness beyond that is guidance the audit applies.
- **At synthesis:** TE-6's last point was added. A removal changes the default look unless nothing uses the entry. D15
  now requires a removal's reason to show that no output uses it, and the specification says so under Coordinations.
  TE-6's point that the set of today's entries be generated, not typed, is an input for implementation planning.
- **Resolved by:** evidence
- **Affected decisions:** D15, D20
- **Changed in spec:** User Interactions; Coordinations; Open Items

### F21: Measuring and drawing could pick different decoration text

- **Agent:** edge-case-explorer
- **Reviewer identifiers:** EC-14
- **Finding:** The draft required layout and drawing to use the same chain. It did not require them to use the same
  slot text.
- **Resolution:** A component measures and draws with the same chain and the same slot text.
- **Resolved by:** evidence
- **Affected decisions:** D12
- **Changed in spec:** Primary Flow; Coordinations

## Minor edits

- F22: The example fixed table names that an open item leaves undecided; the opening note now covers them —
  test-engineer, junior-developer (TE-8, JD-15) — opening note
- F23: Removed "Tests of a theme rely on this today", a claim about the test suite — test-engineer (TE-8) — User
  Interactions
- F24: Moved the work-item identifier out of the coordination table; it stays under Out of Scope — test-engineer,
  edge-case-explorer (TE-8, EC-21) — Coordinations

## After the API revision

After the review, the operator pinned the public API (decisions D23 to D32 in the decision log). That changed the
ground under several findings. The entries above are left as they were resolved at the time. This list says what
became of each.

- **F2 and F17, layering and inheritance of colour.** Unchanged in effect. They are now what the colour slot's
  combining does, and a decoration does neither (D31).
- **F3, slot variants and ownership.** A generic widget now takes a scope from its caller and reads its own slot
  there (D27). A variant written in a string is a nested name (D29).
- **F4, the lifecycle of slot declarations.** No longer applies. A slot is an object with no name and no registry, so
  nothing depends on when it is declared (D26). Kinds from third parties are allowed by subclassing, which closes that
  deferral.
- **F5, empty text and the ASCII form against slot kinds.** A value and its ASCII alternative are both checked where
  the slot is called (D26). Whether a kind allows an empty value is still part of the kind.
- **F6, how a word in a value resolves.** Simpler now: colours have their own table, and a word is a plain lookup in
  it (D23).
- **F7 and F8, the self-check and the warnings.** Overtaken. A mistake in a theme class now fails where it is written.
  Only a loop among colours, and a bad entry in a theme file, still warn. The self-check reports loops and nothing
  else (D32).
- **F11, name collisions.** Narrower now. A rule no longer doubles as a colour (D23), but every colour name is a scope
  name (D24), so the audit criterion on names stays.
- **F14, readings of the selector language.** Two selectors never need to be recognised as the same, because rules
  stack and nothing replaces anything (D25). The other three readings stand.
- **F15, the meaning of "later".** Now given by one block per class (D25). Theme files set colours and rules only
  (D28).
- **F19, lookups outside rendering.** A chain is asked about through a rendering context, and only a colour's name is
  read from the theme directly (D29).

## Round two

The same three reviewers read the specification again after the API revision. Their identifiers this round are
`JD2-`, `EC2-` and `TE2-`. Findings continue the same numbering. Two questions were drafted for the operator and then
withdrawn, as F27 and F26 explain. The operator's own comments settled F28. A second synthesis pass then checked every
round-two identifier against the files. Where it changed something, the entry says so under "At synthesis".

### F25: A generic widget's scope, its marker's leaf and who owns the slot were undefined

- **Agent:** junior-developer
- **Reviewer identifiers:** JD2-1, JD2-2, JD2-3, JD2-4
- **Finding:** The specification did not say whether a generic widget opens a scope of its own inside the one its
  caller passes. If it did, a rule for the caller's scope would never match the marker slot. The marker's colour was
  said to "follow from" the scope, but it follows only by inheritance, and the leaf that colours it had no name. The
  example used one marker slot for a heading and for a question while the text called the slot the widget's own.
  Nothing said what a widget given no scope does.
- **Unverified:** The reviewer could not inspect the scopes the widgets will open, because the audit has not run.
- **Resolution:** The caller's scope is the innermost one open when the component reads its slot. Given no scope, the
  component draws no marker, as today. Several components may read one slot, Yuio's own slots are public objects, and
  the reference gives where each is imported from, the scope it is read in and the leaf it is coloured with. The
  Outcome now says a theme sets the marker's value and colour by naming the scope.
- **Resolved by:** evidence
- **Affected decisions:** D12, D15, D26, D27
- **Changed in spec:** Outcome; Primary Flow; Edge Cases and Failure Modes; User Interactions; Open Items

### F26: A muting rule cannot say "take the surrounding colour"

- **Agent:** junior-developer, test-engineer
- **Reviewer identifiers:** JD2-5, TE2-9
- **Finding:** Turning an attribute off sets the terminal's default and does not bring inheritance back, and a value
  cannot point at a rule. The help bar's muting rule therefore has to name the bar's colour. A theme that recolours the
  bar with a rule of its own, and not through a shared named colour, would leave the description in the old colour.
  The conditions under which the existing help-bar test holds were not stated.
- **Unverified:** Neither reviewer could inspect the default theme's muting rule, because the audit has not written it.
- **Resolution:** The specification states that a muting rule names the colour to use, and gives the three conditions
  the test's rule has to meet. A colour value that means "take the surrounding colour" is deferred, with its trigger.
  A question on this was drafted for the operator and withdrawn, because sharing a named colour gives the same look
  with no new concept.
- **At synthesis:** Three gaps were closed. The Exit of "A derived theme repeats a selector" still told an author to
  turn an attribute off to remove it, which JD2-5 showed does not bring inheritance back. It now says a rule cannot hand
  an attribute back to the enclosing scope. JD2-5 asked for the shared named colour to be stated in Coordinations. It
  now is, with what happens to a derived theme that recolours the bar with a rule of its own. TE2-9's third and fourth
  conditions had not reached the specification: the muting rule sets every attribute the rules it beats set, and it has
  to outrank every rule that colours the scopes inside the description, not only the general one. The last sentence
  said a rule with "at least as many" conditions reaches into the bar. It now says more conditions, or as many and a
  later place, and D22 lists the attribute condition.
- **Resolved by:** evidence
- **Affected decisions:** D22
- **Changed in spec:** Alternate Flows and States; User Interactions; Coordinations; Deferred (YAGNI)

### F27: Mistakes found outside a class definition had no stated outcome

- **Agent:** edge-case-explorer, junior-developer, test-engineer
- **Reviewer identifiers:** EC2-15, EC2-16, EC2-19, JD2-10, TE2-1
- **Finding:** "Defining the theme fails" gave a test nothing to assert: what is named, when it surfaces, and whether a
  failed class exists. Run-time additions, a scope name passed as a string, and a mistake that only appears while a
  theme is adjusted for one terminal were not covered. A colour code where a colour is named stops working, and that
  change was not listed.
- **Unverified:** TE2-1 could not inspect the error types or the spelling rules, because neither exists yet.
- **Resolution:** Each error names the text at fault. A theme class whose definition fails does not exist afterwards.
  An addition made in code fails at the call, and so does a string that is not a list of plain words, except in an
  inline tag. A colour code in place of a colour name is listed as a change for application authors. The type of the
  error joins the open item on names. For a terminal adjustment the operator asked where a malformed value would come
  from. The code answers that it would not: adjustments set colours from typed values. So an error raised inside an
  adjustment surfaces from the first output on that terminal, as it does today, and no special rule was added.
- **At synthesis:** JD2-10's contradiction was still open. The edge-case introduction said a problem found during output
  warns, while a bad scope name fails at the call even when that call runs during output. The introduction now says a
  bad name passed by code is a mistake in that code, not in a theme, and fails at the call. TE2-1 asked for an example
  of a bad name. The row now gives a colour path, which the specification already says no longer works as a name, and a
  name holding `>`, which no selector could match. TE2-1's empty declaration list had no row. Synthesis made it fail at
  definition. The operator overturned that afterwards: an empty list is a rule that says nothing, and is not a
  mistake. It now has a row in the third table, and D30 records it.
- **Input for implementation planning:** EC2-16 asks that a failing class is checked before it is registered anywhere,
  so that no part of its block is kept. TE2-1 asks for one public error type for theme mistakes, which OI-2 covers.
- **Resolved by:** evidence, after the operator's question
- **Affected decisions:** D29, D30, D32
- **Changed in spec:** Edge Cases and Failure Modes; User Interactions; Open Items

### F28: The reason loops warn was wrong, and the count of warnings was unclear

- **Agent:** junior-developer, test-engineer, edge-case-explorer
- **Reviewer identifiers:** JD2-13, TE2-6, TE2-2, EC2-17
- **Finding:** The specification said a loop can only be seen once output asks for a colour. That is false: the
  self-check finds loops without output, and a loop is knowable when its closing entry is written. "Once per theme"
  did not say whether a copy adjusted for a terminal counts as its own theme. The self-check did not say which theme
  it checks, what its error names, or what it does when there is no loop.
- **Resolution:** A loop stays a warning, for the operator's reasons: there is no moment at which a theme is known to
  be finished, a later change can break a loop, and checking on every change costs too much. The specification gives
  those reasons in place of the wrong one. The warning names the colours in order and is issued once for each theme
  object, with an adjusted copy counting as its own. The self-check looks at the theme it is asked about, raises
  whatever the warning settings, and is silent when there is no loop.
- **Input for implementation planning:** TE2-2 notes that Python shows a repeated warning only once unless a test
  forces warnings to show, so a test that counts loop warnings has to do that.
- **Resolved by:** user input
- **Affected decisions:** D32
- **Changed in spec:** Edge Cases and Failure Modes; User Interactions

### F29: The order of blocks left six cases open

- **Agent:** edge-case-explorer, junior-developer, test-engineer
- **Reviewer identifiers:** EC2-1, EC2-2, EC2-3, EC2-4, EC2-5, EC2-6, EC2-25, JD2-14, TE2-3
- **Finding:** The specification did not say that order matters only between rules of equal rank, what "base to
  derived" means for a class with two bases, whether a class with no table adds anything, whether the outside block
  stays last in an adjusted copy and counts as the last block for colours, which of two entries for one colour in one
  block wins, or which class owns an addition made from a helper.
- **Unverified:** EC2-4 did not search for a theme that uses two bases.
- **Resolution:** All six are stated, each from how the theme module works today. Order decides only between rules
  with the same number of conditions. Blocks follow the class's linearised ancestry, each class once. A class that
  writes no table adds nothing. The outside block is last in the original and in every copy. A colour is read from the
  last block that has it and the last entry within it. An addition belongs to the class whose creation or adjustment
  is running. A colour cannot be removed, only replaced.
- **At synthesis:** Two claims in the resolution were not applied as written. "A class that writes no table adds
  nothing" contradicted run-time additions, which such a class can still make. The specification and D25 now say that
  such a class does not repeat its base's table, which is EC2-5's concern. "A colour cannot be removed, only replaced"
  had not reached the specification or D25. Both now say it. EC2-4 proposed that, of two bases, the one listed later is
  more derived. Today's code takes the linearised ancestry base first (`yuio/theme.py:804-812`), which puts the base
  listed first later, so the specification and D25 state that instead.
- **Input for implementation planning:** EC2-5 notes that a class with no table of its own sees its base's table
  through inheritance. A block is built from the class's own table only, as today's collection of tables does
  (`yuio/theme.py:804-812`).
- **Resolved by:** evidence
- **Affected decisions:** D25
- **Changed in spec:** Alternate Flows and States; Edge Cases and Failure Modes; User Interactions

### F30: How a colour is resolved left five readings open

- **Agent:** edge-case-explorer, test-engineer, junior-developer
- **Reviewer identifiers:** EC2-7, EC2-8, EC2-9, EC2-10, EC2-11, JD2-9, JD2-19, TE2-3
- **Finding:** The specification did not say when a colour word is looked up, where the automatic rule for a colour
  name ranks, what a list with two colours or the same slot twice means, whether a selector's last part has to match
  the innermost scope, or whether a wildcard applies with no scope open for colour as it does for a decoration.
- **Resolution:** A word is looked up when output asks, against the theme as it finally is. The automatic rule counts
  one condition, outranks any wildcard rule, and follows the colour when it is replaced. Declarations in one list apply
  in the order written. A selector's last part always matches the innermost scope. With no scope open, only a single
  wildcard applies, for every slot.
- **At synthesis:** "Outranks any wildcard rule" was too broad. A rule that ends in a wildcard can carry conditions,
  such as `help *`, and then it ties with or beats the automatic rule. The specification and D24 now say that a rule
  made only of wildcards ranks below it, and every written rule that matches with at least one condition wins over it
  for what it sets. JD2-9 found two definitions of `*`. The selector table now carries the exception for no open scope.
  The decoration steps of the Primary Flow now say the innermost open scope, which JD2-1's walk-through had to assume.
  EC2-10's point that an explicit colour skips a leaf's own rules is already stated: the theme is not asked.
- **Resolved by:** evidence
- **Affected decisions:** D5, D23, D24, D30
- **Changed in spec:** Primary Flow; Alternate Flows and States; Edge Cases and Failure Modes; User Interactions

### F31: Colour names doubling as scope names has consequences nobody was told

- **Agent:** edge-case-explorer, junior-developer
- **Reviewer identifiers:** EC2-18, EC2-20, JD2-6, JD2-8, JD2-18, JD2-19 (its colour-name half)
- **Finding:** A colour a theme adds restyles every scope of that name, and the audit's rule on names covers built-in
  names only. A colour name can hold characters no selector can spell. A colour written under the wildcard beside a
  decoration gives every scope that colour and stops inheritance. A space means "directly inside" in a scope string
  and "anywhere inside" in a selector.
- **Unverified:** JD2-6 could not inspect whether every chain starts at a common scope.
- **Resolution:** Each consequence is stated where a theme author reads. A colour's name is a plain word, and one
  that is not fails at definition. The wildcard bullet warns about colour. The bullet on scope strings says what a
  space means there. No root scope and no report of a name clash were added, since nothing asks for either.
- **At synthesis:** JD2-18's sentence was still in the Deferred section. It called a scope string the selector syntax
  "without directly inside", while a space there means "directly inside". It now gives only the reason that matters:
  every string valid now stays valid. JD2-8 noted that `rc.set_color` and a theme's `set_color` share a verb. The
  operator pinned both names, so the specification now says what each does.
- **Resolved by:** evidence
- **Affected decisions:** D15, D23, D24, D29
- **Changed in spec:** Edge Cases and Failure Modes; User Interactions; Deferred (YAGNI); Open Items

### F32: "Empty" meant two things, and a structured value's ASCII form was undefined

- **Agent:** edge-case-explorer, junior-developer, test-engineer
- **Reviewer identifiers:** EC2-13, EC2-14, JD2-7, JD2-11, TE2-5
- **Finding:** "The kind's empty value" named both what a read returns when nothing sets a slot and what a theme may
  write. A kind that requires one cell cannot be written empty yet reads as empty when unset. A value with several
  parts that is only partly plain ASCII had no rule. A decoration set on a region does not reach a slot read inside
  it, and nothing told an author how to cover the region.
- **Unverified:** TE2-5 could not inspect the audit's list of slots and kinds.
- **Resolution:** What a read returns when nothing sets a slot is now the kind's unset value, and every component
  copes with it, as components cope with a missing decoration today. Whether a theme may write an empty value is a
  separate matter for each kind. A value with several parts has an ASCII form only when every part is plain ASCII or an
  alternative covers it whole. To cover a region a theme writes the rule for the region and again for everything
  inside it.
- **At synthesis:** EC2-14 asked whether a slot read one scope too deep deserves a line in the self-check. None was
  added. The reviewer's own YAGNI verdict is to wait until it happens, and the reference names the scope each built-in
  slot is read in.
- **Resolved by:** evidence
- **Affected decisions:** D10, D26, D31
- **Changed in spec:** Primary Flow; Edge Cases and Failure Modes; User Interactions; Open Items

### F33: A kind that inherits had no contract, and may not be needed yet

- **Agent:** edge-case-explorer, junior-developer, test-engineer
- **Reviewer identifiers:** EC2-12, EC2-24, JD2-12, TE2-5
- **Finding:** YAGNI candidate. Colour is the only kind that inherits, and no third-party need is cited. If the
  extension point stays, the specification has to say which argument is the lower value, what the outermost scope
  starts from, and whether values are resolved first.
- **Resolution:** Kept, with the contract stated. The operator's own sketch makes combining an abstract method on a
  public class, which is a stated need. Combining takes the lower value first. The outermost scope starts from the
  kind's unset value, and combining that with a value gives the value. Values are resolved before they are combined.
- **At synthesis:** JD2-12 noted that the Primary Flow called every slot other than colour a decoration. It now says
  that the first part applies to any kind that says how its values combine, and the second to every other kind.
- **Input for implementation planning:** JD2-12 asks how a value with no ASCII form takes part when an inheritable kind
  combines values on a terminal that cannot show Unicode. Colour has no ASCII forms, so no built-in kind meets the case.
- **After the round:** The operator replaced the single combining operation with two base classes, one for stacking
  across rules and one for inheriting from the enclosing scope, and deferred any neutral starting value (D33). The
  neutral-value part of the contract above no longer applies.
- **Resolved by:** evidence
- **Affected decisions:** D31
- **Changed in spec:** Primary Flow; User Interactions

### F34: "A type checker checks each call" could not be verified

- **Agent:** test-engineer
- **Reviewer identifiers:** TE2-4
- **Finding:** The specification did not say which mistakes are rejected without running anything and which only when
  a slot is called, so a missing static check could not be told from an intended run-time one.
- **Unverified:** The reviewer did not read how the type-checking environments are configured.
- **Resolution:** Three mistakes are rejected by the type checkers Yuio's own checks run: a value of the wrong type,
  an ASCII alternative given to a kind that takes none, and an alternative of a different type from the value. Width,
  emptiness and whether an alternative is plain ASCII are checked when the slot is called. A read needs no cast.
- **At synthesis:** The bullet said "the rest" are checked when the slot is called. That read as if the first three
  were not, while the first edge-case table and D10 say that an alternative given to a kind that takes none fails the
  call. The bullet now says every mistake fails at the call, the type checkers also reject three before anything runs,
  and three are found only at the call.
- **Resolved by:** evidence
- **Affected decisions:** D26
- **Changed in spec:** User Interactions

### F35: The default-look check did not say what it compares under the new model

- **Agent:** test-engineer
- **Reviewer identifiers:** TE2-7
- **Finding:** Today a path resolves by overlaying its prefixes, whatever surrounds it. The new value of a leaf depends
  on every enclosing scope. "The same colour for the equivalent chain" therefore needs the whole chain. The kinds of
  terminal were listed loosely. The record did not cover where a decoration is read. Nothing checked the default
  theme's muting, which code does today.
- **Unverified:** The reviewer could not inspect the audit's record, because the audit has not run.
- **Resolution:** The record gives each entry's whole chain with its attributes, and for a decoration the scope it is
  read in. The check covers exactly those chains and compares finished colours before they are reduced for a terminal.
  It runs on the copy adjusted for each kind of terminal the default theme tells apart, which the specification now
  lists. The default theme's muting is a stated behaviour and a chain of its own in the record.
- **Input for implementation planning:** TE2-7 asks that the base colour a component passes stay outside the
  comparison. A base colour written as a string now names scopes, so the record's chain has to include them. A colour
  value is laid over without asking the theme, so it is outside the comparison already.
- **Resolved by:** evidence
- **Affected decisions:** D15, D19, D22
- **Changed in spec:** Coordinations

### F36: A test could not ask about a chain for a given kind of terminal

- **Agent:** test-engineer, junior-developer
- **Reviewer identifiers:** TE2-8, JD2-16
- **Finding:** The revision moved chain lookups into a rendering context and dropped "for a given terminal and for
  Unicode or ASCII". The decision's rejected alternative had become the decision with no new reasoning.
- **Resolution:** A test makes a rendering context from a theme and a description of a terminal, with no output
  attached. The context decides the adjusted copy and the form. Reading the colour slot returns the finished colour of
  the open scope, before reduction. The decision was rewritten with its reasoning.
- **Resolved by:** evidence
- **Affected decisions:** D21
- **Changed in spec:** User Interactions

### F37: Theme files had gaps after the revision

- **Agent:** edge-case-explorer, junior-developer, test-engineer
- **Reviewer identifiers:** EC2-21, EC2-22, JD2-15, TE2-2
- **Finding:** A file rule whose value is not a colour had no outcome. Where a file's entries sit against class blocks
  was not said, and the order of included files had been dropped. The documentation build uses theme files, which the
  open item on their future did not mention.
- **Resolution:** A file's entries are additions from outside any class, after those of the files it includes. A
  colour from a file replaces a class's colour of the same name. An entry that is not a colour is skipped whole with a
  warning when the file is loaded. The open item now names the documentation build. Its files set colours only, so the
  rule that a file cannot set decorations does not break it.
- **At synthesis:** Three gaps were closed. JD2-15 asked whether included files stack or replace. Rules stack
  wherever they come from, and the flow now says so. EC2-22 asked which theme a file is applied to. As today, a file is
  used only when the application sets no theme, and it builds on the default theme (`yuio/io.py:664-668`,
  `yuio/theme.py:1940`). The flow now says so. TE2-2 asked for the file row to list only what a file can hold. It now
  names an unreadable selector, an empty or malformed colour, a colour name that is not a plain word, and a rule value
  that is not a colour.
- **Input for implementation planning:** today's loader merges included files by key before it applies them
  (`yuio/theme.py:1898-1909`, `:1937-1938`). Under stacking, each file's rules are added in order instead.
- **Resolved by:** evidence
- **Affected decisions:** D28
- **Changed in spec:** Alternate Flows and States; Edge Cases and Failure Modes; Coordinations; Open Items

### Minor edits from round two

- F38: Three decision headings still described replaced designs; D10, D12 and D26 were retitled and the
  specification's links follow. At synthesis, the status lines of D6, D9, D10, D12 and D16 gained a clause where the
  body still asserted something a later decision retracted — junior-developer (JD2-17) — decision log
- F39: The example used a slot kind and a widget with the same short name; kind names are now qualified and marked as
  placeholders — edge-case-explorer, junior-developer (EC2-23, JD2-3) — User Interactions
- F40: The coordination table mentioned the loader's import cycle; removed. At synthesis, Out of Scope now names the
  work as relocating the loader, and "block" stays because authors reason about order in blocks — test-engineer
  (TE2-10) — Coordinations; Out of Scope
- F41: At synthesis, the example's heading rule now tests the level. Today only a level-one heading has a marker
  (`yuio/theme.py:1472`), so a built-in rule that tests the level would outrank a rule for the bare name —
  plan-synthesizer — User Interactions

## Escalation register

### E1: A theme written from scratch colours a description's values green and says nothing about the help bar. In the help bar, is that description green or the bar's own colour?

- **Answer:** "A". Green: muting is a rule in the default theme, and a theme built from scratch decides for itself.
- **Landed in:** D22, D19, finding F1, and the specification's Outcome and Coordinations sections.
