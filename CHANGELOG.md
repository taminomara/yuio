# Changelog

<!--
NOTE: if you're unsure which emojis to use, use the following prefixes instead of them
and run `poe lint` to replace:

- [added] ...
- [changed] ...
- [deprecated] ...
- [removed] ...
- [performance] ...
- [fixed] ...
-->

## [Unreleased]

- 💥 Themes are instances that adapt per destination. `yuio.io.setup(theme=)` and
  `App.theme` take a `yuio.theme.Theme` instance, not a class or a constructor:
  `main.theme = MyTheme()`. `DefaultTheme()` takes no arguments;
  `yuio.theme.load()` takes none either. To read the terminal's colors, override
  `Theme.for_term(term, palette)` instead of `__init__`: it must return a copy
  (`super().for_term(...)` gives you one) and may set colors on it with
  `_set_color_if_not_overridden`. `Theme.copy()` is new.
  `yuio.term.TerminalTheme` is renamed to `yuio.term.TerminalPalette`, it no
  longer lives on `Term`, and `yuio.term.query_terminal_palette(term)` asks a
  terminal for it. Yuio adapts the theme when the theme, the color setting or
  the interactive setting changes — inside `setup()`, or when
  `yuio.io.stderr`/`stdout` first format a message — and asks the terminal
  behind stderr for its colors when the run is interactive, that is, stderr and
  stdin are one terminal, outside CI, and `--no-interactive` isn't given; a
  channel over any other stream gets no palette, and under `prog 2>log` or
  `prog <file` nothing is queried. `get_theme()` returns the theme adapted for
  stderr.
- 💥 Color detection follows the controlling terminal. `TERM` and `COLORTERM`
  describe the terminal the program was started from, so detection applies them
  only to a stream that is that terminal: a standard stream on another terminal,
  or in a program with no controlling terminal (one started through `setsid`),
  prints plain until you pass `--color`. Forced color (`--color`, `FORCE_COLOR`)
  keeps the level `TERM` describes on any stream, as before, so
  `prog --color | less -R` still shows every color. `NO_COLOR`,
  `FORCE_NO_COLOR`, `FORCE_COLOR` and `YUIO_FORCE_FULL_TERM_SUPPORT` now apply
  to a terminal resolved with `color_support=None`: the program's own standard
  streams, `yuio.term.get_tty()`, and a stream you pass `None` for. A terminal
  you build with `yuio.term.get_term_from_stream` or
  `yuio.io.MessageChannel.from_stream` is plain, even over a terminal, unless
  you pass `color_support=`: a level, `True`, `None` to detect, or
  `yuio.io.get_color_setting()`, the program's `--color` setting, to follow it.
  `allow_env_overrides` is gone. Only `yuio.app` reads the command line: a
  script that uses `yuio.io` without `yuio.app` no longer picks up `--color`,
  and `App.run(args=[...])` honours the flags in `args`. `yuio.io.setup` gained
  `color=` and `interactive=` and re-applies them on every call, so
  `prog --no-color` prints plain text from the moment `App.run` starts even if
  something was printed at import time. Touching `yuio.io.stderr`, a channel,
  `get_theme()` or `get_term()` no longer wraps the standard streams; they are
  wrapped when Yuio first needs its task display. `get_term()` never opens the
  controlling terminal either.
  `yuio.term.get_interactive_term_from_streams(ostream, istream)` builds a
  terminal over a pair of streams; `get_term_from_stream` takes one stream.
- 💥 The command-line scan that resolves colors before argument parsing accepts
  only the spellings the help message shows: `--color`, `--color=<value>` and
  `--no-color`. The undocumented `--force-color`, `--force-no-color` and
  `--colors=<value>` are no longer recognized and pass through to the parser,
  which rejects them as unknown flags.
- 💥 `yuio.exec.exec` now returns a `yuio.exec.ExecResult` with both `stdout` and
  `stderr` attributes (rather than just stdout). Replaced the `logger=` /
  `level=` kwargs with per-stream `stdout=` / `stderr=` handler arguments that
  accept a callable, `yuio.io.MessageChannelBase`, `logging.Logger`, logger
  name, or list thereof. Handlers follow the printf-style `(msg, *args)` calling
  convention; the framework passes each line as a format argument so subprocess
  output is never parsed as color tags or `%`-style format specifiers. Use
  `yuio.exec.as_line_handler` to wrap a plain `(line) -> None` callable into a
  handler. Added `yuio.exec.with_prefix` adapter to recover the previous `"-> "`
  line prefix on stderr forwarding (used by default).
- 💥 `yuio.git.Repo.git` now returns the `yuio.exec.ExecResult` from the
  underlying `exec()` call instead of just its `stdout` bytes. Callers must
  unwrap `.stdout` themselves.
- 💥 `yuio.io.ask[T](...)` is now inferred correctly by `ty` and mypy, not just
  pyright — it returns `T` under all three checkers for plain types, enums,
  generic collections, and classes (previously every `ask[...]` call needed a
  `# ty:ignore`). As a trade-off, an `ask[...]` whose subscript is a
  `typing.Literal`, `typing.Annotated`, or a union no longer type-checks (it
  still works at runtime): pass such a type via `parser=` or add a
  `# type: ignore`. `yuio.io.ask` is now a callable instance rather than a
  class.
- 💥 `yuio.io.SuspendOutput` no longer takes a channel argument, and it now
  pauses only output that goes through Yuio's output layer: `yuio.io.stderr` and
  `yuio.io.stdout` when they reach the terminal that tasks are drawn on, writes
  to `sys.stdout` or `sys.stderr` while those streams are wrapped (a `print`, or
  a `yuio.io.MessageChannel` built over a wrapped stream), and records printed
  by a `yuio.io.Handler`, which follow `yuio.io.stderr`. A
  `yuio.io.MessageChannel` over any other destination keeps writing during a
  pause. The standard streams are paused together when they reach the same
  device: under `prog > /dev/tty` both built-in channels are paused, under
  `prog > out.txt` only `yuio.io.stderr` is, and under `prog 2>log` neither is.
- 💥 `yuio.io.SuspendOutput` is a plain context manager, not a channel. To print
  past a pause, use its `stderr` and `stdout` attributes:
  `with SuspendOutput() as o: o.stderr.info(...)`. `ignore_suspended=` is gone
  from `MessageChannel`, the message methods and `yuio.io.raw()`, and message
  methods no longer accept `ctx=`; a channel formats for its own destination.
  Subclasses that narrowed their context override `make_repr_context` instead of
  the removed `_make_ctx` hook, and `_print` takes `(msg, ctx)` only.
  `yuio.io.stdout` and `yuio.io.stderr` are `MessageChannel` instances but are
  declared as `MessageChannelBase`, so annotate with the base.
- 💥 `yuio.io.MessageChannel` takes a `yuio.term.Term` as its single required
  first argument: `MessageChannel(some_term)`. To send messages to a stream,
  build the channel with
  `yuio.io.MessageChannel.from_stream(open("run.log", "w"), width=120)`. The
  `to_stdout=` / `to_stderr=` shortcuts are gone; use `yuio.io.stdout` and
  `yuio.io.stderr`. `yuio.io.MessageChannel()` with no destination raises
  `TypeError`; pass `yuio.io.stderr.term` to copy the default channel's
  destination. A stream is queried through `yuio.term.get_term_from_stream` with
  its defaults, so `--color` and the color environment variables don't apply to
  it; pass `color_support=` to enable colors. The remaining arguments (`theme`,
  `multiline`, `highlighted`, `max_depth`, `width`) are keyword-only, and the
  signature now exists at runtime, so a misspelled or removed argument raises
  `TypeError`.
- 💥 `yuio.io.MessageChannel` writes to its destination directly, under its own
  lock. Two channels over one file can interleave with each other. A write to
  the channel's own destination is not sequenced against the task display, and
  `yuio.io.SuspendOutput` doesn't hold it: a channel over
  `yuio.io.orig_stderr()`, or over `sys.stderr` under
  `yuio.io.setup(wrap_stdio=False)`, lands on top of a running task's display. A
  channel over a wrapped standard stream still hides tasks and waits out a
  pause; build the channel over `yuio.io.orig_stderr()` to write past it.
  `yuio.io.stderr` and `yuio.io.stdout` go through the output layer only when
  they reach the terminal that tasks are drawn on.
- 💥 `yuio.io.wrap_streams` wraps only the standard streams that reach the
  terminal that tasks are drawn on. A `sys.stdout` that is a terminal on another
  device is left alone, and a `print` to it goes straight out.
  `yuio.io.streams_wrapped()` says whether that pass has run, not whether a
  given stream is wrapped; compare a stream with `yuio.io.orig_stdout()` or
  `yuio.io.orig_stderr()` for that.
- 💥 Message functions and channel message methods no longer take destination
  arguments (`term=`, `to_stdout=`, `to_stderr=`) or formatting overrides
  (`theme=`, `multiline=`, `highlighted=`, `max_depth=`, `width=`), nor a
  `ctx=`. Set them on the channel instead:
  `MessageChannel.from_stream(open("run.log", "w"), width=120).info(...)`.
- 💥 `yuio.io.make_repr_context` is gone; use
  `yuio.io.MessageChannelBase.make_repr_context`.
  `yuio.io.stderr.make_repr_context()` replaces the no-argument call, and
  `yuio.io.MessageChannel(term=t).make_repr_context()` gives a context for any
  other terminal. The width is measured from the destination's stream when it is
  a terminal, and is unlimited otherwise.
- 💥 `yuio.io.ask` and `yuio.io.wait_for_user` ask only when the run is
  interactive, decided once per `yuio.io.setup()` from the standard streams: no
  continuous integration environment detected, a console attached (only Windows
  can be without one), and `sys.stdin` and `sys.stderr` the same terminal.
  Neither function accepts a destination; the prompt goes to the default
  channel's terminal and the answer is read from its input stream. When the run
  is not interactive, `ask` applies `default` or raises `UserIoError`,
  `wait_for_user` returns, and the input stream is left unread. **A redirect on
  `stdin` or `stderr` stops questions.** `prog < answers.txt` used to prompt on
  `/dev/tty`; it now takes `default`. `prog 2>log` stops them too: give every
  question a `default`, or pass `--interactive` to ask anyway. `sys.stdout` is
  not consulted, so `prog > config.yaml` keeps prompting. A backgrounded run
  with both streams on the terminal still stops itself, prints the `fg` that
  resumes it, and asks when brought to the foreground; a run whose question goes
  anywhere else doesn't stop. Questions for secret values follow the same rule,
  and the record of a question and its answer goes where the prompt appeared. A
  terminal that can't be written to no longer diverts to the default channel: a
  message you send through it raises, and a notice Yuio places is dropped.
- 💥 `yuio.io.edit` and `yuio.io.shell` use the same interactivity check as
  `yuio.io.ask`. Under `prog 2>log` they raise `UserIoError` where they used to
  open an editor; pass `--interactive` to keep the old behavior.
  `prog > result.txt` is unaffected. The child gets the streams a question would
  use, so a program talking on a second terminal hands the child that one rather
  than the controlling terminal. Streams with no file descriptor for a child to
  inherit still raise.
- 💥 `yuio.io.ask`'s defaults are renamed: `default` is now the value applied
  when the question can't be asked (formerly `default_non_interactive`), and
  `default_interactive` is the value the prompt offers and `enter` accepts
  (formerly `default`). Passing only `default_interactive` means the question
  has no non-interactive answer. **A call left as `default=X` keeps working but
  changes meaning: it now applies `X` when the run is not interactive and offers
  nothing at the prompt.** Rename it to `default_interactive=X` to keep the
  prompt behavior, or pass both. `yuio.io.wait_for_user` is unaffected.
- 💥 The standard streams are wrapped the first time Yuio needs its task display,
  not on the first touch of `yuio.io`: at `yuio.io.setup()` or
  `yuio.io.wrap_streams()`, or at the first task, question,
  `yuio.io.SuspendOutput`, or message that goes to the terminal that tasks are
  drawn on. A channel of your own, `yuio.io.get_theme()`, `yuio.io.get_term()`
  and a message to a redirected stream leave them alone, and importing `yuio.io`
  still wraps nothing. `yuio.io.setup(wrap_stdio=)` is three-way: `True` wraps,
  `False` puts the originals back, and leaving it out keeps the streams as they
  are, so a later `setup(theme=...)` no longer re-wraps streams you restored. To
  keep Yuio from wrapping them at all, make `yuio.io.setup(wrap_stdio=False)`
  the first call into `yuio.io`. `sys.stdout` and `sys.stderr` are captured on
  the first use of `yuio.io`, so anything of your own that wraps or replaces
  them (colorama, a capture harness, a logging shim) has to go in before that
  first call, not only before `yuio.io.setup()`. `yuio.io.orig_stdout` and
  `yuio.io.orig_stderr` return the originals, and `yuio.io.restore_streams()`
  puts them back.
- 💥 `yuio.term.Term` now describes only the output side of a terminal
  (`ostream`, `color_support`, `ostream_is_tty`, `is_unicode`). The input side
  lives on the new `yuio.term.InteractiveTerm` (`istream`, `istream_is_tty`,
  `is_same_device`, `is_tty`, `can_run_widgets`), which widgets, prompts,
  editors and child processes take. `Term.make_dummy` is gone. `ostream_is_tty`
  and `istream_is_tty` are plain device facts: in CI they are `True` on a real
  terminal, while tasks and prompts still behave as before because the CI rule
  is applied where they are drawn, except under `--interactive`, where a prompt
  on a real terminal inside CI now runs as a widget and stops for `fg` like one
  outside CI. A pair of streams on two different terminals can no longer run
  widgets. Widget drivers get their terminal from the new `yuio.io.get_term()`
  instead of `yuio.io.stderr.term`.
- 💥 `yuio.term.get_tty()` returns `yuio.term.InteractiveTerm | None`. It used to
  fall back to a terminal built over `stdin`/`stdout` when `/dev/tty` (or the
  Windows console) could not be opened; it now returns `None` when either side
  is unavailable or the two sides are different devices. Check the result before
  using it.
- 💥 `yuio.term.get_tty_size` takes the stream to measure as a new leading
  positional argument, defaulting to the controlling terminal. A fallback passed
  positionally, as `get_tty_size((100, 40))`, is now taken as the stream;
  rewrite it as `get_tty_size(fallback=(100, 40))`. `COLUMNS` and `LINES`
  describe the controlling terminal, so they override the measured size only
  when the measured stream is it.
- 💥 Output redirected to a file or pipe is no longer wrapped, and a terminal
  whose size cannot be measured wraps at 80 columns.
  `yuio.theme.Theme.fallback_width` and the `fallback_width` theme-file key are
  gone; pass `width=` to a `yuio.io.MessageChannel` instead. An explicit
  `width=None` on `MessageChannel`, `Wrap`, `Md`, `Rst`, `Hr`,
  `ReprContext.with_settings`, `str`, `repr`, `convert` and
  `RenderContext.make_repr_context` now means "no wrapping"; leaving the
  argument out inherits as before. A
  `yuio.string.ReprContext(term=..., theme=...)` built by hand is the exception:
  with no `width` it used to wrap at the theme's fallback width and now doesn't
  wrap at all, so pass `width=` to keep wrapping. Horizontal rules with no width
  draw 80 columns. `--help` piped to a file still wraps at 80.
- 💥 `yuio.theme.Theme.separate_headings` is gone, along with its `ThemeData`
  field, and `yuio.io.raw` / `yuio.io.MessageChannelBase.raw` no longer take
  `heading=`. A heading is printed with no blank line before or after it;
  `yuio.io.heading()` is otherwise unchanged. A theme file that sets
  `separate_headings` is ignored.
- 💥 `yuio.io.setup` no longer takes `term=`. Build a channel for the destination
  instead: `yuio.io.MessageChannel.from_stream(open("run.log", "w")).info(...)`.
  `sys.stdout` and `sys.stderr` are still captured and bound to the built-in
  channels on the first use of `yuio.io`.
- 💥 Animated progress renders only where the default channel writes, and nothing
  moves it. `yuio.io.setup(term=)` used to let a program with a redirected error
  stream keep its progress bars; a `yuio.io.MessageChannel` over a terminal
  doesn't do that. Under `prog 2>log` a task reports its status as plain lines
  into `log`, with no opt-out. A question under `--interactive` is the only
  output that goes to a terminal the default channel doesn't point at.
- 💥 `_repr_ctx_kwargs` lives on `yuio.io.MessageChannel` rather than on
  `yuio.io.MessageChannelBase`, and no longer holds `ignore_suspended`, `term`
  or `theme`. The `_update_kwargs` hook is gone. A channel deriving from the
  base directly, such as `yuio.io.LogTask.channel`, has no `_repr_ctx_kwargs`.
- 💥 `yuio.io.MessageChannelBase.term` is a plain attribute set by the base
  constructor from its first argument. A subclass deriving from the base
  directly passes the terminal its `_print` writes to; a subclass with a `term`
  property of its own clashes with the attribute, and a read-only property fails
  at construction. Pass the terminal to the base or assign to `self.term`.
  Assigning to `term` retargets a `yuio.io.MessageChannel`; for
  `yuio.io.LogTask.channel`, which prints through the default channel, it only
  changes which terminal messages are sized for.
- 💥 `yuio.parse.Union.options` returns `None` when any of its parsers can't
  enumerate its values, instead of returning the ones that can. A
  `yuio.parse.Set` over such a union, like `set[Literal["a", "b"] | str]`, now
  gets a text input instead of a multi-selection widget.
- 💥 The child that `yuio.io.edit` and `yuio.io.shell` launch gets the terminal
  on all three streams; its error stream used to be inherited. Under
  `prog 2>log --interactive` the child's errors now go to the terminal, not to
  `log`.
- 💥 Log records printed by `yuio.io.Handler` follow `yuio.io.stderr`: when
  stderr is a file or pipe, a `SuspendOutput` pause no longer holds them back.
- 💥 The terminal section of a `--bug-report` dump lists the color level of each
  standard stream (`stderr colors`, `stdout colors`), the `color` and
  `interactive` settings, and `has terminal palette`; the `color support`,
  `explicit colors`, `colors` and `has terminal theme` lines are gone. The
  section is collected one guarded group at a time, so an io layer that can't be
  built costs one line instead of the whole section.
- ✨ Added `--interactive` and `--no-interactive`, declared on a `yuio.app` root
  app beside `--color`. `yuio.app.App.run` pre-scans its `args` for them and
  passes them to `yuio.io.setup`, so they apply to output that happens before a
  parser exists. The scan stops at `--` and never consumes the token after a
  flag; `--interactive` also takes a joined value (`true`, `false`, `1`, `0`,
  `y`, `n`, `yes`, `no`), and `--no-interactive` takes none. `--no-interactive`
  asks nothing: every question takes its `default` or raises. `--interactive`
  asks even when the run would be judged non-interactive, and moves the question
  (its prompt, the record of the answer, and parse errors) to the terminal from
  `yuio.term.get_tty`. Other messages stay where they were sent. When
  `yuio.term.get_tty` returns `None`, the question stays on the default
  channel's destination: under `prog 2>log --interactive` in a container with no
  controlling terminal, the prompt goes into `log` and the answer is read from
  `sys.stdin`. `yuio.io.edit` and `yuio.io.shell` have no such fallback and
  raise when there is no terminal. There is no environment variable for the
  flag; outside `yuio.app`, pass `yuio.io.setup(interactive=...)`. Both flags
  are reserved: an app that declares an `interactive` parameter, or uses either
  flag, raises `TypeError` when its arguments are parsed; rename the parameter
  or use different flags.
- ✨ Added `yuio.io.interactive()`, which reports whether the run is interactive.
  Every question, pause, editor, and sub-shell consults it. It is resolved once
  per `yuio.io.setup()`, so a program can branch on it at startup. Calling it
  neither builds the task display nor wraps a stream.
- ✨ A question `yuio.io.ask` doesn't ask now prints one line to the destination
  the prompt would have used, naming the question, the value applied, and the
  reason: `interactive mode is turned off`, `no console is attached`,
  `a continuous integration environment was detected`,
  `the input stream is not a terminal`, `the output stream is not a terminal`,
  or `the input and the output streams are different devices`. A question that
  ran out of input reports `the input stream ran out`. The line is an ordinary
  message, not a log record, so `-v` doesn't gate it. For a parser that reports
  `is_secret()` the value is left out. A question with no `default` still raises
  `UserIoError` and prints nothing; the error now names the same condition.
- ✨ Added `yuio.io.stdout` and `yuio.io.stderr`, channels over the program's
  standard streams, replacing `to_stdout=` / `to_stderr=`. Both are built on
  first access; importing `yuio.io` constructs nothing. `yuio.io.stderr` is the
  default channel itself, so `yuio.io.stderr.enabled = False` silences
  `yuio.io.info` and the rest. It also carries the report of a theme that could
  not be loaded; disabling it can't suppress that report, which is placed while
  the channel is built. A misspelled name on `yuio.io` is still a type error
  under pyright, ty, and pyrefly.
- ✨ Added `yuio.io.MessageChannelBase.term`, the terminal a channel writes to,
  replacing `channel.make_repr_context().term`.
- ✨ Added `yuio.io.MessageChannelBase`, the common interface of message
  channels. Annotate with it to accept any channel, as `yuio.exec.Handler` does.
  It formats a message and passes the result to `_print`, which a subclass
  deriving from the base directly must implement; `yuio.io.MessageChannel`
  provides one that writes to its destination. The `_is_enabled` hook is
  documented there.
- ✨ Added `total` parameter to `yuio.io.Task.iter`, allowing its usage with
  unsized iterators. Helpful when used with `as_completed`-like functions.
- ✨ Added utilities for displaying progress while sleeping or polling with
  timeout.
- ✨ Added post-validate method for config for cross-field validation.
- ✨ Added config base that resolves file-based include statements.
- ✨ Added `yuio.io.LogTask`: a `Task` variant with a rolling log-line pane, fed
  via an attached `MessageChannelBase` (`task.channel.info(...)`,
  `task.channel.warning(...)`, etc.). Comes with new `task/log` theme entries
  (decoration and color).
- ✨ Added `yuio.string.ColorizedString.splitlines()`.
- 🔧 `str()` on a `yuio.string.Format`, `Wrap`, `Md`, `Hr`, and the other lazily
  formatted values no longer touches the output layer or imports `yuio.io`. It
  renders with no terminal capabilities and a width of 80, on every thread and
  at any point in the run. To render for a destination, use
  `yuio.io.stderr.make_repr_context().str(value)` or
  `yuio.io.MessageChannel(term=t).make_repr_context().str(value)`, or build a
  context with `yuio.string.ReprContext.make_dummy()`.
- 🔧 Refactored message channels to own the message-rendering pipeline, which
  lives on `yuio.io.MessageChannelBase`. Module-level `yuio.io.info` / `warning`
  / ... / `raw` are now thin proxies over a default channel singleton. New
  override hooks `yuio.io.MessageChannelBase._print`, `make_repr_context`, and
  `_get_indent` let custom channels redirect output or customize per-message
  rendering.
- 🔧 Added `yuio.io.Task._make_widget` extension hook for plumbing extra widget
  kwargs from a `Task` subclass to its widget.
- 🔧 Tasks now automatically pick up parents, no need to thread parent task
  through layers of functions.
- 🔧 Sub-tasks are now non-persistent by default.
- 🔧 Unknown directives now get a syntax-neutral fallback title (`name: arg`)
  instead of one written in RST syntax (`.. name:: arg`), which was wrong for
  Markdown input.
- 🔧 `--color` no longer accepts values with dashes or underscores at arbitrary
  positions, such as `--color=t-r-u-e` or `--color=y_e_s`. The scan that
  resolves colors now accepts the same spellings argument parsing does.
- 🐛 A backgrounded `yuio.io.shell` now prints the `fg` that resumes it, as
  `yuio.io.edit` does; before, the child took `SIGTTIN` at its first read and
  the job stopped with nothing on screen. Neither stops when a continuous
  integration environment was detected.
- 🐛 A plain line prompt (the one a terminal without color support gets) now
  lists the values its parser accepts when the set is fixed. `yuio.parse.OneOf`
  used to drop the list once it reached eighty characters, and a
  `yuio.parse.Union` or `yuio.parse.Set` over such a list showed
  `{<str>|us-east|eu-west}` or `<str>[ <str>[ ...]]`. A collection lists its
  item's values once, as `{a|b}[ ...]`, or `{a|b}[,...]` with its delimiter.
  `yuio.parse.Optional`, `yuio.parse.Map`, `yuio.parse.Apply`, and
  `yuio.parse.WithMeta` around a collection keep the list, including the
  `Optional` that `default=None` adds; `yuio.parse.WithMeta(desc=...)` no longer
  hides it. Pass `input_description=` to show something else. A list wider than
  the destination wraps. Listing the values calls a `yuio.parse.Map`'s function
  once per value; if it raises, the list is dropped. A prompt that gets a widget
  is unchanged.
- 🐛 Fixed `yuio.io.ask` looping forever when its input stream reached end of
  input at a plain prompt (`NO_COLOR=1` is enough to get one): a question with
  no default answered by Ctrl-D printed "Input is required." and asked again.
  End of input now takes `default`, and raises `UserIoError` when there is none,
  so `ask("Continue?", default_interactive=False, default=True)` continues on
  `Ctrl+D`. An `OSError` from the input stream still raises `UserIoError`.
- 🐛 Fixed a message taking its width from the terminal size measured when the
  default channel's render canvas was last prepared, so a terminal resized since
  then wrapped output to its old width. A message now measures its destination
  as it writes. A message into a pipe no longer takes its width from the
  process's terminal.
- 🐛 Fixed a `yuio.io.MessageChannel` subclass that overrides `term` reporting
  one terminal while its messages went to another. The override now decides
  where they go.
- 🐛 Fixed JsonSchema for enums when `to_dash_case` is enabled.
- 🐛 Fixed `yuio.md` crashing with an `AssertionError` on image syntax
  (`![alt](url)`). Images render as hyperlinks carrying their alt text, and an
  image's alt text may now contain a link (links still can't nest in links).
- 🐛 Fixed `yuio.md` rejecting links whose components are separated by extra
  whitespace or a line ending, such as `[text](  /url  "title"  )`. Spaces,
  tabs, and up to one line ending are now allowed around a link's destination
  and title, as CommonMark specifies.
- 🐛 Fixed `yuio.md` rejecting links with an empty destination, such as
  `[text]()`, which CommonMark renders as a link to an empty URL (the angled
  form `[text](<>)` already worked). A link reference definition written on the
  line after its label now also stores the parsed destination rather than the
  raw line, so `<bar>` resolves to `bar` instead of `<bar>`.
- 🐛 Fixed `yuio.ext.sphinx` failing to load into a second Sphinx application in
  the same process (as `sphinx-autobuild` does on every rebuild) with
  `TypeError: 'module' object is not callable`. Importing the extension's
  private `setup` submodule was shadowing its `setup()` entry point; the
  submodule is now named `_setup`.
- 🐛 Corrected docstrings that described behavior Yuio does not have: the
  `yuio.rst.RstParser` class docstring described CommonMark, `doc_inline` /
  `__yuio_doc_inline__` claimed an effect on Sphinx output (it only shapes the
  Json schema), `yuio.md` claimed full CommonMark support (raw HTML, autolinks,
  and two-trailing-space hard breaks are not supported), `yuio.io.md` /
  `yuio.io.rst` misstated which block markup each parser handles, and
  `yuio.io.edit` claimed to raise when the program's own `stdin` or `stderr` is
  piped or redirected to a file (it opened the terminal separately, and raised
  only where no terminal was reachable).
- 🐛 Fixed `yuio.string.ColorizedString.wrap` producing lines wider than the
  requested width when text contained a run of two or more spaces. Such a run
  was counted as one cell wide, so every following word on the line was placed
  using an under-counted width.
- 🐛 Fixed the first use of `yuio.io` from a worker thread crashing with
  `ValueError: signal only works in main thread of the main interpreter`. Any
  first call that reached the output layer triggered it, including
  `yuio.io.info()`, `yuio.io.get_theme()`, and `yuio.io.setup()`. Converting a
  lazily formatted value to a string no longer starts a background thread or
  replaces the `SIGCONT` disposition. Yuio leaves the `SIGCONT` disposition
  alone when it can't restore the previous handler, such as one an embedding
  host installed.
- 🐛 Fixed tasks being redrawn at a stale screen position after the process was
  suspended and resumed (`C-z` followed by `fg`). Yuio notices a suspension by
  measuring how long an update took, but discarded that measurement whenever the
  update itself was dropped by the task update rate limit, so the position was
  never corrected.
- 🐛 Fixed `yuio.io.edit` and `yuio.io.shell` letting an
  `io.UnsupportedOperation` escape when the terminal's streams have no file
  descriptor to hand to the child process. Both now raise `yuio.io.UserIoError`,
  and both document it.
- 🐛 Fixed `yuio.io.shell` reporting a failure to run an editor when it could not
  run a shell.
- 🐛 Fixed the notice naming the `fg` that resumes a backgrounded program being
  held back by `yuio.io.SuspendOutput`, so a question asked inside a caller's
  suspension stopped the program with the notice still queued. The notice now
  bypasses the pause, as the prompt does. The same notice from `yuio.io.edit`
  bypasses it too.
- 🐛 Fixed output held back by `yuio.io.SuspendOutput` being left in a stream's
  buffer when output resumed, so messages queued during a pause could be missing
  from a redirected file until the program exited. The queue is now replayed per
  destination: a destination that fails to take its lines (a pipe whose reader
  died, say) loses them silently, with no exception and no log record, and the
  other destinations still get theirs. The same holds for a queue outstanding
  when the program exits.
- 🐛 Fixed a message written somewhere other than the default channel's
  destination, such as a redirected `sys.stdout`, clearing and redrawing
  progress bars on the terminal.
- 🐛 Fixed the `theme=` argument being ignored by `yuio.io.MessageChannel`, by
  individual message calls such as `yuio.io.info(..., theme=...)`, and by
  `yuio.io.make_repr_context`. Messages and repr contexts were always formatted
  with the theme from `yuio.io.get_theme()`. `yuio.io.setup(theme=...)` was
  never affected.
- 🐛 Fixed `--color` and `--no-color` taking effect when they appear after the
  `--` end-of-options separator. Yuio scans the command line for these flags
  before argument parsing begins, and the scan now stops at the separator, so a
  positional argument that looks like a color flag no longer changes color
  settings.
- 🐛 Fixed `--color=y` and `--color=n` being accepted by argument parsing but
  ignored by the scan that resolves colors, so the setting was silently dropped
  without an error.
- 🐛 Fixed `--color=ansi256`, `--color=ansi_256`, `--color=ansitrue`, and
  `--color=ansi_true` being honored by the scan that resolves colors but
  rejected by argument parsing, so the color level was applied and the program
  exited with an error anyway. Both now accept these spellings.

### Migrating to 3.0

The 3.0 release changes two things. Where a message goes is decided by the
channel you send it through, not by arguments on the call or by global setup;
and `yuio.exec.exec` reports a subprocess result and configures output
forwarding differently. Neither ships a compatibility shim.

The table lists every public name removed or changed in a way your code has to
answer, together with the new names a migration uses. Changes that only alter
what a run looks like are in the entries above. The blocks after the table cover
the changes that need more than a substitution.

| Change  | Was                                                                          | Is                                                                                                                                |
| ------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| removed | `info(..., to_stdout=True)`, and the same on every other message function    | `yuio.io.stdout.info(...)`                                                                                                        |
| removed | `info(..., to_stderr=True)`                                                  | `yuio.io.info(...)`, or `yuio.io.stderr.info(...)`                                                                                |
| removed | `info(..., term=t)`                                                          | `yuio.io.MessageChannel(term=t).info(...)`                                                                                        |
| removed | `info(..., width=)`, `theme=`, `multiline=`, `highlighted=`, `max_depth=`    | set the formatting on the channel, or override `make_repr_context` in a subclass                                                  |
| removed | `info(..., ignore_suspended=True)`, and the same on `raw()` and a channel    | `yuio.io.SuspendOutput().stderr.info(...)`                                                                                        |
| removed | `MessageChannel(to_stdout=True)` / `(to_stderr=True)`                        | `yuio.io.stdout` / `yuio.io.stderr`, which are `MessageChannel` instances declared as `MessageChannelBase`; see below             |
| removed | `yuio.io.make_repr_context(...)`                                             | `channel.make_repr_context()`                                                                                                     |
| removed | a `ctx=` on a message call                                                   | set the formatting on the channel, or override `make_repr_context` in a subclass                                                  |
| removed | `yuio.io.setup(term=t)`                                                      | `yuio.io.MessageChannel(term=t)`                                                                                                  |
| removed | `yuio.term.get_term_from_stream(ostream, istream, allow_env_overrides=True)` | `yuio.term.get_interactive_term_from_streams(ostream, istream, color_support=...)`; one stream keeps `get_term_from_stream`       |
| added   | —                                                                            | `yuio.io.setup(color=..., interactive=...)`, re-applied on every call                                                             |
| added   | —                                                                            | `yuio.io.get_color_setting()`, the `--color` setting, to pass as `color_support=` to a terminal of your own                       |
| added   | —                                                                            | `yuio.term.same_device(a, b)` and `yuio.term.is_foreground(stream)`, the device facts `yuio.io` decides with                      |
| changed | `yuio.io` scanning `sys.argv` for `--color` / `--interactive`                | `yuio.app.App.run` pre-scans `args` and passes both to `yuio.io.setup`; call `setup` yourself without `yuio.app`                  |
| changed | the color environment variables reaching every terminal you build            | they reach a terminal resolved with `color_support=None`: the standard streams, `get_tty()`, and what you pass `None` for         |
| changed | `TERM`/`COLORTERM` coloring any standard stream that is a terminal           | detection colors only the controlling terminal; pass `--color` elsewhere                                                          |
| removed | `yuio.io.SuspendOutput(channel)`                                             | `yuio.io.SuspendOutput()`                                                                                                         |
| removed | `SuspendOutput().info(...)`, and every other message method on a suspender   | `SuspendOutput().stderr.info(...)`, or `.stdout` for the other stream                                                             |
| removed | `yuio.io.MessageChannel()` with no destination                               | name the channel you meant, or pass `yuio.io.stderr.term`; the argument is required                                               |
| removed | `yuio.io.raw(..., heading=True)`, and the same on a channel                  | nothing; a heading is printed like any other message                                                                              |
| removed | `yuio.term.Term.make_dummy()`                                                | `yuio.string.ReprContext.make_dummy()` for formatting, or a `Term` over a stream of your own                                      |
| removed | `yuio.theme.Theme.separate_headings`                                         | nothing; a theme file setting it is ignored without complaint                                                                     |
| removed | `yuio.theme.Theme.fallback_width`, and the `fallback_width` theme-file key   | `yuio.io.MessageChannel(dest, width=120)`; a theme file setting it is ignored without complaint                                   |
| changed | `yuio.string.ReprContext(...)` with no `width` wrapping at 80 columns        | it doesn't wrap; pass `width=`, for example `yuio.term.get_tty_size(stream).columns`                                              |
| removed | `yuio.term.Term.terminal_theme`                                              | the `palette` argument of `yuio.theme.Theme.for_term`, or `yuio.term.query_terminal_palette(term)` for a terminal of your own     |
| removed | `yuio.term.stream_is_unicode(stream)`                                        | `yuio.term.get_term_from_stream(stream).is_unicode`                                                                               |
| removed | `yuio.theme.DefaultTheme(term)`, and every other theme taking a `Term`       | `yuio.theme.DefaultTheme()`; override `for_term(term, palette)` to adapt to a destination; see below                              |
| renamed | `yuio.term.TerminalTheme`                                                    | `yuio.term.TerminalPalette`                                                                                                       |
| added   | —                                                                            | `yuio.theme.Theme.copy()`, and `yuio.theme.Theme.for_term(term, palette)`, which must return one                                  |
| changed | `App.theme = MyTheme` / `yuio.io.setup(theme=MyTheme)` taking a class        | they take an instance: `main.theme = MyTheme()`, `yuio.io.setup(theme=MyTheme())`; see below                                      |
| changed | `yuio.theme.load(term, theme_ctor)`                                          | `yuio.theme.load()`, with no arguments                                                                                            |
| changed | `yuio.io.get_theme()` returning the instance `setup` was given               | the copy `for_term` made for stderr; keep your own reference if you need the base                                                 |
| removed | `yuio.exec.exec(..., logger=..., level=...)`                                 | `yuio.exec.exec(..., stdout=..., stderr=...)`, taking per-stream handlers; see below                                              |
| renamed | `ask(..., default=X)`, the value `enter` accepts                             | `ask(..., default_interactive=X)`; leaving it spelled `default=` silently changes what it does; see below                         |
| renamed | `ask(..., default_non_interactive=X)`, the unattended value                  | `ask(..., default=X)`                                                                                                             |
| added   | —                                                                            | `yuio.io.stdout` and `yuio.io.stderr`, built on first access                                                                      |
| added   | —                                                                            | `channel.term`, replacing `channel.make_repr_context().term`                                                                      |
| added   | —                                                                            | `yuio.io.MessageChannelBase`, the type to annotate with to accept any channel                                                     |
| added   | —                                                                            | `yuio.io.interactive()`, the one answer every question consults                                                                   |
| added   | —                                                                            | `--interactive` / `--no-interactive`, overriding that answer; see below                                                           |
| changed | a channel's destination given as one of several mutually exclusive arguments | one required `yuio.term.Term`; a raw stream raises `TypeError`, use `yuio.io.MessageChannel.from_stream(stream)`                  |
| changed | a question always reaching the terminal                                      | asked only where `yuio.io.interactive()` holds, on the default channel's destination unless `--interactive` moves it; see below   |
| changed | `prog < answers.txt` still prompting on `/dev/tty`                           | the question is skipped, `default` applies, and a line says so                                                                    |
| changed | `prog 2>log` still asking its questions on the terminal                      | the question is skipped too; pass `--interactive` to ask anyway; see below                                                        |
| changed | `prog 2>log` still opening an editor through `edit` / `shell`                | both raise `UserIoError`; pass `--interactive`; see below                                                                         |
| changed | an app of your own declaring `--interactive` / `--no-interactive`            | `TypeError` at parse time; rename the parameter or give the flags different spellings                                             |
| changed | animated progress surviving redirection via `setup(term=)`                   | progress follows the default channel, with no opt-out                                                                             |
| changed | the child of `edit` / `shell` inheriting the parent's error stream           | the child receives the terminal on all three streams                                                                              |
| changed | `str()` on a lazily formatted value acquiring the output layer               | it always renders with no terminal capabilities at width 80; use `channel.make_repr_context().str(v)` to get a destination's      |
| changed | `ask[...]` subscripted with a `Literal`, an `Annotated`, or a union          | pass such a type via `parser=`, or add a `# type: ignore`                                                                         |
| changed | a channel subclass inheriting its destination                                | a class deriving from `yuio.io.MessageChannelBase` directly passes its terminal to the base's constructor                         |
| changed | a channel subclass inheriting a `_print` that wrote through the output layer | `yuio.io.MessageChannel` writes to its destination itself; a class deriving from `yuio.io.MessageChannelBase` implements `_print` |
| changed | a subclass overriding `term` with a property of its own                      | `term` is a plain attribute the base assigns; a read-only property now fails at construction                                      |
| changed | a message through an unwritable terminal going to the default destination    | it raises; a notice Yuio places is dropped; a question isn't asked; see below                                                     |
| changed | `yuio.term.Term.istream`, `istream_is_tty`, `is_tty`, `can_run_widgets`      | `yuio.term.InteractiveTerm`, which carries the input side; `yuio.term.Term` is output-only                                        |
| changed | `yuio.io.stderr.term` driving a widget                                       | `yuio.io.get_term()`, the terminal Yuio prints to                                                                                 |
| changed | `yuio.term.get_tty()` falling back to `stdin`/`stdout`                       | it returns `None` where either side is missing, with nothing behind it                                                            |
| changed | `yuio.term.get_tty_size(fallback)` measuring the controlling terminal        | it takes the stream to measure first; pass the fallback by keyword                                                                |
| changed | `COLUMNS`/`LINES` overriding the size of any stream `get_tty_size` measures  | they override the controlling terminal's size only                                                                                |
| changed | a message taking its width from the process's terminal                       | it measures the destination it is going to, and leaves a file or pipe unwrapped                                                   |
| changed | `yuio.io.SuspendOutput` deriving from `yuio.io.MessageChannel`               | it is not a channel at all; print past a pause through `SuspendOutput().stderr` / `.stdout`                                       |
| changed | `yuio.exec.exec` returning the subprocess's stdout                           | it returns a `yuio.exec.ExecResult`; read `result.stdout`; see below                                                              |
| changed | `yuio.git.Repo.git` returning stdout as `bytes`                              | it returns `yuio.exec.ExecResult[bytes]`; read `result.stdout`; see below                                                         |
| changed | `yuio.parse.Union.options()` returning the values it could enumerate         | `None`, unless every parser in the union can enumerate its own                                                                    |

**A message's destination comes from its channel, not from the call.**

Before:

```python
yuio.io.info("...", to_stdout=True)
yuio.io.info("...", term=some_term)
yuio.io.info("...", width=120, theme=my_theme)
```

After:

```python
yuio.io.stdout.info("...")
yuio.io.MessageChannel(term=some_term).info("...")

log = yuio.io.MessageChannel.from_stream(
    open("run.log", "w"), width=120, theme=my_theme
)
log.info("...")
```

A channel takes its destination as a first argument named `term`, positional or
by name, that takes a `yuio.term.Term`; `MessageChannel.from_stream` builds one
over a raw stream. Every other constructor argument is keyword-only, and a
misspelled one raises `TypeError`.

**`yuio.io.setup` no longer takes a `term=`.**

Setup configures the theme, the color and interactivity settings, and whether
the standard streams are wrapped. It no longer decides where messages go.

Before:

```python
yuio.io.setup(term=my_term, theme=my_theme)
yuio.io.info("...")  # went to my_term
```

After:

```python
yuio.io.setup(theme=my_theme)  # process-wide policy only
channel = yuio.io.MessageChannel(term=my_term)
channel.info("...")  # moves this caller's output, not the whole program's
```

**A theme is an instance, and it adapts itself to each destination.**

`App.theme` and `yuio.io.setup(theme=)` used to take a class or a callable,
because a theme needed the terminal in its constructor. A theme is now built
before Yuio sees it, and Yuio asks it for a per-destination copy through
`Theme.for_term(term, palette)` instead.

Before:

```python
class MyTheme(yuio.theme.DefaultTheme):
    def __init__(self, term: yuio.term.Term):
        super().__init__(term)
        if term.terminal_theme:
            self._set_color_if_not_overridden(
                "accent_color", yuio.color.Color(fore=term.terminal_theme.magenta)
            )

main.theme = MyTheme
```

After:

```python
class MyTheme(yuio.theme.DefaultTheme):
    def for_term(self, term, palette, /):
        theme = super().for_term(term, palette)
        if palette is not None:
            theme._set_color_if_not_overridden(
                "accent_color", yuio.color.Color(fore=palette.magenta)
            )
        return theme

main.theme = MyTheme()
```

`for_term` must return a copy; `super().for_term(...)` gives you one, and
`Theme.copy()` makes one on its own. `palette` is a `yuio.term.TerminalPalette`
— the old `yuio.term.TerminalTheme`, no longer an attribute of `Term` — or
`None` when the destination reported no colors. Yuio asks the terminal behind
the error stream for its palette, and only when the run is interactive (the
error stream and the input stream are one terminal, outside CI, without
`--no-interactive`), so under `prog 2>log` or `prog <file` every `for_term` gets
`None`; `yuio.term.query_terminal_palette(term)` asks a terminal of your own.

`yuio.io.get_theme()` returns the copy adapted for the error stream, not the
instance you passed to `setup`, so a mutation you make through `get_theme()`
after setup no longer reaches the base theme.

**A formatting context comes from a channel.**

Before:

```python
ctx = yuio.io.make_repr_context()
```

After:

```python
ctx = yuio.io.stderr.make_repr_context()  # what the no-argument call gave
ctx = yuio.io.MessageChannel(term=t).make_repr_context()  # any other terminal
```

**An `isinstance` check on `yuio.io.MessageChannel` no longer matches every
channel.** This changes a working program without raising anything.

`MessageChannelBase` is the type every channel satisfies and the type Yuio
declares its own channels as; `MessageChannel` is the concrete class you
construct over a stream or a terminal. `yuio.io.stdout` and `yuio.io.stderr` are
`MessageChannel` instances declared as the base, so a runtime check still
matches them, but a name annotated `MessageChannel` no longer accepts them.

Before:

```python
if isinstance(ch, yuio.io.MessageChannel):
    ch.info("...")
```

After:

```python
if isinstance(ch, yuio.io.MessageChannelBase):
    ch.info("...")
```

Annotate with `yuio.io.MessageChannelBase` wherever you accept a channel. Use
`yuio.io.MessageChannel` only for the concrete class you construct.

**`ask`'s two defaults have swapped names.** A call that still type-checks and
still runs has changed meaning.

In 2.x `default` was the value the prompt offered and, absent a
`default_non_interactive`, the value a non-interactive run applied. In 3.0
`default_interactive` is the prompt's value and `default` is the non-interactive
one.

Before:

```python
# Offered at the prompt, and applied unattended.
yuio.io.ask("Region?", default="us-east")
# Offered at the prompt; something else applied unattended.
yuio.io.ask("Continue?", default=False, default_non_interactive=True)
```

After:

```python
# Offered at the prompt, and applied unattended: name both.
yuio.io.ask("Region?", default_interactive="us-east", default="us-east")
# Offered at the prompt; something else applied unattended.
yuio.io.ask("Continue?", default_interactive=False, default=True)
```

A call left as `default=X` still applies `X` when the run is not interactive,
but the prompt no longer offers it. Grep your calls for `default=` and decide
which each one meant. A question given only `default_interactive` raises
`UserIoError` when it can't be asked.

**A redirect stops questions, in either direction.** This is the change most
likely to alter a working program without an error.

`yuio.io.ask`, `yuio.io.wait_for_user`, `yuio.io.edit`, and `yuio.io.shell`
consult `yuio.io.interactive()`, which is true when no continuous integration
environment was detected, a console is attached (only Windows can be without
one), and `sys.stdin` and `sys.stderr` are the same terminal. `sys.stdout` is
not consulted, so `prog > result.txt` is unaffected.

`prog < answers.txt`, or a wrapper that redirects `stdin`, used to prompt on
`/dev/tty`. `ask` now applies `default`, printing one line naming the question,
the value, and the reason, or raises `UserIoError` when there is none.
`wait_for_user` returns silently. **`prog 2>log` does the same.**

Before:

```python
name = yuio.io.ask("Name?")
```

After — pick the one that matches what the question is for:

```python
# There is a value safe to use with nobody watching: name it.
name = yuio.io.ask("Name?", default="anonymous")

# There isn't: let it raise, and document `--interactive` in your help.
name = yuio.io.ask("Name?")

# Take a different route entirely when nobody is watching.
if yuio.io.interactive():
    name = yuio.io.ask("Name?")
else:
    name = require_flag("--name")
```

Feeding answers from a file is no longer supported. A test harness passes
`--no-interactive` and relies on `default`.

`--interactive` asks anyway and moves the question to the terminal device. When
there is no terminal to move to, the prompt goes into `log` and the answer is
read from `sys.stdin`.

**`yuio.io.edit` and `yuio.io.shell` refuse under `prog 2>log`.** They used to
check the terminal device's own streams; they now use the same check as `ask`
and raise `UserIoError`. Stop redirecting or pass `--interactive`. A detected CI
run refused them before this release too.

**A terminal that can't be written to no longer diverts to the default
destination.** In 2.x, a terminal whose output stream was never opened for
writing, or that you had closed, sent the message to the default channel's
destination instead of failing. Now:

- a message **you** send through such a terminal raises:
  `MessageChannel(t).info(...)` propagates whatever the stream raises;
- a notice **Yuio** places for you is dropped silently: the warning about a
  theme that couldn't be loaded, the `fg` notice for a stopped program, the
  report of a question that wasn't asked;
- a **question** is not asked, by the redirect rule above: `default` applies
  with a report, or `UserIoError` is raised where there is no `default`.

**Animated progress follows the default channel, and nothing moves it.**

Redirecting the default channel's stream turns progress off. `setup(term=)` is
gone, and a `MessageChannel` over a terminal does not attract progress. Under
`prog 2>log` a task reports its status as plain lines.

**The child of `yuio.io.edit` and `yuio.io.shell` gets the terminal on all three
streams.** Its error output used to be inherited, so a child's diagnostics now
reach the terminal rather than the stream you redirected. Under `prog 2>log`
there is no child at all unless you pass `--interactive`.

**The standard streams are captured on the first touch of `yuio.io`, and wrapped
when the task display is first needed.**

Yuio captures `sys.stdout` and `sys.stderr` and binds the built-in channels to
them on the first use of `yuio.io`: at `yuio.io.setup()` if you call it first,
otherwise at the first message, task, or question. Importing `yuio.io` captures
nothing.

Wrapping the ones that reach the terminal it draws tasks on is a separate step.
It happens the first time Yuio needs its task display: at `yuio.io.setup()` or
`yuio.io.wrap_streams()`, or at the first task, question, or message that goes
to that terminal. A program that only prints to redirected streams, builds
channels of its own, or reads `yuio.io.get_theme()` keeps its own streams.
`wrap_stdio` tells `setup` what to do with them; leave it out to keep them as
they are:

```python
yuio.io.setup(wrap_stdio=False) # configure yuio, put the original streams back
yuio.io.setup(wrap_stdio=True)  # wrap them (again)
yuio.io.setup(theme=MyTheme())  # leave them as they are
```

To keep Yuio from wrapping the streams at all, make
`yuio.io.setup(wrap_stdio=False)` the first call into `yuio.io`. Use
`yuio.io.orig_stdout()` and `yuio.io.orig_stderr()` for the originals, or
`yuio.io.restore_streams()` to unwrap them.

Reassigning `sys.stdout` or `sys.stderr` after the capture does not move the
default channel, and a later `yuio.io.setup()` does not re-capture them. A
`yuio.io.MessageChannel` binds to its destination at construction, so one built
over a standard stream before the swap stays put, and one built afterwards
writes through the replacement. The default channel follows `sys.stderr`, so
replacing `sys.stdout` alone leaves it where it was.

Install any replacement or wrapper of your own (colorama, a capture harness)
**before** the first `yuio.io` call, not only before `setup`:

```python
sys.stdout = sys.stderr = my_stream
yuio.io.setup()
```

**`yuio.exec.exec` returns `ExecResult`, not stdout.**

Before:

```python
stdout = yuio.exec.exec("git", "branch", "--show-current")
branch = stdout.strip()
```

After:

```python
result = yuio.exec.exec("git", "branch", "--show-current")
branch = result.stdout.strip()
# `result.stderr` is also available now.
```

`text=False` similarly returns `ExecResult[bytes]`. With `capture_io=False`,
`exec` still returns `None`.

**`logger=` and `level=` removed; use `stdout=`/`stderr=` instead.**

Before:

```python
yuio.exec.exec("make", "build", logger="my.builder", level=logging.INFO)
```

After:

```python
yuio.exec.exec(
    "make", "build",
    stderr=logging.getLogger("my.builder").info,
)
```

The `stdout=`/`stderr=` arguments accept a `yuio.io.MessageChannelBase`, a
`logging.Logger` or `LoggerAdapter`, a logger name (`str`), a callable, or a
list of any of the above. Handlers follow the printf-style `(msg, *args)`
convention (so channel and logger methods like `channel.warning` or
`logger.info` plug in directly and subprocess output is never parsed as a format
string). Wrap a plain `(line) -> None` callable with
`yuio.exec.as_line_handler(...)`:

```python
seen: list[str] = []
yuio.exec.exec("make", "build", stdout=yuio.exec.as_line_handler(seen.append))
```

Wrap with `yuio.exec.with_prefix(...)` to add a per-line prefix (the default
stderr handler is `with_prefix(logging.getLogger("yuio.exec"))`, which
reproduces the historical `"-> "` prefix). Pass `stderr=None` to silence the
default forwarding entirely.

**`yuio.git.Repo.git` returns `ExecResult[bytes]`, not bytes.**

Before:

```python
head = repo.git("rev-parse", "HEAD").decode().strip()
```

After:

```python
head = repo.git("rev-parse", "HEAD").stdout.decode().strip()
```

## [2.5.1] - 2026-03-25

- 🐛 Further fixes to how links are displayed in CI: since GitLab (and probably
  others) have somewhat broken ANSI escape code parser, `yuio.string.Link` will
  not use hyperlink protocol at all when in CI. Instead, it will print URL after
  the link text.

## [2.5.0] - 2026-03-25

- ✨ Added `yuio.util.merge_dicts_opt`.
- 🔧 Now `Link` will print URL next to link text in CI.
- 🐛 Fixed JSON schema generation for dicts with annotated string keys.
- 🐛 Fixed Json schema generation for `LenBound` parser.

## [2.4.0] - 2026-03-22

- ✨ Supported parsing collections of configs.

## [2.3.0] - 2026-03-17

- ✨ Added operators to merge configs: `config1 | config2`.
- 🐛 Fixed issue with using `print` while in task.
- 🐛 Fixed detecting system stackframes on linux.

## [2.2.0] - 2026-03-11

- ✨ Added `yuio.ty.Pair`.

## [2.1.1] - 2026-02-17

- 🐛 Fixed help generation for positional-only app arguments.

## [2.1.0] - 2026-02-14

- ✨ Added `yuio.parse.Literal` and support for `typing.Literal`.

- ✨ `yuio.parse.Union` can use choice widget if all of its nested parsers can
  return options.

- ✨ Added `yuio.io.shell` to spawn an interactive shell with custom prompt
  prefix.

- ✨ Supported positional-only arguments in apps; these arguments create
  positional CLI options.

- ✨ Supported lazy loading of subcommands via `yuio.app.App.lazy_subcommand`.

- ✨ Added `yuio.string.Plural`, `yuio.string.Ordinal`.

- ✨ Added `limit` argument for `yuio.string.Join*`.

- ✨ Added `yuio.git.Status.get_ongoing_operation`.

- ⚠️ `yuio.config.positional` and passing `yuio.POSITIONAL` to
  `yuio.config.field` is pending deprecation, and will be deprecated unless
  someone reports a legitimate use-case for it.

- 🐛 Fixed file types in `yuio.ty`.

## [2.0.1] - 2026-01-31

- 🐛 Fixed rendering of Json Schema for dicts with string enum keys.

## [2.0.0] - 2026-01-31

- ✨ Stable release 🎉

## [2.0.0-rc5] - 2026-01-30

- ✨ Supported rendering hyperlinks in widgets.

## [2.0.0-rc4] - 2026-01-29

- ✨ Refactored `yuio.io.Task` to move its rendering logic to a widget, thus
  allowing tasks with custom widgets.

- ✨ Added `MessageChannel` abstraction.

- ✨ Added copy and deepcopy handlers for configs.

- ✨ Added documentation trimming when exporting JsonSchema for enums.

## [2.0.0-rc3] - 2026-01-26

- 💥 Add RST parser and make syntax for docstrings configurable; split `yuio.md`
  into `yuio.doc`, `yuio.md`, and `yuio.rst`.

- 💥 Updated Sphinx extension to add its own domain instead of relying on
  autodoc, added new cross-references and a directive to document commands.

- 💥 Renamed `yuio.GROUP` to `yuio.COLLAPSE`.

- 💥 Option groups no longer inspect config docstrings to infer help messages;
  now, config docstrings are not displayed outside of Sphinx.

- ✨ Added flag to collapse option groups when displaying CLI help message.

- ✨ CLI help now shows default flag values.

- ✨ Added magic attributes (`Enum.__yuio_by_name__`,
  `Enum.__yuio_to_dash_case__`, `Config.__yuio_short_help__`) that would help
  with parser specification and help generation.

- ✨ Added detection of on-going bisect to `Repo.status`.

- 🔧 `preserve_spaces=False` no longer collapses all consecutive spaces when
  wrapping a paragraph. Spaces are collapsed only when line break occurs.

- 🔧 Refactor code highlighters and move them into a separate module.

## [2.0.0-rc2] - 2026-01-04

- 🔧 Don't override all colors with their RGB values. This ensures that we
  respect user settings for using bright colors for bold text.

- 🔧 Export RGB colors in theme under `term/` path.

- 🐛 Don't display hidden subcommands in CLI help messages.

## [2.0.0-rc1] - 2026-01-03

Large refactoring around lower-level APIs, making them more flexible.

- 💥 Moved utility functions from top level to `yuio.util`.

- 💥 Renamed `App.command` to `App.wrapped` to avoid confusion between
  `App.command` and `App.subcommand`.

- 💥 Renamed `--force-color` to `--color`, allowed specifying exact level of
  color support via e.g. `--color=ansi-256`.

- 💥 Ditched `argparse` in favour of custom CLI parsing library `yuio.cli`.
  Behavior of CLI parser could've changed.

- 💥 Renamed and simplified parser methods.

- 💥 Removed `yuio.exec.sh`, it's really not going to be portable.

- 💥 Removed `skip_checks` parameter from constructor of `Repo`.

- 💥 Split `yuio.term` into `yuio.term`, `yuio.color`, and `yuio.string`; renamed
  a bunch of things.

- 💥 Split `Theme.msg_decorations` into `Theme.msg_decorations_unicode` and
  `Theme.msg_decorations_ascii`. One of them will be used depending on output
  stream encoding.

- ✨ Supported colorized multiline `str` and `repr`, supported Rich repr
  protocol.

- ✨ Added `yuio.PrettyException`.

- ✨ Added `yuio.io.hl`, `yuio.io.hr`.

- ✨ Added underline, italic, inverse and blink text styles.

- ✨ Supported colorized string interpolation in `%` formatting.

- ✨ Supported passing template strings to `yuio.io.info` and others.

- ✨ Added formatting utilities like `yuio.string.Format` and others.

- ✨ Added colorized log formatter (`yuio.io.Formatter`) that allows tweaking
  logs appearance.

- ✨ Improved recognition of color support, added additional setting for ASCII
  message decorations for terminals that don't use unicode.

- ✨ Added support for reading secret data without echoing it back to user.

- ✨ Added support for formatting hyperlinks (for terminals that support them).

- ✨ Added more control over CLI configuration, including a mechanism for
  overriding behavior of CLI options via subclassing `yuio.cli.Option`.

- ✨ Added `--bug-report` flag.

- ✨ Added `is_dev_mode` setting, exposed function to configure Yuio's internal
  logging.

- ✨ Added tracking of source location when parsing. Parsing errors now know
  where exactly an error has occurred.

- ✨ Added a check to detect config fields without type annotations.

- ✨ Added `yuio.config.Config.to_json_value`.

- ✨ Added `capture_io` and `logger` options to `yuio.io.exec`.

- ✨ Added `GitExecError`, `GitUnavailableError`, `GitUnavailableError`.

- ✨ Json schema for Enums now includes documentation for each member if it can
  be parsed.

- ✨ Markdown formatter and code highlighters will remove common indentation from
  source markdown by default. This can be disabled by setting flag
  `dedent=False`.

- ✨ Added check for Windows Terminal in WSL.

  Windows Terminal supports true colors, but doesn't set `COLORTERM` by default.
  We use `wslinfo` to detect this situation.

- ✨ Added `kwargs` to `Color.fore_from_*` and `Color.back_from_*`, allowing
  users to set text styles with these functions.

- ✨ Supported trimming long lines while wrapping text and replacing their tails
  with ellipsis.

- ✨ Added `Term.is_unicode` flag.

- ✨ Added warnings for recursive color definitions in a theme.

- ✨ Added `Theme.check` that checks theme for consistency.

- 🔧 Changed `yuio.io.edit`'s `comment_marker` parameter now defaults to `None`
  to avoid confusion.

- 🔧 Field markers are now replaced with defaults upon config class creation, not
  lazily like it was before.

- 🔧 Improved error messages when loading configs from files and envs.

- 🔧 Allowed initializing `yuio.git.RefCompleter` without explicitly providing a
  `Repo` class.

- 🔧 Re-implemented `yuio.git.Repo.git` using `yuio.exec.exec`; renamed its
  `capture_output` parameter ro `capture_io`.

- 🔧 Switched from draft-2020 to draft-07 because VSCode still struggles with
  some of 2020's features.

- 🔧 Changed detection of terminal capabilities in CI to respect terminal's
  `isatty` output. This will disable colored output in GitHub Actions because
  [GitHub uses pipes instead of TTY emulation]. However, this will prevent
  potential issues when Yuio programs running in CI are piped to somewhere else.

  To enable colors in GitHub, use `--force-colors` flag or set environment
  variable `FORCE_COLOR`.

- 🔧 Improved `ColorizedString` to support no-wrap sequences and to avoid adding
  unnecessary color changes.

- 🔧 Documented available message decorations and color paths.

- ⚡ Moved message formatting outside of IO lock, now `yuio.io.raw` and
  `yuio.io.Format` handle all formatting and wrapping.

- ⚡ Implemented communication with subprocesses using `select` call on Unix
  operating systems.

- 🐛 Fixed quoting when invoking editor command from `$VISUAL` or `$EDITOR`.

- 🐛 Fixed highlighting of escape sequences in strings.

- 🐛 Fixed a bug when pressing enter during Yuio initialization would cause
  remnants of OSC response to appear on screen.

- 🐛 Improved parsing of ANSI escape codes that come from terminals.

- 🐛 Improved loading themes from files, bringing this functionality closer to
  being stable.

- 🐛 Fixed small bugs in fish and bash autocompletion scripts. Zsh is still a
  mess, though.

## [2.0.0-rc0] - 2025-10-28

Release candidate for version 2.

[2.0.0]: https://github.com/taminomara/yuio/compare/v2.0.0-rc5...v2.0.0
[2.0.0-rc0]: https://github.com/taminomara/yuio/releases/tag/v2.0.0-rc0
[2.0.0-rc1]: https://github.com/taminomara/yuio/compare/v2.0.0-rc0...v2.0.0-rc1
[2.0.0-rc2]: https://github.com/taminomara/yuio/compare/v2.0.0-rc1...v2.0.0-rc2
[2.0.0-rc3]: https://github.com/taminomara/yuio/compare/v2.0.0-rc2...v2.0.0-rc3
[2.0.0-rc4]: https://github.com/taminomara/yuio/compare/v2.0.0-rc3...v2.0.0-rc4
[2.0.0-rc5]: https://github.com/taminomara/yuio/compare/v2.0.0-rc4...v2.0.0-rc5
[2.0.1]: https://github.com/taminomara/yuio/compare/v2.0.0...v2.0.1
[2.1.0]: https://github.com/taminomara/yuio/compare/v2.0.1...v2.1.0
[2.1.1]: https://github.com/taminomara/yuio/compare/v2.1.0...v2.1.1
[2.2.0]: https://github.com/taminomara/yuio/compare/v2.1.1...v2.2.0
[2.3.0]: https://github.com/taminomara/yuio/compare/v2.2.0...v2.3.0
[2.4.0]: https://github.com/taminomara/yuio/compare/v2.3.0...v2.4.0
[2.5.0]: https://github.com/taminomara/yuio/compare/v2.4.0...v2.5.0
[2.5.1]: https://github.com/taminomara/yuio/compare/v2.5.0...v2.5.1
[github uses pipes instead of tty emulation]: https://github.com/actions/runner/issues/241
[unreleased]: https://github.com/taminomara/yuio/compare/v2.5.1...HEAD
