# Security Analysis: IO devices and channels (test suite, branch `main`, commit `f183b9b`)

## Scope

Branch: `main`. Commit under review: `f183b9b` ("IO devices and channels").

Files analyzed:

- `/home/taminomara/p/yuio/conftest.py`
- `/home/taminomara/p/yuio/test/conftest.py`
- `/home/taminomara/p/yuio/test/test_io.py`
- `/home/taminomara/p/yuio/test/test_term.py`
- `/home/taminomara/p/yuio/test/test_string.py`
- `/home/taminomara/p/yuio/test/test_app.py`
- `/home/taminomara/p/yuio/test/test_conftest.py`
- `/home/taminomara/p/yuio/test/test_exec.py`
- `/home/taminomara/p/yuio/test/test_widget.py`
- `/home/taminomara/p/yuio/test/test_public_exports.py`
- `/home/taminomara/p/yuio/test/test_parse.py`

Dependency manifests analyzed:

- `/home/taminomara/p/yuio/pyproject.toml` (runtime deps, `dependency-groups`, uv workspace)
- `/home/taminomara/p/yuio/uv.lock` (pinned versions for all 100+ resolved packages)
- `/home/taminomara/p/yuio/tox.toml`, `/home/taminomara/p/yuio/poe_tasks.toml`, `/home/taminomara/p/yuio/pytest.toml` (how the test processes are launched)
- `/home/taminomara/p/yuio/test/test_deps/dbg_dep/pyproject.toml`, `/home/taminomara/p/yuio/test/test_deps/dbg_hooks/pyproject.toml` (in-repo workspace test helpers)

Library code was read where a test in scope traces into it and the trace could cross a trust
boundary: `yuio/io.py` (`edit`, `shell`, `_ask`, `_report_skipped_question`,
`_wait_for_foreground`, `MessageChannel`), `yuio/term.py` (`_may_stop_on`, `_parent_of`,
`_pause`, `_enter_raw_mode`), `yuio/exec.py` (handler resolution), `yuio/parse.py` /
`yuio/secret.py` (secret masking), `yuio/widget.py` (render sanitization).

## Summary

The change adds ~9,500 lines of tests around a reworked output layer; the risky machinery it
introduces (subprocess snippets, pseudo-terminals, a job-control shell that sends `SIGKILL` to
process groups, and direct mutation of process-wide globals) was traced end to end and is
confined to processes and groups the harness itself creates. No hardcoded secrets, no injection
sink reachable from untrusted input, and no known-vulnerable pinned dependency were found; the
manifests are untouched by this commit.

| Severity | Count |
|----------|-------|
| Critical | 0     |
| High     | 0     |
| Medium   | 0     |

Full analysis written to: /home/taminomara/p/yuio/docs/plans/io-devices-and-channels/artifacts/security-analysis.md

## Findings

No finding met the evidence standard. Each category below records what was traced and why it is
clear.

> **A01 — Broken Access Control:** No proven vulnerability found. Checked: this is a terminal I/O
> library with no HTTP surface, no endpoints, no CORS configuration, and no multi-user
> authorization model. The nearest analogue to an access-control decision is the prompt gate
> (`yuio/io.py:1694` `_prompt_state()` / `interactive()`), which decides whether a question may
> read from the user. It is fail-closed: with no `default`, a gated question raises `UserIoError`
> rather than proceeding (`test/test_io.py:2252`, `test/test_io.py:2260`). The `--interactive`
> override is a command-line flag, i.e. it is already inside the caller's trust boundary — an
> attacker able to set it can set any other argument too.

> **A02 — Cryptographic Failures:** No proven vulnerability found. Checked: grepped all eleven
> files for `password|secret|api_key|token|credential|BEGIN RSA|Bearer |Authorization|ssn|
> credit_card|private_key`. Every hit is a test identifier or an assertion about masking
> (`test/test_parse.py:2346`, `test/test_io.py:2305`); the only literal is the string
> `"secret"` used as a CLI value in `test/test_app.py:521`, which is test data, not a credential.
> The secret-redaction path was verified rather than assumed: `_report_skipped_question`
> (`yuio/io.py:1681`) branches on `parser.is_secret()` and prints "applying the default" instead
> of the value, `yuio/secret.py:64` renders `SecretValue` as `"***"` for both `str` and `repr`,
> and both skip-report sites are covered (`test/test_io.py:2305`, `test/test_io.py:4293`).
> Subprocess environments are scrubbed of CI markers but otherwise inherit `os.environ`
> (`test/conftest.py:395`, `test/test_io.py:5535`); the children are locally written snippets
> under `tmp_path`, so no secret crosses a trust boundary.

> **A03 — Injection:** No proven vulnerability found. Checked: no SQL and no database layer
> exists. OS command execution was traced at every site. `yuio/io.py:2222-2237` runs the editor
> through a shell on POSIX (`shell=True`) — deliberate, because `$EDITOR` may carry flags — but
> the only interpolated value is the temp-file path, wrapped in `shlex.quote()`, and the path
> itself comes from `tempfile.mkstemp()`; this code is unchanged by the commit. The test suite's
> own subprocess calls all use argument lists, never a shell string
> (`test/conftest.py:401`, `test/conftest.py:428`, `test/conftest.py:447`,
> `test/conftest.py:479`, `test/test_io.py:2760`, `test/test_io.py:5581`). `test/test_app.py:1185`
> uses `exec()` on a template whose only interpolated value is a signature string from the
> test's own `@pytest.mark.parametrize` table, not from any input. Terminal-escape injection was
> probed specifically: `MessageChannel.info("%s", data)` does pass raw `\x1b`/`\a` through to the
> destination (verified experimentally), but every parser-produced error message renders the
> offending value with `%r` — a value of `"\x1b[2J…"` comes out as the literal text
> `'\x1b[2J…'` — and the widget renderer maps control characters to spaces via
> `_UNPRINTABLE_TRANS` (`yuio/widget.py:939`). No path was found in which the library itself
> feeds unescaped untrusted bytes to a terminal.

> **A04 — Insecure Design:** No proven vulnerability found. Checked: every subprocess the suite
> starts carries a bound — `timeout=60` for snippets (`test/conftest.py:408`,
> `test/test_io.py:2767`), `timeout=180` for the type checkers (`test/conftest.py:434`),
> a 60-second deadline plus a kill path for the job-control shell
> (`test/test_io.py:5606-5620`), `signal.alarm(30)` inside the nested-child snippet
> (`test/test_io.py:5758`), and `join(timeout=10)` for the pty drain threads
> (`test/test_io.py:5623`). The ancestor walk in `yuio/term.py:1119` is bounded at 64 iterations
> against a `/proc` cycle. `_Output` construction is single-shot under contention and no theme is
> lost (`test/test_io.py:210`), i.e. the multi-step setup is not left half-applied.

> **A05 — Security Misconfiguration:** No proven vulnerability found. Checked: the env toggles
> the suite manipulates (`FORCE_COLOR`, `NO_COLOR`, `YUIO_FORCE_FULL_TERM_SUPPORT`,
> `YUIO_DISABLE_OSC_QUERIES`, `YUIO_THEME_PATH`, `CI` and the vendor markers in
> `yuio.term._CI_ENV_VARS`) affect rendering only and are cleared from the developer's shell by
> the autouse `no_ci_markers` fixture (`test/conftest.py:228`) and from every child process
> (`test/conftest.py:396`, `test/test_io.py:2753`, `test/test_io.py:5536`). Temp material is
> created with `tempfile.mkstemp`/`mkdtemp` (mode 0600/0700) at `yuio/io.py:2213`,
> `yuio/io.py:2362`, `yuio/io.py:2376`, `yuio/io.py:2418`, and `test/test_io.py:6680` is a
> regression test asserting the shell rcfile leaves nothing behind. Assertion messages print
> child stdout/stderr (`test/conftest.py:410`), which is local diagnostic output, not a
> client-facing error channel.

> **A06 — Vulnerable and Outdated Components:** No proven vulnerability found. Checked: the
> commit modifies neither `pyproject.toml` nor `uv.lock` (`git show f183b9b --stat` lists no
> manifest), so no dependency is introduced. The single runtime dependency is
> `typing-extensions 4.15.0` (`uv.lock`). Development/test pins were read from `uv.lock` and
> compared against known advisories: `pytest 9.1.0`, `pytest-cov 7.1.0`,
> `pytest-regressions 2.11.0`, `sybil 9.3.0`, `jsonschema 4.26.0`, `pyyaml 6.0.3`,
> `toml 0.10.2`, `pyright 1.1.410`, `ty 0.0.23`, `pyrefly 1.2.0`, `ruff 0.15.13`, `prek 0.4.0`,
> `tox 4.55.1`, `tox-uv 1.35.2`, `pygithub 2.9.1`, `genbadge 1.1.3`, `sphinx 9.1.0`,
> `furo 2025.12.19`, `sphinx-autobuild 2025.8.25`, plus transitives
> `jinja2 3.1.6` (at or above the CVE-2025-27516 fix), `urllib3 2.7.0` (above the CVE-2025-50181/50182
> fix in 2.5.0), `requests 2.34.0` (above the CVE-2024-47081 fix in 2.32.4),
> `setuptools 82.0.1` (above the CVE-2025-47273 fix in 78.1.1), `virtualenv 21.3.2` (above the
> CVE-2024-53899 fix), `pyjwt 2.13.0` (above the CVE-2024-53861 fix in 2.10.1),
> `cryptography 48.0.1`, `pillow 12.2.0` (above the CVE-2025-48379 fix in 11.3.0),
> `certifi 2026.4.22`. No pinned version matches a known advisory.
> Unverified: could not run an advisory-database query for these pins, because this environment
> has no network access; the assessment rests on advisory knowledge current to the model's
> training cutoff, and a fresh `uv pip audit`/`osv-scanner` pass is the way to confirm it.

> **A07 — Identification and Authentication Failures:** No proven vulnerability found. Checked:
> there is no authentication mechanism, no session or token handling, and no hardcoded
> credential. There is no security-sensitive comparison to make constant-time — the equality
> checks in scope compare rendered screens (`test/conftest.py:1484`), stream identities, and
> process-group ids.

> **A08 — Software and Data Integrity Failures:** No proven vulnerability found. Checked: no
> `pickle`, `marshal`, `shelve`, `yaml.load`, or `eval` of external data appears in any file in
> scope. Deserialization is limited to `json.loads` over the stdout of locally spawned,
> first-party processes: the type checkers (`test/conftest.py:436`, `test/conftest.py:496`) and
> the isolated snippets the suite itself writes (`test/test_string.py:7225`,
> `test/test_io.py:988`). `ast.parse` at `test/test_io.py:1022` reads yuio's own source from the
> checkout. There is no webhook endpoint or signature to verify.

> **A09 — Security Logging and Monitoring Failures:** No proven vulnerability found. Checked: the
> logging paths exercised here are diagnostic, not audit. `test/test_term.py:831` asserts that an
> interrogation failure is logged with `yuio.term._LOCK` released (so a logging handler cannot
> deadlock the terminal) and `test/test_term.py:842` asserts that a report which cannot be placed
> is dropped rather than raised. Logged content is question text and reasons; secret values are
> excluded by the `is_secret()` branch verified under A02.

> **A10 — Server-Side Request Forgery:** No proven vulnerability found. Checked: grepped the
> files in scope for `urlopen|requests\.|socket\.|http://|https://` — no hits. The only URLs the
> code handles are OSC-8 hyperlink payloads that are written to a terminal and parsed back by the
> screen-comparison helper (`test/conftest.py:1510`, `test/conftest.py:1722`); nothing is
> fetched.

### Attack-Angle Protocols

> **Protocol 1 — Input-to-Sink Tracing:** No proven vulnerability found. Sources traced: command
> line (`sys.argv` scanning for `--color`/`--interactive` in `yuio/term.py`, exercised by
> `test/test_app.py:585-700`), environment (`EDITOR`, `VISUAL`, `SHELL`, `ZDOTDIR`,
> `YUIO_THEME_PATH`, CI markers), standard input including redirected files and pseudo-terminals,
> subprocess output (`yuio/exec.py` handlers), and theme files. Sinks traced: shell execution
> (`yuio/io.py:2231` — quoted path, editor string is by design shell-interpreted and comes from
> the environment), process execution (argument lists elsewhere), file writes (all under
> `tmp_path` or `mkstemp`/`mkdtemp`), signal delivery (see Protocol 2), and terminal writes
> (sanitized by the widget renderer; `%r` in parser errors). No source reaches a sink without an
> intervening quote, parameterization, or escaping step.

> **Protocol 2 — Auth/Authz Decision Audit:** No proven vulnerability found. In the absence of
> authentication, the analogous decisions are (a) the prompt gate, audited under A01, and (b) the
> signal/process-group decisions, which are the genuinely destructive operations in this change.
> `test/test_io.py:5487` `_kill_the_session` was audited line by line: the group it derives from
> `pgid_path` is written by the harness's own shell as the pid of a child that has just called
> `os.setsid()` or `os.setpgid(0, 0)` (`test/test_io.py:5420-5433`, `test/test_io.py:5452`), the
> value is guarded by `isdigit()` so an empty pre-seeded file (`test/test_io.py:5551`) cannot
> become `killpg(0, …)`, and the second kill targets `os.getpgid(shell.pid)` where `shell` was
> started with `start_new_session=True` (`test/test_io.py:5598`) — a session of its own — and has
> not been reaped, because `communicate(timeout=…)` raises before `wait()`. Neither kill can
> reach the pytest process group or the developer's shell. `yuio/term.py:1178` `_pause()` signals
> only `os.getpid()`, and the tests that would otherwise stop the suite replace it with a
> recorder (`test/test_io.py:5273`). `os.tcsetpgrp`, `os.setsid`, and `preexec_fn` appear only
> inside spawned single-threaded children.

> **Protocol 3 — Secret and PII Pattern Search:** No proven vulnerability found. The pattern
> sweep described under A02 returned only test identifiers and masking assertions. No `BEGIN RSA`,
> `Bearer `, `Authorization:`, API key, or personal-data field name appears in any file in scope.
> No test writes outside `tmp_path`; the suite contains no `rmtree`, `os.remove`, or `unlink`
> call at all, so there is no deletion path to redirect.

> **Protocol 4 — Dependency Vulnerability Check:** No proven vulnerability found. See A06 for the
> manifest list, the pinned versions read from `uv.lock`, and the advisory comparison, including
> the disclosure about the absence of a live advisory feed.

## Focus-Area Assessment: Unit-Test Design

Requested assessment of the tests themselves — sense, fixture architecture, coverage, over-engineering,
and duplication. No fixes were made. Nothing in this section is a security finding.

### What works well

1. **Mixin base classes for I/O arrangements.** `_SeparateDestinations` (`test/test_io.py:1657`),
   `_BackgroundedPrompt` (5217), `_ForcedPromptWithNoTerminalToMoveTo` (5317), `_EditTest` (6185),
   and `_StreamsWithoutDescriptors` (6296) express "which streams point where" once and let
   subclasses override a single fixture (`default_term`, `prompt_state`, `tty_ostream`). This is
   idiomatic pytest and it keeps a combinatorial matrix readable.
2. **Global-state hygiene is enforced, not hoped for.** `setup_io` (`test/conftest.py:290`) asserts
   fourteen module globals are pristine on entry and resets them on exit, and the root
   `conftest.py:22-24` repeats the check for Sybil examples. In a module built on process-wide
   singletons this is the difference between a deterministic suite and an order-dependent one.
3. **The job-control harness is careful where it needs to be.** `_run_as_a_job`
   (`test/test_io.py:5499`) starts drain threads before the shell so a full pty buffer cannot wedge
   the job, closes the slave descriptors in a `finally`, bounds everything with a deadline, and
   refuses impossible arrangements up front (5518). The `ValueError` at 5518 and the
   `TestJobControlHarness*` classes (5781, 5803) are tests *of the harness*, which is the right
   instinct for machinery this delicate.
4. **Expensive work is amortized.** `test/test_string.py:7223` runs one subprocess in a
   module-scoped fixture and four tests assert against the parsed result, instead of four spawns.
   `assert_types` (`test/conftest.py:514`) parametrizes over three checkers and puts the `full` and
   "3.14 only" marks on the fixture params rather than on every test that uses it.
5. **Names carry the specification.** `test_a_prompt_in_the_background_stops_the_program_so_it_can_be_resumed`
   and `test_the_report_names_the_question_the_value_and_the_reason` state the behaviour; the
   short comments explain the OS-level "why" (for example 5450, 5466, 5657) without narrating the
   code.

### Duplication that parametrization or extraction would remove

1. **`setup_io_fresh` is copied five times verbatim** — `test/test_io.py:49`, `388`, `839`, `888`,
   `2850` — with a sixth, subtly different copy at `2907` that omits the teardown. The teardown half
   already exists as a standalone fixture, `restore_wrapped_streams` (`test/test_io.py:2708`). One
   module-level fixture (`fresh_io_globals`) requested by name, or `pytestmark`-applied, would
   collapse all six and remove the risk of the variants drifting apart.
2. **`setup_io` is shadowed four times in `test_term.py`** — `446`, `621`, `793`, `852` — in two
   distinct bodies, to opt those classes out of the conftest autouse fixture. The mechanism is
   implicit: it works only because the names match, so renaming the conftest fixture would silently
   re-enable full I/O installation for those classes. An explicit opt-out (a marker the conftest
   fixture consults, or a `raw_terminal_state` fixture it depends on) would make the intent visible
   and survive a rename.
3. **The child-process environment scrub exists in three places** — `test/conftest.py:395-399`,
   `test/test_io.py:2752-2758`, `test/test_io.py:5535-5541` — each popping `FORCE_COLOR`,
   `YUIO_FORCE_FULL_TERM_SUPPORT`, `CI`, and `yuio.term._CI_ENV_VARS`. A single
   `_snippet_env(**extra)` helper in `test/conftest.py` would keep the three call sites honest; the
   isolation this provides is asserted by `TestJobControlHarnessIsolation`
   (`test/test_io.py:5781`), so a drift between copies would be caught in only one of them.
4. **`_CHILD_LAUNCHES` exists but three edit/shell pairs do not use it.** The parametrization at
   `test/test_io.py:6404` is applied at 6486, 6552, 6622, and 6639 — but the identical-in-shape
   pairs at `6309`/`6671` (no file descriptors), `6387`/`6396` (non-descriptor `fileno`), and
   `6415`/`6423` (nobody watching) are still written twice. Folding them in would delete about
   thirty lines and, more usefully, guarantee edit and shell stay covered symmetrically. The first
   pair is also 360 lines apart, so a change to one is easy to miss.
5. **`TestColorFlag` and `TestInteractiveFlag` are ~90% the same class** (`test/test_app.py:589`
   and `test/test_app.py:646`): six tests each, differing only in the flag name, the option class,
   and the accepted value list. One class parametrized over
   `(flags, option_cls, good_values, bad_values)` would halve it and make the "these two flags must
   behave identically because both are pre-scanned from `sys.argv`" invariant explicit rather than
   implied by the parallel structure.
6. **The four-stream silence assertion recurs about fifteen times** in `_SeparateDestinations`
   subclasses — the `default_ostream` / `ostream` / `stdout` / `stderr` block at
   `test/test_io.py:1732-1735` and its copies at 1746, 1762, 1777, 1795, 1814, 1848, 2184, 2334,
   and onward. A helper such as `assert_only(default_ostream, expected)` that takes the four
   streams from a fixture would shorten each test to its point and make an added fifth destination
   a one-line change.
7. **`TestAsk` (3313) and `TestAskNoColor` (3848) mirror each other's matrix** — `test_simple`,
   `test_empty`, `test_format`, `test_add_colon`, `test_dont_add_colon`, `test_default`,
   `test_default_overridden`, `test_default_optional`, and so on. Here the duplication is largely
   earned, because the expected renderings are genuinely different artefacts (widget versus plain
   prompt). The cheaper win is to share the *input* table between the two classes and keep two
   expectation maps, so a new `ask` option cannot be added to one mode and forgotten in the other.

### Complexity worth a second look

1. **`RcCompare.__post_init__` carries two copy-paste defects** (`test/conftest.py:1403-1407` lists
   `(self.colors, "colors")` twice and never checks `urls` height; `test/conftest.py:1477` repeats
   `colors_is_space` where `urls_is_space` belongs). Paired with `_render_screen`'s `J` handler
   (`test/conftest.py:1680-1686`), which truncates `text` and `colors` but not `urls`, a
   clear-screen followed by a URL assertion can compare lists of different lengths with no
   diagnostic. These lines predate this commit (`git blame` points at `f215627`, "Support
   hyperlinks in widgets"), so this is not something the change introduced — but it sits in the
   harness this change leans on heavily, and it is a three-line fix.
2. **`MakeDestination` (`test/test_io.py:2524`) and `MakeDefaultDestination`
   (`test/test_io.py:9150`) are `Protocol` classes declared for local factory fixtures.** They buy
   precise typing for a four-argument closure used in one module. That is defensible under a strict
   pyright configuration, but it is the kind of ceremony worth reviewing if the file grows further.
3. **The drain threads are joined before their master descriptors are closed**
   (`test/test_io.py:5622-5626`). In the ordinary path the threads see EOF and exit long before the
   ten-second join expires. If one ever did not — a grandchild still holding a slave open after a
   kill — the code would close a descriptor while a thread is blocked reading it, and a reused
   descriptor number could route that read somewhere unrelated. Closing the masters first (which
   makes the reads fail fast) and then joining removes the window. This is robustness, not a
   demonstrated defect: no test currently reaches that path.
4. **Direct global assignment sits beside `monkeypatch` in the same files** — for example
   `yuio.term._EXPLICIT_COLOR_SUPPORT = True` at `test/test_io.py:3059`, `3070`, `3082`, `3098`,
   `9277` and `yuio.term._TTY_OSTREAM, yuio.term._TTY_ISTREAM = …` at `test/test_io.py:5265`.
   These are safe today because `_reset_terminal_resolution()` runs in the `setup_io` teardown, but
   the two styles have different failure modes (one restores the previous value, the other resets
   to a fixed default), and a reader has to know which globals the reset covers. `_IN_CI`, for
   instance, is set in `setup_io` but is not among the globals `_reset_terminal_resolution()`
   clears.

### Coverage judgement

The tests do exercise what the change claims. Each bullet of the commit message maps to named
tests: per-channel destinations and the refusal to re-route
(`TestSeparateDestinations`, `TestAChannelWritesToItsOwnDestination`); one construction point and
one terminal (`TestFirstTouch`, `TestPublicationOrder`, `TestStreamsBoundAtSetup`); selective
stream wrapping (`TestWhichChannelsReachTheTaskTerminal`,
`TestWrappedStreamsResolveToTheirDestination`); process-wide interactivity and the CLI overrides
(`TestInteractive`, `TestColorFlag`, `TestInteractiveFlag`); the split of `default` and
`default_interactive` plus the skip report (`TestSkippedQuestionReport` and its five sibling
classes); and one resolution path for `ask`/`edit`/`shell` including the backgrounded case
(`TestPromptsUnderJobControl`, `TestAChildAcrossTwoTerminals`, `_CHILD_LAUNCHES` users). The
end-to-end job-control coverage is Unix-only by construction (`@pytest.mark.linux`/`darwin`), which
is inherent to the feature rather than a gap in the tests.

## Security Improvement Summary

### What Was Found

No proven vulnerability was found in the eleven files reviewed or in the pinned dependency set.
The areas that carried the most risk were traced rather than assumed clear: the job-control
harness's `SIGKILL` delivery reaches only process groups the harness created
(Protocol 2); the only shell-interpreted command string quotes its one interpolated value
(A03); the skip report and the prompt echo both consult `parser.is_secret()` and the bundled
secret type renders as `***` (A02); parser errors render offending input with `%r`, which
neutralizes terminal escape sequences (A03); and the commit adds no dependency, with every
pinned version sitting at or above its known advisory fix (A06). One limitation is recorded on
the A06 entry itself: the dependency conclusion rests on advisory knowledge rather than a live
database query, because this environment has no network access.

### How to Improve

There is no security remediation to perform. The items below come from the test-design
assessment and are offered as quality work, in rough order of value:

1. Extract the six copies of `setup_io_fresh` into one fixture and reuse the existing
   `restore_wrapped_streams` teardown, so the variant at `test/test_io.py:2907` cannot keep
   drifting from the other five.
2. Make the `setup_io` opt-out in `test/test_term.py` explicit — a marker or a named fixture —
   rather than relying on name shadowing that a rename would silently undo.
3. Fold the `edit`/`shell` pairs at `test/test_io.py:6309`/`6671`, `6387`/`6396`, and
   `6415`/`6423` into the `_CHILD_LAUNCHES` parametrization that already exists at 6404.
4. Merge `TestColorFlag` and `TestInteractiveFlag` into one parametrized class, making the
   "both flags are pre-scanned and must behave alike" invariant explicit.
5. Hoist the triplicated child-process environment scrub into a single `_snippet_env` helper.
6. Introduce a small `assert_only(...)` helper for the fifteen repetitions of the four-stream
   silence assertion.
7. Repair the two copy-paste defects in `RcCompare.__post_init__` and the missing `urls`
   truncation in `_render_screen`'s clear-screen handler — pre-existing, cheap, and they restore a
   guard the harness currently only appears to have.
8. Close the pty master descriptors before joining the drain threads in `_run_as_a_job`, closing
   the descriptor-reuse window described above.

### How to Prevent This Going Forward

1. Add a dependency-advisory step to CI (`uv pip audit`, `osv-scanner`, or Dependabot on
   `uv.lock`) so the A06 conclusion is re-derived from a live database on every lock change rather
   than from a reviewer's recall.
2. Keep the "no shell string" rule for subprocess calls enforceable: `ruff` can flag
   `subprocess` calls with `shell=True` via the `S` (flake8-bandit) ruleset, with a targeted
   `noqa` on the one deliberate site in `yuio/io.py`, which documents the exception instead of
   leaving it to be rediscovered.
3. Keep destructive-signal helpers (`killpg`, `setsid`, `tcsetpgrp`) in one named function per
   file, as `_kill_the_session` already is, and keep the harness's own self-tests
   (`TestJobControlHarness*`) growing alongside it — that pairing is what made this audit
   tractable.
4. Treat "is the value secret?" as a property of the parser, tested at every print site. The two
   existing tests (`test/test_io.py:2305`, `test/test_io.py:4293`) are the pattern; any new site
   that renders an answer or a default deserves a matching one.
5. When a new sink writes attacker-influenced text to a terminal, route it through the widget
   renderer or `%r`, both of which already neutralize control characters, rather than through a
   bare `"%s"` format argument.
