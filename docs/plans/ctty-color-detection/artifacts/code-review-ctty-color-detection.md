# Code Review: ctty-color-detection (commits `a8f5b62..HEAD` on `feat/term-theme-policy-split`)

Scope: the twelve commits that implement `docs/plans/ctty-color-detection/implementation-plan.md`.
The earlier part of the branch has its own review under `docs/plans/io-devices-and-channels/artifacts/`.

## 📋 Review Summary

| Task ID  | Category | File                    | Fix     | Description                                                                 |
| -------- | -------- | ----------------------- | ------- | --------------------------------------------------------------------------- |
| SUGG-001 | Docs     | `yuio/term.py:444`      | by hand | The public `same_device` docstring lists its callers instead of its rule     |
| SUGG-002 | Docs     | `yuio/term.py:512`      | by hand | `detect_ci_color_support` docstring says forced colour gets its level, which is wrong when it is `NONE` |
| SUGG-003 | Behavior | `yuio/term.py:613`      | by hand | May never fire — Windows console output mode is rewritten on every terminal construction |
| SUGG-004 | API      | `yuio/term.py:955`      | by hand | Public `is_foreground` keeps a `None` parameter with no caller and three copies of one docstring |

### Review Recommendation

This code can be merged, but the suggestions should be reviewed first.

Outcome: all four suggestions were applied in the follow-up commit "Review fixes: public device facts read as docs, VT mode is merged into the console mode". The YAGNI items were left as documented.

## Recommended Changes

### 🔵 Suggestions

**SUGG-001** `yuio/term.py:444` Someone reading the API docs for `same_device` learns who calls it, not what it answers. The docstring reads "Check whether two streams are one open file: the terminal that shows a prompt is the one that reads the answer, or a stream reaches the terminal tasks are drawn on." The clause after the colon names two uses from inside Yuio, written as if they were the definition. Every reader sees this, since the docstring is new and public in this change. The Windows rule the body applies appears only in a code comment: when Windows reports no identity for a handle, two terminals count as one device and two pipes do not. State the rule in the docstring and drop the caller list. The body is unchanged from before this change, so the only work is wording. **Fix:** by hand.

```suggestion
    """
    Check whether two streams are the same open file.

    On Windows, handles that report no identity (consoles, pipes) are compared
    by kind: two console streams are one device, two pipes are not.

    """
```

**SUGG-002** `yuio/term.py:512` (enclosing member: `detect_ci_color_support`, confirmed by reading lines 510-520 in isolation) The `detect_ci_color_support` docstring tells the reader "This is the level forced color gets in a CI run." That is wrong when the function returns `NONE`, which is the common case: forced colour then gets at least `ANSI`, because `get_term_from_stream` raises the level to `ANSI` under `True`. The sentence is new in this change. Say that forced colour is raised to this level when it is higher than `ANSI`. **Fix:** by hand.

```suggestion
    of a CI environment. Forced color is raised to this level in a CI run,
    where the standard streams are pipes and nothing else describes them.
```

**SUGG-003** `yuio/term.py:613` (enclosing member: `get_term_from_stream`, confirmed by reading lines 567-648 in isolation) May never fire — a user only notices if their program or host sets an extra console flag, and the worst case is cosmetic. On Windows, each time Yuio builds a terminal object for the console, it sets the console's output mode to the same three flags. Any other output flag the host or the program had set is cleared. That now happens on every `setup`, on every prompt, and on every `MessageChannel.from_stream` over a console stream. Before this change it happened once per process. The validator confirmed that the fixed flag set and the "even for plain output" behaviour are both pre-existing; only the per-call frequency is new. Read the current mode, OR the VT flag into it, and skip the write when it is already set. The Windows path was not run in this review. **Fix:** by hand.

```suggestion
            handle = msvcrt.get_osfhandle(ostream.fileno())
            mode = ctypes.wintypes.DWORD()
            if not _GetConsoleMode(handle, ctypes.byref(mode)):
                return False
            wanted = (
                mode.value
                | _ENABLE_PROCESSED_OUTPUT
                | _ENABLE_WRAP_AT_EOL_OUTPUT
                | _ENABLE_VIRTUAL_TERMINAL_PROCESSING
            )
            if wanted == mode.value:
                return True
            return bool(_SetConsoleMode(handle, wanted))
```

**SUGG-004** `yuio/term.py:955` Anyone reading the new public `is_foreground` sees that it accepts `None`, which gives `False` on POSIX and nothing different on Windows. The only caller that passed `None` was inside `yuio.io`, and this change replaced it with `_has_console_window()`, so no caller remains. The same docstring is also copied into the POSIX, Windows and fallback definitions, and the sentence "On Windows ... `stream` is ignored" appears in all three. Anyone reading the docs or the source sees both problems, every time. Tighten the parameter to `stream: TextIO` and keep the Windows sentence in the Windows copy only. The three copies are needed because each platform branch defines its own function, so the fix is wording rather than restructuring. **Fix:** by hand.

> **Deferred tests:** The following test cases were considered but excluded because brittleness risk outweighs value:
> Windows per-handle raw mode, key read and VT processing (local tests would only assert on mocks; CI covers Windows); the exact `repr` of the controlling terminal in the bug report; `reaches_the_tasks` reading the cached `ostream_is_tty` (behaviour-preserving); direct tests of the real `is_foreground` and POSIX `_has_console_window` (a rename, already exercised by the pseudo-terminal palette test).

### 🟡 YAGNI

> These findings will not be corrected unless explicitly requested. They are documented so the team can decide consciously whether to keep, simplify, or defer the items.

**YAGNI-001** **[Simpler-version available]** `yuio/term.py:971` and `yuio/term.py:1116` — `_has_console_window` repeats the Windows body of `is_foreground` (`GetConsoleWindow` plus `IsWindowVisible`) and returns `True` on POSIX. Evidence present: plan decision D11 names it, so it passes the evidence test. The simpler form is one Windows window check that both functions share, and `is_foreground` on Windows returns that check's result. Reopen / keep when: the two checks are meant to diverge, for example once `is_foreground` on Windows learns to use the stream it is given.

**YAGNI-002** **[Speculative configuration knob]** `test/conftest.py:574` — `run_on_a_terminal` takes an `extra_env` parameter that no test passes. Failing evidence: no caller in the repository. The simpler form drops the parameter until a test needs a different environment. Reopen / keep when: a pseudo-terminal test needs an environment the harness does not already set.

**YAGNI-003** **[Symmetry / completeness]** `test/test_term.py:408`, `test/test_term.py:471`, `test/test_term.py:722` — three tests assert only that removed names (`get_tty_ostream`, `get_tty_istream`, `_same_device`, `_is_foreground`, `stream_is_unicode`) stay removed. Evidence present: the implementation plan asked for them, and the repository has earlier tests of the same shape (`test_the_old_name_is_gone`). The simpler form is no test, since a removed name has no code path to regress. Reopen / keep when: the team wants removed names pinned as a convention; the precedent suggests it does.

## ✅ What's Good

- Every input the design listed as risky has a test that pins it, including two that run the real thing: a pseudo-terminal probe in `test/test_term.py` checks the controlling terminal, another terminal, a pipe, a file and a new session in one run, and the forced-colour-in-CI case is pinned in both `test_term.py` and `test_io.py`.
- The behaviour changes are documented where a user will meet them. The validator refuted eleven specialist findings by pointing at the CHANGELOG entries, the migration rows and the docstrings this change adds.
- `yuio/io.py` no longer resolves colour on its own. The setting flows through unchanged and comes back out of `get_color_setting()`, so there is no second resolver to drift from the terminals.
