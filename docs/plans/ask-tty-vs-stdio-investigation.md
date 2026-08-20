# Investigation: Why `ask()` uses the TTY, and where else the TTY is used

Investigation report answering a design-history question. Read the Summary, then the two answer sections. The Follow-Ups section lists four small discrepancies found along the way. None of them is a commissioned fix.

## Summary

- **Answer to "why":** `ask()` opens `/dev/tty` so it reaches a human even when `stdin` is redirected (E3). Before commit `44dc022`, it read from `sys.stdin` instead: a piped `stdin` made it fall back or raise, even when a live terminal was attached (E6).
- **Answer to "where else":** `get_tty()` has five call sites in library code: four interactive (`ask`, `wait_for_user`, `edit`, `shell`) and one diagnostic (`dbg`) (E10). Everything else in yuio, including all normal message output and task rendering, uses a `Term` built from `stderr` (E9).
- **Why correct:** The rationale is stated in the `ask()` docstring and confirmed independently by diffing `_ask()` before and after the commit that introduced it (E3, E6).
- **Validation outcome:** Validation confirmed the rationale and the call-site map. It corrected two framing points: the "documented in two places" claim is one statement duplicated by one commit (V7), and `_IoManager` builds three `Term` objects rather than two (V3).
- **Remaining risks:** The rationale rests on first-party docstrings plus behavioral inference; no ADR, issue, or changelog entry exists (V7, V8). See Confidence Assessment.

## The two questions investigated

Two things were asked about yuio's interactive input and output:

1. Why does `ask()` read and write a TTY instead of `sys.stdout` or `sys.stderr`?
2. Is the TTY used anywhere else in the codebase?

Both are design-history questions about working code. Nothing is broken, and no bug report prompted this.

## Why `ask()` uses the TTY

`ask()` talks to a person, so it needs a channel the user cannot accidentally redirect away. The `ask()` docstring says this directly:

```
:func:`ask` is designed to interact with users, not to read data. It uses
``/dev/tty`` on Unix, and console API on Windows, so it will read from
an actual TTY even if ``stdin`` is redirected.
```

That note sits at `yuio/io.py:1430-1438` (E3). A matching rule for everything else lives in the `get_tty()` docstring at `yuio/term.py:497-503` (E4). It says to prefer `stderr` for normal output, because users expect to redirect a program's messages. It reserves `/dev/tty` for passwords and other input that must not be redirected.

The behavior before the change proves the rationale rather than merely asserting it. In the commit's parent, `_ask()` called `make_repr_context()` with no `term` argument, so it used the same `stderr`-derived terminal as ordinary output. It gated interaction on `can_query_user`, which required `istream_interactive_support >= InteractiveSupport.INTERACTIVE` on `sys.stdin` (E6). Piping anything into the program therefore disabled prompting even with a live terminal attached. Opening `/dev/tty` removes that coupling: a program can read data on `stdin` and still ask its user a question.

A second motivation is named in the commit subject itself, `Work directly with TTYs, handle moves from foreground to background and back` (E5). Owning the terminal device lets yuio compare its process group against the terminal's foreground group and stop itself cleanly instead of blocking or corrupting a background shell (E8):

```python
if not yuio.term._is_foreground(ctx.term.ostream):
    warning(
        "User input is requested in background process, use `fg %s` to resume",
        os.getpid(),
        ctx=ctx,
    )
    yuio.term._pause()
```

None of this reasoning was written down outside those two docstrings. The commit message is a single subject line with no body, no issue reference, and no changelog entry (E5, V8). No ADR or planning document discusses it either (V7).

## Where else the TTY is used

Five call sites in library code reach the TTY, and only through `get_tty()`:

| Call site | Purpose |
|---|---|
| `yuio/io.py:1529` | `ask()` |
| `yuio/io.py:1821` | `wait_for_user()` |
| `yuio/io.py:1972` | `edit()` |
| `yuio/io.py:2098` | `shell()` |
| `yuio/dbg.py:318` | diagnostic report |

The first four are the interactive entry points, and they share one gate, `_can_query_user()` (E13). The fifth only warms the cache so the diagnostic report can dump terminal state. One test calls `get_tty()` as well, at `test/test_term.py:394` (V2).

Two other places read the cached handles `_TTY_OUTPUT` and `_TTY_INPUT` without going through `get_tty()`: the diagnostic report at `yuio/dbg.py:319-320`, and the test fixtures in `conftest.py`, `test/conftest.py`, and `test/test_term.py` (E16). A refactor of `get_tty()` alone would miss those.

Everything else uses `stderr`. `_IoManager` builds its terminals from the standard streams at startup, and normal output goes through the `stderr`-derived one (E9):

```python
self._out_term = yuio.term.get_term_from_stream(orig_stdout(), sys.stdin, allow_env_overrides=True)
self._err_term = yuio.term.get_term_from_stream(orig_stderr(), sys.stdin, allow_env_overrides=True)
self._term = term or self._err_term
```

So `info()`, `warning()`, `error()`, task progress bars, and the `logging` handler all write to `stderr` by default, while the four interactive functions write to the terminal device. Widgets do not choose: they render to whatever `Term` their caller hands them, which is the TTY one when `ask()` is the caller (E18).

The split is not configurable. `setup(term=...)` overrides only `manager._term`, and the four interactive functions never consult `manager.term`, so there is no supported way to point `ask()` at the default output terminal (V3).

### What happens when there is no TTY

`_find_tty()` opens the device once per process and caches it (E2). On POSIX it opens `/dev/tty` read-write and uses the same file object for both directions; on Windows it opens `CONIN$` and `CONOUT$`:

```python
fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
file_io = io.FileIO(fd, "w+")
file_io.name = "/dev/tty"
tty_in = tty_out = closer.enter_context(io.TextIOWrapper(file_io))
```

If that fails, it falls back to whichever of `stderr` then `stdout` is itself a terminal, and to `stdin` for input (E11). When nothing is a terminal, or when `detect_ci()` matches (E12), `Term.is_tty` is false and `_can_query_user()` returns false. `ask()` then returns the supplied default, or raises `UserIoError`, without touching any stream (E13).

## Follow-ups worth considering

Four small discrepancies surfaced during the investigation. Each is independent of the design question and none is urgent.

1. **The `get_tty()` fallback docstring names the wrong stream.** It says the fallback is `stdin`/`stdout`, but the code prefers `stderr` and never falls back to `stdout` as the final target. The existing parametrized test at `test/test_term.py:330-397` proves the stderr-first order (E17, V4).
2. **The prompt summary line can land somewhere the user cannot see it.** In widget mode, `ask()` renders on the TTY. It prints its final "question: answer" record to the default `stderr`-derived terminal instead, marked by its own comment `# note: print to default terminal, not to tty` (E14). With `stderr` redirected and a terminal attached, that line goes to the log file. The non-widget path has no such split.
3. **No test can catch a regression in that split.** The test harness points `_TTY_OUTPUT`/`_TTY_INPUT` and the manager's term at the same buffer. Both paths write to one place, so a change at `yuio/io.py:1606` would pass silently (V5).
4. **`edit()` and `shell()` pin the child's stdin and stdout to the TTY but not its stderr** (E15). A redirected parent `stderr` sends the editor's or shell's error output to the log file rather than the visible terminal.

## Evidence Summary

Every item below is codebase evidence, verified against the current working tree.

### E1: `ask()` resolves its terminal through `get_tty()` unconditionally

- **Source:** `yuio/io.py:1529`
- **Finding:**
  ```python
  ctx = make_repr_context(term=yuio.term.get_tty())
  ```
- **Relevance:** Single branch point selecting the stream for the whole call. It runs before any interactivity check, so no configuration reroutes it.

### E2: `_find_tty()` opens the terminal device directly

- **Source:** `yuio/term.py:652-689`
- **Finding:**
  ```python
  if os.name == "nt":
      file_io_in = io._WindowsConsoleIO("CONIN$", "r")
      tty_in = closer.enter_context(io.TextIOWrapper(file_io_in, encoding="utf-8"))
      file_io_out = io._WindowsConsoleIO("CONOUT$", "w")
      tty_out = closer.enter_context(io.TextIOWrapper(file_io_out, encoding="utf-8"))
  else:
      fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
      file_io = io.FileIO(fd, "w+")
      file_io.name = "/dev/tty"
      tty_in = tty_out = closer.enter_context(io.TextIOWrapper(file_io))
  ```
- **Relevance:** The only place in the repo that opens a terminal independently of the standard streams. Guarded by `_TTY_SETUP_PERFORMED` and `_LOCK`, so it runs once per process.

### E3: The `ask()` docstring states the redirection rationale

- **Source:** `yuio/io.py:1430-1438`
- **Finding:**
  ```
  .. note::

      :func:`ask` is designed to interact with users, not to read data. It uses
      ``/dev/tty`` on Unix, and console API on Windows, so it will read from
      an actual TTY even if ``stdin`` is redirected.

      When designing your program, make sure that users have alternative means
      to provide values: use configs or CLI arguments, allow passing passwords
      via environment variables, etc.
  ```
- **Relevance:** The most direct statement of intent. Duplicated word for word at `docs/source/by_example/interactive_things.rst:252-260`.

### E4: The `get_tty()` docstring states the complementary rule for normal output

- **Source:** `yuio/term.py:497-503`
- **Finding:**
  ```
  .. note::

      Prefer using ``stderr`` for normal IO: your users expect to be able to redirect
      messages from your program.

      Only use ``/dev/tty`` for querying passwords or other things that must not
      be redirected.
  ```
- **Relevance:** Establishes that redirectable `stderr` and non-redirectable `/dev/tty` are two tools for two jobs. This is the clearest statement of the split.

### E5: One commit introduced the approach, with no supporting record

- **Source:** commit `44dc02204ad810af477739803e04eaebcb96d0a5`
- **Finding:**
  ```
  Author: Tamika Nomara <taminomara@gmail.com>
  Date:   Wed Dec 31 07:34:21 2025 +0400

      Work directly with TTYs, handle moves from foreground to background and back
  ```
- **Relevance:** Subject line only, no body, no issue or PR trailer. `git log --all -S"/dev/tty"` returns this commit plus two later ones that only add tests and docs, so this is the origin.

### E6: Before the commit, `ask()` read from `sys.stdin` and broke under redirection

- **Source:** `git show 44dc022^:yuio/io.py:1408`, `git show 44dc022^:yuio/term.py:310-318`
- **Finding:**
  ```python
  ctx = make_repr_context()
  ```
  ```python
  @property
  def can_query_user(self) -> bool:
      return (
          self.istream_interactive_support >= InteractiveSupport.INTERACTIVE
  ```
- **Relevance:** The behavioral proof of the rationale. `_ask()` used the default `stderr`-derived terminal and gated on `sys.stdin` being interactive, so piping input disabled prompting even with a live terminal attached.

### E7: The commit removed the `InteractiveSupport` capability model

- **Source:** `git show 44dc022 -- yuio/term.py`
- **Finding:**
  ```python
  class InteractiveSupport(enum.IntEnum):
      NONE = 0
      BACKGROUND = 1
      INTERACTIVE = 2
  ```
- **Relevance:** Removed and replaced by boolean `ostream_is_tty`/`istream_is_tty` plus `get_tty()`. Confirms a real migration from stream-derived capability detection to explicit device opening.

### E8: Foreground detection and self-suspension

- **Source:** `yuio/io.py:1561-1567`, `yuio/term.py:947-951`, `yuio/term.py:995-996`
- **Finding:**
  ```python
  if not yuio.term._is_foreground(ctx.term.ostream):
      warning(
          "User input is requested in background process, use `fg %s` to resume",
          os.getpid(),
          ctx=ctx,
      )
      yuio.term._pause()
  ```
  ```python
  def _is_foreground(stream: _t.TextIO | None) -> bool:
      try:
          return stream is not None and os.getpgrp() == os.tcgetpgrp(stream.fileno())
      except Exception:
          return False

  def _pause():
      os.kill(os.getpid(), signal.SIGTSTP)
  ```
- **Relevance:** The second rationale strand, named in the commit subject. `os.tcgetpgrp` needs a terminal file descriptor, so this capability depends on owning the device.

### E9: `_IoManager` builds its terminals from the standard streams

- **Source:** `yuio/io.py:4540-4547`
- **Finding:**
  ```python
  self._out_term = yuio.term.get_term_from_stream(
      orig_stdout(), sys.stdin, allow_env_overrides=True
  )
  self._err_term = yuio.term.get_term_from_stream(
      orig_stderr(), sys.stdin, allow_env_overrides=True
  )
  self._term = term or self._err_term
  ```
- **Relevance:** Normal output defaults to `stderr` and never to the terminal device. This is the other half of the split.

### E10: Five `get_tty()` call sites in library code

- **Source:** `yuio/io.py:1529`, `yuio/io.py:1821`, `yuio/io.py:1972`, `yuio/io.py:2098`, `yuio/dbg.py:318`
- **Finding:**
  ```
  yuio/io.py:1529:    ctx = make_repr_context(term=yuio.term.get_tty())
  yuio/io.py:1821:    ctx = make_repr_context(term=yuio.term.get_tty())
  yuio/io.py:1972:    term = yuio.term.get_tty()
  yuio/io.py:2098:    term = yuio.term.get_tty()
  yuio/dbg.py:318:    yuio.term.get_tty()
  ```
- **Relevance:** The complete answer to "where else". `ask`, `wait_for_user`, `edit`, `shell`, and the diagnostic report. One more at `test/test_term.py:394`.

### E11: Fallback chain when the device cannot be opened

- **Source:** `yuio/term.py:684-689`, `yuio/term.py:507-512`
- **Finding:**
  ```python
  for stream in (__stderr, __stdout):
      if stream is not None and _output_is_tty(stream):
          _TTY_OUTPUT = stream
          break
  if __stdin is not None and _input_is_tty(__stdin):
      _TTY_INPUT = __stdin
  ```
  ```python
  _prepare_tty()
  ostream = _TTY_OUTPUT or __stderr
  istream = _TTY_INPUT or __stdin
  assert ostream is not None
  assert istream is not None
  ```
- **Relevance:** `stderr` is tried before `stdout`, and `stderr` is the final safety net. Covered by the parametrized `test_find_tty` at `test/test_term.py:330-397`.

### E12: Detected CI forces the terminal to report as non-interactive

- **Source:** `yuio/term.py:554`, `yuio/term.py:569-570`
- **Finding:**
  ```python
  ostream_is_tty=output_is_tty and not in_ci,
  istream_is_tty=input_is_tty and not in_ci,
  ```
- **Relevance:** Even a successfully opened, genuinely interactive terminal is treated as non-interactive under CI environment variables, so `ask()` takes the default or raises.

### E13: `_can_query_user()` gates every interactive entry point

- **Source:** `yuio/io.py:1776-1783`, `yuio/io.py:1531-1537`
- **Finding:**
  ```python
  def _can_query_user(term: yuio.term.Term):
      return (
          # We're attached to a TTY.
          term.is_tty
          # On Windows, there is no way to bring a process to foreground (AFAIK?).
          # Thus, we need to check if there's a console window.
          and (os.name != "nt" or yuio.term._is_foreground(None))
      )
  ```
  ```python
  if not _can_query_user(ctx.term):
      # TTY is not available.
      if default_non_interactive is yuio.MISSING:
          default_non_interactive = default
      if default_non_interactive is yuio.MISSING:
          raise UserIoError("Can't interact with user in non-interactive environment")
      return default_non_interactive
  ```
- **Relevance:** Non-interactive environments never reach a read or a write. `wait_for_user`, `edit`, and `shell` share the same gate.

### E14: The widget path prints its summary line to a different stream than it rendered on

- **Source:** `yuio/io.py:1605-1606`
- **Finding:**
  ```python
  # note: print to default terminal, not to tty
  s.info(prompt, tag="question")
  ```
- **Relevance:** The comment marks this as deliberate. The call passes no `term=`, so it resolves to `manager.term`, the `stderr`-derived one, while the widget drew on the TTY. The non-widget path passes `term=term` explicitly at `yuio/io.py:1658-1660` and has no split.

### E15: `edit()` and `shell()` pin two of the child's three streams to the TTY

- **Source:** `yuio/io.py:2019-2024`, `yuio/io.py:2201-2206`
- **Finding:**
  ```python
  with SuspendOutput():
      res = subprocess.run(
          args,
          shell=shell,
          stdin=term.istream.fileno(),
          stdout=term.ostream.fileno(),
      )
  ```
- **Relevance:** No `stderr=` argument, so the child inherits the parent's file descriptor 2, which may be redirected while stdin and stdout point at the terminal.

### E16: The cached handles are read directly outside `get_tty()`

- **Source:** `yuio/dbg.py:319-320`, `conftest.py:20-34`, `test/conftest.py:212-253`, `test/test_term.py:319-322`
- **Finding:**
  ```python
  report.items.append(("tty output", repr(getattr(yuio.term, "_TTY_OUTPUT", None))))
  report.items.append(("tty input", repr(getattr(yuio.term, "_TTY_INPUT", None))))
  ```
  ```python
  yuio.term._TTY_OUTPUT = term.ostream
  yuio.term._TTY_INPUT = term.istream
  ```
- **Relevance:** `_TTY_OUTPUT` and `_TTY_INPUT` are annotation-only at `yuio/term.py:109-110`, so the names do not exist until `_find_tty()` runs. That is why fixtures use `hasattr` and `del`. Tests bypass device opening entirely by seeding these globals.

### E17: The `get_tty()` fallback docstring contradicts the code

- **Source:** `yuio/term.py:494-495` against `yuio/term.py:684-687` and `yuio/term.py:508`
- **Finding:**
  ```
  If opening any of these fails, returns :class:`Term` with ``stdin``/``stdout``
  as a fallback.
  ```
- **Relevance:** The code prefers `stderr` and uses it as the final fallback. `stdout` appears only as an intermediate candidate. The parametrized row `(False, False, False, True, ("stderr", "stdin"))` at `test/test_term.py:336` proves the actual behavior.

### E18: Widgets render to whichever terminal the caller supplies

- **Source:** `yuio/widget.py:1499-1501`, `yuio/widget.py:1278-1280`, `yuio/term.py:953-976`
- **Finding:**
  ```python
  with yuio.term._enter_raw_mode(
      term.ostream, term.istream, bracketed_paste=True, modify_keyboard=True
  ):
  ```
  ```python
  rendered = "".join(self._out)
  self._term.ostream.write(rendered)
  self._term.ostream.flush()
  ```
- **Relevance:** `yuio/widget.py` contains no TTY-opening logic. Because the POSIX branch gives the same file object to both `istream` and `ostream` (E2), raw mode is set on the same descriptor that receives rendered output. That is why widget mode needs a real terminal rather than a pair of pipes.

## Validation Results

An adversarial validation pass re-read every citation against the working tree and challenged each conclusion.

### Counter-evidence investigated

#### V1: Is commit `44dc022` really the origin, and was the rationale overstated?

- **Hypothesis:** An earlier commit already used `/dev/tty`, or the commit message carries more context than reported.
- **Investigation:** `git show -s --format="%B" 44dc022`, `git log --all -S"/dev/tty" --oneline`, `git show 44dc022 -- CHANGELOG.md`, and reads of the parent commit's `yuio/term.py` and `yuio/io.py`.
- **Result:** Confirmed, and strengthened. That search returns only this commit plus two later ones adding tests and docs. The single changelog hunk in the commit is an unrelated capitalization fix.
- **Impact:** Added E6 as independent behavioral evidence. The rationale no longer rests on the docstring alone.

#### V2: Are there exactly five `get_tty()` call sites?

- **Hypothesis:** The count misses call sites or hides direct access to the cached handles.
- **Investigation:** Repo-wide grep for `get_tty(` and for `_TTY_INPUT`/`_TTY_OUTPUT` across `.py`, `.rst`, and `.md`.
- **Result:** Partially refuted. Five in library code is correct, but a sixth exists at `test/test_term.py:394`, and several places read the module globals directly.
- **Impact:** Scoped the claim to library code and added E16.

#### V3: Are there two parallel `Term` construction paths?

- **Hypothesis:** `setup(term=...)` or `App` can collapse the paths, or the count is wrong.
- **Investigation:** Read `_IoManager.__init__` at `yuio/io.py:4532-4548`, the `setup()` path at `yuio/io.py:579-619`, and `_ask` at `yuio/io.py:1519-1529`.
- **Result:** Partially refuted. The "no override" half is stronger than claimed, since `ask()` exposes no `term` parameter at all. But `_IoManager` builds three terminals, adding a `stdout`-derived `_out_term` used by `raw(..., to_stdout=True)`.
- **Impact:** The write-up now scopes the comparison to normal output against interactive prompts instead of implying only two exist.

#### V4: Is the fallback docstring discrepancy real?

- **Hypothesis:** The investigation misread `_find_tty()`.
- **Investigation:** Read `yuio/term.py:487-512` and `652-689`, then the parametrized `test_find_tty` at `test/test_term.py:330-397`.
- **Result:** Confirmed. The test row for "no TTY anywhere" expects `stderr`, not `stdout`.
- **Impact:** Recorded as follow-up 1.

#### V5: Is the summary-line split real, and is it tested?

- **Hypothesis:** The split is overstated, or tests cover it.
- **Investigation:** Read `yuio/io.py:1580-1661` in full, traced `s.info(...)` through `MessageChannel.raw()` to `get_term()`, then read the fixture setup at `test/conftest.py:230-246`.
- **Result:** Confirmed, with a test gap. The fixtures point both the TTY handles and the manager's term at the same buffer, so both paths write to one place.
- **Impact:** Recorded as follow-ups 2 and 3.

#### V6: Does the missing `stderr=` in `edit()` and `shell()` matter?

- **Hypothesis:** The omission is deliberate or harmless.
- **Investigation:** Read `yuio/io.py:2017-2024` and `2199-2206`, searched for an explaining comment or test.
- **Result:** Confirmed with no explanation found. The child inherits the parent's descriptor 2.
- **Impact:** Recorded as follow-up 4.

#### V7: Do the two docstrings independently corroborate the rationale?

- **Hypothesis:** Citing the docstring and the documentation page counts as two sources.
- **Investigation:** Diffed `docs/source/by_example/interactive_things.rst:252-260` against `yuio/io.py:1430-1438`; checked for ADRs, issues, and design docs.
- **Result:** Confirmed as a single-sourcing risk. The texts are identical except for one cross-reference, added by the same commit and author. `CLAUDE.md` records "ADRs: none tracked". The recently added `.agents/skills/yuio/references/io-interaction.md` restates the behavior but was written from the current source, so it corroborates "what" and not "why".
- **Impact:** The Summary now says the rationale is one statement duplicated by one commit. The conclusion still holds because E6 supplies independent behavioral evidence.

#### V8: Does any changelog entry document this change?

- **Hypothesis:** A later commit added one.
- **Investigation:** Case-insensitive grep across `CHANGELOG.md` for `dev/tty`, `get_tty`, and foreground or background wording.
- **Result:** Confirmed. Zero matches across the file's history.
- **Impact:** None on the answer. Worth knowing that library consumers have no changelog-level notice of the behavior change.

### Adjustments made

- Scoped the call-site count to library code and added the test call site and the direct global reads, from V2.
- Reframed the "two Term paths" claim as a comparison between normal output and interactive prompts, from V3.
- Replaced "documented in two places" with "one statement duplicated by one commit", and promoted the pre-commit behavior to primary evidence, from V7 and V1.
- Added the four follow-ups, from V4, V5, and V6.

### Confidence Assessment

- **Confidence:** High.
- **Remaining Risks:**
  - The rationale rests on first-party docstrings plus inference from the pre-commit code. No ADR, issue, or changelog entry exists (V7, V8). If the docstrings were removed, only the behavioral diff would remain.
  - The redirected-`stderr` consequences in follow-ups 2 and 4 were traced statically. Neither was reproduced in a live shell.
  - Windows code paths were read, not executed. No Windows environment was available.
  - The test suite was not run during this investigation, so `test_find_tty` was read rather than observed passing.
