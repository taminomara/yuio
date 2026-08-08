# Gap Analysis Delta (Round 2): Human Sphinx docs vs. AI agent skill (`yuio`)

Bounded delta pass on top of `gap-analysis-source.md` (round 1, 27 gaps),
scoped to what a validator-augmenter swarm surfaced after reviewing that
report. This file does **not** re-run the full six-step protocol from
scratch and does **not** re-confirm the 24/27 gaps the swarm already
corroborated. It covers only: (a) a re-scan for additional instances of one
under-covered behavior class, (b) disposition of two swarm-contradicted
findings, (c) withdrawals.

## Comparison Direction

Unchanged from round 1: **current state** (checked for gaps) is the
human-facing Sphinx documentation at `/home/taminomara/p/yuio/docs/source`
(hand-written prose `.rst` files, plus the docstrings in
`/home/taminomara/p/yuio/yuio/*.py` that the `main_api/*.rst` /
`internals/*.rst` autodoc stubs render). **Desired state** (reference
standard) is the AI coding-agent skill at
`/home/taminomara/p/yuio/.agents/skills/yuio`. Comparison is unidirectional:
current (human docs) → desired (AI draft).

For part (a) specifically, every candidate finding was required to clear the
same evidence-pair bar as round 1: a citation from the current state
*and* a citation from the desired state establishing the fact the current
state allegedly primes wrong. Several strong candidates found during this
pass were excluded for failing that bar (see "Excluded candidate" below) —
this is noted explicitly because the taxonomy in use flags exactly this
failure mode ("Missing Evidence Pair") as an anti-pattern.

## Scope of this delta pass

Re-scanned, focused on the "prose actively primes a wrong model" behavior
class (teaching an analogy, idiom, or worked example that steers a
reader/agent toward code the library actually handles differently — worse
than silence):

- `docs/source/by_example/*.rst` — all six files (`parsers`, `cli`,
  `configs`, `themes`, `hello_world`, `interactive_things`, `dbg`), read in
  full.
- `docs/source/cookbook/*.rst` — all five files, read in full.
- `docs/source/installation.rst`.
- Module docstrings for `yuio/app.py`, `yuio/config.py`, `yuio/io.py`,
  `yuio/cli.py`, `yuio/exec.py`, `yuio/secret.py`, `yuio/widget.py`,
  `yuio/theme.py`, `yuio/color.py`, `yuio/util.py`, `yuio/parse.py`,
  `yuio/string.py`, `yuio/complete.py`, `yuio/git.py` — spot-checked against
  every corrective/"despite"/"unlike"/"similar to" claim in the AI draft's
  11 reference files plus `SKILL.md`'s 9 cross-cutting traps and its
  canonical-location-trap table, cross-referencing each against the matching
  human-docs location to check for either (1) an actively misleading analogy
  or (2) confirmation that the human docs already get it right.
- Every `examples/docs/*.py` file that is `.. literalinclude::`'d from an
  in-scope `.rst` file (these count as current-state prose; files under
  `examples/` that are **not** referenced from `docs/source` — e.g.
  `examples/theme.py` — were treated as out of scope, consistent with round
  1's defined corpus).

Excluded from this delta (unchanged from round 1's own exclusions, and not
re-opened here): full RST/Markdown/highlighting parser internals, the
complete Sphinx `cli` domain directive reference, `yuio.complete` completer
authoring beyond the built-ins, and `yuio.json_schema` type-zoo details.

## Summary

Re-scanned the human-facing Sphinx docs for additional instances of the
"prose primes a wrong model" behavior class the validator-augmenter swarm
identified (beyond its three known examples: `Config`/dataclasses,
`.wrapped()`, `YUIO_THEME_PATH` in vhs blocks), and evaluated the two
swarm-contradicted findings (GAP-002, GAP-018) for disposition. No
additional new gaps in this class survived the evidence-pair requirement.
GAP-002 is withdrawn (the fact it claims missing is established elsewhere in
the current state); GAP-018 is narrowed from three reserved keys to one.

| Category | Count | Description |
|----------|-------|-------------|
| Additional new gaps (part a) | 0 | No further instances of the "primes wrong model" class survived the evidence-pair requirement |
| Recategorized (part b) | 2 | GAP-002 (withdraw), GAP-018 (narrow: Partial → Missing, scope reduced to Ctrl+C only) |
| Withdrawn (part c) | 1 | GAP-002 (same item as above) |

Full analysis written to:
`/home/taminomara/p/yuio/docs/plans/yuio-skill-delivery/gap-analysis-round2-delta.md`

## (a) Additional new gaps

**None found.** After the scan described above, no additional instance of
the "prose actively primes wrong code" class met the evidence-pair
requirement (a citation from the AI draft establishing the specific fact the
human prose allegedly primes wrong, *and* a citation from the human docs
showing the misleading prose/analogy/example).

Notable candidates that were investigated and rejected, with reasons:

- **`option_ctor` "similar to `argparse`'s `action`"** (`yuio/config.py:890`
  region). Rejected: the same docstring paragraph immediately gives the
  correct contract ("should be a callable which takes a single positional
  argument of type `OptionSettings`, and returns an instance of
  `yuio.cli.Option`") — self-correcting in the same breath, not "worse than
  silence."
- **`yuio.io` "printf-style formatting, similar to `:mod:`logging``"**
  (`yuio/io.py:84`, `interactive_things.rst:10`). Rejected: the claim is
  narrowly about `%s`/`%r` format-string mechanics, which the human docs
  demonstrate accurately; it does not claim or imply logging's leveled/lazy
  evaluation semantics, so there is no load-bearing divergence to prime.
- **`Union`/mutex-group/`SuspendOutput` idioms** — all checked against their
  implementations (`_emit_lines`/`_suspend`/`_resume` in `yuio/io.py`,
  `MutuallyExclusiveGroup.required` in `yuio/cli.py`). All confirmed
  accurate; the human docs already carry the correct caveats (the `Union`
  arm-order warning in `parsers.rst` is in fact a good example of the docs
  doing this defensively-worded pattern correctly).
- **`examples/theme.py`'s dead `"msg/decoration:task"` key.** The AI draft
  (`themes-colors.md:106-107`) explicitly flags this exact key in this exact
  file as a trap ("Yuio's own `examples/theme.py` ships
  `"msg/decoration:task": "accent_color"` as a dead leftover key — don't
  copy it"). Verified the key is indeed present at `examples/theme.py:30`
  and is genuinely dead (color-path propagation resolves it under
  `msg/decoration`, not `task/...`). **Excluded** because `examples/theme.py`
  is not part of round 1's defined current-state corpus (`docs/source` prose
  + `yuio/*.py` docstrings) — it is not `.. literalinclude::`'d or linked
  from any in-scope `.rst` file or docstring, unlike `examples/app` (which
  *is* hyperlinked from `yuio/app.py`'s module docstring and so would be
  in-scope if it exhibited a similar issue). Flagged here for the record
  since the underlying fact is real and the AI draft already documents it
  correctly against the actual repo — just not against the defined
  "current state."

**Excluded candidate warranting a fuller note — `Config` has no `__eq__`
despite reading as dataclass-equivalent:**

`yuio.config.Config` is plain (no `@dataclass` decorator) and defines no
`__eq__`/`__hash__` (`yuio/config.py:1091-1261` — only `__repr__` is
overridden, at `config.py:1418`), so two `Config` instances with identical
field values compare unequal via `==` (verified:
`Cfg(a='hello', b=2) == Cfg(a='hello', b=2)` → `False`). This sits on the
exact same "just like dataclasses" analogy axis as the swarm's known example
#1 (`configs.rst:35`, `config.py:13`, `config.py:1105`) — dataclasses
auto-generate a field-based `__eq__`, and `Config`'s own `__repr__` output
(`Config(a='custom a 2', b='custom b')`, shown in `configs.rst:101-102`)
visually reinforces the dataclass illusion, making the missing `__eq__` a
plausible, testable, silently-wrong-code trap (e.g. `assert loaded_config ==
expected_config` in a test suite always fails, for reasons unrelated to
whatever it's actually testing).

This was **not** written up as a numbered gap because the required
evidence pair cannot be formed in the current→desired direction: grepped
all 11 reference files plus `SKILL.md` for "eq"/"equal"/"compare"/"identity"
and found no place where the AI draft establishes (or even mentions)
`Config`'s equality semantics. Per the evidence-rule and the "Missing
Evidence Pair" anti-pattern, a gap finding requires the desired state to
actually cover the fact the current state is charged with obscuring; here
both sides are silent, symmetrically, so there is nothing for the human
docs to be "worse than silent" about *relative to the AI draft*. Recorded
here only so the swarm/maintainers have it if `config.md` is later extended
to cover equality — at that point this would become a straightforward new
Divergent or Missing gap.

## (b) Recategorizations

**GAP-002 (`BoolOption` auto-hides the flag that restates the current
default) — recommend full withdrawal.**

Round 1's evidence checked `BoolOption`'s class docstring
(`yuio/cli.py:1258-1300`) and `BoolOption.primary_long_flags`
(`yuio/cli.py:1388-1401`, undocumented `@functools.cached_property`) and
found no mention of listing-visibility, concluding the fact was
undocumented. The swarm's contradiction is confirmed on inspection: the
`yuio.app` **module** docstring (which round 1's evidence trail did not
check for this specific fact) contains a worked example whose comments
state exactly this behavior, and — because the page is built via
`.. automodule:: yuio.app` with no member restriction
(`docs/source/main_api/app.rst:4`) — that code-block renders verbatim into
`main_api/app.rst`:

```
yuio/app.py:63-68
    @app
    def main(
        # Will create flags `--verbose` and `--no-verbose`.
        # Since default is `False`, `--no-verbose` will be hidden from help
        # to reduce clutter.
        verbose: bool = False,
        ...
```

This establishes both halves of the fact GAP-002 was about: that the hidden
flag still exists (`Will create flags --verbose and --no-verbose`) and that
it's specifically the one restating the current default that's hidden
("Since default is `False`, `--no-verbose` will be hidden from help"). It
doesn't spell out "still fully parseable" in those words, but that's a
direct, low-inference consequence of "will create flags ... and ..." read
together with "hidden from help" (hidden from *help*, not from parsing).
**Recommendation: withdraw GAP-002 entirely.** The underlying element (a
current-state citation establishing this fact) exists; round 1 simply
looked in the wrong docstring (the class/property level instead of the
module level).

**GAP-018 (`Widget.run()`'s un-overridable key interceptions are
undocumented) — recommend narrowing, not withdrawal.**

Round 1 bundled three keys (Ctrl+C, Ctrl+L, F1) as one Partial gap. Verified
directly: `bind()`'s docstring (`yuio/widget.py:2027-2029` in the current
file — a `.. note::` block reading "`Ctrl+L` and `F1` are always reserved by
the widget itself") does render into the docs (via `.. autofunction:: bind`
in the module docstring's "Widget basics" section) and does cover two of
the three keys. It does not use the words "cannot be overridden," but
"always reserved by the widget itself" conveys the same fact for a reader.
Grepped all of `yuio/widget.py` for "Ctrl+C"/"Ctrl-C"/"KeyboardInterrupt" —
the only hit is the `raise KeyboardInterrupt()` call site itself
(`yuio/widget.py:1543`); no docstring anywhere (not `bind()`'s note, not the
module docstring's "Widget help" section, not `Widget.run()`'s own
one-line docstring) mentions Ctrl+C at all.

**Recommendation: narrow GAP-018 to Ctrl+C only, and recategorize from
Partial to Missing.** With Ctrl+L and F1 confirmed covered, the remaining
scope (Ctrl+C's reserved, un-overridable status) has zero correspondence in
the current state rather than incomplete correspondence — which is the
definition of Missing, not Partial. Revised evidence:
- **Current State:** No docstring in `yuio/widget.py` mentions `Ctrl+C`
  (confirmed by grep); only the code raising `KeyboardInterrupt()` at
  `yuio/widget.py:1543` shows the behavior exists.
- **Desired State:** `widgets.md:36-38`: "`Ctrl+C` (raises
  `KeyboardInterrupt`), `Ctrl+L` (redraw), and `F1` (toggle help menu) are
  intercepted by `run()` before dispatch — they can't be overridden by a
  widget's own bindings."

## (c) Withdrawals

**GAP-002** — withdrawn, per (b) above (full withdrawal; the fact it
alleges is missing is in fact established in `yuio/app.py`'s module
docstring, which renders into `main_api/app.rst`).

No other first-pass gap is withdrawn. The swarm's other notes were
explicitly framed as precision corrections rather than withdrawals, and are
recorded here for completeness only (no action taken, per the swarm's own
framing):

- **GAP-003**: its `help` sub-claim is inaccurate — `help` is not accepted
  by `app()` at all (typed or otherwise); the finding's core claim (the
  five-setting typed-kwarg asymmetry across `app()`/`App()`/`subcommand()`)
  stands independent of that one sub-claim.
- **GAP-009**: `yuio.git.Repo`'s constructor does have a one-line `env=`
  docstring entry (contrary to round 1's "no docstring... at all" phrasing);
  it still lacks the replace-not-merge warning, so the core finding stands.
- **GAP-012**: the staged/unstaged inversion is 3-of-4 docstrings, not 4-of-4
  — `has_unstaged_changes()`'s docstring is correct; `has_staged_changes()`,
  `get_staged_changes()`, and `get_unstaged_changes()` remain inverted. The
  core finding (a verified documentation bug a reader could rely on and get
  the wrong change set) stands.

These three do not meet the bar for withdrawal (the swarm's own framing:
"facts, not withdrawals") and are not renumbered or otherwise modified here,
consistent with the instruction to leave part (a)'s numbering starting at
GAP-031 and not rewrite the original source file.

## Areas needing separate analysis (unchanged from round 1)

No new areas were opened by this delta pass. Round 1's four "Areas Needing
Separate Analysis" entries (full Sphinx `cli` domain reference, `yuio.md`/
`yuio.rst`/`yuio.doc` parser internals, `yuio.hl` custom-highlighter
authoring, `yuio.complete` custom `Completer` authoring, `yuio.json_schema`
type-zoo details) remain as stated there and were not re-opened by this
pass.
