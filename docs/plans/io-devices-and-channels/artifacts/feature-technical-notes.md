# Feature Technical Notes: IO Channels and Shared Destinations

Load-bearing mechanics for the behavioral specification in [../feature-specification.md](../feature-specification.md). Secondary reading: the spec states each behavior on its own, and these notes explain why the mechanic behind it was chosen.

Both notes describe grouping machinery that stays internal ([D17](decision-log.md#d17-destination-grouping-stays-internal-and-covers-the-built-ins-only)). Nothing here names a public type.

## T1: Grouping the built-in channels at setup

- **Context:** the spec commits to headings separating correctly when ordinary output and errors share a place, and to layout state being tracked separately when one of them is redirected elsewhere (Primary Flow; Edge Cases and Failure Modes). Both depend on how two of the built-in channels are judged to be writing to the same place.
- **Technical detail:** when the output machinery is first built — by an explicit setup call, or lazily on first use, since setup is optional — the built-in channels' streams are compared against each other pairwise using the operating system's own same-open-file test. Those that match share one state object. A stream with no file descriptor is its own place. The comparison runs once and never again, because the channels are bound at that moment and do not re-resolve.

  A pairwise test suits this where a keyed lookup would not. The set being compared is fixed and small, so nothing needs to be hashable, which is what made the earlier keyed design require file-identity tuples in the first place. The operating system's test is available on every supported platform, whereas assembling a hashable identity from its parts is not uniformly reliable.

  Verified across the redirection shapes that matter: both standard streams attached to a terminal compare as one place; both redirected into a single file compare as one place; one redirected while the other stays on the terminal compare as two; and streams with no file descriptor compare as distinct, which is what the project's own test fixtures supply.

  **Correction, established during implementation.** This note previously recorded the Windows risk as identity data for console handles being unreliable, producing a false *split* — two channels on one console failing to share layout state, costing a blank line. That is the wrong direction, and the remedy it named does not address the real hazard.

  What the platform actually does: CPython's `_Py_fstat_noraise` (`Python/fileutils.c`) zeroes the whole status struct, then returns early for any handle whose `GetFileType` is not `FILE_TYPE_DISK`, filling in only the mode. Device and inode stay at zero. The same-open-file test compares exactly those two fields, so on Windows **any two non-disk handles compare as the same place** — a false *merge*, not a false split. Measured contrast on Linux, where two unrelated pipes carry distinct pipefs inodes and correctly compare as different.

  For consoles this is harmless: it produces the right answer for the wrong reason, since two console handles genuinely are one place. The hazard is pipes. A command redirecting the two standard streams to two *different* pipes groups correctly on Linux and macOS and falsely collapses into one destination on Windows, so headings and suspension would be shared across two unrelated consumers.

  Real files are unaffected on every platform, which is the shape the shared-destination behaviour is specified around, so the behavioural commitments stand. The contained remedy is to treat two non-disk handles as distinct on Windows unless both are terminals — which subsumes the terminal short-circuit this note previously named, rather than replacing it. That remedy is implemented.

  **Two residual Windows cases the remedy does not settle**, both raised in review, neither verifiable off Windows, and both belonging to the manual check. First, the CRT's terminal test means "character device", which is true of `NUL` and the serial ports as well as the console — so silencing one stream with `> NUL` while the other stays on the console would falsely merge, and output the user explicitly discarded would appear on screen. Second, one pipe carrying both streams is two handles that both fail the terminal test, so it falsely splits; that one costs a stray blank line, which is the failure class already accepted here. The first is the one that matters, and the remedy as written does not catch it.

  Channels the caller constructs never enter this comparison. Each owns its state, so two of them pointing at one place separate headings independently.
- **Supports decisions:** D6, D8, D17, D27
- **Driven by findings:** F9, F10, F11
- **Referenced in spec:** Primary Flow, Edge Cases and Failure Modes

## T2: Suspension covers the default channel's destination

- **Context:** the spec commits to a prompt on a terminal not disturbing progress rendering on that same terminal, and to suspending output for a prompt not stalling a log file (Edge Cases and Failure Modes; Coordinations). Whether that holds depends on what the suspension mechanism is scoped to.
- **Technical detail:** animated progress rendering draws by moving the cursor relative to its own last output, so anything else written to the same place in between corrupts the display. The existing mechanism prevents this by pausing all coordinated output while a rich prompt or widget is on screen, then replaying it afterwards.

  That pause is currently process-wide, which produces one wrong outcome once destinations can differ: a prompt on the terminal needlessly stalls messages headed for a log file.

  Suspension therefore covers exactly one destination, the default channel's, and a write is held only when it is headed there. **D29 is what makes that sufficient**: progress renders on the default channel's destination and nowhere else, so no other destination has anything a pause would protect. D29 states the consequence directly — a redirected default channel means nothing is rendering to interrupt.

  Nothing is grouped for this. T1's comparison exists for layout state among the built-ins and is not consulted here.

  **Accepted, and deferred to a separate feature.** When the default channel is redirected, the suspender is counter-intuitive: it pauses the redirected stream, where nothing is rendering, and leaves the terminal — which a prompt may well be using — unpaused. That follows from tying both progress and suspension to the default channel, and it is the honest consequence of D29's ownership argument rather than an oversight. It is accepted as-is for this feature; the question of what a suspender should do for a redirected default channel is its own design problem and gets its own plan. Reviewers should not raise it against this work.

  What counts as reaching that place is asymmetric, deliberately. The built-in streams were compared by T1's same-open-file test at setup, so the two standard streams both qualify whenever they share one open file — the ordinary terminal case, which means `to_stdout=` output is held alongside `to_stderr=`. A stream the caller supplies is compared by object identity only, because nothing grouped it. So a channel built on a *second handle* onto the terminal the default channel uses is not held, and can write into a live prompt. That is accepted: the caller aimed a second handle at a screen the library was already using, D6 already declines to make that case coherent, and doing better would mean a same-open-file test on the message path — a syscall per write for a case D6 has priced at a blank line. A channel built on the *same* stream object is held.

  One further consequence is accepted rather than solved: a subprocess that inherits both standard streams is covered only for the one that is the default channel's destination.

  The mechanism has a known gap this feature does not close: it covers only output going through yuio's own coordinated path. Writes made directly to a wrapped stream by unrelated code are outside it unless stream wrapping is enabled, which is not the default outside the application layer.
- **Supports decisions:** D8, D17, D29
- **Driven by findings:** F2, F14, F20
- **Referenced in spec:** Edge Cases and Failure Modes, Coordinations

  **Correction, established during implementation.** This note previously said "two channels aimed at one terminal must share the pause", and an implementation built a per-place registry to satisfy it — weak references, pruning, and a second internal type. That sentence predates D29. Once progress renders only on the default channel's destination, a pause anywhere else guards a widget that cannot exist, and D17 had already confined grouping to the built-ins. The registry answered a question nothing asks and was removed.

## T3: Lazy module attributes must stay visible to type checkers

- **Context:** the spec exposes the default channel and the standard-stream channels as module attributes built on first access (User Interactions). The mechanism that makes an attribute lazy also, by default, tells type checkers that *any* attribute name on that module is valid, which would silently disable typo detection for every caller.
- **Technical detail:** a module can define an attribute hook that runs when normal lookup fails. Type checkers treat the presence of that hook as a declaration that unknown attributes resolve to its return type, so an unresolved name stops being an error. Verified against the checker this project runs in strict mode: with a bare hook, a misspelled module attribute produces no diagnostic; with the attribute names additionally declared in a type-checking-only block alongside the hook, the misspelling is reported as an error and the declared names keep their real type.

  The consequence to avoid is not subtle. This package is a library, so the hook would be on a module its users import, and disabling unknown-attribute detection would affect their code, not only its own.

  The shape that satisfies both requirements is to declare the attribute names in a type-checking-only block and define the hook in the runtime branch, so checkers see explicit declarations and never the hook, while at runtime only the hook exists. The project already type-checks under three separate checkers, so whichever shape is chosen has to be confirmed against all three rather than one.
- **Supports decisions:** D5
- **Driven by findings:** —
- **Referenced in spec:** User Interactions
