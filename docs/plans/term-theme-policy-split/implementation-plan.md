# Term, Theme and Policy Split Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split `yuio.term`, `yuio.io`, `yuio.theme` and `yuio.app` so that device facts, process policy and theme adaptation each live at one scope: terminals describe devices, the io state owns colour and interactivity policy plus the default destinations, the app reads the command line, themes adapt per destination through `Theme.for_term`, width belongs to the destination, and the suspension bypass is private.

**Architecture:** Seven change units land in order, each green on the full gate before the next starts. Units 1 and 2 remove the public bypass API and make width per-destination. Unit 3 splits `Term` into `Term` and `InteractiveTerm`. Unit 4 introduces the private `_IoState` that owns the two default terminals, the four default channels, the task display and the settings, and moves argv scanning to `yuio.app`. Unit 5 moves the terminal palette off `Term` and adapts themes through one push from the state. Units 6 and 7 route log records and the bug report through the state.

**Tech Stack:** Python 3.10–3.14, `typing-extensions` only at runtime; pytest + Sybil (docs and examples execute as tests) + pytest-regressions; pyright (strict), ty, pyrefly; ruff; poethepoet; tox + tox-uv; Sphinx.

**Spec:** `docs/plans/term-theme-policy-split/change-plan.md` (surface delta S-1…S-41, units 1–7, contracts pinned in Target State). Decisions: `docs/plans/term-theme-policy-split/artifacts/change-decision-log.md`. Current-state evidence: `docs/plans/term-theme-policy-split/artifacts/current-state-findings.md`.

## Global Constraints

- Python `>=3.10`; tested 3.10–3.14 including the free-threaded `3.14t` first in the tox matrix. Dataclass `slots=True` subclassing re-declares inherited slots on 3.10; accepted.
- Runtime dependency: `typing-extensions` only. Import `typing_extensions as _t` under `TYPE_CHECKING`, `from yuio import _typing as _t` otherwise, as every module does.
- Every unit lands with `poe test`, `poe lint`, `poe type` (pyright strict, ty, pyrefly) and `poe doc` green (spec D-33). Sybil runs every `docs/source/**/*.rst` and `examples/**/*.py`, so stale docs fail the suite.
- Every unit adds its own `💥` entry to `CHANGELOG.md` under `## [Unreleased]`, written around what a user observes (D-26, D-27).
- `yuio.term` never reads `sys.stdout` or `sys.stderr` after Unit 4; `_resolve_term_support` is private and is the only reader of `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR`, `TERM`, `COLORTERM` and `YUIO_FORCE_FULL_TERM_SUPPORT`, with exactly two callers: `get_tty` and the io state (S-36).
- No module other than `yuio.app` reads `sys.argv` (S-9).
- `yuio/io.py` keeps exactly three module-level mutable names after Unit 4: `_IO_LOCK`, `_STATE`, `_CURRENT_TASK` (S-38).
- Width contract: `None` = no wrapping, `MISSING` = inherit; `ReprContext.__init__` keeps `None`; the CLI help renderer clamps to 80; `Hr` falls back to 80 (S-25).
- Comment etiquette from `CLAUDE.md`: implementation details in code comments, not docstrings; no history, decisions or review IDs in comments; cut anything a reader would call obvious. Do a comment self-review pass at the end of each task.
- Commit after every task with a message that names what changed. Work on a feature branch off `main` (Task 0).
- Regression goldens under `test/regression_data/` for `test_doc`, `test_md`, `test_rst` must stay byte-identical through Unit 2.

## Review Focus

Inputs the spec implies but no unit's listed tests exercise, most likely to bite first. Each line names the task that adds its test.

1. `setup(interactive=False)` after a question was already decided: the prompt-state memo must be cleared so the next `interactive()` says `False`. Test added in Task 11 (`test_a_later_setup_changes_the_answer`).
2. A theme JSON file that still carries `"fallback_width"` after the field is gone: it must load silently (the loader ignores unknown fields). Test added in Task 5 (`test_a_stale_fallback_width_key_is_ignored`).
3. `MessageChannel.from_stream(stream, color_support=True)` in an environment with `COLORTERM=truecolor`: the level must be plain `ANSI`, never the environment's. Test added in Task 10 (`test_true_on_from_stream_is_plain_ansi`).
4. Explicit `width=None` on `Hr` must draw 80 columns and on `Wrap` must produce one line; `with_settings(width=None)` must mean unlimited. Tests added in Task 4 (`test_an_unlimited_ruler_is_eighty_wide`, `test_an_unlimited_wrap_is_one_line`).
5. `setup(color=<same value as before>)` must not clear and redraw tasks: the display is reconfigured only when the flag or the theme actually changed. Test added in Task 11 (`test_a_setup_that_changes_nothing_leaves_the_display_alone`).

## File Structure

Existing files change; no new production module is created. Responsibilities after the change:

- `yuio/term.py` — device types (`Term`, `InteractiveTerm`, `TerminalPalette`, `Lightness`), constructors (`get_term_from_stream`, `get_interactive_term_from_streams`, `get_tty`, `get_tty_ostream`, `get_tty_istream`), the private resolver `_resolve_term_support`, `query_terminal_palette`, tty handles, VT state, CI detection, raw-mode helpers.
- `yuio/io.py` — `_IoState` and its accessor `_state()`, `_configure()`, `setup()`, `get_term()`, `get_theme()`, channels (`MessageChannelBase`, `MessageChannel`, `_DisplayChannel`, `_LogTaskChannel`), `SuspendOutput`, prompts through `_PromptIo`, `_Display` (task display + stdio wrap), logging `Formatter`/`Handler`.
- `yuio/theme.py` — `Theme.copy`, `Theme.for_term`, metaclass wrapping of `for_term`, `DefaultTheme()` with adaptation in `for_term`, `load()`.
- `yuio/app.py` — `_prescan(args)`, flag constants, settings tables, parse helpers, `App.run` passing flags to `setup`.
- `yuio/string.py` — `ReprContext.width: int | None`, wrappers with `MISSING` defaults, `ColorizedString.wrap(None)`.
- `yuio/widget.py`, `yuio/cli.py`, `yuio/doc.py`, `yuio/ext/sphinx/autodoc.py`, `yuio/dbg.py`, `yuio/scripts/showkey.py` — consumers updated per unit.
- `test/conftest.py`, root `conftest.py` — one `_install_io_state` helper installing an `_IoState` built from the `term` fixture.

## Conventions used in this plan

- Run a single test file quickly with `uv run pytest test/test_io.py -x -q` (the `dev` group is installed by default). Run the full gate with `poe test`, `poe lint`, `poe type`, `poe doc`.
- `yuio.MISSING` / `yuio.Missing` are the existing sentinel and its type; `_t` is the typing alias every module already imports.
- "Unit gate" means: `poe test && poe lint && poe type && poe doc`, all green, before the unit's last commit.

---

### Task 0: Branch

**Files:** none.

- [ ] **Step 1: Create the working branch**

```bash
git checkout -b feat/term-theme-policy-split main
```

- [ ] **Step 2: Confirm the gate is green before any change**

Run: `poe test`
Expected: all passed (this pins the starting point; if it is red, stop and report).

---

## Unit 1: Suspension bypass becomes private

### Task 1: Channels drop `ignore_suspended` and `ctx=`; the display channel carries one private flag

**Files:**
- Modify: `yuio/io.py` (`raw` at 1266, `MessageChannelBase` 2468–2984, `MessageChannel` 2986–3105, `_TtyChannel` 3107–3124, `_LogTaskChannel` 4197–4256, `Formatter` 4755–4835, `_Output.print`/`_emit_lines` 5020–5094, `_make_repr_context` 742–772)
- Test: `test/test_io.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `MessageChannelBase.__init__(self, term: yuio.term.Term)`; `MessageChannelBase.raw(self, msg, /, *, tag=None, exc_info=None, add_newline=False, wrap=False)`; hook `_print(self, msg: ColorizedString, ctx: ReprContext) -> None`; `MessageChannelBase.make_repr_context(self) -> ReprContext` (the one place a context is built); `MessageChannelBase._default_width(self) -> int | None`; `_DisplayChannel(term, *, bypass_suspension: bool = False, **kwargs)`; `_Output.print(self, lines, stream=None, *, bypass_suspension=False)`.

- [ ] **Step 1: Write the failing tests**

Add to `test/test_io.py` inside `class TestMessageChannel`:

```python
    def test_a_bypass_keyword_on_raw_raises(self):
        with pytest.raises(TypeError, match="ignore_suspended"):
            yuio.io.stderr.raw("x", ignore_suspended=True)  # type: ignore

    def test_a_context_keyword_on_a_message_raises(self):
        ctx = yuio.io.stderr.make_repr_context()
        with pytest.raises(TypeError, match="ctx"):
            yuio.io.stderr.info("x", ctx=ctx)  # type: ignore

    def test_a_module_level_raw_takes_no_bypass_or_context(self):
        with pytest.raises(TypeError):
            yuio.io.raw("x", ignore_suspended=True)  # type: ignore
        with pytest.raises(TypeError):
            yuio.io.raw("x", ctx=None)  # type: ignore

    def test_make_repr_context_override_can_narrow_width(self, io_mocker: IOMocker):
        captured_widths: list[int | None] = []

        class NarrowChannel(yuio.io.MessageChannel):
            def make_repr_context(self):
                ctx = super().make_repr_context()
                ctx.width = 5
                return ctx

            def _print(self, msg, ctx):
                captured_widths.append(ctx.width)

        with io_mocker.mock():
            NarrowChannel(yuio.io.stderr.term).info("hi")

        assert captured_widths == [5]
```

Rewrite these existing tests in `test/test_io.py`:
- `test_a_context_formats_a_message_without_redirecting_it` (~7929): build the channel with `width=7` instead of passing `ctx=`:

```python
    def test_a_channel_width_formats_a_message_without_redirecting_it(self):
        channel_stream = io.StringIO()
        channel = yuio.io.MessageChannel(
            yuio.term.Term(channel_stream, channel_stream), width=7
        )

        channel.info("aaa bbb ccc")

        assert channel_stream.getvalue() == "aaa bbb\nccc\n"
```
- `test_make_ctx_hook_can_narrow_width` (~8094): delete (replaced by the `make_repr_context` test above).
- The four `_print` override stubs (`test_print_hook_is_invoked`, `test_get_indent_hook_can_add_prefix`, `test_channel_theme_colors_its_messages`, and the one at ~8128): change `def _print(self, msg, ctx, *, ignore_suspended):` to `def _print(self, msg, ctx):`.
- `test_ignore_suspended_cannot_bypass_a_wrapped_stderr` (~8557) and `test_a_message_over_wrapped_stdout_is_held_by_a_suspension` (~8604): drop `ignore_suspended=True`; assert the rule against the bypass channel of Task 2 instead. For now change them to build `yuio.io.MessageChannel(yuio.term.get_term_from_stream(sys.stderr))` and keep the assertions (a channel over a wrapped stream is held); Task 2 adds the `SuspendOutput().stderr` variants.
- `test_a_prompt_on_another_terminal_leaves_progress_alone` (~8685): `yuio.io._DisplayChannel(term, bypass_suspension=True)`.
- `TestModuleReprContext.test_the_module_has_no_repr_context_factory` (~2594): extend its assertion with `assert not hasattr(yuio.io, "_make_repr_context")`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -x -q -k "TestMessageChannel or Wrapped"`
Expected: FAIL (`ignore_suspended` accepted, `ctx` accepted, `_make_repr_context` exists).

- [ ] **Step 3: Make `_Output.print` and `_emit_lines` take `bypass_suspension`**

In `yuio/io.py`, rename the keyword in both signatures and the one use:

```python
    def print(
        self,
        lines: list[str],
        stream: _t.TextIO | None = None,
        *,
        bypass_suspension: bool = False,
    ):
        with _IO_LOCK:
            self._emit_lines(lines, stream, bypass_suspension=bypass_suspension)
```

```python
    def _emit_lines(
        self,
        lines: list[str],
        stream: _t.TextIO | None = None,
        *,
        bypass_suspension: bool = False,
    ):
        if not lines or not any(lines):
            return
        self._ensure_bg_updates()
        stream = _unwrapped(self._term.ostream if stream is None else stream)
        # Only writes to the task terminal have to step around the task display.
        on_tasks = yuio.term._same_device(stream, _unwrapped(self._term.ostream))
        if self._suspended and not bypass_suspension and on_tasks:
            self._suspended_lines.append((list(lines), stream))
        else:
            ...  # unchanged
```

- [ ] **Step 4: Rewrite `MessageChannelBase`**

Replace the class header docstring bullets for `ignore_suspended`/`_ignore_suspended`/`_make_ctx` and the constructor, `raw`, `_print`, `make_repr_context`; delete `_make_ctx`:

```python
class MessageChannelBase:
    """
    Common interface of all message channels. It formats a message and passes
    the result to :meth:`_print`, which a derived class implements to write it
    to the destination.

    Use this class to annotate code that accepts any channel,
    and :class:`MessageChannel` to make one.

    :param term:
        terminal that this channel's messages are written through.

    .. autoattribute:: term

    .. automethod:: make_repr_context

    .. dropdown:: Protected members

        .. automethod:: _is_enabled

        .. automethod:: _print

        .. automethod:: _get_indent

    """

    enabled: bool
    term: yuio.term.Term

    def __init__(self, term: yuio.term.Term):
        self.enabled = True
        self.term = term
```

(keep the existing attribute docstrings for `enabled` and `term`.)

```python
    def raw(
        self,
        msg: yuio.string.Colorable,
        /,
        *,
        tag: str | None = None,
        exc_info: ExcInfo | bool | None = None,
        add_newline: bool = False,
        wrap: bool = False,
    ):
        """
        Print a :func:`raw` message.

        """

        if not self._is_enabled():
            return

        ctx = self.make_repr_context()

        indent, continuation_indent = self._get_indent(tag, ctx)
        ...  # body unchanged down to the traceback handling
        self._print(msg, ctx)

    def _print(
        self,
        msg: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
    ) -> None:
        """
        Emit the fully rendered :class:`~yuio.string.ColorizedString` produced
        by :meth:`raw`. Implement to write it to this channel's destination.

        .. warning::

            Override hook -- do not call directly.

        """

        raise NotImplementedError()

    def make_repr_context(self) -> yuio.string.ReprContext:
        """
        Make a :class:`~yuio.string.ReprContext` for this channel's destination.
        Every message method builds its context here; override it to change
        how this channel formats, for example to narrow the width.

        The context's :attr:`~yuio.string.ReprContext.width` is the measured
        width of the destination if its output stream is a TTY or it supports
        colors. Otherwise, or if the width can't be measured,
        :attr:`Theme.fallback_width <yuio.theme.Theme.fallback_width>` applies.

        """

        return yuio.string.ReprContext(
            term=self.term,
            theme=_output().theme,
            width=self._default_width(),
        )

    def _default_width(self) -> int | None:
        term = self.term
        if term.ostream_is_tty or term.supports_colors:
            theme = _output().theme
            return yuio.term.get_tty_size(
                term.ostream, fallback=(theme.fallback_width, 24)
            ).columns
        return None
```

Delete the module function `_make_repr_context` (742–772). Task 5 changes the width rule in `_default_width` and Task 10 replaces the `_output().theme` reads with the channel's own `theme` property; write no comment about that.

- [ ] **Step 5: Rewrite `MessageChannel` and `_TtyChannel` → `_DisplayChannel`**

```python
    def __init__(
        self,
        term: yuio.term.Term | _t.TextIO,
        *,
        theme: yuio.theme.Theme | None = None,
        multiline: bool | None = None,
        highlighted: bool | None = None,
        max_depth: int | None = None,
        width: int | None = None,
    ):
        super().__init__(_as_term(term))

        self._repr_ctx_kwargs = {
            "theme": theme,
            "multiline": multiline,
            "highlighted": highlighted,
            "max_depth": max_depth,
            "width": width,
        }
        # Reentrant: a destination's write may call back into this channel.
        self._write_lock = threading.RLock()

    def make_repr_context(self) -> yuio.string.ReprContext:
        """
        Make a :class:`~yuio.string.ReprContext` for this channel's destination,
        using settings from :attr:`~MessageChannel._repr_ctx_kwargs`. If the
        channel wasn't given a width, it is computed as in
        :meth:`MessageChannelBase.make_repr_context`.

        """

        kwargs = dict(self._repr_ctx_kwargs)
        if kwargs["theme"] is None:
            kwargs["theme"] = _output().theme
        if kwargs["width"] is None:
            kwargs["width"] = self._default_width()
        return yuio.string.ReprContext(term=self.term, **kwargs)

    def _print(
        self,
        msg: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
    ) -> None:
        term = self.term
        stream = term.ostream
        with self._write_lock:
            stream.writelines(msg.as_code(term.color_support))
            stream.flush()


class _DisplayChannel(MessageChannel):
    # Prints through the task display, which sequences writes to the task
    # terminal against the tasks and holds them while output is suspended.

    def __init__(
        self,
        term: yuio.term.Term | _t.TextIO,
        *,
        bypass_suspension: bool = False,
        **kwargs: _t.Any,
    ):
        super().__init__(term, **kwargs)
        self._bypass_suspension = bypass_suspension

    def _print(
        self,
        msg: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
    ) -> None:
        term = ctx.term
        _output().print(
            msg.as_code(term.color_support),
            term.ostream,
            bypass_suspension=self._bypass_suspension,
        )
```

Rename every `_TtyChannel` reference in `yuio/io.py` (`_build_channel`, `_question_channel`) and in `test/test_io.py`. Remove the `:param ignore_suspended:` paragraph from `MessageChannel`'s docstring.

- [ ] **Step 6: Module-level `raw()`**

At `yuio/io.py:1266` drop the `ignore_suspended` and `ctx` parameters and their forwarding; the body becomes `_stderr_channel().raw(msg, tag=tag, exc_info=exc_info, add_newline=add_newline, wrap=wrap)`. Update its docstring accordingly.

- [ ] **Step 7: `_LogTaskChannel` and `Formatter`**

```python
class _LogTaskChannel(MessageChannelBase):
    def __init__(self, owner: LogTask):
        channel = _stderr_channel()
        super().__init__(channel.term)
        self._channel: MessageChannelBase = channel
        self._owner = owner

    def make_repr_context(self) -> yuio.string.ReprContext:
        ctx = self._channel.make_repr_context()
        tree_indent = (self._owner._tree_level() - 1) * 2
        ctx.width = max(1, ctx.width - tree_indent)
        return ctx

    ...  # _get_indent unchanged

    def _print(
        self,
        msg: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
    ) -> None:
        msg = msg.with_base_color(ctx.get_color("task/log"))
        ...  # unchanged
        if not in_pane:
            self._channel._print(msg, ctx)
```

In `Formatter.formatMessage` replace `ctx = _make_repr_context()` with `ctx = _stderr_channel().make_repr_context()`. In `Formatter.formatStack` replace the `_output()` reads:

```python
    def formatStack(self, stack_info):
        ctx = _stderr_channel().make_repr_context()
        highlighter, syntax_name = yuio.hl.get_highlighter("python-traceback")
        return "".join(
            highlighter.highlight(stack_info, theme=ctx.theme, syntax=syntax_name)
            .indent()
            .as_code(ctx.term.color_support)
        )
```

`SuspendOutput._print` (3216) becomes `def _print(self, msg, ctx): self._channel._print(msg, ctx)` for now; Task 2 replaces the class.

- [ ] **Step 8: Run the tests**

Run: `uv run pytest test/test_io.py test/test_exec.py -x -q`
Expected: PASS except tests that Task 2 rewrites (`suspended.info`, `suspended.term`); if only those fail, continue.

- [ ] **Step 9: Commit**

```bash
git add yuio/io.py test/test_io.py
git commit -m "Make the suspension bypass private to the display channel"
```

### Task 2: `SuspendOutput` becomes a context manager with two bypass channels

**Files:**
- Modify: `yuio/io.py` (`_build_output` 601–642, `_question_channel` 1639–1647, `SuspendOutput` 3156–3229, module globals 579–586)
- Modify: `examples/docs/io_suspend_complex.py`, `docs/source/by_example/interactive_things.rst`, `docs/source/cookbook/print_to_file.rst`, `.agents/skills/yuio/references/io-output.md`, `io-tasks.md`, `io-interaction.md`, `exec.md`, `git.md`, `.agents/skills/yuio/SKILL.md`, `CHANGELOG.md`
- Test: `test/test_io.py`, `test/test_exec.py`

**Interfaces:**
- Produces: `_bypass_stderr_channel() -> MessageChannelBase`, `_bypass_stdout_channel() -> MessageChannelBase` (private accessors; Task 11 moves their storage onto the state); `SuspendOutput().stderr`, `SuspendOutput().stdout`, `SuspendOutput.resume()` idempotent under `_IO_LOCK`.

- [ ] **Step 1: Write the failing tests**

In `test/test_io.py`, `class TestSuspendOutput`:

```python
    def test_the_suspenders_own_messages_bypass_the_pause(
        self, ostream: io.StringIO, stdout: io.StringIO, stderr: io.StringIO
    ):
        with yuio.io.SuspendOutput() as o:
            yuio.io.info("held")
            o.stderr.info("bypassing")

            assert "bypassing" in ostream.getvalue()
            assert "held" not in ostream.getvalue()
            assert stdout.getvalue() == ""
            assert stderr.getvalue() == ""

    def test_the_bypass_channels_share_the_default_channels_terminals(self):
        with yuio.io.SuspendOutput() as o:
            assert o.stderr.term is yuio.io.stderr.term
            assert o.stdout.term is yuio.io.stdout.term

    def test_the_suspender_is_not_a_channel(self):
        assert not issubclass(yuio.io.SuspendOutput, yuio.io.MessageChannelBase)
        with yuio.io.SuspendOutput() as o:
            assert not hasattr(o, "info")

    def test_resume_twice_releases_the_pause_once(self):
        o = yuio.io.SuspendOutput()
        o.resume()
        o.resume()
        assert yuio.io._output()._suspended == 0

    def test_a_bypass_channel_over_a_plain_destination_is_the_default_channel(
        self, install_output: InstallOutput
    ):
        plain = io.StringIO()
        install_output(yuio.term.Term(plain, _MockedIStream()))

        assert yuio.io.SuspendOutput().stderr is yuio.io.stderr
```

Rewrite: `test_the_suspenders_own_messages_go_through_the_default_channel` and `test_the_suspender_reports_the_default_channels_destination` are replaced by the first two above. In `test/test_exec.py::test_resolve_handler_message_channel_base` use `suspender.stderr`:

```python
    with SuspendOutput() as suspender:
        assert yuio.exec._resolve_handler(suspender.stderr) == suspender.stderr.info
```

Add the bypass variants promised in Task 1 to `TestWrappedStreamsResolveToTheirDestination`:

```python
    def test_the_bypass_channel_writes_past_the_pause(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
    ):
        _, stderr = _wrap_the_standard_streams(theme, monkeypatch)

        with yuio.io.SuspendOutput() as o:
            o.stderr.info("meow")

            assert "meow" in stderr.getvalue()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -x -q -k "SuspendOutput or Wrapped"`
Expected: FAIL with `AttributeError: 'SuspendOutput' object has no attribute 'stderr'`.

- [ ] **Step 3: Build the bypass twins beside the default channels**

Add two globals next to `_STDERR_CHANNEL`/`_STDOUT_CHANNEL` (Task 11 removes all four):

```python
_BYPASS_STDERR_CHANNEL: MessageChannelBase | None = None
_BYPASS_STDOUT_CHANNEL: MessageChannelBase | None = None
```

In `_build_output`, after the two channels are built:

```python
                _STDERR_CHANNEL = _build_channel(err_term, err_term)
                _STDOUT_CHANNEL = _build_channel(out_term, err_term)
                _BYPASS_STDERR_CHANNEL = _bypass_twin(_STDERR_CHANNEL)
                _BYPASS_STDOUT_CHANNEL = _bypass_twin(_STDOUT_CHANNEL)
```

with, near `_build_channel`:

```python
def _bypass_twin(channel: MessageChannelBase) -> MessageChannelBase:
    # Only a display channel can be paused, so only it needs a bypassing twin.
    if isinstance(channel, _DisplayChannel):
        return _DisplayChannel(channel.term, bypass_suspension=True)
    return channel


def _bypass_stderr_channel() -> MessageChannelBase:
    _build_output()
    assert _BYPASS_STDERR_CHANNEL is not None
    return _BYPASS_STDERR_CHANNEL


def _bypass_stdout_channel() -> MessageChannelBase:
    _build_output()
    assert _BYPASS_STDOUT_CHANNEL is not None
    return _BYPASS_STDOUT_CHANNEL
```

Add `global _BYPASS_STDERR_CHANNEL, _BYPASS_STDOUT_CHANNEL` to `_build_output`'s `global` line.

- [ ] **Step 4: Replace `SuspendOutput`**

```python
class SuspendOutput:
    """
    A context manager for pausing output.

    This is handy for when you need to take control over the output stream.
    For example, the :func:`ask` function uses this class internally.

    Only output that goes through Yuio's task display is paused: messages sent
    through :data:`stderr` or :data:`stdout` when they go to the terminal that
    tasks are drawn on, and anything written to :data:`sys.stdout`
    or :data:`sys.stderr` while those streams are wrapped (see :func:`setup`),
    whether by :func:`print` or by a :class:`MessageChannel` over a wrapped
    stream. Records printed by a :class:`Handler` always go through the
    display, so a pause holds them even when it doesn't hold :data:`stderr`.
    Everything else is not paused, for example messages from
    a :class:`MessageChannel` over a log file.

    To print past the pause, use :attr:`stderr` and :attr:`stdout`:

    .. code-block:: python

        with SuspendOutput() as o:
            print("Suspended")  # [1]_
            o.stderr.info("Not suspended")  # [2]_

    .. code-annotations::

        1. This message is suspended if :data:`sys.stdout` is wrapped; it
           will be printed when output is resumed. If that stream is not
           wrapped, it is printed immediately.
        2. This message bypasses suspension; it will be printed immediately.

    Held output is replayed when the pause ends. If a destination has gone away
    by then, such as a pipe whose reader has exited, its lines are dropped
    without raising; other destinations still get theirs.

    """

    def __init__(self):
        self._resumed = False
        _output().suspend()

    @property
    def stderr(self) -> MessageChannelBase:
        """
        The :data:`stderr` channel, printing past the pause.

        """

        return _bypass_stderr_channel()

    @property
    def stdout(self) -> MessageChannelBase:
        """
        The :data:`stdout` channel, printing past the pause.

        """

        return _bypass_stdout_channel()

    def resume(self):
        """
        Manually resume the logging process.

        """

        with _IO_LOCK:
            if not self._resumed:
                self._resumed = True
                _output().resume()

    def __enter__(self) -> SuspendOutput:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.resume()
```

- [ ] **Step 5: `_question_channel` uses the display channel with the flag**

```python
def _question_channel() -> MessageChannelBase:
    # `--interactive` moves the question to the tty when there is one;
    # otherwise it stays on stderr. Bypasses a pause: a queued prompt can't
    # be answered.
    if _prompt_state() is _PromptState.FORCED:
        tty = yuio.term.get_tty()
        if tty is not None:
            return _DisplayChannel(tty, bypass_suspension=True)
    return _DisplayChannel(_output().term, bypass_suspension=True)
```

- [ ] **Step 6: Docs, examples, skill references, changelog**

- `examples/docs/io_suspend_complex.py`: `o.info(...)` → `o.stderr.info(...)`.
- `docs/source/by_example/interactive_things.rst` (~519–549) and `docs/source/cookbook/print_to_file.rst` (~108): describe `SuspendOutput` as a context manager whose `stderr`/`stdout` bypass the pause; remove mentions of `ignore_suspended`.
- `.agents/skills/yuio/references/io-output.md`: `raw()` signature block (~52–58) loses `ignore_suspended` and `ctx`; bullet at ~78 replaced by "to print past a pause use `SuspendOutput().stderr`"; `MessageChannel` signature (~231–248) loses `ignore_suspended` and the `ctx=` sentence; hook list (~298–302) loses `_make_ctx` and the `ignore_suspended` parameter of `_print`, and says `make_repr_context` is the override point for formatting; ~430 bullet updated.
- `.agents/skills/yuio/references/io-tasks.md` `## SuspendOutput` (~125–150): class is no longer a channel; example uses `out.stderr.info`. Line ~315–318 updated.
- `io-interaction.md`, `exec.md`, `git.md`, `SKILL.md`: search `SuspendOutput`/`ignore_suspended` and fix wording where a channel is implied.
- `CHANGELOG.md` under `## [Unreleased]`:

```markdown
- 💥 `yuio.io.SuspendOutput` is a plain context manager, not a channel. To print
  past a pause, use its `stderr` and `stdout` attributes:
  `with SuspendOutput() as o: o.stderr.info(...)`. `ignore_suspended=` is gone
  from `MessageChannel`, the message methods and `yuio.io.raw()`, and message
  methods no longer accept `ctx=`; a channel formats for its own destination.
  Subclasses that narrowed their context override `make_repr_context` instead
  of the removed `_make_ctx` hook, and `_print` takes `(msg, ctx)` only.
```

- [ ] **Step 7: Run the tests, then the unit gate**

Run: `uv run pytest test/test_io.py test/test_exec.py -x -q`
Expected: PASS.

Run: `poe test && poe lint && poe type && poe doc`
Expected: all green.

- [ ] **Step 8: Comment self-review, then commit**

Re-read the diff for comments that describe history ("Unit 2 changes…", "formerly…") and cut them.

```bash
git add -A
git commit -m "SuspendOutput exposes bypass channels instead of being one"
```

---
## Unit 2: Width belongs to the destination

### Task 3: Cherry-pick the wrapping fix

**Files:**
- Modify: `yuio/string.py`, `test/test_string.py` (from commit `b21cc26` on `feat/string-table-colorable`)

**Interfaces:** none new. The commit guards `_append_word_with_breaks` against a continuation indent wider than the width.

- [ ] **Step 1: Cherry-pick without committing**

```bash
git cherry-pick -n b21cc26
```

Expected: a conflict report. `yuio/string.py` merges clean. `docs/plans/yuio-string-source-bugs.md` does not exist on `main`: drop that hunk with `git rm --cached docs/plans/yuio-string-source-bugs.md; rm -f docs/plans/yuio-string-source-bugs.md`. `test/test_string.py` has an import-line clash: keep both sides' imports (the union), remove the conflict markers.

- [ ] **Step 2: Run the string tests**

Run: `uv run pytest test/test_string.py -x -q`
Expected: PASS, including the new `test_wrap_*` cases the commit adds.

- [ ] **Step 3: Commit**

```bash
git add yuio/string.py test/test_string.py
git commit -m "Fix wrapping never returning when the continuation indent is too wide"
```

### Task 4: `ReprContext.width` becomes `int | None`, wrappers distinguish `MISSING` from `None`

**Files:**
- Modify: `yuio/string.py` (`ColorizedString.wrap` 1106, `_TextWrapper.__init__` 1828, `ReprContext.__init__` 2252–2297, `make_dummy` 2311, `repr`/`str`/`convert` 2405–2500, `with_settings` 2701–2748, `_print` 2750, `Indent` 3578–3593, `Md` 3615–3656, `Rst` 3678–3719, `Wrap` 3848–3921, `Hr` 4002–4070)
- Modify: `yuio/doc.py` (no change needed if `Formatter.width` may be `None`; verify), `yuio/ext/sphinx/autodoc.py:428–431`
- Test: `test/test_string.py`

**Interfaces:**
- Produces: `ReprContext(width: int | None = None)` where `None` means unlimited; `ReprContext.width: int | None`; `with_settings(width: int | None | yuio.Missing = yuio.MISSING)`; same on `str`, `repr`, `convert`; `Wrap`, `Md`, `Rst`, `Hr` take `width: int | None | yuio.Missing = yuio.MISSING`; `ColorizedString.wrap(width: int | None, /, ...)`; `ReprContext.make_dummy()` has width 80.

- [ ] **Step 1: Write the failing tests**

In `test/test_string.py`, add a class near `TestWrap`:

```python
class TestUnlimitedWidth:
    def _ctx(self, ostream, istream, width):
        return ReprContext(
            term=yuio.term.Term(ostream, istream), theme=yuio.theme.Theme(), width=width
        )

    def test_a_bare_context_has_no_width(self, ostream, istream):
        assert self._ctx(ostream, istream, None).width is None

    def test_with_settings_none_means_unlimited(self, ostream, istream):
        ctx = self._ctx(ostream, istream, 20)
        with ctx.with_settings(width=None):
            assert ctx.width is None
        assert ctx.width == 20

    def test_with_settings_missing_inherits(self, ostream, istream):
        ctx = self._ctx(ostream, istream, 20)
        with ctx.with_settings(width=yuio.MISSING):
            assert ctx.width == 20

    def test_an_unlimited_wrap_is_one_line(self, ostream, istream):
        ctx = self._ctx(ostream, istream, None)
        text = "word " * 100
        assert str(ctx.str(yuio.string.Wrap(text.strip()))) == text.strip()

    def test_an_explicit_none_on_wrap_is_unlimited(self, ostream, istream):
        ctx = self._ctx(ostream, istream, 5)
        assert (
            str(ctx.str(yuio.string.Wrap("aaa bbb ccc", width=None))) == "aaa bbb ccc"
        )

    def test_an_unlimited_ruler_is_eighty_wide(self, ostream, istream):
        ctx = self._ctx(ostream, istream, None)
        assert len(str(ctx.str(yuio.string.Hr(middle="-")))) == 80

    def test_an_explicit_none_on_hr_is_eighty_wide(self, ostream, istream):
        ctx = self._ctx(ostream, istream, 20)
        assert len(str(ctx.str(yuio.string.Hr(middle="-", width=None)))) == 80

    def test_indent_under_unlimited_width_does_not_wrap(self, ostream, istream):
        ctx = self._ctx(ostream, istream, None)
        text = "word " * 50
        rendered = str(ctx.str(yuio.string.Indent(text.strip(), indent=2)))
        assert rendered == "  " + text.strip()

    def test_markdown_under_unlimited_width_does_not_wrap(self, ostream, istream):
        ctx = self._ctx(ostream, istream, None)
        text = "word " * 50
        rendered = str(ctx.str(yuio.string.Md(text.strip())))
        assert "\n" not in rendered

    def test_colorized_string_wraps_on_nothing_but_newlines_when_unlimited(self):
        lines = yuio.string.ColorizedString("a b\nc d").wrap(None)
        assert [str(line) for line in lines] == ["a b", "c d"]

    def test_a_dummy_context_is_eighty_wide(self):
        assert ReprContext.make_dummy().width == 80
```

Pin `test_link_no_colors` (~6284): it builds a bare context, which is now unlimited; `Link` never wraps, so the expected output is unchanged. Add `width=80` to that context anyway so the test does not depend on the default.

Fix `TestStrWithoutTheOutputLayer.test_renders_with_no_capabilities` (~6936): `assert isolated["rendered"] == " " * 80`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_string.py -x -q -k "UnlimitedWidth or link_no_colors or WithoutTheOutputLayer"`
Expected: FAIL (`width` is 80 from `fallback_width`; `wrap(None)` raises `TypeError`).

- [ ] **Step 3: `ReprContext.__init__`, `make_dummy`, `with_settings`, `str`/`repr`/`convert`**

```python
        self.width: int | None = None if width is None else max(width, 1)
        """
        Maximum width of the content, used when wrapping text or rendering
        markdown. :data:`None` disables wrapping.

        """
```

Docstring of `:param width:` (~2243): "maximum width of the content, used when wrapping text, rendering markdown, or rendering horizontal rulers. :data:`None`, the default, disables wrapping."

```python
    @staticmethod
    def make_dummy(is_unicode: bool = True) -> ReprContext:
        """
        Make a dummy repr context with default settings and width 80.

        """

        return ReprContext(
            term=yuio.term.Term.make_dummy(is_unicode=is_unicode),
            theme=yuio.theme.Theme(),
            width=80,
        )
```

```python
    @contextlib.contextmanager
    def with_settings(
        self,
        *,
        multiline: bool | None = None,
        highlighted: bool | None = None,
        width: int | None | yuio.Missing = yuio.MISSING,
        max_depth: int | None = None,
    ):
        ...
        old_width, self.width = (
            self.width,
            (
                self.width
                if width is yuio.MISSING
                else None
                if width is None
                else max(width, 1)
            ),
        )
```

Update its `:param width:` docstring: "if given, overrides the width for this call; :data:`None` disables wrapping." In `repr`, `str`, `convert` (2405, 2446, 2490) and `_print` (2750) change the annotation to `width: int | None | yuio.Missing = yuio.MISSING` and pass it through unchanged; they already forward to `with_settings`.

- [ ] **Step 4: `ColorizedString.wrap` accepts `None`**

```python
    def wrap(
        self,
        width: int | None,
        /,
        *,
        ...
    ) -> list[ColorizedString]:
        """
        ...
        :param width:
            desired wrapping width, or :data:`None` to only break on newlines.
        ...
        """

        if width is None:
            # No line is ever too long.
            width = sys.maxsize
```

(`sys` is already imported in `yuio/string.py`; check, and add the import if not.) `_TextWrapper` keeps its `int` width.

- [ ] **Step 5: The four wrappers and `Indent`**

`Indent.__colorized_str__`:

```python
        indent_width = max(indent.width, continuation_indent.width)
        width = None if ctx.width is None else max(1, ctx.width - indent_width)

        return ctx.str(self._msg, width=width).indent(indent, continuation_indent)
```

`Md` and `Rst`: constructor `width: int | None | yuio.Missing = yuio.MISSING`, field `self._width: int | None | yuio.Missing = width`, `__rich_repr__` yields `"width", self._width, yuio.MISSING` (already), and:

```python
        width = ctx.width if self._width is yuio.MISSING else self._width
        with ctx.with_settings(width=width):
```

`Wrap`: same constructor and field change; `__rich_repr__` yields `"width", self._width, yuio.MISSING`; body:

```python
        width = ctx.width if self._width is yuio.MISSING else self._width
        indent_width = max(indent.width, continuation_indent.width)
        inner_width = None if width is None else max(1, width - indent_width)
        ...
        for line in ctx.str(self._msg, width=inner_width).wrap(
            width,
            ...
```

`Hr`: same constructor change; `__rich_repr__` yields `"width", self._width, yuio.MISSING`; body:

```python
        width = ctx.width if self._width is yuio.MISSING else self._width
        if width is None:
            width = 80
```

Update the `:param width:` docstrings on all four: "if given, overrides the width from the context; :data:`None` disables wrapping (`Hr` then draws 80 columns)." Fix the `Md`/`Rst` class docstring signature lines, which already spell `int | None | yuio.Missing = yuio.MISSING`.

- [ ] **Step 6: `yuio/doc.py` and the Sphinx extension**

`yuio.doc.Formatter.width` returns `self._ctx.width`, now `int | None`; every use passes it to `.wrap(...)`, which accepts `None`. Annotate the property: `def width(self) -> int | None:`. Grep to confirm no arithmetic:

```bash
grep -n "self.width\|ctx.width" yuio/doc.py yuio/md.py yuio/rst.py
```

Expected: only `wrap(self.width, ...)` sites. If any site subtracts or compares, guard it with `if width is not None`.

`yuio/ext/sphinx/autodoc.py:428`:

```python
    def make_repr_ctx(self) -> yuio.string.ReprContext:
        ctx = yuio.string.ReprContext.make_dummy()
        ctx.width = None
        return ctx
```

- [ ] **Step 7: Run the tests**

Run: `uv run pytest test/test_string.py test/test_doc.py test/test_md.py test/test_rst.py -x -q`
Expected: PASS; regression goldens unchanged (`git status test/regression_data` is clean).

- [ ] **Step 8: Commit**

```bash
git add yuio/string.py yuio/doc.py yuio/ext/sphinx/autodoc.py test/test_string.py
git commit -m "Let ReprContext.width be None for no wrapping"
```

### Task 5: Remove `Theme.fallback_width`; width is measured per destination

**Files:**
- Modify: `yuio/theme.py` (806–811, docstring line 23, `load` 1775–1829), `yuio/io.py` (`MessageChannelBase._default_width`, `MessageChannel.__init__`/`make_repr_context`, `_LogTaskChannel.make_repr_context`), `yuio/widget.py` (`RenderContext.make_repr_context` 1079–1118, `prepare` 1141–1148), `yuio/cli.py` (`_CliFormatter.__init__` 3333–3337, `_ShortUsageFormatter` 3760–3761)
- Modify: `docs/source/cookbook/print_to_file.rst` (~83–91), `.agents/skills/yuio/references/io-output.md` (~336), `theming.md` (~168), `CHANGELOG.md`
- Test: `test/test_theme.py`, `test/test_io.py`, `test/test_app.py`

**Interfaces:**
- Produces: `MessageChannel(..., width: int | None | yuio.Missing = yuio.MISSING)`; `MessageChannelBase._default_width() -> int | None` = measured width with fallback 80 when `term.ostream_is_tty`, else `None`; `RenderContext.make_repr_context(width: int | None | yuio.Missing = yuio.MISSING)`; `RenderContext.prepare` falls back to `(80, 24)`.

- [ ] **Step 1: Write the failing tests**

`test/test_io.py`, in `TestMessageChannel`:

```python
    def test_a_channel_over_a_non_terminal_does_not_wrap(self):
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(yuio.term.Term(stream, stream))
        text = "word " * 40

        channel.info(text.strip())

        assert stream.getvalue() == text.strip() + "\n"

    def test_a_channel_of_unknown_size_wraps_at_eighty(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(
            "yuio.term.get_tty_size",
            lambda stream=None, /, fallback=(80, 24): os.terminal_size(fallback),
        )
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(
            yuio.term.Term(stream, stream, ostream_is_tty=True)
        )
        text = ("word " * 20).strip()  # 99 columns

        channel.info(text)

        lines = stream.getvalue().splitlines()
        assert len(lines) == 2
        assert max(len(line) for line in lines) <= 80

    def test_an_explicit_none_width_on_a_terminal_channel_is_unlimited(self):
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(
            yuio.term.Term(stream, stream, ostream_is_tty=True), width=None
        )
        text = ("word " * 40).strip()

        channel.info(text)

        assert stream.getvalue() == text + "\n"
```

Replace `test_a_channel_of_unknown_size_wraps_at_the_fallback_width` (~7946) with the second test above. In `TestStringConversion.test_a_later_setup_does_not_change_what_the_next_conversion_renders` (~825) delete the two `fallback_width` lines and use two `yuio.theme.Theme()` instances as they are. In `TestConversionIsInvariant` (~847) delete `theme.fallback_width = 10`.

`test/test_theme.py`: remove `"fallback_width": 100,` from the JSON in `setup_theme_file` and the two `assert theme.fallback_width == 100` lines; add to `TestLoad`:

```python
    def test_a_stale_fallback_width_key_is_ignored(self, term, monkeypatch, tmp_path):
        stale = tmp_path / "stale.json"
        stale.write_text('{"fallback_width": 100, "progress_bar_width": 3}')
        monkeypatch.setenv("YUIO_THEME_PATH", str(stale))

        theme = yuio.theme.load(term)

        assert theme.progress_bar_width == 3
        assert not hasattr(theme, "fallback_width")
```

`test/test_app.py`, add a class next to `TestShortHelp`:

```python
class TestHelpWidthOffATerminal:
    def test_help_to_a_pipe_wraps_at_eighty(self, install_output, capsys):
        # A non-terminal stdout: the state's default width is unlimited, and
        # help must still clamp to 80 columns.
        stdout = io.StringIO()
        install_output(
            yuio.term.Term(stdout, _MockedIStream()),
            stdout=stdout,
        )

        @app
        def main(long_option: str = "x"):
            """
            A paragraph long enough to need wrapping when the help renders,
            repeated so that it certainly exceeds eighty columns on one line.
            """

        with pytest.raises(SystemExit):
            main.run(["--help"])

        lines = stdout.getvalue().splitlines()
        assert lines, "help was printed"
        assert max(len(line) for line in lines) <= 80
        assert any(len(line) > 60 for line in lines)

    def test_a_usage_hint_on_a_parse_error_wraps_at_eighty(
        self, install_output, stderr
    ):
        install_output(yuio.term.Term(stderr, _MockedIStream()), stderr=stderr)

        @app
        def main(
            count: int = 0,
            /,
            *,
            option_with_a_long_help: str = "x",
        ):
            """
            :param option_with_a_long_help:
                this help is long enough that the usage hint printed after a
                parse error has to wrap it onto more than one line of output.
            """

        with pytest.raises(SystemExit) as exc_info:
            main.run(["--option-with-a-long-help"])

        assert exc_info.value.code == 1
        lines = stderr.getvalue().splitlines()
        assert max(len(line) for line in lines) <= 80
```

(`install_output` and `_MockedIStream` come from `test/conftest.py`; import `_MockedIStream` and `io` at the top of `test/test_app.py` if missing. `install_output`'s first argument is the stderr term; pass the stream to both so the fixture's channel over it is a plain `MessageChannel`.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py test/test_theme.py test/test_app.py -x -q -k "non_terminal_does_not_wrap or unknown_size or explicit_none or stale_fallback or HelpWidthOffATerminal"`
Expected: FAIL (output is wrapped at 80 on the file channel; `fallback_width` still exists).

- [ ] **Step 3: Delete `fallback_width` from the theme and the JSON loader**

Remove the attribute and its docstring (`yuio/theme.py:806–811`), the `.. autoattribute:: fallback_width` line (~23), the `fallback_width` field of `ThemeData` (~1779) and the two lines applying it (~1828–1829).

- [ ] **Step 4: Width rule on channels**

`MessageChannelBase._default_width`:

```python
    def _default_width(self) -> int | None:
        term = self.term
        if term.ostream_is_tty:
            return yuio.term.get_tty_size(term.ostream, fallback=(80, 24)).columns
        return None
```

`MessageChannelBase.make_repr_context` docstring: "The context's width is the measured width of the destination when its output stream is a terminal, 80 if it cannot be measured, and unlimited otherwise, so a message to a file or pipe is not wrapped."

`MessageChannel.__init__`: `width: int | None | yuio.Missing = yuio.MISSING`; the docstring `:param width:` says "`MISSING` measures a terminal and leaves anything else unwrapped; :data:`None` disables wrapping; an integer pins it." `make_repr_context`:

```python
        kwargs = dict(self._repr_ctx_kwargs)
        if kwargs["theme"] is None:
            kwargs["theme"] = _output().theme
        if kwargs["width"] is yuio.MISSING:
            kwargs["width"] = self._default_width()
        return yuio.string.ReprContext(term=self.term, **kwargs)
```

`_LogTaskChannel.make_repr_context`:

```python
        ctx = self._channel.make_repr_context()
        if ctx.width is not None:
            tree_indent = (self._owner._tree_level() - 1) * 2
            ctx.width = max(1, ctx.width - tree_indent)
        return ctx
```

- [ ] **Step 5: Widgets**

`RenderContext.prepare`: `fallback=(80, 24)`. `RenderContext.make_repr_context`:

```python
        width: int | None | yuio.Missing = yuio.MISSING,
    ) -> yuio.string.ReprContext:
        ...
        if width is yuio.MISSING:
            width = self._frame_w
```

Docstring: "If not given, uses the current frame's width; :data:`None` disables wrapping."

- [ ] **Step 6: CLI help keeps the 80-column clamp, the hint handles `None`**

`_CliFormatter.__init__`:

```python
        width = 80 if ctx.width is None else min(ctx.width, 80)
        self._args_column_width = (
            _ARGS_COLUMN_WIDTH if width >= 50 else _ARGS_COLUMN_WIDTH_NARROW
        )
        ctx.width = width
```

`_ShortUsageFormatter.__colorized_str__`:

```python
        if help := _parse_option_help(self.option, self.parser, ctx):
            with ctx.with_settings(width=None if ctx.width is None else ctx.width - 2):
```

- [ ] **Step 7: Docs and changelog**

- `docs/source/cookbook/print_to_file.rst` ~83–91: "When user redirects program's output, Yuio assumes that it goes to a file. Colors are disabled and messages are not wrapped. Pass ``width=`` to a :class:`~yuio.io.MessageChannel` to wrap them."
- `.agents/skills/yuio/references/io-output.md` ~336: replace the `Theme.fallback_width` sentence with "Output to a non-terminal is not wrapped; a terminal is measured (80 if it cannot be); pass `width=` on the channel to pin one, `width=None` to disable wrapping."
- `.agents/skills/yuio/references/theming.md` ~168: remove `fallback_width` from the attribute list.
- `CHANGELOG.md`:

```markdown
- 💥 Output redirected to a file or pipe is no longer wrapped, and a terminal
  whose size cannot be measured wraps at 80 columns. `yuio.theme.Theme.fallback_width`
  and the `fallback_width` theme-file key are gone; pass `width=` to a
  `yuio.io.MessageChannel` instead. An explicit `width=None` on `MessageChannel`,
  `Wrap`, `Md`, `Rst`, `Hr`, `ReprContext.with_settings`, `str`, `repr`, `convert`
  and `RenderContext.make_repr_context` now means "no wrapping"; leaving the
  argument out inherits as before. Horizontal rules with no width draw 80
  columns. `--help` piped to a file still wraps at 80.
```

- [ ] **Step 8: Run the tests, then the unit gate**

Run: `uv run pytest test/test_io.py test/test_theme.py test/test_app.py test/test_widget.py test/test_cli.py -x -q`
Expected: PASS.

Run: `git status --short test/regression_data`
Expected: no output (goldens unchanged).

Run: `poe test && poe lint && poe type && poe doc`
Expected: all green.

- [ ] **Step 9: Comment self-review, then commit**

```bash
git add -A
git commit -m "Measure width per destination and drop Theme.fallback_width"
```

---
## Unit 3: The terminal type splits

### Task 6: `Term` and `InteractiveTerm` in `yuio.term`

**Files:**
- Modify: `yuio/term.py` (`Term` 289–408, `get_tty` 526–551, `get_term_from_stream` 585–638, `__all__` 93–106, module docstring 15–42), `yuio/string.py` (`ReprContext.make_dummy` ~2311)
- Test: `test/test_term.py`, `test/test_public_exports.py`

**Interfaces:**
- Produces:

```python
@dataclass(frozen=True, slots=True)
class Term:
    ostream: TextIO
    color_support: ColorSupport = field(default=ColorSupport.NONE, kw_only=True)
    ostream_is_tty: bool = field(default=False, kw_only=True)   # plain isatty
    is_unicode: bool = field(default=False, kw_only=True)
    # properties: supports_colors, supports_colors_256, supports_colors_true

@dataclass(frozen=True, slots=True)
class InteractiveTerm(Term):
    istream: TextIO
    istream_is_tty: bool = field(default=False, kw_only=True)
    is_same_device: bool = field(default=False, kw_only=True)
    # properties: is_tty, can_run_widgets

@overload
def get_term_from_stream(ostream, /, *, allow_env_overrides: bool = False) -> Term: ...
@overload
def get_term_from_stream(ostream, istream, /, *, allow_env_overrides: bool = False) -> InteractiveTerm: ...
def get_tty() -> InteractiveTerm | None
```

`Term.make_dummy` is removed. `terminal_theme` stays on `Term` until Task 12. The tty flags no longer fold in "not in CI".

- [ ] **Step 1: Write the failing tests**

In `test/test_term.py`:

```python
class TestTermSplit:
    def test_a_plain_term_has_no_input_side(self):
        term = yuio.term.Term(io.StringIO())
        for name in ("istream", "istream_is_tty", "is_tty", "can_run_widgets"):
            assert not hasattr(term, name), name

    def test_make_dummy_is_gone(self):
        assert not hasattr(yuio.term.Term, "make_dummy")

    def test_an_interactive_term_derives_is_tty_from_three_facts(self):
        out, inp = io.StringIO(), io.StringIO()
        kwargs = dict(ostream_is_tty=True, istream_is_tty=True, is_same_device=True)
        assert yuio.term.InteractiveTerm(out, inp, **kwargs).is_tty
        for missing in kwargs:
            assert not yuio.term.InteractiveTerm(
                out, inp, **{**kwargs, missing: False}
            ).is_tty, missing

    def test_two_different_terminals_cannot_run_widgets(self):
        out, inp = io.StringIO(), io.StringIO()
        term = yuio.term.InteractiveTerm(
            out,
            inp,
            color_support=yuio.color.ColorSupport.ANSI_TRUE,
            ostream_is_tty=True,
            istream_is_tty=True,
            is_same_device=False,
        )
        assert not term.can_run_widgets

    def test_the_stream_constructor_fills_is_same_device(self, tmp_path):
        path = tmp_path / "f"
        path.write_text("")
        with (
            open(path, "r+") as a,
            os.fdopen(os.dup(a.fileno()), "r+") as a_again,
            open(path, "r+") as b,
        ):
            same = yuio.term.get_term_from_stream(a, a_again)
            different = yuio.term.get_term_from_stream(a, b)
        assert same.is_same_device
        assert not different.is_same_device

    def test_the_tty_flag_is_a_device_fact_even_in_ci(self, monkeypatch):
        monkeypatch.setenv("GITHUB_ACTIONS", "true")
        monkeypatch.setattr(yuio.term, "_IN_CI", None)
        with mock_term_io(o_tty=True) as (ostream, istream):
            term = yuio.term.get_term_from_stream(ostream, istream)
        assert term.ostream_is_tty is True
```

(`mock_term_io` exists in `test/test_term.py`; check its signature at ~line 150 and use `o_tty`/`i_tty` as the file names them. Note the `no_ci_markers` autouse fixture clears CI variables before the test body; setting one inside the body is the intended override.)

`test_color_support` (~250): `yuio.term.Term(None, color_support=level)`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_term.py -x -q -k "TermSplit"`
Expected: FAIL (`InteractiveTerm` does not exist; `Term` still takes `istream`).

- [ ] **Step 3: Split the dataclass**

Replace `class Term` in `yuio/term.py`:

```python
@dataclass(frozen=True, slots=True)
class Term:
    """
    The output side of a terminal: a stream and what it supports.

    Message channels expose their terminal as
    :attr:`yuio.io.MessageChannelBase.term`. To get one over an arbitrary
    stream, use :func:`get_term_from_stream`.

    """

    ostream: _t.TextIO
    """
    Terminal's output stream.

    """

    color_support: ColorSupport = dataclasses.field(
        default=ColorSupport.NONE, kw_only=True
    )
    """
    Terminal's capability for coloring output.

    """

    ostream_is_tty: bool = dataclasses.field(default=False, kw_only=True)
    """
    Output is connected to a terminal.

    Note that output being connected to a TTY doesn't mean that it's interactive:
    this process can be in background, or in a continuous integration run.

    """

    terminal_theme: TerminalTheme | None = dataclasses.field(default=None, kw_only=True)
    """
    Terminal's default foreground, background, and text colors.

    """

    is_unicode: bool = dataclasses.field(default=False, kw_only=True)
    """
    Terminal's output supports unicode characters.

    """

    @property
    def supports_colors(self) -> bool: ...   # the three properties, unchanged


@dataclass(frozen=True, slots=True)
class InteractiveTerm(Term):
    """
    A terminal with both an output and an input side. Widgets, prompts,
    editors and child processes take one.

    :attr:`~Term.color_support` and :attr:`~Term.is_unicode` describe the
    output stream.

    """

    istream: _t.TextIO
    """
    Terminal's input stream.

    """

    istream_is_tty: bool = dataclasses.field(default=False, kw_only=True)
    """
    Input is connected to a terminal.

    """

    is_same_device: bool = dataclasses.field(default=False, kw_only=True)
    """
    Output and input streams are one file: the terminal that shows a prompt
    is the one that reads the answer.

    """

    @property
    def is_tty(self) -> bool:
        """
        Return :data:`True` if input and output are one terminal. In this mode
        we can interact with the user by writing and reading lines of text.

        """

        return self.ostream_is_tty and self.istream_is_tty and self.is_same_device

    @property
    def can_run_widgets(self) -> bool:
        """
        Return :data:`True` if input and output are one terminal and colors
        are supported. In this mode we can run interactive widgets.

        """

        return self.color_support >= ColorSupport.ANSI and self.is_tty
```

Delete `make_dummy` and the `from yuio.util import ClosedIO as _ClosedIO` import. Add `"InteractiveTerm"` to `__all__` and `.. autoclass:: InteractiveTerm\n   :members:` to the module docstring after `Term`.

- [ ] **Step 4: Overloads on `get_term_from_stream`, typed `get_tty`**

```python
@_t.overload
def get_term_from_stream(
    ostream: _t.TextIO, /, *, allow_env_overrides: bool = False
) -> Term: ...
@_t.overload
def get_term_from_stream(
    ostream: _t.TextIO, istream: _t.TextIO, /, *, allow_env_overrides: bool = False
) -> InteractiveTerm: ...
def get_term_from_stream(
    ostream: _t.TextIO,
    istream: _t.TextIO | None = None,
    /,
    *,
    allow_env_overrides: bool = False,
) -> Term:
    """
    Query info about a terminal attached to the given stream.

    :param ostream:
        output stream.
    :param istream:
        input stream. If given, the result is an :class:`InteractiveTerm`.
    :param allow_env_overrides:
        honor environment variables and CLI flags when determining capabilities
        of streams.

    """

    is_unicode = stream_is_unicode(ostream)

    _prepare_color_policy()

    ostream_is_tty = _ostream_is_tty(ostream)
    if ostream_is_tty:
        _prepare_terminal_theme()

    if ostream_is_tty or (_EXPLICIT_COLOR_SUPPORT is not None and allow_env_overrides):
        color_support = _COLOR_SUPPORT
    else:
        color_support = ColorSupport.NONE

    if _env_flag_is_set("YUIO_FORCE_FULL_TERM_SUPPORT"):
        # Set when recording docs demos.
        color_support = ColorSupport.ANSI_TRUE
        is_unicode = True

    if istream is None:
        return Term(
            ostream,
            color_support=color_support,
            ostream_is_tty=ostream_is_tty,
            terminal_theme=_TERMINAL_THEME,
            is_unicode=is_unicode,
        )
    return InteractiveTerm(
        ostream,
        istream,
        color_support=color_support,
        ostream_is_tty=ostream_is_tty,
        istream_is_tty=_istream_is_tty(istream),
        is_same_device=_same_device(ostream, istream),
        terminal_theme=_TERMINAL_THEME,
        is_unicode=is_unicode,
    )
```

`get_tty() -> InteractiveTerm | None` keeps its body; the return type is now the overload's.

- [ ] **Step 5: `ReprContext.make_dummy` builds its own terminal**

In `yuio/string.py`:

```python
        return ReprContext(
            term=yuio.term.Term(yuio.util.ClosedIO(), is_unicode=is_unicode),
            theme=yuio.theme.Theme(),
            width=80,
        )
```

Add `import yuio.util` to `yuio/string.py` if it is not already imported (check for a circular import: `yuio.util` must not import `yuio.string` at module level; if it does, import inside the method).

- [ ] **Step 6: Run the term tests**

Run: `uv run pytest test/test_term.py test/test_public_exports.py -x -q`
Expected: PASS for the new tests; other files will fail until Task 7 (they construct `Term(a, b)`). Do not run the whole suite yet.

- [ ] **Step 7: Commit**

```bash
git add yuio/term.py yuio/string.py test/test_term.py
git commit -m "Split Term into Term and InteractiveTerm"
```

### Task 7: Consumers move to the split types; prompts read their device from `_prompt_io`

**Files:**
- Modify: `yuio/io.py` (`_build_channel` 645–651 → `_make_channel`, `_wait_for_foreground` 1558, `_question_channel` 1639 → `_prompt_io`, `_ask` 1698–1838, `_readline`/`_read`/`_getpass` 1840–1962, `wait_for_user` 2011, `edit` 2117, `shell` 2287, `_Output.__init__`/`term` 4874–4908, `_should_draw_interactive_tasks` 5123), `yuio/widget.py` (`RenderContext.__init__` 483, `Widget.run` 1492, doctests 617/868/1033), `yuio/dbg.py` (308–314), `yuio/scripts/showkey.py:33`, `examples/widgets/*.py`, `.agents/skills/yuio/references/widgets.md:47`, `io-output.md`, `CHANGELOG.md`
- Test: `test/conftest.py`, root `conftest.py`, `test/test_io.py`, `test/test_theme.py`, `test/test_doc.py`, `test/test_string.py`, `test/test_exec.py`

**Interfaces:**
- Produces: `yuio.io.get_term() -> InteractiveTerm` (interim: `_output().term`); `_PromptIo(channel: MessageChannelBase, term: InteractiveTerm)`; `_prompt_io(prompt_state: _PromptState) -> _PromptIo`; `_make_channel(term: Term, task_ostream: TextIO) -> MessageChannelBase` applying `not detect_ci()`; `_readline(io: _PromptIo)`, `_read(io, prompt)`, `_getpass(io, prompt)`, `_wait_for_foreground(io)`; `Widget.run(term: InteractiveTerm, theme)`; `RenderContext(term: Term, theme)`; test helper `make_term(ostream, istream, **overrides) -> InteractiveTerm` with `is_same_device=True`.

- [ ] **Step 1: Write the failing tests**

`test/test_io.py`, new class near `TestWhichChannelsReachTheTaskTerminal`:

```python
class TestCiRuleAtTheChannel:
    def test_in_ci_a_terminal_stream_still_gets_a_plain_channel(
        self, term: yuio.term.InteractiveTerm, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("GITHUB_ACTIONS", "true")
        monkeypatch.setattr(yuio.term, "_IN_CI", None)

        assert term.ostream_is_tty is True
        channel = yuio.io._make_channel(term, term.ostream)

        assert type(channel) is yuio.io.MessageChannel

    def test_outside_ci_the_same_stream_gets_a_display_channel(
        self, term: yuio.term.InteractiveTerm
    ):
        channel = yuio.io._make_channel(term, term.ostream)

        assert isinstance(channel, yuio.io._DisplayChannel)


class TestGetTerm:
    def test_get_term_is_the_default_channels_terminal(self):
        assert yuio.io.get_term() is yuio.io.stderr.term

    def test_get_term_is_interactive(self):
        assert isinstance(yuio.io.get_term(), yuio.term.InteractiveTerm)
```

- [ ] **Step 2: Rewrite the fixtures**

`test/conftest.py`:

```python
def make_term(
    ostream: _t.TextIO, istream: _t.TextIO, **overrides: _t.Any
) -> yuio.term.InteractiveTerm:
    # A full-featured terminal unless `overrides` says otherwise.
    kwargs: dict[str, _t.Any] = dict(
        color_support=yuio.term.ColorSupport.ANSI_TRUE,
        ostream_is_tty=True,
        istream_is_tty=True,
        is_same_device=True,
        is_unicode=True,
    )
    kwargs.update(overrides)
    return yuio.term.InteractiveTerm(ostream, istream, **kwargs)


@pytest.fixture
def term(ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.InteractiveTerm:
    return make_term(ostream, istream)
```

Change every `yuio.term.Term` annotation in `test/conftest.py` that names the fixture's terminal (the `rc`, `ctx`, `io_mocker_factory`, `widget_checker_factory`, `install_output`, `_install_io_state`, `setup_io`, `IOMocker.__init__`/`mock`, `WidgetChecker.check` signatures, `_KeyboardEventStream`) to `yuio.term.InteractiveTerm`. In `_install_io_state` the two `get_term_from_stream(stderr, sys.stdin, allow_env_overrides=True)` calls already return `InteractiveTerm` through the overload. `_REDIRECTED_OUTPUT` in `test/test_io.py` (~1562) may set `ostream_is_tty=False`; it needs no `is_same_device` change.

Rewrite the direct constructions. Find them:

```bash
grep -n "Term(" test/*.py conftest.py | grep -v "InteractiveTerm\|make_term\|Term\.make_dummy"
```

Rules: a two-argument `Term(a, b)` whose second argument is an input stream becomes `InteractiveTerm(a, b)`; add `is_same_device=True` where the test also sets `istream_is_tty=True` (prompts and widgets need `is_tty`); a construction whose input side is never read becomes `Term(a)`; `Term.make_dummy()` becomes `yuio.string.ReprContext.make_dummy().term` where a term is needed only for formatting, or `yuio.term.Term(yuio.util.ClosedIO())`. Concretely: `test/test_io.py` ~1655 `MessageChannel(Term.make_dummy())` → `MessageChannel(yuio.term.Term(yuio.util.ClosedIO()))`; ~1670/1686 `Term(handle, handle)` → `Term(handle)`; ~1926 `Term(other, _MockedIStream(), ostream_is_tty=True)` → `InteractiveTerm(...)`; ~2427 `task_term = Term(...)` → `InteractiveTerm`; ~2467 `install_output(Term(plain, _MockedIStream()))` → `InteractiveTerm`; ~4079/5001 `return Term(...)` in fixtures → `InteractiveTerm`; ~7805–7991 the channel tests over `Term(stream, stream)` → `Term(stream)`; ~8048 `Term(ostream, ostream, is_unicode=True)` → `Term(ostream, is_unicode=True)`; ~8238/8288 `Term(log, _MockedIStream(), ostream_is_tty=True)` → `InteractiveTerm(...)`; ~8834 `cannot_draw = Term(...)` → `InteractiveTerm`. `test/test_theme.py` ~529–607 `Term(None, None, ...)` → `Term(None, ...)  # type: ignore`. `test/test_doc.py:109` → `Term(term.ostream, color_support=..., ostream_is_tty=False)`. `test/test_string.py:6286` → `Term(ostream)`. `test/test_exec.py` uses `yuio.io.stderr.term` only, fine.

Root `conftest.py`: no `Term(` construction; unchanged in this task.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -x -q -k "CiRule or GetTerm"`
Expected: FAIL (`_make_channel`, `get_term` missing).

- [ ] **Step 4: `_make_channel`, the CI rule, `get_term`**

Replace `_build_channel`:

```python
def _make_channel(term: yuio.term.Term, task_ostream: _t.TextIO) -> MessageChannelBase:
    # Only writes to the task terminal go through the display, and tasks are
    # never drawn in CI.
    if (
        term.ostream_is_tty
        and not yuio.term.detect_ci()
        and yuio.term._same_device(term.ostream, task_ostream)
    ):
        return _DisplayChannel(term)
    return MessageChannel(term)
```

Update the two calls in `_build_output` to `_make_channel(err_term, err_term.ostream)` / `_make_channel(out_term, err_term.ostream)` and the one in `test/conftest.py::_install_io_state` (plus the `slow_build_channel` monkeypatch at `test/test_io.py:421–430`, which now patches `_make_channel` with signature `(term, task_ostream)`).

`_Output._should_draw_interactive_tasks`:

```python
        should_draw_interactive_tasks = (
            self._term.color_support >= yuio.term.ColorSupport.ANSI
            and self._term.ostream_is_tty
            and not yuio.term.detect_ci()
            and yuio.term._is_foreground(self._term.ostream)
        )
```

`_Output.__init__(self, term: yuio.term.InteractiveTerm, ...)`, `self._term: yuio.term.InteractiveTerm`, `def term(self) -> yuio.term.InteractiveTerm`.

Add after `get_theme()`:

```python
def get_term() -> yuio.term.InteractiveTerm:
    """
    Get the terminal Yuio prints to: the standard error stream paired with the
    standard input, with the program's color settings applied.

    Widget drivers take it: ``widget.run(yuio.io.get_term(), yuio.io.get_theme())``.

    """

    return _output().term
```

Add `"get_term"` to `__all__` of `yuio/io.py` and an `.. autofunction:: get_term` next to `get_theme` in the module docstring.

- [ ] **Step 5: `_PromptIo` and `_prompt_io`**

Replace `_question_channel`:

```python
@dataclass(frozen=True, slots=True)
class _PromptIo:
    channel: MessageChannelBase
    """
    Where the prompt and the notices around it go. Prints past a pause:
    a queued prompt can't be answered.

    """

    term: yuio.term.InteractiveTerm
    """
    Where the answer is read from.

    """


def _prompt_io(prompt_state: _PromptState) -> _PromptIo:
    # `--interactive` moves the question to the tty when there is one;
    # otherwise it stays on stderr.
    if prompt_state is _PromptState.FORCED:
        tty = yuio.term.get_tty()
        if tty is not None:
            return _PromptIo(_DisplayChannel(tty, bypass_suspension=True), tty)
    term = _output().term
    return _PromptIo(_DisplayChannel(term, bypass_suspension=True), term)
```

(`dataclass` is imported in `yuio/io.py`? Check the imports; add `from dataclasses import dataclass` if absent.)

Rewrite the readers. `_wait_for_foreground`:

```python
def _wait_for_foreground(io: _PromptIo):
    # If the program is in the background, stop until `fg` brings it back.
    # Only makes sense when the question is on a terminal.
    term = io.term
    if not term.istream_is_tty or not term.ostream_is_tty:
        return

    # Stopping with nothing that can resume the program is a hang.
    if not yuio.term._may_stop_on(term.ostream):
        return

    _place_notice(
        io.channel,
        "User input is requested in background process, use `fg %s` to resume",
        os.getpid(),
    )
    yuio.term._pause()
```

`_ask`: `state = _prompt_state()` is already read once; replace `channel = _question_channel()` with `io = _prompt_io(state)`, then `channel = io.channel`, `ctx = channel.make_repr_context()`, `use_widget = io.term.can_run_widgets`, `_wait_for_foreground(io)`, `widget.run(io.term, ctx.theme)`, `do_input(io, prompt)`. `wait_for_user`: `io = _prompt_io(_prompt_state())`, same substitutions. `edit`/`shell`: `io = _prompt_io(_prompt_state())`, `term = io.term`, `_wait_for_foreground(io)`; the `channel` local is no longer used there, remove it.

```python
def _readline(io: _PromptIo) -> str:
    # Empty string means EOF; a blank line still has its line ending.
    line = io.term.istream.readline()
    if not line:
        raise EOFError("end of input")
    return line.rstrip("\r\n")
```

`_read(io, prompt)`, `_getpass(io, prompt)`, `_getpass_fallback(io, prompt)`, `_do_read(io, prompt, echo)` on all three platform branches: replace `channel.term` with `io.term`, `channel.info/warning` with `io.channel.info/warning`, and `_readline(channel)` with `_readline(io)`.

- [ ] **Step 6: Widgets, dbg, drivers, docs**

`yuio/widget.py`: import `InteractiveTerm as _InteractiveTerm` beside `_Term`; `Widget.run(self, term: _InteractiveTerm, theme: _Theme, /)`; the three doctests become `>>> term = _InteractiveTerm(sys.stdout, sys.stdin)` (the module already aliases `_Term`; add the alias in the same `from yuio.term import ...` line). `RenderContext` keeps `_Term`.

`yuio/dbg.py:308`: `term = yuio.io.get_term()`; the six report lines stay valid (they read `istream`, `terminal_theme`).

`yuio/scripts/showkey.py:33`, `examples/widgets/{choice,completion,completion_file,help,input,multiselect,vertical_layout}.py`, `.agents/skills/yuio/references/widgets.md:47`: `term = yuio.io.get_term()`. Add a line to `io-output.md` near the `get_term_from_stream` block: "`yuio.io.get_term() -> InteractiveTerm` is the terminal Yuio prints to, for widget drivers."

`CHANGELOG.md`:

```markdown
- 💥 `yuio.term.Term` now describes only the output side of a terminal
  (`ostream`, `color_support`, `ostream_is_tty`, `is_unicode`). The input side
  lives on the new `yuio.term.InteractiveTerm` (`istream`, `istream_is_tty`,
  `is_same_device`, `is_tty`, `can_run_widgets`), which widgets, prompts, editors
  and child processes take. `Term.make_dummy` is gone. `ostream_is_tty` and
  `istream_is_tty` are plain device facts: in CI they are `True` on a real
  terminal, while tasks and prompts still behave as before because the CI rule
  is applied where they are drawn. A pair of streams on two different terminals
  can no longer run widgets. Widget drivers get their terminal from the new
  `yuio.io.get_term()` instead of `yuio.io.stderr.term`.
```

- [ ] **Step 7: Run the tests, including the job-control classes, then the unit gate**

Run: `uv run pytest test/test_io.py -x -q`
Expected: PASS.

Run: `uv run pytest test/test_io.py -q -m '' -k "JobControl or Stopping or AForcedQuestion or AChildAcrossTwoTerminals"`
Expected: PASS (these are slow tests off the default marker; they must run here and again after Unit 4).

Run: `poe test && poe lint && poe type && poe doc`
Expected: all green. The type checkers are what prove every `istream`/`can_run_widgets` read off a channel's term was moved; fix any `reportAttributeAccessIssue` they raise by routing that site through `_prompt_io`.

- [ ] **Step 8: Comment self-review, then commit**

```bash
git add -A
git commit -m "Route prompts, widgets and drivers through InteractiveTerm"
```

---
## Unit 4: Policy moves into the io state

Unit 4 is four tasks. Tasks 8 and 9 leave the suite red on purpose (the io layer still calls removed names); Task 10 is independent; Task 11 makes everything green. Run only the named test files between them and the full gate at the end of Task 11.

### Task 8: `yuio.term` keeps device facts and one private resolver

**Files:**
- Modify: `yuio/term.py` (globals 110–131, `get_tty` 526, `get_term_from_stream` 585, `_prepare_color_policy`/`_resolve_color_support`/`_explicit_interactive` 651–691, `_prepare_terminal_theme`/`_interrogate_terminal` 693–738, scanners and tables 917–1004, `__all__`, docstring)
- Test: `test/test_term.py`

**Interfaces:**
- Produces:

```python
class _TermSupport(_t.NamedTuple):
    color_support: ColorSupport
    is_unicode: bool | None          # True when forced, None = detect from the stream

def _resolve_term_support(color_support: ColorSupport | bool | None, ostream: TextIO, /) -> _TermSupport
def get_term_from_stream(ostream, /, *, color_support: ColorSupport | bool = ColorSupport.NONE, is_unicode: bool | None = None) -> Term
def get_interactive_term_from_streams(ostream, istream, /, *, color_support: ColorSupport | bool = ColorSupport.NONE, is_unicode: bool | None = None) -> InteractiveTerm
def get_tty(*, color_support: ColorSupport | bool | None = None) -> InteractiveTerm | None
```

Removed: `_COLOR_POLICY_PERFORMED`, `_EXPLICIT_COLOR_SUPPORT`, `_COLOR_SUPPORT`, `_INTERACTIVE_POLICY_PERFORMED`, `_EXPLICIT_INTERACTIVE`, `_COLOR_FLAG`, `_NO_COLOR_FLAG`, `_INTERACTIVE_FLAG`, `_NO_INTERACTIVE_FLAG`, `_COLOR_SETTINGS`, `_INTERACTIVE_SETTINGS`, `_parse_color_setting`, `_parse_interactive_setting`, `_detect_explicit_color_settings`, `_detect_explicit_interactive_setting`, `_prepare_color_policy`, `_resolve_color_support`, `_explicit_interactive`. Task 9 recreates the flag constants, tables and parsers in `yuio/app.py`. The palette globals and `_prepare_terminal_theme` stay until Task 12.

- [ ] **Step 1: Write the failing tests**

In `test/test_term.py`, delete `test_parse_color_setting_*`, `test_detect_explicit_color_settings`, `test_parse_interactive_setting_*`, `test_detect_explicit_interactive_setting` and their parametrize tables (Task 9 moves the tables to `test/test_app.py`; copy them to a scratch file first so nothing is lost). Replace `TestColorSupportFromStream` and `TestForcedFullTermSupport` with:

```python
_COLOR_ENV = ("FORCE_COLOR", "NO_COLOR", "FORCE_NO_COLOR", "TERM", "COLORTERM", "YUIO_FORCE_FULL_TERM_SUPPORT")


@pytest.fixture
def clean_color_env(monkeypatch: pytest.MonkeyPatch):
    for name in _COLOR_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(yuio.term, "_IN_CI", False)


@pytest.mark.usefixtures("clean_color_env")
class TestResolveTermSupport:
    @pytest.mark.parametrize(
        ("env", "flag", "is_tty", "expected"),
        [
            ({}, None, True, yuio.color.ColorSupport.NONE),
            ({"COLORTERM": "truecolor"}, None, True, yuio.color.ColorSupport.ANSI_TRUE),
            ({"COLORTERM": "truecolor"}, None, False, yuio.color.ColorSupport.NONE),
            ({"NO_COLOR": "1", "COLORTERM": "truecolor"}, None, True, yuio.color.ColorSupport.NONE),
            ({"FORCE_NO_COLOR": "1"}, None, True, yuio.color.ColorSupport.NONE),
            ({"FORCE_COLOR": "1"}, None, False, yuio.color.ColorSupport.ANSI),
            ({"FORCE_COLOR": "1", "COLORTERM": "truecolor"}, None, False, yuio.color.ColorSupport.ANSI_TRUE),
            ({"NO_COLOR": "1", "FORCE_COLOR": "1"}, None, True, yuio.color.ColorSupport.NONE),
            ({}, True, False, yuio.color.ColorSupport.ANSI),
            ({"COLORTERM": "truecolor"}, True, False, yuio.color.ColorSupport.ANSI_TRUE),
            ({"COLORTERM": "truecolor"}, False, True, yuio.color.ColorSupport.NONE),
            ({"NO_COLOR": "1"}, True, True, yuio.color.ColorSupport.ANSI),
            ({"FORCE_COLOR": "1"}, False, True, yuio.color.ColorSupport.NONE),
            ({"COLORTERM": "truecolor"}, yuio.color.ColorSupport.ANSI_256, True, yuio.color.ColorSupport.ANSI_256),
            ({"NO_COLOR": "1"}, yuio.color.ColorSupport.ANSI_TRUE, False, yuio.color.ColorSupport.ANSI_TRUE),
        ],
    )
    def test_the_table(self, monkeypatch, env, flag, is_tty, expected):
        for k, v in env.items():
            monkeypatch.setenv(k, v)
        with mock_term_io(o_tty=is_tty) as (ostream, _):
            support = yuio.term._resolve_term_support(flag, ostream)

        assert support.color_support is expected
        assert support.is_unicode is None

    @pytest.mark.parametrize("flag", [None, True, False, yuio.color.ColorSupport.ANSI])
    def test_full_term_support_wins_over_everything(self, monkeypatch, flag):
        monkeypatch.setenv("YUIO_FORCE_FULL_TERM_SUPPORT", "1")
        monkeypatch.setenv("NO_COLOR", "1")
        with mock_term_io(o_tty=False) as (ostream, _):
            support = yuio.term._resolve_term_support(flag, ostream)

        assert support.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert support.is_unicode is True

    def test_a_falsy_full_term_support_is_not_set(self, monkeypatch):
        monkeypatch.setenv("YUIO_FORCE_FULL_TERM_SUPPORT", "0")
        with mock_term_io(o_tty=False) as (ostream, _):
            support = yuio.term._resolve_term_support(None, ostream)

        assert support.color_support is yuio.color.ColorSupport.NONE
        assert support.is_unicode is None

    def test_nothing_is_cached_between_calls(self, monkeypatch):
        with mock_term_io(o_tty=True) as (ostream, _):
            first = yuio.term._resolve_term_support(None, ostream)
            monkeypatch.setenv("COLORTERM", "truecolor")
            second = yuio.term._resolve_term_support(None, ostream)

        assert first.color_support is yuio.color.ColorSupport.NONE
        assert second.color_support is yuio.color.ColorSupport.ANSI_TRUE


@pytest.mark.usefixtures("clean_color_env")
class TestStreamConstructorsReadNoEnvironment:
    def test_a_terminal_stream_is_plain_by_default(self, monkeypatch):
        monkeypatch.setenv("COLORTERM", "truecolor")
        monkeypatch.setenv("FORCE_COLOR", "1")
        with mock_term_io(o_tty=True) as (ostream, istream):
            term = yuio.term.get_term_from_stream(ostream)
            iterm = yuio.term.get_interactive_term_from_streams(ostream, istream)

        assert term.color_support is yuio.color.ColorSupport.NONE
        assert iterm.color_support is yuio.color.ColorSupport.NONE
        assert term.ostream_is_tty is True

    def test_true_is_ansi_and_false_is_none(self):
        stream = io.StringIO()
        assert (
            yuio.term.get_term_from_stream(stream, color_support=True).color_support
            is yuio.color.ColorSupport.ANSI
        )
        assert (
            yuio.term.get_term_from_stream(stream, color_support=False).color_support
            is yuio.color.ColorSupport.NONE
        )

    def test_a_level_is_used_as_given(self):
        term = yuio.term.get_term_from_stream(
            io.StringIO(), color_support=yuio.color.ColorSupport.ANSI_256
        )
        assert term.color_support is yuio.color.ColorSupport.ANSI_256

    def test_full_term_support_does_not_reach_an_arbitrary_stream(self, monkeypatch):
        monkeypatch.setenv("YUIO_FORCE_FULL_TERM_SUPPORT", "1")
        stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")

        term = yuio.term.get_term_from_stream(stream)

        assert term.color_support is yuio.color.ColorSupport.NONE
        assert term.is_unicode is False

    def test_unicode_is_detected_unless_stated(self):
        stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
        assert yuio.term.get_term_from_stream(stream).is_unicode is False
        assert yuio.term.get_term_from_stream(stream, is_unicode=True).is_unicode is True

    def test_none_is_not_a_color_level_here(self):
        with pytest.raises((TypeError, ValueError)):
            yuio.term.get_term_from_stream(io.StringIO(), color_support=None)  # type: ignore


@pytest.mark.usefixtures("clean_color_env")
class TestGetTtyColor:
    @pytest.fixture(autouse=True)
    def a_tty(self, monkeypatch, tmp_path):
        path = tmp_path / "tty"
        path.write_text("")
        self.handle = open(path, "r+")
        monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", True)
        monkeypatch.setattr(yuio.term, "_TTY_OSTREAM", self.handle)
        monkeypatch.setattr(yuio.term, "_TTY_ISTREAM", self.handle)
        monkeypatch.setattr(yuio.term, "_ostream_is_tty", lambda *_: True)
        monkeypatch.setattr(yuio.term, "_istream_is_tty", lambda *_: True)
        yield
        self.handle.close()

    def test_a_bare_get_tty_reads_the_environment(self, monkeypatch):
        monkeypatch.setenv("COLORTERM", "truecolor")
        tty = yuio.term.get_tty()
        assert tty is not None
        assert tty.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert tty.is_same_device is True

    def test_the_flag_reaches_get_tty_only_as_an_argument(self, monkeypatch):
        monkeypatch.setenv("COLORTERM", "truecolor")
        monkeypatch.setattr("sys.argv", ["prog", "--no-color"])
        assert yuio.term.get_tty().color_support is yuio.color.ColorSupport.ANSI_TRUE  # type: ignore
        assert (
            yuio.term.get_tty(color_support=False).color_support  # type: ignore
            is yuio.color.ColorSupport.NONE
        )
```

`TestInterrogationFailure` (~766): its fixture sets `_COLOR_POLICY_PERFORMED`/`_COLOR_SUPPORT`; delete those two `setattr` lines and set `monkeypatch.setenv("COLORTERM", "truecolor")` instead (the interim `_interrogate_terminal` resolves the tty's colour from the environment). `TestPublicationOrder` needs no change; it now checks `_prepare_tty`, `_prepare_terminal_theme` and `_enable_vt_processing`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_term.py -x -q -k "ResolveTermSupport or ReadNoEnvironment or GetTtyColor"`
Expected: FAIL (`_resolve_term_support` missing).

- [ ] **Step 3: The resolver and the constructors**

Delete the policy globals (`_COLOR_POLICY_PERFORMED` … `_EXPLICIT_INTERACTIVE`) and everything listed under "Removed" above. Add:

```python
class _TermSupport(_t.NamedTuple):
    color_support: ColorSupport
    is_unicode: bool | None


def _resolve_term_support(
    color_support: ColorSupport | bool | None, ostream: _t.TextIO, /
) -> _TermSupport:
    # `None` means "ask the environment"; a value is the `--color` flag or a
    # caller's decision. Only the process's own terminals come through here.
    if _env_flag_is_set("YUIO_FORCE_FULL_TERM_SUPPORT"):
        # Set when recording docs demos.
        return _TermSupport(ColorSupport.ANSI_TRUE, True)

    if color_support is None:
        if "NO_COLOR" in os.environ or "FORCE_NO_COLOR" in os.environ:
            color_support = False
        elif "FORCE_COLOR" in os.environ:
            color_support = True

    if color_support is False:
        level = ColorSupport.NONE
    elif color_support is True:
        level = max(ColorSupport.ANSI, _detect_color_support_from_env())
    elif color_support is None:
        if not _ostream_is_tty(ostream):
            return _TermSupport(ColorSupport.NONE, None)
        level = _detect_color_support_from_env()
    else:
        level = color_support

    # Always enable VT processing, but only raise a level we detected ourselves.
    vt_processing = os.name == "nt" and _enable_vt_processing()
    if vt_processing and (color_support is None or color_support is True):
        level = ColorSupport.ANSI_TRUE

    return _TermSupport(level, None)


def _as_color_support(color_support: ColorSupport | bool) -> ColorSupport:
    if color_support is True:
        return ColorSupport.ANSI
    if color_support is False:
        return ColorSupport.NONE
    if not isinstance(color_support, ColorSupport):
        raise TypeError(f"color_support must be a ColorSupport or a bool, got {color_support!r}")
    return color_support


def get_term_from_stream(
    ostream: _t.TextIO,
    /,
    *,
    color_support: ColorSupport | bool = ColorSupport.NONE,
    is_unicode: bool | None = None,
) -> Term:
    """
    Describe the terminal attached to an output stream.

    Nothing is read from the environment: the stream is plain unless you say
    otherwise, because ``TERM`` describes the controlling terminal, not a
    stream you were handed, and ``NO_COLOR`` and ``--color`` describe the
    process, whose terminals :mod:`yuio.io` builds. On Windows, VT processing
    is enabled for the console.

    :param ostream:
        output stream.
    :param color_support:
        colour level to record: a :class:`ColorSupport`, :data:`True` for
        :attr:`~ColorSupport.ANSI`, :data:`False` for none.
    :param is_unicode:
        whether the stream takes unicode. If not given, detected from the
        stream's encoding.

    """

    if os.name == "nt":
        _enable_vt_processing()
    ostream_is_tty = _ostream_is_tty(ostream)
    if ostream_is_tty:
        _prepare_terminal_theme()
    return Term(
        ostream,
        color_support=_as_color_support(color_support),
        ostream_is_tty=ostream_is_tty,
        terminal_theme=_TERMINAL_THEME,
        is_unicode=stream_is_unicode(ostream) if is_unicode is None else is_unicode,
    )


def get_interactive_term_from_streams(
    ostream: _t.TextIO,
    istream: _t.TextIO,
    /,
    *,
    color_support: ColorSupport | bool = ColorSupport.NONE,
    is_unicode: bool | None = None,
) -> InteractiveTerm:
    """
    Describe the terminal attached to a pair of streams. See
    :func:`get_term_from_stream` for the arguments; this function also records
    whether the two streams are one device.

    """

    term = get_term_from_stream(ostream, color_support=color_support, is_unicode=is_unicode)
    return InteractiveTerm(
        ostream,
        istream,
        color_support=term.color_support,
        ostream_is_tty=term.ostream_is_tty,
        terminal_theme=term.terminal_theme,
        is_unicode=term.is_unicode,
        istream_is_tty=_istream_is_tty(istream),
        is_same_device=_same_device(ostream, istream),
    )


def get_tty(
    *, color_support: ColorSupport | bool | None = None
) -> InteractiveTerm | None:
    """
    Query info about TTY.

    On Unix, this returns terminal connected to ``/dev/tty``. On Windows, this returns
    terminal connected to ``CONIN$``/``CONOUT$``.

    Returns :data:`None` if either side of the TTY can't be opened, or if the two sides
    are different devices.

    :param color_support:
        colour setting to apply: :data:`None` resolves it from ``NO_COLOR``,
        ``FORCE_COLOR``, ``TERM`` and ``COLORTERM``; :data:`True`, :data:`False`
        or a :class:`ColorSupport` is the program's own decision, for example
        from a ``--color`` flag.

    .. note::

        Prefer using ``stderr`` for normal IO: your users expect to be able to redirect
        messages from your program.

        Only use ``/dev/tty`` for querying passwords or other things that must not
        be redirected.

    """

    _prepare_tty()
    if _TTY_OSTREAM is None or _TTY_ISTREAM is None:
        return None
    if not _same_device(_TTY_OSTREAM, _TTY_ISTREAM):
        return None
    support = _resolve_term_support(color_support, _TTY_OSTREAM)
    return get_interactive_term_from_streams(
        _TTY_OSTREAM,
        _TTY_ISTREAM,
        color_support=support.color_support,
        is_unicode=support.is_unicode,
    )
```

The interim `_prepare_terminal_theme` loses its `_prepare_color_policy()` call, and `_interrogate_terminal` replaces `if _COLOR_SUPPORT < ColorSupport.ANSI` with `if _resolve_term_support(None, _TTY_OSTREAM).color_support < ColorSupport.ANSI`. Both leave in Task 12. Update the `_LOCK` comment (110–111): "Reentrant: opening the tty enables VT processing, and both take this lock." Add `"get_interactive_term_from_streams"` to `__all__` and `.. autofunction:: get_interactive_term_from_streams` to the docstring; drop the sentence about the `--color` flag from the module docstring if present.

- [ ] **Step 4: Run the term tests**

Run: `uv run pytest test/test_term.py -x -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add yuio/term.py test/test_term.py
git commit -m "yuio.term resolves colour per call through one private resolver"
```

### Task 9: `yuio.app` scans the command line and passes the flags to `setup`

**Files:**
- Modify: `yuio/app.py` (`_PreScannedOption` 1572–1714, `App.run` 1246–1319)
- Test: `test/test_app.py`

**Interfaces:**
- Produces: `yuio.app._prescan(args: list[str]) -> tuple[ColorSupport | bool | None, bool | None]`; constants `_COLOR_FLAG`, `_NO_COLOR_FLAG`, `_INTERACTIVE_FLAG`, `_NO_INTERACTIVE_FLAG`; `_COLOR_SETTINGS`, `_INTERACTIVE_SETTINGS`; `_parse_color_setting`, `_parse_interactive_setting`. `App.run` calls `yuio.io.setup(theme=self.theme, color=color, interactive=interactive, wrap_stdio=True)`, which exists after Task 11; until then `test_app.py` tests that run an app fail at that call. Only the `_prescan` tests need to pass in this task.

- [ ] **Step 1: Write the failing tests**

In `test/test_app.py`, add (the tables are the ones deleted from `test/test_term.py` in Task 8, minus the environment column, which now belongs to the resolver):

```python
@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["--color"], True),
        (["--no-color"], False),
        (["--color=yes"], True),
        (["--color=true"], True),
        (["--color=1"], True),
        (["--colors=false"], None),
        (["--color=no"], False),
        (["--color=0"], False),
        (["--color=ansi"], yuio.color.ColorSupport.ANSI),
        (["--color=ansi256"], yuio.color.ColorSupport.ANSI_256),
        (["--color=ansi-256"], yuio.color.ColorSupport.ANSI_256),
        (["--color=ansi-true"], yuio.color.ColorSupport.ANSI_TRUE),
        (["--", "--color"], None),
        (["--color=false", "--", "--color=true"], False),
        (["--color", "false"], True),
        (["--no-color", "true"], False),
        (["--color=y"], True),
        (["--color=n"], False),
        (["--color=maybe"], None),
        (["--color=t-r-u-e"], None),
        (["--color=y_e_s"], None),
        ([], None),
    ],
)
def test_prescan_color(argv, expected):
    assert yuio.app._prescan(argv)[0] is expected


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        ([], None),
        (["--interactive"], True),
        (["--no-interactive"], False),
        (["--interactive=1"], True),
        (["--interactive=y"], True),
        (["--interactive=yes"], True),
        (["--interactive=true"], True),
        (["--interactive=0"], False),
        (["--interactive=n"], False),
        (["--interactive=no"], False),
        (["--interactive=false"], False),
        (["--interactive=TRUE"], True),
        (["--no-interactive", "--interactive"], True),
        (["--interactive", "--no-interactive"], False),
        (["--interactive=maybe"], None),
        (["--no-interactive", "--interactive=maybe"], False),
        (["--interactive", "false"], True),
        (["--no-interactive", "true"], False),
        (["--", "--interactive"], None),
        (["--interactive", "--", "--no-interactive"], True),
    ],
)
def test_prescan_interactive(argv, expected):
    assert yuio.app._prescan(argv)[1] is expected


def test_prescan_reads_no_environment(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setenv("FORCE_COLOR", "1")
    assert yuio.app._prescan([]) == (None, None)


@pytest.mark.parametrize("value", ["TRUE", "Yes"])
def test_parse_color_setting_enables_colors(value):
    assert yuio.app._parse_color_setting(value) is True
```

Move the remaining `test_parse_color_setting_*` / `test_parse_interactive_setting_*` cases from the scratch copy over to `yuio.app._parse_*`. `TestInteractiveFlag.test_every_scanned_spelling_is_accepted` reads `yuio.term._INTERACTIVE_SETTINGS` → `yuio.app._INTERACTIVE_SETTINGS`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_app.py -x -q -k "prescan or parse_"`
Expected: FAIL (`_prescan` missing).

- [ ] **Step 3: Move the tables and scanners**

Add to `yuio/app.py` above `_PreScannedOption`:

```python
_COLOR_FLAG = "--color"
_NO_COLOR_FLAG = "--no-color"
_INTERACTIVE_FLAG = "--interactive"
_NO_INTERACTIVE_FLAG = "--no-interactive"

_COLOR_SETTINGS: dict[str, yuio.color.ColorSupport | bool] = {
    "1": True,
    "y": True,
    "yes": True,
    "true": True,
    "0": False,
    "n": False,
    "no": False,
    "false": False,
    "ansi": yuio.color.ColorSupport.ANSI,
    "ansi-256": yuio.color.ColorSupport.ANSI_256,
    "ansi256": yuio.color.ColorSupport.ANSI_256,
    "ansi_256": yuio.color.ColorSupport.ANSI_256,
    "ansi-true": yuio.color.ColorSupport.ANSI_TRUE,
    "ansitrue": yuio.color.ColorSupport.ANSI_TRUE,
    "ansi_true": yuio.color.ColorSupport.ANSI_TRUE,
}

_INTERACTIVE_SETTINGS: dict[str, bool] = {
    "1": True,
    "y": True,
    "yes": True,
    "true": True,
    "0": False,
    "n": False,
    "no": False,
    "false": False,
}


def _parse_color_setting(value: str) -> yuio.color.ColorSupport | bool | None:
    return _COLOR_SETTINGS.get(value.casefold())


def _parse_interactive_setting(value: str) -> bool | None:
    return _INTERACTIVE_SETTINGS.get(value.casefold())


def _prescan(
    args: list[str],
) -> tuple[yuio.color.ColorSupport | bool | None, bool | None]:
    # Can't use argparse: these settings apply before arguments are parsed,
    # so that the parser's own errors are already printed the right way.
    color: yuio.color.ColorSupport | bool | None = None
    interactive: bool | None = None

    for arg in args:
        if arg == "--":
            break
        elif arg == _COLOR_FLAG:
            color = True
        elif arg == _NO_COLOR_FLAG:
            color = False
        elif arg.startswith(_COLOR_FLAG + "="):
            value = _parse_color_setting(arg.split("=", maxsplit=1)[1])
            if value is not None:
                color = value
        elif arg == _INTERACTIVE_FLAG:
            interactive = True
        elif arg == _NO_INTERACTIVE_FLAG:
            interactive = False
        elif arg.startswith(_INTERACTIVE_FLAG + "="):
            value = _parse_interactive_setting(arg.split("=", maxsplit=1)[1])
            if value is not None:
                interactive = value

    return color, interactive
```

(`import yuio.color` at the top if missing.) In `_ColorOption`/`_InteractiveOption` replace `yuio.term._COLOR_FLAG` etc. with the module's own names, and the two `_parse` bodies with `_parse_color_setting(value)` / `_parse_interactive_setting(value)`. Rewrite the `_PreScannedOption` comment: "`_prescan` reads these settings before parsing; these options only check format and add help entries."

In `App.run`, replace the `setup` call:

```python
        color, interactive = _prescan(args)
        yuio.io.setup(
            theme=self.theme, color=color, interactive=interactive, wrap_stdio=True
        )
```

- [ ] **Step 4: Run the prescan tests**

Run: `uv run pytest test/test_app.py -x -q -k "prescan or parse_"`
Expected: PASS. (Tests that run an app fail until Task 11.)

- [ ] **Step 5: Commit**

```bash
git add yuio/app.py test/test_app.py
git commit -m "yuio.app pre-scans --color and --interactive and hands them to setup"
```

### Task 10: `MessageChannel` takes a `Term`; `from_stream` builds one over a stream

**Files:**
- Modify: `yuio/io.py` (`_as_term` 2462–2465, `MessageChannelBase.__init__`, `MessageChannel.__init__`/`make_repr_context`, `_DisplayChannel.__init__`)
- Modify: `docs/source/cookbook/print_to_file.rst`, `examples/cookbook/print_to_file.py`, `.agents/skills/yuio/references/io-output.md`
- Test: `test/test_io.py`

**Interfaces:**
- Produces: `MessageChannelBase(term, *, theme: Theme | None = None)` with `_theme` attribute and `theme` property (own theme or the base theme; base theme is `_output().theme` here, `_state().theme` after Task 11); `MessageChannel(term: Term, *, theme=None, multiline=None, highlighted=None, max_depth=None, width=MISSING)`; `MessageChannel.from_stream(ostream, /, *, color_support: ColorSupport | bool = ColorSupport.NONE, **kwargs)`.

- [ ] **Step 1: Write the failing tests**

`test/test_io.py`, in `TestMessageChannel`:

```python
    def test_a_channel_over_a_raw_stream_raises(self):
        with pytest.raises(TypeError):
            yuio.io.MessageChannel(io.StringIO())  # type: ignore

    def test_from_stream_builds_a_plain_terminal(self):
        stream = io.StringIO()
        channel = yuio.io.MessageChannel.from_stream(stream)
        assert channel.term.ostream is stream
        assert channel.term.color_support is yuio.term.ColorSupport.NONE

    def test_true_on_from_stream_is_plain_ansi(self, monkeypatch):
        monkeypatch.setenv("COLORTERM", "truecolor")
        channel = yuio.io.MessageChannel.from_stream(io.StringIO(), color_support=True)
        assert channel.term.color_support is yuio.term.ColorSupport.ANSI

    def test_from_stream_forwards_the_constructor_settings(self):
        stream = io.StringIO()
        yuio.io.MessageChannel.from_stream(stream, width=7).info("aaa bbb ccc")
        assert stream.getvalue() == "aaa bbb\nccc\n"

    def test_a_channel_without_a_theme_uses_the_base_theme(self):
        channel = yuio.io.MessageChannel(yuio.term.Term(io.StringIO()))
        assert channel.theme is yuio.io.get_theme()

    def test_an_explicit_theme_is_final(self):
        theme = yuio.theme.Theme()
        channel = yuio.io.MessageChannel(yuio.term.Term(io.StringIO()), theme=theme)
        assert channel.theme is theme
        assert channel.make_repr_context().theme is theme
```

Rewrite the existing tests that pass a raw stream: `test_a_channel_over_an_empty_looking_sink_writes_to_it`, `test_a_channel_over_a_codecs_writer_writes_to_it`, `test_a_channel_over_a_codecs_reader_writer_writes_to_it` (~7809–7840), `test_a_channel_over_a_stream_makes_a_context_over_a_terminal` (~7980), `TestColorOnDestinations.test_forced_color_does_not_reach_a_channel_built_over_a_stream` (~2784), and any `MessageChannel(sys.stderr)`-style site: use `MessageChannel.from_stream(...)`. `TestColorOnDestinations.test_forced_color_reaches_a_non_terminal_that_opted_in` → `from_stream(stream, color_support=True)` and expect the ANSI colour code. Tests monkeypatching `yuio.term._EXPLICIT_COLOR_SUPPORT` (2758–2808) set `monkeypatch.setenv("FORCE_COLOR", "1")` instead; `test_forced_color_reaches_a_redirected_standard_stream` needs the state of Task 11 and is finished there.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -x -q -k "TestMessageChannel"`
Expected: FAIL (`from_stream` missing; raw stream accepted).

- [ ] **Step 3: The theme field and the constructors**

`MessageChannelBase`:

```python
    _theme: yuio.theme.Theme | None

    def __init__(self, term: yuio.term.Term, *, theme: yuio.theme.Theme | None = None):
        self.enabled = True
        self.term = term
        self._theme = theme

    @property
    def theme(self) -> yuio.theme.Theme:
        """
        Theme this channel formats with: its own if it was given one,
        otherwise the theme from :func:`get_theme`.

        """

        theme = self._theme
        return theme if theme is not None else _output().theme

    def make_repr_context(self) -> yuio.string.ReprContext:
        ...
        return yuio.string.ReprContext(
            term=self.term, theme=self.theme, width=self._default_width()
        )
```

Add `.. autoattribute:: theme` to the class docstring and `:param theme:` "theme to format with; if not given, the theme from :func:`get_theme`." `MessageChannel`:

```python
    def __init__(
        self,
        term: yuio.term.Term,
        *,
        theme: yuio.theme.Theme | None = None,
        multiline: bool | None = None,
        highlighted: bool | None = None,
        max_depth: int | None = None,
        width: int | None | yuio.Missing = yuio.MISSING,
    ):
        super().__init__(term, theme=theme)

        self._repr_ctx_kwargs = {
            "multiline": multiline,
            "highlighted": highlighted,
            "max_depth": max_depth,
            "width": width,
        }
        # Reentrant: a destination's write may call back into this channel.
        self._write_lock = threading.RLock()

    @classmethod
    def from_stream(
        cls,
        ostream: _t.TextIO,
        /,
        *,
        color_support: yuio.term.ColorSupport | bool = yuio.term.ColorSupport.NONE,
        **kwargs: _t.Any,
    ) -> _t.Self:
        """
        Make a channel over an output stream. The stream is plain unless
        `color_support` says otherwise; see
        :func:`yuio.term.get_term_from_stream`. Keyword arguments are those of
        the constructor.

        """

        return cls(
            yuio.term.get_term_from_stream(ostream, color_support=color_support),
            **kwargs,
        )

    def make_repr_context(self) -> yuio.string.ReprContext:
        kwargs = dict(self._repr_ctx_kwargs)
        if kwargs["width"] is yuio.MISSING:
            kwargs["width"] = self._default_width()
        return yuio.string.ReprContext(term=self.term, theme=self.theme, **kwargs)
```

Rewrite the `:param term:` docstring: "where messages go, a :class:`~yuio.term.Term`. Use :meth:`from_stream` to build one over a raw stream." Delete `_as_term`. `_DisplayChannel.__init__(self, term: yuio.term.Term, *, bypass_suspension=False, **kwargs)`. `_LogTaskChannel.__init__` passes `theme=None` (default) and its `make_repr_context` is unchanged.

- [ ] **Step 4: Docs**

`examples/cookbook/print_to_file.py` and `docs/source/cookbook/print_to_file.rst`: `MessageChannel.from_stream(file, ...)`; where the cookbook said to build a `Term` with `allow_env_overrides=True`, say `from_stream(stream, color_support=True)`. `.agents/skills/yuio/references/io-output.md`: the `MessageChannel` signature block (~231) becomes the new constructor plus `from_stream`; the sentence about `allow_env_overrides` becomes "pass `color_support=` to `from_stream`"; the `get_term_from_stream` line (~289) becomes the two new signatures.

- [ ] **Step 5: Run the channel tests**

Run: `uv run pytest test/test_io.py -x -q -k "TestMessageChannel or ColorOnDestinations"`
Expected: PASS except `test_forced_color_reaches_a_redirected_standard_stream` (Task 11).

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "MessageChannel takes a Term and offers from_stream"
```

### Task 11: The io state owns the terminals, the channels, the display and the settings

**Files:**
- Modify: `yuio/io.py` (globals 579–586, `_output`/`_build_output` 597–651, `setup` 661–725, `get_theme` 727, `get_term`, `wrap_streams`…`orig_stdout` 775–899, `_prompt_state`/`_detect_prompt_state` 1590–1618, `_prompt_io`, `interactive` 1965, `_stderr_channel`/`_stdout_channel`/bypass accessors, `_DisplayChannel._print`, `SuspendOutput`, `Handler.emit`, `_Output` 4862–5203 → `_Display`), `yuio/dbg.py` (318–322)
- Modify: `test/conftest.py` (`fresh_output_layer`, `restore_wrapped_streams`, `install_output`, `_reset_terminal_resolution`, `_install_io_state`, `setup_io`), root `conftest.py` (`_setup`/`_teardown`)
- Modify: `docs/source/cookbook/print_to_file.rst`, `.agents/skills/yuio/references/app-cli.md`, `io-output.md`, `CHANGELOG.md`
- Test: `test/test_io.py`, `test/test_dbg.py`, `test/test_public_exports.py`

**Interfaces:**
- Produces:

```python
@dataclass(eq=False)
class _IoState:
    stderr_term: yuio.term.InteractiveTerm
    stdout_term: yuio.term.InteractiveTerm
    color: yuio.term.ColorSupport | bool | None
    interactive: bool | None
    theme: yuio.theme.Theme
    stderr_channel: MessageChannelBase
    stdout_channel: MessageChannelBase
    bypass_stderr: MessageChannelBase
    bypass_stdout: MessageChannelBase
    display: _Display | None = None
    _prompt_state: _PromptState | None = None     # under _IO_LOCK

_STATE: _IoState | None
def _state() -> _IoState                          # builds with defaults on first need; never adapts
def _configure(*, theme, color, interactive) -> _IoState
def _display() -> _Display                        # builds the display if absent
def setup(*, theme=None, color=MISSING, interactive=MISSING, wrap_stdio=True) -> None
def get_term() -> InteractiveTerm                 # _state().stderr_term
def get_theme() -> Theme                          # _stderr_channel().theme
class _Display:                                   # was _Output
    def __init__(self, term: InteractiveTerm, theme: Theme, enable_bg_updates: bool = True)
    def reconfigure(self, term: InteractiveTerm, theme: Theme) -> None
    def wrap_streams(self) -> None
    def restore_streams(self) -> None
    streams_wrapped: bool; _orig_stdout: TextIO | None; _orig_stderr: TextIO | None
```

Test helper: `_install_io_state(monkeypatch, term, theme, *, stdout, stderr, enable_bg_updates, color=None, interactive=None) -> _IoState`, which builds the display eagerly.

- [ ] **Step 1: Write the failing tests**

`test/test_io.py`. Rewrite `TestSetup`:
- `test_a_color_setting_given_to_setup_raises`: parametrize over `["colors", "color_support"]` only (`color` is now accepted).
- `test_theme_callable` and `test_a_theme_constructor_that_raises_reaches_its_caller`: delete both now. `setup(theme=)` takes a `Theme` instance from this task on; `App.theme` follows in Task 13.
- `test_implicit` asserts `yuio.io.streams_wrapped()` after touching `yuio.io.stderr`: now it must assert `not yuio.io.streams_wrapped()` before `yuio.io.info(...)`, and the message still lands on `stderr`.

Add:

```python
_COLOR_ENV = (
    "NO_COLOR",
    "FORCE_NO_COLOR",
    "FORCE_COLOR",
    "YUIO_FORCE_FULL_TERM_SUPPORT",
    "TERM",
    "COLORTERM",
)


class TestSetupKnobs:
    @pytest.fixture(autouse=True)
    def redirected(self, monkeypatch: pytest.MonkeyPatch, fresh_output_layer):
        # `io.StringIO`, not the mocks: the mocks report `isatty()` as True.
        self.stderr, self.stdout = io.StringIO(), io.StringIO()
        monkeypatch.setattr("sys.stderr", self.stderr)
        monkeypatch.setattr("sys.stdout", self.stdout)
        monkeypatch.setattr("sys.stdin", io.StringIO())
        for name in _COLOR_ENV:
            monkeypatch.delenv(name, raising=False)

    def test_a_color_level_reaches_the_default_terminals(self):
        yuio.io.setup(color=yuio.term.ColorSupport.ANSI_256, wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_256
        assert yuio.io._state().stdout_term.color_support is yuio.term.ColorSupport.ANSI_256

    def test_a_later_setup_re_resolves_over_the_same_streams(self):
        yuio.io.setup(wrap_stdio=False)
        before = yuio.io.stderr
        kinds = type(yuio.io.stderr), type(yuio.io.stdout)

        yuio.io.setup(color=True, wrap_stdio=False)

        assert yuio.io.stderr is before
        assert yuio.io.get_term().ostream is self.stderr
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI
        assert (type(yuio.io.stderr), type(yuio.io.stdout)) == kinds

    def test_none_means_autodetect_again(self, monkeypatch: pytest.MonkeyPatch):
        yuio.io.setup(color=True, wrap_stdio=False)
        yuio.io.setup(color=None, wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.NONE

    def test_missing_keeps_the_previous_value(self):
        yuio.io.setup(color=True, wrap_stdio=False)
        yuio.io.setup(wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI

    def test_the_environment_and_the_flag_combine_as_before(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        expected = {
            ((), None): yuio.term.ColorSupport.NONE,
            (("NO_COLOR",), None): yuio.term.ColorSupport.NONE,
            (("FORCE_COLOR",), None): yuio.term.ColorSupport.ANSI,
            (("NO_COLOR",), yuio.app._prescan(["--color"])[0]): yuio.term.ColorSupport.ANSI,
            (("FORCE_COLOR",), yuio.app._prescan(["--no-color"])[0]): yuio.term.ColorSupport.NONE,
        }
        for (env, flag), level in expected.items():
            with pytest.MonkeyPatch.context() as mp:
                for name in env:
                    mp.setenv(name, "1")
                yuio.io.setup(color=flag, wrap_stdio=False)
                assert yuio.io.get_term().color_support is level, (env, flag)

    def test_full_term_support_reaches_the_default_streams_only(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("YUIO_FORCE_FULL_TERM_SUPPORT", "1")
        yuio.io.setup(color=False, wrap_stdio=False)

        term = yuio.io.get_term()
        assert term.color_support is yuio.term.ColorSupport.ANSI_TRUE
        assert term.is_unicode is True
        assert (
            yuio.term.get_term_from_stream(io.StringIO()).color_support
            is yuio.term.ColorSupport.NONE
        )

    def test_a_later_setup_changes_the_answer(self):
        yuio.io.setup(interactive=True, wrap_stdio=False)
        assert yuio.io.interactive()

        yuio.io.setup(interactive=False, wrap_stdio=False)
        assert not yuio.io.interactive()

    def test_a_setup_that_changes_nothing_leaves_the_display_alone(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        yuio.io.setup(color=True, wrap_stdio=False)
        calls: list[object] = []
        monkeypatch.setattr(
            yuio.io._Display, "reconfigure", lambda self, *a: calls.append(a)
        )

        yuio.io.setup(color=True, wrap_stdio=False)

        assert calls == []


class TestStateSideEffects:
    @pytest.fixture(autouse=True)
    def redirected(self, monkeypatch: pytest.MonkeyPatch, fresh_output_layer):
        self.stderr, self.stdout = io.StringIO(), io.StringIO()
        monkeypatch.setattr("sys.stderr", self.stderr)
        monkeypatch.setattr("sys.stdout", self.stdout)
        monkeypatch.setattr("sys.stdin", io.StringIO())
        for name in _COLOR_ENV:
            monkeypatch.delenv(name, raising=False)

    def _unwrapped(self):
        return sys.stderr is self.stderr and sys.stdout is self.stdout

    def test_a_channel_over_a_file_touches_nothing(self):
        yuio.io.MessageChannel.from_stream(io.StringIO()).info("x")
        assert self._unwrapped()
        assert yuio.io._STATE is None or yuio.io._STATE.display is None

    def test_reading_a_module_channel_wraps_nothing(self):
        yuio.io.stderr
        assert self._unwrapped()
        assert yuio.io._state().display is None

    def test_get_theme_wraps_nothing(self):
        yuio.io.get_theme()
        assert self._unwrapped()
        assert yuio.io._state().display is None

    def test_get_term_builds_no_display(self):
        yuio.io.get_term()
        assert yuio.io._state().display is None

    def test_orig_streams_before_any_state(self):
        assert yuio.io.orig_stderr() is self.stderr
        assert yuio.io.orig_stdout() is self.stdout
        assert yuio.io.streams_wrapped() is False
        yuio.io.restore_streams()  # a no-op with no display

    def test_a_message_on_a_file_stderr_builds_no_display_and_wraps_nothing(self):
        yuio.io.info("x")
        assert yuio.io._state().display is None
        assert self._unwrapped()
        assert self.stderr.getvalue() == "x\n"

    def test_setup_builds_the_display_and_wraps_only_when_asked(self):
        yuio.io.setup(wrap_stdio=False)
        assert yuio.io._state().display is not None
        assert self._unwrapped()


class TestReconfigureOrder:
    def test_tasks_are_cleared_under_the_old_terminal_before_the_swap(
        self, io_mocker: IOMocker, monkeypatch: pytest.MonkeyPatch
    ):
        events: list[str] = []
        display = yuio.io._display()
        original_clear = display._clear_tasks

        def clear():
            events.append(f"clear:{display._term.color_support.name}")
            original_clear()

        monkeypatch.setattr(display, "_clear_tasks", clear)

        with io_mocker.mock():
            with yuio.io.Task("Task"):
                yuio.io.setup(color=yuio.term.ColorSupport.NONE, wrap_stdio=False)
                events.append(f"after:{display._term.color_support.name}")

        assert events[0] == "clear:ANSI_TRUE"
        assert "after:NONE" in events

    def test_reconfigure_drops_the_cached_tick_rate(
        self, term: yuio.term.InteractiveTerm
    ):
        class Slow(yuio.theme.Theme):
            spinner_update_rate_ms = 200

        class Fast(yuio.theme.Theme):
            spinner_update_rate_ms = 50

        display = yuio.io._display()
        display.reconfigure(term, Slow())
        assert display._update_rate_us == 200_000

        display.reconfigure(term, Fast())

        assert display._update_rate_us == 50_000
```

`TestModuleChannels.test_importing_the_module_builds_no_channel` and the assertions on `yuio.io._OUTPUT` throughout the file (~162, 335, 1923, 1933, 2569, 2574, 3003) become assertions on `yuio.io._STATE` / `yuio.io._STATE.display`. `test_concurrent_setups_build_once_and_lose_no_ones_theme` (~200) and `test_a_touch_while_the_build_runs_waits_for_the_channels` (~414, which monkeypatches `_make_channel`) keep their intent against `_configure`/`_build_state`. `TestColorOnDestinations.test_forced_color_reaches_a_redirected_standard_stream`: `install_output(term, stdout=redirected_stdout, color=True)` and keep the assertion. `TestInteractive.test_the_command_line_reaches_the_answer` (~2972): it set `sys.argv`; now call `yuio.io.setup(interactive=..., wrap_stdio=False)` with the value `yuio.app._prescan([...])` returns. `TestInteractive.test_the_answer_does_not_change_mid_process` (~2983) is replaced by `TestSetupKnobs.test_a_later_setup_changes_the_answer`. `TestDegradedConfiguration` / `test_a_theme_that_cannot_be_read_*`: unchanged intent; `_load_theme` keeps the fallback.

`test/test_dbg.py::test_report`: also assert `"colors"` in `res` (interim dbg lines).

- [ ] **Step 2: Rewrite the fixtures**

`test/conftest.py`:

```python
@pytest.fixture
def fresh_output_layer(monkeypatch: pytest.MonkeyPatch, restore_wrapped_streams: None):
    # No io state: the test builds one itself, from cold.
    monkeypatch.setattr("yuio.io._STATE", None)


@pytest.fixture
def restore_wrapped_streams() -> _t.Iterator[None]:
    yield

    yuio.io.restore_streams()
    state = yuio.io._STATE
    if state is not None and state.display is not None:
        state.display.stop()


def _reset_terminal_resolution():
    yuio.term._TTY_SETUP_PERFORMED = False
    yuio.term._TTY_OSTREAM = None
    yuio.term._TTY_ISTREAM = None
    yuio.term._TERMINAL_THEME_PERFORMED = False
    yuio.term._TERMINAL_THEME = None
    yuio.term._VT_PROCESSING_PERFORMED = False
    yuio.term._VT_PROCESSING = False
    yuio.term._IN_CI = None


def _install_io_state(
    monkeypatch: pytest.MonkeyPatch,
    term: yuio.term.InteractiveTerm | None,
    theme: yuio.theme.Theme | None,
    *,
    stdout: _t.TextIO,
    stderr: _t.TextIO,
    enable_bg_updates: bool,
    color: yuio.term.ColorSupport | bool | None = None,
    interactive: bool | None = None,
    tty_color: yuio.term.ColorSupport | bool | None | yuio.Missing = yuio.MISSING,
) -> yuio.io._IoState:
    # `color` resolves the two default streams; `tty_color` is what a forced
    # prompt resolves the controlling terminal with, so the suite's mocked tty
    # keeps the fixture terminal's level while a redirected stdout stays plain.
    def build(ostream: _t.TextIO) -> yuio.term.InteractiveTerm:
        support = yuio.term._resolve_term_support(color, ostream)
        return yuio.term.get_interactive_term_from_streams(
            ostream,
            sys.stdin,
            color_support=support.color_support,
            is_unicode=support.is_unicode,
        )

    err_term = term or build(stderr)
    out_term = build(stdout)
    stderr_channel = yuio.io._make_channel(err_term, err_term.ostream)
    stdout_channel = yuio.io._make_channel(out_term, err_term.ostream)
    state = yuio.io._IoState(
        stderr_term=err_term,
        stdout_term=out_term,
        color=color if tty_color is yuio.MISSING else tty_color,
        interactive=interactive,
        theme=theme if theme is not None else yuio.theme.load(err_term),
        stderr_channel=stderr_channel,
        stdout_channel=stdout_channel,
        bypass_stderr=yuio.io._bypass_twin(stderr_channel),
        bypass_stdout=yuio.io._bypass_twin(stdout_channel),
    )
    # Built eagerly so tasks render into the mocked terminal.
    state.display = yuio.io._Display(
        err_term, state.theme, enable_bg_updates=enable_bg_updates
    )
    monkeypatch.setattr("yuio.io._STATE", state)
    return state
```

`install_output` returns `yuio.io._IoState`, forwards `color`, `interactive` and `tty_color`, and stops `state.display` at teardown. `setup_io` passes `tty_color=term.color_support` and adds `mp.delenv(name, raising=False)` for `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR`, `YUIO_FORCE_FULL_TERM_SUPPORT`, `TERM` and `COLORTERM` inside its `MonkeyPatch.context()`, so the developer's shell cannot colour the redirected stdout. `setup_io`: the assertions on the removed `yuio.term` globals and on `_OUTPUT`/`_STDERR_CHANNEL`/`_STDOUT_CHANNEL`/`_ORIG_*`/`_STREAMS_WRAPPED`/`_PROMPT_STATE` become `assert yuio.io._STATE is None`; the block assigning `yuio.term._EXPLICIT_COLOR_SUPPORT` … `_TERMINAL_THEME_PERFORMED` keeps only `_TTY_OSTREAM`, `_TTY_ISTREAM`, `_TTY_SETUP_PERFORMED`, `_TERMINAL_THEME`, `_TERMINAL_THEME_PERFORMED`; instead of `mp.setattr("yuio.io._PROMPT_STATE", prompt_state)` set `state._prompt_state = prompt_state` on the installed state; the teardown asserts `state.display.streams_wrapped is False`. Keep `mp.setattr("sys.argv", ["prog"])` (harmless). The `prompt_state` fixture's `None` case still means "detect".

Root `conftest.py::_setup`: replace the `yuio.term` policy assignments and the `_PROMPT_STATE` line with:

```python
        assert yuio.io._STATE is None, "previous test didn't clean up"

        yuio.term._TTY_OSTREAM = None
        yuio.term._TTY_ISTREAM = None
        yuio.term._TTY_SETUP_PERFORMED = True
        yuio.term._TERMINAL_THEME = None
        yuio.term._TERMINAL_THEME_PERFORMED = True

        state = _install_io_state(
            _sybil_monkeypatch,
            None,
            None,
            stdout=io.StringIO(),
            stderr=io.StringIO(),
            enable_bg_updates=True,
            # Plain output whatever the developer's shell exports.
            color=False,
        )
        # Pinned so examples behave the same under capture and `pytest -s`.
        state._prompt_state = yuio.io._PromptState.INPUT_NOT_A_TERMINAL
```

and `_teardown` stops `yuio.io._STATE.display` if present, then `_sybil_monkeypatch.undo()` and `_reset_terminal_resolution()`.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -x -q -k "SetupKnobs or StateSideEffects or ReconfigureOrder"`
Expected: FAIL (`_IoState`, `_state`, `_Display` missing).

- [ ] **Step 4: The state, its accessor and `_configure`**

Replace the globals block and `_output`/`_build_output`/`_bypass_*` accessors in `yuio/io.py`:

```python
_IO_LOCK = threading.RLock()
_STATE: _IoState | None = None


@dataclass(eq=False)
class _IoState:
    # Everything `yuio.io` knows about the process: the two default terminals,
    # the settings they were resolved with, the base theme, the four default
    # channels, and the task display once something printed through it.

    stderr_term: yuio.term.InteractiveTerm
    stdout_term: yuio.term.InteractiveTerm
    color: yuio.term.ColorSupport | bool | None
    interactive: bool | None
    theme: yuio.theme.Theme
    stderr_channel: MessageChannelBase
    stdout_channel: MessageChannelBase
    bypass_stderr: MessageChannelBase
    bypass_stdout: MessageChannelBase
    display: _Display | None = None
    _prompt_state: _PromptState | None = None


def _make_terms(
    color: yuio.term.ColorSupport | bool | None,
) -> tuple[yuio.term.InteractiveTerm, yuio.term.InteractiveTerm]:
    istream = sys.stdin
    terms: list[yuio.term.InteractiveTerm] = []
    for ostream in (orig_stderr(), orig_stdout()):
        support = yuio.term._resolve_term_support(color, ostream)
        terms.append(
            yuio.term.get_interactive_term_from_streams(
                ostream,
                istream,
                color_support=support.color_support,
                is_unicode=support.is_unicode,
            )
        )
    return terms[0], terms[1]


def _load_theme(
    theme: yuio.theme.Theme | None, term: yuio.term.InteractiveTerm
) -> yuio.theme.Theme:
    if theme is not None:
        return theme
    try:
        return yuio.theme.load(term)
    except Exception:
        return yuio.theme.DefaultTheme(term)


def _build_state(
    *,
    theme: yuio.theme.Theme | None,
    color: yuio.term.ColorSupport | bool | None,
    interactive: bool | None,
) -> _IoState:
    stderr_term, stdout_term = _make_terms(color)
    stderr_channel = _make_channel(stderr_term, stderr_term.ostream)
    stdout_channel = _make_channel(stdout_term, stderr_term.ostream)
    return _IoState(
        stderr_term=stderr_term,
        stdout_term=stdout_term,
        color=color,
        interactive=interactive,
        theme=_load_theme(theme, stderr_term),
        stderr_channel=stderr_channel,
        stdout_channel=stdout_channel,
        bypass_stderr=_bypass_twin(stderr_channel),
        bypass_stdout=_bypass_twin(stdout_channel),
    )


def _state() -> _IoState:
    global _STATE

    state = _STATE
    if state is None:
        with _IO_LOCK:
            state = _STATE
            if state is None:
                state = _build_state(theme=None, color=None, interactive=None)
                # Assigned last: other threads check `_STATE` without the lock.
                _STATE = state
    return state


def _same_setting(a: object, b: object) -> bool:
    # `True == ColorSupport.ANSI` under IntEnum; a bool and a level are
    # different settings.
    return type(a) is type(b) and a == b


def _configure(
    *,
    theme: yuio.theme.Theme | None,
    color: yuio.term.ColorSupport | bool | None | yuio.Missing,
    interactive: bool | None | yuio.Missing,
) -> _IoState:
    global _STATE

    with _IO_LOCK:
        state = _STATE
        if state is None:
            state = _build_state(
                theme=theme,
                color=None if color is yuio.MISSING else color,
                interactive=None if interactive is yuio.MISSING else interactive,
            )
            _STATE = state
            return state

        if color is not yuio.MISSING and not _same_setting(color, state.color):
            state.color = color
            state.stderr_term, state.stdout_term = _make_terms(color)
            for channel in (state.stderr_channel, state.bypass_stderr):
                channel.term = state.stderr_term
            for channel in (state.stdout_channel, state.bypass_stdout):
                channel.term = state.stdout_term
            if state.display is not None:
                state.display.reconfigure(state.stderr_term, state.theme)
        if interactive is not yuio.MISSING and not _same_setting(
            interactive, state.interactive
        ):
            state.interactive = interactive
            state._prompt_state = None
        if theme is not None and theme is not state.theme:
            state.theme = theme
            if state.display is not None:
                state.display.reconfigure(state.stderr_term, theme)
        return state


def _display() -> _Display:
    with _IO_LOCK:
        state = _state()
        if state.display is None:
            state.display = _Display(state.stderr_term, state.stderr_channel.theme)
        return state.display


def _stderr_channel() -> MessageChannelBase:
    return _state().stderr_channel


def _stdout_channel() -> MessageChannelBase:
    return _state().stdout_channel


def _bypass_stderr_channel() -> MessageChannelBase:
    return _state().bypass_stderr


def _bypass_stdout_channel() -> MessageChannelBase:
    return _state().bypass_stdout
```

(`_make_terms` calls `orig_stderr()`, which reads `_STATE` and returns `sys.stderr` when there is no display; that is what the first build needs.)

`setup`:

```python
def setup(
    *,
    theme: yuio.theme.Theme | None = None,
    color: yuio.term.ColorSupport | bool | None | yuio.Missing = yuio.MISSING,
    interactive: bool | None | yuio.Missing = yuio.MISSING,
    wrap_stdio: bool = True,
):
    """
    Configure :mod:`yuio.io`: the theme, the color and interactivity settings,
    and whether the standard streams are wrapped.

    Every call re-applies the settings it is given. A setting that is not
    given keeps its previous value; :data:`None` returns it to autodetection.
    :data:`sys.stdout` and :data:`sys.stderr` are captured when the state is
    first built, which is this call unless something used :mod:`yuio.io`
    earlier; a later call re-resolves colors over those same streams.

    :param theme:
        theme used for output. If not passed, the theme is not re-configured;
        the default is :class:`yuio.theme.DefaultTheme`.
    :param color:
        color setting: :data:`None` reads ``NO_COLOR``, ``FORCE_COLOR``,
        ``TERM`` and ``COLORTERM``; :data:`True` is at least ANSI, :data:`False`
        is no color, a :class:`~yuio.term.ColorSupport` pins a level.
        :class:`yuio.app.App` passes the ``--color`` flag here.
    :param interactive:
        whether questions are asked: :data:`None` detects it from the streams,
        see :func:`interactive`. :class:`yuio.app.App` passes ``--interactive``.
    :param wrap_stdio:
        ...  # unchanged text

    .. warning::

        This operation is not atomic: a message formatted on another thread
        while it runs can pair the new terminal with the previous theme.

    """

    _configure(theme=theme, color=color, interactive=interactive)

    display = _display()
    # Building the display installs no `SIGCONT` handler and starts no refresh
    # thread; `setup` does, and it usually runs on the main thread, the only one
    # `signal.signal` accepts.
    display.ensure_bg_updates()

    if wrap_stdio:
        display.wrap_streams()
```

`get_theme()`: `return _stderr_channel().theme`. `get_term()`: `return _state().stderr_term` with its docstring saying it never builds the display or queries the terminal. `MessageChannelBase.theme` falls back to `_state().theme`.

- [ ] **Step 5: `_Display` owns the wrap state**

Rename `_Output` → `_Display` everywhere (`yuio/io.py`, both conftests, `test/test_io.py`, the `docs` that mention "output layer" in `MessageChannel`/`SuspendOutput`/`Handler` docstrings: say "the task display"). Delete `set_theme`. Add to `__init__`:

```python
        self.streams_wrapped: bool = False
        self._orig_stdout: _t.TextIO | None = None
        self._orig_stderr: _t.TextIO | None = None
```

and the methods (the bodies of today's `_wrap_streams` and `restore_streams`, on the instance):

```python
    def reconfigure(self, term: yuio.term.InteractiveTerm, theme: yuio.theme.Theme):
        with _IO_LOCK:
            # Cleared under the old terminal: the clear is gated on its capability.
            self._clear_tasks()
            self._term = term
            self.theme = theme
            self.rc = yuio.widget.RenderContext(term, theme)
            self.__dict__.pop("_update_rate_us", None)
            self._update_tasks()

    def wrap_streams(self):
        if self.streams_wrapped:
            return

        with _IO_LOCK:
            if self.streams_wrapped:  # pragma: no cover
                return

            tasks = self._term.ostream

            def reaches_the_tasks(stream: _t.TextIO) -> bool:
                # `_same_device` compares descriptors, so a wrapped stream answers
                # for the stream underneath it.
                return yuio.term._ostream_is_tty(stream) and yuio.term._same_device(
                    stream, tasks
                )

            # Don't nest wrappers: a caller may have reinstalled one after
            # `restore_streams`.
            if reaches_the_tasks(sys.stdout) and not isinstance(
                sys.stdout, _YuioOutputWrapper
            ):
                self._orig_stdout, sys.stdout = sys.stdout, _YuioOutputWrapper(sys.stdout)
            if reaches_the_tasks(sys.stderr) and not isinstance(
                sys.stderr, _YuioOutputWrapper
            ):
                self._orig_stderr, sys.stderr = sys.stderr, _YuioOutputWrapper(sys.stderr)
            self.streams_wrapped = True

    def restore_streams(self):
        if not self.streams_wrapped:
            return

        with _IO_LOCK:
            if not self.streams_wrapped:  # pragma: no cover
                return

            if self._orig_stdout is not None:
                sys.stdout = self._orig_stdout
                self._orig_stdout = None
            if self._orig_stderr is not None:
                sys.stderr = self._orig_stderr
                self._orig_stderr = None
            self.streams_wrapped = False
```

`stop()` calls `self.restore_streams()` first thing after the `_stop` check (today `atexit.register(restore_streams)` did that; drop that registration; `atexit.register(self.stop)` already exists). Module functions:

```python
def wrap_streams():
    """..."""  # unchanged docstring
    _display().wrap_streams()


def restore_streams():
    """..."""
    state = _STATE
    if state is not None and state.display is not None:
        state.display.restore_streams()


def streams_wrapped() -> bool:
    """..."""
    state = _STATE
    return state is not None and state.display is not None and state.display.streams_wrapped


def orig_stderr() -> _t.TextIO:
    """..."""
    state = _STATE
    display = state.display if state is not None else None
    orig = display._orig_stderr if display is not None else None
    return sys.stderr if orig is None else orig


def orig_stdout() -> _t.TextIO:
    ...  # same with stdout
```

- [ ] **Step 6: Prompt state on the state; `_prompt_io` through the state; `_DisplayChannel._print`**

```python
def _prompt_state() -> _PromptState:
    state = _state()
    with _IO_LOCK:
        if state._prompt_state is None:
            state._prompt_state = _detect_prompt_state(state)
        return state._prompt_state


def _detect_prompt_state(state: _IoState) -> _PromptState:
    if state.interactive is not None:
        return _PromptState.FORCED if state.interactive else _PromptState.DISABLED

    if not _console_is_attached():
        return _PromptState.NO_CONSOLE
    if yuio.term.detect_ci():
        return _PromptState.IN_CI

    term = state.stderr_term
    if not term.istream_is_tty:
        return _PromptState.INPUT_NOT_A_TERMINAL
    if not term.ostream_is_tty:
        return _PromptState.OUTPUT_NOT_A_TERMINAL
    if not term.is_tty:
        return _PromptState.SPLIT_DEVICE
    return _PromptState.OK
```

`interactive()` docstring: replace "The result is computed once and doesn't change for the rest of the process" with "The answer is computed once per :func:`setup`; a later ``setup(interactive=...)`` changes it."

```python
def _prompt_io(prompt_state: _PromptState) -> _PromptIo:
    io_state = _state()
    if prompt_state is _PromptState.FORCED:
        tty = yuio.term.get_tty(color_support=io_state.color)
        if tty is not None:
            return _PromptIo(_DisplayChannel(tty, bypass_suspension=True), tty)
    return _PromptIo(_bypass_stderr_channel(), io_state.stderr_term)
```

`_DisplayChannel._print` calls `_display().print(...)`. `SuspendOutput.__init__` and `resume` call `_display().suspend()` / `_display().resume()`. `Handler.emit`: `display = _display(); display.print([...], display.term.ostream)`. Every remaining `_output()` in `yuio/io.py` is a bug; grep for it and route through `_display()` (drawing) or `_state()` (facts).

`yuio/dbg.py` 318–322: replace the two `yuio.term._EXPLICIT_COLOR_SUPPORT`/`_COLOR_SUPPORT` lines with `report.items.append(("color setting", repr(yuio.io._state().color)))` and `report.items.append(("colors", repr(yuio.io.get_term().color_support)))`. Task 15 rewrites the section.

- [ ] **Step 7: Docs, references, changelog**

- `docs/source/cookbook/print_to_file.rst` (~86–91): "`FORCE_COLOR` and `--color` apply to the program's own standard streams; a channel you build over a file is plain unless you pass `color_support=`."
- `.agents/skills/yuio/references/app-cli.md`: where `--color`/`--interactive` are described, say `App.run` pre-scans `args` and passes them to `yuio.io.setup(color=..., interactive=...)`; a script without `yuio.app` gets no flag handling.
- `.agents/skills/yuio/references/io-output.md`: `setup` signature block gains `color` and `interactive`; the "Forcing color support" paragraph (~333) says env vars and the flag apply to the default streams and `get_tty` only; mention `yuio.io.get_term()`.
- `CHANGELOG.md`:

```markdown
- 💥 `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR`, `YUIO_FORCE_FULL_TERM_SUPPORT`
  and `--color` now apply only to the program's own standard streams and to
  `yuio.term.get_tty()`. A terminal you build with
  `yuio.term.get_term_from_stream` or `yuio.io.MessageChannel.from_stream` is
  plain, even over a terminal, unless you pass `color_support=`;
  `allow_env_overrides` is gone. Only `yuio.app` reads the command line: a
  script that uses `yuio.io` without `yuio.app` no longer picks up `--color`,
  and `App.run(args=[...])` honours the flags in `args`. `yuio.io.setup` gained
  `color=` and `interactive=` and re-applies them on every call, so
  `prog --no-color` prints plain text from the moment `App.run` starts even if
  something was printed at import time. Touching `yuio.io.stderr`, a channel,
  `get_theme()` or `get_term()` no longer wraps the standard streams or opens
  the terminal; only printing through the task display or calling `setup` does.
  `yuio.term.get_interactive_term_from_streams(ostream, istream)` builds a
  terminal over a pair of streams; `get_term_from_stream` takes one stream.
```

- [ ] **Step 8: Run the tests, the job-control classes again, then the unit gate**

Run: `uv run pytest test/test_io.py test/test_app.py test/test_dbg.py test/test_term.py test/test_public_exports.py -x -q`
Expected: PASS.

Run: `uv run pytest test/test_io.py -q -m '' -k "JobControl or Stopping or AForcedQuestion or AChildAcrossTwoTerminals"`
Expected: PASS.

Run: `grep -n "_output()\|_OUTPUT\|_STDERR_CHANNEL\|_STDOUT_CHANNEL\|_PROMPT_STATE\|_STREAMS_WRAPPED\|_ORIG_STD" yuio/ test/ conftest.py`
Expected: no output.

Run: `poe test && poe lint && poe type && poe doc`
Expected: all green.

- [ ] **Step 9: Comment self-review, then commit**

```bash
git add -A
git commit -m "Move colour and interactivity policy into the io state"
```

---
## Unit 5: Terminal palette and `for_term`

### Task 12: `Theme.copy`, `Theme.for_term`, `TerminalPalette`, `query_terminal_palette`

**Files:**
- Modify: `yuio/theme.py` (`_ThemeMeta.__new__` 725–753, `Theme` 766–884, the three `__color_cache.clear()` sites 1000/1020/1195, `DefaultTheme.__init__` 1707–1751, `load` 1754–1838, docstring lines ~23–45), `yuio/term.py` (`TerminalTheme` 167–287, `Term.terminal_theme`, the palette globals 126–127, `_prepare_terminal_theme`/`_interrogate_terminal` 693–738, the stamp in `get_term_from_stream`/`get_interactive_term_from_streams`, `__all__`, docstring), `yuio/io.py` (`_load_theme`), `yuio/widget.py` (nothing unless it reads `terminal_theme`; grep)
- Test: `test/test_theme.py`, `test/test_term.py`, `test/test_public_exports.py`

**Interfaces:**
- Produces:

```python
class Theme:
    def copy(self) -> Self                                   # own tables; shared cache and tree
    def for_term(self, term: yuio.term.Term, palette: yuio.term.TerminalPalette | None, /) -> Self   # always a copy
class DefaultTheme(BaseTheme):
    def __init__(self) -> None
    def for_term(self, term, palette, /) -> Self             # adapts the copy
def load() -> Theme
class yuio.term.TerminalPalette                              # was TerminalTheme
def yuio.term.query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None   # uncached, may raise
```

Removed: `Term.terminal_theme`, `TerminalTheme`, `_TERMINAL_THEME`, `_TERMINAL_THEME_PERFORMED`, `_prepare_terminal_theme`, `_interrogate_terminal`. After this task channels use the base theme unadapted; Task 13 adds the push.

- [ ] **Step 1: Write the failing tests**

`test/test_theme.py`. Rename the three module-level fixtures `terminal_theme_dark/light/unknown` to `palette_dark/light/unknown` and build them with `yuio.term.TerminalPalette(...)`. Rewrite `TestDefaultTheme`, keeping every hex constant exactly:

```python
class TestDefaultTheme:
    def _term(self, **kwargs):
        return yuio.term.Term(io.StringIO(), **kwargs)

    def test_no_color_overrides(self):
        theme = yuio.theme.DefaultTheme().for_term(self._term(), None)
        assert theme.get_color("low_priority_color_a") == yuio.color.Color.FORE_NORMAL_DIM
        assert theme.get_color("low_priority_color_b") == yuio.color.Color.FORE_NORMAL_DIM

    def test_no_color_overrides_unknown_lightness(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_unknown
        )
        assert theme.get_color("low_priority_color_a") == yuio.color.Color.FORE_NORMAL_DIM
        assert theme.get_color("low_priority_color_b") == yuio.color.Color.FORE_NORMAL_DIM
        assert theme.get_color("task/progressbar/done/start") == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.get_color("task/progressbar/done/end") == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_dark_theme(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_dark
        )
        assert theme.get_color("low_priority_color_a") == yuio.color.Color.fore_from_hex("#655151")
        assert theme.get_color("low_priority_color_b") == yuio.color.Color.fore_from_hex("#5A4949")
        assert theme.get_color("task/progressbar/done/start") == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.get_color("task/progressbar/done/end") == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_light_theme(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_light
        )
        assert theme.get_color("low_priority_color_a") == yuio.color.Color.fore_from_hex("#00B231")
        assert theme.get_color("low_priority_color_b") == yuio.color.Color.fore_from_hex("#00BF35")
        assert theme.get_color("task/progressbar/done/start") == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.get_color("task/progressbar/done/end") == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_no_true_color_means_no_term_colors(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_256), palette_dark
        )
        assert theme.get_color("term/red") == yuio.color.Color.NONE

    def test_check(self):
        yuio.theme.DefaultTheme().check()


class TestCopyAndForTerm:
    def test_for_term_never_returns_the_theme_it_was_called_on(self):
        base = yuio.theme.Theme()
        assert base.for_term(yuio.term.Term(io.StringIO()), None) is not base
        default = yuio.theme.DefaultTheme()
        assert default.for_term(yuio.term.Term(io.StringIO()), None) is not default

    def test_a_copy_keeps_its_type(self):
        class MyTheme(yuio.theme.DefaultTheme):
            pass

        assert type(MyTheme().copy()) is MyTheme

    def test_a_mutation_on_the_copy_is_invisible_on_the_source(self):
        source = yuio.theme.DefaultTheme()
        assert source.get_color("code") != yuio.color.Color.FORE_RED
        copy = source.copy()

        copy.set_color("code", yuio.color.Color.FORE_RED)

        assert copy.get_color("code") == yuio.color.Color.FORE_RED
        assert source.get_color("code") != yuio.color.Color.FORE_RED

    def test_a_mutation_on_the_source_is_invisible_on_the_copy(self):
        source = yuio.theme.DefaultTheme()
        copy = source.copy()
        assert copy.get_color("code") != yuio.color.Color.FORE_RED

        source.set_color("code", yuio.color.Color.FORE_RED)

        assert copy.get_color("code") != yuio.color.Color.FORE_RED

    def test_a_copy_shares_its_sources_cache_until_a_mutation(self):
        source = yuio.theme.DefaultTheme()
        source.get_color("code")
        copy = source.copy()
        assert copy._Theme__color_cache is source._Theme__color_cache  # type: ignore

        copy.set_color("code", yuio.color.Color.FORE_RED)

        assert copy._Theme__color_cache is not source._Theme__color_cache  # type: ignore
        assert source.get_color("code") != yuio.color.Color.FORE_RED

    def test_for_term_in_a_subclass_records_the_subclass(self):
        class Base(yuio.theme.DefaultTheme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme._set_color_if_not_overridden("code", yuio.color.Color.FORE_RED)
                return theme

        class Child(Base):
            colors = {"code": yuio.color.Color.FORE_BLUE}

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)

        # `Base.for_term` may not override what `Child` declared.
        assert theme.get_color("code") == yuio.color.Color.FORE_BLUE

    def test_for_term_in_a_child_may_override_its_own_declaration(self):
        class Child(yuio.theme.DefaultTheme):
            colors = {"code": yuio.color.Color.FORE_BLUE}

            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme._set_color_if_not_overridden("code", yuio.color.Color.FORE_RED)
                return theme

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)

        assert theme.get_color("code") == yuio.color.Color.FORE_RED

    def test_set_color_after_for_term_records_the_instances_class(self):
        class Child(yuio.theme.DefaultTheme):
            pass

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)
        theme.set_color("code", yuio.color.Color.FORE_RED)

        assert theme.colors._ImmutableDict__sources["code"] is Child  # type: ignore
```

Model the two `for_term` source-tracking tests on the existing `test_set_color_if_not_overridden_error_outside_of_init` (~268) and the `__init__` source-tracking cases in `TestColors.test_color_overrides` (~197). `TestLoad`: `yuio.theme.load()` with no argument; drop the `term` fixture from those tests.

`test/test_term.py`: replace `TestInterrogationFailure` with:

```python
class TestQueryTerminalPalette:
    @pytest.fixture
    def answering_terminal(self, monkeypatch):
        monkeypatch.setattr(yuio.term, "_is_foreground", lambda *_, **__: True)
        monkeypatch.setattr(yuio.term, "_stream_is_tty", lambda *_, **__: True)
        monkeypatch.setattr(yuio.term, "_enable_vt_processing", lambda *_, **__: True)
        monkeypatch.setattr(yuio.term, "_enter_raw_mode", lambda *_, **__: contextlib.nullcontext())
        monkeypatch.setattr(yuio.term, "_flush_input_buffer", lambda *_, **__: None)
        monkeypatch.delenv("YUIO_DISABLE_OSC_QUERIES", raising=False)
        return yuio.term.InteractiveTerm(
            io.StringIO(), io.StringIO(), ostream_is_tty=True, istream_is_tty=True, is_same_device=True
        )

    def test_a_split_terminal_is_not_asked(self, answering_terminal, monkeypatch):
        called = []
        monkeypatch.setattr(yuio.term, "_query_standard_colors", lambda *a: called.append(a))
        split = dataclasses.replace(answering_terminal, is_same_device=False)
        assert yuio.term.query_terminal_palette(split) is None
        assert called == []

    def test_a_query_error_propagates(self, answering_terminal, monkeypatch):
        def refuse(*_, **__):
            raise TimeoutError()

        monkeypatch.setattr(yuio.term, "_read_keycode", refuse)
        with pytest.raises(TimeoutError):
            yuio.term.query_terminal_palette(answering_terminal)

    def test_nothing_is_cached(self, answering_terminal, monkeypatch):
        answers = iter([None, palette_for_tests])
        monkeypatch.setattr(yuio.term, "_query_standard_colors", lambda *_: next(answers))
        assert yuio.term.query_terminal_palette(answering_terminal) is None
        assert yuio.term.query_terminal_palette(answering_terminal) is palette_for_tests

    def test_the_old_name_is_gone(self):
        assert not hasattr(yuio.term, "TerminalTheme")
        assert not hasattr(yuio.term.Term(io.StringIO()), "terminal_theme")
```

with a module-level `palette_for_tests = yuio.term.TerminalPalette(...)` built like `palette_dark` in `test/test_theme.py` (all eighteen colours and `lightness=yuio.term.Lightness.DARK`). `TestPublicationOrder` now checks `_prepare_tty` and `_enable_vt_processing` only; keep its "found something" guard.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_theme.py test/test_term.py -x -q -k "DefaultTheme or CopyAndForTerm or QueryTerminalPalette or TestLoad"`
Expected: FAIL (`for_term`, `copy`, `TerminalPalette` missing).

- [ ] **Step 3: `Theme.copy` and `Theme.for_term`, with the metaclass wrapper**

In `_ThemeMeta.__new__` after the `__init__` patch:

```python
        # Patch `for_term` so that colors set inside it record this class, and
        # so the copy it returns records the caller's class next.
        if for_term := cls.__dict__.get("for_term", None):

            @functools.wraps(for_term)
            def _wrapped_for_term(self, *args, **kwargs):
                prev_expected_source = self._Theme__expected_source
                self._Theme__expected_source = cls
                try:
                    result = for_term(self, *args, **kwargs)
                finally:
                    self._Theme__expected_source = prev_expected_source
                result._Theme__expected_source = prev_expected_source
                return result

            setattr(cls, "for_term", _wrapped_for_term)
```

In `Theme`, after `__init__`:

```python
    def copy(self) -> _t.Self:
        """
        Return a theme with its own copies of the color and decoration tables.

        """

        # The color cache and the color tree are shared: the tables are equal
        # at this point, and every mutator replaces the cache instead of
        # clearing it, so a mutation on either side leaves the other intact.
        theme = object.__new__(type(self))
        theme.__dict__.update(self.__dict__)
        for attr in _ThemeMeta._managed_attrs:
            theme.__dict__[f"_Theme__{attr}"] = getattr(self, attr).copy()
        return theme

    def for_term(
        self,
        term: yuio.term.Term,
        palette: yuio.term.TerminalPalette | None,
        /,
    ) -> _t.Self:
        """
        Return the theme to use for one destination.

        Always returns a copy, never the theme it was called on, so an override
        can mutate the result freely. The base implementation returns
        :meth:`copy`; :class:`DefaultTheme` derives colors from the terminal's
        palette here. Override it to adapt your own colors:

        .. code-block:: python

            class MyTheme(yuio.theme.DefaultTheme):
                def for_term(self, term, palette, /):
                    theme = super().for_term(term, palette)
                    if palette is not None:
                        theme._set_color_if_not_overridden(
                            "accent", yuio.color.Color(fore=palette.magenta)
                        )
                    return theme

        :param term:
            destination the theme is for.
        :param palette:
            colors the terminal reported, if it is the controlling terminal
            and it answered; see :func:`yuio.term.query_terminal_palette`.

        """

        return self.copy()
```

Update the `__expected_source` docstring (~870) to mention `for_term` beside `__init__`, and the docstrings of `_set_color_if_not_overridden` and the two `_set_msg_decoration_*_if_not_overridden` methods ("called from ``__init__`` or ``for_term`` implementations"). Replace the three `self.__color_cache.clear()` with `self.__color_cache = {}` (lines 1000, 1020, 1195). Add `.. automethod:: copy` and `.. automethod:: for_term` to the module docstring's `Theme` section. The class `.. warning::` on `Theme` ("Do not change theme contents after it was passed to setup") stays.

- [ ] **Step 4: `DefaultTheme` adapts in `for_term`; `load()` takes nothing**

```python
    def __init__(self):
        super().__init__()

    def for_term(
        self,
        term: yuio.term.Term,
        palette: yuio.term.TerminalPalette | None,
        /,
    ) -> _t.Self:
        theme = super().for_term(term, palette)

        if palette is None:
            return theme

        # Gradients look bad in other modes.
        if term.supports_colors_true:
            for name in _COLOR_NAMES:
                theme._set_color_if_not_overridden(
                    f"term/{name}", yuio.color.Color(fore=getattr(palette, name))
                )

        if palette.lightness == yuio.term.Lightness.UNKNOWN:
            return theme

        background = palette.background
        foreground = palette.foreground

        if palette.lightness is yuio.term.Lightness.DARK:
            theme._set_color_if_not_overridden(
                "low_priority_color_a",
                yuio.color.Color(fore=foreground.match_luminosity(background.lighten(0.30))),
            )
            theme._set_color_if_not_overridden(
                "low_priority_color_b",
                yuio.color.Color(fore=foreground.match_luminosity(background.lighten(0.25))),
            )
        else:
            theme._set_color_if_not_overridden(
                "low_priority_color_a",
                yuio.color.Color(fore=foreground.match_luminosity(background.darken(0.30))),
            )
            theme._set_color_if_not_overridden(
                "low_priority_color_b",
                yuio.color.Color(fore=foreground.match_luminosity(background.darken(0.25))),
            )

        return theme
```

(If `DefaultTheme.__init__` becomes an empty `super().__init__()`, delete it; the metaclass wraps only a class's own `__init__`, and `BaseTheme`/`Theme` provide one.)

```python
def load() -> Theme:
    """
    Load the base theme: a :class:`DefaultTheme`, or the theme described by
    the file at ``YUIO_THEME_PATH``. Adapt it to a destination with
    :meth:`Theme.for_term`.

    """

    # NOTE: loading themes from json is beta, don't use it yet.

    if not (path := os.environ.get("YUIO_THEME_PATH")):
        return DefaultTheme()
    ...
    theme = DefaultTheme()
    ...  # the rest unchanged, minus fallback_width
```

`yuio/io.py::_load_theme(theme)`: drop the `term` parameter; `yuio.theme.load()` and `yuio.theme.DefaultTheme()`; update `_build_state`.

- [ ] **Step 5: `TerminalPalette` and `query_terminal_palette` in `yuio.term`**

Rename the class (docstring: "Colors of a terminal, as it reports them over OSC queries."); replace `_prepare_terminal_theme`, `_interrogate_terminal` and the two globals with:

```python
def query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None:
    """
    Ask a terminal for its colors.

    Returns :data:`None` when the device cannot answer: the two ends are not
    one terminal, OSC queries are disabled with ``YUIO_DISABLE_OSC_QUERIES``,
    Windows without VT processing, either end is not in the foreground, or
    the process's standard input is not a terminal, which is a sign of a
    pipeline where several processes could share the terminal.

    This writes escape sequences to the terminal and waits for the reply, so
    ask once and keep the answer; :mod:`yuio.io` does this for the terminal
    it prints to. Nothing is cached here, and errors propagate.

    """

    if not term.is_tty:
        return None
    if os.name == "nt" and not _enable_vt_processing():
        # Without VT processing, Windows prints the query as text.
        return None
    if not _is_foreground(term.ostream) or not _is_foreground(term.istream):
        return None
    if not _stream_is_tty(__stdin):
        return None
    return _query_standard_colors(term.ostream, term.istream)
```

Remove `terminal_theme` from `Term`, the `terminal_theme=` arguments in the two constructors and the `_prepare_terminal_theme()` calls. `_query_standard_colors` returns `TerminalPalette`. `__all__`: replace `"TerminalTheme"` with `"TerminalPalette"`, add `"query_terminal_palette"`; docstring likewise. Grep the package for `terminal_theme`/`TerminalTheme` and fix what is left (`yuio/dbg.py:314` reads it: replace that line with `report.items.append(("has terminal palette", "unknown"))` until Task 15).

- [ ] **Step 6: Run the tests**

Run: `uv run pytest test/test_theme.py test/test_term.py test/test_public_exports.py test/test_io.py -x -q`
Expected: PASS. (`TestSetup.test_theme` may now fail because `get_theme()` is the base theme itself in this task and a copy in Task 13; leave it green here and rewrite in Task 13.)

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "Themes adapt per destination through for_term; the palette leaves Term"
```

### Task 13: The state adapts themes once and pushes them into its channels

**Files:**
- Modify: `yuio/io.py` (`_IoState`, `_configure`, `_display`, the four channel accessors, `_prompt_io`, `setup` docstring), `yuio/app.py` (`App.theme` 796–797, 941–945, `app()` overloads 523–563), `examples/docs/themes_*.py`, `docs/source/by_example/themes.rst` (~25–40, ~101–120), `.agents/skills/yuio/SKILL.md`, `.agents/skills/yuio/references/theming.md` (~135, ~190–230), `CHANGELOG.md`
- Test: `test/test_io.py`, `test/conftest.py`

**Interfaces:**
- Produces: `_IoState._adapt_themes(self) -> None` (self-locking, once, the only writer of a default channel's `term` and `_theme`, ends with `display.reconfigure`); `_IoState._palette(self) -> TerminalPalette | None` (memo under `_IO_LOCK`); fields `_themes_adapted: bool = False`, `_palette_value: TerminalPalette | None = None`, `_palette_known: bool = False`; `_stderr_channel()`, `_stdout_channel()`, `_bypass_stderr_channel()`, `_bypass_stdout_channel()` each run the push first; `_display()` runs the push before its absence check; `App.theme: Theme | None`.

- [ ] **Step 1: Write the failing tests**

`test/test_io.py`. Rewrite `TestSetup.test_theme`:

```python
    def test_theme(self, term):
        theme = yuio.theme.DefaultTheme()
        yuio.io.setup(theme=theme)
        assert yuio.io._state().theme is theme
        assert type(yuio.io.get_theme()) is yuio.theme.DefaultTheme
        assert yuio.io.get_theme() is not theme
```

Add `class TestThemeAdaptation` (each test uses `fresh_output_layer` and redirects the three standard streams to `_MockedOStream`/`io.StringIO` like `TestSetupKnobs`; factor the fixture into a module-level helper if you like):

```python
@pytest.mark.usefixtures("fresh_output_layer")
class TestThemeAdaptation:
    @pytest.fixture(autouse=True)
    def redirected(self, monkeypatch: pytest.MonkeyPatch, term_device: int):
        self.stderr = _MockedOStream(device=term_device)
        self.stdout = _MockedOStream()
        self.stdin = _MockedIStream(device=term_device)
        monkeypatch.setattr("sys.stderr", self.stderr)
        monkeypatch.setattr("sys.stdout", self.stdout)
        monkeypatch.setattr("sys.stdin", self.stdin)
        monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", True)
        monkeypatch.setattr(yuio.term, "_TTY_OSTREAM", self.stderr)
        monkeypatch.setattr(yuio.term, "_TTY_ISTREAM", self.stdin)
        for name in _COLOR_ENV:
            monkeypatch.delenv(name, raising=False)
        # With no flag, `FORCE_COLOR` is what gives the mocked terminals a colour
        # level; the mocks report `isatty()` as True.
        monkeypatch.setenv("FORCE_COLOR", "1")
        self.queries: list[object] = []
        monkeypatch.setattr(
            yuio.term,
            "query_terminal_palette",
            lambda t: self.queries.append(t) or _PALETTE,
        )

    class Marking(yuio.theme.Theme):
        calls: list[tuple[object, object]] = []

        def for_term(self, term, palette, /):
            theme = super().for_term(term, palette)
            self.calls.append((term.ostream, palette))
            theme.marked = True  # type: ignore
            return theme

    def test_for_term_runs_once_for_stderr_and_once_for_stdout_on_another_device(self):
        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, wrap_stdio=False)

        assert [o for o, _ in theme.calls] == [self.stderr, self.stdout]
        for channel in (yuio.io.stderr, yuio.io.stdout, yuio.io.SuspendOutput().stderr):
            assert getattr(channel.theme, "marked", False)

    def test_for_term_runs_once_when_both_streams_are_one_device(
        self, monkeypatch: pytest.MonkeyPatch, term_device: int
    ):
        monkeypatch.setattr("sys.stdout", _MockedOStream(device=term_device))
        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, wrap_stdio=False)

        assert len(theme.calls) == 1
        assert yuio.io.stdout.theme is yuio.io.stderr.theme

    def test_a_user_channel_never_adapts(self):
        theme = self.Marking()
        theme.calls.clear()
        yuio.io.MessageChannel.from_stream(io.StringIO()).info("x")

        assert theme.calls == []
        assert self.queries == []

    def test_the_palette_is_queried_inside_setup(self):
        yuio.io.setup(color=True, wrap_stdio=False)
        assert len(self.queries) == 1
        yuio.io.info("x")
        assert len(self.queries) == 1

    def test_without_setup_the_palette_is_queried_on_first_use(self):
        yuio.io.get_term()
        assert self.queries == []
        yuio.io.stderr
        assert len(self.queries) == 1

    def test_a_file_channel_triggers_no_query(self):
        yuio.io.MessageChannel.from_stream(io.StringIO()).info("x")
        assert self.queries == []

    def test_with_stderr_redirected_nothing_is_queried(self, monkeypatch):
        monkeypatch.setattr("sys.stderr", _MockedOStream())
        yuio.io.setup(color=True, wrap_stdio=False)
        assert self.queries == []

    def test_a_second_pty_gets_no_palette(self):
        # The fixture's stdout is a second terminal-like stream on no device.
        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, color=True, wrap_stdio=False)

        assert theme.calls[0] == (self.stderr, _PALETTE)
        assert theme.calls[1] == (self.stdout, None)

    def test_a_changed_color_re_adapts_and_re_queries(self):
        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, color=True, wrap_stdio=False)
        yuio.io.setup(color=yuio.term.ColorSupport.ANSI_256, wrap_stdio=False)

        assert len(theme.calls) == 4
        assert len(self.queries) == 2

    def test_no_colour_means_no_query(self):
        yuio.io.setup(color=False, wrap_stdio=False)
        assert self.queries == []

    def test_two_threads_touching_the_channels_both_see_adapted_themes(
        self, monkeypatch
    ):
        import threading
        import time

        class Slow(self.Marking):
            def for_term(self, term, palette, /):
                time.sleep(0.05)
                return super().for_term(term, palette)

        yuio.io._configure(theme=Slow(), color=yuio.MISSING, interactive=yuio.MISSING)
        yuio.io._state()._themes_adapted = False
        seen: list[bool] = []

        def touch(name):
            channel = getattr(yuio.io, name)
            seen.append(getattr(channel.theme, "marked", False))

        threads = [threading.Thread(target=touch, args=(n,)) for n in ("stderr", "stdout")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert seen == [True, True]

    def test_a_question_that_is_the_first_call_renders_with_the_adapted_theme(self):
        theme = self.Marking()
        theme.calls.clear()
        yuio.io._configure(theme=theme, color=yuio.MISSING, interactive=yuio.MISSING)
        yuio.io._state()._themes_adapted = False
        yuio.io._state()._prompt_state = yuio.io._PromptState.INPUT_NOT_A_TERMINAL

        assert yuio.io.ask("Q?", default="d") == "d"
        assert getattr(yuio.io.stderr.theme, "marked", False)

    def test_a_for_term_that_raises_propagates_every_time(self):
        class Broken(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                raise RuntimeError("boom from for_term")

        yuio.io._configure(theme=Broken(), color=yuio.MISSING, interactive=yuio.MISSING)
        yuio.io._state()._themes_adapted = False

        with pytest.raises(RuntimeError, match="boom from for_term"):
            yuio.io.info("x")
        with pytest.raises(RuntimeError, match="boom from for_term"):
            yuio.io.info("x")
        assert yuio.io._state()._themes_adapted is False

    def test_a_for_term_that_asks_for_the_theme_gets_the_base(self):
        seen: list[object] = []

        class Nosy(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                seen.append(yuio.io.get_theme())
                return super().for_term(term, palette)

        theme = Nosy()
        yuio.io.setup(theme=theme, wrap_stdio=False)

        assert seen and all(s is theme for s in seen)

    def test_a_display_built_by_a_log_handler_during_the_push_ends_up_adapted(self):
        import logging

        class Logging(self.Marking):
            def for_term(self, term, palette, /):
                yuio._logger.warning("during the push")
                return super().for_term(term, palette)

        handler = yuio.io.Handler()
        yuio._logger.addHandler(handler)
        try:
            yuio.io._configure(theme=Logging(), color=yuio.MISSING, interactive=yuio.MISSING)
            yuio.io._state()._themes_adapted = False
            yuio.io.stderr
        finally:
            yuio._logger.removeHandler(handler)

        display = yuio.io._state().display
        assert display is not None
        assert getattr(display.theme, "marked", False)

    def test_a_query_that_raises_yields_none_one_warning_and_no_recursion(
        self, monkeypatch
    ):
        import logging

        def boom(term):
            raise TimeoutError("no answer")

        monkeypatch.setattr(yuio.term, "query_terminal_palette", boom)
        records: list[logging.LogRecord] = []

        class Capture(logging.Handler):
            def emit(self, record):
                records.append(record)

        handler = yuio.io.Handler()
        capture = Capture()
        yuio._logger.addHandler(handler)
        yuio._logger.addHandler(capture)
        try:
            yuio.io.setup(color=True, wrap_stdio=False)
        finally:
            yuio._logger.removeHandler(handler)
            yuio._logger.removeHandler(capture)

        assert yuio.io._state()._palette() is None
        assert len(records) == 1
        assert records[0].exc_info is not None
```

`_PALETTE` is a module-level `yuio.term.TerminalPalette` in `test/test_io.py`; move the constructor of `palette_dark` from `test/test_theme.py` into `test/conftest.py` as `make_palette(lightness=yuio.term.Lightness.DARK) -> yuio.term.TerminalPalette` and build both from it. Delete `TestSetup.test_theme_callable` and `test_a_theme_constructor_that_raises_reaches_its_caller` if Task 11 did not. `test/test_io.py::TestTask.test_a_theme_given_to_a_later_setup_redraws_the_tasks_on_screen` (~6313) and `TestSuspendResumeRedraw.test_a_theme_given_to_a_later_setup_changes_the_task_update_rate` (~1059) keep their intent; they pass a theme instance already.

- [ ] **Step 2: Update the fixture so the mocked terminal is never queried**

In `test/conftest.py::_install_io_state`, after building the state and before installing it:

```python
    # The mocked terminal is never asked for its palette.
    state._palette_value = None
    state._palette_known = True
```

Leave `_themes_adapted` `False`: the first message runs the push on `TestTheme`, whose `for_term` is the base copy. Tests that compare `channel.theme is theme` against the fixture's theme change to `type(...)`/`is yuio.io._state().theme` as they surface.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -x -q -k "ThemeAdaptation or TestSetup"`
Expected: FAIL (`_adapt_themes`, `_palette` missing).

- [ ] **Step 4: The push and the palette memo**

Add to `_IoState`:

```python
    _themes_adapted: bool = False
    _palette_value: yuio.term.TerminalPalette | None = None
    _palette_known: bool = False

    def _palette(self) -> yuio.term.TerminalPalette | None:
        with _IO_LOCK:
            if not self._palette_known:
                palette = None
                error: Exception | None = None
                term = self.stderr_term
                # Only the controlling terminal answers, and only when it is
                # where messages go; nothing is asked in CI.
                if term.color_support >= yuio.term.ColorSupport.ANSI and not yuio.term.detect_ci():
                    tty = yuio.term.get_tty(color_support=self.color)
                    if tty is not None and yuio.term._same_device(term.ostream, tty.ostream):
                        try:
                            palette = yuio.term.query_terminal_palette(tty)
                        except Exception as e:
                            error = e
                # Value before flag: a re-entrant reader gets the cached answer.
                self._palette_value = palette
                self._palette_known = True
                if error is not None:
                    try:
                        yuio._logger.warning("terminal palette query error", exc_info=error)
                    except Exception:
                        # A failed warning must not raise.
                        pass
            return self._palette_value

    def _adapt_themes(self) -> None:
        with _IO_LOCK:
            if self._themes_adapted:
                return
            # Set first, so a `for_term` that reaches `get_theme()` sees the
            # base theme instead of re-entering.
            self._themes_adapted = True
            try:
                stderr_theme = self.theme.for_term(self.stderr_term, self._palette())
                same = yuio.term._same_device(self.stdout_term.ostream, self.stderr_term.ostream)
                stdout_theme = (
                    stderr_theme if same else self.theme.for_term(self.stdout_term, None)
                )
            except BaseException:
                self._themes_adapted = False
                raise
            for channel in (self.stderr_channel, self.bypass_stderr):
                channel.term = self.stderr_term
                channel._theme = stderr_theme
            for channel in (self.stdout_channel, self.bypass_stdout):
                channel.term = self.stdout_term
                channel._theme = stdout_theme
            if self.display is not None:
                self.display.reconfigure(self.stderr_term, stderr_theme)
```

`_configure`: remove the interim channel-term assignment and the two `display.reconfigure` calls; instead, when `color` changed set `state._themes_adapted = False`, `state._palette_known = False`, `state._palette_value = None`; when `theme` changed set `state._themes_adapted = False`; and end both the build branch and the reconfigure branch with `state._adapt_themes()` before returning. The four accessors:

```python
def _stderr_channel() -> MessageChannelBase:
    state = _state()
    state._adapt_themes()
    return state.stderr_channel
```

(same shape for the other three). `_display()`:

```python
def _display() -> _Display:
    with _IO_LOCK:
        state = _state()
        # The push can build a display re-entrantly through a log handler, so
        # the absence check comes after it.
        state._adapt_themes()
        if state.display is None:
            state.display = _Display(state.stderr_term, state.stderr_channel.theme)
        return state.display
```

`_prompt_io`, forced branch: `_PromptIo(_DisplayChannel(tty, bypass_suspension=True, theme=_stderr_channel().theme), tty)`. `get_term()` still reads `_state().stderr_term` without the push.

- [ ] **Step 5: `App.theme`, examples, docs, references, changelog**

`yuio/app.py`: every `yuio.theme.Theme | _t.Callable[[yuio.term.Term], yuio.theme.Theme] | None` (523, 543, 562, 796, 941) becomes `yuio.theme.Theme | None`; `App.theme` docstring: "A theme instance passed to :func:`yuio.io.setup` on every run." Remove the now unused `import yuio.term` if any.

`examples/docs/themes_dynamic_colors.py`:

```python
class Theme(yuio.theme.DefaultTheme):
    def for_term(self, term, palette, /):
        theme = super().for_term(term, palette)

        if palette is None:
            return theme

        background = palette.background
        magenta = palette.magenta

        match palette.lightness:
            case yuio.term.Lightness.LIGHT:
                # Slightly darker than background.
                dark_magenta = magenta.match_luminosity(background.darken(0.2))
            case yuio.term.Lightness.DARK:
                # Slightly lighter than background.
                dark_magenta = magenta.match_luminosity(background.lighten(0.2))
            case _:
                # As dark as background.
                dark_magenta = magenta.match_luminosity(background)

        theme._set_color_if_not_overridden(
            "dark_magenta_bg", yuio.color.Color(back=dark_magenta)
        )
        return theme
```

and `main.theme = Theme()`. `themes_accent_colors.py`, `themes_progress_bars.py`, `themes_tags.py`, `themes_message_decorations.py`: `main.theme = Theme()`. `docs/source/by_example/themes.rst` (~35–40): `main.theme = Theme()` and `yuio.io.setup(theme=Theme())`; the "Set colors dynamically" section (~101–120) describes overriding `for_term` and reading its `palette` argument; check the `:lines:` ranges of the `literalinclude` directives still cover the intended code. `.agents/skills/yuio/references/theming.md` ~135 ("assign the class") and ~190–230 (the `__init__(term)` recipe) are rewritten around `for_term(term, palette)`, `TerminalPalette`, and `main.theme = Theme()`; `.agents/skills/yuio/SKILL.md` where it names `TerminalTheme` or a theme class assignment.

`CHANGELOG.md`:

```markdown
- 💥 Themes are instances that adapt per destination. `yuio.io.setup(theme=)`
  and `App.theme` take a `yuio.theme.Theme` instance, not a class or a
  constructor: `main.theme = MyTheme()`. `DefaultTheme()` takes no arguments;
  `yuio.theme.load()` takes none either. To read the terminal's colors,
  override `Theme.for_term(term, palette)` instead of `__init__`: it must return
  a copy (`super().for_term(...)` gives you one) and may set colors on it with
  `_set_color_if_not_overridden`. `Theme.copy()` is new.
  `yuio.term.TerminalTheme` is renamed to `yuio.term.TerminalPalette`, it no
  longer lives on `Term`, and `yuio.term.query_terminal_palette(term)` asks a
  terminal for it. Yuio asks the controlling terminal once per `setup`, only
  when stderr is that terminal, inside `setup()` or on the first use of
  `yuio.io.stderr`/`stdout`; a channel over any other stream gets no palette,
  and under `prog 2>log` nothing is queried. `get_theme()` returns the theme
  adapted for stderr.
```

- [ ] **Step 6: Run the tests, then the unit gate**

Run: `uv run pytest test/test_io.py test/test_app.py test/test_theme.py -x -q`
Expected: PASS.

Run: `grep -rn "terminal_theme\|TerminalTheme\|theme=Theme\b\|\.theme = Theme$" yuio/ examples/ docs/source/ .agents/ test/`
Expected: no output.

Run: `poe test && poe lint && poe type && poe doc`
Expected: all green.

- [ ] **Step 7: Comment self-review, then commit**

```bash
git add -A
git commit -m "The io state adapts themes once and pushes them into its channels"
```

---
## Unit 6: Logging follows the stderr channel

### Task 14: `Handler.emit` prints through the stderr channel

**Files:**
- Modify: `yuio/io.py` (`Handler` 4837–4856), `.agents/skills/yuio/references/io-output.md` (~378), `CHANGELOG.md`
- Test: `test/test_io.py`

**Interfaces:**
- Produces: `Handler.emit(record)` builds the record's text with `self.format(record)` and prints it through `_stderr_channel()._print(ColorizedString(text), ctx)`, so a record follows the stderr channel's terminal, width, theme and pause rule.

- [ ] **Step 1: Write the failing tests**

Read `TestLog` (`test/test_io.py:8921`) first and check whether any case assumes a record is held by a pause when stderr is a file; rewrite that case to the new rule if so. Then add to `TestLog`:

```python
    def test_a_record_on_a_file_stderr_is_not_held_by_a_pause(
        self, install_output: InstallOutput
    ):
        log = io.StringIO()
        install_output(yuio.term.InteractiveTerm(log, _MockedIStream()), stderr=log)

        with yuio.io.SuspendOutput():
            self.logger.info("during the pause")
            assert "during the pause" in log.getvalue()

    def test_a_record_on_the_task_terminal_is_held_by_a_pause(
        self, ostream: io.StringIO
    ):
        with yuio.io.SuspendOutput():
            self.logger.info("during the pause")
            assert "during the pause" not in ostream.getvalue()
        assert "during the pause" in ostream.getvalue()

    @pytest.mark.usefixtures("fresh_output_layer")
    def test_a_record_that_is_the_first_call_renders_with_the_adapted_theme(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        stderr = _MockedOStream()
        monkeypatch.setattr("sys.stderr", stderr)
        monkeypatch.setattr("sys.stdout", _MockedOStream())
        monkeypatch.setattr("sys.stdin", io.StringIO())
        seen: list[object] = []

        class Marking(yuio.theme.Theme):
            colors = {"log:info": yuio.color.Color.FORE_RED}

            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("log:info", yuio.color.Color.FORE_GREEN)
                seen.append(theme)
                return theme

        yuio.io._configure(theme=Marking(), color=yuio.term.ColorSupport.ANSI, interactive=yuio.MISSING)
        yuio.io._state()._themes_adapted = False

        self.logger.info("first")

        assert seen, "for_term ran"
        assert "\x1b[;32m" in stderr.getvalue()
```

(`\x1b[;32m` is the ANSI code the suite's other assertions use for green foreground; copy the exact code from an existing assertion such as the cyan one in `TestSuspendOutput`.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_io.py -x -q -k "TestLog and (not_held or held_by or first_call)"`
Expected: FAIL (the record is held on the file; the record goes through the display).

- [ ] **Step 3: Rewrite `Handler`**

```python
class Handler(logging.Handler):
    """
    A handler that redirects all log messages to Yuio.

    Records go through :data:`stderr`, so they follow its terminal, width,
    theme and pause rule: when stderr is the terminal that tasks are drawn
    on, :class:`SuspendOutput` holds them; when it is a file, it doesn't.

    """

    def __init__(self, level: int | str = 0):
        super().__init__(level)
        self.setFormatter(Formatter())

    def emit(self, record: LogRecord):
        channel = _stderr_channel()
        msg = yuio.string.ColorizedString(self.format(record).rstrip() + "\n")
        channel._print(msg, channel.make_repr_context())
```

`ColorizedString(text)` with escape codes already in `text` passes them through `as_code` untouched; verify with the tests above. Rewrite the `SuspendOutput` docstring sentence about records ("Records printed by a Handler always go through the display") to "Records printed by a :class:`Handler` follow :data:`stderr`."

- [ ] **Step 4: Docs and changelog**

`.agents/skills/yuio/references/io-output.md` ~378: replace the paragraph about records always going through the output layer with the rule above. `CHANGELOG.md`:

```markdown
- 💥 Log records printed by `yuio.io.Handler` follow `yuio.io.stderr`: when
  stderr is a file or pipe, a `SuspendOutput` pause no longer holds them back.
```

- [ ] **Step 5: Run the tests, then the unit gate**

Run: `uv run pytest test/test_io.py -x -q -k TestLog`
Expected: PASS.

Run: `poe test && poe lint && poe type && poe doc`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "Log records print through the stderr channel"
```

---

## Unit 7: The bug report reads the state

### Task 15: `yuio.dbg._terminal` reads the state, one guarded group at a time

**Files:**
- Modify: `yuio/dbg.py` (`_terminal` 285–324)
- Test: `test/test_dbg.py`

**Interfaces:**
- Consumes: `yuio.io._state()`, `_IoState.color`, `.interactive`, `.stderr_term`, `.stdout_term`, `._palette()`, `yuio.term.get_tty_ostream()`, `get_tty_istream()`.

- [ ] **Step 1: Write the failing tests**

Add to `test/test_dbg.py`:

```python
def test_terminal_section_lists_per_destination_colors_and_settings():
    sio = io.StringIO()
    yuio.dbg.print_report(dest=sio)
    res = sio.getvalue()

    assert "color setting" in res
    assert "stderr colors" in res
    assert "stdout colors" in res
    assert "interactive" in res
    assert "has terminal palette" in res
    assert "tty output" in res


def test_terminal_section_survives_a_broken_io_state(monkeypatch):
    def broken():
        raise RuntimeError("io is broken")

    monkeypatch.setattr("yuio.io._state", broken)
    sio = io.StringIO()
    yuio.dbg.print_report(dest=sio)
    res = sio.getvalue()

    assert res.count("io is broken") == 1
    assert "tty output" in res
    assert "tty input" in res


@pytest.mark.usefixtures("fresh_output_layer")
def test_producing_the_report_builds_no_display(monkeypatch):
    # No state at all, no controlling terminal, plain standard streams.
    monkeypatch.setattr("sys.stderr", io.StringIO())
    monkeypatch.setattr("sys.stdout", io.StringIO())
    monkeypatch.setattr("sys.stdin", io.StringIO())
    monkeypatch.setattr(yuio.term, "_TTY_OSTREAM", None)
    monkeypatch.setattr(yuio.term, "_TTY_ISTREAM", None)

    yuio.dbg.print_report(dest=io.StringIO())

    state = yuio.io._STATE
    assert state is not None
    assert state.display is None
```

(`fresh_output_layer` sets `yuio.io._STATE` to `None` and restores it; `import yuio.io` and `import yuio.term` at the top of `test/test_dbg.py`.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest test/test_dbg.py -x -q`
Expected: FAIL (`stderr colors` missing; a broken `_state` loses the section).

- [ ] **Step 3: Rewrite `_terminal`**

```python
def _terminal() -> Report:
    import subprocess

    import yuio.io
    import yuio.term

    report = Report("Terminal and CLI")

    report.items.append(("term", os.environ.get("TERM", "")))
    report.items.append(("colorterm", os.environ.get("COLORTERM", "")))
    report.items.append(("shell", os.environ.get("SHELL", "")))
    report.items.append(("ci", repr(yuio.term.detect_ci())))

    if os.name != "nt":  # pragma: no cover
        with report_exc(report, "wsl"):
            try:
                wslinfo = subprocess.getoutput("wslinfo --version")
            except FileNotFoundError:
                wslinfo = "None"
            report.items.append(("wsl", wslinfo))

    report.items.append("Term")

    state = None
    with report_exc(report, "io state"):
        state = yuio.io._state()

    if state is not None:
        with report_exc(report, "colors"):
            report.items.append(("color setting", repr(state.color)))
            report.items.append(("stderr colors", repr(state.stderr_term.color_support)))
            report.items.append(("stdout colors", repr(state.stdout_term.color_support)))
            report.items.append(("interactive", repr(state.interactive)))
        with report_exc(report, "streams"):
            term = state.stderr_term
            report.items.append(("ostream", repr(term.ostream)))
            report.items.append(("ostream is tty", repr(term.ostream_is_tty)))
            report.items.append(("istream", repr(term.istream)))
            report.items.append(("istream is tty", repr(term.istream_is_tty)))
            report.items.append(("same device", repr(term.is_same_device)))
            report.items.append(("unicode", repr(term.is_unicode)))
        with report_exc(report, "palette"):
            report.items.append(("has terminal palette", repr(state._palette() is not None)))

    report.items.append("TTY")

    with report_exc(report, "tty"):
        report.items.append(("tty output", repr(yuio.term.get_tty_ostream())))
        report.items.append(("tty input", repr(yuio.term.get_tty_istream())))

    return report
```

- [ ] **Step 4: Run the tests, then the unit gate**

Run: `uv run pytest test/test_dbg.py -x -q`
Expected: PASS.

Run: `poe test && poe lint && poe type && poe doc`
Expected: all green.

Run: `poe test-all`
Expected: all green on 3.10–3.14 (the free-threaded build and the 3.10 slots case both run here).

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "The bug report reads the io state one guarded group at a time"
```

---

## Final checks

- [ ] **Whole-branch grep for the removed names** (must print nothing):

```bash
grep -rn "ignore_suspended\|_make_ctx\|_make_repr_context\|fallback_width\|make_dummy()\b.*Term\|terminal_theme\|TerminalTheme\|allow_env_overrides\|_question_channel\|_build_channel\|_build_output\|_output()\|_TtyChannel\|set_theme\|_EXPLICIT_COLOR_SUPPORT\|_COLOR_POLICY_PERFORMED\|_detect_explicit_" yuio/ test/ conftest.py examples/ docs/source/ .agents/ | grep -v "docs/plans/"
```

- [ ] **The spec's module invariants**: `grep -n "sys\.std\(out\|err\)" yuio/term.py` prints only the canonical `__stdin`/`__stdout`/`__stderr` definitions and `_find_tty`'s fallback; `grep -n "sys.argv" yuio/ --include=*.py` prints only `yuio/app.py`; `grep -n "^_[A-Z_]* *[:=]" yuio/io.py` prints `_IO_LOCK`, `_STATE`, `_CURRENT_TASK` and type aliases only.

- [ ] **Changelog**: seven `💥` entries under `## [Unreleased]`, one per unit, and `poe lint` has normalised their prefixes.

## Self-Review (done while writing)

**Spec coverage.** S-1/S-2/S-3 → Tasks 6–7. S-4/S-7/S-40 → Task 12. S-5/S-6/S-8/S-36/S-37 → Task 8 (palette globals in Task 12). S-9 → Task 9. S-10/S-27/S-28/S-29/S-30/S-31 → Tasks 12–13. S-11/S-12/S-13/S-14/S-15/S-16/S-38/S-39/S-41 → Task 11 (push parts in Task 13). S-17/S-18/S-21/S-22/S-23/S-24 → Tasks 1, 2, 7, 10. S-19/S-20 → Task 10. S-25/S-26/S-32 → Tasks 4–5, 7. S-33 → Tasks 1 and 14. S-35 → Task 15. Every "How you know it worked" test in the spec's seven units has a named test above; the job-control classes run in Tasks 7 and 11.

**Type consistency.** `_prompt_io(prompt_state)` returns `_PromptIo(channel, term)` in Tasks 7, 11, 13. `_make_channel(term, task_ostream)` in Tasks 7 and 11 and the fixture. `_bypass_twin` from Task 2 is reused by `_build_state` and the fixture. `_Display.reconfigure(term, theme)` in Tasks 11 and 13. `MessageChannelBase._default_width()` from Task 1 is changed in Task 5 and unchanged afterwards. `_install_io_state(..., color=None, interactive=None)` in Tasks 11 and 13.

**Placeholders.** None: each code step shows the code; mechanical rewrites (35 `Term(...)` sites, docs) carry the rule, the grep, and an example per shape.

**Review Focus.** Five lines, each with its test in Tasks 4, 5, 10, 11.
