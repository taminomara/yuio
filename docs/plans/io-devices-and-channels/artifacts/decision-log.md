# Decision Log: IO Channels and Shared Destinations

Records every decision settled while specifying this feature. Behavioral statements live in [../feature-specification.md](../feature-specification.md).

Evidence citations naming source files refer to the yuio package as it stands before this change. They are current-state anchors for why a decision was made, and are deliberately absent from the spec itself.

## Full decisions

### D1: The change lands as a clean break

- **Question:** should the new model be introduced additively with a deprecation period, or as a break?
- **Decision:** a clean break in a single major release. No compatibility layer for the previous destination arguments. A migration table is published in the spec.
- **Rationale:** the unreleased work already requires a major version bump, so the break is free in versioning terms. A compatibility layer would have to keep accepting a destination on message calls, which is the exact ambiguity the feature exists to remove, along with the runtime error that currently guards it. Shipping without a compatibility layer is a separate decision from shipping without migration guidance; only the first was intended.
- **Evidence:** user input ("Clean break, unreleased changes already require bump to 3.0"); the four-way mutual-exclusion check at `yuio/io.py:2651` that a shim would need to preserve.
- **Rejected alternatives:**
  - Additive with a deprecation cycle — rejected because it preserves the ambiguity for at least one release and doubles the resolution paths meanwhile.
  - A parallel namespace with the current module frozen — rejected because it splits the library's identity indefinitely for a change the version bump already permits.
- **Linked technical notes:** —
- **Driven by findings:** F12
- **Dependent decisions:** D2, D4, D5
- **Referenced in spec:** User Interactions, Out of Scope

### D2: Setup owns global policy and the default channel only

- **Question:** what does global setup configure once destination belongs to channels?
- **Decision:** setup configures theme and stream wrapping, and customises the default channel. It does not enumerate destinations and does not set colour. Callers construct whatever other channels they need.
- **Rationale:** theme and stream wrapping are process-wide policy with one correct value per run. Destinations are a per-use choice, and enumerating them in setup would recreate a central registry every caller has to consult.
- **Evidence:** user input (selected the global-policy shape, with the note that setup customises the default message channel and users construct other channels however they want); the current entry point already takes theme and stream wrapping as global policy (`yuio/io.py:579-619`).
- **Rejected alternatives:**
  - Setup names every destination up front and channels bind to those names — rejected because it makes a registry mandatory for the common case, which needs one destination.
  - Setup keeps taking a single terminal meaning "the default destination" — rejected because a single global terminal is the concept this feature decomposes.
- **Linked technical notes:** —
- **Driven by findings:** F6, F13
- **Dependent decisions:** D5, D23
- **Referenced in spec:** User Interactions

### D3: Explicit colour applies to every destination

- **Question:** when colour is explicitly requested, should destinations that are not terminals receive it, and with what depth and theme?
- **Decision:** yes. An explicit request colours every destination, using the globally resolved depth and the probed terminal theme when one exists, otherwise a defined default theme. Unicode support continues to come from the destination's own encoding. Automatic detection still leaves non-terminals plain.
- **Rationale:** the reason people pass the flag is to capture coloured output through a pipe or into a file, and restricting it to terminals would remove the only case it exists for. Naming the depth and theme sources closes a gap where three separate statements (colour reaches files; probing applies to terminals; the destination supplies capabilities) could not all hold at once.
- **Evidence:** user input; current behavior already hands the globally resolved depth to non-terminal destinations under an explicit setting (`yuio/term.py:557-560`) and determines unicode support per stream (`yuio/term.py:535`).
- **Rejected alternatives:**
  - Terminals only — rejected because it breaks piping coloured output to a pager, the flag's main use.
  - Per-channel opt-in — rejected under the simpler-version test; see the spec's Deferred section.
- **Linked technical notes:** —
- **Driven by findings:** F15
- **Dependent decisions:** D7
- **Referenced in spec:** Edge Cases and Failure Modes

### D4: Destination moves from the call to the channel

- **Question:** where is a message's destination named?
- **Decision:** on the channel, and named once at construction. Message calls no longer accept a destination in any form, and also lose the five scalar formatting overrides they carry today, keeping only an explicit formatting context. Those five remain available on the channel. The module-level formatting-context factory is removed; the channel-level one remains and becomes the only way to obtain a context for a given destination. A formatting context passed to a call survives in its formatting role only.
- **Rationale:** the current API accepts four mutually exclusive ways to name one destination and enforces the exclusivity with a runtime error. A runtime error guarding four spellings of a single concept means the concept belongs somewhere else. Moving it to the channel leaves one place to look and removes the error from message calls. The module-level context factory carried the same four-way check for the same reason, and once its shortcuts go, the only content it has left is a width rule that depends on the destination, which the channel already knows. Dropping the five formatting scalars from message calls is the same cut applied to formatting: they exist on the channel, on the message call, and on the context factory, and restating one block of settings in three places is what allowed one of them to be silently ignored for the argument's whole life. A caller who needs per-call formatting passes a context, which is the path that has actual users.
- **Evidence:** the mutual-exclusion check at `yuio/io.py:2651`, and the same four-way check repeated on the module-level context factory at `yuio/io.py:714-731`; the channel type already accepts destination arguments in its constructor (`yuio/io.py:2256-2270`); the documented print-to-file recipe confirms destination override must keep working.
- **Rejected alternatives:**
  - Keep per-call destination as an override on top of the channel default — rejected because it preserves both the ambiguity and the runtime error.
  - Keep only the formatting-context argument as the destination carrier — rejected because that argument's job is formatting, and overloading it is what produced the ambiguity.
  - Keep the module-level context factory with an explicit terminal — rejected under D25.
  - Keep the five formatting scalars on message calls alongside the channel-level ones — rejected because no call site anywhere in the package, its tests, its examples, or its documentation passes any of them to a message method, while the explicit-context path has sixty-nine internal call sites. One of the five, the theme override, provably never worked, so no working caller can depend on it.
- **Linked technical notes:** —
- **Driven by findings:** F12
- **Dependent decisions:** D5, D8, D25
- **Referenced in spec:** Primary Flow, User Interactions

### D5: Lazy module attributes for the default and standard channels

- **Question:** how does a caller obtain a channel?
- **Decision:** the default channel and channels for the program's standard streams are exposed as module attributes, constructed on first access rather than at import. Every other channel is constructed with its destination as a single positional argument accepting either a stream or a full terminal, a terminal being the richer form of the same thing rather than a competing spelling, so no exclusivity check is needed. Standard-stream shorthand arguments are removed everywhere, including the constructor. A channel exposes the destination it was bound to; that destination does not change for the channel's lifetime. A channel may override formatting, including width and theme, while the destination supplies capabilities.
- **Rationale:** attributes are the spelling callers reach for, and they are available: a module can define its own attribute hook, so an attribute can be constructed on first access and lazy initialisation is preserved. Constructing a standard-stream channel by hand is clunky enough that callers would wrap it anyway, and once the standard streams are attributes, the shorthand arguments that existed to name them have no remaining purpose, so removing them takes one more spelling out of the destination vocabulary.
- **Evidence:** user input ("Keep accessor for default channel", after raising the lazy-initialisation objection); lazy construction of the output manager under a lock (`yuio/io.py:562-569`) and one-time terminal probing (`yuio/term.py:576-580`); no module-level attribute hook exists anywhere in the package; the accessor convention is already established (`get_term`, `get_theme` in `yuio/io.py`, `get_tty` in `yuio/term.py`); the documented recipe already constructs channels with a destination and a width override (`examples/cookbook/print_to_file.py:20-31`).
- **Rejected alternatives:**
  - Accessor functions rather than attributes — rejected because the attribute reads better at every call site and the module attribute hook makes it equally lazy. This reverses an earlier decision made on the incorrect premise that lazy initialisation ruled attributes out.
  - Keeping the standard-stream shorthand arguments alongside the attributes — rejected because they would then be a second way to name a destination the attributes already name, which is the ambiguity this feature exists to remove.
  - Two mutually exclusive keyword arguments, one for a stream and one for a terminal — rejected because it recreates at construction the exact exclusivity check this feature removes from message calls. A terminal widens a stream rather than competing with it, so one argument accepting both needs no check.
  - No accessor for the resolved destination — rejected because callers already need it and currently obtain it by building a formatting context and reading the terminal back off it, which is a round trip through an unrelated type.
  - A terminal message channel — rejected because no caller writing ordinary messages to the terminal was found; internal uses are prompt plumbing (`yuio/io.py:1657-1661`). Its removal also resolves the name collision that made the vocabulary ambiguous.
- **Linked technical notes:** —
- **Driven by findings:** F2, F8, F10
- **Dependent decisions:** D11, D17
- **Referenced in spec:** Primary Flow, User Interactions

### D6: The built-in channels share a destination, caller-built ones do not

- **Question:** when do two channels count as writing to the same place for formatting purposes?
- **Decision:** the built-in channels, and only those, are compared against each other once when the output machinery is first built, whether by an explicit setup call or lazily on first use; those whose streams refer to the same open place share one destination. A channel the caller constructs always has its own, even when it points where a built-in points.

  **Amendment, established during implementation.** "A channel the caller constructs" is too broad, and the implementation narrows it to *a channel built with its own terminal*. `MessageChannel(to_stdout=True)` names a built-in rather than supplying a stream — the spec's surface-change table maps that form onto `yuio.io.stdout` — so it shares the built-in's state, and the bundled cookbook example ships exactly that form. The rule as implemented: a channel that supplies a terminal gets its own destination, whatever it points at; a channel that names a built-in gets the built-in's.
- **Rationale:** the case this feature exists to fix is ordinary output and errors landing on one screen, and both of those are built-ins. Restricting sharing to a fixed, small set the library owns removes an entire classification ladder, a keyed cache, and the platform question that came with comparing arbitrary destinations by file identity. A caller who builds two channels for one place is doing something the library already declines to make coherent, and the cost of not sharing there is a blank line, not corruption.
- **Evidence:** user input, arrived at after the author objected that a keyed cache whose behaviour depends on classification is a source of surprise. Verified by execution across three redirection shapes: both standard streams on a terminal share; both redirected to one file share; one redirected alone does not; a stream with no file descriptor is distinct. Also verified that the earlier proposal to key on the terminal type cannot work, because two terminals built over one stream compare unequal, a fresh closed input stream being substituted each time (`yuio/term.py:562-563`).
- **Rejected alternatives:**
  - A registry keyed by a three-stage identity rule, terminal first and then file identity — rejected because the classification is a place bugs live, it needs a keyed cache with weak references to avoid leaking, and it makes the behaviour of two channels depend on a hidden lookup. It also carried the load-bearing concurrency risk this design removes outright.
  - Key destinations on the terminal type — rejected because it dedups nothing, as tested above.
  - No sharing at all, so that every channel owns its state — rejected because ordinary output and errors on one screen would then separate headings independently, which is the defect this feature exists to remove, inverted.
- **Linked technical notes:** T1
- **Driven by findings:** F9, F10, F11
- **Dependent decisions:** D8, D17, D27
- **Referenced in spec:** Terms, Edge Cases and Failure Modes

### D7: Colour resolved once, before argument parsing

- **Question:** colour must be known before arguments are parsed so early output can be coloured, but it is also a declared flag. Which determines the value, and what are the scan's boundaries?
- **Decision:** the pre-parse read of the environment and command line is the single source of truth, resolved once and unchanged for the run. The scan stops at the end-of-options separator, recognises the joined value form and the bare flags but not a separated value, and treats an unrecognised value as absent. The declared flag exists for help text, completion, and validation, and does not re-apply the setting.
- **Rationale:** one resolved value means output cannot change appearance partway through a run, and early output including errors and completion results is coloured correctly. Naming the scan's boundaries closes a gap where a pass-through argument that merely looks like the flag would set colour for the whole run, and where a separated or invalid value would be silently ignored before the parser could report it.
- **Evidence:** user input; the pre-parse read already exists and scans the command line directly, with a comment stating it cannot rely on argument parsing because it runs earlier (`yuio/term.py:844-860`); the package's documented rule that a boolean flag takes a value inline but not as a separate argument, which uses this flag as its worked example of the ambiguity (`yuio/app.py:312-333`).
- **Rejected alternatives:**
  - Re-apply after parsing so subcommand-scoped and post-separator flags win — rejected because colour could change midway through a run, and it keeps two resolution paths for one value.
  - Recognise a separated value as well as a joined one — rejected because the package documents the opposite rule for boolean flags, that a value may be given inline but not as a separate argument, and uses this very flag as its worked example of the hazard: a scan that consumes the next token turns a following subcommand name into a colour value.
  - Drop the pre-parse read and resolve only after parsing — rejected because early errors, help, and completion output would be uncoloured.
- **Linked technical notes:** —
- **Driven by findings:** F6, F18
- **Dependent decisions:** D23
- **Referenced in spec:** Primary Flow, Edge Cases and Failure Modes, Coordinations

### D8: Layout state belongs to the destination

- **Question:** what owns the state deciding whether a heading gets a blank line above it?
- **Decision:** the destination. A heading separates from prior output only when something was already written to that same destination.
- **Rationale:** this state is currently a single flag on the output manager while writes are per-stream, so writing to one destination changes the appearance of a heading on another. Since a reader only ever sees one destination, the state governing spacing has to be scoped the same way.
- **Evidence:** the separation logic reads and writes one manager-wide flag while the emit path takes a stream argument (`yuio/io.py:4708-4716`, `4777`); the suspension machinery in the same class already tracks pending output per stream (`yuio/io.py:4759-4795`), so the codebase already treats stream-scoped state as correct in the neighbouring path.
- **Rejected alternatives:**
  - Scope the state to the channel — rejected because two channels aimed at one terminal write to one screen, which would drop separators that are needed.
  - Leave it on the manager and document the limitation — rejected because the defect is observable whenever any destination is redirected, which is supported and documented use.
- **Linked technical notes:** T1, T2
- **Driven by findings:** F20
- **Dependent decisions:** D17
- **Referenced in spec:** Primary Flow

### D9: Prompts follow their channel, not the terminal

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). A question is asked only where a run is one somebody is watching, which requires `sys.stderr` to be a terminal, so the default channel's destination *is* the terminal whenever a question is asked at all. Prompts still follow that destination, but there is no longer a choice to justify and no `term` escape hatch to justify it with. The accepted consequence recorded below — a prompt written into a log file while the program waits for an answer typed blind — is unreachable by inference; `--interactive` can still reach it, and says so.

- **Question:** where does a question get asked, and what happens when its input stream is not a terminal?
- **Decision:** a question uses the default channel's destination unless a terminal is named on the call, so the prompt appears where ordinary messages appear and the answer comes from that destination's input stream. When the input stream is not a terminal, the question is not asked: the unattended default applies or the call fails, and the input stream is left unread.
- **Rationale:** questions were built for interactive flows such as setup wizards, and for those a redirected input stream signals that nobody is there to answer. Feeding prompts from a pipe breaks easily, so it should be opted into rather than being the path of least resistance. Routing prompts to the ordinary destination also removes the split where a question is visible on screen while its record goes elsewhere.
- **Accepted consequence:** when the destination is redirected and the input stream is still a terminal, the prompt is written where the user cannot see it and the program waits. Two reviewers raised this independently and a third proposed routing the prompt to a reachable terminal instead. That was rejected in favour of one rule with an explicit escape hatch, on the author's decision that a caller who needs the prompt seen names a terminal on the question. The consequence is stated in the spec's Outcome rather than only in an edge-case row.
- **Evidence:** user input, including the author's account of the original purpose ("ask was meant for interactive apps like setup wizards, not for processing data"), their concern that piping input to emulate interactive responses "breaks way too often", and their resolution of the visibility trade-off ("keep prompt on the channel's destination, user can always customize term"); the current split where the prompt renders on the terminal but its record prints to the ordinary destination (`yuio/io.py:1605-1606`).
- **Rejected alternatives:**
  - Read the input stream unless it is at end-of-input, regardless of whether it is a terminal — rejected because it makes the fragile pipe-fed pattern the default. Retained as the opt-in behavior under D10.
  - Route the prompt to a reachable terminal when the destination is redirected — rejected because it reintroduces a fallback chain and separates prompt from record, and because the escape hatch already exists.
  - Treat a non-terminal destination as non-interactive — rejected because it keys interactivity off the destination as well as the input stream, restoring the double meaning this feature removes, and because it would make silencing a log abort a program that has no default.
- **Linked technical notes:** —
- **Driven by findings:** F1, F4, F13, F22
- **Dependent decisions:** D10, D11, D12, D13, D19
- **Referenced in spec:** Outcome, Primary Flow, Edge Cases and Failure Modes, User Interactions

### D10: One boolean governs redirected input

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). `allow_redirected_input` does not ship. A run whose input comes from a file or a pipe is not one somebody is watching, and there is no per-call opt-in that makes it one: the question is not asked and the stream is not read. A test harness passes `--no-interactive` and supplies `default`.

- **Question:** how does a caller express that a question may read an input stream that is not a terminal, and what is that argument called?
- **Decision:** a single boolean on the question, defaulting to false, named `allow_redirected_input`.
- **Rationale:** the three policies a caller might want are a wizard step, a value read from anywhere, and a value that must reach a person. The third is a destination choice, expressed by naming a terminal. That leaves one binary question, which a boolean covers with no invalid combinations. The name states what the caller is permitting rather than which file-descriptor property is tested, and it avoids a negation inside a true value, which forces a double-negative reading at every call site. "Redirected" is the word the library already uses for this exact condition, so a reader of the existing documentation already has it.
- **Evidence:** user input, including the observation that accepting a terminal answers where but still leaves open whether a non-terminal input stream may be read. For the name: the existing docstrings describe this condition as the stream being redirected, in `yuio/io.py:1430-1438` ("it will read from an actual TTY even if ``stdin`` is redirected") and `yuio/term.py:497-503` ("things that must not be redirected"); the `allow_` prefix is established across ten existing parameters including `allow_abbrev`, `allow_headings`, and `allow_env_overrides`.
- **Rejected alternatives:**
  - Infer consent from the caller passing a terminal whose input stream is knowingly not a terminal — rejected because consent becomes implicit, and a caller passing one for unrelated reasons would get it by accident.
  - A tri-state argument naming all three policies — rejected under the simpler-version test; see the spec's Deferred section.
  - Naming it for the file-descriptor property being tested — rejected because it describes the mechanism rather than the permission, and its negation inside a true value reads as a double negative.
  - Naming it for a pipe specifically — rejected as narrower than the behavior, which also covers a file redirect.
  - Inverting the default so the caller opts out of requiring a terminal — rejected because it names the mechanism again and leaves a signature defaulting to true.
- **Linked technical notes:** —
- **Driven by findings:** F37
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow, User Interactions

### D11: The terminal argument on a question is named `term`

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). There is no terminal argument on a question. A question cannot be pointed at a destination at all, so the naming question this decision answers no longer arises. The one documented use it was reached for, `term=yuio.term.get_tty()`, is now the `--interactive` flag.

- **Question:** a question currently has no way to say where it is asked; it always reaches the terminal. What should the new argument be called?
- **Decision:** `term`, taking the existing public terminal type, obtained from the existing terminal accessor. This introduces an argument rather than renaming one: today a question cannot be pointed anywhere at all.
- **Rationale:** a question needs an output stream and an input stream together, which is what the existing terminal type carries, whereas a channel carries only a destination. The name also stops being overloaded in this release, because message calls lose their own terminal argument under D4. Because the terminal accessor already exists and already returns that type, no new public name is introduced and the earlier collision, where one name read as a channel on one line and a terminal on the next, disappears.
- **Evidence:** user input, including the observation that the terminal is already reachable through the existing accessor; the existing public type pairs the two streams with capability information (`yuio/term.py:272-300`); the accessor already returns it (`yuio/term.py:487-512`). The argument is new: the current question entry points accept no destination of any kind (`yuio/io.py:1483-1506`, `1519-1528`) and hardcode the terminal at `yuio/io.py:1529`, so nothing is being renamed and no caller is broken by adding it.
- **Rejected alternatives:**
  - Move questions onto channels so destination lives in one place for both messages and questions — rejected because channels would need an input stream only questions ever read, and because the author retained the explicit terminal argument as the visibility escape hatch under D9.
  - Introduce a distinct public name for the grouping concept and use it here — rejected under D17; the concept is not something a caller holds.
- **Linked technical notes:** —
- **Driven by findings:** F2, F36
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions

### D12: Secret prompts target the terminal by default

**Targeting half superseded** by [interactive-run-detection](../../interactive-run-detection.md). A secret question is asked wherever every other question is asked; nothing routes it to the terminal separately, and the first amendment's override disappears with the argument it names. The second amendment, on the half-open case, describes a state that is now unreachable: no caller can hand a question a terminal, and the predicate reads `sys.stdin` and `sys.stderr` directly, where a stderr that cannot be written is simply "the output stream is not a terminal" and skips the question like any other unattended run. The third amendment still holds — `_do_read` decides the prompt and the read independently, on Windows, and a secret answer is still typed at the console whatever the destination — but it is now reachable only through `--interactive`'s standard-stream fallback. The warned-echo fallback when echo suppression cannot be arranged, and `D21`'s rule that a secret value never appears in the record, are unaffected.

- **Question:** should asking for a secret still reach the terminal, and what happens when the terminal is only partly usable?
- **Decision:** yes. A question whose parser marks the value as secret uses the terminal by default. When the terminal cannot be reached for both reading and writing, including the half-open case where it is writable but not readable or the reverse, the prompt warns that the answer may be visible and then reads from the ordinary destination.

  **Amendment, established during implementation.** `term` is not the only override. `allow_redirected_input=True` overrides the default targeting too: a secret question given it is asked on the ordinary destination and spends one line of the stream like every other question. Both are per-call arguments written on the secret question itself, so both are the caller saying where the answer comes from. Refusing to read the stream does not keep the password out of it either — it leaves the password line in the file for the *next* question, which may report it verbatim in a parsing error, which is the run `W-22` reproduced. The argument is unreleased, so nothing outside this branch changes behaviour. The consequence for `D15` is that such a question inherits the detected-CI bypass every opted-in question has; that is the argument overriding where the answer comes from, not a secret-specific exemption, and `D15` still governs a secret question that names neither override.

  **Amendment, established during implementation.** The half-open case resolves to the input side rather than to the warned fallback. A question needs somebody at the keyboard, so a terminal that cannot be read does not satisfy the requirement at all: the question is not asked, the unattended default applies, and the skip is reported on the terminal's output side. A terminal that cannot be written to does satisfy it: echo is arranged on the input side, so the answer is still hidden from whoever types it, and the prompt lands wherever `yuio.term.get_tty` fell back to — the visibility `D9` already accepts for an ordinary prompt on a redirected destination. Routing that direction to the warned fallback would be worse, since the warning would land on the invisible side while the terminal driver echoed the password to the screen. The warned fallback is therefore reached when *echo suppression cannot be arranged on the input side* — no file descriptor, or `termios` refusing — rather than when either half of the terminal is missing.

  **Amendment, established during implementation.** Windows realizes the first amendment's targeting half only where the destination is a terminal, and its line-spending half nowhere. `_do_read` decides the two independently: the prompt is guarded by `term.ostream_is_tty` alone, so it goes to the console through `msvcrt.putwch` whenever the destination is not a terminal, while the path that reads the stream is guarded by `term.ostream_is_tty and echo`, so a password — `echo` false — is always typed into the `msvcrt.getwch` loop at the console. So a secret question given `allow_redirected_input=True` spends no line of the stream whatever the destination, and is asked on the console rather than on the destination whenever the destination is redirected; a file written for a whole run falls out of step at it either way. Neither guard is secret-specific, and the shipped documentation states the general rule rather than this instance of it: the prompt goes to the console whenever the destination is not a terminal, and the answer is typed at the console in that same case *and* whenever the value is secret — a secret answer never reaches the stream, whatever the destination. This predates the feature and is recorded rather than fixed; fixing it means giving the Windows read a stream path, which needs a Windows machine to test on.
- **Rationale:** this is the case the terminal mechanism was borrowed for. Reaching the terminal keeps the prompt visible when output is captured and keeps a secret from being read out of a pipe by accident. The warned fallback mirrors the standard library's password helper, which degrades rather than failing outright. Naming the half-open case closes a gap where the original binary framing, reachable or not reachable at all, left a real and reachable state undefined.
- **Evidence:** user input recalling the original motivation ("Sudo and python's getpass use /dev/tty so that password prompt can always be visible") and confirming the fallback ("keep warn-then-proceed, this mirrors python's getpass"); the secret distinction already exists and selects a different read path (`yuio/io.py:1624-1627`); the warned fallback already exists (`yuio/io.py:1649-1655`); the half-open state is reachable because the input and output sides are selected independently (`yuio/term.py:569-570`, `684-689`).
- **Rejected alternatives:**
  - Treat secrets like any other question — rejected because a password could be read from a pipe silently and the prompt would be hidden when output is captured.
  - Fail rather than warn when the terminal is unreachable, with an opt-in to degrade — rejected on the author's decision to follow the standard library precedent, against a reviewer recommendation that a warning is an inadequate signifier for an irreversible disclosure because it can land on the same invisible destination.
- **Linked technical notes:** —
- **Driven by findings:** F5, F7, F34
- **Dependent decisions:** D21
- **Referenced in spec:** Alternate Flows and States, Edge Cases and Failure Modes

### D13: End-of-input does not fall back to the terminal

- **Question:** a terminal is attached but the input stream is exhausted. Should the question be re-routed to the terminal?
- **Decision:** no. The unattended default applies, or the call fails when none exists. This holds whether the stream was exhausted before the first read or during a retry.
- **Rationale:** directing input from an empty source conventionally means "do not ask me anything", and honoring that is more predictable than re-routing. Re-routing would also reintroduce a special case the feature removes.
- **Evidence:** user input.
- **Rejected alternatives:**
  - Fall back to the terminal for non-secret questions — rejected because it makes a prompt's destination depend on how much data the input stream happened to contain.
  - Always fail, ignoring any supplied default — rejected because it removes the caller's ability to specify what an unattended run should do, which is the documented purpose of the argument.
- **Linked technical notes:** —
- **Driven by findings:** F1, F27
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States, Edge Cases and Failure Modes

### D14: Prompt style ladder

- **Question:** what selects between a rich selection prompt, a plain line prompt, and the default?
- **Decision:** a rich selection prompt when both the destination and the input stream are terminals and colour is available; otherwise a plain line prompt; otherwise the default. Colour availability stands in for support of the control sequences a rich prompt needs, not for colour as a preference.
- **Rationale:** rich prompts need raw keystrokes from the input stream and need to draw on the destination, which forces both terminal requirements. The colour condition is preserved current behavior rather than a new choice, and it is a proxy: the capability rule treats support at or above the basic colour level as evidence that control sequences work at all.
- **Evidence:** `yuio/term.py:369-376` defines the rich-prompt capability as colour support at or above the basic level combined with both streams being terminals.
- **Rejected alternatives:**
  - Gate rich prompts on terminals alone, ignoring colour — rejected because a destination that reports no colour support may not process control sequences either, and the current rule has shipped.
- **Linked technical notes:** —
- **Driven by findings:** F23
- **Dependent decisions:** D20
- **Referenced in spec:** Primary Flow

### D15: Detected CI suppresses rich prompts and progress rendering

- **Question:** should a detected continuous-integration environment change interactive behavior?
- **Decision:** yes, preserved from current behavior. Detected CI forces destinations to report as non-terminal even when they are terminals, so questions use their unattended defaults and rich rendering is suppressed. Secret prompts are not exempt: a secret prompt does not ignore detected CI even when a terminal is physically reachable.
- **Rationale:** preserving shipped behavior. The detection itself is presence-based rather than value-aware, which is a known limitation deferred to separate work because it predates this feature and is independent of the channel model.
- **Evidence:** `yuio/term.py:554`, `569-570` for the forcing; `yuio/term.py:456-467` for presence-based detection.
- **Rejected alternatives:**
  - Let a secret prompt ignore detected CI when a terminal is physically reachable — rejected on the author's decision. Detected CI is read as a statement about whether anyone is watching, not merely about whether the streams are real, so a physically present terminal does not override it. Keeping one reading also avoids a second meaning of detected CI applying only to one kind of question.
- **Linked technical notes:** —
- **Driven by findings:** F5, F17, F39
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States, Edge Cases and Failure Modes

### D16: Child processes receive the terminal on all three streams

- **Question:** when a child process is launched for editing or shelling out, which of its streams are attached to the terminal?
- **Decision:** all three. Its input, its output, and its error output all point at the terminal. When the terminal's streams are unusable, the launch fails with an error naming the condition.
- **Rationale:** the child's input and output are already pinned so that a full-screen editor works when the parent's streams are redirected. Leaving its error output inherited means an editor's own failure messages land in the parent's redirected destination rather than where the user is looking, which defeats the reason the other two were pinned. This is a judgment call rather than a response to a reported defect, and it is recorded as such.
- **Evidence:** the child is currently launched with only its input and output bound to the terminal, with no error stream argument (`yuio/io.py:2019-2024`, `2201-2206`). No incident, report, or failing case supports the change; the absence of an explanation for the current behavior is not evidence that it is wrong, so the reasoning above stands as rationale rather than evidence.
- **Rejected alternatives:**
  - Leave the error stream inherited — rejected because it makes an editor's errors invisible in exactly the case the pinning was added for.
  - Capture the child's error output and re-emit it — rejected because a full-screen child writes control sequences to its error stream, and buffering them breaks the display.
- **Linked technical notes:** —
- **Driven by findings:** F7, F14, F21
- **Dependent decisions:** —
- **Referenced in spec:** Coordinations, Edge Cases and Failure Modes, User Interactions

### D17: Destination grouping stays internal and covers the built-ins only

- **Question:** should the grouping concept that governs layout state and suspension become a public name?
- **Decision:** no. The public vocabulary is channel and terminal. The grouping is described in the spec as destinations being the same place, it applies to the built-in channels only, and a caller never names, constructs, compares, or holds it.
- **Rationale:** a reviewer identified a third word used throughout the draft for a concept with no type, no constructor, and no argument, and argued that unnameable concepts are harder to reason about than numerous ones. The concept genuinely cannot be the existing terminal type, which is a frozen value object rebuilt on each call and therefore cannot hold shared mutable state. But no caller ever touches that state; it is bookkeeping. Keeping the grouping internal and stating the rule in terms of destinations says everything the behavior needs with two nouns instead of three.
- **Evidence:** user input ("did we introduce device as API noun? why isn't term enough?"); the terminal type is frozen and rebuilt per call (`yuio/term.py:272` and `get_term_from_stream` returning a new instance at `yuio/term.py:565-573`), so two calls for one stream yield non-identical objects.
- **Rejected alternatives:**
  - Introduce a public type for the grouping — rejected because nothing in the caller's workflow needs to hold it.
  - Extend the existing terminal type to carry the shared mutable state — rejected because it would stop being a value object, changing the semantics of a type used throughout the library and in user code.
- **Linked technical notes:** T1, T2
- **Driven by findings:** F2
- **Dependent decisions:** D11
- **Referenced in spec:** Terms

### D18: A channel may divert emission without changing its destination

- **Question:** what governs a channel that renders into a progress pane rather than writing to a stream?
- **Decision:** such a channel resolves its destination normally for capabilities and formatting, and diverts only where its output is finally emitted. It is not a separate kind of channel and needs no exception in the grouping rule.
- **Rationale:** a review finding claimed these channels had no destination and therefore undefined colour, width, layout state, and suspension. Inspection showed otherwise: the pane channel resolves its formatting context through the ordinary path, adjusting only width for tree indentation, and writes to the destination whenever its widget is not on screen. When the widget is on screen, the widget itself is drawing on that same destination, so suspension and layout state are already correct.
- **Evidence:** the pane channel delegates its formatting context to the ordinary path (`yuio/io.py:3866-3881`) and falls through to the normal emit path when its widget is not displayed (`yuio/io.py:3901-3920`); the subprocess handler simply calls a caller-supplied channel's message method (`yuio/exec.py:115-129`), so it is stream-backed like any other.
- **Rejected alternatives:**
  - Declare that stream-less channels do not resolve to a destination — rejected because inspection showed they do.
  - Have such a channel inherit its owner's destination — rejected as unnecessary; it already resolves the same destination by the ordinary path.
- **Linked technical notes:** —
- **Driven by findings:** F3
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow

### D19: A skipped question is always reported

- **Question:** does the user learn that a question was not asked and a value chosen for them?
- **Decision:** yes. Every skipped question produces one line at default verbosity, naming the question, the value used, and the reason it was not asked. It goes to the destination the question would have used. This applies on the no-terminal path as well.
- **Rationale:** the draft said only that a skipped question "reports which fallback it used", leaving destination, timing, content, and prominence unspecified, any of which could make the report useless. Since this feature widens the set of situations in which questions are skipped, and since the operator triaging an unattended run has no other view, the report is a hard requirement rather than a nicety.
- **Evidence:** review finding F32 (user-experience-designer); the current non-interactive path returns a default with no report at all (`yuio/io.py:1531-1537`).
- **Rejected alternatives:**
  - Report only the value used — rejected because a reader cannot act on a value without the question and the reason.
  - Emit a summary at the end of the run — rejected because it separates the report from the point where the decision was made.
- **Linked technical notes:** —
- **Driven by findings:** F32
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow, User Interactions

### D20: The plain prompt lists its choices

- **Question:** what does a user lose when a rich selection prompt degrades to a plain line prompt?
- **Decision:** nothing they need to answer. The plain prompt lists the valid choices in its text.
- **Rationale:** disabling colour is a presentation preference, but under D14 it also changes the interaction model, turning selection from a displayed list into typing a value from memory. The population that disables colour includes screen-reader and low-vision users, who are least able to absorb that change. Listing the choices preserves recognition when the widget is unavailable, and it is a one-sentence commitment rather than new surface.
- **Evidence:** review finding F38 (user-experience-designer); the plain path already composes a prompt that can carry a description of accepted input (`yuio/io.py:1609-1622`).
- **Rejected alternatives:**
  - Document the degradation without changing it — rejected because documenting a degradation does not mitigate it.
- **Linked technical notes:** —
- **Driven by findings:** F38
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow

### D21: A secret value never appears in the record

- **Question:** the record written after a question names the question and the chosen answer. What about a secret?
- **Decision:** the record states that a value was supplied and never contains it.
- **Rationale:** read literally, the general rule would write a password into the ordinary destination after a successful secret prompt, which is the leak the whole path exists to prevent. The draft exempted only the echo, not the record.
- **Evidence:** review finding F35 (user-experience-designer); the general record rule and the echo exemption are separate statements in the draft.
- **Rejected alternatives:**
  - Omit the record entirely for secrets — rejected because the record's other purpose, showing that a step happened, is still useful.
- **Linked technical notes:** —
- **Driven by findings:** F35
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow

### D22: The resume notice targets the terminal

- **Question:** where does the "input is needed, here is how to resume" notice go when the program is backgrounded?
- **Decision:** to the terminal whenever one is reachable, regardless of which destination the question itself uses.
- **Rationale:** the one message whose entire purpose is to be seen would otherwise be the most likely to land somewhere nobody is looking, since the same redirection that hides the prompt hides the notice. A reachable terminal is already a precondition of the flow firing, because the foreground check needs a terminal file descriptor to mean anything.
- **Evidence:** the foreground check operates on a terminal file descriptor and returns false for anything else (`yuio/term.py:947-951`); the notice and self-suspension are existing behavior (`yuio/io.py:1560-1566`).
- **Rejected alternatives:**
  - Send the notice to the question's destination for consistency with the prompt — rejected because the notice is the recovery instruction for a stalled program, and a recovery instruction the user cannot see has no purpose.
- **Linked technical notes:** —
- **Driven by findings:** F19
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States

### D23: Setup does not set colour

- **Question:** can global setup configure colour?
- **Decision:** no. Colour is resolved once from the environment and the command line before argument parsing, and setup takes no colour argument.
- **Rationale:** the draft showed setup accepting colour while D7 stated that the pre-parse read is the single source of truth and the value never changes during a run. Both cannot hold. If setup won, colour would change partway through a run, the outcome D7 exists to prevent; if the pre-parse value won, a caller setting colour in setup would silently get nothing, which is worse than the argument not existing.
- **Evidence:** review finding F6; the current setup entry point takes no colour argument (`yuio/io.py:579-586`), so this removes a proposed addition rather than an existing capability.
- **Rejected alternatives:**
  - Let setup override the resolved value — rejected because it reintroduces mid-run colour changes.
  - Keep the argument and have the pre-parse value win — rejected because a silently ignored argument is worse than no argument.
- **Linked technical notes:** —
- **Driven by findings:** F6
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions

  **Correction, established during implementation.** This decision previously said colour is resolved "before setup can run", mis-transcribing D7's "before argument parsing". Setup is in fact what triggers resolution: on a cold process neither `yuio.term._COLOR_SUPPORT` nor `_EXPLICIT_COLOR_SUPPORT` exists until `yuio.io.setup()` runs, and in the app flow (`yuio/app.py:1278`) setup precedes parsing. Nothing the decision rests on changes — the value comes from the environment and the command line, setup takes no colour argument, and the value does not change once resolved — but the ordering claim was against the wrong thing.

### D24: A default declares the value is safe unattended

- **Question:** how does a caller express that a question must not be answered on the user's behalf?
- **Decision:** by supplying no default, which makes an unattended run fail rather than proceed. Supplying a default declares that the value is safe to apply unattended.
- **Rationale:** without this contract, a confirmation of a destructive action written with a convenience default becomes an unattended auto-confirm, protected only by a status line. Stating the contract makes the failure path the safe default and costs no new surface, since both behaviors already exist.
- **Evidence:** review finding F33 (user-experience-designer); the existing arguments already produce exactly these two outcomes (`yuio/io.py:1531-1537`).
- **Rejected alternatives:**
  - Add a separate marker for questions that must not be auto-answered — rejected under the simpler-version test, since the absence of a default already expresses it.
- **Linked technical notes:** —
- **Driven by findings:** F33
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions

### D25: The module-level formatting-context factory is removed

- **Question:** does a module-level way to build a formatting context still earn a public name once its stream shortcuts are gone?
- **Decision:** no. It is removed. A context comes from a channel, and the default channel's accessor covers what the module-level form used to do with no arguments. A caller wanting a context for an arbitrary terminal constructs a channel for it.
- **Rationale:** stripped of its shortcuts, the function supplied three defaults, two of which are reachable directly. The third looked like a terminal-width lookup but is really a conditional: use the terminal's width only when this destination is a terminal or colour is being forced onto it, otherwise leave it unset so the theme's fallback width applies. That conditional is the only non-obvious content, and it needs to know the destination, which is what a channel knows and a bare terminal-size query does not. Keeping both forms would mean maintaining the rule twice.
- **Evidence:** user input, which identified the cached width as the only thing not otherwise available and asked whether a terminal-size query could replace it; the cached width resolves to a terminal-size query with the theme's fallback as its own fallback (`yuio/widget.py:1141-1145`, `1179`), so it is reconstructible; the conditional that guards it is at `yuio/io.py:727-728`; a context is already constructible standalone, and the bundled references document that path; the channel constructor already accepts a terminal, which is what the print-to-file recipe passes (`examples/cookbook/print_to_file.py:24-31`).
- **Rejected alternatives:**
  - Keep it with an explicit terminal argument — rejected because the width rule would then have to be duplicated for a path that has no destination context, and because it leaves two ways to obtain one thing.
  - Keep it as a no-argument alias for the default channel's method — rejected because the alias saves one accessor call and costs a public name that has to stay in step with the method forever.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions

### D26: String conversion resolves its formatting context through a registered factory

- **Question:** converting a lazily-formatted value to a plain string needs a formatting context, and today it obtains one by reaching from the formatting layer up into the output layer. Removing the module-level factory under D25 deletes the function it calls. What replaces it?
- **Decision:** the formatting layer owns a slot holding an optional factory. The output layer registers a factory into it when the output layer is imported. String conversion calls that factory when one is registered, and otherwise builds a self-contained context with no capabilities. The slot holds a factory rather than a context, so every conversion gets a fresh one.
- **Rationale:** this inverts a dependency that currently runs the wrong way and fixes a defect at the same time. Today string conversion imports the output layer from inside a method body, which is the only thing keeping the package's imports acyclic, and that import constructs the process-wide output manager as a side effect of converting a value to a string. Doing so starts a background thread, registers an exit hook, and installs a signal handler, and installing a signal handler fails outside the main thread, so converting a lazily-formatted value on a worker thread raises. Registering at import time rather than on first use makes the behavior deterministic: a program that never imports the output layer renders with no capabilities, no thread, and no handler. Holding a factory rather than a context also respects the documented rule that a formatting context is per-operation and not thread-safe, since nothing is cached or shared.
- **Evidence:** the upward call at `yuio/string.py:3056-3058`; the import it needs cannot be top-level because the output layer imports the formatting layer at `yuio/io.py:439`; manager construction starts a thread, registers an exit hook, and installs a handler at `yuio/io.py:4636-4659`. Verified by execution: converting a lazily-formatted value on a worker thread raises `ValueError: signal only works in main thread of the main interpreter`; on the main thread it adds a `yuio_io_task_refresh` thread and replaces the default `SIGCONT` handler. Every lazily-formatted wrapper type inherits the base whose conversion method does this. The behavior being preserved is documented in the bundled agent references as deliberately not using a capability-free context.
- **Rejected alternatives:**
  - Always build a capability-free context — rejected because it silently changes wrapped and marked-up values from the terminal's width to a fixed fallback and drops themed decorations, and the bundled references document the current behavior explicitly, so it is a promise rather than an accident. Available as a deliberate behavior change if wanted, but not as a side effect of this feature.
  - Keep the upward import and point it at the channel-level factory instead — rejected because it leaves the dependency running the wrong way, leaves the manager being constructed from a string conversion, and leaves the worker-thread failure in place.
  - Store a context in the slot rather than a factory — rejected because a formatting context is documented as per-operation and not thread-safe, so sharing one across every conversion in the process is the defect this shape exists to avoid.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Coordinations, User Interactions

### D27: Channels bind to the streams captured at setup

- **Question:** a channel that follows one of the program's standard streams could resolve that stream on every message, or capture it once. Which?
- **Decision:** capture once. When the output machinery is first built, it inspects the program's streams, binds the built-in channels to them, and then wraps them. That moment is an explicit setup call when one is made, and first use otherwise, since setup is optional. Rebinding a process stream afterwards does not move a channel that was already bound.
- **Rationale:** this is what the library already does, made explicit rather than newly imposed. Setup captures the original streams before wrapping so that the library's own writes bypass its wrapper, and every accessor that reports an original stream reads that capture. Binding channels at the same moment removes the only reason to look a destination up on the message path, which in turn removes the grouping cache, its invalidation, and the question of whether an identity syscall belongs inside the output lock.
- **Evidence:** user input. Verified against the existing accessors, which return the captured original and fall back to the current stream only when nothing was captured (`yuio/io.py:826-841`), and against the test harness, which sets those captures before constructing the output manager and clears them immediately after (`test/conftest.py:240-244`).
- **Rejected alternatives:**
  - Resolve on every message, so that rebinding a process stream is followed — rejected after it was found to be a behaviour change rather than a preservation: resolution today happens once when the manager is built, not per call. It also required a cache keyed on stream identity, invalidation when the streams change, and a lookup on the message path.
  - Capture at first attribute access rather than at setup — rejected because the destination would then depend on program-wide access order.
- **Linked technical notes:** T1
- **Driven by findings:** F9
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow

### D28: A skipped secret question does not name its default

- **Question:** a skipped question reports the value it used, and a secret value never appears in a record. What does the report say when a secret question is skipped?
- **Decision:** it states that a default was applied, names the question and the reason, and does not name the value.
- **Rationale:** the two commitments were settled separately and their intersection was never addressed, so read literally the report writes a secret default into the ordinary destination, which is the leak the secret path exists to prevent. This is the common case rather than a rare one, because a detected continuous-integration run skips secret prompts by construction, and that is the environment most likely to be capturing output into a log.
- **Evidence:** user input, after the question was surfaced during implementation planning. Grounded in D19 and D21 read together, and in D15, which makes a detected continuous-integration run skip secret prompts even where a terminal is reachable.
- **Rejected alternatives:**
  - Name the value like any other skipped question, on the grounds that a caller-supplied default is not the user's secret — rejected because a default can itself be a credential read from the environment, and a log is the wrong place to discover that.
  - Omit the report entirely for secret questions — rejected for the reason the record was kept for answered secrets: the signal that a step happened is still useful.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow

### D29: Progress follows the default channel

- **Question:** where does animated progress render once destinations are independent, and what does a suspender with no destination suspend?
- **Decision:** progress renders on the default channel's destination, so redirecting that stream stops it, as it does today. A suspender given no destination suspends that same destination.
- **Rationale:** when the program's streams are redirected it cannot assume it owns the terminal, since other processes may be running against it in parallel. Drawing progress onto a terminal that something else may be using is worse than not drawing it. A secret prompt remains the deliberate exception: it is rare, and reaching a terminal that might be shared is better than silently reading a credential from somewhere unintended. Tying the suspender to the same destination then falls out, because a redirected default channel means nothing is rendering to interrupt.
- **Evidence:** user input, including the reasoning about terminal ownership. This preserves current behaviour: task rendering is gated today on the manager's own terminal reporting as a terminal (`yuio/io.py:4801-4806`), and that terminal is the error stream unless overridden (`yuio/io.py:4547`), so redirecting the error stream already stops progress.
- **Rejected alternatives:**
  - Render progress on the terminal whenever one is reachable, so it survives redirection — rejected on the ownership argument above. It would also have forced a destination-less suspender to reach the terminal, to protect a subprocess that inherits raw descriptors.
  - Render on the terminal with an opt-out — rejected as a configuration knob no caller has asked for.
- **Linked technical notes:** T2
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Alternate Flows and States, Edge Cases and Failure Modes, Coordinations, User Interactions

  **Amendment, established during implementation.** This decision settles more than it appeared to. Because progress renders on the default channel's destination and nowhere else, that destination is the only one where a pause has anything to protect — so suspension covers it alone, and a suspender takes no destination argument at all. An implementation read `T2`'s wider wording as binding and built a per-place registry to satisfy it; that wording predates this decision. `T2` now records the narrower rule and the reason.

  The suspender's own messages go through the default channel for the same reason: with nothing to select, inheriting formatting from another channel selects nothing either.

### D30: Global setup no longer takes a terminal

- **Question:** global setup currently accepts a terminal, which becomes the destination for every ordinary message. Does that survive?
- **Decision:** no. The argument is removed. A caller who wants messages to go somewhere specific constructs a channel for that destination.
- **Rationale:** the argument is the single global terminal this feature exists to decompose, so keeping it would preserve in one parameter the concept every other part of the change removes. Constructing a channel is no more typing and affects only the caller who asked for it, rather than relocating every message in the program. The parameter's fate had been left unstated while three in-repo call sites depended on it, one of them the fixture that runs every documentation example, so the omission was load-bearing rather than cosmetic.
- **Evidence:** implementation planning review. The mechanism being removed is the assignment that makes the manager's own terminal the supplied one rather than the error stream (`yuio/io.py:4547`). Dependent call sites are `test/test_io.py:56`, `test/test_io.py:87`, and the root `conftest.py:26`, all in-repo and updated in the same change. This decision also closes a gap noted against D2, whose rejected alternatives already implied the removal without the surface-changes table recording it.
- **Rejected alternatives:**
  - Keep the parameter as a convenience — rejected because it is the concept being decomposed, not a convenience layered on top of it.
  - Keep it only for tests — rejected because a parameter that exists for the test suite is public surface with a private justification, and the harness can control what setup captures instead of what it is handed.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** User Interactions, Deferred (YAGNI)
