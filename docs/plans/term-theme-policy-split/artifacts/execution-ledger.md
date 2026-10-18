# SDD ledger — plan: docs/plans/term-theme-policy-split/implementation-plan.md

Spec: docs/plans/term-theme-policy-split/change-plan.md (binding authority).
Models: implementers and task reviewers on opus (partner's instruction); final whole-branch review on fable.
Branch: feat/term-theme-policy-split off main (46c1ece), in place.

Ruling: work on a branch in the main checkout, no separate worktree — the partner approved the plan whose Task 0 is `git checkout -b feat/term-theme-policy-split main`, and tox/uv envs would need rebuilding in a worktree — costs: the partner's checkout changes under them while the run lasts.

## Pre-flight scan

| Pair / task | Produces vs consumes | Found |
| --- | --- | --- |
| T1 → T2 | T1 leaves `SuspendOutput._print(msg, ctx)` interim; T2 replaces the class | consistent |
| T1 → T5 | T1 `_default_width()` (tty or supports_colors → measured with theme fallback); T5 rewrites to tty-only, fallback 80 | consistent, sequential |
| T1 → T10 | T1 `make_repr_context` reads `_output().theme`; T10 replaces with `self.theme` property | consistent |
| T2 → T11 | T2 `_bypass_twin`, `_bypass_*_channel()` over globals; T11 moves storage onto `_IoState` and reuses `_bypass_twin` | consistent |
| T3 → T4 | cherry-pick guards the wrapper loop T4 touches (`wrap(None)` → `sys.maxsize`) | consistent |
| T4 → T5 | T4 wrappers accept `None`; T5 channels produce `None` for non-terminals | consistent |
| T5 tests `install_output(Term(stdout, _MockedIStream()))` | T6 later removes `Term.istream`; T7 rewrites those sites | T7 must rewrite the T5 tests too — noted in T7's grep rule |
| T6 → T7 | T6 overloads return `InteractiveTerm`; T7 consumers typed | consistent |
| T7 `_prompt_io` over `_output().term` → T11 over the state → T13 adds theme | consistent, sequential |
| T8 → T11 | T8 `_resolve_term_support`, `get_interactive_term_from_streams`; T11 `_make_terms` consumes both | consistent |
| T8 leaves suite red (io.py calls removed names) until T11 | intentional, stated in Unit 4 header | ruled acceptable: T8/T9/T10 run only their own test files |
| T9 → T11 | T9 `App.run` calls `setup(color=, interactive=)` which exists after T11 | intentional red, stated |
| T10 → T11 | T10 `theme` property falls back to `_output().theme`; T11 to `_state().theme` | consistent |
| T11 → T13 | T11 `_configure` does interim term assignment + reconfigure; T13 moves both into `_adapt_themes` | consistent, stated |
| T11 → T12 | T11 `_load_theme(theme, term)`; T12 drops the term | consistent |
| T12 → T13 | T12 `for_term`/`copy`/`query_terminal_palette`; T13 `_adapt_themes`/`_palette` consume | consistent |
| T13 → T14 | `_stderr_channel()` runs the push; T14 `Handler.emit` relies on it | consistent |
| T13 → T15 | `_IoState._palette()` used by dbg | consistent |
| Rubric check: tests asserting nothing | none found after the plan self-review (the `or True` line was removed) | clean |
| Rubric check: verbatim duplication mandated | T1 `MessageChannelBase.make_repr_context` and `MessageChannel.make_repr_context` share ~4 lines until T10 collapses them | accepted as interim |

Ruling: Tasks 8, 9 and 10 are reviewed against their own test files only; the whole-suite gate for Unit 4 is Task 11's — the plan states this in the Unit 4 header — costs: a defect in T8/T9 surfaces one task later.

## Progress
Task 1: dispatched (BASE 46c1ece, implementer opus)
Task 1: implementer DONE_WITH_CONCERNS (commit 826e6f4). Ruling: accept `_default_width(self, theme)` taking the theme the context will carry instead of reading `_output().theme` — a channel's own `theme=` must decide its fallback width, as the deleted `_make_repr_context` did; Task 5 deletes `fallback_width` and the parameter with it — costs: nothing if wrong beyond one signature in an interim state. Concerns 2–4 (SuspendOutput docstring, skill refs, renamed near-duplicate test) are Task 2's scope.
Task 1: review — spec ✅, Important #1 (plan-mandated): `_LogTaskChannel.make_repr_context` forwards to the stderr channel's context, so its own `term` no longer affects formatting, contradicting the `MessageChannelBase.term` docstring. Ruling: keep the forwarding (a channel that prints through another formats with that channel's terminal and theme; after Unit 5 that is the adapted theme the log pane must match) and amend the `term` docstring to say so — costs: a user who reassigns `LogTask.channel.term` expecting reformatting is told so by the docstring rather than served; no in-tree caller does.
Task 1: minor (deferred): `_DisplayChannel._print` reads `ctx.term` while `MessageChannel._print` reads `self.term` (io.py:3054 vs 3028) — state the rule in the `term` docstring once Task 2 lands.
Task 1: minor (deferred): `test_a_module_level_raw_takes_no_bypass_or_context` lacks `match=` on its two `pytest.raises(TypeError)`.
Task 1: minor (deferred): `test_a_channel_width_formats_a_message_without_redirecting_it` name no longer matches its body.
Task 1: minor (deferred): comment at test_io.py:8576 describes a mechanism absent until Task 2.
Task 1: minor (deferred): test_io.py:8567 duplicates :8606 until Task 2 differentiates them.
Task 1: minor (deferred): `_DisplayChannel.__init__(**kwargs: Any)` erases the typed keyword surface (private class).
Task 1: minor (deferred): `_default_width` missing from the `MessageChannelBase` protected-members dropdown.
Task 1: fix round 1/5 (1 addressed per implementer, 0 open — `term` docstring amended; commits 826e6f4..d151fec); re-review dispatched (sonnet)
Task 1: complete (commits 46c1ece..d151fec, review clean after fix round 1)
Task 2: dispatched (BASE d151fec, implementer opus)
Task 2: implementer DONE_WITH_CONCERNS (commit 85bebe2, full gate green). Ruling: every implementer stages by file name, never `git add -A`, because `docs/plans/term-theme-policy-split/` and `docs/plans/io-devices-and-channels/artifacts/*` are the partner's untracked documents and must not be swept into feature commits — costs: none. Ruling: adding the two bypass globals to both conftests (not listed in the brief) is a necessity of the fixture that installs the channel globals; accepted — costs: none, Task 11 replaces those fixtures.
Task 2: review — spec ❌ (changelog migration guide still describes SuspendOutput as a MessageChannelBase and offers the removed `ctx=`; table lacks rows for `SuspendOutput().info` → `.stderr.info` and `ignore_suspended`). Fix round 1 dispatched to the implementer.
Task 2: minor (deferred): io-output.md:301 still says `make_repr_context` is "not an override hook" while :295 says it is the override point.
Task 2: minor (deferred): `_bypass_twin` snapshots `channel.term` at build; reassigning `yuio.io.stderr.term` desynchronises the twin (Task 11's state-owned storage is where this resolves).
Task 2: minor (deferred): `SuspendOutput.resume` sets `_resumed` before `_output().resume()`; a raising replay leaves the pause held (brief-mandated order; docstring promises replay never raises).
Task 2: minor (deferred): `o.stdout` bypass path is asserted only by `term` identity.
Task 2: minor (deferred): docstring says "task display" where neighbouring prose says "output layer".
Task 2: fix round 1/5 (2 addressed per implementer, 0 open — migration guide rows and prose; commits 85bebe2..6748a9a); re-review dispatched (sonnet)
Task 2: complete (commits d151fec..6748a9a, review clean after fix round 1)
Ruling: Tasks 3 and 4 go to one implementer dispatch (two commits, one review) — Task 3 is a mechanical cherry-pick whose only consumer is Task 4 — costs: a slightly larger review package.
Task 3+4: dispatched (BASE 6748a9a, implementer opus)
Task 3+4: implementer DONE_WITH_CONCERNS (commits f519dbf, 98a9dc9). Interim red (2 io failures, 4 pyright errors at Task 5's listed sites) is the plan's stated Unit 2 sequencing. Ruling: `yuio/parse.py:6128` `_CodeRenderer.__colorized_str__` does `ctx.width - 2` and no brief lists it — Task 5 owns it; when `ctx.width is None` the renderer skips its truncation and renders the whole snippet (the ellipsis logic exists only to fit a width) — costs: an unbounded code line in an error message printed to a file, which is the unit's stated behaviour. Accepted deviations: cherry-pick kept only the imports this branch uses (ruff F401); `Hr._width` annotated explicitly for pyright.
Task 3+4: review clean (spec ✅, quality approved).
Task 3+4: minor (deferred): `Hr(width=0)` now renders "" where it rendered 80 columns; no clamp or test pins width 0 (string.py:4068).
Task 3+4: minor (deferred): no test pins `ReprContext(...)` default width being None (`test_a_bare_context_has_no_width` passes `None` explicitly).
Task 3+4: minor (deferred): `test_indent_under_unlimited_width_does_not_wrap` renders a plain str, so it tests indenting rather than propagation.
Task 3+4: minor (deferred): MISSING/None matrix gaps: no `Rst` unlimited case, no explicit-None `Md`/`Rst` case.
Task 3+4: minor (deferred): cherry-picked fixture docstring carries rationale (CLAUDE.md rule 1); guard comment's third sentence explains why (rule 3).
Task 3+4: minor (deferred): `wrap` docstring "None to only break on newlines" holds only with preserve_newlines=True; `ReprContext` class docstring does not say what a ruler does under None.
Task 3+4: complete (commits 6748a9a..98a9dc9, review clean)
Task 5: dispatched (BASE 98a9dc9, implementer opus)
Task 5: implementer DONE_WITH_CONCERNS (commit 7b6bc2e, full gate green). Note for the partner: the implementer deleted the git-ignored `docs/build` Sphinx cache; the next `poe doc` is a cold build. Accepted deviations: test_app tests use plain `io.StringIO` destinations and a module-level config (the mocked streams report isatty True; a `<locals>` function's `:param:` docs never reach Option.help); `TestStringConversion` themes differ by an `hr` decoration; one out-of-brief test (`TestChannelWidth::test_a_file_backed_channel_does_not_follow_the_controlling_terminal`) had its assertion rewritten because it pinned the "measure any colour-capable stream" rule the spec removes.
Task 5: review clean (spec ✅, quality approved). ⚠️ resolved by the controller: the "1 warning" in poe test is the pre-existing `test_doc.py::test_code_block_unknown_syntax` YuioWarning (present on main); `poe doc` was run before the cache deletion and the next unit gate re-runs it.
Task 5: minor (deferred): `test_a_stale_fallback_width_key_is_ignored` does not assert silence (no `ThemeWarning`).
Task 5: minor (deferred): `_CodeRenderer` fit-to-width logic is now nested three levels; a `_fit(...)` helper would restore readability.
Task 5: minor (deferred): `MessageChannel.make_repr_context` docstring says "wasn't given a width" where `MISSING` is now the distinct case.
Task 5: minor (deferred): stray comment placement at test_io.py:8181; `SKILLS_PLAN.md:253` (stale WIP doc) still names `fallback_width`.
Task 5: complete (commits 98a9dc9..7b6bc2e, review clean)
Task 6: dispatched (BASE 7b6bc2e, implementer opus)
Task 6: implementer DONE_WITH_CONCERNS (commit 7422597; gate = test_term + test_public_exports green; 91 failures elsewhere are Task 7's). Accepted deviations: `make_term`/`term` in test/conftest.py already moved to `InteractiveTerm(is_same_device=True)` (the autouse fixture needed it); brief tests corrected — two opens of one path are one device, so the "different" case uses two files; `mock_term_io` clears os.environ, so the CI marker goes through its `env=`.
Task 6: review clean (spec ✅, quality approved).
Task 6: minor (deferred): `test_a_plain_term_has_no_input_side` omits `is_same_device`; no test asserts `type(get_term_from_stream(s)) is Term`; CI test asserts only `ostream_is_tty`.
Task 6: minor (deferred): `_same_device` now runs over caller streams; a stream with `isatty()` True but no `fileno()` yields `is_tty=False` (intended, conservative).
Task 6: minor (deferred): `_same_device` computed twice per `get_tty()`; `Term` docstring repeats a module-docstring line; `rc` fixture annotation still `Term` (Task 7).
Task 6: complete (commits 7b6bc2e..7422597, review clean)
Task 7: dispatched (BASE 7422597, implementer opus)
Task 7: implementer DONE_WITH_CONCERNS (commit 8040d8f, full gate + job-control classes green). Ruling: `_default_width` measuring a real pty under CI is the spec's intent (S-1: the tty flag is a device fact; D-5 applies the CI rule only where tasks are drawn) — costs: none observable on CI pipes. Accepted: two skill-doc sentences made false by Unit 3 fixed beyond the brief; `TestUnlimitedWidth` dropped its unused `istream` parameter.
Task 7: review clean (spec ✅, quality approved).
Task 7: minor (deferred): `get_term()` docstring omits the implicit-setup side effect (interim; Task 11 changes the contract).
Task 7: minor (deferred): io-output.md `detect_ci()` lead-in count ("five") is stale.
Task 7: minor (deferred): changelog line "tasks and prompts still behave as before" overstates the `--interactive`-in-CI corner (the spec lists it as a behaviour change; a clause should say so).
Task 7: minor (deferred): no direct unit test of the `_prompt_io` FORCED invariant (covered end-to-end by the job-control classes).
Task 7: complete (commits 7422597..8040d8f, review clean)
Task 8: dispatched (BASE 8040d8f, implementer opus)
Task 8: implementer DONE_WITH_CONCERNS (commit cfc6037; gate test_term green; rest red per the Unit 4 sequencing). Accepted: minimal test/conftest.py edits so the autouse fixture runs; `TestPublicationOrder` expected set updated; `_LOCK` comment corrected. `yuio/dbg.py:321-322` reads removed globals — Task 11's brief already replaces those two lines.
Task 8: review clean (spec ✅, quality approved).
Task 8: minor (deferred): resolver comment "Always enable VT processing" is no longer true on the None/non-tty early return (term.py:702).
Task 8: minor (deferred): `get_term_from_stream` docstring "Nothing is read from the environment" is inaccurate while the interim `_prepare_terminal_theme` path exists (Task 12 removes it).
Task 8: minor (deferred): `get_tty(color_support=False)` still triggers the interim palette query (Task 12 removes `_interrogate_terminal`).
Task 8: minor (deferred): no test for the Windows VT raise branch of the resolver (pre-existing gap); `_as_color_support` rejection tested only for None; `mock_term_io`'s `args=` is dead until Task 9 reuses it.
Task 8: complete (commits 8040d8f..cfc6037, review clean)
Ruling: Tasks 9 and 10 go to one implementer dispatch (two commits, one review) — they touch disjoint files (`yuio/app.py` vs the channel constructor in `yuio/io.py`) and each is small — costs: one larger review package.
Task 9+10: dispatched (BASE cfc6037, implementer opus)
Task 9+10: implementer DONE_WITH_CONCERNS (commits 8837a01, b71f57e; gates green as the briefs predict; rest red until Task 11). Ruling: the explicit `isinstance(term, Term)` guard in `MessageChannelBase.__init__` is accepted — the spec (S-19) promises `MessageChannel(stream)` raises `TypeError`, and a duck-typed stream would otherwise fail later with a confusing AttributeError — costs: one isinstance per channel construction. Root conftest and the file-header hook are Task 11's interim.
Task 9+10: review clean (spec ✅, quality approved). ⚠️ resolved: env/flag precedence rows live in Task 8's resolver table tests (NO_COLOR+True, FORCE_COLOR+False, NO_COLOR+level) and Task 11 adds `test_the_environment_and_the_flag_combine_as_before`.
Task 9+10: minor (carried into Task 11): CHANGELOG.md:62-72 unreleased entry still says MessageChannel takes a stream and mentions `allow_env_overrides=True`.
Task 9+10: minor (deferred): `test_forced_color_reaches_a_non_terminal_that_opted_in` name no longer matches (env not load-bearing); stray `f` prefix in the TypeError message (io.py:2511); `_ScannedSetting` alias vs `yuio.color.ColorSupport` spelling in app.py; base `:param term:` does not mention the TypeError.
Task 9+10: complete (commits cfc6037..b71f57e, review clean)
Task 11: dispatched (BASE b71f57e, implementer opus)
Task 11: implementer DONE_WITH_CONCERNS (commit f01df0d, full gate + job-control green). Reported deviations: fixture-level `sys.stderr` monkeypatching undone by pytest's capture reinstall (redirects moved into test bodies); `tty_color` moved from `setup_io` to `_SeparateDestinations`; job-control snippets call `setup(interactive=True)` instead of setting argv; `App.run` calls `setup` twice as an interim when a theme is set. Review dispatched.
Task 11: review — code ✅; Important #1: CHANGELOG.md unreleased entries at ~150-159 and migration prose ~676-690 still say streams are wrapped on first touch, and ~245 says `interactive()` is resolved once per process; all three contradict the new entry. Fix round 1 dispatched.
Task 11: minor (deferred): `test_forced_color_reaches_a_redirected_standard_stream` skipped the brief's `color=True` (harmless, env-driven; undocumented deviation).
Task 11: minor (deferred): fixture `state.color` (None) no longer describes the fixture terminals (ANSI_TRUE); deliberate decoupling deserves a comment.
Task 11: minor (deferred): teardown wrap-leak guard now checks only the fixture's own display; `_install_run` displays are never stopped.
Task 11: minor (deferred): exit-time stream restoration registers only when the refresh thread starts; a display with bg updates off that wraps and never writes stays wrapped at shutdown (test-only configuration today).
Task 11: minor (deferred): changelog line "only printing through the task display or calling setup wraps" — printing does not wrap (plan-mandated text).
Task 11: minor (carried to Task 13): interim double `setup` in App.run leaves a built display and wrapped streams when a class/callable theme raises.
Task 11: minor (deferred): `setup` docstring says colours re-resolve "over those same streams" but `_make_terms` re-reads live `sys.*` when unwrapped.
Task 11: minor (pre-existing): `_state()` → `load` → Handler → `_display()` → `_state()` recursion shape (same as the old `_build_output`).
Task 11: fix round 1/5 (1 addressed per implementer, 0 open — release notes rewritten; commits f01df0d..c47ee87); re-review dispatched (sonnet)
Task 11: fix round 1/5 re-review: 1 addressed, 1 open — sibling "decided once per process" at CHANGELOG.md:118; out-of-scope: raw-stream `MessageChannel(open(...))` examples at CHANGELOG.md:111 and :507. Fix round 2 dispatched with all three.
Task 11: fix round 2/5 (3 addressed per implementer, 0 open; commits c47ee87..350bfe2); re-review dispatched (sonnet)
Task 11: fix round 2/5 re-review: all addressed. minor (deferred): CHANGELOG.md:111 example dropped the `yuio.io.` qualifier its siblings keep.
Task 11: complete (commits b71f57e..350bfe2, review clean after 2 fix rounds)
Task 12: dispatched (BASE 350bfe2, implementer opus)
Task 12: implementer DONE_WITH_CONCERNS (commit b7513fe, full gate green). Accepted deviations: `App.theme` callable arm narrowed to `Callable[[], Theme]` at five sites (interim, Task 13 collapses to `Theme | None`); three examples fixed early (`themes_dynamic_colors.py` already carries the `for_term` body); `Theme.copy()` uses `vars(theme)`.
Task 12: review clean (spec ✅, quality approved).
Task 12: minor (deferred): `__get_color` writes a recursion sentinel into the now-shared cache; under `-W error` on a recursive theme the sentinels survive in the source (spec's cut list already accepts the sentinel race; blast radius widened by sharing).
Task 12: minor (deferred): `check()` restores `self.__get_color` as a bound method into the instance dict, which `copy()` carries bound to the source.
Task 12: minor (carried to Task 13): `_set_if_not_overridden` error message still says "outside of __init__"; themes.rst:104 says DefaultTheme takes a Term in its constructor while the included example now overrides for_term.
Task 12: minor (deferred): four of five `query_terminal_palette` guards untested; the query no longer runs under `_LOCK` (the io push holds `_IO_LOCK`).
Task 12: complete (commits 350bfe2..b7513fe, review clean)
Task 13: dispatched (BASE b7513fe, implementer opus)
Task 13: implementer DONE_WITH_CONCERNS (commit 458631b, full gate + job-control green). Deviations: `test_a_for_term_that_raises_propagates_every_time` wraps the `_configure` call too (it now runs the push); PT018 split; two test fixtures pre-run the push because they instrument `display.rc` before the first io call. Ruling: a `for_term` that raises after a colour change leaving channels on the old terminal until a later push succeeds is the spec's design (D-28: errors propagate every time; the push is the only writer) — costs: an inconsistent `get_term()` vs channel terminal while a user's theme is broken. Extras: three channel docstrings and one older changelog entry that said "falls back to get_theme()"/"never opens the terminal" corrected.
Task 13: review clean (spec ✅, quality approved).
Task 13: minor (deferred): `test_two_threads_touching_the_channels_both_see_adapted_themes` passes even without the lock (channels already adapted before the flag reset); nulling the channel themes would make it discriminate.
Task 13: minor (deferred): `test_a_question_that_is_the_first_call_renders_with_the_adapted_theme` asserts through `yuio.io.stderr`, which runs the push itself.
Task 13: minor (deferred): no test pins `_display()`'s push-before-absence-check clause on its own; no test pins that a failed palette query is memoised.
Task 13: minor (deferred): "every setup adapts"/"once per setup" in io.py docstring, changelog and theming.md overstate — the push re-runs only when theme or colour changed.
Task 13: minor (deferred): `test_a_user_channel_never_adapts` first assertion vacuous; `Marking.calls` is shared class state.
Task 13: note: under `prog 2>log --interactive` the forced tty prompt uses the theme adapted for the file (as the spec specifies).
Task 13: complete (commits b7513fe..458631b, review clean)
Ruling: Tasks 14 and 15 go to one implementer dispatch (two commits, one review) — disjoint files (`Handler.emit` in io.py; `yuio/dbg.py`) and each is small — costs: none.
Task 14+15: dispatched (BASE 458631b, implementer opus)
Task 14+15: implementer DONE_WITH_CONCERNS (commits 2d8dab9, f331777; both unit gates green; poe test-all green on 3.10-3.14 + 3.14t). Accepted: the dbg guards nest inside the io-state guard (pyright reportUnnecessaryComparison); a seventh 💥 changelog entry for Unit 7 added; three out-of-brief doc fixes (old Handler/pause rule, dbg.rst sample). Ruling: the plan's "sys.argv only in yuio.app" invariant is satisfied in substance — `yuio/cli.py` (parser default argv) and `yuio/complete.py` (prog name) read it as they did on main; the spec's rule concerns the colour/interactive flags — costs: none.
Task 14+15: review clean (spec ✅, quality approved).
Task 14+15: minor (deferred): Handler docstring says records follow stderr's "width" (records are not wrapped); records are not gated by `stderr.enabled`; one extra terminal-size ioctl per record (make_repr_context in emit); `interactive` reported under the `colors` guard; borderline comment at dbg.py:308; io-tasks.md paragraph not re-flowed; first-call log test does not attribute to emit; no test of an inner dbg group failing; changelog entry omits `same device`/`unicode`.
Task 14+15: complete (commits 458631b..f331777, review clean)
All 15 tasks complete. Final whole-branch review dispatched (fable) over 46c1ece..f331777.
Final review (fable): ready with fixes. Important: (1) `_configure`'s colour change re-resolves over live `orig_stderr()/orig_stdout()` instead of the captured streams (contradicts S-11/S-12 and the setup docstring; ledger Task 11 wrongly deferred it as a docstring issue — Ruling: the reviewer is right, the code is wrong; fix by re-resolving over `state.stderr_term.ostream`/`state.stdout_term.ostream`); (2) CHANGELOG.md:249 still says yuio.term scans the command line, :496 migration row describes the Unit 4 interim; (3) CHANGELOG.md:182 hides the `--interactive`-in-CI behaviour change; (4) the two-threads test is vacuous. Must-fix from ledger: "once per setup" wording (io.py, CHANGELOG.md:26, theming.md). Fix wave dispatched (opus), FIX_BASE f331777.
Final fix wave: commit 7c2a423, gate green. Ruling: item 5's changelog sentence split — adaptation "when the theme or the colour setting changes", palette query "when the color setting changes" — accepted; the memo is cleared only on a colour change — costs: none. Scoped re-review dispatched (opus).
Final fix wave re-review: all addressed. Residual minors (deferred): `setup` docstring's palette clause un-split (theme-only setup does not re-query); changelog widget claim needs "where CI reports colour"; `_make_terms` reads `sys.stdin` live (pre-existing; no orig_stdin).
Branch complete: 46c1ece..7c2a423, 20 commits, final review clean after one fix wave.
