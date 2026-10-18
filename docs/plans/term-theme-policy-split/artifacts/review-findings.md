# Review Findings: Term, theme and policy split

This file records every finding raised while reviewing the change plan at
[../change-plan.md](../change-plan.md), and how each was resolved. Round-by-round history
lives in [review-iteration-history.md](review-iteration-history.md). Each entry names the
specialist that raised it and the plan sections it changed; where two specialists raised
one finding in different words, the entry carries both identifiers. Decisions the
resolutions changed are D-N entries in [change-decision-log.md](change-decision-log.md).

Findings are major when they change a behavioural commitment, an edge-case rule, an
ordering, a contract the build must conform to, or a coordination between parts; minor
when they fix wording, a count or a citation.

## Major findings

### F1: The removal of `Term.terminal_theme` was claimed by Unit 3 and performed by Unit 5, and Unit 7 needed Unit 5

- **Agent:** han-core:junior-developer (JD-1); han-core:evidence-based-investigator (aside)
- **Category:** overlap
- **Finding:** S-1 said `Term` has no `terminal_theme` and Unit 3's new test asserted it, while Unit 4 said the palette still lives on `Term` and S-4 sits in Unit 5. `DefaultTheme.__init__` reads the field until `for_term` exists, so Unit 3 cannot remove it. Unit 7's report says whether a palette was found and `yuio/dbg.py:314` reads `terminal_theme`, yet Unit 7 was ordered only after Unit 4.
- **Evidence considered:** `yuio/theme.py:1707-1751` (C-11), `yuio/term.py:627-637`, `yuio/dbg.py:314`; plan S-1, Units 3, 4, 5 and 7.
- **Resolution:** S-1 now says `terminal_theme` leaves with S-4 two units later; Unit 3's delta reads "S-1 (all but `terminal_theme`)" and its new test no longer names the field; Unit 7 is ordered after Unit 5 with the reason; D-17 records the order.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Surface Delta (S-1), Change Units (Unit 3, Unit 7)
- **Changed in tech-notes:** —

### F2: `get_stderr()` returns a terminal over Yuio's own stdio wrapper once `setup` has run, and Unit 3 called it before Unit 4 added it

- **Agent:** han-core:junior-developer (JD-5, JD-3); han-core:structural-analyst (SA-1, in part)
- **Category:** unhandled failure mode
- **Finding:** S-36 defined `get_stderr` over `sys.stderr`. After `setup(wrap_stdio=True)`, which `App.run` always calls, `sys.stderr` is `_YuioOutputWrapper`, whose writes are routed into the task display. The io state re-resolving its terminals on a later `setup` would capture the wrapper, and `showkey.py`, an app, would drive widgets through it. Today's default terminal is built over `orig_stderr()`, which is the unwrapped stream. Separately, Unit 3 pointed the widget examples at `get_stderr()`, which Unit 4 adds.
- **Evidence considered:** `yuio/io.py:613-618`, `803-830`, `882-889`, `5236-5242`; `yuio/scripts/showkey.py:33-35`; `examples/widgets/*.py`; `yuio/term.py:133-136` (the canonical streams are `sys.__std*__`, used for tty detection only).
- **Resolution:** Round 1 kept `get_stderr` and `get_stdout` in `yuio.term` and gave the io state a private core over the unwrapped streams; the operator rejected that after the rounds as a crutch, and F61 records the replacement: the two functions leave `yuio.term`, the environment is read by one private resolver with two callers, and the io state owns the process's terminals. `yuio.io.get_term() -> InteractiveTerm` returns as S-41, on typing and policy grounds, confirmed by the operator.
- **Resolved by:** user input (superseded by F61)
- **Raised in round:** R1
- **Changed in plan:** Target State, Surface Delta (S-1, S-36, S-41), Change Units (Unit 3, Unit 4), Open Items
- **Changed in tech-notes:** —

### F3: Unit 3 shrinks `Term` while nine prompt, editor and shell sites still read the input side off a channel's `term`

- **Agent:** han-core:junior-developer (JD-4)
- **Category:** unhandled failure mode
- **Finding:** `MessageChannelBase.term` is annotated `Term`. Seven production sites read `istream`, `istream_is_tty`, `can_run_widgets` or `fileno()` off it, and two pass it to `Widget.run`, which Unit 3 retypes to `InteractiveTerm`. S-23, which supplies the interactive terminal, was assigned to Unit 4, so Unit 3 could not pass the strict type checkers its gate requires.
- **Evidence considered:** `yuio/io.py:2504`, `1562`, `1740`, `1773`, `1842`, `1870`, `2048`, `2049`, `2200`, `2343`; D-33.
- **Resolution:** S-23 lands in Unit 3 in an interim form: `_prompt_io` takes the terminal from `_output().term` and `get_tty()` until Unit 4 moves it onto the state. Unit 3 names the nine sites and relies on the type checkers to prove none is missed.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Change Units (Unit 3, Unit 4)
- **Changed in tech-notes:** —

### F4: Unit 1 deletes the module-level context builder whose last caller is `Formatter`, work assigned to Unit 6

- **Agent:** han-core:junior-developer (JD-11)
- **Category:** overlap
- **Finding:** `Formatter.formatMessage` calls `_make_repr_context()` with no arguments. Unit 1 removes the function, so Unit 1 must move `Formatter` onto the stderr channel's `make_repr_context`, which is the first half of S-33 in Unit 6. D-11's site table also named `_LogTaskChannel._make_ctx` and `_make_repr_context`, both gone after Unit 1.
- **Evidence considered:** `yuio/io.py:4795`, `2983`, `3091`; D-11, D-42.
- **Resolution:** Unit 1 carries the `Formatter` half of S-33 and says why; S-33 names the split; D-11's rows now name `MessageChannelBase.make_repr_context` and `_LogTaskChannel.make_repr_context`.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Surface Delta (S-33), Change Units (Unit 1)
- **Changed in tech-notes:** —

### F5: Unit 4's prose assumed a per-channel theme field that no unit's delta list introduced

- **Agent:** han-core:adversarial-validator (AV-2)
- **Category:** overlap
- **Finding:** D-6 and D-7, scoped to Unit 4, clear and read `channel._theme` and `state.stderr_channel.theme`. That field is part of S-17, whose only Unit 4 slice was the `raw` and `ctx` part; today's `MessageChannelBase` has no theme attribute. Unit 4 could not be green as written.
- **Evidence considered:** `yuio/io.py:2468-2526`, `4881`, `4922-4926`; Unit 4's delta list; D-10's unit reference.
- **Resolution:** Unit 4's delta list gains "S-17 (the theme field)" and its description says channels get `_theme` with the base-theme fallback and no adaptation; Unit 5's slice is now "the push and `ctx.term`".
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Change Units (Unit 4, Unit 5)
- **Changed in tech-notes:** —

### F6: The `TerminalPalette` rename had no owning unit, and the skill index that documents the old name was in no file list

- **Agent:** han-core:evidence-based-investigator (EI-3)
- **Category:** overlap
- **Finding:** S-40 appeared in no unit's delta list. `.agents/skills/yuio/SKILL.md:146,188` documents `TerminalTheme` and was listed only under Unit 1 for an unrelated edit.
- **Evidence considered:** the seven "Delta entries" lines; `.agents/skills/yuio/SKILL.md`.
- **Resolution:** S-40 joins Unit 5's delta list; `SKILL.md` and `test/test_public_exports.py` join its file list.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Change Units (Unit 5)
- **Changed in tech-notes:** —

### F7: The cherry-pick Unit 2 starts with does not apply cleanly

- **Agent:** han-core:evidence-based-investigator (EI-4)
- **Category:** assumption refuted
- **Finding:** `git cherry-pick --no-commit b21cc26` onto `main` conflicts twice: `docs/plans/yuio-string-source-bugs.md` is deleted on `main` and modified by the commit, and `test/test_string.py` has an import-line clash. `yuio/string.py` merges clean.
- **Evidence considered:** a detached-head worktree at `46c1ece`; `git show --stat b21cc26`.
- **Resolution:** Unit 2 and D-38 say the plan-document hunk is dropped and the import clash is resolved by hand.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Change Units (Unit 2)
- **Changed in tech-notes:** —

### F8: Building the state on first need would have adapted themes and queried the terminal, against the state's own cheapness contract

- **Agent:** han-core:junior-developer (JD-2)
- **Category:** assumption refuted
- **Finding:** D-6 defined `_state()` as `_configure()` with defaults, and `_configure` runs `_adapt_themes()`, which reads the lazy palette and so opens and queries the controlling terminal. A user channel's `theme` property reaches `_state()`, so the first message on a log-file channel would have queried the terminal, contradicting Target State, D-10 and Unit 5's "a file channel triggers no query" test.
- **Evidence considered:** plan Target State and S-11; D-6, D-10, D-3's `_query`.
- **Resolution:** `_state()` builds and returns and never adapts; only `setup`, the two default-channel accessors and `_display()` run the push. Pinned in the Target State code block comments, S-11, D-6 and D-10.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Target State, Surface Delta (S-11)
- **Changed in tech-notes:** —

### F9: The pinned `_prompt_io` sketch shadowed its parameter, making the forced-terminal branch unreachable

- **Agent:** han-core:junior-developer (JD-6); han-core:adversarial-validator (AV-3)
- **Category:** un-pinned contract
- **Finding:** D-12's sketch assigned `state = _state()` over the `_PromptState` parameter and then compared an `_IoState` with an enum member, which is never true. Implemented literally it drops the controlling-terminal preference the job-control tests depend on (C-30).
- **Evidence considered:** D-12 sketch; `yuio/io.py:1639-1647`.
- **Resolution:** The sketch names its parameter `prompt_state` and the io state `io_state`; S-23 says so.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Surface Delta (S-23)
- **Changed in tech-notes:** —

### F10: The palette table promised the forced prompt an adapted theme while S-23 gave it the base theme

- **Agent:** han-core:junior-developer (JD-7)
- **Category:** overlap
- **Finding:** The invocation table's last column reads "theme" for `prog` and `prog >out`, but S-23 built one `_DisplayChannel` per question with the base theme, and the forced channel is not among the four the push reaches. Today the forced channel renders with the adapted global theme.
- **Evidence considered:** Target State table; S-23; D-10's rule; D-3's copy of the table.
- **Resolution:** The forced channel is built with `theme=io_state.stderr_channel.theme`, which preserves today's rendering and keeps the table; S-23, D-12 and D-3 say so.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Surface Delta (S-23)
- **Changed in tech-notes:** —

### F11: The cached palette had four names across the artifacts, one sketch read a field the state does not have, and one helper contradicted D-10

- **Agent:** han-core:junior-developer (JD-8); han-core:adversarial-validator (AV-4, AV-5); han-core:structural-analyst (SA-8)
- **Category:** un-pinned contract
- **Finding:** D-3 called the value a `terminal_theme` property and `state.stderr_palette`, D-6 named the fields `_palette` and `_palette_performed`, and D-10 read `self.palette`. D-3's `_query` read `self.term.color_support`, and `_IoState` has `stderr_term` and `stdout_term` only. D-3's `_palette_for(term)` was the per-channel lookup D-10's rejected alternatives say the operator rejected.
- **Evidence considered:** D-3, D-6, D-10, D-41.
- **Resolution:** One name, the `palette` property backed by D-6's two fields; `_query` reads `self.stderr_term.color_support`; `_palette_for` is struck with a note that D-10 superseded it.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** — (decision log only: D-3, D-6)
- **Changed in tech-notes:** —

### F12: `_make_channel`'s second argument at state-build time was unpinned, and a re-resolved terminal could change a channel's kind

- **Agent:** han-core:junior-developer (JD-9)
- **Category:** un-pinned contract
- **Finding:** The state builds its channels before any display exists, and nothing said what `_make_channel(term, display_ostream)` receives then. D-7 keeps channel objects and updates their `term` in place, so a kind chosen at first build is permanent; if `setup` re-resolved over a different stream, a plain channel could sit on the task terminal.
- **Evidence considered:** D-41's `_make_channel` signature; D-7; `yuio/io.py:631-651`.
- **Resolution:** Channels are built with `_make_channel(term, stderr_term.ostream)`. Re-resolution (F2) keeps the streams and changes colour only, so no device fact changes and a kind is decided once; pinned in Target State, S-11 and D-6.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Target State, Surface Delta (S-11)
- **Changed in tech-notes:** —

### F13: `None` meaning "unlimited" flips every public `width=None` default, and D-11's docstring claim held for two classes of four

- **Agent:** han-core:junior-developer (JD-10)
- **Category:** edge case
- **Finding:** D-11 said the `Md`, `Rst`, `Wrap` and `Hr` docstrings already advertise `MISSING`. Only the `Md` and `Rst` overload docstrings do; their constructors, `Wrap`, `Hr`, `ReprContext`, `with_settings`, `str`, `repr`, `convert` and `MessageChannel` all default `width` to `None`, which today means "inherit". After the change an explicit `None` silently means "never wrap", and no delta entry or behaviour bullet covered it.
- **Evidence considered:** `yuio/string.py:2260`, `2412`, `2453`, `2496`, `2706`, `3599-3600`, `3620`, `3662-3663`, `3683`, `3853`, `4007`; `yuio/io.py:3068`.
- **Resolution:** S-25 lists the parameters whose defaults become `MISSING` and states that an explicit `None` means unlimited; the Behavior Changes bullet and Unit 2's changelog line and tests carry it; D-11's sentence names the two docstrings only.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Surface Delta (S-25), Behavior Changes, Change Units (Unit 2)
- **Changed in tech-notes:** —

### F14: Splitting the flag scan from the environment scan left their precedence with no test

- **Agent:** han-core:junior-developer (JD-12)
- **Category:** edge case
- **Finding:** Today one parametrised table varies the environment and argv together. After the split `_prescan` sees no environment and `get_stderr` sees no flag, so neither half's tests can pin "the flag wins", which Target State asserts.
- **Evidence considered:** `test/test_term.py:355-380`; `yuio/term.py:947-969`.
- **Resolution:** Unit 4 adds one test over `setup(color=_prescan([...]))` with `NO_COLOR` and `FORCE_COLOR` set, asserting the resolved level for the four combinations, and notes that the mixed rows cannot move verbatim.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Change Units (Unit 4)
- **Changed in tech-notes:** —

### F15: The prompt-state memo was "under the lock" in S-11 and "unlocked" in D-6, while its inputs become mutable

- **Agent:** han-core:junior-developer (JD-13); han-core:concurrency-analyst (CA-4)
- **Category:** race
- **Finding:** C-22 excuses the lock-free memo because its inputs never change after start-up. `setup(interactive=)` now changes them, and a thread calling `interactive()` during a `setup` on another thread could read a stale answer with no ordering guarantee on the free-threaded build.
- **Evidence considered:** C-22; D-6's field comment; S-11; D-7.
- **Resolution:** The memo is read and written under `_IO_LOCK`, value before flag, like the palette; S-16, D-6 and D-18 say so and why.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Surface Delta (S-11, S-16)
- **Changed in tech-notes:** —

### F16: The adaptation push was shown without a lock, so a second thread could read the flag and format with the base theme

- **Agent:** han-core:concurrency-analyst (CA-1)
- **Category:** race
- **Finding:** Thread A sets `_themes_adapted` and enters `for_term`; thread B calls the other default channel, sees the flag set and returns at once, then formats with the base theme because the push has not assigned anything yet. The prose said the push runs "under the lock" but neither code block showed it, and it did not say whether callers must hold it.
- **Evidence considered:** the `_adapt_themes` block in Target State and D-10; D-10's `theme` property; C-26.
- **Resolution:** The function takes `_IO_LOCK` itself and callers call it bare; both code blocks show it; Unit 5 adds a two-thread test with `for_term` stubbed to sleep.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Target State, Change Units (Unit 5)
- **Changed in tech-notes:** —

### F17: A message formatted during `setup` could pair the new terminal with the old theme

- **Agent:** han-core:concurrency-analyst (CA-3)
- **Category:** race
- **Finding:** `_configure` wrote a channel's `term`, cleared its theme, and later assigned the adapted theme, three separate writes; `make_repr_context` reads `term` and `theme` as two unlocked reads. A message between the first and third write renders a true-colour terminal with an ANSI-adapted theme, or the reverse.
- **Evidence considered:** D-7's sequence; `yuio/io.py:2972-2983`; D-10's property.
- **Resolution:** The push is the one writer of both attributes and writes them back to back per channel, so the window is one attribute write; the residual, one message pairing the new terminal with the previous theme, is documented in Target State, S-12 and D-7 as the non-atomicity `setup`'s docstring states today. An immutable pair object was rejected as machinery for a transient the operator already accepts.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Target State, Surface Delta (S-12)
- **Changed in tech-notes:** —

### F18: The first adaptation holds the io lock across the terminal query

- **Agent:** han-core:concurrency-analyst (CA-2)
- **Category:** ordering
- **Finding:** Today the palette query runs under `yuio.term`'s own lock, so a tty write never waits on it. After the change the push, which reads the lazy palette, runs under `_IO_LOCK`, and a concurrent tty write waits for the query's 250 ms read timeout and for `for_term`.
- **Evidence considered:** `yuio/term.py:693-714`, `895`; `yuio/io.py:5020-5028`; D-7.
- **Resolution:** Accepted and recorded under Risks with the bound: once per `setup`, bounded by the timeout, and a second lock would reopen the ownership question.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Risks
- **Changed in tech-notes:** —

### F19: `reconfigure` can clear drawn tasks on a terminal a widget is drawing on in raw mode

- **Agent:** han-core:concurrency-analyst (CA-5)
- **Category:** race
- **Finding:** `_clear_tasks` checks the draw capability and `_printed_tasks`, not the suspension counter; widgets never take the io lock. A `setup` from another thread mid-widget writes clear sequences under the widget's cursor. Today's `set_theme` has the same gap.
- **Evidence considered:** `yuio/io.py:5143-5146`; `yuio/widget.py:1501-1557`; D-7.
- **Resolution:** Cut for scope as inherited behaviour, with the interleaving named; D-7 points there.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Cut for Scope
- **Changed in tech-notes:** —

### F20: The colour table had no single named owner after `_resolve_color_support` was deleted

- **Agent:** han-core:structural-analyst (SA-1)
- **Category:** duplication
- **Finding:** S-8 deleted today's one converter and the plan then said the table is applied by two stream constructors and by the three process-terminal functions, with the Windows VT raise in each, and named no function that owns it.
- **Evidence considered:** `yuio/term.py:663-678`; S-5, S-8, S-36, S-37, D-4.
- **Resolution:** `_resolve_color_support(color_support, ostream_is_tty)` stays, reshaped and uncached, as the one owner of the table; every constructor calls it; `_process_term` is the one reader of the environment. S-5, S-8, S-36, S-37, Target State and D-4 name them.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Target State, Surface Delta (S-5, S-8, S-36, S-37)
- **Changed in tech-notes:** —

### F21: Widget drivers gating on `can_run_widgets` lose the CI mask, beyond the forced-prompt corner already recorded

- **Agent:** han-core:structural-analyst (SA-3)
- **Category:** edge case
- **Finding:** `showkey.py` and the widget examples read `can_run_widgets` off a terminal that today carries "and not in CI". After the change the flag is a device fact and the CI rule lives in two functions the scripts never call, so in CI on a real pty they draw a widget where today they refuse.
- **Evidence considered:** `yuio/scripts/showkey.py:33-35`; `examples/widgets/choice.py:5`; C-5; D-5.
- **Resolution:** Recorded as a second corollary of decision 1 under Behavior Changes; no CI check is added to the scripts, per the operator's rule that the flags are plain facts.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** Behavior Changes
- **Changed in tech-notes:** —

### F22: Piped `--help` would render unwrapped with the wide flag column

- **Agent:** han-core:adversarial-validator (AV-1)
- **Category:** edge case
- **Finding:** The CLI help renderer does three width computations that D-11 mapped to `True`, `None` and `None` when the width is `None`. `prog --help | less` would then print one unbroken line per paragraph in the layout tuned for a measured terminal. No test covers help against a non-terminal, because the `make_term` fixture defaults to a terminal.
- **Evidence considered:** `yuio/cli.py:3335`, `3337`, `3761`; `test/conftest.py:145-161`; `test/test_app.py:1533-1620`.
- **Resolution:** The help renderer treats an unlimited width as 80 before its arithmetic, like `Hr` and like argparse, so piped help is unchanged; S-25, D-11 and the Behavior Changes bullet say so, and Unit 2 adds the test. Flagged for the operator, since it narrows the "unlimited width" decision for one renderer.
- **Resolved by:** evidence; awaiting user confirmation
- **Raised in round:** R1
- **Changed in plan:** Surface Delta (S-25), Behavior Changes, Change Units (Unit 2), Open Items
- **Changed in tech-notes:** —

### F23: Public `get_interactive_term_from_streams` and public `Theme.copy()` have no in-tree caller

- **Agent:** han-core:structural-analyst (SA-6, SA-7); han-core:junior-developer (JD-14)
- **Category:** YAGNI candidate
- **Finding:** The interactive constructor's only callers are the three process-terminal functions inside `yuio.term`; `copy()` is called only by the base `for_term`. Both were pinned as public surface on the strength of a hypothetical harness and a symmetric API.
- **Evidence considered:** `yuio/term.py:551`; `test/conftest.py:328-331`; D-36's "no revisit criterion"; D-9; `scope-boundary.md`.
- **Resolution:** Both kept, with the evidence cited: the operator asked for the interactive constructor by name in the boundary record, and `is_same_device` cannot be filled from outside the package without it; `copy()` is how an override that does not call `super().for_term` honours the "always a copy" contract. Recorded in D-36 and D-9.
- **Resolved by:** evidence (kept with cited evidence)
- **Raised in round:** R1
- **Changed in plan:** — (decision log only: D-9, D-36)
- **Changed in tech-notes:** —

### F24: The state writes a channel's private `_theme` from outside the channel class

- **Agent:** han-core:structural-analyst (SA-2)
- **Category:** two owners
- **Finding:** The push assigns `channel._theme` on four objects, while the display is driven through its own `reconfigure` method. `term` is a documented settable attribute; `_theme` has no such contract.
- **Evidence considered:** Target State and D-10 code blocks; `yuio/io.py:2504-2514`.
- **Resolution:** Kept: both classes live in `yuio/io.py`, the push is the one writer of both attributes, and a setter method would be ceremony around two assignments. Recorded in D-10.
- **Resolved by:** evidence
- **Raised in round:** R1
- **Changed in plan:** — (decision log only: D-10)
- **Changed in tech-notes:** —

### F32: The plan said no colour environment variable is read for an arbitrary stream, while its own table needs TERM and COLORTERM for `True`

- **Agent:** han-core:junior-developer (JD2-2); han-core:structural-analyst (SA2-1, SA2-2)
- **Category:** un-pinned contract
- **Finding:** S-5 said `get_term_from_stream` reads no colour environment variable, Target State said the environment has one reader, `_process_term`, and D-20 said the process-terminal functions are the only callers of the detection step. The pinned table gives `True` the value `max(ANSI, detected)`, and "detected" reads TERM and COLORTERM, so a stream constructor asked for `True` reads them. A builder following D-20 would have to copy the detection step; one following S-5 would break `from_stream(color_support=True)`. The same helper reads the environment for `None`, which only the annotation keeps a stream constructor from passing.
- **Evidence considered:** `yuio/term.py:663-678`, `1007-1024`; plan Target State, S-5, S-8, S-36, S-37; D-4, D-20.
- **Resolution:** One statement in Target State: `_resolve_color_support` reads TERM and COLORTERM for `None` and for `True`, and `NO_COLOR` and `FORCE_COLOR` for `None` only; only the process-terminal functions pass `None`. S-5 and S-37 say a stream constructor never sees `NO_COLOR` or `FORCE_COLOR` and consults TERM and COLORTERM only for `True`, and that `None` is excluded by the annotation and not checked at runtime, which is the package's guard for every keyword. D-20 and D-4 match.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Target State, Surface Delta (S-5, S-8, S-36, S-37)
- **Changed in tech-notes:** —

### F33: Unit 3's interim `get_term()` and `_prompt_io` were fed values typed `Term`, and the "existing overload" it cited does not exist

- **Agent:** han-core:junior-developer (JD2-1)
- **Category:** un-pinned contract
- **Finding:** `get_term_from_stream(ostream, istream=None, /, ...)` is one signature returning `Term`, and `_Output.term` is a `Term`. Unit 3 retypes `Widget.run` and `_PromptIo.term` to `InteractiveTerm` and feeds both from those, so the strict type checkers in its gate fail.
- **Evidence considered:** `yuio/term.py:550`, `585-591`; `yuio/io.py:4874-4907`, `610-618`.
- **Resolution:** Unit 3 gives `get_term_from_stream` two `@overload`s for the duration, `(ostream)` returning `Term` and `(ostream, istream)` returning `InteractiveTerm`, and annotates `_Output.__init__` and `_Output.term` as `InteractiveTerm`; the "existing overload" wording is gone.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Change Units (Unit 3)
- **Changed in tech-notes:** —

### F34: Unit 4 deleted the terminal interrogation while `DefaultTheme(term)` still read the palette from it, and S-8 named two symbols that do not exist

- **Agent:** han-core:junior-developer (JD2-3, JD2-10 item 4)
- **Category:** unhandled failure mode
- **Finding:** S-8's removal list, assigned to Unit 4, included the palette globals and `_interrogate_terminal`, while Unit 4 kept `terminal_theme` on `Term` and `load(term)` reading it. Nothing would have filled the field for one unit, so palette adaptation went dark until Unit 5, unnoticed by the four colour tests, which build terms directly. S-8 also named `_prepare_palette` and `_interactive setting`; the symbols are `_prepare_terminal_theme` and `_explicit_interactive`.
- **Evidence considered:** `yuio/theme.py:1707-1751`; `yuio/term.py:626-637`, `681`, `693-717`; D-35.
- **Resolution:** S-8 names the real symbols and says the palette globals and functions leave with S-4 and S-7 in Unit 5; Unit 4's delta reads "S-8 (colour and interactive policy)" and says today's interrogation stays so `DefaultTheme(term)` keeps adapting; Unit 5's delta gains "S-8 (the palette globals)"; D-17 records it.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Surface Delta (S-8), Change Units (Unit 4, Unit 5)
- **Changed in tech-notes:** —

### F35: The wrappers' `self._width or ctx.width` idiom cannot tell `MISSING` from `None`, so the flip could not be built as written

- **Agent:** han-core:junior-developer (JD2-4); han-core:adversarial-validator (AV2-2)
- **Category:** un-pinned contract
- **Finding:** `Md`, `Rst`, `Wrap` and `Hr` resolve their width with `or`, and `yuio.MISSING` is false like `None`, so both fall through to the context and Unit 2's own `Wrap(msg, width=None)` test fails. D-11's table never stated the site's own resolution, and the two `__rich_repr__` sentinels on `Wrap` and `Hr` still said `None`.
- **Evidence considered:** `yuio/string.py:3639`, `3702`, `3874`, `3894`, `4033`, `4044`; `yuio/__init__.py:62-63` (`_Placeholders.__bool__`, which governs `MISSING`).
- **Resolution:** D-11 gains the row `ctx.width if self._width is MISSING else self._width` for the four wrappers, says the `or` idiom goes and why, and moves the two sentinels to `MISSING`; S-25 carries the same sentence.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Surface Delta (S-25)
- **Changed in tech-notes:** —

### F36: `ReprContext.__init__(width=MISSING)` had no meaning, `with_settings` had no rule, and one existing test builds a bare context

- **Agent:** han-core:junior-developer (JD2-5); han-core:adversarial-validator (AV2-3); han-core:evidence-based-investigator (EI2-1)
- **Category:** un-pinned contract
- **Finding:** S-25 flipped `ReprContext.__init__`'s default to `MISSING` while D-11's rule for it had two branches, so a bare context would evaluate `max(MISSING, 1)` and raise; `with_settings`, `str`, `repr` and `convert` had no row, and `with_settings` clamps with `max(width, 1)`, which raises on `None`. `test_link_no_colors` builds a bare `ReprContext` with no width. `RenderContext.make_repr_context`, which D-11 already had a row for, was missing from S-25's list.
- **Evidence considered:** `yuio/string.py:2260`, `2293`, `2706`, `2733-2736`, `2750-2769`; `yuio/widget.py:1079-1118`; `test/test_string.py:6285-6288`.
- **Resolution:** `ReprContext.__init__` keeps `None`, since a bare context has nothing to inherit from; the inheriting parameters flip, and the list now names `RenderContext.make_repr_context`; D-11 gains a row for `with_settings`, `str`, `repr` and `convert` (`MISSING` keeps, `None` sets unlimited, an `int` clamps at 1, `_print`'s private parameter widens); Unit 2 names `test_link_no_colors`.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Surface Delta (S-25), Change Units (Unit 2)
- **Changed in tech-notes:** —

### F37: `_configure` clearing the channels' themes made a second writer and widened the accepted residual to the whole push

- **Agent:** han-core:junior-developer (JD2-6)
- **Category:** race
- **Finding:** S-11 and D-7 had `_configure` clear the four channels' themes before the push, against the "one writer" statement, and a held channel reference would then render with the base theme for the whole push, including the palette query and `for_term`, not for one attribute write.
- **Evidence considered:** plan Target State and S-11; D-7, D-10, Risks.
- **Resolution:** `_configure` resets only `_themes_adapted`; the push overwrites both attributes; a re-entrant `get_theme()` sees the base theme on the first push and the previous adapted theme on a reconfigure. S-11, S-12, S-14, Target State, Risks, D-7, D-10 and D-28 say so.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Target State, Surface Delta (S-11, S-14), Risks
- **Changed in tech-notes:** —

### F38: `_prompt_io`, `Formatter` and `Handler.emit` could reach a default channel before the push ran

- **Agent:** han-core:junior-developer (JD2-7); han-core:adversarial-validator (AV2-4)
- **Category:** unhandled failure mode
- **Finding:** The push ran only from `setup`, the two module attributes and `_display()`. `_prompt_io` returned the state's channel field directly and `Formatter` and `Handler.emit` were specified in prose only, so a program whose first `yuio.io` call is `ask()` or a log record would render with the base theme, where today `_question_channel()` and `Handler.emit` go through `_output()` and get the adapted one.
- **Evidence considered:** `yuio/io.py:1639-1647`, `3126-3129`, `4853-4855`, `2972-2983`; D-10, D-12, D-14.
- **Resolution:** Every reader of the four channel fields outside the push goes through `_stderr_channel()`, `_stdout_channel()` or the `SuspendOutput` properties, each of which runs the push first; `_prompt_io` runs it; S-33 names the accessor calls; Unit 5 and Unit 6 add first-call tests for `ask()` and a log record.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Target State, Surface Delta (S-13, S-23, S-33), Change Units (Unit 5, Unit 6)
- **Changed in tech-notes:** —

### F39: A display built re-entrantly during the first push kept the base theme forever

- **Agent:** han-core:concurrency-analyst (CA2-1)
- **Category:** race
- **Finding:** The push sets its flag, then the palette query may raise and log under the lock; a `yuio.io.Handler` on that logger prints through the stderr channel, which calls `_display()`, which sees the flag set, returns, and builds the display from the channel's theme, still the base. The outer push then assigns the channels but nothing revisits the display, because reconfiguring lived only in `_configure`.
- **Evidence considered:** `yuio/term.py:709-714` (today's unlock-before-log); D-3, D-6, D-10, D-12; S-21.
- **Resolution:** The push ends by reconfiguring the display it finds; `_configure` no longer calls `reconfigure` itself. Both code blocks show it; Unit 5 adds the test; D-6 and D-10 explain.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Target State, Surface Delta (S-11, S-12), Change Units (Unit 5)
- **Changed in tech-notes:** —

### F40: S-32 and S-37 disagreed about what the widget doctests build

- **Agent:** han-core:junior-developer (JD2-8)
- **Category:** overlap
- **Finding:** S-32 said the three doctests build an `InteractiveTerm`; S-37 and D-36 said they call `get_stdout()`, which would make the docs build depend on TERM, COLORTERM and CI.
- **Evidence considered:** `yuio/widget.py:617`, `868`, `1033`.
- **Resolution:** They build `InteractiveTerm(sys.stdout, sys.stdin)` directly with no colour; S-37 and D-36 say so.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Surface Delta (S-32, S-37)
- **Changed in tech-notes:** —

### F41: S-13 sat whole in Unit 4 while its text needs Unit 5's push

- **Agent:** han-core:junior-developer (JD2-9)
- **Category:** overlap
- **Finding:** Unit 4 listed S-13 unqualified, but S-13's target state is the channels "after `_adapt_themes()`", which arrives in Unit 5.
- **Evidence considered:** plan S-13, Units 4 and 5.
- **Resolution:** Split like S-14: "S-13 (the state's channels and side effects)" in Unit 4, "S-13 (the push)" in Unit 5.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Change Units (Unit 4, Unit 5)
- **Changed in tech-notes:** —

### F43: The usage hint printed with a parse error is a different class from the help renderer, and its `width - 2` would fail on an unlimited width

- **Agent:** han-core:adversarial-validator (AV2-1)
- **Category:** unhandled failure mode
- **Finding:** F22's resolution guarded `_CliFormatter`, but `yuio/cli.py:3761` is in `_ShortUsageFormatter`, built by `_make_usage` and printed with any `ArgumentError`. With stderr redirected its context has no width and `ctx.width - 2` raises, on every invalid invocation, not only `--help`.
- **Evidence considered:** `yuio/cli.py:575`, `626-630`, `3321`, `3716`, `3761`.
- **Resolution:** D-11 gains a row for `_ShortUsageFormatter` passing an unlimited width through; S-25 says so; Unit 2 adds a test for an invalid argument with stderr redirected.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Surface Delta (S-25), Change Units (Unit 2)
- **Changed in tech-notes:** —

### F44: Unit 4 needed an interim writer of `channel.term` that no unit retired

- **Agent:** han-core:adversarial-validator (AV2-5)
- **Category:** two owners
- **Finding:** Unit 4 gives `setup` its colour knob and re-resolves terminals, but the push that writes `channel.term` arrives in Unit 5; nothing said `_configure`'s interim assignment is removed then, leaving two writers.
- **Evidence considered:** plan Units 4 and 5; D-7, D-10.
- **Resolution:** Unit 4 says `_configure` assigns the terminals itself until Unit 5; Unit 5 says the assignment moves into the push, which becomes the one writer; D-17 records it.
- **Resolved by:** evidence
- **Raised in round:** R2
- **Changed in plan:** Change Units (Unit 4, Unit 5)
- **Changed in tech-notes:** —

### F48: The pinned `_prompt_io` and `SuspendOutput` sketches still read the channel fields without the push, and the bypass channels had no accessor

- **Agent:** han-core:junior-developer (JD3-2); han-core:structural-analyst (SA3-1); han-core:adversarial-validator (AV3-1)
- **Category:** un-pinned contract
- **Finding:** Round 2's rule made `_stderr_channel()`, `_stdout_channel()` and the `SuspendOutput` properties the only doors to the channel fields, but D-12's sketches were not updated: `SuspendOutput.stderr` returned `_state().bypass_stderr` and `_prompt_io` read `io_state.stderr_channel.theme` and `io_state.bypass_stderr` directly, after a `_state()` that never adapts. A first `ask()` would render with the base theme, the failure F38 was raised on. The two bypass fields had no accessor at all.
- **Evidence considered:** D-12 sketches; D-6, D-10; F38's resolution.
- **Resolution:** Two more accessors, `_bypass_stderr_channel()` and `_bypass_stdout_channel()`, run the push and back the `SuspendOutput` properties and `_prompt_io`; the forced branch takes its theme from `_stderr_channel().theme`. Target State lists the four doors; D-6 and D-12 show them.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** Target State
- **Changed in tech-notes:** —

### F49: `_display()` must test for a display after the push, or a re-entrant build publishes a second one

- **Agent:** han-core:junior-developer (JD3-1)
- **Category:** race
- **Finding:** With `_display()` running the push and the push able to build a display re-entrantly (F39), the usual check-lock-recheck shape, which today's `_build_output` uses, would test absence before the push and then overwrite the re-entrantly built display: C-14 again.
- **Evidence considered:** `yuio/io.py:608-640`; D-6; F39.
- **Resolution:** S-15 pins the order: take the lock, run the push, then test whether a display exists, with the reason; D-6's sketch comment says the same.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** Surface Delta (S-15)
- **Changed in tech-notes:** —

### F50: Unit 4 needed an interim `reconfigure` call that no unit retired, and S-11 and S-12 were listed whole in Unit 4 though their text is push text

- **Agent:** han-core:junior-developer (JD3-3)
- **Category:** overlap
- **Finding:** Round 2 moved the `reconfigure` call into the push's tail, which arrives in Unit 5, while Unit 4 lands and tests `reconfigure`. Unit 4 said only that `_configure` assigns terminals itself; two callers of `reconfigure` would survive into Unit 5, the F44 shape again.
- **Evidence considered:** plan Units 4 and 5; S-11, S-12; D-7.
- **Resolution:** Unit 4 says `_configure` calls `reconfigure` itself when a display exists; Unit 5 says both the assignment and the call move into the push; S-11 and S-12 are split across the two units; D-17 records it.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** Change Units (Unit 4, Unit 5)
- **Changed in tech-notes:** —

### F51: Every default-channel message now takes the io lock, a cost the plan did not state

- **Agent:** han-core:junior-developer (JD3-4); han-core:concurrency-analyst (CA3-1)
- **Category:** ordering
- **Finding:** The push checks its flag under the lock and every accessor runs it, so every message, log record and `get_theme()` acquires `_IO_LOCK` once, where today's fast path reads a global unlocked, and waits behind the updater's render or a stalled terminal write. The F18 risk bullet scoped the wait to a tty write and to `setup`.
- **Evidence considered:** `yuio/io.py:579`, `610-612`, `3101-3104`, `4967-4987`, `4872`, `5171`.
- **Resolution:** Accepted and recorded under Risks with the bound, and the F18 bullet widened to any default-channel write, log record or `get_theme()`, triggered by `setup` or the first message. An unlocked "pushed" flag was rejected: it would need a memory-ordering argument on the free-threaded build the plan cannot give, for one uncontended reentrant-lock acquisition per message. D-6's "read without the lock" now names `_STATE` only.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** Risks
- **Changed in tech-notes:** —

### F52: The usage hint on a parse error renders its option help through a nested `_CliFormatter`, so it cannot pass an unlimited width through

- **Agent:** han-core:adversarial-validator (AV3-2); han-core:structural-analyst (SA3-2)
- **Category:** edge case
- **Finding:** F43's row said `_CliFormatter` never touches the usage hint. `_ShortUsageFormatter.__colorized_str__` constructs a `_CliFormatter` over the same context inside its `with_settings` block, and that constructor mutates `ctx.width` to at most 80. The hint's own width rule and the nested formatter's disagreed on one object.
- **Evidence considered:** `yuio/cli.py:3334-3337`, `3760-3764`; `yuio/doc.py:197-203`.
- **Resolution:** The hint follows the help rule: `None` is 80 before `w - 2`, so the whole parse-error message wraps as today. S-25, D-11, the Behavior Changes bullet and Unit 2's test say so.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** Surface Delta (S-25), Behavior Changes, Change Units (Unit 2)
- **Changed in tech-notes:** —

### F53: Unit 4's "the interrogation stays" had no call site once `get_term_from_stream` was split

- **Agent:** han-core:adversarial-validator (AV3-3)
- **Category:** unhandled failure mode
- **Finding:** Today the only caller of `_prepare_terminal_theme()` and the only `terminal_theme` stamp are inside `get_term_from_stream`'s body, which Unit 4 replaces; `_process_term` and the two new constructors were not said to call it, so nothing would have filled the field.
- **Evidence considered:** `yuio/term.py:605-638`; `yuio/theme.py:1710`.
- **Resolution:** Unit 4 says the two stream constructors keep the call and the stamp for a tty stream until Unit 5 removes them with S-4.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** Change Units (Unit 4)
- **Changed in tech-notes:** —

### F54: Unit 3's interim overloads omitted the keyword eight live call sites pass

- **Agent:** han-core:adversarial-validator (AV3-4)
- **Category:** un-pinned contract
- **Finding:** The two overloads pinned in F33 had no `allow_env_overrides`, which S-5 removes only in Unit 4, so the calls in `yuio/term.py:551`, `test/conftest.py:327-333`, `test/test_term.py:704,717,728` and `test/test_io.py:2776,8170` would match neither.
- **Evidence considered:** `yuio/term.py:583-589` and the call sites above.
- **Resolution:** Both overloads carry `*, allow_env_overrides=False` until Unit 4; Unit 3 says so.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** Change Units (Unit 3)
- **Changed in tech-notes:** —

### F55: D-11's inner-width row keyed off the context width, not the wrapper's resolved width

- **Agent:** han-core:adversarial-validator (AV3-5)
- **Category:** un-pinned contract
- **Finding:** After F35, `Wrap(msg, width=None)` resolves its own width to `None`, but the untouched "Wrap, Indent" row computed the inner width from `ctx.width`, so on a terminal it would still wrap, against Unit 2's test.
- **Evidence considered:** D-11 rows; `yuio/string.py:3874-3897`.
- **Resolution:** The row keys off the resolved width: the own-width row for `Wrap`, `ctx.width` for `Indent`.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** — (decision log only: D-11)
- **Changed in tech-notes:** —

### F58: S-11 reset the adaptation flag on every `setup` while D-7 reset it only on a change

- **Agent:** han-core:junior-developer (JD3-7)
- **Category:** un-pinned contract
- **Finding:** S-11 said `_configure` resets `_themes_adapted` unconditionally, D-7 said only when `theme` or `color` changed. One re-runs user `for_term` and redraws on every `setup()`, the other does not.
- **Evidence considered:** S-11; D-7; D-10's rationale, which also still described the pre-clear F37 removed.
- **Resolution:** S-11 matches D-7: the flag resets when `theme` or `color` changed, and a `setup` that changes neither leaves channels and display alone; D-10's rationale now says the re-entrant call sees the base theme on the first push and the previous adapted theme on a reconfigure.
- **Resolved by:** evidence
- **Raised in round:** R3
- **Changed in plan:** Surface Delta (S-11)
- **Changed in tech-notes:** —

### F61: `yuio.term` reading `sys.stderr` while `yuio.io` replaces it is the design fault; round 1's fix hid it

- **Agent:** the operator, on reading the round summary
- **Category:** two owners
- **Finding:** "The issue here is that yuio.term uses global stderr streams, but yuio.io mutates them, and they don't coordinate. Unwrapping feels like a crutch that reveals a design mistake." The follow-up rejected `color_support=None` on the constructors as `allow_env_overrides` respelled: "how would it know if it should apply env?"
- **Evidence considered:** `yuio/io.py:803-830`, `5236-5242`; F2; D-4's first-draft alternative.
- **Resolution:** `get_stderr` and `get_stdout` are not added. `yuio.term` never reads `sys.stdout` or `sys.stderr`. One private resolver, `_resolve_color_support(color_support, ostream)`, owns the table and is the only reader of the four environment variables; its two callers, `get_tty` and the io state, are the policy. The stream constructors take a level or a `bool`, `True` meaning plain `ANSI`, and never call it. The io state builds its terminals over the unwrapped streams with the resolver's level. The resolver stays private. Recorded in Target State, S-5, S-6, S-8, S-11, S-36 (now the resolver), S-37, Unit 4, D-4, D-6, D-20, D-22, D-36.
- **Resolved by:** user input
- **Raised in round:** R4
- **Changed in plan:** Target State, Surface Delta (S-5, S-6, S-8, S-11, S-36, S-37), Behavior Changes, Change Units (Unit 4), Open Items, Review History
- **Changed in tech-notes:** —

### F62: `YUIO_FORCE_FULL_TERM_SUPPORT` applied to every stream constructor, not only to the process's terminals

- **Agent:** the operator, on reading the colour decision tree
- **Category:** edge case
- **Finding:** "YUIO_FORCE_FULL_TERM_SUPPORT should only force full support for default streams and tty, not arbitrary get_term_from_stream calls." D-19 had kept the variable inside `get_term_from_stream`, where today's code applies it last to every terminal built.
- **Evidence considered:** `yuio/term.py:622-625`; D-19; the decision-tree diagram, whose final gate applied to every leaf.
- **Resolution:** The variable moves into the resolver, which becomes `_resolve_term_support(color_support, ostream) -> _TermSupport(color_support, is_unicode)`; it wins over the flag, as today, and reaches only the resolver's two callers. The stream constructors gain `is_unicode: bool | None = None` so the forced value can be passed through. The decision tree, the sequence diagram, S-5, S-6, S-8, S-11, S-36, S-37, Behavior Changes, Unit 4, D-4, D-19 and D-20 carry it.
- **Resolved by:** user input
- **Raised in round:** R4
- **Changed in plan:** Target State, Surface Delta (S-5, S-6, S-8, S-11, S-36, S-37), Behavior Changes, Change Units (Unit 4)
- **Changed in tech-notes:** —

## Minor edits

- F25: A channel with no theme still reads the io state for its default; S-17 and the theme property now say so instead of implying independence — han-core:structural-analyst (SA-5) — Surface Delta (S-17)
- F26: `get_tty_size` already defaults its fallback to 80 by 24, so the new call sites omit the argument — han-core:structural-analyst (SA-4) — decision log D-11, D-42
- F27: The colour table's "detected" step answers for CI before reading TERM and COLORTERM; the prose says so — han-core:adversarial-validator (unconfirmed note) — Target State
- F28: `copy()` also carries a colour tree already computed on the source, a cached property in the instance dictionary — han-core:adversarial-validator (unconfirmed note) — Surface Delta (S-28), decision log D-9
- F29: Direct `Term(...)` constructions in the tests number about 35, not 25 — han-core:evidence-based-investigator (EI-1) — Change Units (Unit 3), current-state-findings C-7
- F30: Two `TestSetup` tests pin the constructor callable, not three; both are named — han-core:evidence-based-investigator (EI-2) — Change Units (Unit 5)
- F31: `yuio/term.py`'s `__all__` and `test/test_public_exports.py` join the file lists of the units that add public names — han-core:structural-analyst (SA-9) — Change Units (Unit 4, Unit 5)
- F42: Stale names after round 1: `_make_repr_context` in D-5's reader tally and D-6's reader list, `_setup` in a D-6 field comment, `_prompt_io(state)` in S-23 and D-31, the Review Findings sentence on where the conversion lives, and the unassigned `_build_channel` to `_make_channel` rename, now Unit 3's — han-core:junior-developer (JD2-10) — Surface Delta (S-23), Change Units (Unit 3), Review Findings; decision log D-5, D-6, D-31
- F45: Unit 3's interim `get_term()` builds the output layer and wraps stdio, as `yuio.io.stderr.term` does today; the unit says so and that S-41's no-side-effect contract is Unit 4's — han-core:adversarial-validator (AV2-6) — Change Units (Unit 3)
- F46: `RenderContext.make_repr_context` joins the flipped-default list and `RenderContext.frame` is named as excluded, being a drawing-region size — han-core:evidence-based-investigator (EI2-1) — Surface Delta (S-25); decision log D-11
- F47: The doctest `Term(...)` counted in C-7 is in `test/conftest.py`'s `WidgetChecker` docstring, not the root `conftest.py`; the count of about 35 stands — han-core:evidence-based-investigator (EI2-2) — current-state-findings C-7
- F56: The width bullet in Behavior Changes still said `ReprContext`'s default becomes `MISSING` and omitted `with_settings`, `str`, `repr`, `convert` and `RenderContext.make_repr_context`; rewritten to match S-25 — han-core:junior-developer (JD3-5) — Behavior Changes
- F57: "`_process_term` is the one reader of the environment" survived in Unit 4 and D-36 after F32; both now say it is the only caller that passes `None` — han-core:junior-developer (JD3-6) — Change Units (Unit 4); decision log D-36
- F59: The palette query's own warning, logged while the push holds the lock, renders once with the base theme; named under Risks as a cosmetic residual — han-core:concurrency-analyst (CA3-2) — Risks
- F63: The palette query's timing is stated explicitly: inside `setup()` when `setup` is called, since `_configure` runs the push that reads the palette, and otherwise on the first use of a default destination; re-run only when `setup(color=)` changes the colour — the operator ("at a predictable time") — Surface Delta (S-7, S-11), Target State (sequence diagram); decision log D-3
- F60: Four line ranges in F33, F35, F36 and F38 corrected (`yuio/term.py:585-591`, `yuio/__init__.py:62-63` on `_Placeholders`, `yuio/string.py:2750-2769`, `yuio/io.py:3126-3129`) — han-core:evidence-based-investigator (EI3-1 to EI3-4) — —
