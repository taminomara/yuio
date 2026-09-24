# Feature Specification: IO Channels and Shared Destinations

Restructures yuio's output model so that a channel owns where its messages go, and so that formatting state follows the destination rather than the process. Interactive prompts stop reaching the terminal unconditionally and follow their channel instead.

<!--
SCOPE NOTE ON API NAMES

yuio is a library. Its public API is its user-facing surface, in the same way screen
vocabulary is the user-facing surface of an application. Public API names, the
`--color` flag, and the shape of `setup()` therefore appear in this spec as behavior.

Internal machinery does not: manager classes, private helpers, module globals, file
paths, and line numbers stay out. Where this spec names something public, it is
specifying what a caller writes and what they observe, not how it is built.

Reviewers: public API names are in scope by design and are not "mechanics leaking
into spec". Internal names are still out of scope; flag those.
-->

## Terms

- **Channel** — a route for messages. A channel owns its destination and may override formatting. `MessageChannel` is the public type.
- **Terminal** — an output stream, its paired input stream, and what they can display. `Term` is the public type. A question is asked on one.
- **Destination** — plain language for the place output lands. Not a public type. The built-in channels share a destination when their streams refer to the same place; a channel built with its own terminal always has its own ([D6](artifacts/decision-log.md#d6-the-built-in-channels-share-a-destination-caller-built-ones-do-not)).

There is no third concept. Formatting state is grouped by destination among the built-ins, but a caller never names or holds that grouping ([D17](artifacts/decision-log.md#d17-destination-grouping-stays-internal-and-covers-the-built-ins-only)).

## Outcome

A caller can predict where output lands and what it looks like from its channel alone. Redirecting one stream no longer changes the appearance of output on another. A redirected input source means the program does not stop to ask questions, so unattended runs complete.

Three specific problems disappear. Blank-line separation around headings stops depending on output the reader never saw. There stops being more than one way to name a destination on a message call. And a question's prompt and its record stop landing in different places.

One consequence is deliberate and worth stating up front rather than burying: because a question follows its channel, redirecting that channel's destination sends the prompt there too. A program whose error stream is silenced can therefore ask a question the user cannot see. The caller controls this by naming a terminal on the question ([D9](artifacts/decision-log.md#d9-prompts-follow-their-channel-not-the-terminal)).

## Actors and Triggers

- **Actors** — developers building command-line programs with yuio; end users running those programs; scripts and continuous-integration jobs running those programs unattended.
- **Triggers** — any call that produces output or asks a question; program startup, when colour policy is resolved.
- **Preconditions** — none. Every behavior below has a defined result when no terminal is present.

## Primary Flow

### How a message reaches its destination

1. The program starts. Colour policy is resolved once, from the environment and the command line, before any output is produced and before arguments are parsed ([D7](artifacts/decision-log.md#d7-colour-resolved-once-before-argument-parsing)).
2. The caller invokes a message function, either the module-level one or one on a channel.
3. The channel supplies the destination. Message calls do not accept a destination of their own ([D4](artifacts/decision-log.md#d4-destination-moves-from-the-call-to-the-channel)). Every channel keeps the destination it was given for its lifetime. The built-in channels take theirs from the program's streams as they stand when the output machinery is first built, whether that happens through an explicit setup call or on first use, so rebinding those streams afterwards does not move them ([D27](artifacts/decision-log.md#d27-channels-bind-to-the-streams-captured-at-setup), [T1](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup)).
4. The destination supplies display capabilities: colour depth, unicode support, and its natural width — those three, and not the stream written through, which stays with the channel. The channel may override formatting, including width and theme ([D5](artifacts/decision-log.md#d5-lazy-module-attributes-for-the-default-and-standard-channels)).
5. The destination supplies the layout state. A heading gains a blank line above it only when something was already written **to that same destination** ([D8](artifacts/decision-log.md#d8-layout-state-belongs-to-the-destination), [T1](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup)).
6. The message is written. A channel may divert where its output is emitted, for example into a progress pane, while still resolving its destination for capabilities and formatting ([D18](artifacts/decision-log.md#d18-a-channel-may-divert-emission-without-changing-its-destination)).

### How a question is answered

1. The caller asks a question. Unless a terminal is named on the call, the question uses the default channel's destination and reads from that destination's input stream ([D9](artifacts/decision-log.md#d9-prompts-follow-their-channel-not-the-terminal)).
2. If that input stream is not a terminal, the question is not asked. The unattended default is used, falling back to the interactive default when no unattended default was given, and the call fails when neither exists. The input stream is left unread ([D9](artifacts/decision-log.md#d9-prompts-follow-their-channel-not-the-terminal), [D10](artifacts/decision-log.md#d10-one-boolean-governs-redirected-input)).
3. Whenever a question is skipped this way, the program reports it: one line, at default verbosity, naming the question, the value used, and why it was not asked. For a question whose answer is secret, the report states that a default was applied and never names the value ([D19](artifacts/decision-log.md#d19-a-skipped-question-is-always-reported), [D28](artifacts/decision-log.md#d28-a-skipped-secret-question-does-not-name-its-default)).
4. If the input stream is a terminal, the question is asked. A rich selection prompt is used when the destination is also a terminal and colour is available; otherwise a plain line prompt, which lists the valid choices in its text ([D14](artifacts/decision-log.md#d14-prompt-style-ladder), [D20](artifacts/decision-log.md#d20-the-plain-prompt-lists-its-choices)).
5. The answer is read, validated, and returned. A record of the question and the chosen answer is written to the destination the prompt appeared on. For a secret answer the record states that a value was supplied and never contains it ([D21](artifacts/decision-log.md#d21-a-secret-value-never-appears-in-the-record)).

## Alternate Flows and States

### Accepting a redirected input source

- **Entry condition:** the caller explicitly opts in to reading a non-terminal input stream.
- **Sequence:** the prompt is written to the destination as usual. A single line is read and validated. No rich selection prompt is offered, because a redirected stream cannot supply keystrokes.
- **Exit:** the parsed answer is returned. On a validation failure the prompt repeats, consuming further lines. When the stream is exhausted, at any point including the first read, the outcome is the same as end-of-input generally: the unattended default is used, or the call fails ([D13](artifacts/decision-log.md#d13-end-of-input-does-not-fall-back-to-the-terminal)).

### Forcing a question to reach a person

- **Entry condition:** the caller names the terminal on the question, or asks for a secret value, which selects the terminal by default unless the caller names a destination on the question or permits a redirected input stream ([D12](artifacts/decision-log.md#d12-secret-prompts-target-the-terminal-by-default)).
- **Sequence:** the prompt is written to the terminal and the answer read from it, regardless of how the program's ordinary streams are redirected. Secret answers are not echoed.
- **Exit:** the answer is returned. When echo cannot be suppressed on the stream being read, a secret prompt warns that the answer may be visible and then reads it anyway; a forced prompt whose terminal cannot be read uses its unattended default or fails.

### Running with no terminal anywhere

- **Entry condition:** no destination is a terminal, or a continuous-integration environment is detected ([D15](artifacts/decision-log.md#d15-detected-ci-suppresses-rich-prompts-and-progress-rendering)).
- **Sequence:** rich prompts and animated progress rendering are suppressed. Messages are written plainly. Questions use their unattended defaults, each reported per the rule above.
- **Exit:** the program completes without stopping for input.

### Program moved to the background

- **Entry condition:** a question is about to be asked and the program is not in the foreground of its terminal.
- **Sequence:** the program reports that input is needed and how to resume it, then suspends itself. That notice targets the terminal whenever one is reachable, regardless of which destination the question itself uses ([D22](artifacts/decision-log.md#d22-the-resume-notice-targets-the-terminal)).
- **Exit:** on resume, the question is asked normally.

## Edge Cases and Failure Modes

| Condition | Required Behavior |
|-----------|-------------------|
| Input stream is at end-of-input while a terminal is attached | The unattended default is used, or the call fails when none exists. The question is not re-routed to the terminal ([D13](artifacts/decision-log.md#d13-end-of-input-does-not-fall-back-to-the-terminal)). |
| Destination is redirected but the input stream is still a terminal | The question is asked. The prompt lands in the redirected destination and the answer is read from the terminal. The user sees nothing unless the caller named a terminal on the question ([D9](artifacts/decision-log.md#d9-prompts-follow-their-channel-not-the-terminal)). |
| Ordinary output and errors both point at one terminal, or both are redirected to one file | One destination, so headings separate correctly across both and a prompt does not disturb progress rendering ([D6](artifacts/decision-log.md#d6-the-built-in-channels-share-a-destination-caller-built-ones-do-not), [T1](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup)). |
| Ordinary output is redirected to a file while errors stay on the terminal | Two destinations. Layout state, colour, and width are tracked separately, and a pause for a prompt does not stall output headed for the file ([T2](artifacts/feature-technical-notes.md#t2-suspension-covers-the-default-channels-destination)). |
| Output is suspended | The default channel's destination is suspended, and only that one — a suspender takes no destination. Since progress follows that same channel, a redirected default channel means there is nothing rendering to interrupt ([D29](artifacts/decision-log.md#d29-progress-follows-the-default-channel)). |
| A channel the caller built points at the terminal a prompt is using | It is not held by the pause, so it can write into the prompt. The caller aimed a second channel at a screen the library was already using ([D6](artifacts/decision-log.md#d6-the-built-in-channels-share-a-destination-caller-built-ones-do-not), [T2](artifacts/feature-technical-notes.md#t2-suspension-covers-the-default-channels-destination)). |
| A built-in channel's stream has no file descriptor, such as an in-memory buffer | It is its own destination, always distinct from every other ([T1](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup)). |
| Output and errors are directed at two different terminals | Two destinations. They are not the same open place, so nothing groups them, and layout state is tracked separately ([T1](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup)). |
| Colour is explicitly requested and the destination is a file or pipe | Colour is written, using the globally resolved depth and the probed terminal theme when one exists, otherwise a defined default theme. Unicode support still comes from the destination's own encoding ([D3](artifacts/decision-log.md#d3-explicit-colour-applies-to-every-destination)). |
| Colour is not explicitly requested and the destination is not a terminal | Output is plain. |
| Colour is requested through both the environment and the command line | The command line wins. The value is resolved once and does not change for the life of the program ([D7](artifacts/decision-log.md#d7-colour-resolved-once-before-argument-parsing)). |
| The command line carries a token that looks like the colour flag but belongs to something else | The scan stops at the end-of-options separator and ignores anything after it. A value joined to the flag is recognised; a value in the following token is not, so a subcommand name is never consumed. An unrecognised value is treated as absent, so the declared flag reports it ([D7](artifacts/decision-log.md#d7-colour-resolved-once-before-argument-parsing)). |
| A terminal is writable but not readable, or the reverse | The input side decides. A terminal that cannot be read does not satisfy a question's input requirement, so the question is not asked and the unattended default applies. A terminal that cannot be written to does satisfy it: the question is asked, a secret answer is still not echoed because echo is arranged on the input side, and the prompt lands wherever the terminal lookup fell back to. The warned fallback belongs to a read that cannot suppress echo, not to half a terminal ([D12](artifacts/decision-log.md#d12-secret-prompts-target-the-terminal-by-default)). |
| A child process is launched while the terminal's streams are unusable | The launch fails with an error naming the condition rather than propagating a low-level stream error ([D16](artifacts/decision-log.md#d16-child-processes-receive-the-terminal-on-all-three-streams)). |
| A message is sent to a terminal that cannot be reached | The message is written to the default channel's destination instead, so it is not lost. |
| A secret prompt is requested while a continuous-integration environment is detected | The prompt is not asked and the unattended default applies, or the call fails when none exists. Detected CI suppresses interaction even when a terminal is physically reachable, and a secret prompt is not exempt ([D15](artifacts/decision-log.md#d15-detected-ci-suppresses-rich-prompts-and-progress-rendering)). A caller who permits a redirected input stream is saying where the answer comes from, and that reads the stream here as it does for every other question ([D12](artifacts/decision-log.md#d12-secret-prompts-target-the-terminal-by-default)). |
| The program closes a destination it gave to a channel, then writes | The write fails and the error surfaces to the caller. Other channels are unaffected. |
| A reader closes a pipe the program is writing to | Further writes to that destination stop silently and do not raise. Other destinations are unaffected. |
| Two channels the caller constructed point at one place | They do not share layout state, so headings separate independently. The caller owns any destination it supplies, including opening, flushing, and closing it ([D6](artifacts/decision-log.md#d6-the-built-in-channels-share-a-destination-caller-built-ones-do-not)). |

## User Interactions

This feature's user surface is the public API and the `--color` flag.

- **Affordances.**
  - Module-level message functions write to the default channel, which is the error stream. The default channel and channels for the program's standard streams are module attributes, built on first access so nothing is constructed at import ([D5](artifacts/decision-log.md#d5-lazy-module-attributes-for-the-default-and-standard-channels)). Misspelling any name on the module stays a type error for callers, which the mechanism does not give for free ([T3](artifacts/feature-technical-notes.md#t3-lazy-module-attributes-must-stay-visible-to-type-checkers)).
  - Every other channel is constructed, with its destination given as a single argument accepting either a stream or a full terminal. A terminal is the richer form of the same thing, not a competing spelling, so nothing has to be checked against anything. That is where destination belongs under this feature's central rule ([D4](artifacts/decision-log.md#d4-destination-moves-from-the-call-to-the-channel)).
  - A channel reports its own resolved destination, so a caller never has to recover it by building a formatting context and reading it back ([D5](artifacts/decision-log.md#d5-lazy-module-attributes-for-the-default-and-standard-channels)).
  - Message calls take content, presentation flags, and an optional formatting context. Width, theme, and the other formatting settings are named on the channel, not repeated on every call ([D4](artifacts/decision-log.md#d4-destination-moves-from-the-call-to-the-channel)).
  - A formatting context comes from a channel, which is what knows the destination the context must be sized and coloured for. There is no module-level way to build one ([D25](artifacts/decision-log.md#d25-the-module-level-formatting-context-factory-is-removed)).
  - The terminal is obtained through the existing terminal accessor and passed to a question that must reach a person.
  - Global setup configures theme and stream wrapping and customises the default channel. It does not set colour, which comes from the environment and the command line before argument parsing and cannot be changed once resolved ([D2](artifacts/decision-log.md#d2-setup-owns-global-policy-and-the-default-channel-only), [D23](artifacts/decision-log.md#d23-setup-does-not-set-colour)).
  - Questions accept a terminal naming where to ask, and a flag permitting a redirected input stream ([D10](artifacts/decision-log.md#d10-one-boolean-governs-redirected-input), [D11](artifacts/decision-log.md#d11-the-terminal-argument-on-a-question-is-named-term)).
  - `--color` and `--no-color` remain available, alongside the existing environment variables.
  - **The question surface below is superseded** by [interactive-run-detection](../interactive-run-detection.md): the two bullets above about naming a terminal on a question and permitting a redirected input stream, the `# Questions.` lines in the sample, and the two `added` rows for those arguments in the table. A question takes neither argument. It is asked only where a run is one somebody is watching, which `yuio.io.interactive()` reports, and the override that replaces `ask("Token?", term=yuio.term.get_tty())` is the `--interactive` flag. `allow_redirected_input` does not ship at all: a run answered from a file or a pipe is not one somebody is watching, and the stream is left unread.

  ```python
  # Messages: destination comes from the channel.
  yuio.io.info("...")            # default channel -> stderr
  yuio.io.stdout.info("...")     # built-ins, built on first access
  yuio.io.stderr.info("...")

  log = yuio.io.MessageChannel(open("run.log", "w"), width=120)
  log.info("...")
  log.term                       # the resolved destination

  # A formatting context comes from a channel.
  ctx = yuio.io.stderr.make_repr_context()
  ctx = yuio.io.MessageChannel(term=t).make_repr_context()   # any terminal

  # Global policy. Colour is not set here.
  yuio.io.setup(theme=..., wrap_stdio=True)

  # Questions.
  region = yuio.io.ask("Region?", default="us-east")        # terminal-only
  name   = yuio.io.ask("Name?", allow_redirected_input=True)  # accepts a pipe
  token  = yuio.io.ask("Token?", term=yuio.term.get_tty())  # must reach a person
  secret = yuio.io.ask("Password?", parser=Secret())        # terminal by default
  ```

- **Surface changes.** The change ships as a break ([D1](artifacts/decision-log.md#d1-the-change-lands-as-a-clean-break)). This table is the authoritative record of what changes on the public surface, and doubles as the migration guide. The cookbook, the examples, and the bundled agent references are updated as part of this work.

  | Change | Was | Is |
  |---|---|---|
  | removed | `info(..., to_stdout=True)`, and the same on every other message function | `yuio.io.stdout.info(...)` |
  | removed | `info(..., to_stderr=True)` | the module-level function, or `yuio.io.stderr` |
  | removed | `info(..., term=...)` | a channel constructed with that destination |
  | removed | `info(..., width=)`, `theme=`, `multiline=`, `highlighted=`, `max_depth=` | name them on the channel, or pass a formatting context ([D4](artifacts/decision-log.md#d4-destination-moves-from-the-call-to-the-channel)) |
  | removed | `MessageChannel(to_stdout=True)` / `(to_stderr=True)` | `yuio.io.stdout` / `yuio.io.stderr` |
  | removed | the module-level formatting-context factory, in any form | `channel.make_repr_context()` ([D25](artifacts/decision-log.md#d25-the-module-level-formatting-context-factory-is-removed)) |
  | removed | a formatting context passed to name a destination | the context survives in its formatting role only; destination comes from the channel |
  | removed | the terminal argument on global setup | construct a channel for the destination you want ([D30](artifacts/decision-log.md#d30-global-setup-no-longer-takes-a-terminal)) |
  | removed | the channel argument on the suspender | nothing. It suspends the default channel's destination, and its own messages go through the default channel, so there is nothing left for the argument to select ([T2](artifacts/feature-technical-notes.md#t2-suspension-covers-the-default-channels-destination)) |
  | added | — | `yuio.io.stdout` and `yuio.io.stderr`, built on first access ([D5](artifacts/decision-log.md#d5-lazy-module-attributes-for-the-default-and-standard-channels), [T3](artifacts/feature-technical-notes.md#t3-lazy-module-attributes-must-stay-visible-to-type-checkers)) |
  | added | — | a channel's own resolved destination, replacing the round trip through a formatting context |
  | added | — | a terminal argument on a question, which previously could not be pointed anywhere ([D11](artifacts/decision-log.md#d11-the-terminal-argument-on-a-question-is-named-term)) |
  | added | — | a flag on a question permitting a redirected input stream ([D10](artifacts/decision-log.md#d10-one-boolean-governs-redirected-input)) |
  | changed | a channel's destination given as one of several mutually exclusive arguments | one argument accepting either a stream or a terminal ([D5](artifacts/decision-log.md#d5-lazy-module-attributes-for-the-default-and-standard-channels)) |
  | changed | a question always reaching the terminal | a question follows its channel unless a terminal is named ([D9](artifacts/decision-log.md#d9-prompts-follow-their-channel-not-the-terminal)) |
  | changed | a child process inheriting the parent's error stream | the child receives the terminal on all three streams ([D16](artifacts/decision-log.md#d16-child-processes-receive-the-terminal-on-all-three-streams)) |
  | changed | string conversion of a formatted value reaching into the output layer | the output layer registers a factory the formatting layer calls ([D26](artifacts/decision-log.md#d26-string-conversion-resolves-its-formatting-context-through-a-registered-factory)) |

- **Feedback.** A skipped question always produces one line at default verbosity, naming the question, the value used, and the reason ([D19](artifacts/decision-log.md#d19-a-skipped-question-is-always-reported)). It goes to the destination the question would have used. A prompt issued while the program is backgrounded reports how to resume it, on the terminal.
- **Error states.** A question with no usable input stream and no default fails with an error identifying the condition. A secret prompt that cannot suppress echo on the stream it reads warns before reading, so the caller learns the answer may have been visible.
- **Unattended contract.** Supplying a default declares that the value is safe to apply unattended. A question that must not be answered on the user's behalf, such as confirming a destructive action, is expressed by supplying no default, which makes an unattended run fail rather than proceed ([D24](artifacts/decision-log.md#d24-a-default-declares-the-value-is-safe-unattended)).

## Coordinations

| Coordinating System | Direction | Interaction | Ordering / Consistency Requirement |
|---------------------|-----------|-------------|-----------------------------------|
| Application layer (argument parsing) | inbound | Declares `--color` and `--no-color` for help text, completion, and validation | Colour is already resolved before parsing begins; the declared flag does not re-apply the setting ([D7](artifacts/decision-log.md#d7-colour-resolved-once-before-argument-parsing)) |
| Standard logging | outbound | Log records are written through a channel | Records respect the same suspension and progress-clearing rules as ordinary messages on that destination ([T2](artifacts/feature-technical-notes.md#t2-suspension-covers-the-default-channels-destination)) |
| Child processes launched for editing or shelling out | outbound | The child is given the terminal for its input, its output, and its errors | All three point at one destination, so the child's error output is visible wherever its prompts are ([D16](artifacts/decision-log.md#d16-child-processes-receive-the-terminal-on-all-three-streams)) |
| Subprocess execution that inherits the terminal | outbound | yuio output is suspended while the child holds the terminal | Suspension applies to the default channel's destination. A child inheriting both standard streams is covered for whichever of them that is ([T2](artifacts/feature-technical-notes.md#t2-suspension-covers-the-default-channels-destination)) |
| Progress rendering | internal | Animated progress is drawn on the default channel's destination and cleared before other output there | Redirecting that stream stops progress, as it does today. Only the destination being written to is cleared; others continue undisturbed ([D29](artifacts/decision-log.md#d29-progress-follows-the-default-channel), [T2](artifacts/feature-technical-notes.md#t2-suspension-covers-the-default-channels-destination)) |
| Converting a formatted value to a plain string | internal | The formatting layer asks for a context through a slot the output layer fills when it is imported | A program that never imports the output layer renders without capabilities rather than starting background work; nothing is cached between conversions ([D26](artifacts/decision-log.md#d26-string-conversion-resolves-its-formatting-context-through-a-registered-factory)) |
| Terminal capability probing | inbound | Colour depth and theme are queried from the terminal | Probing happens once, before the first output, and applies to terminals; a non-terminal destination uses probed results only when colour is forced |

## Out of Scope

- Defects found while specifying this feature that it does not cause and does not fix. They are recorded separately in the output-subsystem bug list under `docs/plans/` so each can ship as a fix in its own right, rather than being indistinguishable from a migration requirement in a release that already breaks the output API.
- Restoring terminal state after abrupt termination. A program killed during a rich prompt can still leave the terminal modified; adding signal handling is separate work.
- Thread-safety guarantees for concurrent questions on one destination. The current absence of a guarantee is unchanged.
- Coherent output when a caller supplies two separately-opened handles to one file. The caller owns supplied handles.
- Changing what themes exist or how they render, and changing the widget toolkit, its keybindings, or its appearance.
- A compatibility layer for the previous destination arguments ([D1](artifacts/decision-log.md#d1-the-change-lands-as-a-clean-break)).

## Deferred (YAGNI)

### Reading the foreground state from both sides of a destination

- **Why deferred:** fails the evidence test. The check that decides whether the program holds the foreground reads only the output side of a destination, never the input side. No report, dependency, or existing code path requires reading both.
- **Reopen when:** a case appears where the two sides of one destination disagree about foreground state and the program acts on the wrong answer.
- **Source:** review finding F29. This previously sat under a deferral about distinguishing two different terminals, which no longer exists; see the Edge Cases table, where that case is now simply defined.

### Per-channel colour overrides

- **Why deferred:** replaced by the simpler version. The evidence behind explicit colour is capturing coloured output through a pipe or into a file, and a single global policy applied to every destination satisfies it.
- **Reopen when:** a caller needs coloured output on one destination and plain output on another in the same run.
- **Source:** conversation context while settling colour behaviour.

### A tri-state policy argument on questions

- **Why deferred:** replaced by the simpler version. Directing a question at the terminal is a destination choice, already expressible by naming a terminal. That leaves one binary policy, which a boolean covers.
- **Reopen when:** a fourth prompt policy appears that is not expressible as a destination plus the boolean.
- **Source:** conversation context while settling the prompt policy knob.

### Pointing global setup at a terminal

- **Why deferred:** fails the evidence test. The argument exists so a caller can hand global setup a terminal and have every ordinary message follow it, which is the single global terminal this feature decomposes. A caller who wants messages somewhere specific constructs a channel for it, which is the same amount of typing and does not move everyone else's output.
- **Reopen when:** a caller needs every message in a program redirected without touching call sites, and says so.
- **Source:** implementation planning, after a review found the parameter's fate unstated while three call sites depended on it.

### Retargeting the default channel through global setup

- **Why deferred:** fails the evidence test. No caller retargets the default destination today; the documented recipe constructs a channel instead. It is also not the neutral knob it appears to be, since questions follow the default channel, so retargeting it would relocate every prompt in the program.
- **Reopen when:** a caller needs all ordinary messages routed somewhere other than the error stream without touching call sites, and says so.
- **Source:** review finding F13.

### Value-aware continuous-integration detection

- **Why deferred:** out of scope for this feature. Detection tests only for the presence of the environment variable, so setting it to a false value still suppresses interaction. That behavior predates this work, the fix is independent of the channel model, and changing detection semantics inside a release that already breaks the output API mixes two unrelated changes.
- **Reopen when:** this is raised as a defect against a release, or the feature is worked on for its own sake.
- **Source:** review finding F17.

### An end-user control that forces questions to be asked

- **Why deferred:** fails the evidence test as a commitment for this release. No end user has asked for it, and the escape hatch that exists today is for the developer, who names a terminal on the question. It is recorded rather than dropped because this feature does widen the set of situations in which questions are skipped.
- **Reopen when:** a user reports being unable to complete an interactive flow because interaction was suppressed on a machine where a terminal was present.
- **Source:** review finding F39, user-experience-designer.

### Stale layout state after file-identity reuse

- **Why deferred:** fails the evidence test, and the effect is cosmetic. A deleted and recreated file reusing the same identity could inherit an earlier heading-separation flag, costing at most one blank line.
- **Reopen when:** observed in practice.
- **Source:** review finding F28.

## Summary

- **Outcome delivered:** destination, appearance, and interactivity become predictable from a message's channel, and prompts follow their channel instead of always reaching the terminal.
- **Primary actors:** developers building command-line programs with yuio; end users and unattended scripts running them.
- **Decisions settled:** 30 — see [artifacts/decision-log.md](artifacts/decision-log.md)
- **Sub-agents consulted:** junior-developer, user-experience-designer, edge-case-explorer, test-engineer — see [artifacts/team-findings.md](artifacts/team-findings.md)
- **Key adjustments from review:** the third vocabulary word was removed after review showed it named a concept no caller can hold; built-in channel objects became lazily-built module attributes once the premise that lazy initialisation ruled attributes out was found to be wrong; a skipped question now always reports itself; and colour was removed from global setup, where it contradicted the single-resolution rule.
- **Technical notes:** 3 — see [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md)
