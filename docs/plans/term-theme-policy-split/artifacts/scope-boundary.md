# Scope Boundary: Term, theme and policy split

## Work Item

No ticket or issue exists. The work item is the request the operator typed in
conversation on 2026-09-25, after a review of how `yuio.term.Term`,
`yuio.theme.Theme`, width settings, `TerminalTheme` and message channels
interact. The operator confirmed the boundary in the same conversation.

## Stated Scope

The operator's own words, opening the discussion:

> we need to review architecture, consistency and API coherence of interactions
> between Term, Theme, width settings, TerminalTheme, MessageStream. We have
> several issues here:
>
> 1. Terminal theme is detected for ctty and then used for all Terms, even if
>    those aren't ctty.
> 2. Theme can depend on terminal theme (DefaultTheme adjusts colors), but then
>    the same theme is used with all terminals.
> 3. Theme declares fallback width, which is useful for ctty output. But then the
>    same width is used with all terminals, even if output goes to a file.
> 4. MessageChannel has ignore_suspended, but it only makes sense for TTY
>    channel; maybe we should rethink API for bypassing suspended status (we have
>    to create new instances of _TtyChannel right now)
> 5. Term is strange: sometimes it means "a terminal device", sometimes just a
>    couple of streams, and sometimes we don't even use its input stream. Do we
>    want to keep it this way, or restructure? Maybe factor out base class that
>    only contains ostream?
> 6. Lots of global caching, scanning sys.argv in term.py, the whole setup
>    process feels auto-magical. I feel like --color and --interactive only make
>    sense for ctty / default streams, so maybe their handling should be part of
>    io+app and not term? E.g. app pre-scans them and passes to setup. Btw this
>    is in slight tension with #1, maybe terminal theme is also only relevant to
>    default streams and ctty? Maybe we should move it out from Term and store
>    in io's global vars?

Decisions the operator settled in the follow-up, quoted:

> Default theme needs two inputs, we don't know about other themes. But yes, I
> feel like we're not using theme factory in a proper way: we're creating a
> theme once and re-using it everywhere instead of customizing per channel. What
> if instead of theme factory, we add method `Theme.for_term(Term, TerminalTheme
> | None)`, which returns `self` by default?

> Honestly, I'm itching to delete fallback_width and allow unlimited width which
> simply disables wrapping. Hr() will have to fall back to 80, but I feel like
> it's a lesser evil, and fallback_width is a huge YAGNI.

> [SuspendOutput's `__enter__`] Should return both stdout/err. Maybe `with
> SuspendInput() as o: o.stderr.info()`?

> [whether setup() without app still scans sys.argv] No

> [MessageChannel ctor] Or maybe it should accept Term, with class method as
> sugar over MessageChannel(get_term_for_stream(s), **kwargs)

> [yuio.dbg] Yes, but also it should be resilient for bugs inside yuio so it can
> be used for self-reporting

The ten-point summary handed to this skill as its argument restates these and
is the working statement of scope. Verbatim:

> 1. Split Term into a base with ostream, ostream_is_tty, color_support,
>    is_unicode, and an InteractiveTerm subclass adding istream, istream_is_tty,
>    is_tty, can_run_widgets. Drop the _ClosedIO istream substitute and
>    Term.make_dummy. ostream_is_tty/istream_is_tty become plain isatty facts;
>    the "not in CI" policy moves to the one place that acts on it (deciding
>    whether tasks are drawn).
> 2. Remove terminal_theme from Term. yuio.term keeps TerminalTheme and an
>    uncached query function; yuio.io queries it once for the primary
>    destination, only when that destination is the same device as the
>    controlling tty.
> 3. Replace the theme factory (Callable[[Term], Theme]) with
>    Theme.for_term(term, terminal_theme) -> Self, default returns self. The
>    metaclass wraps for_term like __init__ so _set_color_if_not_overridden
>    works inside it; Theme gets a copy() that duplicates the dicts and drops
>    the color cache. DefaultTheme adapts in for_term. Channels cache the
>    adapted theme per term and recompute when term is reassigned. Also remove
>    DefaultTheme(term) constructor argument.
> 4. Delete Theme.fallback_width (and its theme-JSON field). ReprContext.width
>    becomes int | None where None means no wrapping; Hr falls back to 80;
>    widgets keep a constant 80x24 fallback since they only run on a tty. Audit
>    every consumer doing arithmetic on width (log task pane etc). Also drop the
>    "or supports_colors" half of the width-measurement condition in
>    yuio.io._make_repr_context.
> 5. Remove ignore_suspended from MessageChannelBase, MessageChannel, raw() and
>    module-level raw(). Keep one private bypass flag on _TtyChannel; cache the
>    two bypass channels on _Output. SuspendOutput stops being a channel:
>    __enter__ returns an object with .stderr and .stdout bypass channels
>    (`with SuspendOutput() as o: o.stderr.info(...)`). _print hooks lose the
>    parameter.
> 6. Move all policy out of yuio.term into yuio.io: no sys.argv scanning in
>    yuio.term at all, and none in yuio.io either; yuio.app pre-scans
>    --color/--interactive and passes them to setup(color=..., interactive=...).
>    yuio.term keeps detect_ci, detect_color_support_from_env, cached tty
>    stream handles, and get_term_from_stream(ostream, istream=None, *,
>    color_support=None) with no side effects beyond opening the tty. Env vars
>    (FORCE_COLOR, NO_COLOR, ...) are resolved by io's setup, once. yuio.io
>    keeps a setup record (primary term, policy, terminal theme, theme, default
>    width) that can exist without building the task display or wrapping
>    stdio.
> 7. Building a MessageChannel or calling get_theme() must not build the
>    output layer or wrap stdio: _make_repr_context reads the setup record
>    instead of _output().
> 8. MessageChannel takes a Term; add a classmethod that builds one over a raw
>    stream via get_term_from_stream.
> 9. Logging Formatter/Handler follow the same rules for term and width as
>    channels.
> 10. yuio.dbg follows the moved policy and must stay usable when the io layer
>     is broken (defensive reads, raw stream fallback).

The summary was written by the planning assistant from the conversation and
handed to the skill; the operator confirmed it as the boundary in the
confirmation turn. One later answer, recorded in decision D-7 of the decision
log, settled how `setup` treats settings given after first use:

> I'd say re-apply: app.run just calls setup and passes it inferred settings,
> and setup always overrides previous configuration if one was provided:
> setup(color=None) -> autodetect; setup(color=<explicit>) -> set color support
> explicitly; setup() -> use previous value; autodetect one if there is no
> previous value known. Same with interactive

After the review round the operator revised the terminal constructors (decisions
D-36, D-37 and the rewritten D-3 and D-4). Verbatim:

> [get_term_from_stream builds either] I'd split, why overload one function?

> What if we keep things relevant to terminal on Term, even if it's inferred
> from env, but then we add get_stderr/get_stdin (which are similar to get_tty)
> that know about env, and keep get_term_for_stream for file streams that don't
> depend on env?

> Why get_stdout returns Term and not InteractiveTerm? I get it that we don't
> use interactive capabilities on stdout term, but returning InteractiveTerm
> here is cheap and keeps symmetry

> What about split terminal, do we want to check for it in
> get_interactive_term_from_stream?

> Not sure about is_tty field, feels like it carries too much invariants: both
> streams should be ttys pointing to the same device...

> Agreed, make it public and fold everything into the plan

The second quote revises point 6 of the summary: the colour environment
variables are read by the process-terminal functions in `yuio.term`, per call,
and `setup` passes only the flag.

## Stated Exclusions

None stated.

## Operator-Stated Scope

The area confirmed by the operator: `yuio/term.py`, `yuio/io.py`,
`yuio/theme.py`, `yuio/app.py`, `yuio/widget.py`, `yuio/string.py`,
`yuio/dbg.py`, the tests and conftest fixtures, plus the documentation and
example code that prescribe the APIs being removed:
`docs/source/by_example/themes.rst`, `docs/source/cookbook/print_to_file.rst`,
`examples/docs/themes_dynamic_colors.py`, and the agent skill references under
`.agents/skills/yuio/references/`.

Files outside that list that the change touches as a necessity of it, each
named by the finding that requires it: `yuio/cli.py`, `yuio/doc.py` and
`yuio/ext/sphinx/autodoc.py` (width arithmetic, C-16), `yuio/scripts/showkey.py`
and `examples/widgets/*.py` (they take a terminal for widgets, C-31),
`examples/docs/*.py` (they assign a theme class or use `SuspendOutput` as a
channel, C-28), the root `conftest.py` (it installs the same globals the test
conftest does, C-27), and `test/regression_data/` only as a check that it does
not change.

## Direction of Travel

Answered. These are being replaced or removed, not migrated alongside:

- The theme constructor callable `Callable[[Term], Theme]` accepted by
  `yuio.io.setup` and `yuio.app.App.theme` is replaced by `Theme.for_term`.
- `Theme.fallback_width` is deleted, including the theme JSON field.
- `ignore_suspended` is removed from the public channel API.
- `Term.terminal_theme` and `Term.make_dummy` are removed.
- `sys.argv` scanning leaves `yuio.term`; `yuio.app` is the only reader of
  `--color` and `--interactive`.

The operator said "ignore recorded decisions": the two earlier plan documents
`docs/plans/term-object-model.md` and `docs/plans/interactive-run-detection.md`
are superseded where they conflict with the decisions above. Specifically, the
"no `setup(interactive=)`, pre-scan like `--color`" rule and the "keep
`terminal_theme` per term, cache for the controlling terminal" conclusion no
longer bind.

## Visual Material Received

None received

## Record Provenance

Established by `han-planning:plan-a-change` on 2026-09-25 from the operator's
conversation. Not inherited.
