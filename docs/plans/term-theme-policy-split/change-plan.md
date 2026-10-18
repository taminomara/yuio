# Change Plan: Term, theme and policy split

## Why This Change

Yuio decides three different kinds of thing in one place. A `Term` describes a device,
but it also carries the process-wide colour policy and the controlling terminal's colour
theme. The theme adapts to one terminal and is then used on every destination. The wrap
width comes from the theme even for a file. A channel over a log file scans the command
line, and its first message builds the task display and wraps the standard streams.

This is friction the operator reported directly, in conversation on 2026-09-25, as six
numbered issues, and the target was settled in the same conversation. The reason class is
"friction the user reports". The operator's words, and the ten-point summary that became
the working scope, are in [artifacts/scope-boundary.md](artifacts/scope-boundary.md).

Two earlier plan documents touched the same area; the operator said to ignore their
recorded decisions.

## What Changes, In One Paragraph

After the change, each fact lives at its own scope. `yuio.term` answers questions about a
device: what a stream is, whether it is a terminal, what colours the environment says it
supports, and what colours the controlling terminal reports when asked. `yuio.io` owns the
process-wide policy: the colour and interactivity settings, the two default destinations,
the base theme, and the one terminal palette it may query. `yuio.app` is the only reader of
the command line and hands what it finds to `setup`. A theme adapts to a destination
through one method, `for_term`, so each channel gets a theme fitted to its own terminal.
Width is a property of the destination, and a destination that is not a terminal is not
wrapped. Suspension bypass is private to the one channel that prints through the task
display. Building a channel or asking for the theme touches none of the task display.

## Current State

The structural property this change addresses is scope mixing: device facts, process
policy and controlling-terminal state share one type and one module, so every consumer
inherits state that is not about its own destination.

`Term` is one frozen dataclass mixing an output stream, an input stream, colour support,
two tty flags that already fold in "and not in CI", the controlling terminal's theme, and
a unicode flag. Its consumers split cleanly into an output-only group and an input-needing
group ([C-1](artifacts/current-state-findings.md#c-1-term-bundles-device-facts-duplex-streams-and-process-wide-policy),
[C-5](artifacts/current-state-findings.md#c-5-the-tty-flags-bake-in-and-not-in-ci-and-two-decisions-rely-on-it)).

Building any `Term` scans `sys.argv` and the colour environment variables. Building one
over a terminal opens `/dev/tty` and may query it, and the cached answer is stamped on every
`Term` built afterwards, including ones over files
([C-2](artifacts/current-state-findings.md#c-2-termterminal_theme-is-process-wide-controlling-terminal-state-stamped-on-every-term),
[C-3](artifacts/current-state-findings.md#c-3-building-any-term-scans-argv-and-env-and-a-tty-term-opens-and-queries-the-controlling-terminal)).

The policy lives in fourteen flat globals in `yuio/term.py` that `yuio.dbg` and the test
fixtures read by name ([C-8](artifacts/current-state-findings.md#c-8-yuioterm-keeps-fourteen-flat-globals-that-yuiodbg-and-the-test-fixtures-read-by-name)).

`yuio.app` declares `--color` and `--interactive` but only validates them; the scan that
decides is a second copy inside `yuio.term`
([C-9](artifacts/current-state-findings.md#c-9-yuioapps---color-and---interactive-options-only-validate-yuioterm-scans-argv-on-its-own)).

The theme is built once from the stderr terminal and shared by every channel; the
constructor callable is typed at eight sites and re-enters the output builder when it
calls back into `yuio.io`
([C-11](artifacts/current-state-findings.md#c-11-defaulttheme__init__-reads-two-term-fields-and-four-tests-pin-the-resulting-colours),
[C-13](artifacts/current-state-findings.md#c-13-the-theme-constructor-callable-type-is-duplicated-eight-times-and-always-bound-to-stderrs-term),
[C-14](artifacts/current-state-findings.md#c-14-_build_output-is-re-entrant-through-a-theme-constructor-or-the-logging-handler-and-publishes-a-second-output-layer)).

Any channel's first message, `get_theme()`, and a log record all build the task display
and wrap the standard streams
([C-15](artifacts/current-state-findings.md#c-15-building-a-channel-calling-get_theme-or-formatting-a-log-record-builds-the-output-layer-and-wraps-stdio)).

Width resolves on three paths to an `int` that about ten sites do arithmetic on
([C-16](artifacts/current-state-findings.md#c-16-width-is-chosen-on-three-paths-always-resolves-to-an-int-and-about-ten-sites-do-arithmetic-on-it)).

`ignore_suspended` threads through six layers and only the tty channel acts on it;
`SuspendOutput` is itself a channel bound to stderr
([C-17](artifacts/current-state-findings.md#c-17-ignore_suspended-threads-through-six-layers-but-only-_ttychannel-acts-on-it),
[C-18](artifacts/current-state-findings.md#c-18-suspendoutput-is-a-channel-bound-to-stderr-with-an-unguarded-resume-flag)).

## Target State

After the change there are three owners.

**`yuio.term` describes devices.** `Term` is the output side of a device: a stream, its
colour support, whether it is a terminal, and whether it takes unicode. `InteractiveTerm`
adds the input side and whether both ends are one device. Two functions,
`get_term_from_stream` and `get_interactive_term_from_streams`, wrap any stream or pair
of streams: they take a colour level, default none, and read nothing. `get_tty` returns
the controlling terminal, a device the module opens itself, with its colour resolved
from the environment. One private resolver, `_resolve_term_support`, owns the colour
table and is the only reader of `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR`, TERM,
COLORTERM and `YUIO_FORCE_FULL_TERM_SUPPORT`; its two callers, `get_tty` and the io
state, are the whole of "the environment applies to the process's terminals". The module never reads `sys.stdout` or `sys.stderr`, so the stdio
wrap in `yuio.io` has nothing to collide with. A public query asks a terminal for its
colours and returns the answer without caching it. No function reads the command line,
and building a terminal never queries one. The module keeps the cached handles to the
controlling terminal and the Windows VT state, and nothing else
([D-1](artifacts/change-decision-log.md#d-1-term-split-shape),
[D-3](artifacts/change-decision-log.md#d-3-terminal-palette-leaves-term),
[D-4](artifacts/change-decision-log.md#d-4-colour-policy-resolution),
[D-36](artifacts/change-decision-log.md#d-36-the-processs-terminals-belong-to-the-io-state),
[D-37](artifacts/change-decision-log.md#d-37-one-device-is-a-stored-fact)).

**`yuio.io` keeps one object, the state, and the state owns everything.** A private io state
holds the two default terminals, the colour flag as given, the interactive setting, the
base theme, the four default channels (stderr, stdout and their two bypass twins), two
lazy values (the terminal palette and the prompt state), and the task display once it
exists. The module keeps three names: the lock, the state and the current-task context
variable. Building the state is cheap by contract: it never builds the task display,
wraps stdio, opens the controlling terminal or queries it. Adapting the theme for the
two default destinations is one push the state performs on first use of a default
destination, assigning the adapted themes into its four channels. `setup` writes to the
state, re-applies its settings on every call, pushes again, and builds the task display
eagerly as it does today; the display is otherwise built only when something prints
through it, and it owns the stdio wrap state
([D-6](artifacts/change-decision-log.md#d-6-the-io-state),
[D-7](artifacts/change-decision-log.md#d-7-setup-re-applies-configuration-on-every-call),
[D-10](artifacts/change-decision-log.md#d-10-the-state-adapts-once-and-channels-hold-a-theme-or-the-base),
[D-40](artifacts/change-decision-log.md#d-40-the-wrap-state-belongs-to-the-display)).
The "not in CI" rule is applied in the two places that decide whether the task display is
used ([D-5](artifacts/change-decision-log.md#d-5-the-ci-rule-moves-to-where-tasks-are-drawn)).

**`yuio.app` reads the command line.** It scans the arguments it was given for the colour
and interactive flags and passes both to `setup` on every run
([D-8](artifacts/change-decision-log.md#d-8-argv-scanning-lives-in-yuioapp)).

**Themes adapt per destination, and a channel holds a theme or nothing.** `Theme.for_term(term,
palette)` returns the theme to use for one destination, always a copy, never the
theme it was called on. The copy owns its tables and shares its source's colour cache
and colour tree, which stay valid because every mutation replaces that side's cache
rather than clearing it. `DefaultTheme` adapts on that copy. Only the state calls
`for_term`, at most twice per `setup`: the stderr theme, and the stdout theme, which is
the same object when stdout is the same device as stderr. It pushes them into the four
default channels. A channel with no theme of its own uses the base theme; an explicit
`theme=` is final. A user with a custom terminal adapts a theme themselves and passes
it. A `for_term` that raises propagates, and a `for_term` that calls `get_theme()` gets
the base theme on the first push and the previous adapted theme on a reconfigure,
because the push overwrites a channel's theme only when it completes
([D-9](artifacts/change-decision-log.md#d-9-themes-adapt-through-for_term),
[D-10](artifacts/change-decision-log.md#d-10-the-state-adapts-once-and-channels-hold-a-theme-or-the-base),
[D-28](artifacts/change-decision-log.md#d-28-a-failing-for_term-raises)).

**Width belongs to the destination.** A terminal is measured; anything else gets `None`,
which means no wrapping. A horizontal rule with no width falls back to 80
([D-11](artifacts/change-decision-log.md#d-11-width-is-per-destination-and-none-means-no-wrapping)).

**Suspension bypass is private.** Only the display channel prints through the task display, so
only it carries a bypass flag. `SuspendOutput` is a context manager exposing two bypass
channels ([D-12](artifacts/change-decision-log.md#d-12-suspension-bypass-is-private-to-the-tty-channel)).

The contracts below are the ones two parts must agree on. Each is pinned in the cited
decision; the shapes are repeated here so the plan reads on its own.

The two terminal types:

```python
@dataclass(frozen=True, slots=True)
class Term:
    ostream: TextIO
    color_support: ColorSupport = field(default=ColorSupport.NONE, kw_only=True)
    ostream_is_tty: bool = field(default=False, kw_only=True)
    is_unicode: bool = field(default=False, kw_only=True)

@dataclass(frozen=True, slots=True)
class InteractiveTerm(Term):
    istream: TextIO
    istream_is_tty: bool = field(default=False, kw_only=True)   # isatty
    is_same_device: bool = field(default=False, kw_only=True)       # ostream and istream are one file

    @property
    def is_tty(self) -> bool:            # ostream_is_tty and istream_is_tty and is_same_device
    @property
    def can_run_widgets(self) -> bool:   # is_tty and color_support >= ANSI
```

The terminal functions. Only `get_tty` and the resolver know the environment:

```python
def get_tty(*, color_support=None) -> InteractiveTerm | None      # /dev/tty; None if absent or split; colour from the resolver
def get_term_from_stream(ostream, /, *, color_support=ColorSupport.NONE, is_unicode=None) -> Term
def get_interactive_term_from_streams(ostream, istream, /, *, color_support=ColorSupport.NONE, is_unicode=None) -> InteractiveTerm
def query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None   # uncached, may raise

class _TermSupport(NamedTuple):
    color_support: ColorSupport
    is_unicode: bool | None            # True when forced; None means detect from the stream
def _resolve_term_support(color_support, ostream, /) -> _TermSupport   # private: the table below; callers: get_tty, the io state
```

`is_unicode=None` on a constructor means "detect from the stream's encoding", as today;
a caller who knows better states it. For the resolver, `YUIO_FORCE_FULL_TERM_SUPPORT`
wins first: when it is set, the answer is `ANSI_TRUE` and unicode, whatever the flag,
because it exists to record docs demos on the process's own terminals. Otherwise
`color_support=None` resolves from the environment:
`NO_COLOR` or `FORCE_NO_COLOR` gives none, then `FORCE_COLOR` gives at least ANSI, then
TERM and COLORTERM decide, raised to `ANSI_TRUE` under Windows VT. An explicit value is
applied by this table, where "detected" is the TERM and COLORTERM step:

| `color_support` | output is a tty | output is not a tty |
| --- | --- | --- |
| `None` | environment, as above | `NONE` |
| `True` | `max(ANSI, detected)` | `max(ANSI, detected)` |
| `False` | `NONE` | `NONE` |
| a `ColorSupport` | as given | as given |

The table is the resolver's. `get_term_from_stream` and `get_interactive_term_from_streams`
take a `ColorSupport` or a `bool` and never call it: `True` is `ANSI`, `False` is `NONE`,
a level is as given, and the default is `NONE`, because TERM describes the controlling
terminal, not a stream someone handed us, and `NO_COLOR` and `FORCE_COLOR` describe the
process, whose terminals are the io state's to build. The interactive one also computes
`is_same_device`. The "detected" step is `_detect_color_support_from_env`, which answers
for CI first and reads TERM and COLORTERM otherwise; it and the six variables are read
by `_resolve_term_support` alone, which has two callers: `get_tty`, for the device it
opens, and the io state, for the unwrapped stderr and stdout. Nothing else asks term to
read the environment, and no argument on a constructor can. `YUIO_FORCE_FULL_TERM_SUPPORT`
therefore no longer touches a terminal built over an arbitrary stream.

How a colour level is decided, for every caller:

```mermaid
flowchart TD
    Q{"Who asks?"}
    Q -->|"get_term_from_stream, get_interactive_term_from_streams"| C1{"color_support"}
    C1 -->|"a ColorSupport"| AsGiven["as given"]
    C1 -->|"True"| ANSI["ANSI"]
    C1 -->|"False or default"| NONE1["NONE"]
    Q -->|"get_tty for its device; the io state for orig_stderr / orig_stdout"| R["_resolve_term_support(flag, ostream)"]
    R --> Y{"YUIO_FORCE_FULL_TERM_SUPPORT set?"}
    Y -->|"yes"| Full["ANSI_TRUE and unicode, whatever the flag"]
    Y -->|"no"| F{"flag"}
    F -->|"a ColorSupport"| AsGiven2["as given"]
    F -->|"False"| NONE2["NONE"]
    F -->|"True"| Max["max(ANSI, detected)"]
    F -->|"None"| E1{"NO_COLOR or FORCE_NO_COLOR set?"}
    E1 -->|"yes"| NONE3["NONE"]
    E1 -->|"no"| E2{"FORCE_COLOR set?"}
    E2 -->|"yes"| Max
    E2 -->|"no"| T{"ostream is a tty?"}
    T -->|"yes"| Det["detected"]
    T -->|"no"| NONE4["NONE"]
    Det --> D1{"in CI?"}
    D1 -->|"yes"| CI["detect_ci_color_support()"]
    D1 -->|"no"| TC["TERM and COLORTERM, raised to ANSI_TRUE under Windows VT"]
    AsGiven & ANSI & NONE1 & AsGiven2 & NONE2 & Max & NONE3 & NONE4 & CI & TC --> Level["the level, on the Term; unicode detected from the stream"]
```

The flag on the left branch is what `setup(color=...)` received, from `yuio.app`'s
pre-scan of `--color` or from a direct call, or `None`; `MISSING` keeps the previous
value. The right branch never touches the environment, and the left branch is reached
only through the resolver's two callers.

The module never reads `sys.stderr` or `sys.stdout`. The process's terminals are the io
state's: it reads the unwrapped streams, resolves their colour through the resolver with
the flag, and builds them with `get_interactive_term_from_streams`. It is the only reader
and the only writer of those two globals, so the stdio wrap needs no coordination, and
the one public "terminal Yuio prints to" is `yuio.io.get_term()`.

The io state, its accessor and `setup`:

```python
@dataclass
class _IoState:
    stderr_term: InteractiveTerm            # over orig_stderr() and sys.stdin; level from the resolver with the flag
    stdout_term: InteractiveTerm            # over orig_stdout() and sys.stdin; same
    color: ColorSupport | bool | None       # the flag as given
    interactive: bool | None                # None = detect
    theme: Theme                            # base theme
    stderr_channel: MessageChannelBase
    stdout_channel: MessageChannelBase
    bypass_stderr: MessageChannelBase       # a display channel with the bypass flag, or the same object
    bypass_stdout: MessageChannelBase
    display: _Display | None = None          # the task display, built lazily or by setup
    # lazy: terminal palette, prompt state, and the adaptation push below

    def _adapt_themes(self) -> None: ...            # once; pushes the two adapted themes into the four channels

_STATE: _IoState | None = None                # with _IO_LOCK and _CURRENT_TASK, the module's only state

def _state() -> _IoState               # the universal accessor: builds with defaults on first need; never adapts
def _configure(*, theme, color, interactive) -> _IoState   # builds or reconfigures; runs the push, which reconfigures the display
def get_term() -> InteractiveTerm      # public: _state().stderr_term, the terminal Yuio prints to
def setup(*, theme=None, color=MISSING, interactive=MISSING, wrap_stdio=True) -> None
    # _configure(...), then build the display if absent, wrap when asked, ensure background updates
```

The state builds its terminals over `orig_stderr()` and `orig_stdout()`, each paired
with `sys.stdin`:

```python
support = yuio.term._resolve_term_support(flag, ostream)
term = yuio.term.get_interactive_term_from_streams(ostream, sys.stdin, color_support=support.color_support,
                                                   is_unicode=support.is_unicode)
```

where the flag is what `setup(color=...)` received or `None`. When the flag changes,
`_configure` re-resolves colour over the same two streams, so a channel's kind, decided
once from device facts, never changes.

What flows between the modules, and in which direction, from `App.run` to the first
message. Every call into `yuio.term` carries a stream or a flag and every return carries
a fact; `yuio.term` reads the environment and `/dev/tty` and never `sys.stdout` or
`sys.stderr`; `yuio.io` reads and replaces those two and never reads the environment:

```mermaid
sequenceDiagram
    participant app as yuio.app
    participant io as yuio.io (state, push, display)
    participant term as yuio.term
    participant env as environment, /dev/tty
    participant theme as Theme
    participant std as sys.stdout / sys.stderr

    Note over app: _prescan(args) reads --color and --interactive
    app->>io: setup(theme, color, interactive, wrap_stdio=True)
    io->>std: read orig_stderr(), orig_stdout(), sys.stdin (unwrapped)
    loop stderr, then stdout
        io->>term: _resolve_term_support(flag, ostream)
        term->>env: YUIO_FORCE_FULL_TERM_SUPPORT, NO_COLOR, FORCE_NO_COLOR, FORCE_COLOR, TERM, COLORTERM
        term-->>io: level, and unicode if forced
        io->>term: get_interactive_term_from_streams(ostream, sys.stdin, level, is_unicode)
        term-->>io: InteractiveTerm (device facts only)
    end
    Note over io: the state holds both terminals, the flag and the base theme
    opt the push, under the io lock: inside setup() when setup is called, else on the first use of a default destination
        io->>term: get_tty(color_support=flag)
        term->>env: open /dev/tty and resolve its colour
        term-->>io: InteractiveTerm or None
        io->>term: query_terminal_palette(tty), once, only if stderr is that device
        term->>env: OSC 10/11/4 exchange
        term-->>io: TerminalPalette or None
        io->>theme: for_term(stderr_term, palette), and for_term(stdout_term, None) if a different device
        theme-->>io: adapted copies
        Note over io: write term and theme into the four channels, then reconfigure the display if it exists
    end
    opt wrap_stdio
        io->>std: wrap: replace sys.stdout and sys.stderr with writers into the display
    end
    Note over term,std: yuio.term never reads these two. A user who wants the terminal Yuio prints to calls yuio.io.get_term()
```

Precedence therefore reads: `YUIO_FORCE_FULL_TERM_SUPPORT`, then the flag, then
`NO_COLOR` or `FORCE_NO_COLOR`, then `FORCE_COLOR`, then TERM and COLORTERM, resolved
inside `yuio.term` once per call with nothing cached.

The one push that adapts themes. It takes the io lock itself, so its callers call it
bare. Every reader of the four channel fields outside the push goes through one of
four private accessors that run it first: `_stderr_channel()` and `_stdout_channel()`,
which back `yuio.io.stderr`, `yuio.io.stdout`, `get_theme()`, `Formatter` and
`Handler.emit`, and `_bypass_stderr_channel()` and `_bypass_stdout_channel()`, which
back the `SuspendOutput` properties and `_prompt_io`. `_display()` and `_configure` run
it too.
`_state()` never calls it, which is what keeps a user channel over a log file from
querying the terminal. The push ends by reconfiguring the display it finds, so a display
built re-entrantly during the first push, through a log handler reached from the palette
query's warning, starts on the base theme and is re-themed before the push returns:

```python
def _adapt_themes(self) -> None:
    with _IO_LOCK:
        if self._themes_adapted:
            return
        self._themes_adapted = True               # first, so a for_term that reaches get_theme() sees the base
        try:
            stderr_theme = self.theme.for_term(self.stderr_term, self.palette)
            same = yuio.term._same_device(self.stdout_term.ostream, self.stderr_term.ostream)
            stdout_theme = stderr_theme if same else self.theme.for_term(self.stdout_term, None)
        except BaseException:
            self._themes_adapted = False          # loud every time, like a raising constructor today
            raise
        for channel in (self.stderr_channel, self.bypass_stderr):
            channel.term = self.stderr_term       # term and theme back to back: one write apart
            channel._theme = stderr_theme
        for channel in (self.stdout_channel, self.bypass_stdout):
            channel.term = self.stdout_term
            channel._theme = stdout_theme
        if self.display is not None:
            self.display.reconfigure(self.stderr_term, stderr_theme)
```

The push is the one writer of a default channel's `term` and `_theme`. A message
formatted on another thread while `setup` runs reads the two without the lock and may
pair the new terminal with the previous theme for that one message; `setup` is not
atomic, as its docstring says today.

Worked example, on a terminal that answers OSC queries; "theme" is the base theme
adapted with the palette, "none" the base theme adapted without one:

| Invocation | Query runs | stderr channel | stdout channel | forced prompt on `/dev/tty` |
| --- | --- | --- | --- | --- |
| `prog` | yes | theme | theme | theme |
| `prog >out` | yes | theme | none | theme |
| `prog 2>log` | no | none | none | none |

Reloading the task display after `setup` changes a setting; the state supplies the
same pair it pushed into the channels:

```python
def _Display.reconfigure(self, term: InteractiveTerm, theme: Theme) -> None:
    with _IO_LOCK:
        self._clear_tasks()                 # 1. under the old term; the clear is gated on its capability
        self._term = term                   # 2.
        self.theme = theme                  # 3.
        self.rc = RenderContext(term, theme)                 # 4.
        self.__dict__.pop("_update_rate_us", None)           # 5. cached tick rate
        self._update_tasks()                # 6.
```

The theme extension point:

```python
class Theme:
    def for_term(self, term: Term, palette: TerminalPalette | None, /) -> Self: ...
    def copy(self) -> Self: ...

class MyTheme(yuio.theme.DefaultTheme):
    def for_term(self, term, palette, /):
        theme = super().for_term(term, palette)    # always a copy; mutate freely
        if palette is None:
            return theme
        theme._set_color_if_not_overridden("dark_magenta_bg", ...)
        return theme

main.theme = MyTheme()
```

The channel constructors and the suspension API:

```python
MessageChannel(term: Term, *, theme=None, multiline=None, highlighted=None,
               max_depth=None, width=MISSING)
MessageChannel.from_stream(ostream, /, *, color_support=ColorSupport.NONE, **same_kwargs)
yuio.io.get_term() -> InteractiveTerm          # the terminal Yuio prints to, with the app's colour policy

with SuspendOutput() as o:
    o.stderr.info("bypasses the pause")
    o.stdout.info("so does this")
```

The pre-scan in `yuio.app`:

```python
def _prescan(args: list[str]) -> tuple[ColorSupport | bool | None, bool | None]
# App.run:
yuio.io.setup(theme=self.theme, color=color, interactive=interactive, wrap_stdio=True)
```


## Surface Delta

### S-1: `yuio.term.Term` — Re-scoped

**Target state.** `Term` describes the output side of a device: `ostream`,
`color_support`, `ostream_is_tty`, `is_unicode`, and the three `supports_colors*`
properties. `ostream_is_tty` is the plain `isatty` fact. It has no input stream, no
`is_tty`, no `can_run_widgets` and no `make_dummy`; `terminal_theme` leaves with S-4, two
units later.

**Behavior.** Changing. In CI, `ostream_is_tty` on a real terminal is now `True`. Channel
kinds and task drawing are unchanged because `yuio.io` applies the CI rule itself (S-15);
under `--interactive` inside CI on a real pty a prompt now runs as a widget. Settled by
the operator's decision 1; the corner is listed under Behavior Changes.

**Why.** Output-only consumers never touch the input side
([C-1](artifacts/current-state-findings.md#c-1-term-bundles-device-facts-duplex-streams-and-process-wide-policy)).

**Migration.** Code that read `term.istream` or `term.can_run_widgets` needs an
`InteractiveTerm` (S-2), or `yuio.io.get_term()` for the terminal Yuio prints to (S-41).

**Decision.** [D-1](artifacts/change-decision-log.md#d-1-term-split-shape),
[D-5](artifacts/change-decision-log.md#d-5-the-ci-rule-moves-to-where-tasks-are-drawn)

### S-2: `yuio.term.InteractiveTerm` — Added

**Target state.** `InteractiveTerm(Term)` adds `istream`, `istream_is_tty` and
`is_same_device`, three independent facts, and derives `is_tty` (both ends are terminals and
one device) and `can_run_widgets` from them. Its generated signature is
`(ostream, istream, *, color_support, ostream_is_tty, is_unicode, istream_is_tty, is_same_device)`.
Widgets, prompts, editors and child processes take it. Colour support and unicode describe
the output stream, and the docstring says so. On Python 3.10 the subclass re-declares
inherited slots; accepted.

**Behavior.** Preserving; a new name.

**Why.** Input-needing consumers get a type that guarantees an input stream.

**Depends on.** S-1.

**Decision.** [D-1](artifacts/change-decision-log.md#d-1-term-split-shape),
[D-25](artifacts/change-decision-log.md#trivial-decisions),
[D-37](artifacts/change-decision-log.md#d-37-one-device-is-a-stored-fact)

### S-3: `yuio.term.Term.make_dummy` — Removed

**Target state.** `Term.make_dummy` does not exist. A capability-only repr context is
`ReprContext.make_dummy`'s responsibility: it builds `Term(yuio.util.ClosedIO(), is_unicode=...)`
with the base theme and width 80.

**Behavior.** Changing for the removed name; `str()` of a colorized string renders as
today.

**Why.** Its only consumer is in `yuio.string`
([C-6](artifacts/current-state-findings.md#c-6-termmake_dummy-and-the-_closedio-input-substitute-exist-for-callers-that-never-read-input)).

**Depends on.** S-25.

**Decision.** [D-2](artifacts/change-decision-log.md#d-2-capability-only-repr-context)

### S-4: `yuio.term.Term.terminal_theme` — Removed

**Target state.** No field on any terminal type carries the controlling terminal's palette.
The io state queries it lazily for the primary destination (S-11), and a theme
receives it as the second argument of `for_term` (S-27).

**Behavior.** Changing. Reading `term.terminal_theme` raises `AttributeError`; a channel
over a tty that is not the controlling terminal gets no terminal palette; with stderr
redirected nothing is queried at all. Settled by the operator's decision 2.

**Why.** The value describes one device and was stamped on every term
([C-2](artifacts/current-state-findings.md#c-2-termterminal_theme-is-process-wide-controlling-terminal-state-stamped-on-every-term)).

**Migration.** A `DefaultTheme` subclass overrides `for_term` and reads its
`palette` argument (S-27).

**Decision.** [D-3](artifacts/change-decision-log.md#d-3-terminal-palette-leaves-term)

### S-5: `yuio.term.get_term_from_stream` — Re-scoped

**Target state.** `get_term_from_stream(ostream, /, *, color_support=ColorSupport.NONE, is_unicode=None)`
returns a `Term` over any output stream and nothing else; there is no interactive
overload, because `get_interactive_term_from_streams` (S-37) covers a pair.
`color_support` is `ColorSupport | bool`: a level is used as given, `True` is `ANSI`,
`False` is `NONE`, and the default is no colour, because the function knows nothing
about the stream's terminal. `is_unicode` is `None` to detect from the stream's
encoding, as today, or a stated fact. It never calls the resolver (S-36), so
`YUIO_FORCE_FULL_TERM_SUPPORT` no longer touches it. Its only side effect is, on
Windows, enabling VT processing for a console stream. It reads no command line and no
environment variable, and never queries the terminal for colours.
`allow_env_overrides` does not exist, and nothing replaces it: a caller who wants the
environment's answer for a stream is asking for process policy, which is the io
state's (S-11, S-41).

**Behavior.** Changing. A terminal a user builds over an arbitrary stream is plain unless
`color_support=` is given, even when the stream is a tty; a channel over a file no longer
reads `sys.argv`; `YUIO_FORCE_FULL_TERM_SUPPORT` no longer forces it. Settled by the
operator's decision 6, the constructor-family answer and the operator's note that the
variable is for default streams and the tty only.

**Why.** Policy belonged to a hidden global applied to every term
([C-3](artifacts/current-state-findings.md#c-3-building-any-term-scans-argv-and-env-and-a-tty-term-opens-and-queries-the-controlling-terminal),
[C-4](artifacts/current-state-findings.md#c-4-allow_env_overrides-only-matters-for-non-tty-streams---coloransi-true-colours-a-redirected-default-stream)).

**Depends on.** S-1, S-2.

**Migration.** Pass `color_support=` explicitly where `allow_env_overrides=True` was used.

**Decision.** [D-4](artifacts/change-decision-log.md#d-4-colour-policy-resolution),
[D-19](artifacts/change-decision-log.md#trivial-decisions),
[D-22](artifacts/change-decision-log.md#trivial-decisions),
[D-36](artifacts/change-decision-log.md#d-36-the-processs-terminals-belong-to-the-io-state)

### S-6: `yuio.term.get_tty` — Re-scoped

**Target state.** `get_tty(*, color_support=None) -> InteractiveTerm | None` returns the
controlling terminal as an interactive terminal, with the same `None` cases as today
(no handle, or the two handles are different devices), and resolves colour through
`_resolve_term_support` (S-36) with its `color_support` argument, `None` meaning the
environment, and takes the forced unicode from it.
`get_tty_ostream` and `get_tty_istream` are unchanged.

**Behavior.** Changing. A bare `get_tty()` still honours `NO_COLOR` and `FORCE_COLOR` but
no longer sees `--color`; the flag reaches it only as an argument. Settled by the
operator's decision 6.

**Why.** The forced question channel needs `can_run_widgets` with the app's colour policy
([C-30](artifacts/current-state-findings.md#c-30-the-forced-question-channel-prefers-the-controlling-tty-and-job-control-tests-depend-on-it)).

**Depends on.** S-2.

**Migration.** Pass `color_support=` where the app's policy is wanted.

**Decision.** [D-1](artifacts/change-decision-log.md#d-1-term-split-shape),
[D-4](artifacts/change-decision-log.md#d-4-colour-policy-resolution),
[D-21](artifacts/change-decision-log.md#trivial-decisions)

### S-7: `yuio.term.query_terminal_palette` — Added

**Target state.** `query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None`
asks the given terminal for its colours over OSC and returns them, or `None` when the
device cannot answer: the two ends are not one terminal, OSC queries disabled, Windows
without VT, either end not in the foreground, or the canonical standard input not a
terminal. It caches nothing, logs nothing, may raise, and writes escape sequences to the
terminal, which its docstring says so a caller asks once rather than per message. It is
public: `TerminalPalette` is a public type and this is the one way to obtain one outside a
theme. `yuio.io` uses it for the primary destination, at a predictable time: inside
`setup()` whenever `setup` is called, because `_configure` runs the push and the push
reads the palette; otherwise on the first use of a default destination. It never runs
from a user channel, and it runs again only when `setup(color=...)` changes the colour,
which clears the memo (S-11).

**Behavior.** Preserving; a new name carrying today's device guards.

**Why.** Splits "can this device tell me" from "should I ask", which is `yuio.io`'s
question ([C-3](artifacts/current-state-findings.md#c-3-building-any-term-scans-argv-and-env-and-a-tty-term-opens-and-queries-the-controlling-terminal)).

**Decision.** [D-3](artifacts/change-decision-log.md#d-3-terminal-palette-leaves-term)

### S-8: `yuio.term` policy globals and scanners — Removed

**Target state.** `yuio/term.py` has no colour policy, interactive policy or terminal
theme globals, and no argv scanning. Gone: `_COLOR_POLICY_PERFORMED`,
`_EXPLICIT_COLOR_SUPPORT`, `_COLOR_SUPPORT`, `_INTERACTIVE_POLICY_PERFORMED`,
`_EXPLICIT_INTERACTIVE`, `_TERMINAL_THEME_PERFORMED`, `_TERMINAL_THEME`, the four flag
constants, the two settings tables, `_prepare_color_policy`, `_explicit_interactive`,
`_prepare_terminal_theme`, `_interrogate_terminal`, the two `_detect_explicit_*`
scanners and the two `_parse_*_setting` helpers. The palette globals and the two
palette functions leave with S-4 and S-7 in Unit 5; the rest leaves in Unit 4. Colour
and interactive policy are the io state's responsibility (S-11); flag parsing is
`yuio.app`'s (S-9). What remains: the lock, the tty handles and their flag, the VT
state, `_IN_CI`, the canonical streams, `_detect_color_support_from_env`, and
today's `_resolve_color_support` reshaped into `_resolve_term_support(color_support,
ostream)` as the one owner of the colour table and the only reader of the colour
environment variables (`NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR`, TERM, COLORTERM) and
`YUIO_FORCE_FULL_TERM_SUPPORT`, with two callers, `get_tty` and the io state, per call
with nothing cached (S-36).

**Behavior.** Changing, as S-5 and S-9 describe.

**Why.** Fourteen flat globals mixed three scopes and were read by name from two other
places ([C-8](artifacts/current-state-findings.md#c-8-yuioterm-keeps-fourteen-flat-globals-that-yuiodbg-and-the-test-fixtures-read-by-name)).

**Depends on.** S-9, S-11.

**Decision.** [D-4](artifacts/change-decision-log.md#d-4-colour-policy-resolution),
[D-8](artifacts/change-decision-log.md#d-8-argv-scanning-lives-in-yuioapp),
[D-20](artifacts/change-decision-log.md#trivial-decisions)

### S-9: `yuio.app._prescan` and the `setup` call in `App.run` — Moved

**Target state.** `yuio.app._prescan(args) -> (color, interactive)` holds the two scan
loops, the flag constants, the settings tables and the parse helpers formerly in
`yuio.term`, unchanged in what they accept. `App.run` scans the `args` it received and
calls `setup(theme=self.theme, color=color, interactive=interactive, wrap_stdio=True)`.
`_ColorOption` and `_InteractiveOption` validate, provide help and completions, and refer
to the constants in their own module. No other module reads `sys.argv`.

**Behavior.** Changing. A script using `yuio.io` without `yuio.app` no longer picks up
`--color` from its command line; `run(args=[...])` honours flags in `args`. Settled by the
operator: no argv scanning outside `yuio.app`.

**Why.** Two scanners kept in sync by a comment
([C-9](artifacts/current-state-findings.md#c-9-yuioapps---color-and---interactive-options-only-validate-yuioterm-scans-argv-on-its-own)).

**Depends on.** S-12.

**Migration.** A script that wants the flags without `yuio.app` parses them itself and
calls `setup(color=..., interactive=...)`.

**Decision.** [D-8](artifacts/change-decision-log.md#d-8-argv-scanning-lives-in-yuioapp)

### S-10: `yuio.app.App.theme` — Re-scoped

**Target state.** `App.theme: Theme | None` takes a theme instance. The value is passed to
`setup(theme=...)` on every run.

**Behavior.** Changing. `main.theme = MyTheme` (a class) no longer works;
`main.theme = MyTheme()` does.

**Why.** The constructor callable is gone (S-31).

**Depends on.** S-31.

**Migration.** Assign an instance.

**Decision.** [D-9](artifacts/change-decision-log.md#d-9-themes-adapt-through-for_term)

### S-11: `yuio.io._IoState`, `_state()` and `_configure()` — Added

**Target state.** A private dataclass holds the primary destination and the stdout
destination, built with `get_interactive_term_from_streams` over `orig_stderr()`,
`orig_stdout()` and `sys.stdin`, each with the level and the forced unicode
`_resolve_term_support` gives for the flag and that stream, the flag itself, the interactive setting, the base theme, the four default channels (stderr,
stdout and their bypass twins), the task display once it exists, and two lazy values
(terminal palette, prompt state), each read and written under the io lock, value
before flag. The palette query therefore happens inside `setup()` when `setup` is
called, since `_configure` runs the push, and otherwise on the first use of a default
destination; a program that calls `setup` first never sees the OSC exchange happen at a
later, arbitrary message. `_state()` is the universal accessor: it returns the state, building it with
default settings on first need, double-checked under `_IO_LOCK`, published last; it never
adapts themes. `_configure(*, theme, color, interactive)` builds or reconfigures it: it
builds the terms, or re-resolves their colour over the same streams when the flag
changed, sets the base theme (falling back to `DefaultTheme()` when loading raises, as
today), creates the four channels once with `_make_channel(term, stderr_term.ostream)`
and their bypass twins, clears the memos a changed setting invalidates, resets
`_themes_adapted` when `theme` or `color` changed, and runs `_adapt_themes()`, which
overwrites each channel's term and theme and reconfigures the display if one exists;
nothing else writes those, and a `setup` that changes neither leaves channels and
display as they are. A
channel's kind is decided once, because a colour change touches no device fact.
`_adapt_themes()` calls `for_term` for stderr and, when stdout is a different device, for
stdout, and assigns each channel's term and theme; it runs once, on the first use of a
default destination or of the display, or from `_configure`. Building the state never
builds the display, wraps stdio, opens the controlling terminal, queries it, starts the
refresh thread or installs a signal handler. The module globals `_OUTPUT`,
`_STDERR_CHANNEL`, `_STDOUT_CHANNEL` and `_PROMPT_STATE` do not exist (S-38).

**Behavior.** Preserving on its own; the observable changes are on its readers (S-13,
S-14).

**Why.** The defaults were inseparable from the task display
([C-15](artifacts/current-state-findings.md#c-15-building-a-channel-calling-get_theme-or-formatting-a-log-record-builds-the-output-layer-and-wraps-stdio)),
and the adapted themes, the display's theme and the channels' themes had three owners.

**Depends on.** S-2, S-36; S-7 for the palette read, which lands with Unit 5.

**Decision.** [D-6](artifacts/change-decision-log.md#d-6-the-io-state),
[D-10](artifacts/change-decision-log.md#d-10-the-state-adapts-once-and-channels-hold-a-theme-or-the-base),
[D-28](artifacts/change-decision-log.md#d-28-a-failing-for_term-raises)

### S-12: `yuio.io.setup` — Re-scoped

**Target state.** `setup(*, theme=None, color=MISSING, interactive=MISSING, wrap_stdio=True)`.
`color` and `interactive`: `MISSING` keeps the previous value or autodetects when none is
known; `None` sets autodetect; a value sets it. `theme=None` keeps the previous theme.
`setup` delegates to `_configure(...)`, which re-resolves the state and pushes the adapted
themes, and the push reconfigures the display if it exists; then it builds the display if absent, wraps
stdio when asked, and ensures background updates, as today. A reference someone kept to
`yuio.io.stderr` sees the new terminal and theme on its next message, because the state
updates its channel objects in place. A message formatted concurrently may pair the new
terminal with the previous theme once; `setup` is not atomic, as today.

**Behavior.** Changing. Two new knobs; colour and interactivity can change after first
use. Settled by the operator's answer recorded in D-7.

**Why.** `App.run` must be able to apply flags after a message was printed at import
time.

**Depends on.** S-11.

**Decision.** [D-7](artifacts/change-decision-log.md#d-7-setup-re-applies-configuration-on-every-call)

### S-13: `yuio.io.stderr` and `yuio.io.stdout` — Re-scoped

**Target state.** The two module attributes are the private accessors `_stderr_channel()`
and `_stdout_channel()`, which return the state's channels after `state._adapt_themes()`,
so the first access adapts the theme for the default destinations and may query the
controlling terminal. `get_theme()`, `_prompt_io`, `Formatter`, `Handler.emit` and the
`SuspendOutput` properties reach the channels the same way, so the first thing a
program does through `yuio.io`, whatever it is, renders with the adapted theme. Reading
them builds the state, never the task display.

**Behavior.** Changing for side effects: touching `yuio.io.stderr` no longer wraps the
standard streams. Settled by the operator's decision 7.

**Why.** [C-21](artifacts/current-state-findings.md#c-21-yuiodbg-reads-private-yuioterm-globals-builds-the-output-layer-and-loses-a-whole-section-on-error),
[C-31](artifacts/current-state-findings.md#c-31-raw-widget-drivers-take-yuioiostderrterm-and-gate-on-can_run_widgets).

**Depends on.** S-11.

**Decision.** [D-6](artifacts/change-decision-log.md#d-6-the-io-state),
[D-10](artifacts/change-decision-log.md#d-10-the-state-adapts-once-and-channels-hold-a-theme-or-the-base)

### S-14: `yuio.io.get_theme` — Re-scoped

**Target state.** `get_theme()` returns the stderr channel's theme after `state._adapt_themes()`:
the base theme adapted for the primary destination, computed once. While the first push
is running, the stderr channel has no theme of its own yet, so a re-entrant call returns
the base theme; during a reconfigure it returns the previous adapted theme. It never
builds the task display or wraps stdio.

**Behavior.** Changing for side effects only; the returned theme renders as today.
Settled by the operator's decision 7.

**Why.** [C-15](artifacts/current-state-findings.md#c-15-building-a-channel-calling-get_theme-or-formatting-a-log-record-builds-the-output-layer-and-wraps-stdio).

**Depends on.** S-11, S-27.

**Decision.** [D-6](artifacts/change-decision-log.md#d-6-the-io-state),
[D-9](artifacts/change-decision-log.md#d-9-themes-adapt-through-for_term),
[D-10](artifacts/change-decision-log.md#d-10-the-state-adapts-once-and-channels-hold-a-theme-or-the-base)

### S-15: `yuio.io._Display` — Re-scoped

**Target state.** `_Display(term, theme)` owns the task display and the stdio wrap state,
and nothing else. It lives on the state as `state.display`, built by `_display()` when
something first prints through a display channel, or by `setup`, from the state's primary
terminal and the stderr theme the state pushed. `_display()` takes the lock, runs the
push, and only then tests whether a display exists, because the push can build one
re-entrantly through a log handler; an absence check taken before the push would
publish a second display, which is the defect C-14 records today. `wrap_streams()` and `restore_streams()`
are its methods, with the two original streams as its attributes; `stop()` restores
them. `reconfigure(term, theme)` follows the six-step sequence in Target State: clear the
tasks under the old terminal, swap terminal, theme and render context, drop the cached
tick rate, redraw. It does not touch the suspension counter, the queued lines, the task
tree, the background thread, the wrap state or a running widget. Its `print` takes one
`bypass_suspension` flag, which the display channel passes (S-21), and that is all it
knows of the bypass. It knows no channel;
`set_theme` does not exist. `_make_channel` and `_should_draw_interactive_tasks` apply
"not in CI" explicitly.

**Behavior.** Preserving. The same inputs give the same channel kinds and the same draw
decision.

**Why.** [C-5](artifacts/current-state-findings.md#c-5-the-tty-flags-bake-in-and-not-in-ci-and-two-decisions-rely-on-it),
[C-10](artifacts/current-state-findings.md#c-10-_build_output-resolves-stderr-first-shares-one-theme-and-decides-channel-kinds-from-the-baked-tty-flag),
[C-14](artifacts/current-state-findings.md#c-14-_build_output-is-re-entrant-through-a-theme-constructor-or-the-logging-handler-and-publishes-a-second-output-layer).

**Depends on.** S-11.

**Decision.** [D-5](artifacts/change-decision-log.md#d-5-the-ci-rule-moves-to-where-tasks-are-drawn),
[D-7](artifacts/change-decision-log.md#d-7-setup-re-applies-configuration-on-every-call),
[D-40](artifacts/change-decision-log.md#d-40-the-wrap-state-belongs-to-the-display)

### S-16: `yuio.io.interactive` and `_detect_prompt_state` — Re-scoped

**Target state.** `_detect_prompt_state` reads the explicit interactive setting from the
state and the three stream facts from the state's primary terminal: input not a
terminal is `not istream_is_tty`, output not a terminal is `not ostream_is_tty`, split
device is `not is_tty`. The cached prompt state lives on the state, is read and written
under the io lock, and is cleared when `setup` changes the setting; the lock replaces
today's lock-free memo because its inputs can now change after first use. The order of
checks and the answers are unchanged.

**Behavior.** Preserving.

**Why.** [C-22](artifacts/current-state-findings.md#c-22-_prompt_state-and-detect_ci-memoise-without-a-lock-assuming-stable-inputs).

**Depends on.** S-11.

**Decision.** [D-18](artifacts/change-decision-log.md#trivial-decisions)

### S-17: `yuio.io.MessageChannelBase` — Re-scoped

**Target state.** `MessageChannelBase(term, *, theme=None)` holds `enabled`, a plain
`term` attribute and a theme or `None`. Its `theme` property returns its own theme when
it has one and the state's base theme otherwise, so a channel built with no theme still
depends on the io state for its default; only the display side effects are gone.
`make_repr_context()` is the one place a
channel builds a rendering context, from its own terminal, theme and width rule, and
every message method calls it; a subclass that wants a narrower context overrides it.
The message methods and `raw()` take no `ctx=`: a channel formats for its own
destination and nothing else. The `_make_ctx` hook does not exist. No channel adapts a
theme: the state pushes adapted themes into its own four channels, an explicit `theme=`
is final, and every other channel uses the base theme. `raw()` has no
`ignore_suspended`; the hook is `_print(msg, ctx)` and reads `ctx.term`.

**Behavior.** Changing. `raw(ignore_suspended=...)` and `info(..., ctx=...)` raise
`TypeError`. Settled by the operator's decision 5 and the context-removal answer.

**Why.** [C-17](artifacts/current-state-findings.md#c-17-ignore_suspended-threads-through-six-layers-but-only-_ttychannel-acts-on-it),
[C-26](artifacts/current-state-findings.md#c-26-a-messagechannel-reads-selfterm-twice-per-message-with-no-synchronisation);
the `ctx=` parameter predates channels that own a destination, and only the module-level
`raw()` forwards it.

**Depends on.** S-27.

**Migration.** Use `SuspendOutput().stderr` to print past a pause. To format for one
destination and print on another, build the channel with the settings you want, or
override `make_repr_context`.

**Decision.** [D-10](artifacts/change-decision-log.md#d-10-the-state-adapts-once-and-channels-hold-a-theme-or-the-base),
[D-12](artifacts/change-decision-log.md#d-12-suspension-bypass-is-private-to-the-tty-channel),
[D-42](artifacts/change-decision-log.md#d-42-a-channel-builds-its-own-rendering-context)

### S-18: `yuio.io.raw` (module function) — Re-scoped

**Target state.** `raw()` has neither `ignore_suspended` nor `ctx`; everything else is as
today.

**Behavior.** Changing; either keyword raises `TypeError`.

**Why.** Same as S-17.

**Depends on.** S-17.

**Decision.** [D-12](artifacts/change-decision-log.md#d-12-suspension-bypass-is-private-to-the-tty-channel),
[D-42](artifacts/change-decision-log.md#d-42-a-channel-builds-its-own-rendering-context)

### S-19: `yuio.io.MessageChannel` — Re-scoped

**Target state.** `MessageChannel(term: Term, *, theme=None, multiline=None,
highlighted=None, max_depth=None, width=MISSING)`. `theme` is used as given and is final;
with none, the state's base theme applies. `width=MISSING` measures a terminal and
leaves a non-terminal unwrapped; `None` disables wrapping; an `int` pins it. It does not
accept a raw stream and has no `ignore_suspended`.

**Behavior.** Changing. `MessageChannel(stream)` raises `TypeError`; a channel built with
an explicit theme is no longer adapted for its terminal.

**Why.** [C-4](artifacts/current-state-findings.md#c-4-allow_env_overrides-only-matters-for-non-tty-streams---coloransi-true-colours-a-redirected-default-stream);
the operator's constructor decision.

**Depends on.** S-17, S-25.

**Migration.** `MessageChannel.from_stream(stream)`; to adapt a theme for a custom
terminal, pass `theme=my_theme.for_term(term, yuio.term.query_terminal_palette(term))`.

**Decision.** [D-10](artifacts/change-decision-log.md#d-10-the-state-adapts-once-and-channels-hold-a-theme-or-the-base),
[D-13](artifacts/change-decision-log.md#d-13-messagechannel-takes-a-term-and-offers-from_stream)

### S-20: `yuio.io.MessageChannel.from_stream` — Added

**Target state.** `MessageChannel.from_stream(ostream, /, *, color_support=ColorSupport.NONE, **kwargs)`
builds a `Term` with `get_term_from_stream` and returns a channel over it, plain unless
told otherwise. The keyword arguments are those of the constructor.

**Behavior.** Preserving; a new name.

**Why.** The one-call replacement for a channel over a raw stream, with an explicit
colour override where the cookbook used `allow_env_overrides`.

**Depends on.** S-5, S-19.

**Decision.** [D-13](artifacts/change-decision-log.md#d-13-messagechannel-takes-a-term-and-offers-from_stream),
[D-34](artifacts/change-decision-log.md#trivial-decisions)

### S-21: `yuio.io._DisplayChannel` (was `_TtyChannel`) — Re-scoped

**Target state.** `_DisplayChannel(term, *, bypass_suspension=False, **kwargs)`, renamed
from `_TtyChannel` because printing through the display is what sets it apart, is the only
channel with a bypass flag; its `_print` passes the flag to `state.display.print` and
reads `ctx.term`. The state holds two of them with the flag set, as the bypass twins of
its default channels, when those are display channels; otherwise the twin is the same
object.

**Behavior.** Preserving.

**Why.** The one channel that prints through the task display.

**Depends on.** S-17.

**Decision.** [D-12](artifacts/change-decision-log.md#d-12-suspension-bypass-is-private-to-the-tty-channel)

### S-22: `yuio.io.SuspendOutput` — Re-scoped

**Target state.** `SuspendOutput` is a context manager and not a channel. It suspends the
task display on construction, exposes `stderr` and `stdout`, which are the state's two
bypass channels, has an idempotent `resume()` taken under the io lock, and resumes on
exit.

**Behavior.** Changing. `with SuspendOutput() as o: o.info(...)` becomes
`o.stderr.info(...)`. Settled by the operator's `o.stderr` answer.

**Why.** [C-18](artifacts/current-state-findings.md#c-18-suspendoutput-is-a-channel-bound-to-stderr-with-an-unguarded-resume-flag).

**Depends on.** S-11, S-15.

**Migration.** Call the printing methods on `o.stderr` or `o.stdout`.

**Decision.** [D-12](artifacts/change-decision-log.md#d-12-suspension-bypass-is-private-to-the-tty-channel)

### S-23: `yuio.io._prompt_io` and `_PromptIo` — Added

**Target state.** `_prompt_io(prompt_state)` takes the prompt state the caller already
decided on, runs the push, and returns a private record with the channel a prompt and
its notices go through (bypassing a pause) and the `InteractiveTerm` the answer is read
from. Under a forced
state it prefers the controlling terminal built with the app's colour policy, one
`_DisplayChannel` per question carrying the stderr channel's theme, which is the
adapted theme that channel renders with today; otherwise the state's stderr bypass
channel and the primary terminal. The sketch in D-12 names its parameter `prompt_state`
and the io state `io_state`, so the two cannot be confused. `ask`, `wait_for_user`, `edit`, `shell`, `_wait_for_foreground`, `_readline`
and `_getpass` take their device from it. `_question_channel` does not exist.

**Behavior.** Preserving, including the preference for the controlling terminal
([C-30](artifacts/current-state-findings.md#c-30-the-forced-question-channel-prefers-the-controlling-tty-and-job-control-tests-depend-on-it)).

**Why.** `MessageChannelBase.term` is a `Term`; prompts need the input side.

**Depends on.** S-2, S-11, S-21.

**Decision.** [D-12](artifacts/change-decision-log.md#d-12-suspension-bypass-is-private-to-the-tty-channel),
[D-31](artifacts/change-decision-log.md#trivial-decisions),
[D-32](artifacts/change-decision-log.md#trivial-decisions)

### S-24: `yuio.io._make_repr_context` — Removed

**Target state.** The module function does not exist. Building a rendering context is
`MessageChannelBase.make_repr_context`'s responsibility: it constructs a `ReprContext`
from the channel's terminal and theme, with `width=MISSING` measuring a terminal with
fallback 80 and giving `None` to anything else, while `None` and an `int` pass through.
`MessageChannel.make_repr_context` adds its `multiline`, `highlighted`, `max_depth` and
`width` settings; `_LogTaskChannel.make_repr_context` narrows the width by the tree
indent; `Formatter` calls the stderr channel's. Nothing in it reads the display.

**Behavior.** Changing for width at non-terminal destinations (S-25) and for side effects
(S-13).

**Why.** [C-15](artifacts/current-state-findings.md#c-15-building-a-channel-calling-get_theme-or-formatting-a-log-record-builds-the-output-layer-and-wraps-stdio),
[C-16](artifacts/current-state-findings.md#c-16-width-is-chosen-on-three-paths-always-resolves-to-an-int-and-about-ten-sites-do-arithmetic-on-it);
a channel has everything the function needed.

**Depends on.** S-17, S-25.

**Decision.** [D-11](artifacts/change-decision-log.md#d-11-width-is-per-destination-and-none-means-no-wrapping),
[D-42](artifacts/change-decision-log.md#d-42-a-channel-builds-its-own-rendering-context)

### S-25: `yuio.string.ReprContext.width` — Re-scoped

**Target state.** `width: int | None`; `None` means no wrapping. `with_settings`, `str`
and the wrapper classes distinguish "not given" (`MISSING`) from "unlimited" (`None`).
`Wrap`, `Indent`, `Md`, `Rst`, the CLI help renderer, the log pane and `yuio.doc`
follow the per-site rules in D-11; `Hr` uses 80 when unlimited; `ColorizedString.wrap`
accepts `None`. Every public `width` parameter that can inherit a width and defaults to
`None` today defaults to `MISSING` instead, so that `None` can mean unlimited everywhere:
`with_settings`, `str`, `repr`, `convert`, `Wrap`, `Md`, `Rst`, `Hr`, `MessageChannel`
and `RenderContext.make_repr_context`. `ReprContext.__init__` keeps `None`, because a
bare context has nothing to inherit from, so "not given" and "unlimited" coincide there.
`RenderContext.frame` keeps its `width`, which is a drawing-region size, not a wrap
width. The four wrappers resolve their own width as `ctx.width if self._width is MISSING
else self._width`; the `or` idiom they use today cannot tell `MISSING` from `None`,
since both are false, and the two `__rich_repr__` sentinels on `Wrap` and `Hr` become
`MISSING`. The CLI help renderer treats an unlimited width as 80 before its arithmetic,
like `Hr`, so `prog --help | less` keeps the shape it has today; the operator keeps the
clamp because long help lines on a wide screen are hard to use. The usage hint printed
with a parse error does its own `width - 2` arithmetic only when the width is not
`None`, so it stays correct if the clamp is ever removed; today it renders its option
help through a nested `_CliFormatter` over the same context, whose constructor applies
the clamp, so the whole message wraps as it does today.

**Behavior.** Changing. A message printed to a file or pipe is not wrapped; a horizontal
rule there is 80 wide; a terminal channel whose size cannot be measured wraps at 80. An
explicit `width=None` on the wrappers and on `MessageChannel`, which today means
"inherit", now means "unlimited". Piped `--help` is unchanged. Settled by the operator's
`fallback_width` decision; the help rule follows argparse's convention.

**Why.** [C-16](artifacts/current-state-findings.md#c-16-width-is-chosen-on-three-paths-always-resolves-to-an-int-and-about-ten-sites-do-arithmetic-on-it).

**Decision.** [D-11](artifacts/change-decision-log.md#d-11-width-is-per-destination-and-none-means-no-wrapping)

### S-26: `yuio.theme.Theme.fallback_width` — Removed

**Target state.** No theme attribute names a width, and the theme JSON schema has no
`fallback_width`. Width is the destination's responsibility (S-24, S-25); widgets use a
constant 80 by 24 when a terminal cannot be measured.

**Behavior.** Changing, as S-25.

**Why.** A wrap width is not a colour decision; the operator called it YAGNI.

**Depends on.** S-25.

**Migration.** Pass `width=` to the channel.

**Decision.** [D-11](artifacts/change-decision-log.md#d-11-width-is-per-destination-and-none-means-no-wrapping)

### S-27: `yuio.theme.Theme.for_term` — Added

**Target state.** `Theme.for_term(term, palette, /) -> Self` returns the theme to
use for one destination and always returns a copy; the base implementation returns
`self.copy()`. The metaclass wraps a class's own `for_term` so
`_set_color_if_not_overridden` inside it records that class, and stamps the returned
object with the caller's class. An override gets its copy from `super().for_term(...)`
and mutates it freely; the theme `for_term` was called on is never touched. Only the io
state calls it, in one push, and assigns the result into its four default channels.

**Behavior.** Preserving; a new name.

**Why.** The extension point that replaces reading `term.terminal_theme` in a constructor
([C-28](artifacts/current-state-findings.md#c-28-docs-examples-and-the-bundled-agent-skill-document-the-apis-being-removed)).

**Depends on.** S-1, S-28.

**Decision.** [D-9](artifacts/change-decision-log.md#d-9-themes-adapt-through-for_term)

### S-28: `yuio.theme.Theme.copy` — Added

**Target state.** `Theme.copy() -> Self` returns an instance with its own copies of the
three colour and decoration tables (275, 75 and 74 entries in the default theme, about
four microseconds), the same `__expected_source`, and the same colour cache and colour
tree objects as its source. The share is safe because the tables are equal at copy time
and every mutator invalidates by replacement: `self.__color_cache = {}` instead of
`.clear()` at the three sites in `yuio/theme.py` (lines 1000, 1020 and 1195 today), and
the tree is already popped from the instance. A mutation on one side therefore leaves
the other side's cache intact. A colour tree already computed on the source is a cached
property in its instance dictionary, and `copy()` carries it across the same way.

**Behavior.** Preserving; a new name.

**Why.** `for_term` always returns a copy so an override can mutate freely; sharing the
caches costs nothing and needs no flag or hook. The base theme stays shared and unchanged
([C-12](artifacts/current-state-findings.md#c-12-theme-override-tracking-works-only-inside-a-metaclass-wrapped-__init__-theme-has-no-copy)).

**Decision.** [D-9](artifacts/change-decision-log.md#d-9-themes-adapt-through-for_term)

### S-29: `yuio.theme.DefaultTheme` — Re-scoped

**Target state.** `DefaultTheme()` takes no arguments. Terminal adaptation happens in
`for_term`: with no terminal palette it returns the copy untouched; otherwise the copy
with the `term/*` colours set when the term supports true colour, and the low-priority
colours computed from lightness as today.

**Behavior.** Changing for the constructor; the rendered colours for the same inputs are
unchanged, as pinned by the four tests in
[C-11](artifacts/current-state-findings.md#c-11-defaulttheme__init__-reads-two-term-fields-and-four-tests-pin-the-resulting-colours).

**Why.** Adaptation belongs to the destination, not to construction.

**Depends on.** S-27, S-28.

**Migration.** `DefaultTheme()` instead of `DefaultTheme(term)`; override `for_term`
instead of `__init__` to read the terminal palette.

**Decision.** [D-9](artifacts/change-decision-log.md#d-9-themes-adapt-through-for_term)

### S-30: `yuio.theme.load` — Re-scoped

**Target state.** `load() -> Theme` takes no arguments and returns the base theme: a
`DefaultTheme()` or the JSON theme from `YUIO_THEME_PATH`. Adapting it is the caller's
job through `for_term`.

**Behavior.** Changing for the signature.

**Why.** Loading needed a terminal only because construction adapted.

**Depends on.** S-29.

**Decision.** [D-9](artifacts/change-decision-log.md#d-9-themes-adapt-through-for_term)

### S-31: The theme constructor callable — Removed

**Target state.** No API accepts `Callable[[Term], Theme]`. `setup(theme=)`, `App.theme`
and the app's theme fields take a `Theme` instance. Adaptation is `Theme.for_term`'s
responsibility.

**Behavior.** Changing. Passing a class or callable is a type error.

**Why.** [C-13](artifacts/current-state-findings.md#c-13-the-theme-constructor-callable-type-is-duplicated-eight-times-and-always-bound-to-stderrs-term),
[C-14](artifacts/current-state-findings.md#c-14-_build_output-is-re-entrant-through-a-theme-constructor-or-the-logging-handler-and-publishes-a-second-output-layer).

**Depends on.** S-27.

**Migration.** `setup(theme=MyTheme())`.

**Decision.** [D-9](artifacts/change-decision-log.md#d-9-themes-adapt-through-for_term)

### S-32: `yuio.widget.RenderContext` and `Widget.run` — Re-scoped

**Target state.** `RenderContext(term: Term, theme)` needs only the output side; its
`prepare` falls back to 80 by 24 and its `make_repr_context` takes
`width: int | None | Missing`. `Widget.run(term: InteractiveTerm, theme)` requires the
input side. The three doctests build `InteractiveTerm(sys.stdout, sys.stdin)` directly,
with no colour, so the docs build does not read the environment.

**Behavior.** Changing for `Widget.run`'s parameter type.

**Why.** [C-1](artifacts/current-state-findings.md#c-1-term-bundles-device-facts-duplex-streams-and-process-wide-policy),
[C-16](artifacts/current-state-findings.md#c-16-width-is-chosen-on-three-paths-always-resolves-to-an-int-and-about-ten-sites-do-arithmetic-on-it).

**Depends on.** S-2, S-25.

**Decision.** [D-1](artifacts/change-decision-log.md#d-1-term-split-shape),
[D-11](artifacts/change-decision-log.md#d-11-width-is-per-destination-and-none-means-no-wrapping)

### S-33: `yuio.io.Formatter` and `yuio.io.Handler` — Re-scoped

**Target state.** `Formatter` builds its context with `_stderr_channel().make_repr_context()`;
`Handler.emit` prints through `_stderr_channel()`. Both go through the accessor that runs
the push, never through the state's field, so a log record that is the first thing a
program prints renders with the adapted theme. A log record follows the same term,
width, theme and pause rule as `yuio.io.stderr`. No `stream` parameter and no
`try`/`except` are added.
The `Formatter` half lands with Unit 1, whose removal of the module-level context builder
leaves `Formatter` no other caller; the `Handler.emit` half lands with Unit 6.

**Behavior.** Changing. When stderr is not the task terminal, a pause no longer delays
log records. Settled by the operator's decision 9.

**Why.** [C-20](artifacts/current-state-findings.md#c-20-logging-handler-and-formatter-are-hard-wired-to-the-global-output-term-and-theme).

**Depends on.** S-13, S-17.

**Decision.** [D-14](artifacts/change-decision-log.md#d-14-log-records-go-through-the-stderr-channel),
[D-23](artifacts/change-decision-log.md#trivial-decisions)

### S-35: `yuio.dbg._terminal` — Re-scoped

**Target state.** The terminal section resolves the io state once, inside one guard,
then reads it and the two public tty accessors in further guarded groups, so one failure
costs one line. It reports the colour level of each default destination beside the policy
value, the interactive setting, whether a terminal palette was found, and the tty handles.
Producing the report never builds the task display. The other collectors need no change.

**Behavior.** Changing for the report's content: tty lines show device facts in CI and the
colour lines show per-destination levels. Settled by the operator's decision 10.

**Why.** [C-21](artifacts/current-state-findings.md#c-21-yuiodbg-reads-private-yuioterm-globals-builds-the-output-layer-and-loses-a-whole-section-on-error).

**Depends on.** S-11.

**Decision.** [D-16](artifacts/change-decision-log.md#d-16-dbg-reads-the-state-and-survives-a-broken-io-layer)

### S-36: `yuio.term._resolve_term_support` — Re-scoped

**Target state.** `_resolve_term_support(color_support, ostream, /) -> _TermSupport` is
today's `_resolve_color_support` reshaped: it takes the flag as given, `None`, `True`,
`False` or a level, and the output stream, and returns a named pair, the colour level by
the table in Target State and `is_unicode`, which is `True` when
`YUIO_FORCE_FULL_TERM_SUPPORT` is set and `None` otherwise. When that variable is set the
level is `ANSI_TRUE` whatever the flag, as today. It reads `NO_COLOR`, `FORCE_NO_COLOR`,
`FORCE_COLOR`, TERM, COLORTERM and that variable per call with nothing cached. It is the
only code in the package that reads those six variables, and it has two callers:
`get_tty`, for the device it opens, and the io state, for the unwrapped stderr and
stdout. Which streams the environment applies to is therefore decided by who calls it,
and that list is the policy. It stays private: the io state calling it is the pattern
`_same_device` already follows, one of seven such calls in `yuio/io.py` today, and a
public resolver would let any caller ask term to read the environment for any stream,
which is `allow_env_overrides` under a new name.

**Behavior.** Preserving for the default destinations, which resolve as today with the
flag as an argument instead of a global.

**Why.** The environment describes the process's terminals, and which streams those are
is process policy, so the module that owns policy decides where the environment applies
and the module that owns devices only says what it says. Functions in `yuio.term` that
read `sys.stderr` would collide with the stdio wrap `yuio.io` installs, with nothing to
coordinate the two
([C-3](artifacts/current-state-findings.md#c-3-building-any-term-scans-argv-and-env-and-a-tty-term-opens-and-queries-the-controlling-terminal),
[C-4](artifacts/current-state-findings.md#c-4-allow_env_overrides-only-matters-for-non-tty-streams---coloransi-true-colours-a-redirected-default-stream);
`yuio/io.py:803-830`, `5236-5242`).

**Depends on.** S-2, S-37.

**Decision.** [D-36](artifacts/change-decision-log.md#d-36-the-processs-terminals-belong-to-the-io-state),
[D-4](artifacts/change-decision-log.md#d-4-colour-policy-resolution)

### S-37: `yuio.term.get_interactive_term_from_streams` — Added

**Target state.** `get_interactive_term_from_streams(ostream, istream, /, *, color_support=ColorSupport.NONE, is_unicode=None) -> InteractiveTerm`
wraps any pair of streams: it computes both `isatty` facts and `is_same_device`, takes a
level or a `bool` (`True` is `ANSI`, `False` is `NONE`), defaults to no colour, takes
`is_unicode=None` to detect from the stream or a stated fact, and reads no environment;
`None` is not accepted for colour. The io state builds its two terminals with it,
`get_tty` builds the controlling terminal with it, and a harness driving widgets on its
own pty pair calls it directly. The widget doctests build the dataclass directly
(S-32).

**Behavior.** Preserving; a new name for what the interactive overload of
`get_term_from_stream` did, minus the environment.

**Why.** `is_same_device` is a stored fact (S-2), and a caller outside the package cannot
compute it without a public constructor that does.

**Depends on.** S-2.

**Decision.** [D-36](artifacts/change-decision-log.md#d-36-the-processs-terminals-belong-to-the-io-state),
[D-37](artifacts/change-decision-log.md#d-37-one-device-is-a-stored-fact)

### S-38: `yuio.io` module globals — Removed

**Target state.** `yuio/io.py` keeps three module-level names: `_IO_LOCK`, `_STATE` and
the `_CURRENT_TASK` context variable. `_OUTPUT`, `_STDERR_CHANNEL`, `_STDOUT_CHANNEL`,
`_PROMPT_STATE`, `_STREAMS_WRAPPED`, `_ORIG_STDOUT` and `_ORIG_STDERR` do not exist: the
display, the channels and the prompt state are the state's, and the wrap state is the
display's.

**Behavior.** Preserving.

**Why.** [C-10](artifacts/current-state-findings.md#c-10-_build_output-resolves-stderr-first-shares-one-theme-and-decides-channel-kinds-from-the-baked-tty-flag),
[C-27](artifacts/current-state-findings.md#c-27-test-fixtures-install-and-reset-the-exact-global-set-and-tests-reach-private-classes);
one configuration object is one thing to build, reconfigure and reset.

**Depends on.** S-11, S-15.

**Decision.** [D-6](artifacts/change-decision-log.md#d-6-the-io-state),
[D-40](artifacts/change-decision-log.md#d-40-the-wrap-state-belongs-to-the-display)

### S-39: `wrap_streams`, `restore_streams`, `streams_wrapped`, `orig_stdout`, `orig_stderr` — Re-scoped

**Target state.** The five module functions keep their signatures and forward to the
display: `wrap_streams()` builds the display if absent and wraps; `restore_streams()`
and `streams_wrapped()` act on the display when one exists and are no-ops or `False`
otherwise; `orig_stderr()` and `orig_stdout()` return the display's saved stream while
wrapped and the current `sys` stream otherwise, as today.

**Behavior.** Preserving.

**Why.** Wrappers exist to route writes into the display and cannot exist without it.

**Depends on.** S-15.

**Decision.** [D-40](artifacts/change-decision-log.md#d-40-the-wrap-state-belongs-to-the-display)

### S-40: `yuio.term.TerminalTheme` — Renamed

**Target state.** `TerminalPalette` is the name; the type formerly called `TerminalTheme`
is unchanged in every other respect: background, foreground, the sixteen ANSI colours and
`lightness`. The query is `query_terminal_palette`, and `Theme.for_term`'s second
parameter is `palette`.

**Behavior.** Changing. The old name does not exist.

**Why.** "Terminal theme" read as a kind of `Theme`; it is the terminal's palette, the
word emulators use for the same thing.

**Migration.** `TerminalPalette` for `TerminalTheme`.

**Decision.** [D-41](artifacts/change-decision-log.md#trivial-decisions)

### S-41: `yuio.io.get_term` — Added

**Target state.** `get_term() -> InteractiveTerm` returns the state's primary terminal:
the terminal Yuio prints to, over the unwrapped stderr, with the app's colour policy
applied. It builds the state, never the display, and never queries the terminal. Widget
drivers use it: `yuio/scripts/showkey.py` and the widget examples call it in place of
`yuio.io.stderr.term`.

**Behavior.** Preserving; a new name for what `yuio.io.stderr.term` gave a widget
driver, with the input side typed.

**Why.** A widget driver wants the terminal Yuio is configured to print to, with the
`--color` flag applied, and typed as the interactive kind. `yuio.io.stderr.term` is that
object at runtime but is annotated `Term`, so `Widget.run(term)` and `can_run_widgets`
fail the strict type checkers the examples run under; a terminal from `yuio.term` reads
the environment but not the flag, so `prog --no-color` would still draw in colour. Only
the io state has both the stream and the policy. The operator dropped this accessor as
unused and kept it once those two reasons were on the table.

**Depends on.** S-2, S-11.

**Decision.** [D-34](artifacts/change-decision-log.md#trivial-decisions)

## Behavior Changes

Every change below was decided by the operator in conversation, either as one of the ten
numbered decisions in the boundary record or in the answer recorded in D-7. Two are
corollaries the reviewers surfaced; they follow from a decision rather than being named
in it, and are marked as such.

- **Terminal objects lose their input side and their theme** (S-1, S-3, S-4). Code that
  read `term.istream`, `term.can_run_widgets` or `term.terminal_theme` on a plain `Term`
  fails. The tty flags report the device fact even in CI. Operator decisions 1 and 2.
- **Corollary: a forced interactive run inside CI behaves as on a terminal** (S-1, S-15).
  `prog --interactive` in CI on a real pty draws a widget for a question, echoes input as
  a terminal does, and stops for the foreground when backgrounded. Today it uses a plain
  prompt instead. Ordinary CI runs are unchanged. Follows from decision 1; reversible with
  one extra CI check at the prompt site if unwanted.
- **Corollary: a widget driver over `yuio.io.get_term()` runs in CI on a real pty**
  (S-1, S-41). `showkey.py` and the widget examples gate on `can_run_widgets`, which is
  now a device fact, so in CI with a real pty they draw where today they refuse. Follows
  from decision 1.
- **A terminal you build over an arbitrary stream is plain** (S-5, S-8, S-20).
  `MessageChannel.from_stream(stream)` has no colour, even over a tty, unless you pass
  `color_support=`, and `True` there is plain `ANSI`; `YUIO_FORCE_FULL_TERM_SUPPORT` no
  longer forces it either. Yuio's own destinations and `get_tty` still honour that
  variable, `NO_COLOR` and `FORCE_COLOR`, and see `--color` only through `setup` or as an
  argument. Operator decision 6, the resolver answer, and the operator's note on the
  variable.
- **Only `yuio.app` reads the command line** (S-9). A script that uses `yuio.io` without
  `yuio.app` and is run with `--color` gets no colour from that flag. `run(args=[...])`
  now honours the flags in `args`. Operator's answer: no scanning outside the app.
- **`setup` gains `color` and `interactive`, and re-applies them** (S-12). Running
  `prog --no-color` prints plain text from the moment `App.run` runs, even if something
  was printed at import time. Operator's answer in D-7.
- **A pair of different terminals cannot run widgets** (S-2). With stderr on one terminal
  and stdin on another, `can_run_widgets` is now false, where today it was true and a
  widget would read keys from the wrong terminal. Prompts already refused this case.
  Operator's `is_same_device` decision.
- **Corollary: with stderr redirected, nothing gets the terminal palette** (S-4). Under
  `prog 2>log`, a stdout channel on the terminal and a forced prompt on `/dev/tty` use the
  unadapted theme, where today stdout could pick up a theme by construction order. Follows
  from decision 2's "only when that destination is the same device as the controlling tty".
- **Themes are instances and adapt through `for_term`** (S-10, S-29, S-30, S-31).
  `main.theme = MyTheme` becomes `main.theme = MyTheme()`; `DefaultTheme(term)` becomes
  `DefaultTheme()`; a subclass reads the terminal palette in `for_term`, not in `__init__`.
  Rendered colours for the same inputs do not change. Operator decision 3.
- **Output to a file or pipe is no longer wrapped** (S-24, S-25, S-26). A long message
  into a log file is one line; a horizontal rule there is 80 characters; a terminal whose
  size cannot be measured wraps at 80 rather than at a theme value. An explicit
  `width=None` on `Wrap`, `Md`, `Rst`, `Hr`, `MessageChannel`, `with_settings`, `str`,
  `repr`, `convert` or `RenderContext.make_repr_context`, which today means "inherit",
  now means "unlimited", and their defaults become `MISSING`; `ReprContext.__init__`
  keeps `None` as its default, and an explicit `None` there now means unlimited instead
  of the theme's 80. Piped `--help` and the usage hint on a parse error keep wrapping at
  80. Operator decision 4; the help rule is argparse's.
- **The suspension bypass and the context parameter leave the public API** (S-17, S-18,
  S-19, S-22, S-24). `ignore_suspended=` and `ctx=` on a channel's message methods raise
  `TypeError`; `with SuspendOutput() as o: o.info(...)` becomes `o.stderr.info(...)`; a
  subclass that narrowed its context overrides `make_repr_context` instead of `_make_ctx`.
  Operator decision 5 and the context-removal answer.
- **`MessageChannel` takes a `Term`** (S-19). `MessageChannel(stream)` becomes
  `MessageChannel.from_stream(stream)`. Operator's constructor decision.
- **Touching a channel, the theme or the bug report no longer wraps the standard streams
  or opens the terminal** (S-13, S-14, S-24, S-35). Operator decision 7.
- **Log records follow the stderr channel** (S-33). When stderr is a file, a pause no
  longer holds log records back. Operator decision 9.
- **The bug report's terminal section changes shape** (S-35). It shows device facts and
  per-destination colour levels, and survives a broken io layer one line at a time.
  Operator decision 10.

## Change Units

Each unit lands on its own with `poe test`, `poe lint`, the three type checkers and
`poe doc` green ([D-33](artifacts/change-decision-log.md#trivial-decisions)). The root
`conftest.py` runs Sybil over every example and every documentation page, and the
examples are type-checked, so a unit rewrites the docs, examples and skill references it
invalidates. Each unit adds its own 💥 changelog entry, written around what a user
observes ([D-26](artifacts/change-decision-log.md#trivial-decisions),
[D-27](artifacts/change-decision-log.md#trivial-decisions)). Ordering is
[D-17](artifacts/change-decision-log.md#d-17-unit-order).

### Unit 1: Suspension bypass becomes private

**What it does.** Removes `ignore_suspended` and `ctx` from the public channel API, keeps
one private flag on the display channel, builds the two bypass channels on the old
output layer beside its two default channels until Unit 4 moves all four onto the
state, reshapes
`SuspendOutput` into a context manager with `stderr` and `stdout`, removes the
`_make_ctx` hook and the module-level `_make_repr_context` by moving its body into
`MessageChannelBase.make_repr_context`, which still reads the display for its defaults
until Unit 4, and moves `Formatter` onto the stderr channel's `make_repr_context`,
because `Formatter` is the module function's last caller. Prompts get their bypass
channel from `_question_channel` as today, which S-23 replaces in Unit 3.

**Delta entries.** S-17 (the `raw`, `ctx` and `_print` part), S-18, S-21, S-22, S-24
(the function's removal), S-33 (the `Formatter` half), and the bypass part of S-15.

**Ordering constraint.** None.

**How you know it worked.** The queueing and replay tests over `_Display.print` in
`TestSuspendOutput` pass unchanged. The tests that pin the old mechanism are rewritten:
the ones calling `suspended.info(...)` or reading `suspended.term` move to `o.stderr`,
the two building `MessageChannel(term, ignore_suspended=True)` assert the rule against
`SuspendOutput().stderr`, the four `_print` override stubs drop the parameter, the
`_DisplayChannel(..., ignore_suspended=True)` in the progress-clearing test becomes
`bypass_suspension=True`, the test that passes a foreign `ctx=` into `info` builds the
channel with `width=7` instead, and the `_make_ctx` hook test overrides
`make_repr_context`. Files: `yuio/io.py`, `examples/docs/io_suspend_complex.py`,
`docs/source/by_example/interactive_things.rst`, `docs/source/cookbook/print_to_file.rst`,
`.agents/skills/yuio/references/io-output.md`, `io-tasks.md`, `io-interaction.md`,
`exec.md`, `git.md`, `SKILL.md`, `test/test_io.py`, `test/test_exec.py`, `CHANGELOG.md`.

### Unit 2: Width belongs to the destination

**What it does.** Deletes `Theme.fallback_width` and its JSON field, makes
`ReprContext.width` optional with `None` meaning no wrapping, gives `ReprContext.make_dummy`
a literal width of 80, applies the per-site rules from D-11, and removes the Sphinx
extension's workaround of setting the width to 10000 in favour of `None`.

**Delta entries.** S-24 (width part), S-25, S-26, the width part of S-32.

**Ordering constraint.** Before Unit 3, because `ReprContext.make_dummy` is touched by
both and must carry its literal width before `Term.make_dummy` goes. Before its own
edits, the unit cherry-picks `b21cc26` from `feat/string-table-colorable`, the fix for
wrapping never returning when the continuation indent is wider than the width; it guards
the loop this unit changes and states that widths below 1 are not clamped
([D-38](artifacts/change-decision-log.md#trivial-decisions)). The pick does not apply
cleanly on `main`: the commit also edits `docs/plans/yuio-string-source-bugs.md`, which
no longer exists, and that hunk is dropped; `test/test_string.py` has an import-line
clash to resolve by hand; `yuio/string.py` merges clean. The table branch itself
assumes an integer width in its cell wrapping, its alignment room and its render-cache
key, and resolves `self._width or ctx.width` the way `Wrap` does today; whichever of the
two lands second adopts the other's rule for `None` and `MISSING`.

**How you know it worked.** The regression goldens under `test/regression_data/` for
`test_doc`, `test_md` and `test_rst` are byte-identical, because the dummy context keeps
width 80. New tests: a long message on a channel over a non-terminal stream stays on one
line (no test asserts that today); `App.run(["--help"])` against a non-terminal stream
wraps at 80 with today's layout, which no test covers today because the `make_term`
fixture defaults to a terminal; an invalid argument with stderr redirected prints its
usage hint wrapped at 80, as today; `Wrap(msg, width=None)` on a terminal channel renders
unwrapped. `test_link_no_colors` in `test/test_string.py` builds a bare `ReprContext`
with no width and today inherits 80 from the theme; it is checked for a wrap
dependency and pinned either way. The tests that pin the old field are
rewritten: the two string-conversion tests in `test/test_io.py` that set `fallback_width`,
the one that asserts a tty channel of unknown size wraps at the theme's 10 (it now wraps
at 80, an observable change), the `TestStrWithoutTheOutputLayer` assertion in
`test/test_string.py`, and the JSON `fallback_width` cases in `test/test_theme.py`. The
changelog entry says that output redirected to a file or pipe is no longer wrapped and
that an explicit `width=None` now means unlimited. Files:
`yuio/string.py`, `yuio/theme.py`, `yuio/doc.py`, `yuio/cli.py`, `yuio/widget.py`,
`yuio/io.py`, `yuio/ext/sphinx/autodoc.py`, `docs/source/cookbook/print_to_file.rst`,
`.agents/skills/yuio/references/io-output.md` and `theming.md`, `test/conftest.py`,
`test/test_io.py`, `test/test_string.py`, `test/test_theme.py`, `CHANGELOG.md`.

### Unit 3: The terminal type splits

**What it does.** Introduces `InteractiveTerm`, shrinks `Term` to the output side, removes
`Term.make_dummy` and the `_ClosedIO` substitute, makes the tty flags plain facts with the
CI rule applied in `_make_channel` and `_should_draw_interactive_tasks`, adds
`yuio.io.get_term()`, which returns `_output().term` until Unit 4 moves it onto the state,
and points the widget examples and `showkey.py` at it in place of `yuio.io.stderr.term`.
The interim `get_term()` builds the output layer and wraps stdio, as `yuio.io.stderr.term`
does today; the no-side-effect contract in S-41 is Unit 4's. It adds `_prompt_io` and
`_PromptIo`, so the prompt, editor and shell paths take their `InteractiveTerm` from
them, out of `_output().term` and `get_tty()` until Unit 4, instead of reading the input
side off `MessageChannelBase.term`, which is a plain `Term` from this unit on. It renames
`_build_channel` to `_make_channel`. `terminal_theme` stays on `Term` until Unit 5.
`get_term_from_stream` keeps its input-stream parameter until Unit 4 splits it, and for
the duration gains two `@overload`s, `(ostream, /, *, allow_env_overrides=False)`
returning `Term` and `(ostream, istream, /, *, allow_env_overrides=False)` returning
`InteractiveTerm`, keeping the keyword the eight live call sites pass until Unit 4
removes it, so that `get_tty`, `_Output.term` and the fixtures type as the interactive
kind; `_Output.__init__` and `_Output.term` are annotated
`InteractiveTerm`. `is_same_device` is filled by that function. `MessageChannel` keeps
its raw-stream overload until Unit 4 too. This is the unit every later one builds on; it
gets the most review.

**Delta entries.** S-1 (all but `terminal_theme`), S-2, S-3, S-6 (type only), S-23
(over `_output()`), S-32 (types), S-41 (over `_output()`), the CI part of S-15, the
split-device part of S-16, and the example migration from C-31.

**Ordering constraint.** After Unit 2.

**How you know it worked.** Channel-kind and task-drawing behaviour is unchanged for the
same inputs, which `TestWhichChannelsReachTheTaskTerminal` pins. Three new tests: a plain
`Term` has no `istream`, `is_tty` or `can_run_widgets`; in CI on a real pty the flag
reads `True` while `_make_channel` still returns a plain channel (no test varies CI
against a tty today); `can_run_widgets` is false for a pair of terminals that are
different devices. The nine sites in `yuio/io.py` that read `istream`, `istream_is_tty`,
`can_run_widgets` or `fileno()` off a channel's term go through `_prompt_io`, and the
type checkers are what prove none is missed. The `make_term` fixture sets
`is_same_device=True` for the whole suite. The roughly 35 direct `Term(...)`
constructions in the tests, the fixture,
`test/test_doc.py` and the root `conftest.py` are rewritten; `test/test_public_exports.py`
lists the new name. The job-control classes in `test/test_io.py` are run, not only read.
Files: `yuio/term.py`, `yuio/io.py`, `yuio/widget.py`, `yuio/string.py`, `yuio/dbg.py`,
`yuio/scripts/showkey.py`, `examples/widgets/*.py`,
`.agents/skills/yuio/references/widgets.md`, `io-output.md`, `test/conftest.py`, root
`conftest.py`, `test/test_term.py`, `test/test_io.py`, `test/test_theme.py`,
`test/test_doc.py`, `test/test_public_exports.py`, `CHANGELOG.md`.

### Unit 4: Policy moves into the io state

**What it does.** Adds the io state, moves the argv scan and its tables to
`yuio.app`, deletes the colour and interactive policy globals from `yuio.term`, splits
`get_term_from_stream` into an output-only function and
`get_interactive_term_from_streams`, both colour-free by default and never reading the
environment and taking `is_unicode`, reshapes `_resolve_color_support` into
`_resolve_term_support`, the one owner of the colour table and the one reader of the
colour environment variables and `YUIO_FORCE_FULL_TERM_SUPPORT`, with `get_tty` and the
state as its callers, adds `MessageChannel.from_stream` in place of the raw-stream overload,
gives channels their `_theme` field with the base-theme fallback (no adaptation yet),
gives `setup` its `color` and `interactive` knobs with re-application and
`_Display.reconfigure`, moves the display and the wrap state onto the state and the
display, and routes `yuio.io.stderr`, `stdout`, `get_theme`, `get_term`,
`make_repr_context`, `interactive`, the prompt state and `_prompt_io` through the state.
The terminal palette still lives on `Term` during this unit: the two stream
constructors keep today's `_prepare_terminal_theme()` call and the `terminal_theme`
stamp for a tty stream, and the palette globals stay, so that `DefaultTheme(term)` keeps
adapting; Unit 5 removes the call, the stamp and the globals with S-4. The state's base
theme comes from today's `load(term)`
([D-35](artifacts/change-decision-log.md#trivial-decisions)). With no push yet,
`_configure` assigns the re-resolved terminals to the four channels itself and calls
`state.display.reconfigure(...)` itself when a display exists; Unit 5 moves both into
the push, which becomes their one caller.

**Delta entries.** S-5, S-6 (colour), S-8 (colour and interactive policy), S-9, S-11
(the state, `_configure` and its interim assignments), S-12 (the knobs), S-13 (the
state's channels and side effects), S-14 (side effects), S-15, S-16,
S-17 (the theme field), S-19 (constructor argument), S-20, S-23 (state part), S-24
(state part), S-36, S-37, S-38, S-39, S-41 (state part).

**Ordering constraint.** After Unit 3; the state holds an `InteractiveTerm`.

**How you know it worked.** Colour and interactivity outcomes for the same environment and
flags are unchanged, because the resolver reproduces today's precedence with the flag
as an argument; the environment cases move from the scanner tests to tests over
`_resolve_term_support` and over `setup()` followed by a read of the state's stderr
terminal, including one that sets `YUIO_FORCE_FULL_TERM_SUPPORT` and asserts the state's
terminal is `ANSI_TRUE` and unicode while `get_term_from_stream(io.StringIO())` is not; the argv cases of the parametrised scanner tables move from
`test/test_term.py` to `test/test_app.py` against `_prescan`, and the rows that vary
the environment and the flag together cannot move verbatim once the two scans are
split, so one new test runs `setup(color=_prescan([...]))` with `NO_COLOR` and
`FORCE_COLOR` set and asserts the resolved level of `stderr_term` for the four
combinations. New tests: `setup(); setup(color=...)` leaves the state's terminals over
the unwrapped streams and its channels' kinds unchanged;
`MessageChannel.from_stream(io.StringIO()).info("x")`
leaves `sys.stdout` and `sys.stderr` unwrapped, and so does reading `yuio.io.stderr` or
calling `get_theme()` (no test asserts either today; `TestModuleChannels` currently asserts
the opposite for the output layer and is rewritten); a task is printed, `setup(color=NONE)`
runs, and the drawn block is finalised before the terminal is swapped. The two conftests
stop assigning `yuio.term` and `yuio.io` globals by hand and share one helper that
installs a state built from the `term` fixture; teardown resets `_STATE` and stops its
display. `TestPublicationOrder` keeps its `yuio.term` check with the
shrunken set. The changelog entry says `NO_COLOR`, `FORCE_COLOR` and `--color` now apply
to the default streams only. Files: `yuio/term.py` (including `__all__`), `yuio/io.py`,
`yuio/app.py`, `yuio/dbg.py`, `docs/source/cookbook/print_to_file.rst`,
`.agents/skills/yuio/references/app-cli.md`, `io-output.md`, `test/conftest.py`, root
`conftest.py`, `test/test_term.py`, `test/test_app.py`, `test/test_io.py`,
`test/test_dbg.py`, `test/test_public_exports.py`, `CHANGELOG.md`.

### Unit 5: Terminal palette and `for_term`

**What it does.** Renames `TerminalTheme` to `TerminalPalette` (S-40), removes
`terminal_theme` from `Term`, adds the public
`query_terminal_palette(term)` to `yuio.term` with the device guards, computes the terminal palette lazily on the state with
the policy guards, adds `Theme.for_term` and `Theme.copy` with the metaclass wrapper,
moves `DefaultTheme`'s adaptation into `for_term`, removes the constructor callable from
`setup`, `App.theme` and `load`, adds the state's `_adapt_themes()` push and the channel's
theme-or-base rule, moves the terminal assignment and the `reconfigure` call from
`_configure` into the push so the push is their one caller, deletes today's
interrogation and its globals from
`yuio.term`, and changes the three cache invalidations in `yuio/theme.py` from
`clear()` to replacement.

**Delta entries.** S-4, S-7, S-8 (the palette globals), S-10, S-11 and S-12 (the push
and the display reconfigure), S-13 (the push), S-14 (adapted theme), S-17 (the push and
`ctx.term`), S-27, S-28, S-29, S-30, S-31, S-40.

**Ordering constraint.** After Unit 4; the state decides whether to query.

**How you know it worked.** The four pinned colour tests in `test/test_theme.py` are
rewritten as `DefaultTheme().for_term(term, palette)` and keep their literal hex
constants; a reviewer diffs the constants, not the pass/fail. The two `TestSetup` tests
that pin the constructor callable, `test_theme_callable` and
`test_a_theme_constructor_that_raises_reaches_its_caller`, are deleted here, not in
Unit 4. New tests: a channel
over a second pty gets no terminal palette; a file channel triggers no query (the query is
stubbed and asserted uncalled); `copy()` carries the override source and a
subclass's `for_term` records the subclass, modelled on the existing `__init__`
source-tracking test; a copy shares its source's cache, a mutation on either side is
invisible on the other, and `for_term` never returns the theme it was called on;
`for_term` runs once for stderr and once for stdout on a different device, and not at
all for a user channel; two threads touching `yuio.io.stderr` and `yuio.io.stdout` for
the first time both see adapted themes on the four default channels once they return,
with `for_term` stubbed to sleep; an `ask()` that is the first call into `yuio.io`
renders its question with the adapted theme; a display built by a log handler that
runs during the first push carries the adapted theme once the push returns; a
`for_term` that raises propagates from the first message and
again from the next; a `for_term` that calls `get_theme()` gets the base theme; a query
that raises while a `yuio.io.Handler` is attached yields `None`, one
warning and no recursion ([D-24](artifacts/change-decision-log.md#trivial-decisions)). The theme docs, the dynamic-colours example and the skill
reference carry the new extension point.
Files: `yuio/term.py` (including `__all__`), `yuio/theme.py`, `yuio/io.py`,
`yuio/app.py`, `yuio/widget.py`, `examples/docs/themes_*.py`,
`docs/source/by_example/themes.rst`, `.agents/skills/yuio/SKILL.md`,
`.agents/skills/yuio/references/theming.md`, `test/test_theme.py`, `test/test_io.py`,
`test/test_term.py`, `test/test_public_exports.py`, `CHANGELOG.md`.

### Unit 6: Logging follows the stderr channel

**What it does.** `Handler.emit` prints through the stderr channel accessor; the
`Formatter` half of S-33 landed with Unit 1.

**Delta entries.** S-33.

**Ordering constraint.** After Unit 5, so the channel's adapted theme is what records use.

**How you know it worked.** A record printed while stderr is a file is not held by a
pause; a record printed while stderr is the task terminal is held, as today; a record
that is the first call into `yuio.io` in the process renders with the adapted theme,
with `for_term` stubbed to mark its copy. The builder
checks
whether an existing `TestLog` case assumes the old always-held behaviour before adding the
two cases. Files: `yuio/io.py`, `.agents/skills/yuio/references/io-output.md`,
`test/test_io.py`, `CHANGELOG.md`.

### Unit 7: The bug report reads the state

**What it does.** `yuio.dbg._terminal` resolves the state once, reads it and the public
tty accessors, and guards each item group.

**Delta entries.** S-35.

**Ordering constraint.** After Unit 5: the report says whether a palette was found, and
`yuio/dbg.py:314` reads `terminal_theme` until Unit 5 removes it.

**How you know it worked.** A test monkeypatches `_state` to raise and asserts the
terminal section reports that failure in one line and still lists the tty handles,
modelled on the existing raising-collector test. Files: `yuio/dbg.py`, `test/test_dbg.py`.

## Risks

- **Unit 3 is the foundation for Units 4 to 7.** A consumer missed in the split shows up
  two units later as a hard-to-place failure. Mitigation: the consumer tally in C-1 and
  D-5 is the checklist; the job-control classes are run after Unit 3 and again after
  Unit 4.
- **Documentation runs as tests.** Sybil executes every example and documentation page, so
  a unit that forgets a doc fails the suite rather than shipping stale docs. Sphinx roles
  are caught only by `poe doc`, which is in the gate.
- **Golden files pin rendered width.** Unit 2 must keep the dummy context at width 80 or
  every regression golden under `test/regression_data/` changes. Detectable by the first
  `pytest-regressions` failure.
- **Two silent behaviour changes reach users without an error.** Unwrapped file output
  (Unit 2) and user-built terminals ignoring `NO_COLOR` (Unit 4) produce different valid
  output, not exceptions. The changelog entries name the observable so a search finds them.
- **Job-control tests depend on the forced prompt preferring the controlling terminal**
  ([C-30](artifacts/current-state-findings.md#c-30-the-forced-question-channel-prefers-the-controlling-tty-and-job-control-tests-depend-on-it)).
  S-23 keeps that preference; the dependency itself was taken from the earlier document
  and is confirmed by running those classes in Units 3 and 4.
- **`for_term` is user code, and it raises through.** A theme that assumes a terminal
  theme raises on the first message to a redirected destination, the same way a raising
  theme constructor does today, and again on every attempt until fixed. A theme that
  calls `get_theme()` gets the base theme on the first push, or the previous adapted
  theme on a reconfigure, because the push sets its flag first and overwrites only at
  the end. Unit 5 tests both.
- **`_Display.reconfigure` is new code on the background thread's state.** It must clear tasks
  under the old terminal before swapping, or `--no-color` leaves a drawn task block
  abandoned; it must drop the cached tick rate, or the spinner keeps the old theme's
  rate. The updater releases the lock only while sleeping, so a reload interleaves only
  between renders. The state is the one caller and hands it the pair it pushed into the
  channels, so the display and the channels cannot disagree. Unit 4 tests the
  clear-before-swap order.
- **The first adaptation holds the io lock across the terminal query.** The push runs
  under `_IO_LOCK`, whether `setup` or the first message triggers it, and it reads the
  lazy palette, whose query writes to the terminal and waits for a reply with a 250 ms
  read timeout. Today that query runs under `yuio.term`'s own lock, so a tty write never
  waited on it; after the change any write through a default channel, any log record
  and any `get_theme()` from another thread waits for the one query and for `for_term`.
  Accepted: it happens once per `setup`, is bounded by the timeout, and a second lock
  would reopen the ownership question the state settles.
- **Every default-channel message takes the io lock once.** The push checks its flag
  under the lock, so every message through `yuio.io.stderr` or `yuio.io.stdout`, every
  log record and every `get_theme()` acquires `_IO_LOCK` once, where today the fast path
  reads a global unlocked. It therefore waits behind the background updater's render,
  which holds the lock for well under a millisecond in the usual case and up to its
  250 ms stale-render deadline, and behind a stalled terminal write, which the cut list
  already accepts for writers and now reaches readers too. Accepted: an unlocked
  "pushed" flag read before the lock would need a memory-ordering argument on the
  free-threaded build that the plan cannot give, and the cost is one uncontended
  reentrant-lock acquisition per message.
- **The palette query's own warning renders once with the base theme.** The query's
  error is logged while the push holds the lock, and a `yuio.io.Handler` on that logger
  prints the record through the stderr channel before the push has assigned it a theme.
  One line, once per process whose terminal fails the exchange, cannot be re-themed
  after the fact. Accepted as cosmetic.
- **Publication order for the state.** `_STATE` and each lazy field are assigned before
  their flag, under the lock, and the error is logged after the flag is set, so a
  re-entrant logging call returns the cached `None`. The lock is reentrant, so "outside
  the lock" is not a property the code can promise; the flag order is what matters. Unit 5
  tests it behaviourally.
- **Python 3.10 dataclass slots.** The subclass re-declares inherited slots on 3.10 only.
  Accepted; `poe test-all` covers 3.10.
- **Windows VT processing.** `get_term_from_stream` keeps the console flip; the branch
  cannot be exercised here. Unverified until a Windows CI run.
- **Theme copy correctness.** `copy()` must carry `__expected_source`, and every
  mutator must replace the cache object rather than clear it, or `for_term` in a
  subclass records the wrong source or a mutation on one theme blanks another's cache.
  Unit 5 asserts the source-tracking rule across `super().for_term` and the isolation of
  a mutated copy.
- **The push sets its flag before calling user code.** If `_adapt_themes()` set `_themes_adapted` after
  `for_term`, a `for_term` calling `get_theme()` would re-enter the push and recurse; if
  it left the flag set after an exception, the default channels would silently stay on
  the base theme. Unit 5 tests both orders.

## Deferred (YAGNI)

### `setup(width=...)`
**Why deferred:** Evidence test. No finding requires a process-wide width; `MessageChannel(width=)` covers the documented case.
**Reopen when:** A user reports that redirected output is unwrapped and asks for a default.
**Source:** Operator decision 6 listed "default width" on the state; architect T2.

### `Handler(channel=...)` and `Formatter(channel=...)`
**Why deferred:** Simpler-version test. One caller; decision 9 is met by using the stderr channel internally.
**Reopen when:** A second destination for log records is requested.
**Source:** C-20; architect.

### A generic `MessageChannelBase[TermT]`
**Why deferred:** Simpler-version test. Two instantiations and one private call path; the `_PromptIo` record covers it.
**Reopen when:** A third terminal flavour appears, or a public API must accept a narrowed-term channel.
**Source:** Architect T5.

### `ReprContext.make_dummy(width=...)`
**Why deferred:** Evidence test. Two of three callers assign `ctx.width` right after.
**Reopen when:** A fourth caller needs a different default.
**Source:** Architect A.

### A separate handle returned by `SuspendOutput.__enter__`
**Why deferred:** Simpler-version test. `SuspendOutput` itself carries `stderr` and `stdout`.
**Reopen when:** The context manager needs state the handle should not expose.
**Source:** Architect E.

### Accepting `type[Theme]` beside a `Theme` instance
**Why deferred:** Simpler-version test. Five examples change `Theme` to `Theme()`; a second accepted shape buys nothing.
**Reopen when:** A theme needs constructor arguments the app must supply.
**Source:** This run, from the five `main.theme = Theme` examples.

### `try`/`except` in `Handler.emit`
**Why deferred:** Evidence test. A raising theme raises out of a `logging` call today too, through a raising constructor; the plan keeps that policy rather than adding a guard.
**Reopen when:** A failure inside the output layer escapes a `logging` call in practice and someone asks for it to be swallowed.
**Source:** C-20; review OCE-1.

### Guarding the background updater's recovery log
**Why deferred:** Evidence test. The scenario, `for_term` raising inside the updater's own `logging.critical`, cannot occur: the stderr theme is pushed once before the display exists and the updater never calls `for_term`.
**Reopen when:** A failure inside that recovery log ends the refresh thread in practice.
**Source:** Review OCE-4.


## Cut for Scope

- **Holding `_IO_LOCK` across a blocking write.** A stalled pipe stalls every other
  writer. The request does not ask for output-layer resilience; the boundary is silent on
  it, and it is not a necessity of any unit. Citation: `scope-boundary.md`, Stated Scope.
  Source: [C-19](artifacts/current-state-findings.md#c-19-the-output-layer-holds-only-writes-to-the-task-terminals-device-and-drops-queued-lines-for-a-dead-destination).
- **The theme colour cache's recursion sentinel race.** Two threads formatting through
  channels that share a theme can see a false recursion warning. Adapted copies share a
  cache with their base, so this is unchanged. Not asked for. Citation: `scope-boundary.md`, Stated Scope.
  Source: [C-25](artifacts/current-state-findings.md#c-25-the-theme-colour-cache-is-an-unsynchronised-dict-whose-none-sentinel-doubles-as-a-recursion-guard).
- **Retrying a failed terminal interrogation, and the silent `get_tty()` fallback.** The
  lazy state field keeps today's once-only semantics; the Windows raw-mode error path is
  unchanged. Not asked for. Citation: `scope-boundary.md`, Stated Scope. Source:
  [C-29](artifacts/current-state-findings.md#c-29-interrogation-errors-are-swallowed-and-never-retried-get_tty-failures-degrade-silently-except-in-windows-raw-mode).
- **A `setup` from another thread while a widget runs.** `reconfigure` clears drawn tasks
  on the terminal a widget is drawing on in raw mode, with nothing arbitrating the cursor
  between the two writers. Today's `set_theme` has the same gap, and widgets never take
  the io lock. Not asked for. Citation: `scope-boundary.md`, Stated Scope. Source: review
  CA-5 (round R1).
- **Resilience of the bug report's other collectors.** They do not call into `yuio.io` or
  `yuio.term`, so a broken io layer cannot reach them; decision 10 asks for resilience to
  bugs inside Yuio, which the terminal section is the only one exposed to. Citation:
  `scope-boundary.md`, the `yuio.dbg` answer. Source: review JD-13.

## Open Items

- **Windows behaviour is unverified** (non-blocking). The VT flip in `get_term_from_stream`
  and the raw-mode path were read, not run. Settled by a Windows CI run of Units 3 and 4.
- **The job-control dependency behind the forced prompt's terminal preference is inherited,
  not re-run** (non-blocking). The plan keeps the preference either way; running those
  classes after Units 3 and 4 confirms they still cover it.
- **Two review resolutions were confirmed by the operator after the rounds.**
  `yuio.io.get_term()` stays, on typing and policy grounds (S-41). Piped `--help` and the
  usage hint keep the 80-column clamp (S-25). A third, the round-1 fix for the stdio
  wrap, was rejected and replaced by the resolver split (S-36, F61).

The free-threaded build `3.14t` is first in the tox matrix, so the publish-before-flag
idiom the state inherits already runs without the GIL on every CI run; it is not an open
item.

## Review Findings

Four specialists reviewed the draft: `han-core:junior-developer` (JD-1 to JD-16),
`han-core:risk-analyst` (R-1 to R-13), `han-core:test-engineer` (TE), and
`han-core:on-call-engineer` (OCE-1 to OCE-11). Findings were merged by substance; none
rested on an uninspected input except the Windows paths, which stay Unverified and are not
blocking. The findings that changed the plan, and the decision each produced:

- The CI mask had more readers than D-5 counted; the forced-interactive-in-CI corner is
  now a recorded behaviour change (JD-1; D-5).
- `get_tty` and the bug report's content were labelled Preserving and are Changing
  (JD-2, JD-13, R-5, R-6; D-4, D-16).
- The `True`/`False` to colour-level conversion had no owner after `_resolve_color_support`
  was deleted; it stays in that function, reshaped and uncached, with a pinned table
  (JD-4; D-4).
- Which channels receive the terminal palette was stated two ways; it is pinned with a
  worked example over three invocations (JD-6, R-4, OCE-10; D-3).
- `for_term` returning `self` and the copy-before-mutate obligation were unstated (JD-7;
  D-9); the operator then removed the obligation by making `for_term` always return a
  copy, and chose a plain copy over copy-on-write for simplicity.
- `_Display.reconfigure` had no pinned sequence; it has one, with the clear-before-swap reason
  and the cached tick rate (JD-5, OCE-5, OCE-6, R-9; D-7).
- Whether `setup()` still builds the task display was unstated; it does, eagerly (JD-14,
  OCE-7; D-7).
- `for_term` on the logging path could raise out of `logging` or recurse (OCE-1, OCE-2).
  The operator chose to let it raise, matching today's constructor policy; the push sets
  its flag first, so re-entry gets the base theme (D-28, D-23).
- The theme-load fallback had no home in the state; it is carried (OCE-3; D-6).
- The updater's recovery log could kill the thread (OCE-4); the scenario cannot occur
  once the theme is pushed before the display exists, so the guard is deferred.
- The state's ordering was to be checked by an AST walk that cannot see it; a
  behavioural test replaces that (TE, R-7; D-24).
- Units 3 and 4 shared entries whose dependencies crossed the boundary; `from_stream`
  moved to Unit 4 (JD-3; D-34, D-35). `yuio.io.get_term` was later dropped as unused.
- `query_terminal_palette` went private on review (JD-9) and public again by the operator's
  decision, since `TerminalPalette` is public and needs a public producer (D-3); the
  per-channel cache went through a process-wide weak memo and ended as one push from the
  state into its own channels, at the operator's direction (JD-8; D-10), and `poe doc`
  joined the gate (JD-15; D-33).
- After the review the operator revised the terminal constructors: no overload, a family
  of environment-aware process-terminal functions, a `is_same_device` fact on
  `InteractiveTerm`, and a colour-free `get_term_from_stream` (D-36, D-37, D-4).
- The operator then settled ownership: the state owns the channels, the display and the
  one adaptation push; the display owns the wrap state; channels hold a theme or use the
  base; `for_term` errors propagate; the module keeps a lock, a state and a context
  variable (D-6, D-7, D-10, D-28, D-40).
- The ten-point summary and the consequential files are now in the boundary record
  (JD-10, JD-15).
- Unit 7's acceptance test targeted a function no longer on the path; it targets
  `_state` (OCE-8; D-16). `ask()` reads the prompt state once (OCE-11; D-31).
- The test engineer's list of pinned, rewritten and new tests is folded into each unit's
  "How you know it worked".

Findings checked and left alone, with the reviewer's reasoning accepted: the reload and
background-updater interleaving is bounded to between renders (OCE); `SuspendOutput.resume`
under the lock closes the double-decrement (OCE); the bypass twin returning a plain
channel unchanged is safe (OCE); the `get_tty()` `None` fallback and the Windows raw-mode
error are cut for scope (OCE, C-29); Units 1 and 7 are self-contained (R-13).

## Review History

The plan was reviewed after the design iterations with `han-planning:iterative-plan-review`.
The companion files live under `artifacts/`.

- **Review mode:** team.
- **Rounds completed:** 3, the cap for a large plan; see
  [artifacts/review-iteration-history.md](artifacts/review-iteration-history.md). The
  deterministic stop rule was not met in any round, so the review stopped at the cap with
  every finding resolved in the plan.
- **Team composition:** `han-core:junior-developer` and `han-core:adversarial-validator`
  as the required seats; `han-core:evidence-based-investigator` because the plan cites
  files and line numbers; `han-core:concurrency-analyst` for the io state's locking,
  the adaptation push and `reconfigure` against the background updater on the
  free-threaded build; `han-core:structural-analyst` for the responsibilities moving
  across `yuio.term`, `yuio.io`, `yuio.theme`, `yuio.string` and `yuio.app`. All five sat
  in every round.
- **Findings raised:** 60, all resolved by evidence; two of them applied under a
  recommendation that awaits the operator's confirmation. See
  [artifacts/review-findings.md](artifacts/review-findings.md): 45 major, 15 minor.
- **YAGNI candidates:** 1 finding covering two items, the public interactive-terminal
  constructor and the public `Theme.copy()`, both kept with cited evidence (F23).
- **Assumptions challenged across all passes:** that Unit 3, 4 and 5 were each green on
  their own (they were not, in six ways); that `get_stderr()` could serve widget drivers
  (it returns Yuio's stdio wrapper under `App.run`); that only the process-terminal
  functions read the environment (`True` reads TERM and COLORTERM anywhere); that the
  cherry-pick applies cleanly; that the width flip could be built with the wrappers'
  `or` idiom; that the pinned sketches for `_prompt_io`, the palette and `SuspendOutput`
  matched the prose.
- **Consolidations made:** one owner for the colour table and one private core for the
  process terminals; one push as the only writer of a default channel's terminal and
  theme and the only place the display is re-themed; four accessors as the only doors to
  the channel fields; one name for the cached palette.
- **Ambiguities resolved, and how:** the forced prompt's theme (the stderr channel's,
  preserving today's rendering); the prompt-state memo's locking (under the io lock);
  `ReprContext.__init__`'s default (stays `None`); piped `--help` and the usage hint on
  a parse error (80 columns, the operator's clamp, confirmed); the reinstated
  `yuio.io.get_term()` (confirmed, on typing and policy grounds).
- **Operator follow-up after the rounds:** the operator rejected round 1's fix for the
  stdio wrap collision (a private core over the unwrapped streams) as a crutch, and the
  `color_support=None` alternative as `allow_env_overrides` respelled; `get_stderr` and
  `get_stdout` leave `yuio.term`, the environment is read by one private resolver with
  two deliberate callers, and the io state owns the process's terminals (F61, D-36).
- **Mechanical checks:** the contract-pinning check passed with exit status 0 after each
  round. The cross-reference check could not verify: the script exits with status 141,
  a broken pipe inside its own field extraction, before printing a result, on all three
  runs. A hand-written check in this session confirmed that every F-N cited in the
  history is defined, every F-N defined is cited, and every major finding carries its
  round and its plan sections; that check is not the script's and is reported as such.
- **Open items remaining:** 2, none blocking implementation. The cross-reference
  script's failure above, and the Windows paths, which the plan already lists as
  unverified. The operator has confirmed `yuio.io.get_term()` (F2, F61) and the
  80-column rule for piped help and the usage hint (F22, F52).

