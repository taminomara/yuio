# Feature Technical Notes: IO Channels and Shared Destinations

Load-bearing mechanics for the behavioral specification in [../feature-specification.md](../feature-specification.md). Secondary reading: the spec states each behavior on its own, and these notes explain why the mechanic behind it was chosen.

Both notes describe grouping machinery that stays internal ([D17](decision-log.md#d17-destination-grouping-stays-internal-and-covers-the-built-ins-only)). Nothing here names a public type.

## T1: Grouping the built-in channels at setup

- **Context:** the spec commits to headings separating correctly when ordinary output and errors share a place, and to layout state being tracked separately when one of them is redirected elsewhere (Primary Flow; Edge Cases and Failure Modes). Both depend on how two of the built-in channels are judged to be writing to the same place.
- **Technical detail:** when the output machinery is first built — by an explicit setup call, or lazily on first use, since setup is optional — the built-in channels' streams are compared against each other pairwise using the operating system's own same-open-file test. Those that match share one state object. A stream with no file descriptor is its own place. The comparison runs once and never again, because the channels are bound at that moment and do not re-resolve.

  A pairwise test suits this where a keyed lookup would not. The set being compared is fixed and small, so nothing needs to be hashable, which is what made the earlier keyed design require file-identity tuples in the first place. The operating system's test is available on every supported platform, whereas assembling a hashable identity from its parts is not uniformly reliable.

  Verified across the redirection shapes that matter: both standard streams attached to a terminal compare as one place; both redirected into a single file compare as one place; one redirected while the other stays on the terminal compare as two; and streams with no file descriptor compare as distinct, which is what the project's own test fixtures supply.

  One platform question is accepted rather than closed. The comparison is applied to console handles as well as to files, and identity data for console handles is less reliable on Windows than for real files. The failure it would produce is that two channels on one console stop sharing layout state, costing a blank line rather than corrupting anything. It is verified by the Windows job in continuous integration rather than by a guard in the code, and that verification is only meaningful because a test asserts the console-sharing case specifically; the failure is a missing separator, not an error, so a suite without that test would pass on a broken platform. A short-circuit that treats two terminals as one place before comparing identity is the contained remedy if it fires.

  Channels the caller constructs never enter this comparison. Each owns its state, so two of them pointing at one place separate headings independently.
- **Supports decisions:** D6, D8, D17, D27
- **Driven by findings:** F9, F10, F11
- **Referenced in spec:** Primary Flow, Edge Cases and Failure Modes

## T2: Suspension and progress clearing are scoped to a destination

- **Context:** the spec commits to a prompt on a terminal not disturbing progress rendering on that same terminal, and to suspending output on one destination not suspending another (Edge Cases and Failure Modes; Coordinations). Whether that holds depends on what the suspension mechanism is scoped to.
- **Technical detail:** animated progress rendering draws by moving the cursor relative to its own last output, so anything else written to the same place in between corrupts the display. The existing mechanism prevents this by pausing all coordinated output while a rich prompt or widget is on screen, then replaying it afterwards.

  That pause is currently process-wide, which produces two wrong outcomes once destinations can differ: a prompt on the terminal needlessly stalls messages headed for a log file, and progress rendering is cleared on destinations that were never going to be overwritten.

  Scoping the pause to the destination makes both correct, because the corruption being prevented is a property of a shared screen. Two channels aimed at one terminal must share the pause; a channel aimed at a file must not participate. T1 supplies the grouping.

  The same scoping applies at the subprocess boundary. When a child process inherits the terminal, the suspension covers the destination the child inherits and not unrelated ones.

  The mechanism has a known gap this feature does not close: it covers only output going through yuio's own coordinated path. Writes made directly to a wrapped stream by unrelated code are outside it unless stream wrapping is enabled, which is not the default outside the application layer.
- **Supports decisions:** D8, D17
- **Driven by findings:** F2, F14, F20
- **Referenced in spec:** Edge Cases and Failure Modes, Coordinations

## T3: Lazy module attributes must stay visible to type checkers

- **Context:** the spec exposes the default channel and the standard-stream channels as module attributes built on first access (User Interactions). The mechanism that makes an attribute lazy also, by default, tells type checkers that *any* attribute name on that module is valid, which would silently disable typo detection for every caller.
- **Technical detail:** a module can define an attribute hook that runs when normal lookup fails. Type checkers treat the presence of that hook as a declaration that unknown attributes resolve to its return type, so an unresolved name stops being an error. Verified against the checker this project runs in strict mode: with a bare hook, a misspelled module attribute produces no diagnostic; with the attribute names additionally declared in a type-checking-only block alongside the hook, the misspelling is reported as an error and the declared names keep their real type.

  The consequence to avoid is not subtle. This package is a library, so the hook would be on a module its users import, and disabling unknown-attribute detection would affect their code, not only its own.

  The shape that satisfies both requirements is to declare the attribute names in a type-checking-only block and define the hook in the runtime branch, so checkers see explicit declarations and never the hook, while at runtime only the hook exists. The project already type-checks under three separate checkers, so whichever shape is chosen has to be confirmed against all three rather than one.
- **Supports decisions:** D5
- **Driven by findings:** —
- **Referenced in spec:** User Interactions
