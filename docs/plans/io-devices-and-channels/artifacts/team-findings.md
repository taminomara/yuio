# Team Findings: IO Channels and Shared Destinations

Records every finding raised by the review team, and how each was resolved. Behavioral outcomes live in [../feature-specification.md](../feature-specification.md); decisions the findings affected live in [decision-log.md](decision-log.md); load-bearing mechanics live in [feature-technical-notes.md](feature-technical-notes.md).

Reviewers: `junior-developer`, `edge-case-explorer`, `test-engineer`, `user-experience-designer`.

Findings are recorded as they were raised, so their wording keeps the draft's vocabulary, including the third noun review removed. Resolutions use the settled vocabulary: channel, terminal, and destination as plain language for the place output lands.

## Major findings

### F1: "Fallback value" names neither of the two arguments that actually exist

- **Agent:** junior-developer
- **Finding:** the spec says "the supplied fallback value is used, or the call fails when no fallback exists" without naming an argument. The public API already has two: one for what pressing Enter gives you, and a separate one for what an unattended run gets, where the second falls back to the first when unset. Leaving this unnamed means a reader cannot tell whether setting an interactive convenience default silently opts their program into proceeding unattended.
- **Resolution:** both arguments survive unchanged. The spec now names them and states the precedence explicitly, and the Edge Cases rows that referred to "fallback" say which one applies.
- **Resolved by:** evidence — `yuio/io.py:1519-1538` shows both arguments and the fallback chain between them.
- **Affected decisions:** D9, D13
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow, Edge Cases and Failure Modes, User Interactions

### F2: Three overlapping nouns for two concepts, and one name used as both

- **Agent:** junior-developer (corroborated as a learnability problem)
- **Finding:** the spec uses "channel", "device", and `term` across two concepts. One example uses the same public name as a channel in one line and as a device two lines later. The device argument on a question was named after one concept, documented in terms of a second, and demonstrated with a value that looks like a third. A reader can tell where a message goes but not where a question goes.
- **Resolution:** the third word is removed from the spec's behavioral prose. The grouping it named stays internal, because it cannot be the existing terminal type, which is a frozen value object rebuilt per call and so cannot hold shared mutable state, and because no caller ever touches that state. The rule is now stated in terms of destinations being the same place. The collision disappears without a new name: the terminal accessor already exists and already returns the type the question argument takes, and the terminal message channel it shadowed was dropped after review found no caller for it.
- **Resolved by:** user input — the author asked whether the word had been introduced as an API noun and why the existing terminal type was not enough, which is what prompted the check that it had only ever been prose.
- **Affected decisions:** D5, D11, D17
- **Affected tech-notes:** T1, T2
- **Changed in spec:** Terms, Primary Flow, User Interactions, Edge Cases and Failure Modes

### F3: Channels not backed by a stream have no device

- **Agent:** junior-developer
- **Finding:** the identity rule offers two outcomes, both terminals or the same open file. A channel that renders into a widget pane matches neither, and neither does a channel used as a subprocess output handler. Both are shipped, documented behavior added recently, so colour depth, width, layout state, and suspension participation are undefined for them.
- **Resolution:** largely refuted on inspection. The pane channel resolves its formatting context through the ordinary path, adjusting only width for tree indentation, and falls through to the normal emit path whenever its widget is not on screen; when the widget is on screen, that widget is drawing on the same destination, so suspension and layout state are already correct. The subprocess handler simply calls a message method on a caller-supplied channel, which is stream-backed like any other, so it was not a counterexample at all. The spec gained one clarifying sentence rather than a model change: a channel may divert where its output is emitted while still resolving its destination for capabilities and formatting.
- **Resolved by:** evidence — `yuio/io.py:3866-3881` and `3901-3920` for the pane channel; `yuio/exec.py:115-129` for the subprocess handler.
- **Affected decisions:** D18
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow

### F4: A common redirection idiom produces an invisible prompt and a silent wait

- **Agent:** junior-developer and edge-case-explorer, independently
- **Finding:** running a program with its error stream silenced while the keyboard stays attached satisfies the spec's terminal-only policy, because the input source is a terminal. The question is therefore asked, the prompt text is written to the silenced destination, and the program blocks on a read the user has no indication is happening. The spec states this as correct behavior in a table row without acknowledging that it is a hang with no visible cause. The Outcome section claims a caller can predict whether a prompt will reach a human, and this is the case where it provably will not.
- **Resolution:** the behavior stands and the finding is accepted as a stated trade-off rather than fixed. The author's decision is that a caller who needs the prompt seen names a terminal on the question, and that one rule with an explicit escape hatch beats a fallback chain that would also separate the prompt from its record. The consequence moved out of the edge-case table and into the spec's Outcome so a reader meets it up front. Three reviewers raised this and one proposed routing the prompt to any reachable terminal; that alternative is recorded under the decision's rejected alternatives with its reasoning intact.
- **Resolved by:** user input — "keep prompt on the channel's destination, user can always customize term".
- **Affected decisions:** D9
- **Affected tech-notes:** —
- **Changed in spec:** Outcome, Edge Cases and Failure Modes

### F5: Detected CI and secret prompts do not compose

- **Agent:** junior-developer
- **Finding:** detected CI forces destinations to report as non-terminal even when they are terminals. Secret prompts target the terminal device. A question whose input source is not a terminal is not asked. On a runner with a real terminal, or on a developer machine with the CI variable exported, all three rules apply at once and the spec does not say what happens. Separately, this means the terminal flag still carries two meanings, this is not a keyboard and nobody is watching, which is the conflation the Outcome section claims the feature removes.
- **Resolution:** split. The composition gap is closed conservatively: detected CI suppresses interaction for secret prompts too, so the unattended default applies or the call fails, and that is now an edge-case row. Whether a secret prompt should ignore detected CI when a terminal is physically reachable was raised as an open question and then settled by the author: it does not. Detected CI is read as a statement about whether anyone is watching rather than about whether the streams are real. The related claim that the warned fallback is an inadequate signifier was raised separately by the user-experience reviewer and rejected by the author in favour of following the standard library's password helper; it is recorded under the decision's rejected alternatives.
- **Resolved by:** user input — "keep warn-then-proceed, this mirrors python's getpass" — plus evidence for the CI composition (`yuio/term.py:554`, `569-570`).
- **Affected decisions:** D12, D15
- **Affected tech-notes:** —
- **Changed in spec:** Edge Cases and Failure Modes

### F6: Colour has two claimed owners

- **Agent:** junior-developer
- **Finding:** the decision log states that the pre-parse read of the environment and command line is the single source of truth and that the value never changes during a run. The User Interactions example shows global setup accepting a colour argument, which arrives later. If setup wins, colour changes partway through a run, the outcome that was explicitly rejected. If the pre-parse value wins, a developer setting colour in setup silently gets nothing.
- **Resolution:** colour is removed from global setup. Both claims cannot hold, and the alternatives are each worse than dropping the argument: letting setup win reintroduces mid-run colour changes, which is the outcome the single-resolution rule exists to prevent, and letting the pre-parse value win leaves a silently ignored argument. Since the current entry point takes no colour argument, this removes a proposed addition rather than an existing capability.
- **Resolved by:** evidence — `yuio/io.py:579-586` shows no colour argument exists today; `yuio/term.py:844-860` shows resolution happening before setup can run.
- **Affected decisions:** D2, D7, D23
- **Affected tech-notes:** —
- **Changed in spec:** User Interactions

### F7: Half-open terminal, partially refuted

- **Agent:** edge-case-explorer
- **Finding:** as raised, a terminal writable for output but unreadable for input was said to produce an uncaught exception, because the read raises a `ValueError` subclass while the surrounding handler catches only `OSError` and `EOFError`. The deployment shapes named are real: a container started with a terminal but no interactive input, and service units with mismatched streams.
- **Resolution:** the exception claim is refuted. The exception raised is `io.UnsupportedOperation`, which inherits from both `OSError` and `ValueError`, so the existing handler does catch it and the caller receives a clean error rather than a crash. Verified by executing the closed-stream read directly. The half-open state itself is real and reachable, and under the spec's terminal-only default a question whose input stream is not a terminal is simply not asked, so the prompt path is already correct. Two residual parts stand and were kept: the decision log's binary framing of the terminal being unreachable is sharpened to cover the half-open case, and the child-process path takes a file descriptor from a stream that may be closed while catching only a missing-executable error, which is added as an edge case.
- **Resolved by:** evidence — direct execution of the closed-stream read; `yuio/io.py:1632`, `yuio/util.py:458-466`, `yuio/term.py:562-563`.
- **Affected decisions:** D12, D16
- **Affected tech-notes:** —
- **Changed in spec:** Edge Cases and Failure Modes, Alternate Flows and States

### F8: The device model appears to remove the per-channel width the cookbook documents

- **Agent:** junior-developer
- **Finding:** the spec says the device supplies width, while the shipped print-to-file recipe constructs a channel with an explicit width override and comments that formatting options can be overridden there. That recipe is cited as the evidence justifying the public constructor, so a decision is justified by a recipe it appears to break.
- **Resolution:** capabilities and formatting are separated. The destination supplies capabilities: colour depth, unicode support, and its natural width. A channel may override formatting, including width, theme, and the other presentation options it accepts today. The recipe keeps working unchanged.
- **Resolved by:** evidence — `examples/cookbook/print_to_file.py:24-31` and the constructor's existing formatting parameters at `yuio/io.py:2256-2268`.
- **Affected decisions:** D5
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow, User Interactions

### F9: When a channel resolves to a device is unspecified

- **Agent:** edge-case-explorer
- **Finding:** the spec says a channel resolves to a device but never says whether that happens once or on every write. The consequence is concrete: standard test and embedding patterns rebind the process streams, and whether a built-in channel follows that rebinding depends entirely on the unstated answer. The same ambiguity underlies the identity questions below.
- **Resolution:** superseded during implementation planning. Every channel keeps the destination it was bound to; the built-ins take theirs from the program's streams as they stand when global setup runs, and rebinding a process stream afterwards does not move them. The per-use reading originally recorded here was found to be a behaviour change rather than a preservation. Stated in the spec as a behavioural rule and expanded in T1.
- **Resolved by:** evidence, then corrected by evidence. The accessors do read late, but they are called once from the output manager's constructor (`yuio/io.py:826-841` against `yuio/io.py:4540-4547`), so the resulting terminals are held for the manager's lifetime. Binding at setup is what preserves existing behaviour; per-use resolution would have changed it.
- **Affected decisions:** D6, D27
- **Affected tech-notes:** T1
- **Changed in spec:** Primary Flow, Edge Cases and Failure Modes

### F10: Two channels opening the same path independently can destroy data

- **Agent:** edge-case-explorer
- **Finding:** the identity rule compares by file identity rather than object identity, which invites constructing two channels against the same path. Two handles opened for writing against one path truncate each other and keep independent buffers and offsets, so output is lost or interleaved regardless of any shared layout bookkeeping.
- **Resolution:** the constructor takes an already-open destination, not a path, so opening the same file twice is something the caller does explicitly. The spec now states that a caller who supplies a destination owns it, including opening, flushing, and closing it, and that supplying two separately-opened handles to one file is unsupported. Grouping them as one destination remains correct for layout purposes and does not claim to make concurrent writes coherent.
- **Resolved by:** evidence — the constructor accepts a stream, not a path (`yuio/io.py:2256-2270`); the documented recipe opens and closes the file itself (`examples/cookbook/print_to_file.py:20-31`).
- **Affected decisions:** D5, D6
- **Affected tech-notes:** T1
- **Changed in spec:** Edge Cases and Failure Modes, Out of Scope

### F11: Destinations with no operating-system file identity are undefined

- **Agent:** edge-case-explorer
- **Finding:** in-memory buffers report as non-terminal and expose no file descriptor, so neither stage of the identity rule applies. This is not hypothetical; it is how the project's own test suite supplies streams, and the public constructor imposes no restriction to real files.
- **Resolution:** a destination that is neither a terminal nor backed by a comparable file is its own destination, always distinct from every other. Stated explicitly rather than left to inference.
- **Resolved by:** evidence — the project's test fixtures supply in-memory buffers throughout (`test/conftest.py`).
- **Affected decisions:** D6
- **Affected tech-notes:** T1
- **Changed in spec:** Edge Cases and Failure Modes

### F12: A clean break with no old-to-new mapping

- **Agent:** junior-developer
- **Finding:** the decision to ship without a compatibility layer is defensible, but "no compatibility layer" and "no migration guidance" are different decisions and only the first was made. In-repo callers, the cookbook, the examples, and the agent skill references all use the removed surface. The sharpest gap is the formatting-context argument, which currently carries both destination and formatting; the spec removes destination "in any form" and never says whether that argument survives in its formatting role.
- **Resolution:** a migration table is added mapping each removed spelling to its replacement, and the formatting-context argument is stated to survive as formatting only. Updating the cookbook, the examples, and the skill references is named as in-scope work rather than left unassigned.
- **Resolved by:** evidence — removed-surface callers at `docs/source/cookbook/print_to_file.rst:73`, `examples/cookbook/print_to_file.py:20`, `yuio/cli.py:1967,1969,2284`, `yuio/scripts/showkey.py:51,70`, `.agents/skills/yuio/references/io-output.md`.
- **Affected decisions:** D1, D4
- **Affected tech-notes:** —
- **Changed in spec:** User Interactions, Out of Scope

### F13: The open item understates its blast radius

- **Agent:** junior-developer
- **Finding:** the open item asking whether global setup can retarget the default channel is marked as not blocking implementation. But questions follow the default channel's device, so retargeting it to a file would relocate every prompt in the program and turn every question into a fallback. That is not implementation-neutral, and an item marked non-blocking gets deferred past the point where it matters.
- **Resolution:** resolved rather than left open. The default channel is not retargetable through global setup; a caller who wants messages elsewhere constructs a channel. Moved to the deferred section with a reopening trigger, which is also the answer consistent with the evidence rule, since no caller has asked for it.
- **Resolved by:** evidence — no in-repo caller retargets the default destination; the documented recipe constructs a channel instead (`examples/cookbook/print_to_file.py:20-31`).
- **Affected decisions:** D2, D9
- **Affected tech-notes:** —
- **Changed in spec:** Deferred (YAGNI), Open Items

### F14: The subprocess-execution surface has no coordination row

- **Agent:** junior-developer
- **Finding:** the coordination table covers child processes launched for editing and shelling out, but the decision behind it cites only the editor path. The separate execution surface documents a mode where the child inherits the controlling terminal and yuio output is suspended for the duration. Since suspension is being narrowed from process-wide to per-device, a subprocess writing to the terminal could corrupt progress rendering, which is the exact failure the narrowing exists to prevent.
- **Resolution:** a coordination row is added for the subprocess-execution surface, stating that suspension for an inheriting child applies to the destination the child inherits and not to unrelated destinations.
- **Resolved by:** evidence — `yuio/exec.py:390-417` shows the inheriting mode and its suspension; `yuio/exec.py:115-129` shows a channel used as an output handler.
- **Affected decisions:** D16
- **Affected tech-notes:** T2
- **Changed in spec:** Coordinations

### F15: Forced colour on a non-terminal has no stated colour depth or theme

- **Agent:** junior-developer
- **Finding:** three statements cannot all hold. Explicit colour reaches files; capability probing applies only to terminals; the device supplies colour depth. A forced-colour file device therefore has no depth to use and no terminal theme, yet the whole point of the decision is that captured output looks right when replayed.
- **Resolution:** when colour is forced, a non-terminal destination uses the globally resolved colour depth and the probed terminal theme when one exists, falling back to a defined default theme otherwise. Unicode support continues to be determined from the destination's own encoding rather than from the terminal.
- **Resolved by:** evidence — the current code already hands the globally resolved depth to non-terminal destinations under an explicit setting (`yuio/term.py:557-560`), and determines unicode support per stream (`yuio/term.py:535`).
- **Affected decisions:** D3
- **Affected tech-notes:** —
- **Changed in spec:** Edge Cases and Failure Modes

### F16: One failure row conflates two cases with opposite right answers

- **Agent:** junior-developer
- **Finding:** the row saying a write to a closed destination surfaces the error to the caller covers both a destination the program closed itself and a pipe whose reader went away. A downstream reader closing the pipe is normal, and under the stated behavior every subsequent message call raises.
- **Resolution:** the row is split. A destination closed by the program surfaces the error. A destination whose reader has gone away stops further writes to that destination silently and does not raise, leaving other destinations unaffected.
- **Resolved by:** evidence — the standard idiom of piping a program into a pager that exits early is a supported use of the destinations channels write to.
- **Affected decisions:** —
- **Affected tech-notes:** —
- **Changed in spec:** Edge Cases and Failure Modes

### F17: Detected CI ignores the value of the variable

- **Agent:** edge-case-explorer
- **Finding:** the CI check tests only for the presence of the variable, so exporting it set to a false value, a common convention for declaring the opposite, still forces non-interactive behavior on a real attended terminal.
- **Resolution:** kept as-is for this feature and recorded as deferred. This is preserved behavior that predates the feature, the fix is independent of the channel model, and changing detection semantics inside a release that already breaks the output API mixes two unrelated changes. Reopening trigger recorded.
- **Resolved by:** evidence — `yuio/term.py:456-467` shows presence-based detection predating this work.
- **Affected decisions:** D15
- **Affected tech-notes:** —
- **Changed in spec:** Deferred (YAGNI)

### F18: The pre-parse colour scan misreads tokens it does not own

- **Agent:** edge-case-explorer, corroborated by junior-developer
- **Finding:** the scan matches any argument anywhere on the command line, with no awareness of the end-of-options separator or of which subcommand owns which flag, and it recognises only the joined form of a value rather than the separated form the declared flag also accepts. A pass-through argument that merely looks like the flag therefore sets colour for the entire run, and an invalid or separated value is silently ignored before the parser reports it.
- **Resolution:** the spec states the scan's boundaries as behavior: it stops at the end-of-options separator, recognises both the joined and separated value forms, and treats an unrecognised value as absent so that the declared flag reports it. The resolved value still does not change during the run.
- **Resolved by:** evidence — the scan's current matching at `yuio/term.py:844-860`; the declared flag's grammar accepting a separated value at `yuio/app.py:1594-1608`.
- **Affected decisions:** D7
- **Affected tech-notes:** —
- **Changed in spec:** Edge Cases and Failure Modes, Coordinations

### F19: The background resume notice has no stated destination

- **Agent:** junior-developer, corroborated by edge-case-explorer
- **Finding:** the flow says the program reports that input is needed and how to resume it, without saying where. Combined with the invisible-prompt case, the one message whose entire purpose is to be seen is the one most likely to land somewhere nobody is looking.
- **Resolution:** the resume notice targets the terminal whenever one is reachable, regardless of which destination the question itself uses. When no terminal is reachable the process is not backgrounded in the relevant sense and the notice is not produced.
- **Resolved by:** evidence — the foreground check requires a terminal file descriptor to be meaningful at all (`yuio/term.py:947-951`), so a reachable terminal is a precondition of the flow firing.
- **Affected decisions:** D22
- **Affected tech-notes:** —
- **Changed in spec:** Alternate Flows and States

### F20: The spec's central claims are not verifiable under the current test harness

- **Agent:** test-engineer
- **Finding:** the harness collapses the distinctions the feature depends on, twice over. The shared fixture passes a terminal straight into the output manager so ordinary messages land on the same buffer as the terminal, and the interaction mocker separately aliases both process streams onto that buffer for any test driving a simulated keyboard. Every existing message assertion targets that one buffer, so a regression swapping one destination for another would pass. Heading separation across devices, device grouping, and prompt routing are all currently unobservable.
- **Resolution:** recorded as an implementation-stage requirement rather than a spec behavior, with one exception: the spec now states that a caller can supply distinct destinations and observe them independently, because that separability is a property the feature commits to and not merely a testing convenience. The reviewer's counter-finding is carried forward, that the plumbing to separate destinations already exists and one existing test already demonstrates the pattern, so this is smaller than it appears. The reviewer also concluded no pseudo-terminal is needed for any committed behavior, and recommended against introducing one.
- **Resolved by:** evidence — `test/conftest.py:233-241` and `945-947` for the double collapse; `test/test_io.py:29-53` for the existing separated pattern.
- **Affected decisions:** D6, D8
- **Affected tech-notes:** T1, T2
- **Changed in spec:** Outcome

### F21: The evidence for pinning the child's error stream is an absence

- **Agent:** junior-developer
- **Finding:** the decision cites that nothing explains why the child's error stream is left inherited. That is the absence of a rationale, not evidence that the current behavior is wrong. No incident, report, or failing case is cited, and the change breaks anyone relying on the child's error output being inherited.
- **Resolution:** the evidence line is reclassified as rationale rather than evidence, and the decision is kept on that basis. The reasoning stands on its own, that pinning two of three streams to the terminal so a full-screen child works, while leaving its errors to land in a redirected destination, defeats the purpose of the pinning. The behavior change is added to the migration notes.
- **Resolved by:** evidence — reclassification only; no new evidence found for or against.
- **Affected decisions:** D16
- **Affected tech-notes:** —
- **Changed in spec:** User Interactions

### F22: An uncited appeal to convention

- **Agent:** junior-developer
- **Finding:** the Outcome section states that scripted runs behave the same way as other command-line tools, where a redirected input stream means the program does not ask questions. The convention is genuinely mixed; many familiar tools read the redirected stream and treat it as the answer. Presenting a design intent as an industry norm makes the decision look more settled than it is.
- **Resolution:** restated as the design intent it is, attributed to the feature's purpose rather than to an external norm.
- **Resolved by:** evidence — no corroborating source was found for the claim as stated, and the underlying decision rests on the author's stated intent, which is legitimate evidence on its own.
- **Affected decisions:** D9
- **Affected tech-notes:** —
- **Changed in spec:** Outcome

### F23: The prompt-style condition does not follow from its own rationale

- **Agent:** junior-developer
- **Finding:** the prompt-style decision says a rich prompt requires both destinations to be terminals and colour to be available, and explains this as following from what each style requires, namely keystrokes and drawing. Colour is neither. The real source is preserved current behavior, where the rich-prompt capability is defined as colour support at or above the basic level combined with both streams being terminals. A user disabling colour therefore also loses arrow-key selection, which may be intended but is not stated.
- **Resolution:** the decision now cites the preserved capability rule and states what colour availability stands in for, namely support for the control sequences a rich prompt needs. The consequence for a user who disables colour is stated in the spec.
- **Resolved by:** evidence — `yuio/term.py:369-376`.
- **Affected decisions:** D14
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow

### F32: The skipped-question report was specified as existing, not as reaching anyone

- **Agent:** user-experience-designer
- **Finding:** the draft said a question that cannot be asked "reports which fallback it used", leaving four properties unspecified: where the report goes, when it appears, what it contains, and whether it is visible at default verbosity. Any one of them can make it useless. The no-terminal flow mentioned no report at all, so the two sections disagreed. The operator most affected is someone triaging an unattended run who sees a wrong result and cannot tell that a decision point was passed silently.
- **Resolution:** the report becomes a hard requirement with all four properties fixed: one line, at default verbosity, naming the question, the value used, and the reason, written to the destination the question would have used. Added to the no-terminal flow as well so the sections agree.
- **Resolved by:** evidence — the current non-interactive path returns a default with no report (`yuio/io.py:1531-1537`).
- **Affected decisions:** D19
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow, Alternate Flows and States, User Interactions

### F33: A destructive confirmation and a cosmetic question are auto-answered identically

- **Agent:** user-experience-designer
- **Finding:** every question follows one rule, use the default or fail. A developer writing a confirmation with a convenience default gets a wizard step interactively and an unattended auto-confirm of an irreversible action in a redirected run, protected only by a status line. Nothing lets a question declare that it must not be answered on the user's behalf.
- **Resolution:** stated as a contract rather than new surface. Supplying a default declares the value is safe to apply unattended; a question that must not be auto-answered is expressed by supplying no default, which makes an unattended run fail. Both behaviors already exist, so this names the existing contract and makes the safe path the explicit one.
- **Resolved by:** evidence — the existing arguments already produce both outcomes (`yuio/io.py:1531-1537`).
- **Affected decisions:** D24
- **Affected tech-notes:** —
- **Changed in spec:** User Interactions

### F34: Warn-then-proceed on a secret was argued to be an inadequate signifier

- **Agent:** user-experience-designer
- **Finding:** the warning goes to the ordinary destination, which is the destination whose visibility is already in question, so in the silenced-error-stream case it is discarded and the user types a credential in clear text with no indication. The user is informed rather than consulted, leaving a reaction-time defence for a credential, and the fallback reads the secret from a destination that may be a pipe, which is what the decision exists to prevent. The reviewer recommended failing by default with an explicit opt-in to degrade, matching the consent shape already used for non-terminal input.
- **Resolution:** rejected by the author, who chose to follow the standard library's password helper, which degrades rather than failing. Recorded under the decision's rejected alternatives with the reviewer's reasoning intact so the trade-off stays visible. Two of the reviewer's sub-points were adopted independently: the half-open terminal case is now covered, and the record written after a secret question never contains the value.
- **Resolved by:** user input — "keep warn-then-proceed, this mirrors python's getpass".
- **Affected decisions:** D12
- **Affected tech-notes:** —
- **Changed in spec:** Alternate Flows and States, Edge Cases and Failure Modes

### F35: The record written after a secret question had no stated exclusion

- **Agent:** user-experience-designer
- **Finding:** the rule that a record of the question and the chosen answer is written to the destination has no exception for secrets, while the alternate flow exempts only the echo. Read literally it writes the password into the ordinary destination after a successful secret prompt, which is the leak the path exists to avoid.
- **Resolution:** the record states that a value was supplied and never contains it.
- **Resolved by:** evidence — the general record rule and the echo exemption were separate statements in the draft, so nothing prevented the literal reading.
- **Affected decisions:** D21
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow

### F36: Questions are the single exception to the feature's headline rule

- **Agent:** user-experience-designer
- **Finding:** the spec claims destinations leave the call, then puts one back on questions. A developer who has internalised the rule meets a counter-example in the same code block and cannot write the form the rule predicts.
- **Resolution:** accepted as a deliberate asymmetry rather than removed. A question needs an output stream and an input stream together, which a channel does not carry, and the explicit terminal argument is also the visibility escape hatch the author relies on for the redirected-prompt trade-off. Moving questions onto channels is recorded under the naming decision's rejected alternatives.
- **Resolved by:** user input — the author retained the terminal argument when resolving the prompt-routing trade-off.
- **Affected decisions:** D11
- **Affected tech-notes:** —
- **Changed in spec:** —

### F37: The opt-in flag names the mechanism rather than the intent

- **Agent:** user-experience-designer
- **Finding:** the flag permitting a non-terminal input stream states a file-descriptor property, and its negation inside a true value forces a double-negative parse at every reading. The developer's intent is that the question may be answered by a script.
- **Resolution:** accepted and applied. The flag is renamed to state what the caller permits rather than which stream property is tested, and the negation inside a true value is gone. The chosen word is the one the library already uses for this exact condition in the two docstrings that define the current behavior, so a reader of the existing documentation already has it; the `allow_` prefix was kept because it is established across ten existing parameters. Naming it for a pipe specifically was considered and rejected as narrower than the behavior, which also covers a file redirect.
- **Resolved by:** user input — the author asked for a proposed rename and approved it.
- **Affected decisions:** D10
- **Affected tech-notes:** —
- **Changed in spec:** User Interactions

### F38: Disabling colour also removes the visible list of choices

- **Agent:** user-experience-designer
- **Finding:** colour is a presentation preference, but it also gates the rich prompt, so disabling it silently changes the interaction model from selecting on a displayed list to typing a value from memory. The population that disables colour is disproportionately the one least able to absorb that change: screen-reader users, low-vision users on monochrome or custom-contrast terminals, and users in embedded editor shells. Documenting the degradation does not mitigate it.
- **Resolution:** the plain line prompt lists the valid choices in its text, so recognition is preserved whichever prompt style is used. One sentence, no new surface, and the existing plain path already composes a prompt that can carry a description of accepted input.
- **Resolved by:** evidence — `yuio/io.py:1609-1622` shows the plain prompt already assembling an input description.
- **Affected decisions:** D20
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow

### F39: The end user has no way to say "I am here, ask me"

- **Agent:** user-experience-designer
- **Finding:** every interactivity decision is made for the end user, and the only end-user-facing control in the whole surface governs colour. Someone on a machine with the continuous-integration variable exported, or running an attended job on a runner, gets every question auto-answered with a human at the keyboard and no escape hatch.
- **Resolution:** deferred with a reopening trigger rather than added. No end user has asked for it, and the escape hatch that exists today belongs to the developer, who names a terminal on the question. Recorded rather than dropped because this feature does widen the set of situations in which questions are skipped.
- **Resolved by:** evidence — fails the evidence test as a commitment for this release; no user-described need, dependency, or existing code path was found.
- **Affected decisions:** D15
- **Affected tech-notes:** —
- **Changed in spec:** Deferred (YAGNI)

## Minor edits

- F24: Decision counts in the Summary are not reproducible, since most decisions cite both user input and a code anchor — junior-developer — Summary
- F25: House spec template has a Terms section this spec omits, while introducing the nouns most in need of one — junior-developer — Terms (new section)
- F26: The redirected-input retry flow describes exhaustion during retries but does not close its own loop by naming the exit — junior-developer — Alternate Flows and States
- F27: End-of-input on the very first read with non-terminal input consented to is not literally assigned an outcome, though both readings lead to the same result — edge-case-explorer — Edge Cases and Failure Modes
- F28: Stale layout state after file-identity reuse is cosmetic only and is recorded as deferred rather than specified — edge-case-explorer — Deferred (YAGNI)
- F29: The foreground check reads only the output side of a device, which overlaps almost entirely with the already-deferred two-terminals case — edge-case-explorer — Deferred (YAGNI)
- F30: A message sent to the terminal channel when no terminal is reachable has no stated outcome, unlike the question case — junior-developer — Edge Cases and Failure Modes
- F31: Device lifetime and who owns a supplied destination handle are not stated — junior-developer — Edge Cases and Failure Modes
