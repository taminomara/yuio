# Colour Detection by Controlling Terminal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `yuio.term.get_term_from_stream` decides a stream's colour level from its argument and one device fact, whether the stream is the process's controlling terminal. `color_support=None` means "detect the way a well-behaved program does", including `NO_COLOR` and `FORCE_COLOR`; `yuio.io` passes `setup(color=)` straight through and exposes it as `yuio.io.get_color_setting()`. Every device fact `yuio.io` needs from `yuio.term` is public, and `yuio.term` holds no process-wide state beyond the handles to the controlling terminal.

**Architecture:** `_resolve_term_capabilities` merges back into `get_term_from_stream`, which applies `TERM`/`COLORTERM` to a stream that is the controlling terminal (`tcgetpgrp` succeeds on POSIX, `GetConsoleMode` succeeds on Windows) and, when colour is forced, to any stream. `get_tty()` returns `None` without a controlling terminal instead of falling back to the standard streams. Windows console state (VT processing, raw input mode) is set per stream handle. `same_device` and `is_foreground` become public. `get_tty_size` honours `COLUMNS`/`LINES` only for the controlling terminal.

**Tech Stack:** Python 3.10–3.14, `typing-extensions` only at runtime; pytest + Sybil (docstrings and docs execute as tests); pyright (strict), ty, pyrefly; ruff; poethepoet; tox.

**Spec:** none on disk. The design was settled in review conversation on 2026-10-13 and is recorded in full in the **Design** section below; that section is the authority this plan argues from.

## Design

### The table

`get_term_from_stream(ostream, color_support=...)` resolves a colour level like this. Where the stream object came from (`sys.stderr`, `/dev/tty`, something the caller opened) does not matter; only what it points to.

| stream points to                        | a `ColorSupport` level | `None` | `True`         | `False` | not passed |
| --------------------------------------- | ---------------------- | ------ | -------------- | ------- | ---------- |
| our controlling terminal                | that level             | env    | max(env, ANSI) | NONE    | NONE       |
| anything else (other tty, pipe, file)   | that level             | NONE   | max(env, ANSI) | NONE    | NONE       |

Before the device check, `None` applies the program's conventions: `YUIO_FORCE_FULL_TERM_SUPPORT` gives `ANSI_TRUE` and unicode on any stream; `NO_COLOR` or `FORCE_NO_COLOR` turn `None` into `False`; `FORCE_COLOR` turns it into `True`. The other arguments never read those variables.

### Decisions

- **D1. "env" is device detection only.** It is `yuio.term._detect_color_support_from_env()`: the CI vendor level in a CI run, otherwise `TERM` and `COLORTERM`. On the controlling terminal under Windows it is `ANSI_TRUE` when VT processing could be switched on for the stream's handle, otherwise that function's answer.
- **D2. "Our controlling terminal" is a stream fact.** POSIX: `os.tcgetpgrp(stream.fileno())` does not raise. Windows: `GetConsoleMode` succeeds on the stream's handle (a process has at most one console; `isatty()` is too loose there, it is true for `NUL`). Other platforms: never.
- **D3. Detection is strict, forcing is not.** Under `None`, a tty that is not ours gets no detection, and neither does a program with no controlling terminal at all (started through `setsid` or `start_new_session=True`): nothing says where its stderr and `TERM` came from. Under `True`, `env` is read on any stream: `prog --color | less -R` and `prog --color > log` land on the controlling terminal, which `TERM` describes, and in CI stderr is a pipe, so the CI vendor level is reachable only this way. This matches Node's supports-color, which set the `FORCE_COLOR` convention.
- **D4. The default stays `ColorSupport.NONE`** for `get_term_from_stream`, `get_interactive_term_from_streams` and `MessageChannel.from_stream`. `None` is the opt-in for detection. `get_tty()` keeps `None` as its default, because `/dev/tty` is the controlling terminal by definition.
- **D5. `None` is the whole of "detect".** `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR` and `YUIO_FORCE_FULL_TERM_SUPPORT` are read by `get_term_from_stream` under `None`, and nowhere else. `yuio.io` resolves nothing: `setup(color=)` is passed to the constructors as given, `get_tty()` honours `NO_COLOR` on its own, and there is no second resolver to drift from the terminals. `yuio.app._prescan` keeps reading only `args`.
- **D6. `yuio.io.get_color_setting()` is the setting as given.** It returns the `color` of the io state: the last `setup(color=)`, or `None`. A user passes it to `get_tty`, `get_term_from_stream` or `MessageChannel.from_stream` to follow `--color`.
- **D7. `is_unicode=` leaves both terminal constructors.** Unicode support is read from the stream's encoding, except that `YUIO_FORCE_FULL_TERM_SUPPORT` under `None` forces it on; the docs-recording override lives in the detection branch, next to the colour it forces.
- **D8. Windows console state is per stream.** `_enable_vt_processing(ostream)` sets the mode on that stream's handle (the mode belongs to a screen buffer); `_enter_raw_mode` and `_read_keycode` use the handle of the `istream` they are given. The globals `_VT_PROCESSING*` and `_ISTREAM_HANDLE` go.
- **D9. `get_tty()` has no fallback.** When `/dev/tty` (or `CONIN$`/`CONOUT$`) cannot be opened there is no controlling terminal, and `get_tty()` returns `None`. The standard-stream fallback in `_find_tty` and the module's copies of `sys.__std*__` go; `yuio.term` reads no standard stream. `get_tty_ostream` and `get_tty_istream` go with it (never released; `yuio.dbg` was their only caller).
- **D10. `get_tty_size` measures what it is given.** `COLUMNS` and `LINES` describe the controlling terminal, so they apply only when the measured stream is it. Measuring a given stream opens no terminal; only the no-argument form touches `/dev/tty`.
- **D11. Device facts `yuio.io` uses are public.** `yuio.term.same_device(a, b)` and `yuio.term.is_foreground(stream)` lose their underscore. Process control (`_may_stop_on`, `_pause`, `_enter_raw_mode`, `_read_keycode`) stays private. `_console_is_attached` in `yuio.io` stops calling `_is_foreground(None)`; `yuio.term._has_console_window()` answers that question by name.
- **D12. `yuio.term.stream_is_unicode` becomes private.** (From the author's note "don't think we need it anymore". It was public in v2.5.1, so the migration table gets a row.)
- **D13. `query_terminal_palette` and `_query_standard_colors` merge** into one function.

### What a user sees change

1. A standard stream on a terminal that is not the controlling one, or in a program with no controlling terminal, prints plain under autodetection.
2. Forced colour (`--color`, `FORCE_COLOR`, `color_support=True`) keeps the level `TERM` describes on any stream, as before.
3. `color_support=None` is accepted by the constructors and `MessageChannel.from_stream`; it means "detect", `NO_COLOR` and `FORCE_COLOR` included. `is_unicode=` is gone; `yuio.term.stream_is_unicode` is gone; `yuio.io.get_color_setting()` is new.
4. `yuio.term.get_tty()` returns `None` without a controlling terminal, instead of a terminal over `stderr` and `stdin`. `get_tty_ostream()` and `get_tty_istream()` are gone.
5. `yuio.term.get_tty_size(stream)` ignores `COLUMNS`/`LINES` for a stream that is not the controlling terminal.
6. `yuio.term.same_device` and `yuio.term.is_foreground` are new public names.

### The author's notes in the working tree

`yuio/term.py` carries uncommitted `XXX` notes; each is resolved by a task:

| Note                                                   | Task |
| ------------------------------------------------------ | ---- |
| `stream_is_unicode`: "don't think we need it anymore"  | 6    |
| `COLUMNS`/`LINES` only describe the ctty               | 4    |
| `is_unicode` on both constructors: "stop accepting"    | 3    |
| `_enable_vt_processing()`: "should it be here?"        | 2, 3 |
| the table inside `_resolve_term_capabilities`          | 3    |
| `_as_color_support`: "inline this function"            | 3    |
| `query_terminal_palette`: "move down and merge"        | 7    |

`yuio/string.py` and `yuio/theme.py` also carry uncommitted `XXX` notes. They are **out of scope**: do not edit, stage or commit those two files.

## Global Constraints

- Work continues on branch `feat/term-theme-policy-split`. Nothing is pushed.
- Python `>=3.10`; runtime dependency `typing-extensions` only. Import `typing_extensions as _t` under `TYPE_CHECKING`, `from yuio import _typing as _t` otherwise, as every module does.
- Per-task gate, all must pass before the commit:
  - `uv run --no-sync python -m pytest -q -p no:cacheprovider` (whole suite, about 20 s; Sybil executes docstring and docs code blocks, so stale examples fail it)
  - `uv run --no-sync ruff format yuio test conftest.py && uv run --no-sync ruff check yuio test conftest.py`
  - `uv run --no-sync pyright && uv run --no-sync ty check && uv run --no-sync pyrefly check`
- Final gate (Task 8): `poe lint`, `poe test-all`, `poe doc`.
- Stage files by name. Never `git add -A` or `git add .`: `yuio/string.py` and `yuio/theme.py` hold the author's uncommitted notes and must stay out of every commit.
- CI runs the suite on Linux, macOS and Windows. `TERM` and `COLORTERM` are not read on Windows (`_detect_color_support_from_env` returns `NONE` there), so every test that expects a level detected from them carries `@pytest.mark.linux` and `@pytest.mark.darwin`, as the test code in this plan does. This branch has not been through Windows CI yet; expect to fix test fallout there that this plan cannot see.
- Windows code cannot be run in this environment. Keep Windows edits to exactly what a task shows, and say "Windows path untested locally" in that commit's body. CI runs them.
- Comment etiquette from `CLAUDE.md`: implementation details in code comments, not docstrings; short; describe the current state, never history, decisions or review IDs. Do a comment self-review pass at the end of each task.
- `CHANGELOG.md` is checked by the `clk` hook in `poe lint`, which re-wraps paragraphs. Run `poe lint` after editing it and keep the hook's changes. Migration-table cells are padded to the existing column widths (column 2 is 78 characters wide, column 3 is 131).
- Commit after every task. Sentence-style subject naming what changed (see `git log --oneline -12`), ending with the attribution line your harness prescribes.

## Review Focus

Inputs the design implies that are most likely to bite a user, each with the task whose tests pin it.

1. A program started with `setsid` / `start_new_session=True` from a terminal: stderr is a tty and `TERM` is set, but there is no controlling terminal. Expected: plain under detection, the `TERM` level under `True`, and `get_tty()` is `None`. Tests in Task 1 (`"new session"` fact), Task 3 (`"new session"` level) and Task 4.
2. `FORCE_COLOR=1` in GitHub Actions, where stderr is a pipe. Expected: `ANSI_TRUE`, from the CI vendor level. Test in Task 3 (`test_forced_color_in_ci_takes_the_vendors_level`).
3. A stream with no usable descriptor (`io.StringIO`, a `fileno()` that returns `None`) passed with `color_support=None`. Expected: no exception, plain. Tests in Task 1 (`TestIsCtty`) and Task 3 (`test_detecting_on_a_stream_with_no_descriptor_is_plain`).
4. `NO_COLOR` set, `get_tty()` called with no argument. Expected: `NONE`; the same call with `color_support=True` colours. Test in Task 3 (`TestGetTtyColor`).
5. `COLUMNS=50` exported, a pseudo-terminal of a different width measured. Expected: the pseudo-terminal's own width. Test in Task 4.
6. On Windows, a stream on `NUL`: `isatty()` is true but it is not the console. Expected: not treated as the controlling terminal. Test in Task 1 (`test_the_null_device_is_not_the_console`, Windows-only).

## File Structure

No file is created outside tests and this plan. Responsibilities after the change:

- `yuio/term.py`: device facts and device detection. Gains `_is_ctty`, `_has_console_window`, public `same_device` and `is_foreground`. `get_term_from_stream` implements the table and is the only reader of `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR` and `YUIO_FORCE_FULL_TERM_SUPPORT`. Loses `_resolve_term_capabilities`, `_TermCapabilities`, `_as_color_support`, `_set_console_vt_mode`, `_query_standard_colors`, the `_VT_PROCESSING*` and `_ISTREAM_HANDLE` globals, the `__stdin`/`__stdout`/`__stderr` names, the standard-stream fallback in `_find_tty`, and the public names `stream_is_unicode`, `get_tty_ostream`, `get_tty_istream`. Keeps `_TTY_SETUP_PERFORMED`, `_TTY_OSTREAM`, `_TTY_ISTREAM` and `_IN_CI`.
- `yuio/io.py`: passes `setup(color=)` through. Gains public `get_color_setting()`. `_make_terms` takes the setting as given. `MessageChannel.from_stream` accepts `None`. Uses only public `yuio.term` names plus `_may_stop_on`, `_pause` and `_has_console_window`.
- `yuio/widget.py`: unchanged; keeps using `_enter_raw_mode` and `_read_keycode`.
- `yuio/dbg.py`: the bug report prints `get_tty()`.
- `test/conftest.py`: gains `run_on_a_terminal` (the pseudo-terminal harness moved from `test/test_io.py`); `_install_io_state` builds terminals through `yuio.io._make_terms`; the reset helper loses the VT globals.
- `test/test_term.py`, `test/test_io.py`, `test/test_dbg.py`, `test/test_conftest.py`: tests as each task lists.
- `CHANGELOG.md`, `.agents/skills/yuio/references/io-output.md`, `.agents/skills/yuio/references/app-cli.md`: release notes and agent reference.

---

### Task 0: Clear the author's notes from `yuio/term.py`

The notes are recorded in the Design section. Removing them first keeps `XXX` text out of every later commit. The author's three docstring edits in the same file stay.

**Files:**
- Modify: `yuio/term.py`

- [ ] **Step 1: Remove the seven annotations and the table string**

Make exactly these edits in `yuio/term.py`:

```python
# before
def stream_is_unicode(stream: _t.TextIO, /) -> bool:  # XXX: don't remember why this was public, but I don't think we need it anymore
# after
def stream_is_unicode(stream: _t.TextIO, /) -> bool:
```

In `get_tty_size`, delete the line `    # XXX: COLUMNS/LINES only describe ctty, not an arbitrary terminal`.

In both `get_term_from_stream` and `get_interactive_term_from_streams`:

```python
# before
    is_unicode: bool | None = None,  # XXX: stop accepting is_unicode, always resolve. see comment in _resolve_term_capabilities
# after
    is_unicode: bool | None = None,
```

```python
# before
        _enable_vt_processing()  # XXX: should it be here?
# after
        _enable_vt_processing()
```

In `_resolve_term_capabilities`, delete the whole `'''...'''` string that holds the `what | points to | ...` table, and the blank line after it, so the body starts with the comment ``# `None` means "ask the environment"``.

```python
# before
def _as_color_support(color_support: ColorSupport | bool) -> ColorSupport:  # XXX: inline this function
# after
def _as_color_support(color_support: ColorSupport | bool) -> ColorSupport:
```

```python
# before
def query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None:  # XXX: move this function down and merge with _query_standard_colors
# after
def query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None:
```

- [ ] **Step 2: Check only the author's docstring edits remain**

Run: `git diff yuio/term.py | grep '^[+-]' | grep -v '^+++\|^---'`

Expected: three kinds of change and nothing else. The `_CI_ENV_VARS` list moves from above `stream_is_unicode` to below `_IN_CI = None` (one `-` block, one `+` block); `Determine of stream's encoding` becomes `Determine if stream's encoding`; and the two docstring sentences starting `Pass the result to` in `get_tty_ostream` and `get_tty_istream` are removed with their trailing blank lines.

Run `grep -n XXX yuio/term.py`; expected: no output.

- [ ] **Step 3: Run the suite**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider`
Expected: all pass (5860 passed at the time of writing).

- [ ] **Step 4: Commit**

```bash
git add yuio/term.py
git commit -m "Docstring touch-ups in yuio.term"
```

---

### Task 1: `_is_ctty`, and the pseudo-terminal harness in `conftest`

**Files:**
- Modify: `yuio/term.py` (the three platform branches at the bottom: `if os.name == "posix":`, `elif os.name == "nt":`, `else:`)
- Modify: `test/conftest.py` (new `run_on_a_terminal`, placed right after `run_isolated_snippet`)
- Modify: `test/test_io.py` (`_TERMINAL_EMULATOR` and `TestThePaletteOnARealTerminal._run` move out)
- Test: `test/test_term.py`

**Interfaces:**
- Produces: `yuio.term._is_ctty(stream: _t.TextIO) -> bool`. True only when `stream` is the process's controlling terminal (POSIX) or its console (Windows). Never raises.
- Produces: `test.conftest.run_on_a_terminal(script: str, tmp_path: pathlib.Path, *, stdin: str = "-", extra_env: dict[str, str] | None = None) -> tuple[str, bytes]`. Runs `script` in a child whose controlling terminal and three standard streams are one pseudo-terminal that answers colour queries; returns what the script wrote to the file `result` and the bytes the terminal was sent. The child's environment has `TERM=xterm-256color` and no `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR`, `COLORTERM`, `YUIO_DISABLE_OSC_QUERIES`.

- [ ] **Step 1: Move the harness into `test/conftest.py`**

Cut `_TERMINAL_EMULATOR` (the `r"""..."""` constant and the three comment lines above it) out of `test/test_io.py` and paste it into `test/conftest.py` directly after the function `run_isolated_snippet`. Under it add:

```python
def run_on_a_terminal(
    script: str,
    tmp_path: pathlib.Path,
    *,
    stdin: str = "-",
    extra_env: dict[str, str] | None = None,
) -> tuple[str, bytes]:
    """
    Run `script` with a pseudo-terminal as its controlling terminal and all
    three standard streams. `stdin` names a file to redirect standard input
    from. Returns what the script wrote to the file ``result`` and what the
    terminal was sent.

    """

    (tmp_path / "emulator.py").write_text(_TERMINAL_EMULATOR, encoding="utf-8")
    (tmp_path / "script.py").write_text(textwrap.dedent(script), encoding="utf-8")
    env = clean_child_env()
    for name in (
        "NO_COLOR",
        "FORCE_NO_COLOR",
        "FORCE_COLOR",
        "COLORTERM",
        "YUIO_DISABLE_OSC_QUERIES",
    ):
        env.pop(name, None)
    env.update({"TERM": "xterm-256color", **(extra_env or {})})
    proc = subprocess.run(
        [sys.executable, "emulator.py", "script.py", stdin],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return (tmp_path / "result").read_text(encoding="utf-8"), proc.stdout
```

In `test/test_io.py`, add `run_on_a_terminal` to the `from .conftest import (...)` list (alphabetical, after `pin_prompt_state`), and replace the `TestThePaletteOnARealTerminal` class with:

```python
@pytest.mark.linux
@pytest.mark.darwin
class TestThePaletteOnARealTerminal:
    def test_a_program_on_a_terminal_gets_the_terminals_palette(
        self, tmp_path: pathlib.Path
    ):
        result, shown = run_on_a_terminal(_REPORT_THE_PALETTE, tmp_path)

        assert b"\x1b]11;?" in shown
        assert result == "palette"

    def test_a_program_with_redirected_input_does_not_ask(self, tmp_path: pathlib.Path):
        (tmp_path / "answers").write_text("", encoding="utf-8")

        result, shown = run_on_a_terminal(_REPORT_THE_PALETTE, tmp_path, stdin="answers")

        assert b"\x1b]" not in shown
        assert result == "no palette"
```

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_io.py -k TestThePaletteOnARealTerminal`
Expected: 2 passed (the move changed nothing).

- [ ] **Step 2: Write the failing tests**

In `test/test_term.py`, change the conftest import line to:

```python
from .conftest import _TtyStream, run_on_a_terminal
```

and add after the `TestSameDevice` class:

```python
_CTTY_PROBE = """
    import io
    import os
    import pty
    import subprocess
    import sys

    import yuio.term

    facts = {"stderr": yuio.term._is_ctty(sys.stderr)}
    with open("/dev/tty", "w") as tty:
        facts["dev tty"] = yuio.term._is_ctty(tty)
    primary, secondary = pty.openpty()
    with open(secondary, "w") as other:
        facts["other terminal"] = yuio.term._is_ctty(other)
    os.close(primary)
    read_end, write_end = os.pipe()
    with open(write_end, "w") as pipe:
        facts["pipe"] = yuio.term._is_ctty(pipe)
    os.close(read_end)
    with open("plain.txt", "w") as file:
        facts["file"] = yuio.term._is_ctty(file)
    detached = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, yuio.term; print(yuio.term._is_ctty(sys.stderr))",
        ],
        start_new_session=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    facts["new session"] = detached.stdout.strip() == "True"
    with open("result", "w") as result:
        result.write(repr(facts))
"""


class TestIsCtty:
    @pytest.mark.linux
    @pytest.mark.darwin
    def test_only_the_controlling_terminal_is_ours(self, tmp_path):
        result, _ = run_on_a_terminal(_CTTY_PROBE, tmp_path)

        assert ast.literal_eval(result) == {
            "stderr": True,
            "dev tty": True,
            "other terminal": False,
            "pipe": False,
            "file": False,
            "new session": False,
        }

    def test_a_stream_with_no_descriptor_is_not_ours(self):
        assert yuio.term._is_ctty(io.StringIO()) is False

    def test_a_stream_whose_descriptor_is_not_a_number_is_not_ours(self):
        class Odd(io.StringIO):
            def fileno(self):
                return None

        assert yuio.term._is_ctty(Odd()) is False

    def test_a_file_is_not_ours(self, tmp_path):
        with open(tmp_path / "plain.txt", "w") as file:
            assert yuio.term._is_ctty(file) is False

    @pytest.mark.windows
    def test_the_null_device_is_not_the_console(self):
        with open(os.devnull, "w") as null:
            assert yuio.term._is_ctty(null) is False
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py -k TestIsCtty`
Expected: FAIL. The in-process tests fail with `AttributeError: module 'yuio.term' has no attribute '_is_ctty'`; the pseudo-terminal test fails on the driver's assertion (the child's traceback is in the message).

- [ ] **Step 4: Implement `_is_ctty` in all three platform branches**

In `yuio/term.py`, in the `if os.name == "posix":` branch, directly after `_is_foreground`:

```python
    def _is_ctty(stream: _t.TextIO) -> bool:
        # `tcgetpgrp` answers only for our controlling terminal.
        try:
            os.tcgetpgrp(stream.fileno())
            return True
        except Exception:
            return False
```

In the `elif os.name == "nt":` branch, directly after `_is_foreground`:

```python
    def _is_ctty(stream: _t.TextIO) -> bool:
        # A process has at most one console, and only a console handle has a
        # mode; `isatty` is also true for `NUL`.
        try:
            handle = msvcrt.get_osfhandle(stream.fileno())
            return bool(_GetConsoleMode(handle, ctypes.byref(ctypes.wintypes.DWORD())))
        except Exception:
            return False
```

In the final `else:  # pragma: no cover` branch, directly after `_is_foreground`:

```python
    def _is_ctty(stream: _t.TextIO) -> bool:
        return False
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py -k TestIsCtty`
Expected: 4 passed, 1 skipped (the Windows test) on Linux.

- [ ] **Step 6: Run the per-task gate, then commit**

```bash
git add yuio/term.py test/conftest.py test/test_io.py test/test_term.py
git commit -m "yuio.term can tell whether a stream is the controlling terminal

On POSIX that is a stream \`tcgetpgrp\` answers for; on Windows, a handle
with a console mode. Windows path untested locally.

The pseudo-terminal test harness moves to conftest."
```

---

### Task 2: Windows console state is per stream

VT processing is switched on for the output handle it is asked about; raw input mode and key reading use the input handle they are given. The process-wide caches go.

**Files:**
- Modify: `yuio/term.py` (module globals near line 121; `get_term_from_stream`; `_resolve_term_capabilities`; the three `_enable_vt_processing` definitions; `_set_console_vt_mode`; Windows `_ISTREAM_HANDLE`, `_enter_raw_mode`, `_read_keycode`)
- Modify: `test/conftest.py` (`_reset_terminal_resolution`, `setup_io`)
- Test: `test/test_term.py`

**Interfaces:**
- Produces: `yuio.term._enable_vt_processing(ostream: _t.TextIO) -> bool`. Windows: switches VT processing on for the screen buffer behind `ostream`'s handle and says whether it worked. POSIX: returns `False`. Nothing is cached.
- Changes: Windows `_enter_raw_mode(ostream, istream, ...)` and `_read_keycode(ostream, istream, ...)` act on `istream`'s handle. Signatures unchanged.
- Removes: `yuio.term._VT_PROCESSING_PERFORMED`, `yuio.term._VT_PROCESSING`, `yuio.term._set_console_vt_mode`, `yuio.term._ISTREAM_HANDLE`.

- [ ] **Step 1: Write the failing test**

In `test/test_term.py`, add after the `TestIsCtty` class:

```python
class TestVtProcessing:
    def test_the_stream_given_is_the_one_switched(self, monkeypatch):
        switched = []
        monkeypatch.setattr("os.name", "nt")
        monkeypatch.setattr(yuio.term, "_is_ctty", lambda stream: True)
        monkeypatch.setattr(
            yuio.term,
            "_enable_vt_processing",
            lambda stream: switched.append(stream) or True,
        )
        stream = io.StringIO()

        yuio.term.get_term_from_stream(stream)

        assert switched == [stream]
```

In the same file, in `TestPublicationOrder.test_every_gated_global_is_assigned_before_its_flag`, change the final assertion to:

```python
        # Guards against the search silently finding nothing.
        assert checked == {"_prepare_tty"}
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py -k "TestVtProcessing or TestPublicationOrder"`
Expected: 2 failed. `TestVtProcessing` with `TypeError: ... missing 1 required positional argument: 'stream'`; `TestPublicationOrder` because `_enable_vt_processing` is still in the found set.

- [ ] **Step 3: Implement**

In `yuio/term.py`, replace the globals block:

```python
# Each `_*_PERFORMED` flag is set after the globals it guards are assigned.
_TTY_SETUP_PERFORMED: bool = False
_TTY_OSTREAM: _t.TextIO | None = None
_TTY_ISTREAM: _t.TextIO | None = None

_VT_PROCESSING_PERFORMED: bool = False
_VT_PROCESSING: bool = False
```

with:

```python
# The `_PERFORMED` flag is set after the globals it guards are assigned.
_TTY_SETUP_PERFORMED: bool = False
_TTY_OSTREAM: _t.TextIO | None = None
_TTY_ISTREAM: _t.TextIO | None = None
```

In `get_term_from_stream`, change the call:

```python
    if os.name == "nt":
        _enable_vt_processing(ostream)
```

In `_resolve_term_capabilities`, change the call:

```python
    vt_processing = os.name == "nt" and _enable_vt_processing(ostream)
```

POSIX branch:

```python
    def _enable_vt_processing(ostream: _t.TextIO) -> bool:
        return False  # This is a windows functionality
```

Windows branch. Delete the line `    _ISTREAM_HANDLE = None`. Replace `_enter_raw_mode` and `_read_keycode`:

```python
    @contextlib.contextmanager
    def _enter_raw_mode(
        ostream: _t.TextIO,
        istream: _t.TextIO,
        bracketed_paste: bool = False,
        modify_keyboard: bool = False,
    ):
        handle = msvcrt.get_osfhandle(istream.fileno())

        mode = ctypes.wintypes.DWORD()
        success = _GetConsoleMode(handle, ctypes.byref(mode))
        if not success:
            raise ctypes.WinError()
        success = _SetConsoleMode(handle, _ENABLE_VIRTUAL_TERMINAL_INPUT)
        if not success:
            raise ctypes.WinError()

        try:
            with _with_input_modes(ostream, bracketed_paste, modify_keyboard):
                yield
        finally:
            success = _SetConsoleMode(handle, mode)
            if not success:
                raise ctypes.WinError()

    def _read_keycode(
        ostream: _t.TextIO, istream: _t.TextIO, timeout: float = 0
    ) -> str:
        handle = msvcrt.get_osfhandle(istream.fileno())

        CHAR16 = ctypes.wintypes.WCHAR * 16

        n_read = ctypes.wintypes.DWORD()
        buffer = CHAR16()

        success = _ReadConsoleW(
            handle,
            ctypes.byref(buffer),
            16,
            ctypes.byref(n_read),
            0,
        )
        if not success:
            raise ctypes.WinError()

        return buffer.value
```

Replace both `_enable_vt_processing` and `_set_console_vt_mode` with this one function:

```python
    def _enable_vt_processing(ostream: _t.TextIO) -> bool:
        # The mode belongs to the screen buffer behind this handle.
        try:
            version = sys.getwindowsversion()
            if version.major < 10 or version.build < 14931:
                return False

            handle = msvcrt.get_osfhandle(ostream.fileno())
            return bool(
                _SetConsoleMode(
                    handle,
                    _ENABLE_PROCESSED_OUTPUT
                    | _ENABLE_WRAP_AT_EOL_OUTPUT
                    | _ENABLE_VIRTUAL_TERMINAL_PROCESSING,
                )
            )
        except Exception:  # pragma: no cover
            return False
```

Final `else` branch:

```python
    def _enable_vt_processing(ostream: _t.TextIO) -> bool:
        raise OSError("not supported")
```

In `test/conftest.py`, delete these two lines from `_reset_terminal_resolution`:

```python
    yuio.term._VT_PROCESSING_PERFORMED = False
    yuio.term._VT_PROCESSING = False
```

and this line from `setup_io`:

```python
    assert yuio.term._VT_PROCESSING_PERFORMED is False, "previous test didn't clean up"
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py`
Expected: all pass. Then `grep -rn '_VT_PROCESSING\|_set_console_vt_mode\|_ISTREAM_HANDLE' yuio test conftest.py`; expected: no output.

- [ ] **Step 5: Run the per-task gate, then commit**

```bash
git add yuio/term.py test/conftest.py test/test_term.py
git commit -m "Windows console state is set on the stream's own handle

VT processing goes on the screen buffer behind the output handle, and raw
input mode and key reads use the input handle they are given, so the
process-wide switches and their caches are gone. Windows path untested
locally."
```

---

### Task 3: `get_term_from_stream` implements the table

**Files:**
- Modify: `yuio/term.py` (`get_tty`, `get_term_from_stream`, `get_interactive_term_from_streams`, `detect_ci_color_support` docstring; delete `_TermCapabilities`, `_resolve_term_capabilities`, `_as_color_support`)
- Modify: `yuio/io.py` (module docstring; `__all__`; `_make_terms`; `setup` docstring; new `get_color_setting` after `get_term`; `MessageChannel.from_stream`)
- Modify: `test/conftest.py` (`_install_io_state`)
- Modify: `CHANGELOG.md`, `.agents/skills/yuio/references/io-output.md`, `.agents/skills/yuio/references/app-cli.md`
- Test: `test/test_term.py`, `test/test_io.py`

**Interfaces:**
- Consumes: `yuio.term._is_ctty(stream) -> bool` (Task 1), `yuio.term._enable_vt_processing(ostream) -> bool` (Task 2), `test.conftest.run_on_a_terminal` (Task 1).
- Produces: `yuio.term.get_term_from_stream(ostream, /, *, color_support: ColorSupport | bool | None = ColorSupport.NONE) -> Term`; `yuio.term.get_interactive_term_from_streams(ostream, istream, /, *, color_support: ColorSupport | bool | None = ColorSupport.NONE) -> InteractiveTerm`; `yuio.term.get_tty(*, color_support: ColorSupport | bool | None = None) -> InteractiveTerm | None`. None of them takes `is_unicode`.
- Produces: `yuio.io._make_terms(color, stderr_stream, stdout_stream) -> tuple[InteractiveTerm, InteractiveTerm]`, passing `color` to the constructor as given.
- Produces: `yuio.io.get_color_setting() -> ColorSupport | bool | None` (public, in `__all__`): the io state's `color`.
- Produces: `yuio.io.MessageChannel.from_stream(ostream, /, *, color_support: ColorSupport | bool | None = ColorSupport.NONE, **kwargs)`.

- [ ] **Step 1: Give `mock_term_io` a controlling-terminal switch**

In `test/test_term.py`, add a parameter to `mock_term_io` after `o_tty`:

```python
    o_ctty: bool | None = None,
```

Inside it, next to the other patches (before the `try:`):

```python
    # A mocked terminal is the controlling one unless a test says otherwise.
    old_is_ctty, yuio.term._is_ctty = (
        yuio.term._is_ctty,
        lambda *_, **__: o_tty if o_ctty is None else o_ctty,
    )
```

and in the `finally:` block:

```python
        yuio.term._is_ctty = old_is_ctty
```

- [ ] **Step 2: Write the failing tests in `test/test_term.py`**

Replace the whole `TestResolveTermCapabilities` class and the whole `TestStreamConstructorsReadNoEnvironment` class with:

```python
@pytest.mark.usefixtures("clean_color_env")
class TestColorDetection:
    # Each row: the argument, the level on the controlling terminal, the level
    # anywhere else. The environment describes a truecolor terminal.
    @pytest.mark.linux
    @pytest.mark.darwin
    @pytest.mark.parametrize("points_to", ["ctty", "other tty", "pipe"])
    @pytest.mark.parametrize(
        ("color_support", "on_ctty", "elsewhere"),
        [
            (
                yuio.color.ColorSupport.ANSI_256,
                yuio.color.ColorSupport.ANSI_256,
                yuio.color.ColorSupport.ANSI_256,
            ),
            (None, yuio.color.ColorSupport.ANSI_TRUE, yuio.color.ColorSupport.NONE),
            (True, yuio.color.ColorSupport.ANSI_TRUE, yuio.color.ColorSupport.ANSI_TRUE),
            (False, yuio.color.ColorSupport.NONE, yuio.color.ColorSupport.NONE),
            (yuio.MISSING, yuio.color.ColorSupport.NONE, yuio.color.ColorSupport.NONE),
        ],
        ids=["explicit", "none", "true", "false", "not-passed"],
    )
    def test_the_table(self, points_to, color_support, on_ctty, elsewhere):
        kwargs = {} if color_support is yuio.MISSING else {"color_support": color_support}
        with mock_term_io(
            o_tty=points_to != "pipe",
            o_ctty=points_to == "ctty",
            env={"COLORTERM": "truecolor"},
        ) as (ostream, istream):
            term = yuio.term.get_term_from_stream(ostream, **kwargs)
            iterm = yuio.term.get_interactive_term_from_streams(
                ostream, istream, **kwargs
            )

        expected = on_ctty if points_to == "ctty" else elsewhere
        assert term.color_support is expected
        assert iterm.color_support is expected

    def test_forcing_with_nothing_to_detect_is_plain_ansi(self):
        with mock_term_io(o_tty=True) as (ostream, _):
            detected = yuio.term.get_term_from_stream(ostream, color_support=None)
            forced = yuio.term.get_term_from_stream(ostream, color_support=True)
        with mock_term_io(o_tty=False) as (ostream, _):
            forced_pipe = yuio.term.get_term_from_stream(ostream, color_support=True)

        assert detected.color_support is yuio.color.ColorSupport.NONE
        assert forced.color_support is yuio.color.ColorSupport.ANSI
        assert forced_pipe.color_support is yuio.color.ColorSupport.ANSI

    # The program's colour variables apply under `None` only.
    @pytest.mark.linux
    @pytest.mark.darwin
    @pytest.mark.parametrize(
        ("env", "points_to", "expected"),
        [
            ({"NO_COLOR": "1", "COLORTERM": "truecolor"}, "ctty", yuio.color.ColorSupport.NONE),
            ({"FORCE_NO_COLOR": "1", "COLORTERM": "truecolor"}, "ctty", yuio.color.ColorSupport.NONE),
            ({"FORCE_COLOR": "1"}, "pipe", yuio.color.ColorSupport.ANSI),
            ({"FORCE_COLOR": "1", "COLORTERM": "truecolor"}, "pipe", yuio.color.ColorSupport.ANSI_TRUE),
            ({"FORCE_COLOR": "1", "COLORTERM": "truecolor"}, "other tty", yuio.color.ColorSupport.ANSI_TRUE),
            ({"NO_COLOR": "1", "FORCE_COLOR": "1"}, "ctty", yuio.color.ColorSupport.NONE),
        ],
    )
    def test_none_follows_the_programs_color_variables(self, env, points_to, expected):
        with mock_term_io(
            o_tty=points_to != "pipe", o_ctty=points_to == "ctty", env=env
        ) as (ostream, _):
            term = yuio.term.get_term_from_stream(ostream, color_support=None)

        assert term.color_support is expected

    @pytest.mark.parametrize(
        ("env", "color_support", "expected"),
        [
            ({"NO_COLOR": "1"}, True, yuio.color.ColorSupport.ANSI),
            ({"FORCE_COLOR": "1"}, False, yuio.color.ColorSupport.NONE),
            ({"NO_COLOR": "1"}, yuio.color.ColorSupport.ANSI_TRUE, yuio.color.ColorSupport.ANSI_TRUE),
            ({"FORCE_COLOR": "1"}, yuio.MISSING, yuio.color.ColorSupport.NONE),
        ],
        ids=["true", "false", "level", "not-passed"],
    )
    def test_the_other_arguments_ignore_the_programs_color_variables(
        self, env, color_support, expected
    ):
        kwargs = {} if color_support is yuio.MISSING else {"color_support": color_support}
        with mock_term_io(o_tty=True, env=env) as (ostream, _):
            term = yuio.term.get_term_from_stream(ostream, **kwargs)

        assert term.color_support is expected

    def test_full_term_support_forces_colors_and_unicode_under_none(self):
        env = {"YUIO_FORCE_FULL_TERM_SUPPORT": "1", "NO_COLOR": "1"}
        with mock_term_io(o_tty=False, env=env):
            stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
            term = yuio.term.get_term_from_stream(stream, color_support=None)

        assert term.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert term.is_unicode is True

    @pytest.mark.parametrize(
        "color_support", [True, False, yuio.color.ColorSupport.ANSI, yuio.MISSING]
    )
    def test_full_term_support_does_not_reach_the_other_arguments(self, color_support):
        kwargs = {} if color_support is yuio.MISSING else {"color_support": color_support}
        env = {"YUIO_FORCE_FULL_TERM_SUPPORT": "1"}
        with mock_term_io(o_tty=False, env=env):
            stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
            term = yuio.term.get_term_from_stream(stream, **kwargs)

        assert term.color_support is not yuio.color.ColorSupport.ANSI_TRUE
        assert term.is_unicode is False

    def test_a_falsy_full_term_support_is_not_set(self):
        env = {"YUIO_FORCE_FULL_TERM_SUPPORT": "0"}
        with mock_term_io(o_tty=False, env=env) as (ostream, _):
            term = yuio.term.get_term_from_stream(ostream, color_support=None)

        assert term.color_support is yuio.color.ColorSupport.NONE

    def test_forced_color_in_ci_takes_the_vendors_level(self, monkeypatch):
        monkeypatch.setattr(yuio.term, "_IN_CI", None)
        env = {"GITHUB_ACTIONS": "true"}
        with mock_term_io(o_tty=False, env=env) as (ostream, _):
            forced = yuio.term.get_term_from_stream(ostream, color_support=True)
            detected = yuio.term.get_term_from_stream(ostream, color_support=None)

        assert forced.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert detected.color_support is yuio.color.ColorSupport.NONE

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_nothing_is_cached_between_calls(self, monkeypatch: pytest.MonkeyPatch):
        with mock_term_io(o_tty=True) as (ostream, _):
            first = yuio.term.get_term_from_stream(ostream, color_support=None)
            monkeypatch.setenv("COLORTERM", "truecolor")
            second = yuio.term.get_term_from_stream(ostream, color_support=None)

        assert first.color_support is yuio.color.ColorSupport.NONE
        assert second.color_support is yuio.color.ColorSupport.ANSI_TRUE

    def test_detecting_on_a_stream_with_no_descriptor_is_plain(self):
        term = yuio.term.get_term_from_stream(io.StringIO(), color_support=None)

        assert term.color_support is yuio.color.ColorSupport.NONE

    def test_a_stream_that_is_not_the_console_is_not_switched(self, monkeypatch):
        switched = []
        monkeypatch.setattr(yuio.term, "_is_ctty", lambda stream: False)
        monkeypatch.setattr(
            yuio.term, "_enable_vt_processing", lambda stream: switched.append(stream)
        )

        yuio.term.get_term_from_stream(io.StringIO(), color_support=True)

        assert switched == []

    def test_a_console_with_vt_processing_is_truecolor(self, monkeypatch):
        monkeypatch.setattr(yuio.term, "_is_ctty", lambda stream: True)
        monkeypatch.setattr(yuio.term, "_enable_vt_processing", lambda stream: True)

        term = yuio.term.get_term_from_stream(io.StringIO(), color_support=None)
        pinned = yuio.term.get_term_from_stream(
            io.StringIO(), color_support=yuio.color.ColorSupport.ANSI
        )

        assert term.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert pinned.color_support is yuio.color.ColorSupport.ANSI

    def test_unicode_is_read_from_the_encoding(self):
        ascii_stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
        utf8_stream = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")

        assert yuio.term.get_term_from_stream(ascii_stream).is_unicode is False
        assert yuio.term.get_term_from_stream(utf8_stream).is_unicode is True

    def test_unicode_cannot_be_stated(self):
        with pytest.raises(TypeError):
            yuio.term.get_term_from_stream(io.StringIO(), is_unicode=True)  # type: ignore
        with pytest.raises(TypeError):
            yuio.term.get_interactive_term_from_streams(
                io.StringIO(),
                io.StringIO(),
                is_unicode=True,  # type: ignore
            )

    def test_something_that_is_not_a_color_level_is_rejected(self):
        with pytest.raises(ValueError):
            yuio.term.get_term_from_stream(io.StringIO(), color_support="ansi")  # type: ignore


_COLOR_PROBE = """
    import os
    import pty
    import subprocess
    import sys

    import yuio.term


    def levels(stream):
        return [
            yuio.term.get_term_from_stream(stream).color_support.name,
            yuio.term.get_term_from_stream(stream, color_support=None).color_support.name,
            yuio.term.get_term_from_stream(stream, color_support=True).color_support.name,
        ]


    facts = {"stderr": levels(sys.stderr)}
    primary, secondary = pty.openpty()
    with open(secondary, "w") as other:
        facts["other terminal"] = levels(other)
    os.close(primary)
    read_end, write_end = os.pipe()
    with open(write_end, "w") as pipe:
        facts["pipe"] = levels(pipe)
    os.close(read_end)
    detached = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, yuio.term;"
            "print(yuio.term.get_term_from_stream("
            "sys.stderr, color_support=None).color_support.name)",
        ],
        start_new_session=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    facts["new session"] = detached.stdout.strip()
    tty = yuio.term.get_tty()
    facts["get_tty"] = tty.color_support.name
    with open("result", "w") as result:
        result.write(repr(facts))
"""


@pytest.mark.linux
@pytest.mark.darwin
def test_term_detects_only_on_the_controlling_terminal(tmp_path):
    # The harness sets `TERM=xterm-256color`.
    result, _ = run_on_a_terminal(_COLOR_PROBE, tmp_path)

    assert ast.literal_eval(result) == {
        "stderr": ["NONE", "ANSI_256", "ANSI_256"],
        "other terminal": ["NONE", "NONE", "ANSI_256"],
        "pipe": ["NONE", "NONE", "ANSI_256"],
        "new session": "NONE",
        "get_tty": "ANSI_256",
    }
```

`TestGetTtyColor` expects levels read from `COLORTERM`; put `@pytest.mark.linux` and `@pytest.mark.darwin` above its existing `@pytest.mark.usefixtures("clean_color_env")` decorator. Then add one line to its `a_tty` fixture, after the `_istream_is_tty` patch:

```python
            monkeypatch.setattr(yuio.term, "_is_ctty", lambda *_: True)
```

and add this test to the class:

```python
    def test_a_bare_get_tty_honors_no_color(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("COLORTERM", "truecolor")
        monkeypatch.setenv("NO_COLOR", "1")
        assert yuio.term.get_tty().color_support is yuio.color.ColorSupport.NONE  # type: ignore
        assert (
            yuio.term.get_tty(color_support=True).color_support  # type: ignore
            is yuio.color.ColorSupport.ANSI_TRUE
        )
```

- [ ] **Step 3: Write the failing tests in `test/test_io.py`**

`TestSetupKnobs.test_true_and_a_pinned_ansi_level_are_different_settings` stays as it is: `True` on a redirected stream still takes the environment's level.

Add this class directly before `class TestNoStandardInput`:

```python
class TestColorSetting(_RedirectedStandardStreams):
    @pytest.mark.parametrize(
        "color", [None, True, False, yuio.term.ColorSupport.ANSI_256]
    )
    def test_the_setting_is_what_setup_was_given(
        self, color, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        monkeypatch.setenv("NO_COLOR", "1")

        yuio.io.setup(color=color, wrap_stdio=False)

        assert yuio.io.get_color_setting() is color

    def test_without_setup_the_setting_is_none(self):
        self._redirect()

        assert yuio.io.get_color_setting() is None
        assert yuio.io._state().display is None

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_only_a_standard_stream_on_the_controlling_terminal_reads_term(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        monkeypatch.setattr("yuio.term._is_ctty", lambda stream: stream is self.stderr)
        monkeypatch.setenv("COLORTERM", "truecolor")

        yuio.io.setup(wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_TRUE
        assert yuio.io._state().stdout_term.color_support is (
            yuio.term.ColorSupport.NONE
        )

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_forced_color_on_a_redirected_stream_takes_the_environments_level(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        monkeypatch.setenv("COLORTERM", "truecolor")
        monkeypatch.setenv("FORCE_COLOR", "1")

        yuio.io.setup(wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_TRUE

    def test_forced_color_in_ci_takes_the_vendors_level(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        monkeypatch.setattr("yuio.term._IN_CI", None)
        monkeypatch.setenv("GITHUB_ACTIONS", "true")

        yuio.io.setup(color=True, wrap_stdio=False)
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_TRUE

        yuio.io.setup(color=None, wrap_stdio=False)
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.NONE

    def test_a_forced_prompt_resolves_the_tty_with_the_setting(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        seen: list[object] = []
        monkeypatch.setattr(
            yuio.term, "get_tty", lambda *, color_support: seen.append(color_support)
        )

        yuio.io.setup(color=False, interactive=True, wrap_stdio=False)
        with pytest.raises(yuio.io.UserIoError):
            yuio.io.ask("Region?")

        assert seen == [False]

    def test_a_channel_given_the_programs_setting_follows_it(self):
        self._redirect()

        yuio.io.setup(color=True, wrap_stdio=False)
        channel = yuio.io.MessageChannel.from_stream(
            io.StringIO(), color_support=yuio.io.get_color_setting()
        )

        assert channel.term.color_support is yuio.term.ColorSupport.ANSI

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_a_channel_asked_to_detect_reads_term_on_the_controlling_terminal(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("COLORTERM", "truecolor")
        ours, theirs = io.StringIO(), io.StringIO()
        monkeypatch.setattr("yuio.term._is_ctty", lambda stream: stream is ours)

        detected = yuio.io.MessageChannel.from_stream(ours, color_support=None)
        elsewhere = yuio.io.MessageChannel.from_stream(theirs, color_support=None)

        assert detected.term.color_support is yuio.term.ColorSupport.ANSI_TRUE
        assert elsewhere.term.color_support is yuio.term.ColorSupport.NONE
```

- [ ] **Step 4: Run them to see them fail**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py test/test_io.py -k "TestColorDetection or TestGetTtyColor or TestColorSetting or controlling_terminal"`
Expected: FAIL. Typical messages: `ValueError: None is not a valid ColorSupport` for the `None` rows; no `TypeError` for `is_unicode=`; `AttributeError: module 'yuio.io' has no attribute 'get_color_setting'`.

- [ ] **Step 5: Implement in `yuio/term.py`**

Replace the body tail of `get_tty` (from `caps = ...` to the end of the function) and its `color_support` parameter documentation:

```python
    :param color_support:
        as in :func:`get_term_from_stream`. The default detects: ``/dev/tty``
        is the controlling terminal, so ``TERM`` applies. Pass
        :func:`yuio.io.get_color_setting` to follow the program's
        :flag:`--color` flag.
```

```python
    _prepare_tty()
    if _TTY_OSTREAM is None or _TTY_ISTREAM is None:
        return None
    if not _same_device(_TTY_OSTREAM, _TTY_ISTREAM):
        return None
    return get_interactive_term_from_streams(
        _TTY_OSTREAM, _TTY_ISTREAM, color_support=color_support
    )
```

Replace `get_term_from_stream` entirely:

```python
def get_term_from_stream(
    ostream: _t.TextIO,
    /,
    *,
    color_support: ColorSupport | bool | None = ColorSupport.NONE,
) -> Term:
    """
    Describe the terminal attached to an output stream.

    The stream is plain unless you say otherwise. ``TERM`` and ``COLORTERM``
    describe the terminal the program was started from, so detection applies
    them only to a stream that is the process's controlling terminal (on
    Windows, its console). On Windows, VT processing is enabled for a console
    stream.

    :param ostream:
        output stream.
    :param color_support:
        how to color the stream:

        - a :class:`~yuio.color.ColorSupport` level is used as given;
        - :data:`False` is no color;
        - :data:`True` forces color on any stream: at least
          :attr:`ColorSupport.ANSI <yuio.color.ColorSupport.ANSI>`, raised to
          the level ``TERM`` and ``COLORTERM`` describe, or, in a continuous
          integration run, to the level the vendor supports. Output forced
          through a pager or into a file usually ends up on the controlling
          terminal anyway;
        - :data:`None` detects, the way a well-behaved program does:
          ``NO_COLOR`` and ``FORCE_NO_COLOR`` turn color off, ``FORCE_COLOR``
          forces it on as :data:`True` does, and otherwise the level ``TERM``
          and ``COLORTERM`` describe is applied if the stream is the
          controlling terminal; another terminal, a pipe or a file is plain.

        :mod:`yuio.io` resolves its standard streams with the program's
        setting, see :func:`yuio.io.get_color_setting`.

    """

    ostream_is_tty = _ostream_is_tty(ostream)
    is_unicode = stream_is_unicode(ostream)
    is_ctty = _is_ctty(ostream)
    # A console takes escape sequences only once this is on, whatever level
    # the caller asks for.
    vt_processing = is_ctty and _enable_vt_processing(ostream)

    if color_support is None:
        if _env_flag_is_set("YUIO_FORCE_FULL_TERM_SUPPORT"):
            # Set when recording docs demos.
            return Term(
                ostream,
                color_support=ColorSupport.ANSI_TRUE,
                ostream_is_tty=ostream_is_tty,
                is_unicode=True,
            )
        if "NO_COLOR" in os.environ or "FORCE_NO_COLOR" in os.environ:
            color_support = False
        elif "FORCE_COLOR" in os.environ:
            color_support = True

    if color_support is None or color_support is True:
        if vt_processing:
            level = ColorSupport.ANSI_TRUE
        elif is_ctty or color_support is True:
            level = _detect_color_support_from_env()
        else:
            level = ColorSupport.NONE
        if color_support is True:
            level = max(level, ColorSupport.ANSI)
    elif color_support is False:
        level = ColorSupport.NONE
    else:
        level = ColorSupport(color_support)

    return Term(
        ostream,
        color_support=level,
        ostream_is_tty=ostream_is_tty,
        is_unicode=is_unicode,
    )
```

Replace `get_interactive_term_from_streams` entirely:

```python
def get_interactive_term_from_streams(
    ostream: _t.TextIO,
    istream: _t.TextIO,
    /,
    *,
    color_support: ColorSupport | bool | None = ColorSupport.NONE,
) -> InteractiveTerm:
    """
    Describe the terminal attached to a pair of streams. See
    :func:`get_term_from_stream` for the arguments; this function also records
    whether the two streams are one device.

    """

    term = get_term_from_stream(ostream, color_support=color_support)
    return InteractiveTerm(
        ostream,
        istream,
        color_support=term.color_support,
        ostream_is_tty=term.ostream_is_tty,
        is_unicode=term.is_unicode,
        istream_is_tty=_istream_is_tty(istream),
        is_same_device=_same_device(ostream, istream),
    )
```

Delete `class _TermCapabilities`, `def _resolve_term_capabilities` and `def _as_color_support` in full.

In `detect_ci_color_support`'s docstring, replace the first paragraph with:

```
    Scan environment variables to detect an appropriate level of color support
    of a CI environment. This is the level forced color gets in a CI run,
    where the standard streams are pipes and nothing else describes them.
```

- [ ] **Step 6: Implement in `yuio/io.py`**

Replace `_make_terms`:

```python
def _make_terms(
    color: yuio.term.ColorSupport | bool | None,
    stderr_stream: _t.TextIO,
    stdout_stream: _t.TextIO,
) -> tuple[yuio.term.InteractiveTerm, yuio.term.InteractiveTerm]:
    # A windowed program has no standard input.
    istream = sys.stdin if sys.stdin is not None else yuio.util.ClosedIO()
    stderr_term = yuio.term.get_interactive_term_from_streams(
        stderr_stream, istream, color_support=color
    )
    stdout_term = yuio.term.get_interactive_term_from_streams(
        stdout_stream, istream, color_support=color
    )
    return stderr_term, stdout_term
```

In `setup`'s docstring, replace the `:param color:` entry:

```rst
    :param color:
        the program's color setting, passed to
        :func:`yuio.term.get_term_from_stream` for both standard streams.
        :data:`None` detects: ``NO_COLOR`` or ``FORCE_NO_COLOR`` turn color
        off, ``FORCE_COLOR`` forces it on, and otherwise ``TERM`` and
        ``COLORTERM`` are read for a standard stream that is the controlling
        terminal. :data:`True` forces color, :data:`False` turns it off,
        a :obj:`~yuio.color.ColorSupport` pins a level. :class:`yuio.app.App`
        passes the :flag:`--color` flag here, and :func:`get_color_setting`
        returns the result.
```

Add after the function `get_term`:

```python
def get_color_setting() -> yuio.term.ColorSupport | bool | None:
    """
    Get the program's color setting: the `color` given to :func:`setup`,
    or :data:`None`, which means detection.

    Pass it on to color a terminal of your own the way the standard streams
    are colored, as in
    ``MessageChannel.from_stream(stream, color_support=yuio.io.get_color_setting())``
    or ``yuio.term.get_tty(color_support=yuio.io.get_color_setting())``.
    See :func:`yuio.term.get_term_from_stream` for what each value does;
    note that :data:`True` colors any stream, a file included.

    """

    return _state().color
```

In the module docstring, add after `.. autofunction:: get_term` (keeping the blank lines around it):

```rst
.. autofunction:: get_color_setting
```

In `__all__`, add `"get_color_setting",` in alphabetical position (before `"get_term"`).

Replace `MessageChannel.from_stream`'s signature and docstring (the `return` stays):

```python
    @classmethod
    def from_stream(
        cls,
        ostream: _t.TextIO,
        /,
        *,
        color_support: (
            yuio.term.ColorSupport | bool | None
        ) = yuio.term.ColorSupport.NONE,
        **kwargs: _t.Any,
    ) -> _t.Self:
        """
        Make a channel over an output stream. The stream is plain unless
        `color_support` says otherwise: pass a level, :data:`True`,
        :data:`None` to detect, or :func:`get_color_setting` to follow the
        program's setting; see :func:`yuio.term.get_term_from_stream`.
        Keyword arguments are those of the constructor.

        """
```

- [ ] **Step 7: Build the fixture's terminals through `yuio.io`**

In `test/conftest.py`, in `_install_io_state`, replace the comment, the nested `build` function and the two lines that use it (`err_term = term or build(stderr)` and `out_term = build(stdout)`) with:

```python
    # `color` resolves the fixture's two default streams. `tty_color` overrides
    # what the state records, which is what a forced prompt resolves the mocked
    # controlling terminal with.
    err_term, out_term = yuio.io._make_terms(color, stderr, stdout)
    if term is not None:
        err_term = term
```

- [ ] **Step 8: Run the tests to see them pass**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider`
Expected: all pass. Then `grep -rn '_resolve_term_capabilities\|_TermCapabilities\|_as_color_support\|is_unicode=' yuio test conftest.py`; expected: only the two `is_unicode=True` lines in `test_unicode_cannot_be_stated`, the `is_unicode=` keyword inside the `Term(...)` and `InteractiveTerm(...)` constructor calls in `yuio/term.py`, and `is_unicode=True` in the mocked-terminal builders in `test/conftest.py` and `test/test_io.py`.

- [ ] **Step 9: Release notes and references**

In `CHANGELOG.md`, in the `## [Unreleased]` entry that begins ``- 💥 `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR`, `YUIO_FORCE_FULL_TERM_SUPPORT` ``, replace the text from the start of the entry through the sentence ending `` `allow_env_overrides` is gone.`` with:

```markdown
- 💥 Color detection follows the controlling terminal. `TERM` and `COLORTERM`
  describe the terminal the program was started from, so detection applies
  them only to a stream that is that terminal: a standard stream on another
  terminal, or in a program with no controlling terminal (one started through
  `setsid`), prints plain until you pass `--color`. Forced color (`--color`,
  `FORCE_COLOR`) keeps the level `TERM` describes on any stream, as before, so
  `prog --color | less -R` still shows every color. `NO_COLOR`,
  `FORCE_NO_COLOR`, `FORCE_COLOR` and `YUIO_FORCE_FULL_TERM_SUPPORT` now apply
  to a terminal resolved with `color_support=None`: the program's own standard
  streams, `yuio.term.get_tty()`, and a stream you pass `None` for. A terminal
  you build with `yuio.term.get_term_from_stream` or
  `yuio.io.MessageChannel.from_stream` is plain, even over a terminal, unless
  you pass `color_support=`: a level, `True`, `None` to detect, or
  `yuio.io.get_color_setting()`, the program's `--color` setting, to follow it.
  `allow_env_overrides` is gone.
```

In the migration table, replace the row that begins ``| changed | the color environment variables reaching every terminal you build`` with these two, padded to the column widths:

```
| changed | the color environment variables reaching every terminal you build            | they reach a terminal resolved with `color_support=None`: the standard streams, `get_tty()`, and what you pass `None` for         |
| changed | `TERM`/`COLORTERM` coloring any standard stream that is a terminal           | detection colors only the controlling terminal; pass `--color` elsewhere                                                          |
```

and add this row directly after the row that starts ``| added   | —`` and ends ``re-applied on every call``:

```
| added   | —                                                                            | `yuio.io.get_color_setting()`, the `--color` setting, to pass as `color_support=` to a terminal of your own                        |
```

In `.agents/skills/yuio/references/io-output.md`, replace the two signature lines:

```python
yuio.term.get_term_from_stream(ostream, /, *, color_support=ColorSupport.NONE) -> Term
yuio.term.get_interactive_term_from_streams(ostream, istream, /, *, color_support=ColorSupport.NONE) -> InteractiveTerm
```

and, in the "Forcing color support" section, replace the paragraph from `Env vars:` through `is plain unless you pass `color_support=`.` with:

```markdown
Env vars: `FORCE_COLOR` (force on), `NO_COLOR` / `FORCE_NO_COLOR` (force off) —
read by `yuio.term.get_term_from_stream` under `color_support=None`, and
nowhere else. CLI: apps built with `yuio.app` get `--color[=VALUE]`/`--no-color`
automatically (`VALUE` one of `true/false/ansi/ansi-256/ansi-true`), taking
priority over the env vars. The flag is passed to `yuio.io.setup(color=)` as
given and `yuio.io.get_color_setting()` returns it (`ColorSupport | bool |
None`). `color_support` on `get_term_from_stream` / `MessageChannel.from_stream`
/ `get_tty` takes a level, `False`, `True` (forced: at least ANSI, raised to
what `TERM` describes, on any stream) or `None` (detect: the env vars above,
then `TERM`/`COLORTERM` **only on the controlling terminal**; another tty, a
pipe or a file gets no color). A terminal you build yourself is plain by
default; pass `color_support=yuio.io.get_color_setting()` to follow the
program.
```

In `.agents/skills/yuio/references/app-cli.md`, replace `read by `yuio.term` when it resolves the program's own standard streams` with `read by `yuio.term.get_term_from_stream` under `color_support=None`, which is how the program's own standard streams are resolved`.

Run `poe lint` and keep the `clk` hook's changes to `CHANGELOG.md`.

- [ ] **Step 10: Run the per-task gate, then commit**

```bash
git add yuio/term.py yuio/io.py test/conftest.py test/test_term.py test/test_io.py \
    CHANGELOG.md .agents/skills/yuio/references/io-output.md \
    .agents/skills/yuio/references/app-cli.md
git commit -m "Detection reads TERM only on the controlling terminal; forcing reads it anywhere

\`get_term_from_stream\` takes a level, \`False\`, \`True\` or \`None\`. \`None\`
is the whole of detection, \`NO_COLOR\` and \`FORCE_COLOR\` included, and
applies \`TERM\` only to a stream that is the controlling terminal; \`True\`
reads it on any stream. \`_resolve_term_capabilities\` merges in, \`yuio.io\`
passes \`setup(color=)\` through and exposes it as \`get_color_setting()\`.
\`is_unicode=\` leaves the constructors. Windows path untested locally."
```

---

### Task 4: `get_tty` has no fallback, and `get_tty_size` measures what it is given

**Files:**
- Modify: `yuio/term.py` (module docstring; `__all__`; the `__stdin`/`__stdout`/`__stderr` names near line 128; `get_tty_size`; `get_tty_ostream`, `get_tty_istream`; `_find_tty`)
- Modify: `yuio/dbg.py` (`_terminal`, the `TTY` section)
- Modify: `CHANGELOG.md`
- Test: `test/test_term.py`, `test/test_dbg.py`

**Interfaces:**
- Changes: `yuio.term.get_tty()` returns `None` whenever `/dev/tty` (Windows: `CONIN$`/`CONOUT$`) cannot be opened.
- Changes: `yuio.term.get_tty_size(stream=None, /, fallback=(80, 24))` applies `COLUMNS`/`LINES` only when the measured stream is the controlling terminal, and opens `/dev/tty` only when `stream` is `None`.
- Removes: `yuio.term.get_tty_ostream`, `yuio.term.get_tty_istream`, the module names `__stdin`, `__stdout`, `__stderr`.

- [ ] **Step 1: Write the failing tests**

In `test/test_term.py`, replace the whole `TestFindTty` class with:

```python
@pytest.mark.no_io_setup
class TestFindTty:
    @pytest.mark.parametrize("can_open_tty", [True, False])
    def test_the_controlling_terminal_or_nothing(
        self, can_open_tty, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        tty_fd = None

        if os.name != "nt":
            _open = os.open

            def open(path, flags):
                nonlocal tty_fd
                assert tty_fd is None
                if path == "/dev/tty":
                    if can_open_tty:
                        tty_fd = _open(__file__, os.O_RDONLY)
                        return tty_fd
                    else:
                        raise OSError()
                else:
                    assert False

            monkeypatch.setattr("os.open", open)
        else:

            def windows_console_io(path, mode):
                nonlocal tty_fd
                if path in ["CONIN$", "CONOUT$"]:
                    if can_open_tty:
                        tty_fd = term_device
                        return WindowsConsoleIO(path, term_device)
                    else:
                        raise OSError()
                else:
                    assert False

            monkeypatch.setattr("io._WindowsConsoleIO", windows_console_io)

        term = yuio.term.get_tty()

        if not can_open_tty:
            assert term is None
            return
        assert term is not None
        assert term.ostream.name == ("/dev/tty" if os.name != "nt" else "CONOUT$")
        assert term.ostream.fileno() == tty_fd
        assert term.istream.name == ("/dev/tty" if os.name != "nt" else "CONIN$")
        assert term.istream.fileno() == tty_fd

    def test_a_missing_side_answers_with_nothing(
        self, monkeypatch: pytest.MonkeyPatch, ostream
    ):
        monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", True)
        monkeypatch.setattr(yuio.term, "_TTY_OSTREAM", ostream)
        monkeypatch.setattr(yuio.term, "_TTY_ISTREAM", None)

        assert yuio.term.get_tty() is None

    def test_the_sides_are_not_public(self):
        assert not hasattr(yuio.term, "get_tty_ostream")
        assert not hasattr(yuio.term, "get_tty_istream")
        assert "get_tty_ostream" not in yuio.term.__all__
        assert "get_tty_istream" not in yuio.term.__all__
```

If `MockTTYStream` has no other user in the file after this, delete the class.

In `TestQueryTerminalPalette`, delete `test_the_processes_own_standard_input_is_not_consulted`: it patches `yuio.term.__stdin`, which stops existing, and the fact it pins (the module holds no standard stream) is now checked by the module having no such name.

Add to `TestTtySize`:

```python
    def test_columns_and_lines_apply_only_to_the_controlling_terminal(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("COLUMNS", "50")
        monkeypatch.setenv("LINES", "10")
        stream = io.StringIO()

        monkeypatch.setattr(yuio.term, "_is_ctty", lambda *_: False)
        assert tuple(yuio.term.get_tty_size(stream)) == (80, 24)

        monkeypatch.setattr(yuio.term, "_is_ctty", lambda *_: True)
        assert tuple(yuio.term.get_tty_size(stream)) == (50, 10)

    def test_measuring_a_given_stream_opens_no_terminal(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        def opened():
            raise AssertionError("the terminal was opened")

        monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", False)
        monkeypatch.setattr(yuio.term, "_find_tty", opened)

        assert tuple(yuio.term.get_tty_size(io.StringIO())) == (80, 24)
```

In `test/test_dbg.py`, in both tests, replace `assert "tty output" in res` and `assert "tty input" in res` with `assert "controlling terminal" in res`.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py test/test_dbg.py -k "TestFindTty or TestTtySize or terminal_section"`
Expected: FAIL. `test_the_controlling_terminal_or_nothing[False]` with `assert <InteractiveTerm ...> is None`; `test_the_sides_are_not_public` on the first assertion; `test_columns_and_lines...` with `assert (50, 10) == (80, 24)`; `test_measuring_a_given_stream...` with `AssertionError: the terminal was opened`; the dbg tests on the new assertion.

- [ ] **Step 3: Implement in `yuio/term.py`**

Delete these three lines and the comment above them:

```python
# Redefine canonical streams so that we don't monkeypatch `sys.__std*__` in tests.
__stdin = sys.__stdin__
__stdout = sys.__stdout__
__stderr = sys.__stderr__
```

In `_find_tty`, delete everything after the `try/except/else` block: the `for stream in (__stderr, __stdout):` loop and the `if __stdin is not None ...` assignment. The `else:` branch's `return` becomes redundant; delete that line too, so the function ends with `_TTY_OSTREAM = tty_out`.

Delete `get_tty_ostream` and `get_tty_istream` in full. In the module docstring, delete `.. autofunction:: get_tty_ostream` and `.. autofunction:: get_tty_istream` with the blank lines after them. In `__all__`, delete `"get_tty_istream",` and `"get_tty_ostream",`.

Replace `get_tty_size`:

```python
def get_tty_size(
    stream: _t.TextIO | None = None, /, fallback: tuple[int, int] = (80, 24)
) -> os.terminal_size:
    """
    Like :func:`shutil.get_terminal_size`, but measures the given stream.

    :param stream:
        stream to measure. If not given, the controlling terminal is measured.
        ``COLUMNS`` and ``LINES`` describe the controlling terminal, so they
        override the measured width and height only for it.
    :param fallback:
        tuple with width and height that will be used if query fails.

    """

    if stream is None:
        _prepare_tty()
        stream = _TTY_OSTREAM

    columns = lines = 0
    if stream is not None and _is_ctty(stream):
        try:
            columns = int(os.environ["COLUMNS"])
        except (KeyError, ValueError):
            pass
        try:
            lines = int(os.environ["LINES"])
        except (KeyError, ValueError):
            pass

    if columns <= 0 or lines <= 0:
        try:
            size = os.get_terminal_size(stream.fileno())  # type: ignore
        except (AttributeError, ValueError, OSError):
            # stream is closed, detached, or not a terminal, or
            # os.get_tty_size() is unsupported
            size = os.terminal_size(fallback)
        if columns <= 0:
            columns = size.columns or fallback[0]
        if lines <= 0:
            lines = size.lines or fallback[1]

    return os.terminal_size((columns, lines))
```

- [ ] **Step 4: Implement in `yuio/dbg.py`**

In `_terminal`, replace the two `report.items.append(("tty output", ...))` / `("tty input", ...)` lines with:

```python
        report.items.append(("controlling terminal", repr(yuio.term.get_tty())))
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider`
Expected: all pass. Then `grep -rn 'get_tty_ostream\|get_tty_istream\|__stdin\|__stdout\|__stderr' yuio test docs/source .agents`; expected: no output.

- [ ] **Step 6: Release notes**

In `CHANGELOG.md`, in the `## [Unreleased]` entry that begins ``- 💥 `yuio.term.get_tty()` returns `yuio.term.InteractiveTerm | None` ``, delete the last sentence, from `The new `yuio.term.get_tty_ostream()`` to `or `None`.`. In the migration table, delete the row that begins ``| added   | —`` and names `yuio.term.get_tty_ostream()`.

In the entry that begins ``- 💥 `yuio.term.get_tty_size` takes the stream to measure``, add after `rewrite it as `get_tty_size(fallback=(100, 40))`.`:

```markdown
  `COLUMNS` and `LINES` describe the controlling terminal, so they override
  the measured size only when the measured stream is it.
```

In the migration table, add after the row that begins ``| changed | `yuio.term.get_tty_size(fallback)` measuring``, padded to the column widths:

```
| changed | `COLUMNS`/`LINES` overriding the size of any stream `get_tty_size` measures  | they override the controlling terminal's size only                                                                                |
```

Run `poe lint` and keep the `clk` hook's changes.

- [ ] **Step 7: Run the per-task gate, then commit**

```bash
git add yuio/term.py yuio/dbg.py test/test_term.py test/test_dbg.py CHANGELOG.md
git commit -m "get_tty is the controlling terminal or nothing

Without \`/dev/tty\` there is no controlling terminal, so the fallback to
the standard streams is gone, and with it the module's copies of them and
\`get_tty_ostream\`/\`get_tty_istream\`. \`get_tty_size\` applies
\`COLUMNS\`/\`LINES\` only to the controlling terminal and opens nothing
when given a stream."
```

---

### Task 5: The device facts `yuio.io` reads are public

**Files:**
- Modify: `yuio/term.py` (module docstring "Utilities" section; `__all__`; `_same_device`; the three `_is_foreground` definitions; new `_has_console_window` in each platform branch; the `_IsWindowVisible.restype` line)
- Modify: `yuio/io.py` (`_console_is_attached`; every `yuio.term._same_device`, `yuio.term._is_foreground`, `yuio.term._ostream_is_tty`)
- Modify: `test/conftest.py`, `test/test_conftest.py`, `test/test_io.py`, `test/test_term.py` (renames in patches)
- Modify: `CHANGELOG.md`

**Interfaces:**
- Produces: `yuio.term.same_device(a: _t.TextIO, b: _t.TextIO) -> bool` (public), the former `_same_device`, unchanged behaviour.
- Produces: `yuio.term.is_foreground(stream: _t.TextIO | None) -> bool` (public), the former `_is_foreground`, unchanged behaviour: POSIX, whether our process group holds the terminal behind `stream`; Windows, whether the console window is visible (`stream` is ignored, there is one console).
- Produces: `yuio.term._has_console_window() -> bool`. POSIX and other: `True`. Windows: the console window exists and is visible.
- Removes: `yuio.term._same_device`, `yuio.term._is_foreground`.

- [ ] **Step 1: Write the failing tests**

Add to `test/test_term.py`, after `TestSameDevice`:

```python
class TestPublicDeviceFacts:
    def test_same_device_and_is_foreground_are_public(self):
        assert "same_device" in yuio.term.__all__
        assert "is_foreground" in yuio.term.__all__
        assert not hasattr(yuio.term, "_same_device")
        assert not hasattr(yuio.term, "_is_foreground")

    def test_io_reads_no_private_device_fact(self):
        source = pathlib.Path(yuio.io.__file__).read_text(encoding="utf-8")
        private = set(re.findall(r"yuio\.term\._(\w+)", source))
        assert private <= {"IN_CI", "may_stop_on", "pause", "has_console_window"}
```

Add `import yuio.io` to the test module's imports if it is not there.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py -k TestPublicDeviceFacts`
Expected: 2 failed, the first on `"same_device" in yuio.term.__all__`, the second listing `same_device`, `is_foreground` and `ostream_is_tty` in the set.

- [ ] **Step 3: Rename across the tree**

Run:

```bash
grep -rl '_same_device\|_is_foreground' yuio test | grep -v '__pycache__' | xargs sed -i \
    -e 's/\b_same_device\b/same_device/g' \
    -e 's/\b_is_foreground\b/is_foreground/g'
```

Then `git diff --stat`; expected files: `yuio/term.py`, `yuio/io.py`, `test/conftest.py`, `test/test_conftest.py`, `test/test_io.py`, `test/test_term.py`. Check with `git diff` that every change is one of the two names (a comment in `test/conftest.py` and one in `yuio/io.py` also change; that is fine). `is_same_device`, the `InteractiveTerm` field, has a different word boundary and is untouched; confirm with `grep -c is_same_device yuio/term.py` before and after.

- [ ] **Step 4: Make them public in `yuio/term.py`**

Give `same_device` a docstring and move it up, directly under `get_tty_size`:

```python
def same_device(a: _t.TextIO, b: _t.TextIO, /) -> bool:
    """
    Check whether two streams are one open file: the terminal that shows
    a prompt is the one that reads the answer, or a stream reaches the
    terminal tasks are drawn on.

    """
```

(the body is unchanged.)

In each platform branch, `is_foreground` gets a docstring. POSIX:

```python
    def is_foreground(stream: _t.TextIO | None) -> bool:
        """
        Check whether this process is in the foreground on the terminal
        behind `stream`: it can draw there and read keys. A stopped or
        backgrounded process is not.

        On Windows, where there is one console, this checks that its window
        is visible, and `stream` is ignored.

        """
```

Windows and the final branch get the same docstring. Under `is_foreground` in each branch add:

```python
    def _has_console_window() -> bool:
        return True
```

on POSIX and the final branch, and on Windows:

```python
    def _has_console_window() -> bool:
        window = _GetConsoleWindow()
        return bool(window) and bool(_IsWindowVisible(window))
```

While there, fix the line after `_IsWindowVisible.argtypes = [ctypes.wintypes.HWND]`: it reads `_SetConsoleMode.restype = ctypes.wintypes.BOOL` and must read `_IsWindowVisible.restype = ctypes.wintypes.BOOL`.

In `__all__`, add `"is_foreground",` and `"same_device",` in alphabetical position. In the module docstring's "Utilities" section, add after `.. autofunction:: get_tty_size`:

```rst
.. autofunction:: same_device

.. autofunction:: is_foreground
```

- [ ] **Step 5: `yuio.io` stops reading the private names**

In `yuio/io.py`:

```python
def _console_is_attached():
    # On Windows, there is no way to bring a process to foreground (AFAIK?).
    # Thus, we need to check if there's a console window.
    return yuio.term._has_console_window()
```

In `_Display.wrap_streams`, replace the nested `reaches_the_tasks`:

```python
            tasks = self._term.ostream

            def reaches_the_tasks(stream: _t.TextIO) -> bool:
                # `same_device` compares descriptors, so a wrapped stream answers
                # for the stream underneath it.
                return self._term.ostream_is_tty and yuio.term.same_device(
                    stream, tasks
                )
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider`
Expected: all pass. Then `grep -rn 'yuio\.term\._' yuio/io.py`; expected: only `_IN_CI` (if present), `_may_stop_on`, `_pause`, `_has_console_window`.

- [ ] **Step 7: Release note**

In `CHANGELOG.md`'s migration table, add after the `get_color_setting` row from Task 3, padded to the column widths:

```
| added   | —                                                                            | `yuio.term.same_device(a, b)` and `yuio.term.is_foreground(stream)`, the device facts `yuio.io` decides with                       |
```

Run `poe lint` and keep the `clk` hook's changes.

- [ ] **Step 8: Run the per-task gate, then commit**

```bash
git add yuio/term.py yuio/io.py test/conftest.py test/test_conftest.py test/test_io.py test/test_term.py CHANGELOG.md
git commit -m "same_device and is_foreground are public

They are the device facts \`yuio.io\` decides with, and a channel of your
own needs the same. \`yuio.io\` asks for a console window by name instead of
through \`is_foreground(None)\`. Windows path untested locally."
```

---

### Task 6: `stream_is_unicode` becomes private

**Files:**
- Modify: `yuio/term.py` (module docstring "Utilities" section; `__all__`; the function; its caller in `get_term_from_stream`)
- Modify: `CHANGELOG.md`
- Test: `test/test_term.py`

**Interfaces:**
- Produces: `yuio.term._stream_is_unicode(stream: _t.TextIO, /) -> bool`. Removes the public `yuio.term.stream_is_unicode`.

- [ ] **Step 1: Write the failing test**

Add to `TestColorDetection` in `test/test_term.py`:

```python
    def test_the_encoding_check_is_not_public(self):
        assert not hasattr(yuio.term, "stream_is_unicode")
        assert "stream_is_unicode" not in yuio.term.__all__
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py -k test_the_encoding_check_is_not_public`
Expected: FAIL on the first assertion.

- [ ] **Step 3: Implement**

In `yuio/term.py`:

- In the module docstring, delete the line `.. autofunction:: stream_is_unicode` and the blank line after it.
- In `__all__`, delete `"stream_is_unicode",`.
- Rename the function and drop its docstring (the name says it):

```python
def _stream_is_unicode(stream: _t.TextIO, /) -> bool:
    encoding = getattr(stream, "encoding", None) or locale.getpreferredencoding() or ""
    encoding = encoding.casefold()
    return "utf" in encoding or "unicode" in encoding
```

- In `get_term_from_stream`, change the call to `is_unicode = _stream_is_unicode(ostream)`.

Run `grep -rn 'stream_is_unicode' yuio test docs/source .agents | grep -v '_stream_is_unicode'`; expected: only the new test's two lines.

- [ ] **Step 4: Run the test to see it pass**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py`
Expected: all pass.

- [ ] **Step 5: Release note**

In `CHANGELOG.md`'s migration table, add after the row that begins ``| removed | `yuio.term.Term.terminal_theme` ``, padded to the column widths:

```
| removed | `yuio.term.stream_is_unicode(stream)`                                        | `yuio.term.get_term_from_stream(stream).is_unicode`                                                                               |
```

Run `poe lint` and keep the `clk` hook's changes.

- [ ] **Step 6: Run the per-task gate, then commit**

```bash
git add yuio/term.py test/test_term.py CHANGELOG.md
git commit -m "stream_is_unicode is private to yuio.term"
```

---

### Task 7: One function asks the terminal for its palette

A behaviour-preserving merge. The tests' seam moves from `_query_standard_colors` to `_query_term`, the raw exchange underneath.

**Files:**
- Modify: `yuio/term.py` (`query_terminal_palette`, `_query_standard_colors`)
- Test: `test/test_term.py` (`TestQueryTerminalPalette`)

**Interfaces:**
- Consumes: `yuio.term._query_term(ostream, istream, query: str) -> str | None` (unchanged; returns the terminal's reply without the trailing DA1 answer, or `None`).
- Removes: `yuio.term._query_standard_colors`. `yuio.term.query_terminal_palette(term, /) -> TerminalPalette | None` keeps its signature and behaviour.

- [ ] **Step 1: Move the tests onto the new seam**

In `test/test_term.py`, add under the `palette_for_tests = ...` definition:

```python
# What `_query_term` hands back for the canned reply: everything before the
# device-attributes answer.
_OSC_REPLY = MockOStream._OSC_R.removesuffix("\x1b[?c")
```

In `TestQueryTerminalPalette`, replace the three tests that patch `_query_standard_colors` (`test_a_terminal_that_cannot_run_widgets_is_not_asked`, `test_a_terminal_in_the_background_is_not_asked`, `test_nothing_is_cached`) with these four:

```python
    @pytest.mark.parametrize(
        "change",
        [
            dict(is_same_device=False),
            dict(color_support=yuio.color.ColorSupport.NONE),
        ],
        ids=["split", "colorless"],
    )
    def test_a_terminal_that_cannot_run_widgets_is_not_asked(
        self, change, answering_terminal, monkeypatch
    ):
        called = []
        monkeypatch.setattr(yuio.term, "_query_term", lambda *a: called.append(a))
        term = dataclasses.replace(answering_terminal, **change)
        assert yuio.term.query_terminal_palette(term) is None
        assert called == []

    def test_a_terminal_in_the_background_is_not_asked(
        self, answering_terminal, monkeypatch
    ):
        called = []
        monkeypatch.setattr(yuio.term, "_query_term", lambda *a: called.append(a))
        monkeypatch.setattr(yuio.term, "is_foreground", lambda *_, **__: False)
        assert yuio.term.query_terminal_palette(answering_terminal) is None
        assert called == []

    def test_disabled_queries_are_not_sent(self, answering_terminal, monkeypatch):
        called = []
        monkeypatch.setattr(yuio.term, "_query_term", lambda *a: called.append(a))
        monkeypatch.setenv("YUIO_DISABLE_OSC_QUERIES", "1")
        assert yuio.term.query_terminal_palette(answering_terminal) is None
        assert called == []

    def test_nothing_is_cached(self, answering_terminal, monkeypatch):
        answers = iter([None, _OSC_REPLY])
        monkeypatch.setattr(yuio.term, "_query_term", lambda *_: next(answers))
        assert yuio.term.query_terminal_palette(answering_terminal) is None
        assert yuio.term.query_terminal_palette(answering_terminal) == palette_for_tests
```

(`test_a_query_error_propagates`, `test_a_reply_is_parsed_into_a_palette` and `test_the_old_name_is_gone` stay as they are.)

- [ ] **Step 2: Run them; they pass against the current code**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py -k TestQueryTerminalPalette`
Expected: all pass. `_query_standard_colors` already calls `_query_term`, so the tests hold before and after the merge; that is what makes them a safety net for it.

- [ ] **Step 3: Merge the two functions**

In `yuio/term.py`:

1. Cut the whole `query_terminal_palette` function (signature, docstring, the two guards) from its place above `_find_tty`.
2. Paste it in place of the `def _query_standard_colors(...)` signature line, so its docstring and guards sit directly above the old body.
3. Replace the pasted function's last line, `return _query_standard_colors(term.ostream, term.istream)`, with nothing: the old body follows it.
4. In the old body, change the one call `_query_term(ostream, istream, query)` to `_query_term(term.ostream, term.istream, query)`.

The function now begins:

```python
def query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None:
    """
    Ask a terminal for its colors.

    ...docstring unchanged...

    """

    if not term.can_run_widgets:
        return None
    if not is_foreground(term.ostream) or not is_foreground(term.istream):
        return None
    if "YUIO_DISABLE_OSC_QUERIES" in os.environ:
        return None

    query = "\x1b]10;?\x1b\\\x1b]11;?\x1b\\" + "".join(
        [f"\x1b]4;{i};?\x1b\\" for i in range(16)]
    )
    response = _query_term(term.ostream, term.istream, query)
    if not response:
        return None
```

and continues with the reply parsing exactly as it was, down to `return TerminalPalette(...)`.

Run `grep -rn '_query_standard_colors' yuio test`; expected: no output.

- [ ] **Step 4: Run the tests to see them still pass**

Run: `uv run --no-sync python -m pytest -q -p no:cacheprovider test/test_term.py test/test_io.py`
Expected: all pass.

- [ ] **Step 5: Run the per-task gate, then commit**

```bash
git add yuio/term.py test/test_term.py
git commit -m "query_terminal_palette holds the whole colour query"
```

---

### Task 8: Final gate

**Files:** none new. Fixes only what the gate finds.

- [ ] **Step 1: Leftover check**

Run:

```bash
grep -n 'XXX' yuio/term.py yuio/io.py
grep -rn '_resolve_term_capabilities\|_TermCapabilities\|_as_color_support\|get_tty_ostream\|get_tty_istream\|_ISTREAM_HANDLE\|_VT_PROCESSING\|_set_console_vt_mode\|_query_standard_colors\|yuio\.term\._same_device\|yuio\.term\._is_foreground\|yuio\.term\.stream_is_unicode' yuio test docs/source .agents
grep -rn 'NO_COLOR\|FORCE_COLOR\|FORCE_NO_COLOR\|YUIO_FORCE_FULL_TERM_SUPPORT' yuio/io.py yuio/app.py
git status --short | grep -v '^??'
```

Expected: the first two print nothing. The third prints only docstring mentions (`setup`'s `:param color:`; `yuio.app`'s flag help, if any). The fourth prints exactly ` M yuio/string.py` and ` M yuio/theme.py`, the author's out-of-scope notes, untouched.

- [ ] **Step 2: Comment self-review**

Read `git diff a8f5b62 HEAD -- yuio/` once for comments. Per `CLAUDE.md`: cut any comment that restates the code, narrates history, or names a decision or review item. Commit any cut as `Trim comments`.

- [ ] **Step 3: Full gate**

Run each and read the tail of its output:

```bash
poe lint
poe test-all
poe doc
```

Expected: `poe lint` exits 0 with no file modified; `poe test-all` ends with `congratulations :)` and every environment `OK` (3.14t, 3.14, 3.13, 3.12, 3.11, 3.10, type-pyright, type-ty, type-pyrefly, lint); `poe doc` ends with `build succeeded` and prints no warning that names `yuio/term.py`, `yuio.io.get_color_setting`, `yuio.term.same_device` or `yuio.term.is_foreground`.

- [ ] **Step 4: Try it on a real terminal**

Run from a terminal (not from a captured session):

```bash
P='import yuio.io, yuio.term; print(yuio.io.get_color_setting(), yuio.io.get_term().color_support, yuio.term.get_tty())'
uv run --no-sync python -c "$P"
NO_COLOR=1 uv run --no-sync python -c "$P"
setsid -w uv run --no-sync python -c "$P"
uv run --no-sync python -c "$P" 2>/dev/null
FORCE_COLOR=1 uv run --no-sync python -c "$P" 2>/dev/null
COLUMNS=50 uv run --no-sync python -c 'import yuio.term, sys; print(yuio.term.get_tty_size(), yuio.term.get_tty_size(open("/dev/null", "w")))'
```

Expected, in a truecolor terminal: `None ANSI_TRUE InteractiveTerm(...)` (or the level your `TERM` describes); `None NONE InteractiveTerm(...)` with `color_support=NONE` inside; `None NONE None`; `None NONE InteractiveTerm(...)`; `None ANSI_TRUE InteractiveTerm(...)`; `os.terminal_size(columns=50, lines=<your height>) os.terminal_size(columns=80, lines=24)`.

- [ ] **Step 5: Report**

State what ran and what it printed. Name the three things that could not be verified here: the Windows branches of `_is_ctty`, `_enable_vt_processing`, `_enter_raw_mode`, `_read_keycode` and `_has_console_window`; `test_the_null_device_is_not_the_console`, which only CI on Windows runs; and the `_IsWindowVisible.restype` fix.
