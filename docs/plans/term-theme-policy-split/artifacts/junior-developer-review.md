# Junior-Developer Review: `feat/term-theme-policy-split`

## Scope

Branch `feat/term-theme-policy-split` in `/home/taminomara/p/yuio`, diffed against `main`
(`git diff main...HEAD`, 51 files, 9758 lines). Files on the review list:

- `.agents/skills/yuio/SKILL.md`, `.agents/skills/yuio/references/{app-cli,io-interaction,io-output,io-tasks,theming,widgets}.md`
- `CHANGELOG.md`, `conftest.py`
- `docs/source/by_example/{dbg,interactive_things,themes}.rst`, `docs/source/cookbook/print_to_file.rst`
- `examples/cookbook/{custom_task,print_to_file}.py`, `examples/docs/{io_suspend_complex,themes_accent_colors,themes_dynamic_colors,themes_message_decorations,themes_progress_bars,themes_tags}.py`, `examples/theme.py`, `examples/widgets/*.py`
- `test/conftest.py`, `test/test_{app,dbg,doc,exec,io,parse,string,term,theme}.py`
- `yuio/{app,cli,dbg,doc,io,parse,string,term,theme,widget}.py`, `yuio/ext/sphinx/autodoc.py`, `yuio/scripts/showkey.py`

Read for context only (not findings targets): `yuio/util.py`, `yuio/md.py`, `yuio/rst.py`,
`yuio/hl.py`, `yuio/color.py`, `CLAUDE.md`, `CONTRIBUTING.md`, and the branch's own planning
artifacts under `docs/plans/term-theme-policy-split/` (`execution-ledger.md`,
`review-findings.md`) — used to avoid re-raising items the team already adjudicated.

No tests were run, per instruction.

## Plain-Language Restatement

`yuio.term` used to be two things at once: a description of a terminal, and the process's
policy about colour and interactivity. This branch splits those apart. `Term` is now only
"an output stream and what it can do"; `InteractiveTerm` adds the input side and the
"both ends are the same device" fact. Everything that used to be a hidden process-wide
decision — is colour on, is the run interactive, what colours does the terminal report —
moves into one private object in `yuio.io` (`_IoState`), fed by flags that `yuio.app`
scans out of `argv` before parsing. A theme is now an instance you hand to `setup()`, and
Yuio asks it for a per-destination copy via `Theme.for_term(term, palette)` instead of
constructing it with a terminal. Finally, width is measured per destination, and "no
terminal" now means "don't wrap" instead of "wrap at 80".

The restatement was hard to write, and that is itself a signal: this is five separable
changes landing together. The branch's own ledger shows fifteen sequenced tasks, so the
team already knows this; I mention it only because a reader arriving at the merge commit
has no such map.

## Question Log

### Who and Why

- **Q1 [Answered]:** Who consumes `yuio.io.get_term()`, given it was deleted earlier in the
  same unreleased cycle and is now back? — `examples/widgets/*.py` (seven files),
  `yuio/scripts/showkey.py:33`, and `.agents/skills/yuio/references/widgets.md:47`. The
  CHANGELOG entry that removed it was itself removed in this diff, so the release notes are
  self-consistent.
- **Q2 [Answered]:** Why now, rather than after the 3.0 release? — `CHANGELOG.md` shows the
  whole `[Unreleased]` section is pre-3.0 breaking work; these are API breaks that have to
  land before the release, not after.
- **Q3 [Answered]:** What behaviour does the split replace? — `yuio/term.py` loses
  `_COLOR_POLICY_PERFORMED`, `_EXPLICIT_COLOR_SUPPORT`, `_COLOR_SUPPORT`,
  `_EXPLICIT_INTERACTIVE`, `_TERMINAL_THEME` and the `sys.argv` scan; `yuio/io.py:588-670`
  gains `_IoState`; `yuio/app.py:1585-1614` gains `_prescan`.

### What and Scope

- **Q4 [Answered]:** What is in scope? — `docs/plans/term-theme-policy-split/scope-boundary.md`
  and the branch context supplied with this review both pin it.
- **Q5 [Answered]:** What is the acceptance criterion? — `CONTRIBUTING.md:62-80` (`poe test`,
  `poe test-all`, `poe lint`, `tox -e type-pyright`) plus the per-task gates recorded in
  `docs/plans/term-theme-policy-split/artifacts/execution-ledger.md`.
- **Q6 [Open]:** Is the "width `None` means unlimited" flip meant to apply to a bare
  `yuio.string.ReprContext(term=…, theme=…)` constructed by a library user? See **JD-003**.

### Assumptions and Evidence

- **Q7 [Assumed]:** `sys.stdin` is always a real stream when `yuio.io` first builds its
  state. `yuio/io.py:685` reads it with no `None` check, and the closed-stream substitute
  the old code used was deleted. If the assumption is wrong,
  `InteractiveTerm.istream` holds `None` behind a `_t.TextIO` annotation. See **JD-001**.
- **Q8 [Assumed]:** A caller of the new public `yuio.term.query_terminal_palette` knows not
  to call it on a terminal with no ANSI support or inside CI. The two guards that used to
  enforce that moved into `yuio/io.py:617-620` and were not restated in the public
  function. See **JD-002**.
- **Q9 [Answered]:** Does anything still read `ctx.width` arithmetically without a `None`
  check? — Checked every `.width` reference in `yuio/*.py`: `yuio/doc.py:303,313,408` feed
  `ColorizedString.wrap`, which now accepts `None` (`yuio/string.py:1109,1174-1176`);
  `yuio/cli.py:3334,3762`, `yuio/io.py:4357`, `yuio/parse.py:6136` all guard. `yuio/md.py`,
  `yuio/rst.py` and `yuio/hl.py` never touch it. No unguarded site found.
- **Q10 [Answered]:** Does `Theme.copy()`'s shared colour cache let one copy corrupt
  another? — No. `_set_color_if_not_overridden` (`yuio/theme.py:1063`), `set_color`
  (`:1083`) and `check` (`:1258`) all *replace* the cache dict rather than clearing it, and
  `_ImmutableDict.copy` (`:618-623`) copies both data and sources, so the tables that
  produced the shared entries stay equal until one side mutates. The recursion-sentinel
  write at `:1164` is the known wart the ledger already deferred.
- **Q11 [Answered]:** Does the metaclass `for_term` wrapper record the right class for
  `_set_color_if_not_overridden`? — Yes; traced `MyTheme -> DefaultTheme -> Theme` and back.
  `test/test_theme.py:611-641` pins both directions.

### Prior Art, Specialist Domains, Done and Exit

- **Q12 [Answered]:** Does this conflict with `CLAUDE.md`'s comment etiquette? — Mostly no.
  I read every added comment line in the diff. They describe current state, carry no
  transient IDs, and no history. Two are borderline (see Protocol 4) and one is
  factually over-broad (**JD-004**).
- **Q13 [Answered]:** Are there ADRs to check? — `CLAUDE.md` says "ADRs: none tracked". The
  substitute prior art is `docs/plans/term-theme-policy-split/` and the in-repo precedents
  I cite per finding.
- **Q14 [Open]:** Is `--yuio-bug-report--` a supported entry point users can reach, or a
  harness-only token? Nothing in the repo documents it, and the answer decides **JD-006**'s
  severity.

## Assumptions

- The branch's `execution-ledger.md` "minor (deferred)" lines and `review-findings.md`
  resolutions represent decisions the team has already made; I do not re-raise them.
  Items I checked and deliberately dropped for this reason are listed in Protocol 8.
- `pyright --strict` types `sys.stdin` as `TextIO` (non-optional), so a type checker cannot
  catch **JD-001**. I did not run pyright.
- Tests were not executed, so every behavioural claim below is read off the source, not
  observed.

## Open Questions

**OQ1: Should a bare `yuio.string.ReprContext(term=…, theme=…)` wrap at 80 or not wrap at all?**

- **Why it matters:** `ReprContext` is public and documented; its no-`width` default flipped
  from 80 to unlimited, and the migration notes say the opposite about "leaving the argument
  out".
- **Findings affected:** JD-003
- **How to resolve:** Decide the intended default, then either add a migration row or change
  the default. The team's own ledger notes there is no test pinning it.

**OQ2: Is `--yuio-bug-report--` user-reachable?**

- **Why it matters:** It is the one path where `--color`/`--interactive` are not applied
  before output, and where the dump's new settings lines can only show defaults.
- **Findings affected:** JD-006
- **How to resolve:** Ask the author; grep shows `yuio/app.py:1263` is its only mention in
  the repo.

**OQ3: Is `sys.stdin is None` a configuration yuio intends to survive?**

- **Why it matters:** Decides whether **JD-001** is a bug or a documented non-goal.
- **How to resolve:** Author decision; the old code explicitly handled it, so the intent
  used to be "yes".

## Summary

Reviewed the 51-file `feat/term-theme-policy-split` branch: a `Term`/`InteractiveTerm`
split, colour/interactivity/theme policy moved into a private `yuio.io` state, per-destination
theme adaptation, and per-destination width. The change is coherent, unusually well
documented, and the team's own execution ledger already records most of the rough edges I
found. Three findings remain that the ledger does not cover — a dropped `None`-stdin guard,
a public palette query that lost two safety checks, and a public default-width flip the
migration notes contradict — plus three smaller documentation/ordering gaps.

| Severity          | Count |
|-------------------|-------|
| Blocks decision   | 0     |
| Muddies artifact  | 3     |
| Worth clarifying  | 3     |
| Polish            | 0     |

Open Questions: 3
Specialist handoffs: 2
YAGNI candidates (advisory): 2

Full review written to: /home/taminomara/p/yuio/docs/plans/term-theme-policy-split/artifacts/junior-developer-review.md

## Findings

### JD-001: The closed-stream substitute for a missing `sys.stdin` was removed, and nothing replaced it

- **Protocol:** Hidden-Assumption Audit
- **Location:** `yuio/io.py:680-697` (`_make_terms`), `yuio/term.py:631-658`
  (`get_interactive_term_from_streams`), `yuio/term.py:366-369` (`InteractiveTerm.istream`)
- **Evidence:** On `main`, `get_term_from_stream` ended with

  ```python
  if istream is None:
      istream = _ClosedIO()
  ```

  and its `istream` parameter was typed `_t.TextIO | None`. That branch is deleted in this
  diff, along with `from yuio.util import ClosedIO as _ClosedIO` at the top of `yuio/term.py`.
  The replacement is:

  ```python
  # yuio/io.py:685
  istream = sys.stdin
  ```

  fed into `get_interactive_term_from_streams(ostream, istream, …)`, whose parameter is
  `istream: _t.TextIO` (`yuio/term.py:633`) and which stores it on
  `InteractiveTerm.istream: _t.TextIO` documented as "Terminal's input stream."
- **What the artifact assumes / claims / leaves unclear:** The change assumes `sys.stdin` is
  never `None`. Under `pythonw.exe` and windowed frozen builds it is. `_istream_is_tty(None)`
  and `_same_device(x, None)` both swallow the failure and return `False`
  (`yuio/term.py:955-958`, `:967-985`), so construction succeeds silently and a `None` ends
  up stored behind a non-optional annotation.
- **Why this matters (in plain terms):** The type annotation says a caller can do
  `yuio.io.get_term().istream.readline()`, and `get_term()` is the newly-blessed way to get a
  terminal for a widget driver (`examples/widgets/*.py`, `widgets.md:47`). With `sys.stdin`
  missing, that is an `AttributeError` on `None` rather than the `ValueError`/`EOFError` the
  surrounding code is written to catch (`yuio/io.py:1947-1949` catches `EOFError`;
  `yuio/io.py:2466-2470` catches `AttributeError`/`OSError`/`ValueError`). `pyright` types
  `sys.stdin` as `TextIO`, so the strict type-check gate in `CONTRIBUTING.md:66` cannot catch
  this. The old code's explicit guard was the only thing holding the contract up, and it is
  gone with nothing in its place.
- **Related questions:** Q7 (assumed), OQ3 (open — if the team decides `sys.stdin is None` is
  out of support, this drops to a docstring fix on `InteractiveTerm.istream`).
- **Standard or precedent (if any):** Same-repo precedent: `yuio/util.py:458-466`
  (`ClosedIO`) still exists and is still used for exactly this purpose at
  `yuio/string.py:2328` (`ReprContext.make_dummy`).
- **Specialist to consult (if any):** N/A
- **Severity:** Muddies artifact
- **Suggested next step:** Either restore the substitution in `_make_terms`
  (`istream = sys.stdin if sys.stdin is not None else yuio.util.ClosedIO()`), or answer OQ3
  and widen `InteractiveTerm.istream` to `_t.TextIO | None` with a docstring note.

  *Unverified: could not inspect runtime behaviour under `pythonw.exe` or a frozen windowed
  build, because tests were not run and this is a Linux checkout.*

### JD-002: The new public `query_terminal_palette` dropped two guards its private predecessor had, and its docstring does not say so

- **Protocol:** Evidence-and-Reasoning Check
- **Location:** `yuio/term.py:721-746`
- **Evidence:** The private `_interrogate_terminal` this function replaces had six guards.
  Two of them are gone from the public function:

  ```python
  # removed in this diff
  if _COLOR_SUPPORT < ColorSupport.ANSI:
      return None
  if detect_ci():
      # We're in CI, we won't be able to fetch colors.
      return None
  ```

  They now live in `yuio/io.py:617-620`, on the io state's own caller:

  ```python
  if (
      term.color_support >= yuio.term.ColorSupport.ANSI
      and not yuio.term.detect_ci()
  ):
  ```

  The public docstring's list of `None` conditions (`yuio/term.py:724-728`) names five
  conditions and neither of these two.
- **What the artifact assumes / claims / leaves unclear:** The docstring reads as an
  exhaustive list ("Returns `None` when the device cannot answer: …"). It is not. A caller who
  follows it will call the function on a `TERM=dumb` terminal or inside a CI job that
  allocates a pty, and the function will write `\x1b]10;?\x1b\\…` plus sixteen more OSC
  queries to that terminal and block for the read timeout.
- **Why this matters (in plain terms):** This is a brand-new public API
  (`yuio/term.py:__all__`, `theming.md:186-196`, `CHANGELOG.md` migration table) whose whole
  job is "write escape codes and wait". The two checks that stop it from garbling a dumb
  terminal or hanging a CI log were moved out and not mentioned. A user reading the docstring
  has no way to know they need to re-implement them.
- **Related questions:** Q8 (assumed — if the team's answer is "the caller owns the policy",
  this becomes a docstring fix rather than a code fix).
- **Standard or precedent (if any):** Same-repo precedent for the guards:
  `yuio/io.py:615-620` states the rule in a comment ("nothing is asked in CI") for the
  internal caller.
- **Specialist to consult (if any):** N/A
- **Severity:** Muddies artifact
- **Suggested next step:** Add one sentence to `yuio/term.py:724-728` naming the two
  conditions the function does *not* check and pointing at `yuio.io`'s rule, or re-add the
  `color_support < ANSI` refusal to the function itself.

### JD-003: `ReprContext`'s no-`width` default flipped from 80 to unlimited, and the migration notes say it didn't

- **Protocol:** Plain-Language Reframing
- **Location:** `yuio/string.py:2299-2306`; `CHANGELOG.md:199-207`
- **Evidence:** Before:

  ```python
  self.width: int = max(width or theme.fallback_width, 1)   # 80 by default
  ```

  After (`yuio/string.py:2302`):

  ```python
  self.width: int | None = None if width is None else max(width, 1)
  ```

  with the parameter still defaulting to `None` (`:2251-2255`). The release note at
  `CHANGELOG.md:202-206` reads:

  > An explicit `width=None` on `MessageChannel`, `Wrap`, `Md`, `Rst`, `Hr`,
  > `ReprContext.with_settings`, `str`, `repr`, `convert` and
  > `RenderContext.make_repr_context` now means "no wrapping"; **leaving the
  > argument out inherits as before.**

  `ReprContext.__init__` is not in that list, and for it "leaving the argument out" does not
  inherit as before — it flips from 80 to unlimited.
- **What the artifact assumes / claims / leaves unclear:** The other ten entry points kept a
  `MISSING`/`None` distinction so that omitting the argument means "inherit". `ReprContext`'s
  own constructor did not get that treatment, so `None` is both "not given" and "unlimited".
  Nothing in the release notes, the migration table, or `strings.md` flags it.
- **Why this matters (in plain terms):** `yuio.string.ReprContext` is public and documented.
  Anyone who builds one by hand — the pattern `strings.md` recommends for an I/O-free model
  layer — silently stops wrapping. The repo's own tests wouldn't catch it either: the `ctx`
  fixture at `test/conftest.py:200-209` always passes `width=width`, and the new coverage at
  `test/test_string.py:6350-6352` (`test_a_bare_context_has_no_width`) passes `None`
  explicitly rather than omitting it.
- **Related questions:** Q6 (open), OQ1 (open — if the team intends the flip, this is a
  one-line CHANGELOG addition; if not, it is a `MISSING` sentinel on the constructor).
- **Standard or precedent (if any):** Same-diff precedent: every other width-taking surface
  in this change adopted `yuio.Missing` to keep "omitted" distinct from `None`
  (`yuio/string.py:2423,2465,2509,2720`, `yuio/io.py:3176`, `yuio/widget.py:1086`).
  `docs/plans/term-theme-policy-split/artifacts/execution-ledger.md:64` already notes there
  is no test pinning this default.
- **Specialist to consult (if any):** N/A
- **Severity:** Muddies artifact
- **Suggested next step:** Answer OQ1; if the flip is intended, add `ReprContext(...)` to the
  `CHANGELOG.md:199-207` entry and a migration-table row.

### JD-004: The root `conftest.py` comment claims environment independence the resolver doesn't give it

- **Protocol:** Evidence-and-Reasoning Check
- **Location:** `conftest.py:35-36`; `yuio/term.py:670-672`; `test/conftest.py:423-432`
- **Evidence:**

  ```python
  # conftest.py:35-36
  # Plain output whatever the developer's shell exports.
  color=False,
  ```

  `color=False` reaches `_resolve_term_support`, whose very first statement is:

  ```python
  # yuio/term.py:670-672
  if _env_flag_is_set("YUIO_FORCE_FULL_TERM_SUPPORT"):
      # Set when recording docs demos.
      return _TermSupport(ColorSupport.ANSI_TRUE, True)
  ```

  The check runs *before* `color_support` is consulted, so `color=False` does not win. The
  sibling fixture in the same change does the job properly:

  ```python
  # test/conftest.py:422-432
  # The developer's shell must not colour the redirected standard streams.
  for name in ("NO_COLOR", "FORCE_NO_COLOR", "FORCE_COLOR",
               "YUIO_FORCE_FULL_TERM_SUPPORT", "TERM", "COLORTERM"):
      mp.delenv(name, raising=False)
  ```
- **What the artifact assumes / claims / leaves unclear:** The comment asserts an absolute
  ("whatever the developer's shell exports") that the code does not deliver for one of the
  six variables — and it is the variable this project's own docs workflow sets
  (`yuio/term.py:671` says so, and `CONTRIBUTING.md:98-103` documents `poe doc`).
- **Why this matters (in plain terms):** A developer who has `YUIO_FORCE_FULL_TERM_SUPPORT`
  exported gets coloured output from the Sybil doc examples and a pile of confusing failures,
  while the comment tells them that can't happen. `CLAUDE.md` comment rule 3 says comments
  must describe the current state of code; this one describes a stronger state than exists.
- **Related questions:** Q12 (answered).
- **Standard or precedent (if any):** `CLAUDE.md` § "Comment etiquette", rule 3. In-repo
  precedent for the correct fix: `test/conftest.py:422-432`.
- **Specialist to consult (if any):** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** Either delete the six variables in the root `conftest.py::_setup`
  the way `test/conftest.py` does, or narrow the comment to name what `color=False` actually
  overrides.

### JD-005: The `MessageChannel` signature in the skill reference still shows the pre-change width default

- **Protocol:** Standards and Conventions Conflict Check
- **Location:** `.agents/skills/yuio/references/io-output.md:226-233`; contradicted by
  `io-output.md:352-357` and by `yuio/io.py:3176`
- **Evidence:** The reference block, which this diff edited, reads:

  ```python
  class MessageChannel(MessageChannelBase):
      def __init__(
          self, term: yuio.term.Term, *,
          theme: yuio.theme.Theme | None = None,
          multiline: bool | None = None, highlighted: bool | None = None,
          max_depth: int | None = None, width: int | None = None,   # <- io-output.md:232
      ): ...
  ```

  The actual signature is `width: int | None | yuio.Missing = yuio.MISSING`
  (`yuio/io.py:3176`). Six paragraphs further down, the *same file* says (`io-output.md:352-357`):

  > pass `width=` on the channel to pin one, `width=None` to disable wrapping.
- **What the artifact assumes / claims / leaves unclear:** The signature block implies `None`
  is the default and therefore harmless to pass explicitly; the prose says `None` means "no
  wrapping". Both cannot be right.
- **Why this matters (in plain terms):** This file exists to be read by agents that then
  write code. An agent that copies the signature will conclude `MessageChannel(term,
  width=None)` is a no-op and will silently turn wrapping off on a terminal channel. The
  `theme=`/`from_stream` parts of this same block were updated in this diff; the `width`
  parameter was missed.
- **Related questions:** Q12 (answered), OQ1 (open — the wording depends on how OQ1 resolves).
- **Standard or precedent (if any):** `SKILL.md:180-190` ("Import from the left column") sets
  the expectation that these reference blocks are exact. Sibling precedent inside the same
  diff: `io-output.md:237-241` was updated to the new `get_term_from_stream` signature.
- **Specialist to consult (if any):** `information-architect` — this is a
  findability/consistency question about a reference document, and whether the signature
  blocks should be generated rather than hand-maintained.
- **Severity:** Worth clarifying
- **Suggested next step:** Change `io-output.md:232` to
  `max_depth: int | None = None, width: int | None | yuio.Missing = yuio.MISSING,` and add
  one clause saying `MISSING` measures the destination.

### JD-006: `App.run` pre-scans the colour flags after the two early-exit paths, so the bug-report dump can only ever show defaults on one of them

- **Protocol:** Scope and Definition-of-Done Check
- **Location:** `yuio/app.py:1254-1272`; `yuio/dbg.py:311-321`;
  `docs/source/by_example/dbg.rst:56-63`
- **Evidence:**

  ```python
  # yuio/app.py:1254-1272
  if "--yuio-custom-completer--" in args:
      ...
      sys.exit(0)

  if "--yuio-bug-report--" in args:
      from yuio.dbg import print_report
      print_report(settings=self.bug_report, app=self)
      sys.exit(0)

  color, interactive = _prescan(args)          # <- only reached after both exits
  yuio.io.setup(theme=self.theme, color=color, interactive=interactive, wrap_stdio=True)
  ```

  `print_report` reaches `yuio/dbg.py:312` → `yuio.io._state()`, which builds the state with
  `color=None, interactive=None` (`yuio/io.py:739`). The report then prints
  `("color setting", repr(state.color))` and `("interactive", repr(state.interactive))` —
  both necessarily `None` on this path. The new documentation sample bakes that in
  (`docs/source/by_example/dbg.rst:58,61`: `color setting: None`, `interactive: None`).

  On `main`, `yuio.term._detect_explicit_color_settings()` scanned `sys.argv` itself, so
  `--no-color` applied on every path including this one.
- **What the artifact assumes / claims / leaves unclear:** The change's stated invariant is
  "`yuio.app` is the only argv reader". That is satisfied, but the *placement* of the reader
  means two entry points now run with no flag handling at all. The CHANGELOG entry that adds
  `color setting` and `interactive` to the dump (`CHANGELOG.md:266-271`) describes them as
  the program's settings without saying they read as defaults on the early-exit path.
- **Why this matters (in plain terms):** A bug-report dump is the one output whose job is to
  say what the program actually resolved. On this path it reports `None` regardless, and
  `--no-color` no longer strips the colour from a dump a user is about to paste into an
  issue. The regular `--bug-report` option is unaffected — it is a normal
  `yuio.cli.BugReportOption` (`yuio/cli.py:1975-2036`) processed during parsing, after
  `setup`.
- **Related questions:** Q14 (open), OQ2 (open — if `--yuio-bug-report--` is harness-only,
  this is a one-line comment; if users can reach it, move the `_prescan`/`setup` pair above
  both early exits).
- **Standard or precedent (if any):** Same-file precedent: the parser's own errors are
  printed after `setup`, and the `_prescan` comment at `yuio/app.py:1587-1588` states the
  goal — "these settings apply before arguments are parsed, so that the parser's own errors
  are already printed the right way". The two early exits print before that point.
- **Specialist to consult (if any):** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** Answer OQ2. If user-reachable, move `color, interactive =
  _prescan(args)` and the `yuio.io.setup(...)` call above the `--yuio-custom-completer--`
  block.

### Protocols with no proven issue

> **Protocol 1 — Clarifying-Question Sweep:** Executed; see the Question Log above. Fourteen
> questions raised, eleven answered from source or the branch's planning artifacts, two
> assumed, three escalated to Open Questions.

> **Protocol 5 — Specialist-Domain Boundary Check:** Two handoffs raised (see below). No
> further specialist-depth concern found. Checked: the concurrency shape of `_IO_LOCK` /
> `yuio.term._LOCK` (both `RLock`; the io lock is taken first at `yuio/io.py:610,643,759,794`
> and the term lock inside `get_tty`/`_enable_vt_processing` — the same ordering `main`
> already had via `_build_output` → `get_term_from_stream` → `_prepare_color_policy`, so no
> new inversion); the `setup` atomicity warning at `yuio/io.py:891-894`, which the change
> states explicitly rather than hiding; and the OSC query path, which the team's ledger
> already records as moving out from under `yuio.term._LOCK`.

> **Protocol 8 — Plain-Language Reframing:** See the restatement above. Three restatement
> gaps surfaced and became JD-003, JD-005 and JD-006. Deliberately *not* raised, because
> `docs/plans/term-theme-policy-split/artifacts/execution-ledger.md` records them as already
> adjudicated: `_DisplayChannel._print` reading `ctx.term` while `MessageChannel._print`
> reads `self.term` (ledger line 40); exit-time stream restoration now riding on the refresh
> thread's `atexit.register(self.stop)` rather than the removed
> `atexit.register(restore_streams)` (line 114); `Handler.emit` calling the protected
> `_print` and bypassing `enabled` (line 146); the shared colour cache's recursion sentinel
> (line 137); `Hr(width=0)` rendering empty (line 63); the forced-prompt channel reusing
> stderr's adapted theme under `prog 2>log --interactive` (line 133 and `review-findings.md`
> F10); `Theme.copy()` and `get_interactive_term_from_streams` having no in-tree caller
> (`review-findings.md` F23); `_make_terms` reading `sys.stdin` live (final-wave residual).

## Where a Specialist Should Take Over

| Specialist | Part of the artifact | Generalist observation |
|---|---|---|
| `information-architect` | `.agents/skills/yuio/references/io-output.md:226-233` and its sibling signature blocks | These reference files carry hand-maintained copies of five public signatures. One drifted in this very diff (**JD-005**) while its neighbours were updated. Whether signature blocks belong in a hand-written reference at all is an information-architecture call, not a code call. |
| `devops-engineer` | `yuio/term.py:721-746` (`query_terminal_palette`), `yuio/io.py:609-640` (`_IoState._palette`) | A public function that writes escape sequences and blocks on a read, whose CI refusal now lives in a different module (**JD-002**). Whether "don't query in CI" is a caller policy or a library policy, and what the read timeout should be in a hosted runner, is a production-readiness question I am not equipped to settle. |

## YAGNI Candidates (advisory — not corrected)

These are advisory at every change size and are listed separately from severity. Two items
that would otherwise appear here — public `Theme.copy()` and public
`get_interactive_term_from_streams` — are omitted because
`docs/plans/term-theme-policy-split/artifacts/review-findings.md` F23 records them as raised
and resolved with cited evidence.

### YG-001: `_TermSupport.is_unicode` threads a second return value that is non-`None` in exactly one branch

- **Location:** `yuio/term.py:660-662` (`_TermSupport`), `:670-672` and `:696` (the two
  returns), `:600` (`get_term_from_stream(is_unicode=…)`), and the three call sites
  `yuio/term.py:551-556`, `yuio/io.py:688-695`, `test/conftest.py:352-360`.
- **(a) Failing evidence type:** No user-described need, no named direct dependency, and no
  existing code path that breaks without the extra tuple field. The evidence that *does*
  exist backs the `YUIO_FORCE_FULL_TERM_SUPPORT` behaviour itself (`yuio/term.py:671`
  documents it as the docs-recording switch), not the two-field return that carries it.
- **(b) Matched anti-pattern:** symmetry/completeness — `_resolve_term_support` is named for
  colour resolution, and `is_unicode` rides along only so one env-var branch can reach
  `get_term_from_stream`. Every caller unpacks a field that is `None` in every other case.
- **(c) Simpler form considered:** have `get_term_from_stream` check
  `_env_flag_is_set("YUIO_FORCE_FULL_TERM_SUPPORT")` when it computes `is_unicode`
  (`yuio/term.py:625-628`), and let `_resolve_term_support` return a plain `ColorSupport`.
  That removes the `NamedTuple`, the `is_unicode=` parameter, and three unpack sites, with
  identical behaviour. Public `stream_is_unicode` stays untouched.

### YG-002: `_as_color_support`'s `TypeError` branch guards an argument the annotation already forbids

- **Location:** `yuio/term.py:698-705`
- **(a) Failing evidence type:** No documented incident, no measured metric, and no code path
  that breaks — `_as_color_support` has exactly one caller, `get_term_from_stream`
  (`yuio/term.py:626`), whose parameter is annotated `ColorSupport | bool`, and the repo is
  checked with `pyright --strict` per `CLAUDE.md`.
- **(b) Matched anti-pattern:** defensive guard at a boundary the type checker already owns.
  The bool special-cases above it are genuinely load-bearing (`ColorSupport` is an `IntEnum`,
  so `True == ColorSupport.ANSI`); the `isinstance` + raise is the speculative part.
- **(c) Simpler form considered:** keep the two bool branches and end with
  `return ColorSupport(color_support)`, which raises `ValueError` on junk without a
  hand-written message. The branch's own ledger notes the rejection path is tested only for
  `None` (`execution-ledger.md:99`), which is the one input the annotation also forbids — so
  the guard is currently earning its keep only against a case the simpler form covers too.

## Junior-Developer Review Summary

### What I Don't Understand Yet

1. **OQ1** — whether a bare `ReprContext(term=…, theme=…)` is meant to stop wrapping (JD-003).
   Verdict-changing: it decides whether this is a CHANGELOG line or a code change.
2. **OQ2** — whether `--yuio-bug-report--` is user-reachable (JD-006). Verdict-changing: it
   decides whether the flag-handling gap matters.
3. **OQ3** — whether `sys.stdin is None` is a supported configuration (JD-001).
   Verdict-changing: it decides between restoring a guard and widening an annotation.

### What the Artifact Seems to Assume

- **`sys.stdin` is never `None`** (`yuio/io.py:685`). If wrong: `InteractiveTerm.istream`
  holds `None` behind a `_t.TextIO` annotation that `pyright --strict` cannot catch, and the
  documented widget-driver idiom `yuio.io.get_term().istream` raises `AttributeError`.
- **A caller of `query_terminal_palette` already knows not to use it on a sub-ANSI terminal
  or in CI** (`yuio/term.py:721-746`). If wrong: OSC queries are written to a terminal that
  will print them as literal text, or to a CI log, and the call blocks for the read timeout.
- **"Leaving the width argument out inherits as before" holds everywhere**
  (`CHANGELOG.md:205`). It does not hold for `ReprContext.__init__`
  (`yuio/string.py:2302`), whose default flipped from 80 to unlimited.
- **`color=False` gives plain output regardless of the environment** (`conftest.py:35-36`).
  `YUIO_FORCE_FULL_TERM_SUPPORT` overrides it (`yuio/term.py:670-672`), and that is the
  variable this project's own docs workflow sets.

### Where the Artifact Conflicts with How We Already Work

- `CLAUDE.md` § "Comment etiquette" rule 3 (comments describe current state): `conftest.py:36`
  claims a stronger state than the code provides (**JD-004**). Everything else I checked is
  clean — I read every added comment in the diff; none carries history, a decision record, or
  a transient ID, and the two long ones (`yuio/string.py:1986-1988`,
  `yuio/theme.py:904-906`) are load-bearing termination/aliasing arguments that a reader
  genuinely cannot derive from the code.
- `.agents/skills/yuio/references/io-output.md:232` contradicts both `yuio/io.py:3176` and
  its own prose at `:356` (**JD-005**).
- No ADRs exist to conflict with (`CLAUDE.md`: "ADRs: none tracked"). The substitute prior
  art is `docs/plans/term-theme-policy-split/`, and this branch tracks it closely — the
  execution ledger anticipates most of what I looked for.

### Where a Specialist Should Take Over

See the handoff table above: `information-architect` for the hand-maintained signature blocks
in the skill references, `devops-engineer` for the CI/timeout policy around the now-public
terminal palette query.

### What "Done" Looks Like — and What It Doesn't

Done is clearly defined here, and unusually so: `CONTRIBUTING.md:62-80` names the gates
(`poe lint`, `poe test-all`, `tox -e type-pyright`), and
`docs/plans/term-theme-policy-split/artifacts/execution-ledger.md` records a green gate for
each of the fifteen tasks plus a clean final whole-branch review. The migration story for
users is `CHANGELOG.md`'s 💥 entries and the substitution table at `:463-510`, which is
thorough. What "done" does *not* currently cover: the `ReprContext` default-width flip has no
migration row (**JD-003**) and, per the team's own ledger, no test; and the `--yuio-bug-report--`
path has no test covering flag handling (**JD-006**). There is no rollback story for an API
break of this size beyond "don't release", which is the right answer pre-3.0.

### What the Artifact Includes That Has No Evidence of Being Needed

Two advisory YAGNI candidates, both small and both in `yuio/term.py`: the two-field
`_TermSupport` return (**YG-001**) and the `TypeError` branch in `_as_color_support`
(**YG-002**). Neither is a correctness problem; each has a strictly simpler form that
satisfies the same evidence. Everything else in the diff that I tested against the evidence
rule passed — including `SuspendOutput.stdout` and the `bypass_stdout` channel, which look
like symmetry but are backed by the documented `prog > /dev/tty` case
(`CHANGELOG.md:76-81`), and `MessageChannelBase.__init__`'s `TypeError` guard
(`yuio/io.py:2636-2641`), which converts an API break made in this same diff from a confusing
late `AttributeError` into an actionable message.

### The Artifact in Plain Terms

Terminals stop carrying policy and become plain facts about streams; the policy moves into
one place in `yuio.io` that `yuio.app` feeds from the command line; themes stop being built
from a terminal and start being copied per destination; and width stops having a global
fallback. Said out loud, the only part that jumps out as odd is the last clause — "no
terminal means don't wrap" is a bigger semantic change than "80 became configurable", and it
is the one place where the plain restatement and the release notes disagree (**JD-003**).
The restatement also quietly drops the fact that `--color` and `--interactive` are read in
two different modules than before, which is exactly where the one ordering gap lives
(**JD-006**).
