# yuio source bugs — output & formatting subsystem

Bugs and structural gaps in the **yuio library source** (`io`, `string`, `term`, `widget`, `theme`), found while auditing the output model during the [IO channels and shared destinations](io-devices-and-channels/feature-specification.md) planning work. Companion to [yuio-source-bugs.md](yuio-source-bugs.md), which covers the documentation and parser subsystem.

Every item below is grounded in a `file:line` citation against the current working tree, and each one marked **verified** was reproduced by execution, with the command shown. Line numbers were current at the time of writing; re-verify before editing, as they drift.

**Environment / how to check:** the package is at `yuio/` under the repo root; run code with `uv run python -c "..."`; run tests with `poe test` (Python 3.14) or `tox`.

Priorities are the reporter's estimate: **P1** = crash or silently wrong behavior on ordinary input; **P2** = documented behavior that does not happen, or a documented extension point that does not work; **P3** = structural cleanup with no user-visible symptom.

## Why these are listed separately from the channels feature

All of these were found while specifying that feature, and none of them is caused by it. Each is independently reproducible against the current tree and independently fixable. They are recorded here rather than folded into the feature so that a fix lands as a fix, visible on its own in the changelog, instead of being indistinguishable from a migration requirement in a release that already breaks the output API.

Two related items are deliberately **not** here because the feature does resolve them: a file-backed channel being gated by the default terminal's suspension counter, and heading separation depending on output written to a different destination. Both are committed behavior in the feature spec.

---

## P1 — Crashes and silently wrong behavior

### BUG-A1: first use of the output layer on a worker thread raises

- **Location:** `yuio/string.py:3056-3058` — `_StrBase.__str__` performs a function-scoped `import yuio.io` and calls `yuio.io.make_repr_context()`. That call constructs the process-wide `_IoManager`, which installs a `SIGCONT` handler at `yuio/io.py:4636-4659`. `signal.signal` only works on the main thread.
- **Affected surface:** wider than string conversion. The manager is built lazily on first use, so **any** first touch of the output layer from a worker thread raises — `yuio.io.info(...)`, `get_term()`, or a prompt, not only `str()`. String conversion is merely the most surprising route, because every lazily-formatted wrapper inherits `_StrBase` — `Format`, `Repr`, `TypeRepr`, `Stack`, `Link`, `Indent`, `Md`, `Rst`, `Hl`, `Wrap`, `WithBaseColor`, `Hr`, `Plural` (`yuio/string.py:3066-4233`) — so a plain f-string reaches it.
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
- **Note:** the channels feature's decision on how string conversion resolves its context removes the string-conversion route only. The hazard — a signal handler installed during lazy construction, on whatever thread gets there first — survives it. This defect therefore needs its own fix on every line it ships on, and is not closed by that work.

### BUG-A3: the `theme` argument is silently discarded on every path that accepts it

- **Location:** `yuio/io.py:725` — `theme = manager.theme` unconditionally rebinds the local before the parameter is ever read. The parameter is declared at `yuio/io.py:668` and documented at `yuio/io.py:689-691`.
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

---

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

### BUG-A9: `get_tty()` rebuilds a `Term` on every call over cached streams

- **Location:** `yuio/term.py:487-512` constructs a fresh `Term` per call via `get_term_from_stream`, though `_TTY_OUTPUT`/`_TTY_INPUT` are cached module globals (`yuio/term.py:107-113`). Meanwhile `manager.term`/`_out_term`/`_err_term` are built once and held for the process lifetime (`yuio/io.py:4540-4547`).
- **Expected:** one lifetime discipline for one type, or documentation of why there are two.
- **Actual:** the interactive-input path treats `Term` as ephemeral while the rest of the library treats it as a long-lived singleton.
- **Priority:** P3. No incorrect behavior; noted because a reader of `Term`'s docstring would not predict it.
