# Interactive run detection

Plan for replacing the per-call destination arguments on `yuio.io.ask` and
`yuio.io.wait_for_user` with one process-wide answer to a single question: **is
anyone there?**

Supersedes decisions `D9`, `D10`, `D11` and the targeting half of `D12` in
[io-devices-and-channels](io-devices-and-channels/artifacts/decision-log.md).
Both arguments it removes are unreleased — they were added on
`feat/io-devices-and-channels` and have never shipped — so nothing outside this
branch changes behaviour.

Line numbers are current against the working tree at the time of writing and
drift; re-verify before editing.

---

## The rule

A run is **attended** when all of these hold:

```
not yuio.term.detect_ci()
and a console is attached                  (Windows only)
and stdin  is a terminal
and stderr is a terminal
and stdin and stderr are the same device
```

Resolved once per process, not per call.

- **Attended** — questions are asked on the default channel's destination and
  read from its input stream. That destination *is* the terminal, by the rule
  above, so there is nothing to choose.
- **Not attended** — questions are not asked. `default` applies, or the call
  raises, and one line goes to the default channel's destination naming the
  value and the reason.
- **Overridden attended** (`--interactive`) — questions go to the terminal
  device from `yuio.term.get_tty`, falling back to the standard streams when
  there is no controlling terminal. Only the question moves: its prompt, its
  record, and its parse errors. Ordinary messages never move.

`stdout` is deliberately not tested. Yuio follows the Unix convention of data on
`stdout` and messages on `stderr`, so `prog > result.txt` is a supported
invocation that must keep prompting.

## Why this shape

The current design asks "where does this question go?" and answers it three
different ways — the default channel for ordinary questions, the terminal for
secret ones, the terminal unconditionally for `edit` and `shell` — with two
public arguments and a six-state machine arbitrating. The observation that
collapses it is that **there is only one place a human can be, and the streams
already say whether one is there.**

Once a run is attended only when `stdin` and `stderr` are terminals, the default
channel's destination is the terminal whenever a question is asked at all. `D9`
— prompts follow their channel — stops needing a justification and stops needing
an escape hatch. Its accepted consequence, a prompt written into a log file
while the program waits for an answer typed blind, becomes an unreachable
configuration rather than a documented hazard two reviewers objected to.

### Foreground is not part of the predicate

`_interrogate_terminal` (`yuio/term.py:717-738`) guards the terminal colour
query with a list that is nearly this one, plus `_is_foreground` on both sides
of the terminal. That extra check must **not** be lifted into this predicate.

A backgrounded run with both streams on the terminal is attended. It stops
itself, prints the line naming the `fg` that resumes it, and asks the question
when the user brings it forward — `_wait_for_foreground` (`yuio/io.py:1654`).
Folding foreground into detection would replace that with a silent default.

The colour query is right to skip instead, because there is no equivalent of
`fg` for a capability probe during startup. The two predicates share "not CI"
and "the streams are terminals" and diverge on foreground, correctly.

## The setting

Modelled on `--color`, which resolves before argument parsing because output can
happen before a parser exists.

| Source | Effect |
| --- | --- |
| absent | infer, by the rule above |
| `--interactive`, `--interactive=1\|y\|yes\|true` | attended; use the terminal device, else the standard streams |
| `--no-interactive`, `--interactive=0\|n\|no\|false` | never ask; every question takes its `default` or raises |

There is no `yuio.io.setup(interactive=)`. Colour has no `setup()` knob either —
it is configured by the flag and the environment alone — and adding one here
would make interactivity the more complicated of the two for no reason this
change needs. A programmatic override is a separate feature, if anything asks
for it.

A tri-state `true|false|force` was considered and dropped: under "the override
only overrides inference", `true` and `force` name the same behaviour. CI
detection and the stream tests *are* the inference, and `true` already lifts
both.

Two pieces of the colour machinery are reused rather than re-implemented:

- The pre-parse scan in `_detect_explicit_color_settings` (`yuio/term.py:941`) —
  same `--` boundary, same joined-value-only rule, same refusal to consume the
  following token.
- The one-table vocabulary of `_COLOR_SETTINGS` / `_parse_color_setting`
  (`yuio/term.py:918-938`), so the scan and the declared flag cannot drift on
  spellings. This is the shape `W-15` converged on after five rounds of tests
  that were trying to detect drift instead of making it unconstructible.

The declared flag follows `_ColorOption` (`yuio/app.py:1565-1676`): it validates,
supplies help and completions, and does not do the scanning.

## What this deletes

| Deleted | Where | Why it existed |
| --- | --- | --- |
| `term=` on `ask` and `wait_for_user` | `yuio/io.py:1408`, `1422`, `1619`, `1633`, `2177` | the visibility escape hatch `D9` needed |
| `allow_redirected_input=` on both | same sites, `yuio/io.py:1546-1576` doc | the opt-in for pipe-fed runs |
| the `term is None` skip path | `yuio/io.py:1856-1872` | absorbing `get_tty()`'s `None` |
| the secret targeting rule | `yuio/io.py:1829-1845` | `D12`'s visibility case |
| `_SOMEBODY_IS_AT_THE_KEYBOARD` | `yuio/io.py:1734` | vacuous once attended implies a keyboard |
| `_can_hand_term_to_child` | `yuio/io.py:2143-2146` | identical to `_can_query_user` |
| `_NOBODY_CAN_SEE_THE_PROMPT` and `show_question` | `yuio/io.py:1727`, `1764`, `1899` | withholding a skipped question's text; see W5 |
| `_discard_typed_ahead` | `yuio/io.py:1815` | draining a line typed at a prompt that never appeared |
| `D12`'s half-open amendment | decision log | unreachable; see below |

The half-open and split-device states are only reachable through a terminal the
caller built. `get_tty()` (`yuio/term.py:525`) is all-or-nothing: it returns
`None` when either side is missing and `None` when the two sides are different
devices, and `_find_tty` (`yuio/term.py:741`) gives one file object to both
directions on POSIX. Remove `term=` and no caller can produce such a terminal.

`_discard_typed_ahead` goes with the secret targeting rule that was its only
caller: once no question reads a stream it has not prompted on, there is no
blind-typed line to strip. Its two tests, `TestDiscardOnTheFailingPath` and
`TestTheDiscardIsLimitedToTheRefusal`, go with it.

`_PromptState` and `_skip_reason` (`yuio/io.py:1685-1723`) survive, but as
**reasons for the notice**, not as branches. One boolean decides; the state
names why.

## Work items

### W1 — The predicate

Add `yuio.io.interactive() -> bool`, resolved once and cached, implementing the
rule above. Today the equivalent expression is `_prompt_state(term) is
_PromptState.OK` against the default channel's term, recomputed per call
(`yuio/io.py:1694-1707`, `1879`), and there is no public way to ask.

Programs need this themselves — "if nobody is here, require the flag instead of
prompting" is the branch every wizard wants — and today it costs
`yuio.term.get_tty() is not None and not yuio.term.detect_ci()`, which is wrong
in three ways: it does not test the standard streams, it does not test whether
the terminal is this process's, and it treats a reachable controlling terminal
as evidence of a human.

**Tests.** Table-driven over the five conditions, each in isolation and in
combination; the cached value does not change mid-process.

### W2 — The flag

`--interactive` / `--no-interactive`, scanned in `yuio.term` beside the colour
scan and declared in `yuio.app` beside `_ColorOption`.

**Tests.** The scan stops at `--`; a joined value is recognised and a following
token is never consumed; an unrecognised value is treated as absent and reported
by the declared flag; the flag and the scan agree on vocabulary by construction,
because they read one table.

### W3 — `ask` and `wait_for_user` lose both arguments

Delete the parameters, the overloads that carry them, the `term is None` path,
and the secret targeting rule. Resolve the destination once: the default
channel's term when attended by inference, `get_tty()` or the standard streams
when attended by override.

`ask`'s docstring is currently 167 lines (`yuio/io.py:1437-1603`), of which the
two parameters account for 43. Most of the rest describes their interactions.

**Tests.** 43 references to `allow_redirected_input` and 26 to `term=` across
`test/test_io.py`, in eleven test classes including
`TestAskWithRedirectedInputAllowed` (`:4933`),
`TestSecretPromptWithRedirectedInputAllowed` (`:5192`), and
`TestSkippedQuestionReport` (`:2186`). Each needs to be re-expressed against the
process-wide setting or deleted with its capability. Do not port a test by
setting the new flag where the old test set the old argument — the old argument
lifted five conditions at once, so a mechanical port pins behaviour nobody
chose.

### W4 — One gate for the child processes

Collapse `_can_hand_term_to_child` into `_can_query_user` and point `edit`
(`yuio/io.py:2371`) and `shell` (`yuio/io.py:2519`) at the shared predicate.
Both already hardcode `get_tty()` and raise when it is unavailable; they become
the model the other two follow rather than the odd ones out.

**Accepted:** `edit` and `shell` gain no `interactive=` of their own. Handing a
child the terminal is not the same act as asking a question, and no caller has
asked to point an editor somewhere else.

### W5 — The skip notice always names the question

Delete `show_question` and `_NOBODY_CAN_SEE_THE_PROMPT` (`yuio/io.py:1727`,
`1764`, `1769-1783`, `1899`). Every skip notice names the question. The
suppression of a secret question's *value* stays exactly as it is.

**Why the current rule doesn't hold up.** It withholds the question's own text
for `HALF_OPEN` and `SPLIT_DEVICE`, on the reasoning that a prompt's text can
name an account or a host — `TestSkipReportContents` pins it with
`"Password for alice@prod-db"` (`test/test_io.py:5484-5496`). But the subset is
a proxy for "the notice is landing in a file rather than on a screen", and it
gets two of the five reasons wrong in opposite directions:

- `SPLIT_DEVICE` withholds the text although both sides are terminals, so the
  notice lands on a screen.
- `IN_CI` names it, although a detected continuous integration run is the case
  *most* likely to be capturing output into a log — which is the reasoning the
  sibling rule for secret values states in the changelog itself
  (`CHANGELOG.md:356-359`).

**Why the answer is to drop it rather than fix the subset.** The notice exists
for whoever reads the log: before it, "an unattended run applied `default` in
complete silence, and an operator reading the log had no way to tell a question
had been skipped". Withholding the question's text precisely when the notice
goes to a log leaves that reader with "a question could not be shown", which
does not tell them which one. The rule guts the feature in the case the feature
was built for.

The text is also the program's own, not the user's: a program that considers its
prompt wording sensitive can word it differently. A credential in a `default`
cannot be worded away, which is why that suppression stays.

**Tests.** `TestSkipReportContents` (`test/test_io.py:5463`) inverts. Its
`term=`-based setup goes with W3 regardless, so this is a rewrite, not a flag
flip.

### W6 — Documentation and changelog

- `docs/source/by_example/interactive_things.rst:260-354` — the note describing
  the current rule, including the `term=yuio.term.get_tty()` recipe.
- `CHANGELOG.md:145-165` and `:300-355`, plus the surface-change table rows that
  announce both arguments as additions (`:604-605`) and the three `changed` rows
  describing the destination rule (`:608-610`).
- `.agents/skills/yuio/references/io-interaction.md` still describes the
  released API — `default_non_interactive=`, and all four functions resolving
  their terminal through the TTY device. It is stale for the whole branch, not
  only for this change, so rewrite it against the final shape rather than
  patching it twice.

The changelog gets *shorter*: two additions and a behaviour change become one
behaviour change and one flag.

## Accepted consequences

**`prog > config.yaml` still prompts; `prog 2>log` does not.** A wizard that
writes its result to `stdout` keeps working. A run whose messages are captured
stops asking, and needs `--interactive`. That is the same trade `--color`
already makes for the same invocation — colours die under `prog 2>log` and
`--color` brings them back — so it is the consistent rule rather than a new
special case. It must be stated in the docs rather than discovered.

**`prog | less` is judged attended.** Both are in the foreground process group,
`stderr` is still the terminal, and the prompt lands on top of the pager. This
is not new: yuio's tasks and messages already draw there, as they do for every
program that logs to `stderr`. The prompt is worse in one respect — it reads the
keyboard as well as writing, so the two processes contend for keystrokes rather
than merely garbling the screen. Not worth a `stdout` test, which would cost
`prog > result.txt` without fixing the pre-existing half. `--no-interactive`
covers someone who really pipes an interactive program to a pager.

**Feeding answers from a pipe is no longer supported.** `prog < answers.txt` is
unattended by inference, which is the outcome `D10`'s argument was reached for
in the first place — the author's stated concern was that the pattern "breaks
way too often". A test harness sets `--no-interactive` and supplies `default`.

**A question can no longer be pointed at an arbitrary destination.** Nothing in
the docs or examples does this; only tests construct terminals to pass. The one
documented use, `term=yuio.term.get_tty()`, becomes the override.

## No environment variable

The flag is the only way to override inference. There is no `YUIO_INTERACTIVE`,
and one should not be added without something asking for it.

Yuio ships three public environment variables — `YUIO_DEBUG`, `YUIO_DEBUG_FILE`
(`docs/source/main_api/util.rst:77-84`) and `YUIO_THEME_PATH`
(`docs/source/by_example/themes.rst`) — plus undocumented internal ones:
`YUIO_DISABLE_OSC_QUERIES`, `YUIO_FORCE_FULL_TERM_SUPPORT`, and the completion
plumbing (`YUIO_COMPL_V`, `YUIO_COMPL_ERR_`, `YUIO_CURSOR`,
`YUIO_PROMPT_MARKER`). Everything else it reads is somebody else's convention:
`FORCE_COLOR`, `NO_COLOR`, `FORCE_NO_COLOR`, `TERM`, `COLORTERM`, `COLUMNS`,
`LINES`, `CI` and eight vendor markers, `EDITOR`, `VISUAL`, `SHELL`, the XDG
directories.

Colour needs its pair because `NO_COLOR` is a cross-tool convention yuio honours
rather than invents. Interactivity has no such convention, and `CI` already
carries the negative signal, so a fourth public variable would only duplicate a
flag — and then be kept forever.
