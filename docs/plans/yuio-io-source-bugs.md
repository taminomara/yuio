# yuio source bugs — output & formatting subsystem

Bugs and structural gaps in the **yuio library source** (`io`, `string`, `term`, `widget`, `theme`), found while auditing the output model during the [IO channels and shared destinations](io-devices-and-channels/feature-specification.md) planning work. Companion to [yuio-source-bugs.md](yuio-source-bugs.md), which covers the documentation and parser subsystem.

Every item below is grounded in a `file:line` citation against the current working tree, and each one marked **verified** was reproduced by execution, with the command shown. Line numbers were current at the time of writing; re-verify before editing, as they drift.

**Environment / how to check:** the package is at `yuio/` under the repo root; run code with `uv run python -c "..."`; run tests with `poe test` (Python 3.14) or `tox`.

Priorities are the reporter's estimate: **P1** = crash or silently wrong behavior on ordinary input; **P2** = documented behavior that does not happen, or a documented extension point that does not work; **P3** = structural cleanup with no user-visible symptom.

## Verification status

Every item was re-verified against `main` at `a408af2` on 2026-11-13; results and the
grouping into units of work are in [yuio-source-bugs-units.md](yuio-source-bugs-units.md).
In short: BUG-A1, A2, A3, A4, and A11 are fixed by the channels merge; the deadlock
(BUG-A12), the `set_status` print under the lock (BUG-A13), and everything from A5
onward still reproduce or stand as described, except that FEATURE-28 already exists as
`ask(details=...)`. BUG-31 is confirmed: the current reading is pinned by tests from 2023 but
was never intended. The architecture the
P1 entries describe (`_IoManager`, `make_repr_context`, `_REPR_CONTEXT_FACTORY`) no
longer exists; the units file carries current citations.

## Why these are listed separately from the channels feature

All of these were found while specifying that feature, and none of them is caused by it. Each is independently reproducible against the current tree and independently fixable. They are recorded here rather than folded into the feature so that a fix lands as a fix, visible on its own in the changelog, instead of being indistinguishable from a migration requirement in a release that already breaks the output API.

Two related items are deliberately **not** here because the feature does resolve them: a file-backed channel being gated by the default terminal's suspension counter, and heading separation depending on output written to a different destination. Both are committed behavior in the feature spec.

---

## P1 — Crashes and silently wrong behavior

### BUG-A1: first use of the output layer on a worker thread raises

- **Location:** `yuio/string.py:3056-3058` — `_StrBase.__str__` performs a function-scoped `import yuio.io` and calls `yuio.io.make_repr_context()`. That call constructs the process-wide `_IoManager`, which installs a `SIGCONT` handler at `yuio/io.py:4636-4659`. `signal.signal` only works on the main thread.
- **Affected surface:** wider than string conversion. The manager is built lazily on first use, so **any** first touch of the output layer from a worker thread raises — `yuio.io.info(...)`, `get_term()`, or a prompt, not only `str()`. String conversion is merely the most surprising route, because every lazily-formatted wrapper inherits `_StrBase` — `Format`, `Repr`, `TypeRepr`, `Stack`, `Link`, `Indent`, `Md`, `Rst`, `Hl`, `Wrap`, `WithBaseColor`, `Hr`, `Plural` (`yuio/string.py:3073-4323`) — so a plain f-string reaches it.
- **Expected:** converting a formatted value to a string is a pure formatting operation and works on any thread.
- **Actual:** `ValueError: signal only works in main thread of the main interpreter`, when the conversion is the first thing in the process to touch `yuio.io`.
- **Reproduction (verified, two routes):**
  ```
  uv run python -c "
  import concurrent.futures as cf, yuio.string
  with cf.ThreadPoolExecutor(1) as ex:
      ex.submit(lambda: str(yuio.string.Format('hello %s', 'world'))).result()
  "
  # ValueError: signal only works in main thread of the main interpreter

  uv run python -c "
  import concurrent.futures as cf, yuio.io
  with cf.ThreadPoolExecutor(1) as ex:
      ex.submit(lambda: yuio.io.info('hello')).result()
  "
  # ValueError: signal only works in main thread of the main interpreter
  ```
  The second route matters for scoping a fix: removing the upward import from the formatting layer closes the first and leaves the second.
- **Priority:** P1. An unhandled exception from an f-string or a `str()` call, in any program that formats a yuio value inside a thread pool before printing anything.
- **Note:** the `yuio/string.py` location is the released line's. On `feat/io-devices-and-channels` the function-scoped import is gone — `_StrBase.__str__` resolves its context through `yuio.string._REPR_CONTEXT_FACTORY`, which `yuio.io` fills when it is imported — so only the second reproduction below still constructs a manager, and neither raises, because that branch also carries the fix.

### BUG-A2: `str()` on a lazily-formatted value starts a background thread and replaces a signal handler

- **Location:** same call site as BUG-A1, `yuio/string.py:3056-3058`. Manager construction starts the `yuio_io_task_refresh` daemon thread, registers an `atexit` hook, and installs a `SIGCONT` handler (`yuio/io.py:4636-4659`).
- **Expected:** converting a value to a string has no process-level side effects.
- **Actual:** on the main thread it silently succeeds while starting a thread and replacing the default `SIGCONT` disposition.
- **Reproduction (verified):**
  ```
  uv run python -c "
  import threading, signal, yuio.string
  print([t.name for t in threading.enumerate()], signal.getsignal(signal.SIGCONT))
  str(yuio.string.Format('x %s','y'))
  print([t.name for t in threading.enumerate()], signal.getsignal(signal.SIGCONT))
  "
  # ['MainThread'] 0
  # ['MainThread', 'yuio_io_task_refresh'] <bound method _IoManager._on_sigcont ...>
  ```
- **Priority:** P1. Same root cause as BUG-A1 and fixed by the same change; listed separately because the symptom differs and a library starting threads from `__str__` is a problem even where it does not raise.
- **Note:** the channels feature's decision on how string conversion resolves its context removes the string-conversion route only. The hazard — a signal handler installed during lazy construction, on whatever thread gets there first — survives it. This defect therefore needs its own fix on every line it ships on, and is not closed by that work. Demonstrated on `feat/io-devices-and-channels`, which carries both: undoing the fix alone leaves `TestStrWithoutTheOutputLayer` green and reddens four of `TestFirstTouch`'s tests, and the reproduction above only reaches the manager once the upward import is put back too.

### BUG-A3: the `theme` argument is silently discarded on every path that accepts it

- **Location:** `yuio/io.py:726` — `theme = manager.theme` unconditionally rebinds the local before the parameter is ever read. The parameter is declared at `yuio/io.py:668` and documented at `yuio/io.py:689-691`.
- **Affected callers:** `yuio.io.make_repr_context(theme=...)`; `MessageChannel(theme=...)` (`yuio/io.py:2263`); `MessageChannel.make_repr_context()` (`yuio/io.py:2805-2821`); and `theme=` on every message method, which forwards through `raw` into the same function.
- **Expected:** per the docstring, "theme used to format the message. If not given, theme from `get_theme` is used" — so when it *is* given, it is used.
- **Actual:** the global theme is always used. The documented per-call and per-channel theme override has never had any effect.
- **Reproduction (verified):**
  ```
  uv run python -c "
  import yuio.io, yuio.theme
  t = yuio.theme.Theme()
  print(yuio.io.make_repr_context(theme=t).theme is t)          # False
  print(yuio.io.MessageChannel(theme=t).make_repr_context().theme is t)  # False
  "
  ```
- **Fix:** `theme = theme if theme is not None else manager.theme`.
- **Priority:** P1. Silently wrong behavior against documented semantics.
- **Test gap:** no test passes `theme=` to `raw`, `info`, `make_repr_context`, or the channel constructor; only `yuio.io.setup(theme=...)` is covered (`test/test_io.py:62,77,82`). A regression test is needed alongside the fix, or this recurs.

### BUG-A12: the logging bridge and the output lock are taken in opposite orders, and the process hangs

- **Where:** `yuio/io.py:4877-4881` (`Handler.emit`) against `yuio/io.py:5286-5288` (`_resume`), with the same shape at `yuio/term.py:810` and `:825`.
- **Verified**, reproduced in under eight seconds with a captured `faulthandler` traceback.
- **The inversion.** `Handler.emit` runs with `logging.Handler.lock` held and calls `_default_destination().print_direct(...)`, which takes `_IO_LOCK`. In the other direction, `_resume` runs under `_IO_LOCK` and emits `yuio._logger.warning("unequal number of suspends and resumes")`, which takes the handler lock. Two threads, opposite orders, no timeout anywhere.

  ```
  Thread-1: logging/__init__.py:1026 in handle      <- waiting for Handler.lock
            yuio/io.py:5287 in _resume              <- holding _IO_LOCK
  Thread-2: yuio/io.py:5181 in print_direct         <- waiting for _IO_LOCK
            yuio/io.py:4879 in emit
            logging/__init__.py:1027 in handle      <- holding Handler.lock
  ```

- **How a program reaches it.** A `yuio.io.Handler` has to be installed, which `yuio/app.py:1301` does for every application, and `yuio/__init__.py:268-278` does whenever internal logging is on — under `YUIO_DEBUG`, in development mode, and in any REPL session. Then any thread logging while another resumes a suspension is enough.
- **The invariant that is already half-kept.** No code may emit a log record or a warning while holding `_IO_LOCK`. The background updater honours it deliberately — its `except` at `yuio/io.py:5132` sits outside the `with _IO_LOCK` — so the rule exists in the codebase and is simply not enforced at the three sites above. The two in `yuio/term.py` are reached with both `_IO_LOCK` and `yuio.term._LOCK` held.
- **Fix shape for the deadlock alone:** move the three emissions outside their locked regions. No new primitive, and `_IO_LOCK` must stay re-entrant.
- **The deadlock is the visible instance of a larger problem, and the larger problem is the one to fix.** The output system is not re-entrant. `_IO_LOCK` is re-entrant *for the same thread*, which is not the same property: a signal handler that prints is admitted straight into a critical section the interrupted thread was halfway through, and observes or mutates partly-updated state rather than blocking. The code already knows this in one place — `_on_sigcont` (`yuio/io.py:5107-5111`) deliberately does not take the lock, because taking it in a handler would deadlock against a main thread holding it. Nothing generalises that. Emitting a log record under the lock is one way to re-enter; a signal handler is another, and the second is the harder one.
- **How to close it:** as its own feature with an investigation step of its own, not as a fix folded into something else. The three emission sites are worth knowing about but are not the boundary; the boundary is which operations may run re-entrantly and what they are allowed to touch.
- **Priority:** P1, and a release gate — this must be closed before 3.0 ships. It does not block the terminal-resolution work.
- **Relation to the terminal-resolution work.** Not caused by it, not fixed by it, and not blocking it. That work adds code to the `_IO_LOCK`-held region under three decisions — the stream takeover, the terminal interrogation, and the degraded-configuration report — so its plan carries the emission invariant above as a constraint on every work item. That keeps this work from adding legs to the hang; it is not a substitute for the re-entrancy investigation.

### BUG-A13: `TaskBase.set_status` prints under the output lock, taking a channel's write lock beneath it

- **Where:** `yuio/io.py:4283-4293` (`TaskBase.set_status`), against `yuio/io.py:3296-3298` (`MessageChannel._print`). `self._lock` is `_IO_LOCK` (`yuio/io.py:3689-3698`).
- **Verified**, by measurement rather than by a hang; see below.
- **The inversion.** On `feat/io-devices-and-channels` a `MessageChannel` serialises its own writes under a `_write_lock` of its own, and the ordering that split establishes is `_write_lock` before `_IO_LOCK` — a channel over a wrapped standard stream takes its write lock and then re-enters the output machinery through the wrapper, which takes `_IO_LOCK`. `set_status` runs the other way round: its whole body is `with self._lock:`, and the non-interactive branch calls `raw(self._widget, add_newline=True)` inside it, which reaches the default channel's `_print` and takes that channel's write lock under `_IO_LOCK`.
- **How a program reaches it.** The ordinary redirected-output path. With the error stream not a terminal the default channel is a plain `MessageChannel`, tasks are not drawn, and every status change prints — so `with yuio.io.Task(...)` alone is enough, twice per task.
- **Reproduction (verified):**
  ```
  uv run python -c "
  import io, sys
  sink = io.StringIO(); sys.stderr = sink; sys.stdout = io.StringIO(); sys.stdin = io.StringIO()
  import yuio.io
  held, real = [], yuio.io.MessageChannel._print
  def watching(self, msg, ctx, *, ignore_suspended):
      with self._write_lock:
          held.append(yuio.io._IO_LOCK._is_owned())
      real(self, msg, ctx, ignore_suspended=ignore_suspended)
  yuio.io.MessageChannel._print = watching
  yuio.io.setup(wrap_stdio=False)
  task = yuio.io.Task('Working'); task.done()
  sys.stderr, sys.stdout = sys.__stderr__, sys.__stdout__
  print(type(yuio.io.stderr).__name__, held, repr(sink.getvalue()))
  "
  # MessageChannel [True, True] '> Working - running\n> Working - done\n'
  ```
  Measured identically at `e2eb4c4` and at `be8b608`, so the inversion is the branch's, not this round's.
- **No live deadlock is known.** The cycle needs one channel reached on both orderings. The `_write_lock` → `_IO_LOCK` direction only exists through `_YuioOutputWrapper`, and `wrap_streams` installs a wrapper only on a stream that reaches the terminal tasks are drawn on — which is exactly the case where the default channel is a `_TtyChannel` that takes no write lock and `set_status` takes the widget branch instead of printing. The two directions therefore miss each other today, by a coincidence of two unrelated conditions rather than by design.
- **Fix shape:** the same one `_LogTaskChannel._print` already uses — decide under the lock, print outside it. `set_status` mutates widget state and detaches before it prints, so the print is the tail of the body and moves out without reordering anything else.
- **Priority:** P3 by symptom (nothing is known to hang), P2 by discipline: the ordering is the only thing keeping the write-lock split safe, and it is stated in the plan as one-directional while one shipped site runs it backwards. Related to BUG-A12, which is the same shape with the logging lock in place of the write lock.

## P2 — Documented behavior that does not happen

### BUG-A4: `MessageChannel._update_kwargs` is a documented extension hook that is never called

- **Location:** defined at `yuio/io.py:2275-2282`, advertised as an overridable protected member at `yuio/io.py:2236`. A repo-wide search finds no call site — only the definition and its own documentation entry.
- **Expected:** overriding it injects default keyword arguments into message calls, as documented.
- **Actual:** it is inert. `raw` instead resolves channel defaults through a fixed-whitelist closure at `yuio/io.py:2629-2649`, recognising only `ignore_suspended`, `term`, `to_stdout`, `to_stderr`, `theme`, `multiline`, `highlighted`, `max_depth`, `width`.
- **Reproduction:**
  ```
  grep -rn "_update_kwargs" yuio/ test/ examples/
  # only yuio/io.py:2236 (docs) and yuio/io.py:2275 (definition)
  ```
- **Suggested fix:** delete it and its documentation entry rather than wiring it up. The real extension points are `_make_ctx`, `_get_indent`, and `_print`, which have three in-repo implementations between `SuspendOutput`, `_LogTaskChannel`, and the test subclasses at `test/test_io.py:3450,3466,3487`. Wiring up a fourth, weaker path would add a way to bypass hooks that already handle the case correctly.
- **Priority:** P2. A user following the documentation writes an override that never runs, with no error.
- **Resolved** on `feat/io-devices-and-channels`, by the suggested fix: the method and its documentation entry are gone, and the changelog entry that described the hook now says it was removed.

### BUG-A5: `MessageChannel`'s documented extension contract spans four undocumented subsystems

- **Location:** the "Protected members" documentation at `yuio/io.py:2232-2239` names three hooks. Reproducing what the in-repo subclass actually does requires knowing: that a formatting context's `width` is a mutable public attribute that can be assigned after construction, bypassing the `with_settings` API designed for it (`yuio/io.py:3880` against `yuio/string.py:2700`); `Task._lock` (`yuio/io.py:3181`); `Task._widgets_are_displayed()`; `LogTask._widget.append_log_line` (`yuio/widget.py:4989`); and `Task._request_update()` (`yuio/io.py:3165`), which reaches back into the global manager.
- **Expected:** the documented hooks are sufficient to write a subclass.
- **Actual:** none of the five dependencies above appears in `MessageChannel`'s documentation.
- **Priority:** P2. Partly addressed by the channels feature, which narrows the hook signatures; the coupling to `Task`/`LogTask` internals is separate and would be better served by a narrow method on `LogTask` than by a channel-side contract.

---

## P3 — Structural cleanup, no user-visible symptom

### BUG-A6: `get_msg_decoration` is open-coded seven times where a wrapper already exists

- **Location:** `yuio/widget.py:4862-4907` spells out `rc.theme.get_msg_decoration(name, is_unicode=rc.term.is_unicode)` inline, seven times. `RenderContext.get_msg_decoration` (`yuio/widget.py:844-850`) already does exactly this, and is itself character-for-character identical to `ReprContext.get_msg_decoration` (`yuio/string.py:2339-2345`).
- **Suggested fix:** call `rc.get_msg_decoration(name)` at the seven sites. That removes the third copy; the remaining two are on types in different layers with no shared client and are better left duplicated than abstracted.
- **Priority:** P3. Pure refactor, no behavior change.

### BUG-A7: `yuio.theme` participates in an import cycle held open only by a function-scoped import

- **Location:** `yuio/theme.py:1780-1781` imports `yuio.config` and `yuio.parse` inside `load()`. The full edge set is `theme → config → cli/parse → widget → theme` (`yuio/config.py:441,443`, `yuio/parse.py:487`, `yuio/widget.py:156`). It is inert today only because the first edge is function-scoped and gated on `YUIO_THEME_PATH`.
- **Context:** the code it serves is marked in-source as beta and unreleased ("loading themes from json is beta, don't use it yet").
- **Suggested fix:** relocate the JSON theme loader to a module that already sits above `config` in the graph, so `yuio.theme.load` needs no upward import; or delete the loader if it is not going to ship, which removes the cycle outright.
- **Priority:** P3 today, blocking if the JSON loader is released. Do not bundle with the channels work; different module, unrelated feature, no dependency in either direction.

### BUG-A8: `Theme`'s colour cache is cleared by a public method with no synchronisation

- **Location:** `yuio/theme.py:1011-1029` — `set_color` clears `__color_cache` and drops the cached colour tree. `get_theme()` returns the live manager theme by reference (`yuio/io.py:648-660`), and the same object is read continuously by the background render thread through `RenderContext._theme`.
- **Expected:** unclear; no thread-safety contract is documented for `Theme`.
- **Actual:** a public mutation races a background reader. The one in-repo caller (`yuio/theme.py:1847`) runs during construction, before the theme is published, so no failure has been observed.
- **Suggested fix:** document the invariant — a theme handed to `setup()` is not mutated afterwards — rather than adding a lock to the hottest read path in the render loop.
- **Priority:** P3. Failure mode is a stale cached colour, not corruption. Revisit if free-threaded builds enter the support matrix.

### BUG-33: `Theme`'s recursion sentinel misfires when two threads first read the same colour path

- **Location:** `yuio/theme.py` — `Theme.__get_color` writes `None` into `__color_cache` before resolving a path, so a re-entrant lookup of the same path detects recursion (`warnings.warn(f"recursive color path {path!r}", RecursiveThemeWarning)` and `Color.NONE`). The resolution itself (`__parse_path`, `__get_color_in_loc`) runs Python code, so the interpreter can switch threads between the sentinel write and the final write.
- **Affected surface:** the adapted stderr theme is shared by the render thread (`yuio_io_task_refresh`) and whichever thread formats a message, so the first lookup of a path can race between them.
- **Expected:** a concurrent first read of the same path waits for or recomputes the colour.
- **Actual:** the second reader sees the `None` sentinel, emits a spurious `RecursiveThemeWarning`, and renders that one read without colour. Reproduction needs an interpreter switch inside the resolution window; none has been captured, the failure mode is derived from reading the code.
- **Fix direction:** store the resolving thread's identity instead of `None`, so only a same-thread re-entry counts as recursion and another thread computes the colour itself (the cache write is idempotent). No lock on the read path.
- **Priority:** P3 — rare, and the visible symptom is one uncoloured line plus a warning. Related to BUG-A8, which covers mutation through `set_color`.

### BUG-A9: `get_tty()` rebuilds a `Term` on every call over cached streams

- **Location:** `yuio/term.py:487-512` constructs a fresh `Term` per call via `get_term_from_stream`, though `_TTY_OUTPUT`/`_TTY_INPUT` are cached module globals (`yuio/term.py:107-113`). Meanwhile `manager.term`/`_out_term`/`_err_term` are built once and held for the process lifetime (`yuio/io.py:4540-4547`).
- **Expected:** one lifetime discipline for one type, or documentation of why there are two.
- **Actual:** the interactive-input path treats `Term` as ephemeral while the rest of the library treats it as a long-lived singleton.
- **Priority:** P3. No incorrect behavior; noted because a reader of `Term`'s docstring would not predict it.

### BUG-A11: the string layer's context factory is a private slot the output layer pokes

- **Location:** `yuio/string.py:3056-3060` declares `_REPR_CONTEXT_FACTORY`, and `yuio/io.py`'s last statement assigns into it from outside. This is the shape the channels feature's `D26` chose to replace the upward function-scoped import; it works, and the smell is what it says about the boundary rather than anything it does wrong.
- **Two things are off.** A module writes another module's private global rather than calling a declared entry point, so nothing in `yuio/string.py` tells a reader who fills the slot or when. And the direction is still a dependency, only inverted: `yuio.string` cannot render the way the program renders unless `yuio.io` has been imported.
- **What the output layer actually supplies is smaller than it looks.** `_make_repr_context` takes exactly two things from it — the default destination's `theme` and its `term`. Width is not one of them; that comes from `yuio.term.get_tty_size`, which `yuio.string` already imports. So the slot exists to carry process-wide *policy*, not machinery.
- **Why the obvious fix does not work.** `yuio.string` already imports both `yuio.term` and `yuio.theme`, so it looks able to build its own context. It cannot do so for free: the theme needs a term (`yuio.theme.load(term, ...)` at `yuio/theme.py:1762`, and `Theme.get_msg_decoration(..., is_unicode=)` at `:976` branches on it), and asking `yuio.term` for a real one runs `_prepare_tty`, which opens `/dev/tty` and registers an `atexit` closer. That is the same class of defect as `BUG-A2` — a side effect on `str()` — in a smaller size. Measured:
  ```
  after import yuio.string:       _TTY_SETUP_PERFORMED = False
  after str(Format('hello %s')):  _TTY_SETUP_PERFORMED = False
  after get_term_from_stream(..): _TTY_SETUP_PERFORMED = True
  ```
- **Options, in increasing cost.**
  - **A.** Keep the inversion, replace the attribute poke with `yuio.string.set_repr_context_factory(...)`. Removes the reach-in, not the dependency.
  - **B.** Move the policy into `yuio.term`, which already owns process-wide terminal state (`_TTY_OUTPUT`, `_COLOR_SUPPORT`, `_TERMINAL_THEME` are module globals there) and which `yuio.string` already imports. `yuio.io.setup` writes it; no upward dependency remains. Needs a decision on what unset means — capability-free, which is what `D26` settled and keeps `str()` free of side effects, or lazily from `sys.stderr`, which renders better and puts `_prepare_tty` back on the conversion path. Either way it changes a committed decision.
  - **C.** `B`, but storing the term and theme rather than a callable. Rejected on inspection: a snapshot drifts whenever the default destination is replaced without going through `setup`, which the suite does routinely, and `test_a_later_setup_changes_what_the_next_conversion_renders` is what would catch it.
- **The publication-ordering hazard is orthogonal.** Any callable closing over `yuio.io`'s globals has to be published as that module's last statement whichever module holds the slot, since it is callable from another thread the moment it lands. Moving the slot would not have prevented the `NameError` the channels work hit, and `test_the_registration_is_the_last_thing_the_module_does` pins the rule independently of where the slot lives.
- **Priority:** P3. No user-visible symptom; the current shape is correct and pinned. Deferred by the author for a design pass of its own.

### BUG-A12: unexpected behavior when copying configs with files that involve a union with sub-configs

Yuio used to disallow optional nested configs or configs not on top level of a type; i.e.: `field: SubConfig | U | V`, or `field: SubConfig | None`, or `field: list[SubConfig]`. It now defaults to parsing them as JSON, and that makes things weird:

```python
class C(Config):
    inner: SubConfig | Literal["skip"] | None
```

- `inner` will not be copied when calling `copy(config)` or deep-merged when running `update`;
- `inner` will be parsed as JSON, but it *looks* as if it should be an inner config with the usual semantics.

These are not necessarily bad things, but current API is a bit confusing.

Also, config validation needs to be able to access parsing/error context.

A type alias is another route into the same class of issue. With `type Sub = SubConfig`
and a field `sub: Sub`, the field is a leaf: `_update_defaults` strips `Annotated` but never
resolves aliases before the `is_subconfig` check (`yuio/config.py:521`), so the parser becomes
`ConfigParser(Sub)`. Loading from a file works, the CLI gets one `--sub` option taking a JSON
string, and `copy`/`update` treat it as a plain value. Before alias support landed, the same
declaration failed at class creation with `unsupported type`, so the shape change is now silent.
Whatever semantics the union case settles on should apply here too, and resolving aliases before
the check is the obvious first step.

### FEATURE-A13: allow customising keys which contain fields when reading a config from a file

E.g.:

```python
class C(Config):
    condition: str | None = field(default=None, config_key="if")
```

### FEATURE-A14: handle `type T = ...` syntax when deriving parsers

Python's new `type` syntax makes a new type (`typing.TypeAliasType`), and Yuio fails to infer parsers for such types. We need to decide whether to allow falling back to unwrapping them if specific parser is not registered. E.g. should `type T = int` parse as `int` the same way `T: TypeAlias = int` does?

### FEATURE-A15: simpler parser registration

Reduce boilerplate when registering parser for a simple type. Proposed API:

```python
class Foo:
    ...

register_type_hint_conversion_for(Foo, lambda ty, origin, args: FooParser())
```

Need to think about collections and generics:

```python
class Foo[T]:
    ...

register_type_hint_conversion_for(
    # Foo,  # Or Foo[T], or Foo[Any]?
    ...
)
```

### FEATURE-A16:

`yuio.ty.Dir` expects an existing dir, but consumers often need non-existent one. Make Dir accept both, add Existing and NonExistent variants.

### FEATURE-A17:

Parsing error/context with both path and position set. When parsing a string within a config file, e.g.:

```yaml
key:
  subkey: 'value:value'
```

```txt
Error at config.yaml, in key.subkey:
  value:value
        ~~~~~
  Expected int or something, found 'value'
```

In fact, what if we add a proper class for an issue, its notes, code listing, etc., that renders similar to rustc errors?

### SMELL-A18: widget color paths are chosen by the caller or dropped outright

Two places work around the theme's path model instead of using it; both want a re-evaluation of how color paths compose before they get a real fix.

- **Location:** `yuio/widget.py:1820` — the inline help bar renders a `yuio.desc.Desc` node as plain text under `menu/text/help_info:help`. The node's own `hl/value:sh-usage` and `hl/punct:sh-usage` colors are the full-strength highlighting colors, far too loud for a muted one-line bar, and there is no way to ask for "this node, but in the bar's palette". The `F1` menu keeps the node's colors.
- **Location:** `yuio/widget.py:2618` and `yuio/widget.py:2677` — `Line` and `Text` take `decoration_color_path` because the widget cannot derive the decoration's color from `decoration_path`; `yuio/io.py:1815` and `yuio/io.py:1823` pass `menu/decoration:question` and `menu/decoration:question/error` by hand. `Input` instead hardcodes `menu/decoration:input` at `yuio/widget.py:3392`, so the two widgets disagree on who picks the color.
- **Expected:** a theme-level answer, such as a context that re-roots `hl/*` paths under the bar's base, or a decoration-to-color mapping, so neither the stripping nor the second parameter is needed.
- **Impact:** none for the defaults; a theme that styles `hl/value` or `menu/decoration` differently from the question's decoration has to know these two spots exist

### Report-19

Two candidates for your yuio feature requests, besides the colour-tag wrapping:
- Trailing space: a wrapped And/Or list can leave a trailing space at the end of a line. It's visible above after "use promql, ".
- Punctuation after a code span: it can start a wrapped line. That's why the refusals avoid it.
- `<c path>` wraps, and paths wrap badly

Completion generation failed with directory for .zprofile missing. Also, other tools write completions to .local/share/zsh/site-functions/

### FEATURE-A20:

Better API for Enum/Literal/OneOf parsers: support option help, comments, etc.

### FEATURE-A21:

Discover docs from base classes, for inherited fields and enum options.

### FEATURE-A22:

Config that tracks where each option came from: file, possibly position. Support this for configs that can do imports as well.

### FEATURE-A23:

Better or more widgets: non-inline help for options, custom options, choice that only shows selected options and has "add" and "add custom" commands.

### FEATURE-A24:

An option to select custom widget for `ask`.

### ISSUE-25:

`--interactive` clashes with existing CLI options, and isn't really needed. Remove it, users can disable interactivity themselves.

### FEATURE-26:

Support scenarios for flags like `--yes`, which switch default non-interactive answers from `False` to `True`. This is distinct
from non-interactive mode, although most CLIs will chose to disable interactivity when `--yes` is given.

### BUG-27

`TERM=dumb` should be dumb even when `COLORTERM` is set.

### FEATURE-28:

Support explanation text under `ask`.

### FEATURE-29:

Ask allows gracefully quetting on `esc`. This should not interfere with widget's own `esc` binding, so a widget should be able to swallow events.

### FEATURE-30:

Async(-ish) widgets: redraw widget every `_update_rate_us` even if there are no events; allow computing complletions asynchronously.

### BUG-31

Timedelta parser parses `5:00` as 5 hours, not 5 minuts. Also, negative timedeltas parse and render hella confusing: -1d 05:00:00 is `timedelta(days=-5, hours=5)`, not `-timedelta(days=5, hours=5)`. And I'm not sure how it should work.

### FEATURE-32:

Add description for suffixed timedelta form: `5m`, `1d`, `3s`.
