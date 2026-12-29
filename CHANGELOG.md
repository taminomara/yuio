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

- 💥 Themes are instances. `yuio.io.setup(theme=)` and `App.theme` take a
  `yuio.theme.Theme` instance: `main.theme = MyTheme()`. `DefaultTheme()` and
  `yuio.theme.load()` take no arguments. To adapt colors to the terminal,
  override `Theme.for_term(term, palette)` instead of `__init__`.
  `yuio.term.TerminalTheme` is renamed to `yuio.term.TerminalPalette`, and
  `yuio.term.query_terminal_palette(term)` asks a terminal for it. `get_theme()`
  returns the theme adapted for stderr. See below.

- 💥 Auto-detected colors apply only to the controlling terminal. A standard
  stream that is a different terminal, or a program with no controlling
  terminal, prints plain unless you pass `--color` or set `FORCE_COLOR`. A
  terminal you build with `yuio.term.get_term_from_stream` or
  `yuio.io.MessageChannel.from_stream` has no colors unless you pass
  `color_support=`. `yuio.io.get_color_setting()` returns the program's setting
  to pass there. `allow_env_overrides` is gone. Only `yuio.app` reads `--color`
  from the command line: `yuio.io.setup` gained `color=` and `interactive=`, and
  `App.run` applies both before anything is printed.
  `yuio.term.get_interactive_term_from_streams(ostream, istream)` builds a
  terminal over a pair of streams; `get_term_from_stream` takes one stream.

- 💥 The command-line scan that resolves colors before argument parsing accepts
  only the spellings the help message shows: `--color`, `--color=<value>` and
  `--no-color`. The undocumented `--force-color`, `--force-no-color` and
  `--colors=<value>` are no longer recognized and pass through to the parser,
  which rejects them as unknown flags.

- 💥 `yuio.exec.exec` now returns a `yuio.exec.ExecResult` with both `stdout` and
  `stderr` attributes (rather than only stdout). The `logger=` / `level=` kwargs
  are replaced by per-stream `stdout=` / `stderr=` handler arguments. They
  accept a callable, `yuio.io.MessageChannelBase`, `logging.Logger`, logger
  name, or list thereof. Handlers follow the printf-style `(msg, *args)` calling
  convention, and each line is passed as a format argument, so subprocess output
  is never parsed as color tags or `%`-style format specifiers. Use
  `yuio.exec.as_line_handler` to wrap a plain `(line) -> None` callable into a
  handler. Added `yuio.exec.with_prefix` adapter to recover the previous `"-> "`
  line prefix on stderr forwarding (used by default).

- 💥 `yuio.git.Repo.git` now returns the `yuio.exec.ExecResult` from the
  underlying `exec()` call instead of only its `stdout` bytes. Callers must
  unwrap `.stdout` themselves.

- 💥 `yuio.io.SuspendOutput` is a plain context manager, not a channel, and takes
  no arguments. It pauses only output to the terminal that tasks are drawn on:
  `yuio.io.stderr`, `yuio.io.stdout`, and anything printed to the wrapped
  `sys.stdout` or `sys.stderr`. A `yuio.io.MessageChannel` over a file keeps
  writing. To print past a pause, use `SuspendOutput().stderr` and `.stdout`.
  `ignore_suspended=` and `ctx=` are gone from the message methods; a channel
  subclass overrides `make_repr_context` instead of `_make_ctx`, and `_print`
  takes `(msg, ctx)`.

- 💥 `yuio.io.MessageChannel(term)` takes a `yuio.term.Term`. To write to a
  stream, use `MessageChannel.from_stream(open("run.log", "w"), width=120)`.
  `to_stdout=` and `to_stderr=` are gone; use `yuio.io.stdout` and
  `yuio.io.stderr`. The other arguments are keyword-only. See below.

- 💥 `yuio.io.MessageChannel` writes to its destination directly, under its own
  lock, so two channels over one file can interleave. A channel over an
  unwrapped stream, such as `yuio.io.orig_stderr()`, writes on top of a running
  task's display and is not paused by `yuio.io.SuspendOutput`.

- 💥 `yuio.io.wrap_streams` wraps only the standard streams that go to the
  terminal that tasks are drawn on. `yuio.io.streams_wrapped()` reports whether
  that happened, not whether a given stream is wrapped.

- 💥 Message functions and channel message methods no longer take destination
  arguments (`term=`, `to_stdout=`, `to_stderr=`) or formatting overrides
  (`theme=`, `multiline=`, `highlighted=`, `max_depth=`, `width=`), nor a
  `ctx=`. Set them on the channel instead:
  `MessageChannel.from_stream(open("run.log", "w"), width=120).info(...)`.

- 💥 `yuio.io.make_repr_context` is gone; use
  `yuio.io.stderr.make_repr_context()`, or `make_repr_context()` on any other
  channel.

- 💥 `yuio.io.ask` and `yuio.io.wait_for_user` ask only when the run is
  interactive: no continuous integration environment detected, a console
  attached, and `sys.stdin` and `sys.stderr` the same terminal. Otherwise `ask`
  returns `default` or raises `UserIoError`, `wait_for_user` returns, and stdin
  is not read. **A redirect of `stdin` or `stderr` stops questions:**
  `prog < answers.txt` and `prog 2>log` take `default`; pass `--interactive` to
  ask anyway. `prog > out.txt` keeps prompting. Neither function accepts a
  destination. See below.

- 💥 A terminal that can't be written to no longer diverts messages to the
  default channel: a message you send through it raises, and a notice Yuio
  places is dropped. See below.

- 💥 `yuio.io.edit` and `yuio.io.shell` use the same interactivity check as
  `yuio.io.ask`: under `prog 2>log` they raise `UserIoError` unless you pass
  `--interactive`. The child process gets the terminal on all three of its
  standard streams; its error stream used to be inherited.

- 💥 `yuio.io.ask`'s `default_non_interactive` is renamed to `default`, and the
  value the prompt offers is now `default_interactive`. `default` alone still
  does both jobs: the prompt offers it, and a non-interactive run applies it.
  Pass both when they should differ. `yuio.io.wait_for_user` is unaffected.

- 💥 The standard streams are wrapped when Yuio first needs its task display, not
  on the first touch of `yuio.io`. `yuio.io.setup(wrap_stdio=)` is three-way:
  `True` wraps, `False` restores the originals, and leaving it out changes
  nothing. To keep Yuio from wrapping the streams at all, make
  `setup(wrap_stdio=False)` the first call into `yuio.io`. `sys.stdout` and
  `sys.stderr` are captured on the first use of `yuio.io`, so anything that
  replaces them (colorama, a capture harness) must run before that.

- 💥 `yuio.term.Term` describes only the output side of a terminal. The input
  side lives on the new `yuio.term.InteractiveTerm` (`istream`,
  `istream_is_tty`, `is_same_device`, `is_tty`, `can_run_widgets`), which
  widgets, prompts, editors and child processes take. `Term.make_dummy` is gone.
  `ostream_is_tty` and `istream_is_tty` are plain device facts, `True` on a real
  terminal even in CI. Two streams on different terminals can't run widgets.
  Widget drivers get their terminal from `yuio.io.get_term()`.

- 💥 `yuio.term.get_tty()` returns `None` when `/dev/tty` (or the Windows
  console) can't be opened, or when its two sides are different devices. It used
  to fall back to a terminal over `stdin`/`stdout`. Check the result.

- 💥 `yuio.term.get_tty_size` takes the stream to measure as a new leading
  positional argument, defaulting to the controlling terminal. A fallback passed
  positionally, as `get_tty_size((100, 40))`, is now taken as the stream;
  rewrite it as `get_tty_size(fallback=(100, 40))`. `COLUMNS` and `LINES`
  override the measured size of the controlling terminal only.

- 💥 Output redirected to a file or pipe is no longer wrapped, and a terminal
  whose size can't be measured wraps at 80 columns.
  `yuio.theme.Theme.fallback_width` and the `fallback_width` theme-file key are
  gone; pass `width=` to a `yuio.io.MessageChannel` instead. An explicit
  `width=None` on `MessageChannel`, `Wrap`, `Md`, `Rst`, `Hr`,
  `ReprContext.with_settings`, `str`, `repr`, `convert` and
  `RenderContext.make_repr_context` means no wrapping. A
  `yuio.string.ReprContext` built by hand doesn't wrap unless given a `width`.
  `--help` piped to a file still wraps at 80.

- 💥 `yuio.theme.Theme.separate_headings` is gone, along with its `ThemeData`
  field, and `yuio.io.raw` / `yuio.io.MessageChannelBase.raw` no longer take
  `heading=`. A heading is printed with no blank line before or after it;
  `yuio.io.heading()` is otherwise unchanged. A theme file that sets
  `separate_headings` is ignored.

- 💥 `yuio.io.setup` no longer takes `term=`. Build a channel for the destination
  instead: `yuio.io.MessageChannel.from_stream(open("run.log", "w")).info(...)`.

- 💥 Progress bars are drawn only on the terminal the default channel writes to,
  and nothing moves them. Under `prog 2>log` a task reports its status as plain
  lines into `log`; `setup(term=)` used to keep progress animated.

- 💥 `_repr_ctx_kwargs` lives on `yuio.io.MessageChannel` rather than on
  `yuio.io.MessageChannelBase`, and no longer holds `ignore_suspended`, `term`
  or `theme`. The `_update_kwargs` hook is gone. A channel deriving from the
  base directly, such as `yuio.io.LogTask.channel`, has no `_repr_ctx_kwargs`.

- 💥 `yuio.io.MessageChannelBase.term` is a plain attribute set by the base
  constructor. A subclass with a read-only `term` property of its own fails at
  construction; pass the terminal to the base or assign to `self.term`.

- 💥 `yuio.parse.Union.options` returns `None` when any of its parsers can't
  enumerate its values, instead of returning the ones that can. A
  `yuio.parse.Set` over such a union, like `set[Literal["a", "b"] | str]`, now
  gets a text input instead of a multi-selection widget.

- 💥 `yuio.parse.Parser.describe()` returns a `yuio.desc` node, such as
  `yuio.desc.Metavar` or `yuio.desc.Choice`, and never `None`. A string returned
  by an override still works. `describe_or_def` and `describe_many` are gone:
  call `describe()`, and CLI help derives per-element metavars from the node.
  The private `_describe_choices` and `yuio.cli._format_metavar` are gone too. A
  parser that lists its choices by overriding `options()` alone no longer lists
  them at a plain prompt; override `describe()` as well. Help and prompts look
  different: a long `OneOf` set is cut to 50 columns by whole values wherever
  CLI help or an argument error names it, every empty fixed set shows as `{}`, a
  collection writes its item once as `<item>[<delim>...]`, and every secret
  shows as `<secret>`. A `yuio.parse.WithMeta` label replaces the listing at a
  plain prompt. The widget help bar cuts a hint to the room it has left by whole
  values. At a plain prompt a hint that doesn't fit on the question line goes
  under it: a set of values one per line, with the delimiter of a list noted on
  its own line above them, anything else in parentheses on its own line; the
  question then ends without a colon. Values never break across lines in help,
  and the `--help=all` alias line colors its value by node kind. A `WithMeta`
  label shaped like `{x|y}` inside a `Union` is no longer brace-stripped, so it
  renders as `{{x|y}|<str>}`. `Union` completer group labels for type-derived
  members now read like `<path>` where they were empty.
  `yuio.cli.Option.metavar` holds `yuio.desc` nodes, never strings: one node, or
  a tuple of nodes naming each argument of an option with integer `nargs`. The
  many-valued options build that tuple from the parser's description when they
  are constructed; `nth_metavar` indexes it and returns a node.
  `yuio.cli.Argument.metavar` is a node too. A string metavar that isn't spelled
  `<name>`, such as `HOST:PORT`, becomes a `yuio.desc.Text` and renders as plain
  typed input, with no placeholder styling and no line break inside.

- 💥 `yuio.parse.Parser.assert_type` is removed. Check a value with
  `yuio.parse.Parser.check_type` and raise `self._type_error(value)` when it
  doesn't match; the two-line form narrows the type for type checkers and still
  runs under `python -O`.

- 💥 `yuio.parse.Parser.widget` receives the input description as a `yuio.desc`
  node instead of a string. The widget's help bar cuts it to the room left
  beside its other entries and shows it in the bar's own color; the `F1` menu
  shows it whole, listing a choice one value per line. `yuio.widget.WidgetHelp`
  messages accept nodes. A list or an optional whose item collapsed to an
  ellipsis counts as an ellipsis and is dropped.

- 💥 `yuio.desc.Desc.truncate` takes the repr context first, so it measures what
  the context renders. A placeholder or literal that doesn't fit becomes an
  `Ellipsis` instead of being cut mid-word, and `Ellipsis` renders
  `yuio.theme.OVERFLOW`. `Desc.width(ctx)` gives a node's rendered width.

- 💥 Log records printed by `yuio.io.Handler` go through `yuio.io.stderr`, so a
  `SuspendOutput` pause holds them only when stderr is the terminal.

- 💥 The terminal section of a `--bug-report` dump lists the color level of each
  standard stream, the `color` and `interactive` settings,
  `has terminal palette`, and the controlling terminal. The `color support`,
  `explicit colors`, `colors` and `has terminal theme` lines are gone.

- 💥 `yuio.parse.Dir`, `yuio.parse.File`, and their `yuio.ty` aliases accept a
  path that doesn't exist yet; an existing path still has to be a directory or a
  regular file. Use the new `ExistingDir` and `ExistingFile` to require an
  existing one, as `GitRepo` now does.

- 💥 Yuio requires `typing-extensions` 4.16 or newer.

- 💥 `yuio.parse.from_type_hint` tries converters most recent first. A converter
  registered with `register_type_hint_conversion` takes precedence over every
  one registered before it, Yuio's own included, so a library can parse its own
  `Enum` or `Config` subclass its way, and an application can override how any
  type is parsed by registering last.

- 💥 `yuio.hl.ReSyntaxHighlighter` highlights a capturing group with one of its
  own states, `yuio.hl.Nested("name")`, instead of another highlighter. The
  state searches the whole code within the group's bounds: lookbehind sees text
  before the group, and `^` matches only at line starts. The outer state's
  `base_color` doesn't apply inside it.

- 💥 Themes style output through scopes, rules and slots instead of color paths.
  Everything Yuio draws opens scopes, such as `msg[tag=warning]` or
  `task[status=running]`, and `Theme.rules` match them with selectors and set
  colors and slots. `Theme.colors` holds color names only, and a mistake there
  raises `yuio.theme.ThemeError` when the class is created. Decorations are slot
  values in `rules`, such as `yuio.theme.MARKER("> ")`. Inline color tags and
  `default_color=`, `base_color=` and `color=` name scopes. A tag whose body is
  not names, such as a color path, prints as written, and its `</c>` is still
  read as a closing tag. An argument that spells a color path or a color code
  raises `ValueError` when rendered, and a message or `ctx.str` prints the
  error's text instead; pass a `yuio.color.Color` for a color. `Theme.check()`
  raises `ThemeError`. A theme file can't set decorations. The name of a color
  is also the name of a scope, so a color of your own called `key`, `title`,
  `value`, `link` or `item`, say, now shows in Yuio's output wherever that scope
  opens; rename it to keep it to yourself. The documentation of `yuio.theme`
  lists every scope and slot. See below.

- 💥 `yuio.hl.SyntaxHighlighter.highlight(code, ctx, /, *, syntax)` takes a
  `yuio.string.ReprContext` in place of `theme=`. `default_color=` is gone: open
  `ctx.scope(color)` around the call to lay a color under the code. `highlight`
  opens the scope `hl[syntax=…]` and calls `_highlight_code`, which a
  highlighter of your own implements; a direct subclass of `SyntaxHighlighter`
  that overrides only `highlight` can't be instantiated.
  `yuio.hl.ReSyntaxHighlighter` reads the token `str/esc` as the scopes
  `str esc` inside `hl`, and raises `ValueError` when it is defined with a token
  step that is not a name.

- 💥 Highlighted code and tracebacks take their colors from theme rules. Code
  draws inside `hl[syntax=…]`, and each token is a scope inside it: a rule `kwd`
  colors keywords, `hl[syntax=py] kwd` those of one syntax, and `str esc` the
  token `str/esc`. A traceback draws inside `traceback`, with `heading`,
  `message`, and `frame[origin=usr]` or `frame[origin=lib]` around each frame;
  the frame's words `File`, `line` and `in` take its color, and its `path`,
  `lineno`, `func`, `error` and source line `hl` sit inside it, so a rule on the
  frame reaches them too, except for what their own rules set. A rule names a
  syntax by its canonical name, the first one it is registered under:
  `hl[syntax=py]`, not `hl[syntax=python]`; highlighted reprs that `ReprContext`
  prints, such as a `%#r` argument, draw under `hl[syntax=repr]`, and multiline
  ones, such as a `%+r` argument, from their first line break. A token rule
  applies to a scope of the same name anywhere, so an inline tag such as
  `<c error>` or `<c comment>` draws in that token's color. A theme file can't
  hold rules: a color it names like a token, such as `kwd` or `str`, lies under
  `DefaultTheme`'s rule for that token and shows only where the rule sets
  nothing (a red `kwd` turns keywords red, since the rule sets only bold, but a
  red `str` leaves strings yellow), so restyle code and tracebacks from a file
  through the colors the rules name, such as `accent_color` and `error_color`.

- 💥 Documents draw through theme scopes. `yuio.doc.Formatter` opens `doc` and
  one scope per block: `heading[level=…]`, `paragraph`, `list` and `item`,
  `quote`, `admonition[kind=…]` with `title` and `body`, `codeblock`, `break`
  and `footnote`. A block's glyph is the `yuio.theme.MARKER` slot of its scope,
  drawn in the color of `marker` inside it; a numbered item's number and a
  footnote's label take its place in that color, and a thematic break is
  `yuio.theme.BREAK`.

  Inline roles open `role[name=…]`, with the parts `accelerator`, `variable` and
  `sep`, and links open `link`. A role Yuio doesn't know draws as `code` inside
  `role[name=…]`, so a rule for `role code` restyles every such role.
  `yuio.theme.SEPARATOR` on `role[name=menuselection]` is the menu separator.
  `yuio.doc.HighlightedRegion` takes scope names in `color=`, which is now
  optional, and a new `role=`, and `yuio.doc.DecorationRegion` takes a slot.

- 💥 Command-line help and errors draw through theme scopes. The help screen
  opens `cli-help`, with the document formatter's `doc` inside it, then `usage`,
  `heading` (with no `level`) and `row`, and `tail` for an option's aliases and
  default value. Usage tokens read `flag`, `punct`, `metavar`, `prog` and `str`
  under `hl[syntax=sh-usage]`. A command-line error opens `cli-error`, with
  `echo`, `msg[tag=…]` and `help` for its "Help:" note. A parsing error's echo
  opens `echo`, and a config path in an error `hl[syntax=repr]`. An `Option`
  subclass that colors its usage reads `flag`, `punct` and the other leaves with
  `ctx.get_color` under `ctx.scope("hl", syntax="sh-usage")`.

- 💥 Messages draw through theme rules. A message opens the scope `msg[tag=…]`,
  and `yuio.io.heading` opens `heading[level=…]`; the scope's color is the text,
  and its `yuio.theme.MARKER`, drawn in the color of the `marker` leaf, is the
  glyph before the first line. A tag is an attribute value: one outside
  `[A-Za-z0-9_:-]+`, such as `error/fatal`, still opens its scope but no rule
  can test it, so it no longer takes the `error` look, and no tag passed to
  `raw` draws a heading; call `yuio.io.heading`. `yuio.io.ask` and
  `yuio.io.wait_for_user` open `question` in both forms; a question's `details`
  and `answer`, and in the plain form its `hint` and `default`, are leaves
  inside it. A `yuio.io.LogTask`'s pane is the scope `task pane`, whose `MARKER`
  starts each line of a message's text, and the row that counts hidden tasks is
  `task more`. `yuio.io.Formatter` opens `log[level=…]`, the level name in lower
  case, and `field[name=…]` per field, and a level name with a space no longer
  splits into two color lookups.

- 💥 Most public classes are marked `@final`, so type checkers report subclasses
  of them. Exceptions and classes meant for subclassing, such as
  `yuio.config.Config`, `yuio.widget.Widget` and `yuio.parse.ValueParser`, are
  not. Nothing changes at runtime.

- 💥 The wheel ships type stubs with only what you may use. Type checkers now
  report subclassing a class that isn't meant for it, creating an object only
  Yuio should create, such as `yuio.widget.RenderContext`, and using an internal
  attribute. Nothing changes at runtime.

- 💥 The modules inside `yuio.ext.sphinx` are private and have new names, so
  importing `yuio.ext.sphinx.domain` and the like fails. Load the extension by
  its name, `yuio.ext.sphinx`.

- ✨ Every surface asks a `yuio.desc` node instead of checking its type, so a
  node of your own takes part everywhere: `Desc.element()` names what one
  argument of a many-valued option takes, `Desc.listing(ctx)` renders the values
  a plain prompt lists under its question as a `yuio.desc.Listing`,
  `Desc.grouped(ctx)` renders a node inside notation that already groups it, and
  `Desc.is_ellipsis()` and `Desc.ends_with_ellipsis()` keep truncation from
  stacking two ellipses.

- ✨ `yuio.io.ask` takes `details=`, a longer explanation printed under the
  question in both the plain prompt and the widget. With details, the hint goes
  on its own line above the input line and the default sits on it.

- ✨ `yuio.io.ask[T](...)` is inferred by pyright, ty, and pyrefly, and the
  subscript takes any type expression, such as a `typing.Literal`, a
  `typing.Annotated`, or a union. Previously ty needed a `# ty:ignore` on every
  `ask[...]` call. pyrefly doesn't infer a string subscript such as
  `ask["Item"]`.

- ✨ A string subscript on `yuio.io.ask[...]` is resolved like an annotation, in
  the namespace where `ask[...]` is written.

- ✨ An enum or `OneOf` error lists at most 10 values and then says how many more
  there are.

- ✨ Added `--interactive` and `--no-interactive`, declared on a `yuio.app` root
  app beside `--color` and applied by `App.run` before argument parsing.
  `--no-interactive` asks nothing: every question takes its `default` or raises.
  `--interactive` asks even when the run isn't interactive, and moves the
  question to the controlling terminal when there is one. Outside `yuio.app`,
  pass `yuio.io.setup(interactive=...)`. Both flags are reserved: an app that
  declares an `interactive` parameter, or either flag, raises `TypeError`.

- ✨ Added `yuio.io.interactive()`, which reports whether the run is interactive.
  It is resolved once per `yuio.io.setup()`.

- ✨ A question `yuio.io.ask` doesn't ask prints one line naming the question,
  the value applied, and the reason, such as
  `the input stream is not a terminal`. For a secret value the line omits the
  value. A question with no `default` raises `UserIoError` naming the same
  reason.

- ✨ Added `yuio.io.stdout` and `yuio.io.stderr`, channels over the standard
  streams, replacing `to_stdout=` and `to_stderr=`. `yuio.io.stderr` is the
  default channel, so `yuio.io.stderr.enabled = False` silences `yuio.io.info`
  and the rest.

- ✨ Added `yuio.io.MessageChannelBase.term`, the terminal a channel writes to,
  replacing `channel.make_repr_context().term`.

- ✨ Added `yuio.io.MessageChannelBase`, the common interface of message
  channels. Annotate with it to accept any channel. A subclass implements
  `_print`; `make_repr_context`, `_get_indent` and `_default_width` are the
  other hooks. `raw` is not one: headings and answered questions print without
  calling it.

- ✨ Added `total` parameter to `yuio.io.Task.iter`, allowing its usage with
  unsized iterators. Helpful when used with `as_completed`-like functions.

- ✨ Added utilities for displaying progress while sleeping or polling with
  timeout.

- ✨ Added post-validate method for config for cross-field validation.

- ✨ Added config base that resolves file-based include statements.

- ✨ Added `yuio.io.LogTask`: a `Task` variant with a rolling log-line pane, fed
  via an attached `MessageChannelBase` (`task.channel.info(...)`,
  `task.channel.warning(...)`, etc.).

- ✨ Added `yuio.string.ColorizedString.splitlines()`.

- ✨ `yuio.desc` gained `Concat`, `Optional`, and `Ellipsis` nodes, and the date
  and time parsers describe themselves with them, so `YYYY-MM-DD[ HH:MM:SS]`
  renders its placeholders, delimiters, and brackets in their own colors.
  `yuio.desc.Metavar` renders its name as given, so spell the angle brackets:
  `Metavar("<int>")`; `yuio.desc.Text` is plain input the user types as written.
  `yuio.parse.WithMeta` accepts a node as its `desc`, and `yuio.ty.PosTimeDelta`
  and `NonNegTimeDelta` describe themselves with the time parser's tree.

- ✨ New theme rule `hl[syntax=sh-usage] value`, plain by default, for the values
  and delimiters a user types verbatim in CLI usage, such as `fast` in
  `{fast|slow}` or the `:` in `<int>:<str>`. Placeholders like `<int>` are
  `metavar`, and the notation around them is `punct`.

- ✨ `yuio.hl.ReSyntaxHighlighter` takes a dict of named states: lists of rules,
  or `yuio.hl.State` with a `base_color` of its own. A `yuio.hl.Rule` can push a
  state, which handles the code until one of its rules pops it, so highlighters
  can follow nesting and code inside strings. `yuio.hl.Include` adds another
  state's rules. A rule can use its named groups in backreferences, for example
  to find the line that ends a heredoc.

- ✨ The Bash highlighter follows `$(…)`, backticks and `$variables` inside
  double-quoted strings, and highlights heredocs.

- ✨ The Python highlighter highlights the fields of f-strings and t-strings as
  Python code, including strings nested inside them and nested format specs.

- ✨ Added `yaml` (also `yml`) and `toml` syntax highlighters, so config examples
  in help messages and `yuio.io.hl` are colored. New theme scopes: `key` for
  mapping keys and TOML table names (bold by default), `anchor` for YAML anchors
  and aliases, and `lit date` for date and time literals.

- ✨ The widget prompt shows the same question block as the plain prompt: the
  question is decorated and indented, details go under it, and the colon appears
  only when the widget follows the question directly. The line printed after the
  answer is formatted before the widget opens, and the widget formats the
  question itself, again after each resize, so an argument that changes
  meanwhile can print different values. New theme color: the `regular` style
  that cancels inherited font styles. `wait_for_user` is decorated in a widget
  too.

- ✨ Added `yuio.string.InScope` and `yuio.widget.InScope`, which render a
  message or draw a widget inside a scope, so a theme's rules for that scope
  apply to it: `InScope("no space left", "row", status="failed")`.

- ✨ `yuio.widget.Text` and `yuio.widget.Line` take `marker=True` to draw the
  `yuio.theme.MARKER` of the open scope before the text. `Text` indents wrapped
  lines by its width.

- ✨ `yuio.parse.ExistingDir`, `NonExistentDir`, `ExistingFile`,
  `NonExistentFile`, and the matching `yuio.ty` aliases.

- ✨ `yuio.parse.from_type_hint` understands PEP 695 type aliases
  (`type UserId = int`, `type Pair[A] = tuple[A, A]`), including type arguments,
  parameter defaults (PEP 696), and `TypeVarTuple`. A converter registered for
  the alias itself takes precedence.

- ✨ Type checkers infer `yuio.parse.from_type_hint`'s result for any type
  expression, such as `from_type_hint(int | None)`, not only for classes.

- ✨ `yuio.parse.register_type_hint_conversion_for(ty, cb)` registers a converter
  that only sees `ty` and its parametrizations. It works as a decorator too.

- ✨ `yuio.config.field(config_key=...)` stores a field under a different key in
  config files, for keys that aren't valid Python names such as `if`.
  Environment variables and CLI flags keep using the field name.

- ✨ Themes gain a `rules` table that matches chains of scopes with selectors,
  typed slots for decorations (`yuio.theme.TextSlot` and friends),
  `Theme.add_rule` and `Theme.resolve_color`. `ReprContext` and `RenderContext`
  gain `get`, `cache_key` and `scope`, which makes a `yuio.theme.Scope` to open
  with `with` or to read slots on, and `RenderContext` gains `get_color`.
  `ReprContext.make_dummy` gains `theme=`, `color_support=` and `palette=`, and
  takes its arguments by keyword only: `make_dummy(False)` raises `TypeError`,
  so write `make_dummy(is_unicode=False)`. `line_width` is now public in
  `yuio.util` and stays available as `yuio.string.line_width`.

- ✨ `RenderContext.write` and `write_text` take `color=`: names of a leaf under
  the open scope, or a `yuio.color.Color` laid over its color; with none, text
  draws in the open scope's color, and a colorized string keeps its colors over
  it.

- ✨ Added `yuio.widget.RenderContext.make_dummy`, for testing widgets without a
  terminal.

- ✨ Added `yuio.widget.Binding`, the type of what `yuio.widget.bind` returns.

- ✨ Added `yuio.theme.RuleValue` and `yuio.parse.FromTypeHintCallback` for
  annotating theme rules and type hint converters.

- ✨ Every public function, method and constant has a full type. In strict
  pyright, `yuio.io.info("hi")` is no longer partially unknown.

- 🔧 `yuio.parse.from_type_hint` reports a generic with the wrong number of type
  arguments, such as `list` or `list[int, str]`, as
  `list requires 1 type argument, got 2` instead of `unsupported type` or an
  `IndexError`.

- 🔧 A list bound to a fixed length, such as
  `LenBound(List(Int()), lower_inclusive=3, upper_inclusive=3)`, shows
  `<int> <int> <int>` in help instead of three copies of `<int>[ ...]`.

- 🔧 Parsers check the type of a value passed to `describe_value`,
  `to_json_value`, and `post_validate` with a plain check instead of an
  `assert`, so the `TypeError` is raised under `python -O` too.

- 🔧 `str()` on a `yuio.string.Format`, `Wrap`, `Md`, `Hr`, and the other lazily
  formatted values no longer touches `yuio.io`. It renders with no colors and no
  wrapping, on any thread. To render for a destination, use
  `yuio.io.stderr.make_repr_context().str(value)`.

- 🔧 Refactored message channels to own the message-rendering pipeline, which
  lives on `yuio.io.MessageChannelBase`. Module-level `yuio.io.info` / `warning`
  / ... / `raw` are now thin proxies over a default channel singleton. New
  override hooks `yuio.io.MessageChannelBase._print`, `make_repr_context`,
  `_get_indent`, and `_default_width` let custom channels redirect output or
  customize per-message rendering.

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

- 🔧 A `TERM` yuio doesn't recognize by name gets basic ANSI colors instead of
  none. `alacritty`, `foot`, `wezterm`, `rio`, `contour`, ncurses' `-direct`
  entries, and names containing `truecolor` or `24bit` count as truecolor even
  when `COLORTERM` was dropped, as `xterm-kitty` and `xterm-ghostty` already
  did.

- 🔧 A color name such as `note` is now read through the theme's class order. A
  name set with `Theme.set_color` in `__init__` or `for_term` no longer
  overrides a derived class's table entry, and a name set on a theme instance
  from outside any class, as `yuio.theme.load` does for a theme file, is no
  longer replaced when `for_term` sets it too. A context reads color names as
  its theme was when the context was made, so change a theme before building a
  context from it, not after.

- 🔧 `ReprContext.str`, `repr`, `convert` and `hl` lay the color of the scope
  open in the context under what they return. `base_color=` on `WithBaseColor`
  and `color=` on `JoinStr`, `JoinRepr`, `And` and `Or` take color names, which
  open scopes a theme rule can restyle by context, or a `Color`; `None` adds
  nothing.

- 🔧 `colorize` reads a message in one pass: a `<c ...>` tag and a backtick span
  open their names as scopes, and `%` arguments and template fields render with
  those scopes open, so a rule for a tag's name, such as the highlighter's
  `punct` or `type`, now colors that tag. Tags open at most 64 scopes at a time;
  names past that add no color. `default_color=` takes names, a `Color` or
  `None`, and defaults to `None`.

- 🔧 A highlighted repr reads its colors under the scope `hl[syntax=repr]`:
  `type`, `punct`, `param`, `more` and `space` for its own tokens, and the color
  of `hl` for the line breaks of a multiline repr.

- 🔧 `yuio.desc` nodes read their colors under the scope `hl[syntax=sh-usage]`:
  `metavar`, `value` and `punct`.

- 🔧 `Hr` reads its parts from `yuio.theme.RULER` set on `hr[weight=…]`, and
  `Wrap`, `Hr` and `yuio.desc.Ellipsis` read `yuio.theme.OVERFLOW`.

- 🔧 The inline help bar no longer strips a description's colors; `DefaultTheme`
  mutes them with two rules, `help-bar hint hl` for the description and
  `widget help-bar hint hl *` for its tokens, and a theme that does not derive
  from it shows them unless it adds the same pair. Key labels are the
  `yuio.theme.KEY_LABEL` slot read in `kbd[key=<name>]`, and `Widget.run` draws
  inside the `widget` scope.

- 🗑️ `Grid`, `Choice`, `Multiselect` and `InputWithCompletion` lose the
  parameters that named their option markers; `Grid(checkable=True)` shows check
  marks, which `Multiselect` passes. Each option opens
  `option[active][selected][kind]`, with `kind` from `Option.color_tag`.

- 🔧 A task draws under `task[status=<status>]` and builds its message again when
  its status or width changes, so an argument that changed meanwhile prints its
  new value. The progress bar reads `yuio.theme.BAR_START`, `BAR_END`,
  `BAR_DONE`, `BAR_PENDING`, `BAR_TRANSITION` and `GRADIENT`, and the terminal
  colors are named `term_<name>`, such as `term_bright_blue`.

- 🗑️ `Input`, `SecretInput`, `InputWithCompletion`, `Choice` and `Multiselect`
  lose the parameters that named an input's marker: an input reads its marker in
  `input`, and a search row wraps it in `search`.

- 🗑️ `RenderContext.set_color_path`, `set_color`, `reset_color` and
  `get_msg_decoration` are gone, and a frame no longer saves or resets a color:
  pass `color=` to `write`, and read a decoration with `rc.get(slot)`.

- 🐛 The Python highlighter colors a triple-quoted string that spans several
  lines, such as a docstring, as one string. Before, it stopped at the end of
  the first line, and a backslash line continuation broke the string.

- 🐛 The Bash highlighter starts a comment only at a `#` that begins a word.
  Before, `$#`, `${#x}`, `a#b` and a URL with `#frag` turned the rest of the
  line into a comment.

- 🐛 Text such as `<config>` or `<commit>` in a message prints as written.
  Before, `<c` followed by letters and `>` was read as a color tag, and the text
  vanished.

- 🐛 A plain prompt wraps its question after its marker, with a matching
  continuation indent, measures the hint against the last line of a multiline
  question, writes the listing while output is suspended, and decorates the
  input line even without a default.

- 🐛 A backgrounded `yuio.io.shell` now prints the `fg` that resumes it, as
  `yuio.io.edit` does; before, the child took `SIGTTIN` at its first read and
  the job stopped with nothing on screen. Neither stops when a continuous
  integration environment was detected.

- 🐛 A plain line prompt (the one a terminal without color support gets) now
  lists the values its parser accepts when the set is fixed, including through
  `Optional`, `Map`, `Apply`, `Union` and `Set`. Pass `input_description=` to
  show something else.

- 🐛 Fixed `yuio.io.ask` looping forever when its input stream reached end of
  input at a plain prompt (`NO_COLOR=1` is enough to get one). A question with
  no default answered by Ctrl-D printed "Input is required." and asked again.
  End of input now takes `default`, and raises `UserIoError` when there is none,
  so `ask("Continue?", default_interactive=False, default=True)` continues on
  `Ctrl+D`. An `OSError` from the input stream still raises `UserIoError`.

- 🐛 Fixed a message taking its width from the terminal size measured when the
  default channel's render canvas was last prepared. A terminal resized since
  then wrapped output to its old width. A message now measures its destination
  as it writes. A message into a pipe no longer takes its width from the
  process's terminal.

- 🐛 Fixed a `yuio.io.MessageChannel` subclass that overrides `term` reporting
  one terminal while its messages went to another. The override now decides
  where they go.

- 🐛 Fixed JsonSchema for enums when `to_dash_case` is enabled.

- 🐛 JSON schemas render unions and optionals as `anyOf` instead of `oneOf`. A
  value that matched more than one member, like `10` for `int | float` or `null`
  for an optional field whose type already allows `null`, failed validation.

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

- 🐛 Corrected docstrings that described behavior Yuio does not have. The
  `yuio.rst.RstParser` class docstring described CommonMark. `doc_inline` /
  `__yuio_doc_inline__` claimed an effect on Sphinx output (it only shapes the
  Json schema). `yuio.md` claimed full CommonMark support (raw HTML, autolinks,
  and two-trailing-space hard breaks are not supported). `yuio.io.md` /
  `yuio.io.rst` misstated which block markup each parser handles. `yuio.io.edit`
  claimed to raise when the program's own `stdin` or `stderr` is piped or
  redirected to a file (it opened the terminal separately, and raised only where
  no terminal was reachable).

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
  measuring how long an update took. It discarded that measurement whenever the
  update itself was dropped by the task update rate limit, so the position was
  never corrected.

- 🐛 Fixed `yuio.io.edit` and `yuio.io.shell` letting an
  `io.UnsupportedOperation` escape when the terminal's streams have no file
  descriptor to hand to the child process. Both now raise `yuio.io.UserIoError`,
  and both document it.

- 🐛 Fixed `yuio.io.shell` reporting a failure to run an editor when it could not
  run a shell.

- 🐛 Fixed the notice naming the `fg` that resumes a backgrounded program being
  held back by `yuio.io.SuspendOutput`. A question asked inside a caller's
  suspension stopped the program with the notice still queued. The notice now
  bypasses the pause, as the prompt does. The same notice from `yuio.io.edit`
  bypasses it too.

- 🐛 Fixed output held back by `yuio.io.SuspendOutput` being left in a stream's
  buffer when output resumed. Messages queued during a pause could be missing
  from a redirected file until the program exited.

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
  before argument parsing begins. The scan now stops at the separator, so a
  positional argument that looks like a color flag no longer changes color
  settings.

- 🐛 Fixed `--color=y` and `--color=n` being accepted by argument parsing but
  ignored by the scan that resolves colors, so the setting was silently dropped
  without an error.

- 🐛 Fixed `--color=ansi256`, `--color=ansi_256`, `--color=ansitrue`, and
  `--color=ansi_true` being honored by the scan that resolves colors but
  rejected by argument parsing. The color level was applied and the program
  exited with an error anyway. Both now accept these spellings.

- 🐛 Colors are off under `TERM=dumb` or `TERM=unknown` even when `COLORTERM` is
  set.

- 🐛 Installing Zsh completions creates the directory `ZDOTDIR` points to before
  appending to `.zprofile`.

- 🐛 An error in a positional argument names the argument, as an error in a flag
  does: `Error in <src>:`, then the message. Before, only the underlined value
  showed which argument was wrong. An unknown subcommand is now underlined and
  named too.

- 🐛 Fixed the help screen of a widget not scrolling to its last lines after the
  terminal got shorter, and leaving empty rows after it got taller.

- 🐛 Fixed a widget that runs again under another theme keeping the key labels
  and colors of the first one in its help.

- 🐛 Fixed `yuio.theme.load()` looping forever when the file at `YUIO_THEME_PATH`
  included itself, or when theme files included each other. Each file now loads
  once.

### Migrating to 3.0

The 3.0 release changes three things. Where a message goes is decided by the
channel you send it through, not by arguments on the call or by global setup;
`yuio.exec.exec` reports a subprocess result and configures output forwarding
differently; and themes style output with rules that match scopes, not with
color paths. None of them ships a compatibility shim.

The table lists every public name removed or changed in a way your code has to
answer, together with the new names a migration uses. Changes that only alter
what a run looks like are in the entries above. The blocks after the table cover
the changes that need more than a substitution.

| Change  | Was                                                                                                                                                                                            | Is                                                                                                                                                                                                                                                                                                                                                         |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| removed | `info(..., to_stdout=True)`, and the same on every other message function                                                                                                                      | `yuio.io.stdout.info(...)`                                                                                                                                                                                                                                                                                                                                 |
| removed | `info(..., to_stderr=True)`                                                                                                                                                                    | `yuio.io.info(...)`, or `yuio.io.stderr.info(...)`                                                                                                                                                                                                                                                                                                         |
| removed | `info(..., term=t)`                                                                                                                                                                            | `yuio.io.MessageChannel(term=t).info(...)`                                                                                                                                                                                                                                                                                                                 |
| removed | `info(..., width=)`, `theme=`, `multiline=`, `highlighted=`, `max_depth=`                                                                                                                      | set the formatting on the channel, or override `make_repr_context` in a subclass                                                                                                                                                                                                                                                                           |
| removed | `info(..., ignore_suspended=True)`, and the same on `raw()` and a channel                                                                                                                      | `yuio.io.SuspendOutput().stderr.info(...)`                                                                                                                                                                                                                                                                                                                 |
| removed | `MessageChannel(to_stdout=True)` / `(to_stderr=True)`                                                                                                                                          | `yuio.io.stdout` / `yuio.io.stderr`, which are `MessageChannel` instances declared as `MessageChannelBase`; see below                                                                                                                                                                                                                                      |
| removed | `yuio.io.make_repr_context(...)`                                                                                                                                                               | `channel.make_repr_context()`                                                                                                                                                                                                                                                                                                                              |
| removed | a `ctx=` on a message call                                                                                                                                                                     | set the formatting on the channel, or override `make_repr_context` in a subclass                                                                                                                                                                                                                                                                           |
| removed | `yuio.io.setup(term=t)`                                                                                                                                                                        | `yuio.io.MessageChannel(term=t)`                                                                                                                                                                                                                                                                                                                           |
| removed | `yuio.term.get_term_from_stream(ostream, istream, allow_env_overrides=True)`                                                                                                                   | `yuio.term.get_interactive_term_from_streams(ostream, istream, color_support=...)`; one stream keeps `get_term_from_stream`                                                                                                                                                                                                                                |
| added   | —                                                                                                                                                                                              | `yuio.io.setup(color=..., interactive=...)`, re-applied on every call                                                                                                                                                                                                                                                                                      |
| added   | —                                                                                                                                                                                              | `yuio.io.get_color_setting()`, the `--color` setting, to pass as `color_support=` to a terminal of your own                                                                                                                                                                                                                                                |
| added   | —                                                                                                                                                                                              | `yuio.term.same_device(a, b)` and `yuio.term.is_foreground(stream)`, the device facts `yuio.io` decides with                                                                                                                                                                                                                                               |
| changed | `yuio.io` scanning `sys.argv` for `--color` / `--interactive`                                                                                                                                  | `yuio.app.App.run` pre-scans `args` and passes both to `yuio.io.setup`; call `setup` yourself without `yuio.app`                                                                                                                                                                                                                                           |
| changed | the color environment variables reaching every terminal you build                                                                                                                              | they reach a terminal resolved with `color_support=None`: the standard streams, `get_tty()`, and what you pass `None` for                                                                                                                                                                                                                                  |
| changed | `TERM`/`COLORTERM` coloring any standard stream that is a terminal                                                                                                                             | detection colors only the controlling terminal; pass `--color` elsewhere                                                                                                                                                                                                                                                                                   |
| removed | `yuio.io.SuspendOutput(channel)`                                                                                                                                                               | `yuio.io.SuspendOutput()`                                                                                                                                                                                                                                                                                                                                  |
| removed | `SuspendOutput().info(...)`, and every other message method on a suspender                                                                                                                     | `SuspendOutput().stderr.info(...)`, or `.stdout` for the other stream                                                                                                                                                                                                                                                                                      |
| removed | `yuio.io.MessageChannel()` with no destination                                                                                                                                                 | name the channel you meant, or pass `yuio.io.stderr.term`; the argument is required                                                                                                                                                                                                                                                                        |
| removed | `yuio.io.raw(..., heading=True)`, and the same on a channel                                                                                                                                    | nothing; a heading is printed like any other message                                                                                                                                                                                                                                                                                                       |
| removed | `yuio.term.Term.make_dummy()`                                                                                                                                                                  | `yuio.string.ReprContext.make_dummy()` for formatting, or a `Term` over a stream of your own                                                                                                                                                                                                                                                               |
| changed | `yuio.string.ReprContext.make_dummy(False)`, with a positional argument                                                                                                                        | `yuio.string.ReprContext.make_dummy(is_unicode=False)`; every argument is keyword-only                                                                                                                                                                                                                                                                     |
| removed | `yuio.theme.Theme.separate_headings`                                                                                                                                                           | nothing; a theme file setting it is ignored without complaint                                                                                                                                                                                                                                                                                              |
| removed | `yuio.theme.Theme.fallback_width`, and the `fallback_width` theme-file key                                                                                                                     | `yuio.io.MessageChannel(dest, width=120)`; a theme file setting it is ignored without complaint                                                                                                                                                                                                                                                            |
| changed | `yuio.string.ReprContext(...)` with no `width` wrapping at 80 columns                                                                                                                          | it doesn't wrap; pass `width=`, for example `yuio.term.get_tty_size(stream).columns`                                                                                                                                                                                                                                                                       |
| removed | `yuio.term.Term.terminal_theme`                                                                                                                                                                | the `palette` argument of `yuio.theme.Theme.for_term`, or `yuio.term.query_terminal_palette(term)` for a terminal of your own                                                                                                                                                                                                                              |
| removed | `yuio.term.stream_is_unicode(stream)`                                                                                                                                                          | `yuio.term.get_term_from_stream(stream).is_unicode`                                                                                                                                                                                                                                                                                                        |
| changed | `Parser.describe()` returning a string or `None`                                                                                                                                               | it returns a `yuio.desc` node; a `None` is not checked and shows up as `None` in help or as a `TypeError` at a prompt, so return a node                                                                                                                                                                                                                    |
| changed | `Parser.widget(default, input_description, default_description)` with a string                                                                                                                 | `input_description` is a `yuio.desc.Desc` or `None`; `str()` of it is the old text, and the node can go straight to `WidgetHelp.with_action(msg=)`                                                                                                                                                                                                         |
| removed | `Parser.describe_or_def()`, `Parser.describe_many()`                                                                                                                                           | `Parser.describe()`; CLI help derives per-argument metavars from the node                                                                                                                                                                                                                                                                                  |
| removed | `Parser.assert_type(value)`                                                                                                                                                                    | `if not self.check_type(value): raise self._type_error(value)`                                                                                                                                                                                                                                                                                             |
| changed | `yuio.cli.Option.metavar` and `yuio.cli.Argument.metavar` as strings                                                                                                                           | `yuio.desc` nodes; `yuio.desc.Desc.of("<name>")` makes a placeholder, any other string becomes plain `yuio.desc.Text`                                                                                                                                                                                                                                      |
| removed | `yuio.theme.DefaultTheme(term)`, and every other theme taking a `Term`                                                                                                                         | `yuio.theme.DefaultTheme()`; override `for_term(term, palette)` to adapt to a destination; see below                                                                                                                                                                                                                                                       |
| renamed | `yuio.term.TerminalTheme`                                                                                                                                                                      | `yuio.term.TerminalPalette`                                                                                                                                                                                                                                                                                                                                |
| added   | —                                                                                                                                                                                              | `yuio.theme.Theme.for_term(term, palette)`, which must return a copy; `copy.copy(theme)` makes one                                                                                                                                                                                                                                                         |
| changed | `App.theme = MyTheme` / `yuio.io.setup(theme=MyTheme)` taking a class                                                                                                                          | they take an instance: `main.theme = MyTheme()`, `yuio.io.setup(theme=MyTheme())`; see below                                                                                                                                                                                                                                                               |
| changed | `yuio.theme.load(term, theme_ctor)`                                                                                                                                                            | `yuio.theme.load()`, with no arguments                                                                                                                                                                                                                                                                                                                     |
| changed | `yuio.io.get_theme()` returning the instance `setup` was given                                                                                                                                 | the copy `for_term` made for stderr; keep your own reference if you need the base                                                                                                                                                                                                                                                                          |
| removed | `yuio.exec.exec(..., logger=..., level=...)`                                                                                                                                                   | `yuio.exec.exec(..., stdout=..., stderr=...)`, taking per-stream handlers; see below                                                                                                                                                                                                                                                                       |
| renamed | `ask(..., default_non_interactive=X)`                                                                                                                                                          | `ask(..., default=X)`; `default_interactive=X` is what the prompt offers, `default` alone still does both                                                                                                                                                                                                                                                  |
| added   | —                                                                                                                                                                                              | `yuio.io.stdout` and `yuio.io.stderr`, built on first access                                                                                                                                                                                                                                                                                               |
| added   | —                                                                                                                                                                                              | `channel.term`, replacing `channel.make_repr_context().term`                                                                                                                                                                                                                                                                                               |
| added   | —                                                                                                                                                                                              | `yuio.io.MessageChannelBase`, the type to annotate with to accept any channel                                                                                                                                                                                                                                                                              |
| added   | —                                                                                                                                                                                              | `yuio.io.interactive()`, the one answer every question consults                                                                                                                                                                                                                                                                                            |
| added   | —                                                                                                                                                                                              | `--interactive` / `--no-interactive`, overriding that answer; see below                                                                                                                                                                                                                                                                                    |
| changed | a channel's destination given as one of several mutually exclusive arguments                                                                                                                   | one required `yuio.term.Term`; a raw stream raises `TypeError`, use `yuio.io.MessageChannel.from_stream(stream)`                                                                                                                                                                                                                                           |
| changed | a question always reaching the terminal                                                                                                                                                        | asked only where `yuio.io.interactive()` holds, on the default channel's destination unless `--interactive` moves it; see below                                                                                                                                                                                                                            |
| changed | `prog < answers.txt` still prompting on `/dev/tty`                                                                                                                                             | the question is skipped, `default` applies, and a line says so                                                                                                                                                                                                                                                                                             |
| changed | `prog 2>log` still asking its questions on the terminal                                                                                                                                        | the question is skipped too; pass `--interactive` to ask anyway; see below                                                                                                                                                                                                                                                                                 |
| changed | `prog 2>log` still opening an editor through `edit` / `shell`                                                                                                                                  | both raise `UserIoError`; pass `--interactive`; see below                                                                                                                                                                                                                                                                                                  |
| changed | an app of your own declaring `--interactive` / `--no-interactive`                                                                                                                              | `TypeError` at parse time; rename the parameter or give the flags different spellings                                                                                                                                                                                                                                                                      |
| changed | animated progress surviving redirection via `setup(term=)`                                                                                                                                     | progress follows the default channel, with no opt-out                                                                                                                                                                                                                                                                                                      |
| changed | the child of `edit` / `shell` inheriting the parent's error stream                                                                                                                             | the child receives the terminal on all three streams                                                                                                                                                                                                                                                                                                       |
| changed | `str()` on a lazily formatted value acquiring the output layer                                                                                                                                 | it renders with no terminal capabilities and no wrapping; use `channel.make_repr_context().str(v)` to get a destination's                                                                                                                                                                                                                                  |
| changed | a channel subclass inheriting its destination                                                                                                                                                  | a class deriving from `yuio.io.MessageChannelBase` directly passes its terminal to the base's constructor                                                                                                                                                                                                                                                  |
| changed | a channel subclass inheriting a `_print` that wrote through the output layer                                                                                                                   | `yuio.io.MessageChannel` writes to its destination itself; a class deriving from `yuio.io.MessageChannelBase` implements `_print`                                                                                                                                                                                                                          |
| changed | a subclass overriding `term` with a property of its own                                                                                                                                        | `term` is a plain attribute the base assigns; a read-only property now fails at construction                                                                                                                                                                                                                                                               |
| changed | a message through an unwritable terminal going to the default destination                                                                                                                      | it raises; a notice Yuio places is dropped; a question isn't asked; see below                                                                                                                                                                                                                                                                              |
| changed | `yuio.term.Term.istream`, `istream_is_tty`, `is_tty`, `can_run_widgets`                                                                                                                        | `yuio.term.InteractiveTerm`, which carries the input side; `yuio.term.Term` is output-only                                                                                                                                                                                                                                                                 |
| changed | `yuio.io.stderr.term` driving a widget                                                                                                                                                         | `yuio.io.get_term()`, the terminal Yuio prints to                                                                                                                                                                                                                                                                                                          |
| changed | `yuio.term.get_tty()` falling back to `stdin`/`stdout`                                                                                                                                         | it returns `None` where either side is missing, with nothing behind it                                                                                                                                                                                                                                                                                     |
| changed | `yuio.term.get_tty_size(fallback)` measuring the controlling terminal                                                                                                                          | it takes the stream to measure first; pass the fallback by keyword                                                                                                                                                                                                                                                                                         |
| changed | `COLUMNS`/`LINES` overriding the size of any stream `get_tty_size` measures                                                                                                                    | they override the controlling terminal's size only                                                                                                                                                                                                                                                                                                         |
| changed | a message taking its width from the process's terminal                                                                                                                                         | it measures the destination it is going to, and leaves a file or pipe unwrapped                                                                                                                                                                                                                                                                            |
| changed | `yuio.io.SuspendOutput` deriving from `yuio.io.MessageChannel`                                                                                                                                 | it is not a channel at all; print past a pause through `SuspendOutput().stderr` / `.stdout`                                                                                                                                                                                                                                                                |
| changed | `yuio.exec.exec` returning the subprocess's stdout                                                                                                                                             | it returns a `yuio.exec.ExecResult`; read `result.stdout`; see below                                                                                                                                                                                                                                                                                       |
| changed | `yuio.git.Repo.git` returning stdout as `bytes`                                                                                                                                                | it returns `yuio.exec.ExecResult[bytes]`; read `result.stdout`; see below                                                                                                                                                                                                                                                                                  |
| changed | `yuio.parse.Union.options()` returning the values it could enumerate                                                                                                                           | `None`, unless every parser in the union can enumerate its own                                                                                                                                                                                                                                                                                             |
| changed | `yuio.parse.Dir` / `yuio.parse.File` requiring the path to exist                                                                                                                               | they accept a path that doesn't exist yet; `yuio.parse.ExistingDir` / `ExistingFile` require one, as `GitRepo` does                                                                                                                                                                                                                                        |
| changed | converters from `register_type_hint_conversion` tried first-registered first                                                                                                                   | most recent first; a converter registered after Yuio's own replaces them for the types it matches                                                                                                                                                                                                                                                          |
| changed | `ReSyntaxHighlighter` rules passing another highlighter for a match or group                                                                                                                   | `yuio.hl.Nested("name")`, naming a state of the same highlighter that holds the other highlighter's rules                                                                                                                                                                                                                                                  |
| changed | `SyntaxHighlighter.highlight(code, theme=, syntax=, default_color=)`, and subclasses overriding it                                                                                             | `highlight(code, ctx, syntax=...)` inside `with ctx.scope(color):` for a default color, and subclasses implement `_highlight_code(code, ctx, /, *, syntax)`                                                                                                                                                                                                |
| changed | `hl/{token}:{syntax}`, `msg/text:code/{syntax}` and `tb/...` coloring code and tracebacks                                                                                                      | rules: `kwd` or `hl[syntax=py] kwd` for `hl/kwd:py`, `hl[syntax=py]` for `msg/text:code/py`, `traceback heading` for `tb/heading`, `frame[origin=…]` for `tb/frame/{location}` and its `file`, and `frame > path`, `> lineno`, `> func`, `> error` and `> hl` for its `file/path`, `file/line`, `file/module`, `highlight` and `code`                      |
| removed | the colors `msg/text:heading/{level}`, `msg/decoration:heading/{level}` and `msg/text:paragraph`, and the decorations `heading/{level}`                                                        | rules on `heading[level={level}]`, `heading[level={level}] > marker` and `paragraph`; `yuio.theme.MARKER` on `heading[level={level}]`                                                                                                                                                                                                                      |
| removed | the colors `msg/decoration`, `msg/decoration:hr/{weight}` and `menu/text`                                                                                                                      | rules on `marker`, `hr[weight={weight}]` and `widget`                                                                                                                                                                                                                                                                                                      |
| changed | decoration keys `hr/{weight}/{part}`                                                                                                                                                           | a rule `"hr[weight={weight}]": yuio.theme.RULER(yuio.theme.RulerParts(...), ascii=...)`; write every part, because a part you leave out is empty                                                                                                                                                                                                           |
| changed | decoration key `overflow`                                                                                                                                                                      | a rule `"*": yuio.theme.OVERFLOW("…", ascii="~")`                                                                                                                                                                                                                                                                                                          |
| removed | the decorations `list`, `quote`, `code`, `thematic_break`, `admonition/title`, `admonition/body` and the colors `msg/text:admonition/…`                                                        | rules that set `yuio.theme.MARKER` on `list > item`, `quote`, `codeblock` or `admonition body`, `yuio.theme.BREAK` on `break`, and colors on `admonition[kind=…] > title` and `> body`                                                                                                                                                                     |
| changed | `yuio.doc.HighlightedRegion(text, color="role/flag")`                                                                                                                                          | `yuio.doc.HighlightedRegion(text, role="flag")`; `color` holds scope names                                                                                                                                                                                                                                                                                 |
| changed | `yuio.doc.DecorationRegion("menuselection_separator")` and `.decoration_path`                                                                                                                  | `yuio.doc.DecorationRegion(yuio.theme.SEPARATOR)` and `.slot`                                                                                                                                                                                                                                                                                              |
| removed | the colors `role/…`, `role/unknown` and the decoration `menuselection_separator`                                                                                                               | rules on `role[name=…]`, a rule on `role code` for roles Yuio doesn't know, and `yuio.theme.SEPARATOR` on `role[name=menuselection]`                                                                                                                                                                                                                       |
| removed | the colors `msg/text:heading/section`, `msg/text:heading/note`, `msg/text:error/note` and `msg/text:help/tail`, and the decoration `heading/section`                                           | rules on `cli-help heading` (with `yuio.theme.MARKER` for the glyph), `cli-error help heading`, `cli-error help`, `cli-help tail` and `cli-error help tail`                                                                                                                                                                                                |
| changed | `ctx.get_color("hl/flag:sh-usage")`, `"hl/punct:sh-usage"` and the like in an `Option.format_usage`, `format_metavar` or `format_alias_flags` override                                         | `with ctx.scope("hl", syntax="sh-usage"):` and `ctx.get_color("flag")`, `"punct"`, `"metavar"`, `"str"`                                                                                                                                                                                                                                                    |
| removed | the colors `menu/text/heading` and `menu/text/help_…`, and the decorations `menu/help/decoration` and `menu/help/key/…`                                                                        | rules on `help-bar > action`, `> hint`, `> action > kbd`, `> sep` and `> action > sep`, and on `help-menu > heading`, `> marker` and `> action > sep`; `help-bar hint hl` and `widget help-bar hint hl *` for the colored parts of a hint, such as `<int>`; `yuio.theme.MARKER` on `help-menu`; `yuio.theme.KEY_LABEL` on `kbd[key=…]`                     |
| removed | `yuio.widget.Input(decoration_path=...)`, and the same on `SecretInput` and `InputWithCompletion`; `Choice(search_bar_decoration_path=...)`, and the same on `Multiselect`                     | a rule `"input": yuio.theme.MARKER("> ")`, or `"search input"` for a search row                                                                                                                                                                                                                                                                            |
| removed | the colors `menu/text/esc`, `menu/text/error` and `menu/text/placeholder`, and the decorations `menu/input/decoration` and `menu/input/decoration_search`                                      | rules on `input esc`, `input error`, `input placeholder` and `input > marker`, and `yuio.theme.MARKER` on `input` and `search input`                                                                                                                                                                                                                       |
| removed | `yuio.widget.Grid(active_item_decoration_path=..., selected_item_decoration_path=..., deselected_item_decoration_path=...)`, and the same on `Choice`, `Multiselect` and `InputWithCompletion` | a rule `"option[active=yes]": yuio.theme.MARKER("> ")`, and `yuio.theme.CHECK_MARK` on `option[selected=yes]` and `option[selected=no]`; `Grid(checkable=True)` shows check marks                                                                                                                                                                          |
| removed | the colors `menu/decoration`, `menu/decoration/comment`, `menu/text/comment` and `menu/…:choice/…`, and the decorations `menu/choice/decoration/…`                                             | rules on `option[kind=…]`, `option[active=yes]` and `option[selected=yes]`, and on `marker`, `prefix`, `suffix`, `aside` and `aside punct` inside them; on `widget > marker`, `grid > empty`, `help-menu > empty`, `grid status` and `grid status number`                                                                                                  |
| removed | the colors `task/decoration`, `task/decoration:…`, `task/heading`, `task/progress`, `task/comment` and `task/progressbar/…`, and the decorations `task`, `progress_bar/…` and `spinner/…`      | rules on `task[status=…]`, and on `task > marker`, `> sep`, `> progress`, `> aside`, `> bar`, `> bar > done` and `> bar > pending`; `yuio.theme.MARKER` and `SPINNER_STATIC` on `task`, `SPINNER` on `task[status=running]`, `BAR_START`, `BAR_END`, `BAR_DONE`, `BAR_PENDING` and `BAR_TRANSITION` on `task > bar`, and `GRADIENT` on `task > bar > done` |
| renamed | the colors `term/<name>`, such as `term/bright_blue`                                                                                                                                           | `term_<name>`, such as `term_bright_blue`; a `GRADIENT` end can name one                                                                                                                                                                                                                                                                                   |
| removed | `rc.set_color_path(path)`, `rc.set_color(color)` and `rc.reset_color()` on `yuio.widget.RenderContext`                                                                                         | `rc.write(text, color=...)`                                                                                                                                                                                                                                                                                                                                |
| removed | `rc.get_msg_decoration(name)` on `yuio.widget.RenderContext`                                                                                                                                   | `rc.get(yuio.theme.MARKER)`, or the slot that names the decoration                                                                                                                                                                                                                                                                                         |
| removed | assigning `ctx.term` or `ctx.theme` on `yuio.string.ReprContext`                                                                                                                               | a new `ReprContext(term=..., theme=...)`; the attributes are read-only                                                                                                                                                                                                                                                                                     |
| changed | `colors = {"msg/text:mytag": ...}` with `msg_decorations_unicode = {"mytag": "* "}`                                                                                                            | `rules = {"msg[tag=mytag]": [..., yuio.theme.MARKER("* ")]}`; the marker's color is `"msg[tag=mytag] > marker"`                                                                                                                                                                                                                                            |
| changed | `colors = {"msg/text:question": ...}`                                                                                                                                                          | `rules = {"question": "regular ..."}`; `regular` drops the bold `DefaultTheme` gives the question                                                                                                                                                                                                                                                          |
| changed | `colors = {"log/levelname:error": ...}`                                                                                                                                                        | `rules = {"log[level=error] field[name=levelname]": ...}`; `levelno` and `colMessage` no longer follow `levelname` and `message`, so write a rule for each field the format uses (the default format uses `colMessage`)                                                                                                                                    |
| removed | `Theme.get_color(...)`, `Theme.to_color(...)`, `ReprContext.to_color(...)`                                                                                                                     | `Theme.resolve_color(names)` for a named color; `ctx.get_color(names)` or `ctx.get(yuio.theme.COLOR)` for the color of a place; a `Color` needs no conversion, and `None` is `yuio.color.Color.NONE`                                                                                                                                                       |
| removed | `Theme.get_msg_decoration(...)`, `ReprContext.get_msg_decoration(...)`                                                                                                                         | `ctx.get(slot)` inside the scope, such as `ctx.get(yuio.theme.MARKER)` in `ctx.scope("heading", level=1)`                                                                                                                                                                                                                                                  |
| removed | `Theme.msg_decorations_unicode`, `msg_decorations_ascii`                                                                                                                                       | slot values in `Theme.rules`, such as `"heading[level=1]": yuio.theme.MARKER("⣿ ", ascii="# ")`; a class that still sets them is accepted, and they do nothing                                                                                                                                                                                             |
| removed | `Theme.set_msg_decoration_unicode(...)` and the other three decoration setters                                                                                                                 | `Theme.add_rule(selector, slot_value)`; `yuio.theme.MARKER(None, ascii="* ")` sets the ASCII text alone                                                                                                                                                                                                                                                    |
| removed | `Theme._set_color_if_not_overridden(...)`                                                                                                                                                      | `Theme.set_color(...)` in `__init__` or `for_term`; a derived class's `colors` entry still wins                                                                                                                                                                                                                                                            |
| changed | a `colors` key that is a color path                                                                                                                                                            | color names only; style a place with a rule in `Theme.rules`                                                                                                                                                                                                                                                                                               |
| changed | `ReprContext.get_color(...)` with a color path or a color code such as `#ff0000`, `Theme.set_color(...)` with a color path, a `colors` value that names a color path, and `BG#rrggbb`          | `ctx.get_color(names)` reads scopes inside the open one, so open the place's scope and read `ctx.get(yuio.theme.COLOR)`; for a color code, `ctx.theme.resolve_color(code)`; `set_color` and `colors` take a color name, and color text or a `yuio.color.Color`; write `bg#` in lower case                                                                  |
| changed | `Theme.colors` read on a class or a theme object merging its bases' tables                                                                                                                     | the class's own table; read a color with `resolve_color`                                                                                                                                                                                                                                                                                                   |
| changed | `Theme.check()` raising `RecursiveThemeWarning` and warning about empty keys and values                                                                                                        | it raises `ThemeError` naming a loop's colors, and warns about nothing                                                                                                                                                                                                                                                                                     |
| changed | a tag or a `default_color=`, `base_color=`, `color=` string that spells a color path or a color code                                                                                           | names of scopes; such a tag prints as written and its `</c>` is still read as a closing tag, and such a string raises `ValueError` when rendered, which a message or `ctx.str` prints in place of the value; pass a `yuio.color.Color` for a color                                                                                                         |
| removed | the `msg_decorations_unicode` and `msg_decorations_ascii` theme-file keys                                                                                                                      | nothing; a theme file setting them is ignored without complaint                                                                                                                                                                                                                                                                                            |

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

A channel's first argument is `term`, a `yuio.term.Term`, positional or by name.
`MessageChannel.from_stream` builds a channel over a raw stream. Every other
constructor argument is keyword-only, and a misspelled one raises `TypeError`.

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

`App.theme` and `yuio.io.setup(theme=)` used to take a class or a callable. They
now take an instance, and adaptation moves to `Theme.for_term(term, palette)`.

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
            theme.set_color("accent_color", yuio.color.Color(fore=palette.magenta))
        return theme

main.theme = MyTheme()
```

`for_term` must return a copy. `super().for_term(...)` gives you one, and
`copy.copy(self)` makes one on its own. `palette` is a
`yuio.term.TerminalPalette` (the old `yuio.term.TerminalTheme`, no longer an
attribute of `Term`), or `None` when the destination reported no colors.

Yuio asks the terminal behind the error stream for its palette only when the run
is interactive (see the redirect block below). Under `prog 2>log` or
`prog <file`, every `for_term` gets `None`. For a terminal of your own, call
`yuio.term.query_terminal_palette(term)`.

`yuio.io.get_theme()` returns the copy adapted for the error stream, not the
instance you passed to `setup`. A mutation made through `get_theme()` after
setup no longer reaches the base theme.

**A theme styles scopes with rules, not color paths.**

Before:

```python
class MyTheme(yuio.theme.DefaultTheme):
    colors = {
        "accent_color": "cyan",
        "msg/text:success": "green",
        "msg/decoration:success": "bold green",
    }
    msg_decorations_unicode = {"success": "✔ "}
    msg_decorations_ascii = {"success": "+ "}
```

After:

```python
class MyTheme(yuio.theme.DefaultTheme):
    colors = {"accent_color": "cyan"}
    rules = {
        "msg[tag=success]": ["regular green", yuio.theme.MARKER("✔ ", ascii="+ ")],
        "msg[tag=success] > marker": "bold green",
    }
```

Both print the same. `colors` keeps the names, and each color path becomes a
rule whose selector names the place. One `MARKER` holds both forms of the
decoration.

A rule is laid over the rules of the base theme instead of replacing them.
`DefaultTheme` prints a success message in bold, so `regular` turns that off.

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

`MessageChannelBase` is the type every channel satisfies. `MessageChannel` is
the concrete class you construct over a stream or a terminal. `yuio.io.stdout`
and `yuio.io.stderr` are `MessageChannel` instances declared as the base, so a
runtime check still matches them, but a name annotated `MessageChannel` no
longer accepts them.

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

**`ask`'s unattended default is renamed.** `default_non_interactive` is now
`default`, and the value the prompt offers is `default_interactive`. A call with
only `default=X` behaves as before: the prompt offers `X`, and a non-interactive
run applies it.

Before:

```python
yuio.io.ask("Continue?", default=False, default_non_interactive=True)
```

After:

```python
yuio.io.ask("Continue?", default_interactive=False, default=True)
```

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

After, pick the one that matches what the question is for:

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

**`yuio.io.edit` and `yuio.io.shell` refuse under `prog 2>log`.** They use the
same check as `ask` and raise `UserIoError`. Stop redirecting or pass
`--interactive`. A detected CI run refused them before this release too.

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
gone, and a `MessageChannel` over a terminal does not get progress. Under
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
list of any of these. Handlers follow the printf-style `(msg, *args)`
convention, so `channel.warning` or `logger.info` plug in directly. Wrap a plain
`(line) -> None` callable with `yuio.exec.as_line_handler(...)`:

```python
seen: list[str] = []
yuio.exec.exec("make", "build", stdout=yuio.exec.as_line_handler(seen.append))
```

Wrap with `yuio.exec.with_prefix(...)` to add a per-line prefix. The default
stderr handler is `with_prefix(logging.getLogger("yuio.exec"))`, which
reproduces the old `"-> "` prefix. Pass `stderr=None` to silence the default
forwarding.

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
