# The terminal object model

Plan for untangling how `yuio` decides what a terminal is and which one it is
talking to. Four phases, ordered so each lands on its own and the risky one goes
last.

The diagnosis in one sentence: **`Term` models "two streams bundled together"
rather than "a device with two ends"**, so every function that has a question
about the *device* re-derives it, and the answer it gets is not always the
device the conversation is on.

Line numbers are current at the time of writing and drift; re-verify before
editing.

---

## The evidence

Three independent findings that all point at the same thing.

**`_wait_for_foreground` juggled three notions of terminal in twenty-five
lines.** It took `term` — the question's pair — and tested its input side; then
fetched `get_tty_ostream()`, a different object, to ask `_may_stop_on`; then
built a third object with `get_term_from_stream` to supply both the
`ostream_is_tty` check and something to hand `_TtyChannel`. It reached past its
own argument not because the controlling terminal was the right device but
because it was the one with something to print on. Phase 1 fixed this one; the
two below stand.

**The formatting layer holds a terminal to read two booleans.** `ReprContext`
(`yuio/string.py:2263`) carries a whole `Term` and reads exactly
`supports_colors` and `is_unicode` off it (`:2347`). `yuio.string` never touches
`istream` anywhere. Neither does any channel.

**Every input-side consumer in the package is one of four things.** `_readline`
(`yuio/io.py:1927`); `_getpass`'s `fileno()` for `termios` (`:1951`); `edit` and
`shell` handing both descriptors to a child (`:2283`, `:2437`); widget raw mode
and the event stream (`yuio/widget.py:1502`, `:1506`, `:5026`). That is the
complete list. Against it, `.ostream` has 28 uses in `yuio/` and `.istream` 10.

So a one-ended type covers the whole output path — channels, contexts, themes,
tasks — and `Term` shrinks to what genuinely needs a conversation.

## Decision required before Phase 4: what the one-ended type is called

**This is not settled.** `Stream` was the working name and it does not survive
contact: the codebase already calls the raw `TextIO` handles `ostream` and
`istream`, so a type named `Stream` whose payload is a stream reads badly, and
`_same_device` compares inodes, so "device" is already spoken for and
already means something narrower than it sounds.

The shape matters as much as the name, because **the two ends are not
symmetric**. `color_support` and `is_unicode` are output properties — today they
live on `Term` as single fields derived from the output side alone
(`yuio/term.py:644`, and `stream_is_unicode(ostream)`). The input side carries a
handle and "is it a tty". A symmetric type would give the input end colour
fields that mean nothing.

Three shapes, with what each costs:

1. **One type, output-biased.** `Term.ostream` and `Term.istream` both become
   it; the input side leaves the colour fields at their defaults. Smallest
   vocabulary, mild dishonesty. Every `term.ostream.write(...)` becomes
   `term.ostream.<payload>.write(...)` unless the type delegates `write`/
   `flush`/`fileno` — and delegation is what `_wrap_streams` already does, with
   the subtleties that brought.
2. **Two types**, one per direction. Honest about the asymmetry, two new public
   names, and `_same_device` becomes a relation across types.
3. **Output-only.** Only the output end becomes an object;
   `Term` keeps `istream: TextIO` plus its flag. Smallest change and it serves
   28 of the 38 uses, but the asymmetry stays visible in a different place.

**Recommendation: (3) first, (1) or (2) only if (3) proves insufficient.** The
measured benefit is almost entirely on the output side, and (3) buys it without
a new vocabulary for the input side or a delegating wrapper. Revisit once the
earlier phases have simplified the callers.

## Phase 1 — landed

One change: **the stop is decided on the device the conversation is on.**
Phases 2 to 4 are deferred; see the note below them.

Landed as `b38f5b6`, on the precondition fix in `ea6f38d`. The split-terminal
scenario below was re-measured against the built change; `_may_stop_on`
answering `False` for a terminal that is not the controlling one is now pinned
by a test of its own over a real pty, rather than left to the integration
suite.

`_wait_for_foreground` took the question's term, tested its input side, then
resolved a different device — `get_tty_ostream()` — to ask `_may_stop_on`, then
built a third object with `get_term_from_stream` so there was something to hand
`_TtyChannel`. What replaced it:

```python
def _wait_for_foreground(term: yuio.term.Term):
    if not term.istream_is_tty or not term.ostream_is_tty:
        return
    if not yuio.term._may_stop_on(term.ostream):
        return
    _place_notice(_prompt_channel(term), "...", os.getpid())
    yuio.term._pause()
```

**The rule this establishes.** A question is a conversation on one device. If
the program is in the background *on that device*, stop and say so there.

**`yuio.io.edit` already decides this way.** It takes `get_tty()`, asks
`_may_stop_on(term.ostream)`, and places the notice on that same term
(`yuio/io.py:2265`, `:2294-2301`). Phase 1 brought `ask` and `wait_for_user`
into line with a rule already shipped in the same module.

**The rule is narrower than "the controlling terminal is never consulted".**
`_question_term()` (`yuio/io.py:1701-1710`) prefers `get_tty()` under
`_PromptState.FORCED`, so under `--interactive` with a controlling terminal
present the question's device *is* that terminal and the notice still goes
there. This is load-bearing: it is why the four job-control integration classes
stay green. Anyone who later stops `_question_term` preferring `get_tty()` flips
`TestPromptsUnderJobControl` (`test/test_io.py:5955`),
`TestStoppingLooksPastTheImmediateParent` (`:6023`) and their siblings at once.

`prog 0</dev/pts/1 2>/dev/pts/1 &`, launched from a shell on `pts/0`, is the
case that makes the difference concrete. Prompt state `OK` requires only that
`sys.stdin` and `orig_stderr()` be *the same* terminal (`yuio/io.py:1673-1679`),
not that it be the controlling one.

Run end to end against both builds — `TIOCSCTTY` for the shell's terminal, a
second pty for the conversation, the job in its own process group:

```
before:  outcome = STOPPED
         pts/0: "User input is requested in background process, use fg N to resume"
         pts/1: the typed answer, echoed by the line discipline, never consumed

after:   outcome = exited(0)
         pts/0: nothing
         prompt state OK, answer = 'Hii~'
```

No `SIGTTIN` and no `SIGTTOU`: both fire only for the controlling terminal, and
`pts/1` is not it. The old notice was not merely unnecessary, it was wrong —
after `fg`, the resumed program still reads `pts/1`, so it sent the user to the
wrong terminal.

**What this gives up, deliberately.** A stopped job is visible in the shell as
`[1]+ Stopped`; a blocked read is not. Where nobody is at the conversation's
device, the old behaviour announced itself and the new one does not — but where
nobody is at that device, nobody types `fg` either.

**What the correctness rests on.** In that scenario the new body returns because
`_may_stop_on(term.ostream)` is `False`, and it is `False` only because
`os.tcgetpgrp` raises `ENOTTY` on a terminal that is not this program's
controlling terminal and the catch-all swallows it. `_may_stop_on`'s comment
described it as answering "can this stop be undone", not "is this my controlling
terminal" — yet the latter is the property Phase 1 depends on. The comment says
so now, and `TestMayStopOn` pins it over a real pty, so tightening the
`except Exception` into `except OSError`, or moving the `fileno()` call out of
the `try`, no longer breaks the split-device case silently.

**One behaviour changed in a corner, and it is narrow.** Under `--interactive`
with `get_tty()` declining and the question's destination not a terminal, the old
code reached past its own term and printed a notice on the controlling terminal;
it no longer does. Reproduced end to end, and covered by
`TestABackgroundedForcedPromptWithNothingToAskOn`. But that notice named `fg` on
one terminal while the answer had to be typed at another, and after `fg` the old
build still prompted into the log — so it was misleading in exactly the way this
change exists to fix, and calling it a loss overstates it. Reaching the corner
needs a controlling terminal that exists while `/dev/tty` cannot be opened (a
restricted container or chroot) on top of the redirect: on POSIX `_find_tty`
binds both sides to one object (`yuio/term.py:777-780`), so `get_tty()` can
decline for split-device reasons only through the fallback at `:792-797`.

**No behaviour is gained.** An earlier draft claimed one: `_same_device` compares
inodes and `/dev/tty` is its own node, so `on_tasks` was `False` before and is
`True` now. The flip is real and
observably inert — `_clear_tasks` and `_show_tasks`
both gate on `_should_draw_interactive_tasks()`, which requires
`_is_foreground`, and `_is_foreground` and `_may_stop_on` are mutually exclusive
on one terminal by construction. The condition that fires the notice is the
condition that has already stopped the bar. Measured: byte-identical output from
both builds with a task running.

**Tests.** Six unit cases failed under the change, all in three classes, and all
were pinning the mechanism rather than the rule.

- `TestBackgroundedPromptOnASeparateDestination` pinned "notice to the
  controlling terminal, not the destination" — the decision being reversed.
  Rewritten against the rule.
- `TestBackgroundedPromptWithNoTerminalToResumeInto` — **deleted.** It pinned "do
  not stop where nothing can resume", but `_BackgroundedPrompt` stubs
  `_may_stop_on` to always-true, and unstubbing does not rescue it:
  `default_ostream` is a `_MockedOStream` whose `fileno()` is a temp file, so
  `tcgetpgrp` raises `ENOTTY` and `_may_stop_on` is `False` for both the
  can-resume and cannot-resume fixtures. Measured: both probes give
  `pauses=False`, and the fixture that defines the scenario becomes dead code.
  The rule keeps its coverage in `TestStoppingRequiresRecoverability`, which runs
  the real `_may_stop_on` against a real pty and passes under the change.
- `TestABackgroundedForcedPromptStopsOnlyForATerminal` — its fixture is now a
  base shared with `TestABackgroundedForcedPromptWithNothingToAskOn`, which
  covers the corner named below: `--interactive` falling back to a standard
  error that is not a terminal, where the program no longer stops.

**Precondition, and it was not optional.** That last class sets `_ORIG_STDERR`,
but `_install_io_state`'s `finally` cleared it, and `_install_io_state` runs
twice — once from `setup_io`, once from `_SeparateDestinations.setup_io_separate`
— so the later `finally` won and the value was `None` at test time. Measured
before fixing it. `orig_stderr()` then fell through to `sys.stderr`, pytest's
capture object, making the `"to resume" not in stderr.getvalue()` assertion
doubly vacuous. The `finally` now restores what it found.

**Fixing it changed what the class proves, not just that one assertion.** With
`_ORIG_STDERR` correctly bound, the fixture's `stderr` is a `_MockedOStream`
reporting `isatty() → True`, so under the change the program **still stops** and
the notice is *relocated* to `stderr`. The class models the opposite of the
corner above; it only appeared to model it because the clobber made
`orig_stderr()` a non-terminal by accident. That corner has its own class now,
with a `stderr` that is genuinely not a terminal.

**Documentation the suite cannot catch.**
`docs/source/by_example/interactive_things.rst` stated the reversed decision as
documented behaviour — "the line naming the `fg` that resumes it goes to the
terminal *whatever the question's destination*". It is prose, not a doctest, so
the suite stays green while the docs go wrong. `CHANGELOG.md` described the same
rule in the 3.0 entry. Both rewritten. The changelog's other mention, in the
unwritable-terminal entry, is about a notice being dropped rather than routed and
needed nothing.

### Single-sourcing the streams was considered and dropped

The phase began as two items. The second was to stop `_detect_prompt_state`
(`yuio/io.py:1659`) and `_build_output` (`yuio/io.py:619-624`) each deciding
independently that the streams which count are `orig_stderr()` and `sys.stdin`.
Three versions were considered; all are dropped.

*Route detection through `_output().term`.* Rejected. `interactive()` would open
`/dev/tty`, lock the keyboard, flush the user's typeahead and run eighteen OSC
queries — measured against the current build, which writes nothing — on the call
the docstring recommends making at startup, including in the branch where the
program decides to require a flag and never prints. It can also defeat
`setup(wrap_stdio=False)`: `yuio/app.py:1279` passes a user theme constructor
into `setup`, `_build_output` runs it inside its critical section
(`yuio/io.py:628-633`), and a constructor calling `interactive()` re-enters
`_build_output` with the default `wrap_stdio=True`, building the output twice.
And it costs seven tests, six needing the autouse `setup_io` / `_install_run`
fixture layer reworked, because those classes pre-install `_OUTPUT` over a term
hardcoded to `ostream_is_tty=True`.

*Extract term resolution out of `_Output` construction.* Rejected for the reason
that kills the first: `get_term_from_stream` calls `_prepare_terminal_theme()`
whenever `ostream_is_tty` (`yuio/term.py:618-619`), so **resolving a `Term` for
a terminal interrogates that terminal**. Extraction relocates the side effect
rather than removing it.

*Share the stream pair and keep the raw predicates.* Dropped as not worth its
own item. It changes no behaviour and no test; it single-sources the *inputs*
while the answer stays derived twice, which is a much weaker property than the
one that was wanted. Detection needs three booleans — is the input a terminal,
is the output a terminal, are they one device — and a `Term` carries no
same-device information, so even sharing one would leave `_same_device` called
on the raw streams.

**The duplication therefore stays between those two**, as a known consequence of
resolution interrogating the terminal. It becomes removable once Phase 2 makes
`terminal_theme` lazy on `Term`: resolution stops interrogating, `_output()`
becomes cheap to reach, and routing detection through it is back on the table.

A third site did go. `_question_term`'s forced fallback resolved the same pair
again, which read as "the standard streams" where it meant "the default
channel's destination" — the two coincide because `_build_output` derives one
from the other. It takes `_output().term`, which is what it meant, and the
objection above does not apply to it: both callers reach `_output()` through
`_make_repr_context` one line later regardless.

### Found while validating, out of scope

`_build_output` is re-entrant through caller code — a theme constructor
(`yuio/io.py:630`) or the logging handler (`yuio/io.py:4958`, reached from
`yuio/term.py:729`) can call back into it. `_IO_LOCK` is an `RLock`
(`yuio/io.py:583`), so there is no deadlock, but the inner call takes the
default `wrap_stdio=True` and publishes a second `_Output`, rebinding both
channel globals. Reachable today via `get_theme()` from a theme constructor.
Belongs in `docs/plans/yuio-io-source-bugs.md`.

`get_tty_ostream()` (`yuio/term.py:561`) lost its last in-package caller here.
It is not dead: it stays exported, documented and tested, and
`get_tty_istream()` was already public with no in-package caller.


## Phases 2 to 4 — deferred, and Phase 2 needs reframing

Deferred by decision, not by discovery. The notes below record what validation
established so the reframing does not start from the wrong place.

**Phase 2 is inverted from what is written below.** `TerminalTheme` is a
property of a *specific* terminal. Caching it in a module global is sound only
because yuio assumes the controlling terminal; for an arbitrary stream pair
handed to `get_term_from_stream` the cached value is simply wrong, and
`_prepare_terminal_theme()` interrogating `/dev/tty` to answer a question about
some other terminal makes that concrete. So the direction is not "remove the
field" but "keep it per-term, cache only for the controlling terminal".

Three claims in the Phase 2 text below are false and must not be carried
forward. The field is an **order-dependent snapshot**, not a stable copy —
`_prepare_terminal_theme()` runs only when `ostream_is_tty`
(`yuio/term.py:618-620`), so under `prog 2>log` the error term's field is `None`
while the global is populated moments later by the stdout term, and swapping to
an accessor changes two rendered colours that `test/test_theme.py:557-576` pins.
The claimed ordering benefit does not exist, because `DefaultTheme.__init__`
also reads `term.supports_colors_true` (`yuio/theme.py:1714`) and `theme.load`
is typed `Callable[[Term], Theme]`. And the consumer count is wrong: beyond
`yuio/theme.py:1710` and `yuio/dbg.py:314` it is a **documented public
extension point** — `examples/docs/themes_dynamic_colors.py`,
`docs/source/by_example/themes.rst:104-109` and
`.agents/skills/yuio/references/theming.md:195-211` all prescribe reading
`term.terminal_theme` in a `DefaultTheme` subclass.

**Phase 3 keeps its seam and loses its justification.** The modules are cleanly
one-directional io to term, and `_console_is_attached` moves with nothing in tow
— that survived attack. But the detector cannot be "pure": it reaches three
memoised globals and an OS process query, and `FORCED`/`DISABLED` come from
`sys.argv`, not from streams. And the caller it was justified by does not exist
— every raw-widget driver in the repo, including `yuio/scripts/showkey.py`,
imports `yuio.io` and takes `yuio.io.stderr.term`, and the gate they consult is
`Term.can_run_widgets`, not prompt state. Re-justify on single-sourcing or drop
it.

**Phase 4's load-bearing count is single-sourced.** The 28 `.ostream` against 10
`.istream` figure is the author's own grep, scoped to `yuio/` — the same
methodology that undercounted Phase 2's consumers by missing `examples/` and
`docs/`. Re-derive before Phase 4 runs.

## Phase 2 — `TerminalTheme` off `Term` (deferred, see above)

`Term.terminal_theme` (`yuio/term.py:338`) is a copy of the process-wide
`_TERMINAL_THEME`, written into every terminal ever built (`:644`). Two
consumers outside `term.py`: `yuio/theme.py:1710`, which uses it, and
`yuio/dbg.py:314`, which reports whether it is present.

It is already a singleton; the field is a courier. Replace it with an accessor
on `yuio.term`.

**What this unblocks.** Theme loading currently needs a `Term` in hand before it
can run, which is why `_build_output` must resolve terminals before it can
resolve a theme. Removing the field removes that ordering constraint, and with
it one of the reasons construction is hard to decompose.

Independent of the naming decision. Land before Phase 4 so the new type does not
inherit the field.

## Phase 3 — Split the prompt-state detector from the cached answer (deferred, see above)

`PromptState` is homeless because it is not a property of a terminal or of the
output machinery: it is a query over stream capability, environment
(`detect_ci`, `_console_is_attached`) and an explicit setting. It is also useful
outside `yuio.io` — a caller driving raw widgets wants it without importing the
output layer.

- **`yuio.term` gets the pure detector**: given an output stream and an input
  stream plus the environment, what is the prompt state. No globals, no cache,
  no knowledge of which streams are "the" streams.
- **`yuio.io` keeps `interactive()`**: the cached process-wide answer over
  `_output().term`, because io is what knows which streams count.

Wrapping stays in `yuio.io`. An earlier sketch had `yuio.term` own the effective
standard streams; that was wrong — `term`'s `sys.__stdin__`/`__stdout__`/
`__stderr__` (`yuio/term.py:136-138`) are `_find_tty`'s private business, not a
competing notion of the standard streams, and wrapping is io's concern alone.

Depends on Phase 1a, which makes the io-side answer single-sourced first.

## Phase 4 — The one-ended type (deferred, see above)

Blocked on the naming decision above. Once made:

- Channels and `ReprContext` take the one-ended type instead of a `Term`.
- `get_tty_ostream()` stops being a special accessor and becomes the tty's
  output end.
- `_same_device` becomes a relation between two of them, which is what it
  already is.
- `Term.make_dummy` (`yuio/term.py:398`) stops fabricating a closed stream for a
  side nobody reads.
- `Term` is what widgets, the two prompt readers and the two child-process
  launchers take.

**Cost.** `Term` is public API and `Term.ostream`'s type changes. That is a break
on top of a release that already breaks a great deal — which is also the
argument for doing it now rather than in the release after.

## Not in scope

- **Whether a backgrounded question should consult the controlling terminal at
  all**, rather than the device its own streams point at. The split makes that
  choice expressible in one object instead of scattered across three; it does
  not make the choice.

`yuio.io.shell` printing no `fg` notice where `edit` does was listed here as out
of scope and filed as `BUG-A10`. It is fixed: both launchers resolve their
streams through `_question_channel` and reach the stop through
`_wait_for_foreground`, exactly as a question does. They differ from `ask` in one
thing only — a child needs file descriptors to inherit, and streams without them
are refused.
