# Security Analysis: `feat/term-theme-policy-split` — Term/InteractiveTerm split, io state, per-destination themes

## Scope

Branch `feat/term-theme-policy-split` in `/home/taminomara/p/yuio`, diffed against `main`
(`git diff main...HEAD`, 51 files, 9758 lines).

First-party files analysed:

- `yuio/term.py`, `yuio/io.py`, `yuio/app.py`, `yuio/theme.py`, `yuio/string.py`,
  `yuio/parse.py`, `yuio/cli.py`, `yuio/dbg.py`, `yuio/doc.py`, `yuio/widget.py`,
  `yuio/scripts/showkey.py`, `yuio/ext/sphinx/autodoc.py`
- `conftest.py`, `test/conftest.py`, `test/test_app.py`, `test/test_dbg.py`,
  `test/test_doc.py`, `test/test_exec.py`, `test/test_io.py`, `test/test_parse.py`,
  `test/test_string.py`, `test/test_term.py`, `test/test_theme.py`
- `examples/cookbook/custom_task.py`, `examples/cookbook/print_to_file.py`,
  `examples/docs/*.py`, `examples/theme.py`, `examples/widgets/*.py`
- `.agents/skills/yuio/SKILL.md`, `.agents/skills/yuio/references/*.md`, `CHANGELOG.md`,
  `docs/source/by_example/dbg.rst`, `docs/source/by_example/interactive_things.rst`,
  `docs/source/by_example/themes.rst`, `docs/source/cookbook/print_to_file.rst`

Supporting (unchanged) code read for trace completeness: `yuio/util.py`, `yuio/color.py`,
`yuio/exec.py` call sites.

Dependency manifests located and analysed:

- `/home/taminomara/p/yuio/pyproject.toml` (runtime + `dev`/`test`/`doc`/`lint`/`ci`/`test-extra` groups)
- `/home/taminomara/p/yuio/uv.lock` (resolved, pinned versions — the authority for versions below)
- `/home/taminomara/p/yuio/tox.toml`, `/home/taminomara/p/yuio/poe_tasks.toml` (no dependency pins)
- Workspace members `test/test_deps/dbg_dep`, `test/test_deps/dbg_hooks` (local, `[tool.uv.sources] workspace = true`)

`git diff main...HEAD -- pyproject.toml uv.lock` is **empty**: this branch introduces,
removes and upgrades no dependency.

## Summary

Adversarial review of the `Term`/`InteractiveTerm` split, the private `yuio.io._IoState`,
the `yuio.app` argv prescan, `Theme.for_term`, and the per-destination width change found
no proven, exploitable vulnerability introduced or worsened by this branch, and no
known-vulnerable pinned dependency. The change is, on balance, a net security improvement:
it narrows the conditions under which Yuio writes OSC query sequences to a terminal, makes
`InteractiveTerm.is_tty` require that input and output be the same device, adds an explicit
type guard on `MessageChannelBase.__init__`, and fixes an unbounded-memory loop in the text
wrapper.

| Severity | Count |
|----------|-------|
| Critical | 0     |
| High     | 0     |
| Medium   | 0     |

Full analysis written to: /home/taminomara/p/yuio/docs/plans/term-theme-policy-split/artifacts/security-analysis.md

## Findings

No finding met the evidence standard (file + line + exact snippet + demonstrated exploit
path, or dependency + pinned version + CVE). Every OWASP category and attack-angle protocol
is recorded below with what was examined.

> **A01 — Broken Access Control:** No proven vulnerability found. Checked: this is an
> in-process terminal-IO library with no endpoints, no HTTP surface, no CORS configuration,
> no multi-tenant identifiers and no server-side authorization decisions. The only
> new authority-bearing surface is the private `yuio.io._IoState` (`yuio/io.py:588-669`),
> reachable only through module-private `_state()`/`_configure()` from inside the same
> process. `yuio/dbg.py:310-333` reads it through those privates; the report is written to
> `sys.__stdout__` by the user who invoked `--yuio-bug-report--`, i.e. it does not cross a
> trust boundary.

> **A02 — Cryptographic Failures:** No proven vulnerability found. Checked: the secret
> handling paths that the change re-plumbs. `_report_skipped_question`
> (`yuio/io.py:1798-1826`) still branches on `parser.is_secret()` and omits the value;
> `Secret.describe_value` (`yuio/parse.py:3690-3691`) returns `"***"`, so the answer echo
> at `yuio/io.py:1914-1921` cannot print a typed secret; `Secret._replace_error`
> (`yuio/parse.py:3673-3688`) rebuilds `ParsingError` without `raw`, so the
> `channel.error(e)` retry loop at `yuio/io.py:1966-1969` cannot echo a mistyped secret.
> `_getpass` (`yuio/io.py:1992-2028`) still clears `termios.ECHO` on `io.term.istream` and
> restores it in a `finally`; the rename from `channel` to `_PromptIo` does not change which
> file descriptor is reconfigured. `grep` over every added line of the diff for
> `password|secret|api_key|token|credential|private_key|BEGIN RSA|Bearer |Authorization|ssn|credit_card`
> returned only the literal `"secret payload"` in a test at `test/test_io.py:8401` (which
> asserts a channel over a custom sink does *not* leak to the default stream) and the
> pre-existing `"Warning: Password input may be echoed."` notice.

> **A03 — Injection:** No proven vulnerability found. Checked: the branch has no SQL, no
> ORM and no template engine. `grep` over every added line for
> `eval(|exec(|pickle|os.system|shell=True|getoutput|__import__|importlib|yaml.load|marshal|subprocess.`
> returned zero hits — the change adds no new sink of any kind. The one shell-invoking call
> in the reviewed files, `subprocess.getoutput("wslinfo --version")` at `yuio/dbg.py:301`,
> is a constant literal with no interpolation and is untouched by the diff.
> `yuio/io.py:2477-2530` (`shell()`) still passes the prompt marker through the child
> environment (`env["__YUIO_PROMPT_MARKER"]`) rather than interpolating it into the
> generated rc script, and the diff changes only its `_prompt_io` call.

> **A04 — Insecure Design:** No proven vulnerability found. Checked: the new
> `_IoState._palette()` (`yuio/io.py:609-640`) is bounded — it caches under `_IO_LOCK` and
> sets `_palette_known` so the query runs at most once per colour setting; the underlying
> `_read_keycode` raises `TimeoutError` after 250 ms of silence
> (`yuio/term.py:1082-1091`), so `_query_term`'s DA1 loop (`yuio/term.py:909-912`)
> terminates. `_adapt_themes` (`yuio/io.py:642-669`) restores `_themes_adapted = False` on
> `BaseException`, so a failing `for_term` leaves no partial state. The branch also *fixes*
> an unbounded-memory loop: `yuio/string.py:1985-1988` now guards
> `while word and self.current_line_width + word_width > self.width`, where the previous
> code could append lines until memory ran out. The new `width=None` path routes through
> `width = sys.maxsize` (`yuio/string.py:1174-1175`); every consumer of that value is a
> comparison, and `grep` for `* width|* ctx.width|* self.width` across `yuio/` found only
> `yuio/widget.py:1775` (`rc.width`, a render-frame width bounded by the tty size), so no
> allocation scales with the sentinel.
>
> Non-security robustness observation, recorded so it is not lost: in
> `yuio/theme.py:1857-1880`, `seen = set()` is declared and read (`if path in seen: continue`)
> but never populated, so a `YUIO_THEME_PATH` JSON file whose `include` names itself loops
> forever appending to `loaded_partials`. This is pre-existing (the diff touches only the
> function signature and the removed `fallback_width` field), the feature is marked
> `# NOTE: loading themes from json is beta, don't use it yet.`, and the environment
> variable is set by whoever launches the process, so no trust boundary is crossed. It is
> **not** raised as a security finding.

> **A05 — Security Misconfiguration:** No proven vulnerability found. Checked: no debug flag
> is enabled by default — `App.is_dev_mode` (`yuio/app.py:1276-1281`) still derives from
> `"dev" in self.version.casefold()`, unchanged. Error paths do not widen: `yuio/io.py:672-677`
> (`_place_notice`) and `yuio/io.py:632-639` swallow secondary failures, and
> `yuio/dbg.py:310-339` wraps each new report group in `report_exc`, which prints only
> `str(e)`, not a traceback, for a group that cannot be read. The new default
> `MessageChannelBase._default_width()` (`yuio/io.py:3097-3101`) returns `None` for a
> non-tty, which means a parse error echoes the whole offending input instead of a truncated
> window (`yuio/parse.py:6136-6197`, asserted by `test/test_parse.py:265-275`); the value
> originates on the invoking user's own command line and is written back to that user's own
> stderr, so no trust boundary is crossed and no new class of data is exposed.
>
> Non-security observation on unchanged code reached by this area: `yuio/term.py:890` writes
> `"\x1b[2h"` (SM, ANSI mode 2 = Keyboard Action Mode — keyboard lock) and
> `yuio/term.py:917` and `yuio/term.py:921` write `"\x1b[2i"` to release it. The RM reset
> for mode 2 is `ESC [ 2 l`; `ESC [ 2 i` is Media Copy and does not reset KAM. On a terminal
> that implements KAM the lock would not be released. `_query_term` is byte-for-byte
> unchanged by this branch, so the change neither introduces nor worsens it.
> *Unverified: could not inspect the behaviour of a KAM-implementing terminal emulator,
> because the task forbids running the suite and this environment has no interactive
> terminal to drive the query against.*

> **A06 — Vulnerable and Outdated Components:** No proven vulnerability found. Checked:
> `git diff main...HEAD -- pyproject.toml uv.lock` is empty — the branch adds, removes and
> upgrades no dependency. The single runtime dependency resolves to
> `typing-extensions 4.15.0` (`uv.lock:1737-1738`), declared as `typing-extensions>=4.13,<5`
> (`pyproject.toml:25`); no CVE or advisory applies to it. Every version below is read from
> `uv.lock`, not from the manifest range. Development-only pins checked against their known
> advisories and all found at or above the fixed version: `jinja2 3.1.6` (CVE-2025-27516
> fixed in 3.1.6), `requests 2.34.0` (CVE-2024-47081 fixed in 2.32.4), `urllib3 2.7.0`
> (CVE-2025-50181/CVE-2025-50182 fixed in 2.5.0), `setuptools 82.0.1` (CVE-2025-47273 fixed
> in 78.1.1), `starlette 1.3.1` (CVE-2024-47874 fixed in 0.40.0, CVE-2025-54121 fixed in
> 0.47.2), `h11 0.16.0` (CVE-2025-43859 fixed in 0.16.0), `pyjwt 2.13.0` (CVE-2024-53861
> fixed in 2.10.1), `idna 3.15` (CVE-2024-3651 fixed in 3.7), `pygments 2.20.0`
> (CVE-2022-40896 fixed in 2.15.0), `pyyaml 6.0.3`, `cryptography 48.0.1`, `pillow 12.2.0`,
> `certifi 2026.4.22`, `pynacl 1.6.2`, `defusedxml 0.7.1`, `sphinx 9.1.0`. No match.

> **A07 — Identification and Authentication Failures:** No proven vulnerability found.
> Checked: the branch adds no authentication, no session, no token and no credential
> comparison, so there is no security-sensitive equality to make constant-time. The only
> comparisons the change adds are `_same_setting` (`yuio/io.py:745-748`, comparing a colour
> enum against a bool) and the `_prescan` flag matching (`yuio/app.py:1592-1614`); neither
> guards a secret, so no timing side-channel exists to exploit. No hardcoded credential and
> no bypass mechanism appears in the diff.

> **A08 — Software and Data Integrity Failures:** No proven vulnerability found. Checked:
> the branch adds no deserializer and no webhook. The one deserialization path in the
> reviewed files, `ThemeData.load_from_json_file` in `yuio/theme.py:1871`, parses JSON
> through `yuio.config`/`yuio.parse` schema validation (typed fields with
> `ignore_unknown_fields=True`, `Ge(0)` bounds) rather than an object-constructing loader,
> and the diff changes only which fields the schema declares. The terminal's OSC reply —
> the one genuinely external byte stream the change re-plumbs — is validated by strict
> anchored regexes before use (`yuio/term.py:804-808`, `819-823`, `845-849`), and the
> result is checked for the full 0-7 colour set at `yuio/term.py:859-861` before a
> `TerminalPalette` is built; `int(v, 16) // 16 ** (len(v) - 2)` operates on 2-4 hex digits
> matched by the regex, so it cannot be driven out of range.

> **A09 — Security Logging and Monitoring Failures:** No proven vulnerability found.
> Checked: the rewritten `Handler.emit` (`yuio/io.py:4996-4999`) now routes records through
> `_stderr_channel()._print(...)` rather than the old output layer. It formats with the
> stderr channel's own `ReprContext`, so a record written to a non-colour destination is
> rendered with `ColorSupport.NONE`; the record text itself is unchanged in content relative
> to `main`, so no new data reaches the log. `_IoState._palette()` logs a failed palette
> query with `yuio._logger.warning("terminal palette query error", exc_info=error)`
> (`yuio/io.py:634-636`) — a fixed literal plus a `TimeoutError`/`OSError`, with no
> user data and no stream contents. `yuio/dbg.py:324-327` prints `repr(term.ostream)` and
> `repr(term.istream)`, which can include a redirected file path; this is byte-for-byte the
> same data the pre-change report printed, and the report is produced on demand by the user
> who runs the program.

> **A10 — Server-Side Request Forgery:** No proven vulnerability found. Checked: the branch
> makes no network request and constructs no URL. The only resource the change opens is the
> controlling terminal, via the unchanged `_find_tty` (`yuio/term.py:749-786`), which uses
> the fixed literal paths `/dev/tty` (POSIX, `os.open` with `O_RDWR | O_NOCTTY`) and
> `CONIN$`/`CONOUT$` (Windows). No user-supplied string reaches an open, a connect or a
> redirect.

### Attack-angle protocols

> **Protocol 1 — Input-to-sink tracing:** No proven vulnerability found. Traced every input
> source the change touches to its terminal sink.
> `sys.argv` → `App.run` (`yuio/app.py:1249-1250`) → `_prescan` (`yuio/app.py:1592-1614`),
> where every token is compared against four string literals or looked up in the closed
> `_COLOR_SETTINGS`/`_INTERACTIVE_SETTINGS` dicts; an unrecognised value yields `None` and
> is discarded, so the only reachable outputs are a `ColorSupport` member, a `bool`, or
> `None`. Those flow to `yuio.io.setup(color=..., interactive=...)` and end as an enum
> comparison — not a shell, a query or a path.
> Environment → `_resolve_term_support` (`yuio/term.py:665-696`), which only tests
> `NO_COLOR`/`FORCE_NO_COLOR`/`FORCE_COLOR`/`YUIO_FORCE_FULL_TERM_SUPPORT` for presence and
> passes `TERM`/`COLORTERM` to `_detect_color_support_from_env` (`yuio/term.py:925-943`),
> where they are only compared and substring-tested; no environment value is concatenated
> into a command, a path or an escape sequence.
> `YUIO_THEME_PATH` → `yuio/theme.py:1834-1880`, reaching `pathlib.Path` and a schema-checked
> JSON load; the variable is set by the process launcher, so it does not cross a boundary.
> Terminal reply bytes → `_query_standard_colors` (`yuio/term.py:789-884`), regex-validated
> as described under A08.
> Log record text → `Handler.emit` → `MessageChannel._print` → `stream.write`, unchanged in
> content by this branch.

> **Protocol 2 — Auth/authz decision audit:** No proven vulnerability found. The project has
> no authentication or authorization decision points. The nearest analogues are capability
> gates, and every one the change touches became *stricter*, not looser:
> `InteractiveTerm.is_tty` now requires `self.ostream_is_tty and self.istream_is_tty and
> self.is_same_device` (`yuio/term.py:395-400`) where `main` required only the two tty flags;
> `_IoState._palette()` (`yuio/io.py:617-624`) additionally requires
> `yuio.term._same_device(term.ostream, tty.ostream)` before any OSC query;
> `MessageChannelBase.__init__` (`yuio/io.py:2648-2652`) now raises `TypeError` on a
> non-`Term`, closing the old implicit stream→`Term` coercion. `main`'s implicit
> `ostream_is_tty and not in_ci` was replaced by explicit `not yuio.term.detect_ci()` guards
> at the two places that relied on it — `_make_channel` (`yuio/io.py:807-811`) and
> `_should_draw_interactive_tasks` (`yuio/io.py:5318-5322`) — and every remaining reader of
> `ostream_is_tty`/`istream_is_tty`/`is_tty`/`can_run_widgets` was enumerated and checked for
> that regression; none of them gates a security decision.

> **Protocol 3 — Secret and PII pattern search:** No proven vulnerability found. `grep -E`
> over every added (`^+`) line of the 9758-line diff for
> `password|passwd|secret|api[_-]?key|token|credential|private[_-]key|BEGIN RSA|Bearer |Authorization|ssn|credit[_-]card`
> produced five hits, all benign: three prose/comment lines, the pre-existing
> `"Warning: Password input may be echoed."` notice moved from `channel` to `io.channel`
> (`yuio/io.py:1985`, `yuio/io.py:2081`), and the literal `"secret payload"` in
> `test/test_io.py:8401`, which is a *regression guard* asserting that a channel over a
> custom sink writes only to that sink. No literal credential, key or token appears anywhere
> in the diff, and the branch introduces no PII field.

> **Protocol 4 — Dependency vulnerability check:** No proven vulnerability found. All
> manifests located (`pyproject.toml`, `uv.lock`, plus the two workspace members under
> `test/test_deps/`); every version taken from the lock file rather than the manifest range.
> The branch changes neither manifest. Full version-by-version result under A06.

## Security Improvement Summary

### What Was Found

No proven vulnerability was found in this branch, and no pinned dependency matches a known
CVE or advisory. Each OWASP category and each of the four attack-angle protocols above
records what was traced and why it came back clear; no item met the evidence standard of a
demonstrated exploit path, so no SEC-### finding is raised.

Two facts are worth carrying forward, both recorded above as explicitly non-security
observations rather than findings, because the change neither introduces nor worsens them:
the unpopulated `seen` set in `yuio/theme.py:1857-1880` (noted under A04) and the
`ESC [ 2 i` keyboard release in `yuio/term.py:917,921` (noted under A05, with its
verification limit stated on the observation itself).

The review also found several places where this change strengthens the code's posture, and
those are worth naming because they are the patterns to keep:

- `InteractiveTerm.is_tty` (`yuio/term.py:395-400`) now requires input and output to be the
  same device, so a prompt can no longer be shown on one terminal and read from another.
- `_IoState._palette()` (`yuio/io.py:609-640`) asks the terminal for its colours only when
  the error stream *is* that terminal, and caches the answer, narrowing when escape
  sequences are written to a shared device.
- `MessageChannelBase.__init__` (`yuio/io.py:2648-2652`) rejects a non-`Term`, replacing an
  implicit coercion with an explicit contract.
- `yuio/string.py:1985-1988` adds the `word` guard that keeps `_append_word_with_breaks`
  from appending lines until memory runs out.
- `test/test_io.py:8394-8404` pins the behaviour that a channel over a custom sink never
  falls back to the default stream.

### How to Improve

1. Populate the `seen` set in `yuio/theme.py:1857-1880` (add `seen.add(path)` after the
   membership test) so a self-including `YUIO_THEME_PATH` file terminates. Recorded as the
   non-security observation under A04; the beta marker on the feature means this is not
   urgent, only easy to lose track of.
2. Change the keyboard release in `yuio/term.py:917` and `yuio/term.py:921` from `"\x1b[2i"`
   to `"\x1b[2l"`, the RM reset that pairs with the `"\x1b[2h"` SM at `yuio/term.py:890`.
   Recorded as the non-security observation under A05; the verification limit stated there
   applies to this step too.
3. Keep the `MessageChannelBase._default_width()` contract (`yuio/io.py:3097-3101`) in mind
   for the parse-error renderer at `yuio/parse.py:6136`: with `width=None` the full offending
   value is now echoed. Noted under A05 as carrying no new exposure, since the value is the
   invoking user's own input going back to their own stream — but a bounded cap would keep a
   very large pasted value from filling a log.

### How to Prevent This Going Forward

1. Add a dependency-audit step to `poe ci` — `uv run pip-audit` or a scheduled `dependabot`
   / `uv lock --upgrade` check against the lock file — so the clean A06 result above is
   re-verified on every change rather than at review time. The lock file, not
   `pyproject.toml`, is the right input: the manifest ranges and the resolved pins differ.
2. Keep the "device facts versus process policy" split this branch established. Its value is
   visible in Protocol 2: because `Term` no longer carries policy, each capability gate had
   to be written out explicitly, which is what made the CI and same-device conditions
   auditable at all.
3. When a capability gate moves between modules, enumerate its readers the way this review
   did for `ostream_is_tty`. A one-line `grep` over the flag name across `yuio/` is enough to
   show that an implicit condition folded into a field has been re-established at every place
   that depended on it.
4. Keep writing regression tests shaped like `test/test_io.py:8394-8404` — a test that
   asserts data *did not* reach an unintended destination is the cheapest durable guard
   against an output-routing mistake.
5. Continue the practice, visible at `yuio/io.py:1798-1826` and `yuio/parse.py:3673-3691`, of
   making secret suppression a property of the parser rather than of each call site. It is
   what let the A02 sweep clear the whole prompt path by checking three functions instead of
   every caller.
