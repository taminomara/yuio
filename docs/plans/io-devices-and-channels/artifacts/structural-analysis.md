# Structural analysis — IO devices and channels (commit f183b9b)

Scope: `test/conftest.py`, `conftest.py`, `test/test_io.py`, `test/test_term.py`,
`test/test_string.py`, `test/test_app.py`, `test/test_conftest.py`, as changed by
commit `f183b9b` ("IO devices and channels"). Every finding below was checked
against `git show f183b9b^:<file>` to confirm the code is new or actively
reshaped by this commit, not pre-existing.

Git is available; `git show`/`git log` were used throughout instead of a
90-day churn scan, since the review is of one commit, not of long-run history.
See "Skipped dimensions" at the end.

---

**S1: The `setup_io_fresh` fixture body is copy-pasted verbatim across six new classes in `test_io.py`**

- **Dimension:** Duplication / Abstraction
- **Severity:** WARN
- **File(s):** `test/test_io.py:49` (`TestSetup`, pre-existing), `test/test_io.py:388` (`TestFirstTouch`, new), `test/test_io.py:839` (`TestStringConversion`, new), `test/test_io.py:888` (`TestConversionIsInvariant`, new), `test/test_io.py:2850` (`TestUnusualStandardStreams`, new), `test/test_io.py:2908` (`TestStreamsBoundAtSetup`, new)
- **Finding:** Before this commit, `test_io.py` had exactly one instance of this fixture (in `TestSetup`, confirmed via `git show f183b9b^:test/test_io.py`). This commit adds five more copies of the identical body instead of factoring it into a shared fixture (e.g. in `test/conftest.py`, which already hosts every other cross-cutting IO fixture). Four of the five duplicates are byte-identical:

  ```python
  @pytest.fixture(autouse=True)
  def setup_io_fresh(self, monkeypatch: pytest.MonkeyPatch):
      monkeypatch.setattr("yuio.io._OUTPUT", None)
      monkeypatch.setattr("yuio.io._STDERR_CHANNEL", None)
      monkeypatch.setattr("yuio.io._STDOUT_CHANNEL", None)

      yield

      yuio.io.restore_streams()
      if yuio.io._OUTPUT is not None:
          yuio.io._OUTPUT.stop()
  ```

  The sixth, in `TestStreamsBoundAtSetup` (`test/test_io.py:2908`), duplicates the same three `monkeypatch.setattr` calls but relies on a `restore_wrapped_streams` fixture for cleanup instead of the `yield`/teardown block:

  ```python
  @pytest.fixture(autouse=True)
  def setup_io_fresh(
      self, monkeypatch: pytest.MonkeyPatch, restore_wrapped_streams: None
  ):
      monkeypatch.setattr("yuio.io._OUTPUT", None)
      monkeypatch.setattr("yuio.io._STDERR_CHANNEL", None)
      monkeypatch.setattr("yuio.io._STDOUT_CHANNEL", None)
  ```
- **Impact:** Six independent copies of the "reset the output layer to an uninitialized state" recipe must be kept in sync by hand. `yuio.io._OUTPUT`/`_STDERR_CHANNEL`/`_STDOUT_CHANNEL` are exactly the three globals this same commit added assertions for in `test/conftest.py`'s `setup_io` (see S4/S7); a fourth global added to that trio in the future has to be found and patched in six places in `test_io.py` alone, plus `test/conftest.py`, plus the root `conftest.py`'s sybil teardown (S4). A single shared fixture would have made that a one-line change.

**S2: A purpose-built `make_destination` fixture sits unused next to the class that needed it, which hand-duplicates its logic five times instead**

- **Dimension:** Duplication / Abstraction
- **Severity:** WARN
- **File(s):** `test/test_io.py:2524-2562` (`MakeDestination`, `make_destination`), `test/test_io.py:2565-2705` (`TestWhichChannelsReachTheTaskTerminal`), later real use at `test/test_io.py:8659,8679,8693,8708,9164` (`TestSuspendOutput`, `TestProgressFollowsDefaultChannel`)
- **Finding:** `make_destination` is defined immediately above `TestWhichChannelsReachTheTaskTerminal` and wraps the exact recipe that class needs (`_install_io_state` plus monkeypatch-scoped cleanup):

  ```python
  @pytest.fixture
  def make_destination(
      theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
  ) -> _t.Iterator[MakeDestination]:
      built: list[yuio.io._Output] = []

      def make(...) -> yuio.io._Output:
          destination = _install_io_state(
              monkeypatch, term, theme, stdout=stdout, stderr=stderr,
              enable_bg_updates=enable_bg_updates,
          )
          built.append(destination)
          return destination

      yield make
      for destination in built:
          destination.stop()
  ```

  But every test method in `TestWhichChannelsReachTheTaskTerminal` (`test_the_default_channel_over_a_terminal_is_sequenced_against_the_tasks`, `test_the_default_channel_over_a_pipe_writes_directly`, `test_a_standard_output_stream_elsewhere_writes_directly`, `test_a_standard_output_stream_on_the_task_terminal_is_sequenced`, `test_output_held_by_a_suspension_replays_on_the_task_terminal`) calls `_install_io_state(monkeypatch, ...)` directly instead, e.g.:

  ```python
  def test_the_default_channel_over_a_terminal_is_sequenced_against_the_tasks(
      self, term, stdout, stderr, monkeypatch,
  ):
      _install_io_state(
          monkeypatch, term, None, stdout=stdout, stderr=stderr,
          enable_bg_updates=False,
      )
      assert isinstance(yuio.io.stderr, yuio.io._TtyChannel)
  ```

  `make_destination` is only consumed later, by `TestSuspendOutput` and `TestProgressFollowsDefaultChannel`, hundreds of lines away.
- **Impact:** The fixture and its first, most natural caller drifted apart within the same commit. Anyone reading `TestWhichChannelsReachTheTaskTerminal` has no signal that a fixture for exactly this purpose already exists one screen up; the duplication will keep growing as more tests are added to that class.

**S3: The same `term` fixture body (`color_support=NONE`, both sides forced to a tty) is re-declared in at least seven unrelated classes**

- **Dimension:** Duplication / Abstraction
- **Severity:** WARN
- **File(s):** `test/test_io.py:3849-3857` (`TestAskNoColor`), `4487-4496` (`TestPlainPromptChoices`), `4894-4903` (`TestAskWhereNobodyIsWatching`), `4934-4943` (`TestPlainPromptReads`), `5057-5065` (`_SecretPromptOnAPlainPrompt`), `5128-5137` (`TestAskWhenTheReadFails`) — all new to this commit
- **Finding:** All six declare, verbatim or near-verbatim:

  ```python
  @pytest.fixture
  def term(self, ostream: io.StringIO, ...) -> yuio.term.Term:
      return yuio.term.Term(
          ostream,
          <istream-or-answers>,
          color_support=yuio.term.ColorSupport.NONE,
          ostream_is_tty=True,
          istream_is_tty=True,
          is_unicode=True,
      )
  ```

  The same file already contains the cleaner alternative, in `TestPromptStyleLadder` (`test/test_io.py:4403-4418`), which parametrizes `color_support`/`ostream_is_tty` through `request.param` instead of overriding the whole fixture body per class:

  ```python
  @pytest.fixture
  def term(self, request, ostream, istream) -> yuio.term.Term:
      color_support, ostream_is_tty = getattr(
          request, "param", (yuio.term.ColorSupport.ANSI, True)
      )
      return yuio.term.Term(
          ostream, istream, color_support=color_support,
          ostream_is_tty=ostream_is_tty, istream_is_tty=True, is_unicode=True,
      )
  ```
- **Impact:** `yuio.term.Term`'s constructor is called with the same six-argument shape in seven independent places. Any future required argument, renamed keyword, or changed default (this commit already renamed two: `_input_is_tty`→`_istream_is_tty`, `_output_is_tty`→`_ostream_is_tty`, see `test/test_term.py` diff) has to be hunted down across all seven call sites instead of one shared `no_color_term`-style fixture.

**S4: The root `conftest.py`'s sybil `_teardown` hand-duplicates `_reset_terminal_resolution` instead of importing it, and now misses a global the new helper resets**

- **Dimension:** Duplication / Dependency Direction
- **Severity:** WARN
- **File(s):** `conftest.py:19-62`, `test/conftest.py:238-250` (`_reset_terminal_resolution`)
- **Finding:** This commit changed `_setup` in the root `conftest.py` to import and call the new `_install_io_state` helper from `test/conftest.py`:

  ```python
  def _setup(*_args, **_kwargs):
      from test.conftest import _install_io_state
      ...
      _install_io_state(_sybil_monkeypatch, None, None,
          stdout=io.StringIO(), stderr=io.StringIO(), enable_bg_updates=True)
  ```

  but `_teardown` in the same file was not given the matching treatment — it re-implements `_reset_terminal_resolution`'s body by hand instead of importing and calling it:

  ```python
  def _teardown(*_args, **_kwargs):
      yuio.io.restore_streams()
      yuio.io._output().stop()
      _sybil_monkeypatch.undo()
      yuio.term._TTY_SETUP_PERFORMED = False
      yuio.term._TTY_OSTREAM = None
      yuio.term._TTY_ISTREAM = None
      yuio.term._COLOR_POLICY_PERFORMED = False
      yuio.term._EXPLICIT_COLOR_SUPPORT = None
      yuio.term._COLOR_SUPPORT = yuio.term.ColorSupport.NONE
      yuio.term._INTERACTIVE_POLICY_PERFORMED = False
      yuio.term._EXPLICIT_INTERACTIVE = None
      yuio.term._TERMINAL_THEME_PERFORMED = False
      yuio.term._TERMINAL_THEME = None
      yuio.io._PROMPT_STATE = None
  ```

  versus `test/conftest.py`'s `_reset_terminal_resolution`:

  ```python
  def _reset_terminal_resolution():
      yuio.term._TTY_SETUP_PERFORMED = False
      yuio.term._TTY_OSTREAM = None
      yuio.term._TTY_ISTREAM = None
      yuio.term._COLOR_POLICY_PERFORMED = False
      yuio.term._EXPLICIT_COLOR_SUPPORT = None
      yuio.term._COLOR_SUPPORT = yuio.color.ColorSupport.NONE
      yuio.term._INTERACTIVE_POLICY_PERFORMED = False
      yuio.term._EXPLICIT_INTERACTIVE = None
      yuio.term._TERMINAL_THEME_PERFORMED = False
      yuio.term._TERMINAL_THEME = None
      yuio.term._VT_PROCESSING_PERFORMED = False
      yuio.term._VT_PROCESSING = False
  ```

  The two bodies are otherwise identical, which is itself evidence they're the same concept duplicated rather than two things that happen to look alike. The root `conftest.py`'s copy is missing the reset of `_VT_PROCESSING_PERFORMED`/`_VT_PROCESSING`, two module globals in `yuio/term.py` that this commit's sibling change (`test/conftest.py`'s `setup_io`) now asserts are `False` at the start of every test (`test/conftest.py:308`, `"previous test didn't clean up"`).
- **Impact:** The doctest/example-runner teardown path and the main test-suite teardown path for the same global state have diverged within this commit, one importing the shared helper and one not. `_enable_vt_processing()` (`yuio/term.py:1296-1312`) is memoized behind `_VT_PROCESSING_PERFORMED` and is only reached when `os.name == "nt"`; a doctest that runs through `get_term_from_stream` on Windows would leave `_VT_PROCESSING_PERFORMED` cached `True` after a sybil-run doctest, tripping the "previous test didn't clean up" assertion in `test/conftest.py:308` for the next real test in the same process. Pre-commit, this file had no shared helper to reuse at all (confirmed via `git show f183b9b^:conftest.py`), so the duplication itself isn't new, but the divergence from the now-available shared helper, and the coverage gap it created, is new to this commit.
  Unverified: could not inspect actual Windows CI behavior, because this environment is Linux and `_enable_vt_processing`'s Windows branch (`yuio/term.py:1296`) never executes here.

**S5: `_run_as_a_job`'s subprocess-environment sanitizing duplicates `run_isolated_snippet`'s, in a different file, instead of sharing one helper**

- **Dimension:** Duplication
- **Severity:** SUGG
- **File(s):** `test/conftest.py:382-411` (`run_isolated_snippet`), `test/test_io.py:5499-5542` (`_run_as_a_job`)
- **Finding:** `run_isolated_snippet` (pre-existing, in `test/conftest.py`) builds a clean subprocess environment as:

  ```python
  env = {**os.environ, "PYTHONPATH": str(_REPO_ROOT)}
  for name in ("FORCE_COLOR", "YUIO_FORCE_FULL_TERM_SUPPORT", "CI"):
      env.pop(name, None)
  for name in yuio.term._CI_ENV_VARS:
      env.pop(name, None)
  env.update(extra_env or {})
  ```

  The new `_run_as_a_job` (`test/test_io.py:5535-5542`, entirely new to this commit) does the same thing over again, inline:

  ```python
  env = {**os.environ, "PYTHONPATH": str(_REPO_ROOT), "NO_COLOR": "1"}
  for name in ("FORCE_COLOR", "YUIO_FORCE_FULL_TERM_SUPPORT", "CI"):
      env.pop(name, None)
  for name in yuio.term._CI_ENV_VARS:
      env.pop(name, None)
  if not osc_queries:
      env["YUIO_DISABLE_OSC_QUERIES"] = "1"
  env.update(env_extra or {})
  ```
- **Impact:** The two helpers already live in different files under the same test package and `test_io.py` already imports `run_isolated_snippet` from `conftest.py` for unrelated snippets in the same file, so the reuse path was available. If the set of environment variables that must be stripped for a "clean" yuio process changes (it already grew once, from three names to a `_CI_ENV_VARS` loop plus `NO_COLOR`/`YUIO_DISABLE_OSC_QUERIES`), it now has to change in two places to stay correct. This is a smaller duplication than S1-S3 since `_run_as_a_job` also carries unrelated pty/process-group logic that `run_isolated_snippet` doesn't need, so full unification isn't free, but the environment-sanitizing sub-block is a clean extraction candidate.

**S6: `TestColorFlag` and `TestInteractiveFlag` in test_app.py are the same six tests, twice**

- **Dimension:** Duplication
- **Severity:** SUGG
- **File(s):** `test/test_app.py:585-654` (both classes, entirely new)
- **Finding:** The two classes mirror each other method-for-method:

  | `TestColorFlag` | `TestInteractiveFlag` |
  |---|---|
  | `test_unrecognized_value_is_reported` | `test_unrecognized_value_is_reported` (parametrized over 2 values) |
  | `test_alternate_ansi_spelling_is_accepted` (parametrized) | `test_every_scanned_spelling_is_accepted` (parametrized) |
  | `test_recognized_flags_are_pinned` | `test_recognized_flags_are_pinned` |
  | `test_following_token_is_not_consumed_as_a_value` | `test_following_token_is_not_consumed_as_a_value` |
  | `test_no_color_with_a_value_is_reported` | `test_no_interactive_with_a_value_is_reported` |
  | `test_abbreviated_flag_is_reported` | `test_abbreviated_flag_is_reported` |

  E.g.:

  ```python
  def test_recognized_flags_are_pinned(self):
      assert yuio.app._ColorOption().flags == COLOR_FLAGS
  ```
  ```python
  def test_recognized_flags_are_pinned(self):
      assert yuio.app._InteractiveOption().flags == INTERACTIVE_FLAGS
  ```
- **Impact:** This reads as one behavioral contract ("a boolean-with-explicit-values CLI flag behaves like X") verified twice by hand rather than once via `pytest.mark.parametrize(("option_cls", "flags", ...), [...])` over the option class. Not costly today (each class is ~35 lines), but every future assertion about how these sys.argv-scanned flags behave will need to be added twice to stay symmetric, and the two classes can silently drift (e.g. `test_no_color_with_a_value_is_reported` has no `test_no_interactive_with_a_value_is_reported` counterpart test for the exact same value permutations tested on the color side).

**S7: The `setup_io` fixture's 20 "previous test didn't clean up" assertions track module-level global state split across three files that must stay in lockstep**

- **Dimension:** Coupling (implicit)
- **Severity:** SUGG
- **File(s):** `test/conftest.py:302-323` (`setup_io`), `test/conftest.py:238-250` (`_reset_terminal_resolution`), `conftest.py:19-62` (sybil `_setup`/`_teardown`)
- **Finding:** Pre-commit, `setup_io` asserted 6 globals were clean (`git show f183b9b^:test/conftest.py`); this commit grows that to 20 individual `assert ... is None/False, "previous test didn't clean up"` lines, e.g.:

  ```python
  assert yuio.term._TTY_SETUP_PERFORMED is False, "previous test didn't clean up"
  assert yuio.term._COLOR_POLICY_PERFORMED is False, "previous test didn't clean up"
  assert yuio.term._INTERACTIVE_POLICY_PERFORMED is False, ("previous test didn't clean up")
  assert yuio.term._TERMINAL_THEME_PERFORMED is False, "previous test didn't clean up"
  assert yuio.term._VT_PROCESSING_PERFORMED is False, "previous test didn't clean up"
  ...
  assert yuio.io._STDERR_CHANNEL is None, "previous test didn't clean up"
  assert yuio.io._STDOUT_CHANNEL is None, "previous test didn't clean up"
  ```

  None of these 20 globals are read through a single accessor the fixture could assert on generically; each is named individually, in `test/conftest.py`'s `setup_io` (asserts + re-init), in `_reset_terminal_resolution` (teardown reset), and separately, by hand, in the root `conftest.py`'s `_teardown` (S4).
- **Impact:** This is inherent to the module-global design of `yuio.term`/`yuio.io` (not something the tests could avoid while treating that design as given), and the growth is roughly proportional to the number of module globals the production change added. It's flagged here because it's the direct cause of S4's drift: three files now enumerate the same global list by hand, and adding one more global to `yuio.term`/`yuio.io` requires editing all three in sync with no test that would catch a missed spot other than a flaky-looking "previous test didn't clean up" failure surfacing in an unrelated, later test.

**S8: The `_SeparateDestinations` subclasses repeat the same four-stream "everything else stayed empty" assertion block rather than a shared helper**

- **Dimension:** Duplication
- **Severity:** SUGG
- **File(s):** `test/test_io.py:1722-1873` (`TestSeparateDestinations`, representative), pattern repeats through `TestForcedInteractiveDestination`, `TestAChannelWritesToItsOwnDestination`, `TestAskWithRedirectedDestination`, `TestForcedAskWithRedirectedDestination`, and others built on `_SeparateDestinations` — 78 occurrences of `getvalue() == ""` across the file
- **Finding:** Nearly every test built on `_SeparateDestinations` ends with a block like:

  ```python
  assert default_ostream.getvalue() == ""
  assert ostream.getvalue() == ""
  assert stdout.getvalue() == ""
  assert stderr.getvalue() == ""
  ```

  with exactly one of the four lines changed to check the stream that should have received output.
- **Impact:** Low on its own — explicit repeated assertions are arguably easier to read and debug than a helper that hides which stream is being checked, and the four-legged design itself (`default_ostream`/`ostream`/`stdout`/`stderr`) is a deliberate, already-decided part of the test strategy for this change, not a defect. Flagged as a minor parametrize/helper opportunity (e.g. `assert_only(default_ostream, expected, others=[ostream, stdout, stderr])`) rather than a real risk, since the four-line block is duplicated at this scale (78 lines) across the file.

---

### Structural Summary

- **Focus area analyzed:** The IO/term test fixture graph and its immediate producers/consumers — `test/conftest.py`'s `setup_io`/`_install_io_state`/`_reset_terminal_resolution`/stream fixtures/`IOMocker`, the root `conftest.py`'s sybil doctest setup that reaches into `test/conftest.py`, and the three biggest consumers of that graph (`test/test_io.py`, `test/test_term.py`, `test/test_app.py`), plus `test/test_string.py` and `test/test_conftest.py` as siblings sharing the same fixtures. One layer outward in each direction: what `test/conftest.py` imports from (`yuio.io`, `yuio.term`, `yuio.theme`, `yuio.widget`, `yuio.string`) and what imports its private helpers (`test_io.py`, `test_term.py`, `test_string.py`, the root `conftest.py`, `test_conftest.py`).
- **Key concerns:**
  1. This commit grew a single, isolated instance of a fixture/pattern into 5-7 hand-copied instances in three separate places (S1, S2, S3) instead of promoting it to a shared fixture — the file already demonstrates the better pattern in one place (`TestPromptStyleLadder`, S3) that wasn't reused.
  2. The commit refactored `test/conftest.py`'s teardown path to use a new shared helper (`_reset_terminal_resolution`) but left the structurally identical teardown in the root `conftest.py` hand-rolled and now out of sync with it, missing a reset the new helper added (S4), compounded by 20 individually-named global-state assertions that all three files must agree on (S7).
  3. Two near-identical test classes in `test_app.py` (S6) and a large family of identical closing assertions in `test_io.py` (S8) are parametrize/helper candidates that would meaningfully shrink the ~5,940 new lines in `test_io.py` without losing coverage.
- **Well-structured areas:**
  - `_SeparateDestinations` (`test/test_io.py:1657-1719`) itself is a good pattern: the four-leg stream wiring (`default_*`/`ostream`/`stdout`/`stderr`) is factored into one base-class fixture set and reused by inheritance across roughly a dozen subclasses (`TestSeparateDestinations`, `TestForcedInteractiveDestination`, `TestAChannelWritesToItsOwnDestination`, `_ADestinationThatCannotBeWritten` and its children, `TestAskWithRedirectedDestination`, `_BackgroundedPrompt` and its children, etc.), which is the same problem S2/S3 fail to solve for the plainer `term` fixture override.
  - `test/test_string.py`'s diff replaces assertions embedded inside larger multi-part tests (`assert str(r) == "".join(...)`) with dedicated, separately parametrized `test_*_str` methods (e.g. `TestFormat.test_format_str`, `TestJoinStr.test_join_str`, `test/test_string.py:4767-4783` and similar). This splits "does `ctx.str()` render right" from "does plain `str()` render right" into independently readable, independently parametrized tests rather than piggy-backing one assertion onto an unrelated one — a genuine improvement, not a duplication risk.
  - `test/test_term.py`'s diff removes a large (~500 line) block of commented-out, superseded `test_capabilities_estimation`/`test_capabilities_estimation_windows` parametrizations (`test/test_term.py`, old lines ~630-1130) rather than leaving dead code behind, and the new `_parse_color_setting`/`_parse_interactive_setting`/`_detect_explicit_interactive_setting` tests are cleanly parametrized from the start.
  - `test/test_io.py`'s job-control harness (`_run_as_a_job`, `_JOB_CONTROL_SHELL`, `test/test_io.py:5401-5634`) and the tests built on it are not duplicated boilerplate: each test constructs a distinct, purpose-specific subprocess snippet, and the harness's own complexity (pty pairs, process groups, drain threads) is inherent to what's being verified (real job-control semantics), not an over-abstraction.
- **Skipped dimensions:** None of the five dimensions were skipped. Git-based churn analysis (`git log --since="90 days ago" ...`) was not the primary tool, since the object under review is a single commit rather than a longer history; `git show f183b9b^:<file>` vs. the post-commit file was used throughout instead, to attribute each finding to code this commit actually added or reshaped rather than pre-existing structure.
