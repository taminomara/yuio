# Security Analysis: controlling-terminal colour detection (`a8f5b62..HEAD`)

## Scope

Branch `feat/term-theme-policy-split`, commit range `a8f5b62..HEAD`. This is a medium-sized change across 12 files.

- First-party code: `yuio/term.py`, `yuio/io.py`, `yuio/dbg.py`
- Tests: `test/conftest.py`, `test/test_conftest.py`, `test/test_dbg.py`, `test/test_io.py`, `test/test_term.py`
- Docs: `.agents/skills/yuio/references/app-cli.md`, `.agents/skills/yuio/references/io-output.md`, `CHANGELOG.md`, `docs/source/by_example/dbg.rst`
- Dependency manifests: `pyproject.toml`, `uv.lock`. Neither changed in this range. The only runtime dependency is `typing-extensions>=4.13,<5`, locked at 4.15.0.

Out of scope: `yuio/string.py` and `yuio/theme.py`. They hold uncommitted edits that are not part of this change.

## Summary

The change narrows trust in the environment and in devices. `TERM`, `COLORTERM`, `COLUMNS` and `LINES` now apply only to the controlling terminal. `get_tty()` no longer falls back to the standard streams. Windows console state is tracked per handle instead of in globals. No proven vulnerability was introduced or made worse, and no locked dependency has a known advisory that this change affects.

| Severity | Count |
|----------|-------|
| Critical | 0     |
| High     | 0     |
| Medium   | 0     |

Full analysis written to: /home/tami/p/yuio/docs/plans/ctty-color-detection/artifacts/security-analysis.md

## Findings

> **A01 — Broken Access Control:** No proven vulnerability found. Checked: this is a library with no endpoints, sessions or authorization. The new public functions `same_device`, `is_foreground` and `yuio.io.get_color_setting` (`yuio/term.py`, `yuio/io.py:986`) only read process-local state. None of them grants access to a resource the caller could not already open.

> **A02 — Cryptographic Failures:** No proven vulnerability found. Checked: the changed code has no secrets or credentials. `yuio/dbg.py:338` now reports `repr(yuio.term.get_tty())` instead of the reprs of the two tty streams. That is a device name such as `/dev/tty` or `CONOUT$` plus colour and tty flags. It is no more sensitive than the output it replaces.

> **A03 — Injection:** No proven vulnerability found. Checked: the changed paths have no SQL, shell or template sinks. The escape-sequence sink in `query_terminal_palette` (`yuio/term.py`, merged with `_query_standard_colors`) writes a constant query string. Its reply parser is unchanged by the merge. Under `color_support=True`, ANSI escapes are now written to any stream, including files. This is documented behaviour that the caller opts into, and the escapes come from Yuio's own theme, not from attacker data. So it adds no injection path.

> **A04 — Insecure Design:** No proven vulnerability found. Checked: under `None` (detect), the new `get_term_from_stream` logic gives no colour to a terminal that is not the controlling one. `get_tty_size` (`yuio/term.py:404-441`) now applies `COLUMNS` and `LINES` only when `_is_ctty(stream)` is true, so environment trust is narrower than before. `_find_tty` no longer adopts `sys.__stderr__`, `sys.__stdout__` or `sys.__stdin__` as "the TTY". This means prompts and OSC queries can no longer be routed to an inherited standard stream that belongs to another session.

> **A05 — Security Misconfiguration:** No proven vulnerability found. Checked: `YUIO_FORCE_FULL_TERM_SUPPORT` is now read only under `color_support=None`, so its scope is narrower. On unknown platforms, `_enable_vt_processing` (which raises `OSError`) is only reached when `_is_ctty` is true, and `_is_ctty` always returns `False` there. The short-circuit in `vt_processing = is_ctty and _enable_vt_processing(ostream)` therefore never raises. No debug path was added.

> **A06 — Vulnerable and Outdated Components:** No proven vulnerability found. Checked: `pyproject.toml` and `uv.lock` did not change in `a8f5b62..HEAD`. The runtime dependency is typing-extensions 4.15.0, which has no known advisory. Spot-checked dev and doc tooling locks: jinja2 3.1.6, urllib3 2.7.0, requests 2.34.0, setuptools 82.0.1, pygments 2.20.0, sphinx 9.1.0, virtualenv 21.3.2, certifi 2026.4.22, idna 3.15, filelock 3.29.0. None is at a version with a known CVE, and none is shipped at runtime.

> **A07 — Identification and Authentication Failures:** No proven vulnerability found. Checked: the change has no authentication, tokens or secret comparisons.

> **A08 — Software and Data Integrity Failures:** No proven vulnerability found. Checked: the changed code does no deserialization. The terminal palette reply is parsed by the existing `_query_term` and regex parsing, which this change did not touch apart from moving the call site. Windows raw mode (`_enter_raw_mode`, `_read_keycode`) now uses the `istream` handle it is given instead of a global `CONIN$` handle. A non-console handle makes `GetConsoleMode` fail and raise `WinError`, so no unvalidated input is read. The original console mode is restored in `finally`.

> **A09 — Security Logging and Monitoring Failures:** No proven vulnerability found. Checked: the `yuio.dbg` bug-report section changed only in which terminal it describes. No credentials or PII reach logs.

> **A10 — Server-Side Request Forgery (SSRF):** No proven vulnerability found. Checked: the changed code has no network or URL handling.

> **Protocol 1 — Input-to-Sink Tracing:** No proven vulnerability found. Inputs traced:
> - Environment variables `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR`, `YUIO_FORCE_FULL_TERM_SUPPORT`, `TERM` and `COLORTERM` lead to the `ColorSupport` enum, which is bounded.
> - `COLUMNS` and `LINES` lead to `int()`, guarded by `ValueError`. Values of 0 or less fall back to measuring the device.
> - The terminal reply to the OSC query leads to the palette parser, which is unchanged.
> - The `stream.fileno()` handle leads to `tcgetpgrp`, `GetConsoleMode` and `SetConsoleMode`. Every call is wrapped or raises a typed error.
>
> None of these reaches a shell, filesystem path, SQL or template sink.

> **Protocol 2 — Auth/Authz Decision Audit:** No proven vulnerability found. Checked: the only decision points are device-trust gates:
> - `_is_ctty`: on POSIX, `tcgetpgrp` succeeds only for the session's controlling terminal. On Windows, `GetConsoleMode` succeeds only on a console handle.
> - `is_foreground` and `query_terminal_palette`: they still require `can_run_widgets`, foreground on both ends, and no `YUIO_DISABLE_OSC_QUERIES`.
> - `get_tty`: it still requires `same_device(ostream, istream)`.
>
> Removing the standard-stream fallback makes these gates stricter, not looser.

> **Protocol 3 — Secret and PII Pattern Search:** No proven vulnerability found. Checked: searched the diff for password, secret, token, api_key, credential, private_key and Bearer. No literals were found. The PTY emulator in `test/conftest.py:528-605` contains only fixed colour-reply bytes. It strips colour variables from a child environment built by `clean_child_env()`.

> **Protocol 4 — Dependency Vulnerability Check:** No proven vulnerability found. See A06. The manifests were not modified by this range.

## YAGNI Findings (advisory)

None raised. Two-pass review:

- **`same_device`, `is_foreground` made public; `get_color_setting` added.**
  - Pass 1 (evidence): these pass the evidence test. They have live in-repo callers: `yuio/io.py` calls `same_device` at lines 767, 3289, 5096 and 5291, and `is_foreground` at line 5333. They also have a recorded requirement: implementation-plan D6 and D11, which address the author's stated concern that `yuio.io` reaches into internals users cannot reach.
  - Pass 2: no anti-pattern matched.
- **`_has_console_window`** on POSIX and other platforms is a constant `True`. It replaces an `os.name` branch at the call site, so it is a refactor rather than speculative generality.
- **Per-handle Windows console state (D8)** removes globals. That is less code, not more.

## Security Improvement Summary

### What Was Found

No SEC findings were raised for this change. The change narrows how much the code trusts the environment and the standard streams:
- `TERM`, `COLORTERM`, `COLUMNS` and `LINES` apply only to the controlling terminal.
- `get_tty()` no longer adopts inherited standard streams.
- Windows console modes are scoped to the handle they belong to.

### How to Improve

No remediation is required: there are no SEC findings.

### How to Prevent This Going Forward

1. Keep device-trust decisions (`_is_ctty`, `same_device`, `is_foreground`) as the single gate before writing escape queries or reading keys. New callers of `query_terminal_palette` should go through the same `interactive()` check that `yuio.io` uses.
2. Keep the Windows CI job running the console-handle paths (`_enable_vt_processing`, `_enter_raw_mode`, `_read_keycode`), since they cannot be exercised locally on Linux.
