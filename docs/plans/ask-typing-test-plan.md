# Test plan: `yuio.io.ask` type-inference coverage

*This plan has two parts: a plain-language overview (Summary → What each test covers)
and a Technical reference with the per-test detail, exact snippets, and rationale.*

> **Implemented.** TP-001–TP-006 ship in `test/test_io.py` (class `TestAskTyping`) via the
> `assert_types` fixture (`test/conftest.py`), which runs pyright, ty, and pyrefly on
> each snippet as a subprocess and asserts the per-checker error matrix. This replaced
> the originally-planned "`assert_type` in a type-checked file + unnecessary-ignore
> config trick" mechanism — see [How the tests run](#how-the-tests-run).

## Summary

`yuio.io.ask` promises that when you write `ask[int](...)` you get back an `int`, when
you pass `parser=` you get that parser's type, and when you supply a `default` the
result grows to include the default's type too. That promise is enforced by a small set
of static type-checker assertions that run automatically on every CI build. The existing
ten assertions cover the stable "happy path" well, but the parts of the contract that
*changed in the recent rewrite* — and the one behaviour that was deliberately made to
stop type-checking — have no coverage at all. That is the gap: the suite currently
protects the old behaviour more than the new.

- **Scope:** the inferred return type a caller sees for `ask[...](...)` / `ask(...)`,
  verified by the project's three type checkers. No runtime behaviour, no internals.
- **Coverage health:** solid baseline; four contract areas unprotected, all confirmed
  by running the checkers against candidate assertions.
- **Biggest risk:** the documented breaking change (three `ask[...]` spellings no longer
  type-check) is completely unpinned — nothing would notice if a checker upgrade
  silently changed it.
- **Start here:** [TP-001](#tp-001-non-inferring-subscript-forms) (breaking change),
  [TP-002](#tp-002-parser-combined-with-a-subscript) (the rewritten parser+subscript
  path), [TP-003](#tp-003-default-widening-beyond-none) (`default` handling beyond
  `None`).

## What needs testing and why

**1. The one documented breaking change is unprotected.** The recent `ask` rewrite
deliberately made three subscript spellings stop type-checking: `Literal[...]` (a fixed
set of allowed values, e.g. `Literal["yes", "no"]`), `Annotated[...]` (a type plus extra
metadata, e.g. a type carrying a custom parser), and unions like `int | str`. They still
work at runtime; callers are told to use `parser=` or a `# type: ignore` instead. This is
the single behaviour the CHANGELOG and docstring call out as breaking, yet no test pins
it. If a future checker release starts accepting these forms, the docs would silently
become wrong. The subtlety worth capturing: the three checkers *don't* agree today — two
reject all three spellings, but the third only rejects `Annotated`. Covers
[TP-001](#tp-001-non-inferring-subscript-forms).

**2. The parser + subscript path is brand new and untested.** The rewrite replaced an
older implementation trick with a design that shares one placeholder for "the type you
asked for" between the subscript (`ask[int]`) and the `parser=` argument. That sharing is
exactly what a careless follow-up refactor could break — and there is no test that a
subscript and a `parser=` of the *same* type agree, that a *mismatched* `parser=` is
still rejected, or that inference works through a *container* parser (one producing, say,
`list[int]`) and not just a simple scalar one. Covers
[TP-002](#tp-002-parser-combined-with-a-subscript),
[TP-004](#tp-004-parser-inference-through-a-wrapped-parser).

**3. `default` handling is only tested with `None`.** The contract says any `default`
value grows the result type to "the type you asked for, plus the default's type" — e.g.
`ask[int](..., default=<some str>)` returns `int | str` — and that
`default_non_interactive` (a separate fallback used only when the program isn't attached
to a terminal) must never affect the result. Every existing test only exercises this with
`None`, so a refactor that special-cased `None` would pass CI while breaking every other
default. A related pattern — your own function that forwards a `default` straight into
`ask` — depends on the same fallback mechanism and is likewise untested. Covers
[TP-003](#tp-003-default-widening-beyond-none),
[TP-005](#tp-005-forwarding-wrapper-default-fallback).

**4. Collection defaults are a silent cross-checker trap.** Writing the natural
`ask[list[int]]("x", default=[])` infers a *different* result type on each checker (some
produce a slightly messier type than others). A test author copying that pattern would
get a test that's green on one checker and red on another and looks like a library bug.
The fix — annotate the default first — is worth pinning as the blessed pattern, and the
trap worth documenting so nobody re-discovers it the hard way. Covers
[TP-006](#tp-006-collection-subscript-with-an-empty-default).

## What each test covers

- **[TP-001](#tp-001-non-inferring-subscript-forms)** (High) — Pins that the three
  special subscript spellings (`Literal`, `Annotated`, union) stay type errors, so the
  documented breaking change can't silently un-break. Without it, a checker upgrade could
  make the docs lie.
- **[TP-002](#tp-002-parser-combined-with-a-subscript)** (High) — Pins that a subscript
  and a matching `parser=` agree (`ask[int](…, parser=<int parser>) → int`) and a
  mismatched one is rejected. Guards the exact code path the recent rewrite touched; a
  botched refactor would otherwise pass unnoticed.
- **[TP-003](#tp-003-default-widening-beyond-none)** (High) — Pins that a `default` of
  any concrete type (not just `None`) grows the result, and that
  `default_non_interactive` never leaks into it. Guards against a `None`-only
  special-case refactor.
- **[TP-004](#tp-004-parser-inference-through-a-wrapped-parser)** (Medium) — Pins that
  inference works through a container parser (`List(Int())` → `list[int]`), not just
  simple scalars. Without it, a refactor could quietly break inference for container
  parsers and nothing would catch it.
- **[TP-005](#tp-005-forwarding-wrapper-default-fallback)** (Medium) — Pins the pattern
  where your own function forwards a `default` straight into `ask`. If the default
  argument's fallback type were changed, those wrapper functions would silently start
  inferring the wrong return type.
- **[TP-006](#tp-006-collection-subscript-with-an-empty-default)** (Medium) — Pins that a
  collection subscript with an *explicitly annotated* empty default infers cleanly, and
  documents that the bare form (`default=[]`) must be avoided because it differs across
  checkers.

A short low-value tail (same-type numeric defaults, the two union spellings, `set[Enum]`,
optional-parser + `default=None`, enum wrong-type default) is intentionally deferred as
duplicate / language-guarantee cases — rationale and triggers in
[Deferred tests](#deferred-tests-yagni).

---

## Technical reference

`M`/`S` below are the type variables in `ask`'s signature (`yuio/io.py:540-542`): `S` =
the result type (from the subscript, `parser=`, or the `str` default); `M` = the
`default` value's type, defaulting to `Never` (a placeholder meaning "no value", so an
unfilled default adds nothing to the result). The result is `S | M`.

### How the tests run

The tests live in `test/test_io.py` (class `TestAskTyping`) and use the `assert_types` fixture
(`test/conftest.py`). The fixture is **parametrized over the three checkers**, so a test
that uses it runs once per checker (`…[ty]`, `…[pyrefly]`, `…[pyright]`); the gating marks
live on the fixture params, not the tests: ty and pyrefly are sub-second and run in the
quick `poe test`, while pyright (a node cold-start) carries `full` so it only runs in CI,
and all three are skipped off Python 3.14 (the snippets pin `--python-version 3.14`, so one
host run suffices). Each run writes the snippet to a temp dir, runs its checker as a
subprocess (resolving `yuio` from source via the checker's search-path option; pyright gets
a temp `pyrightconfig.json` and pyrefly a temp `pyrefly.toml` — the latter is required, or
pyrefly falls back to its lax `basic` preset and under-reports), then compares that
checker's exact set of `(line, rule-code)` diagnostics to the expectation:

- **Positive cases** put `assert_type(...)` calls in the snippet and call
  `assert_types(code)`; every checker must report zero diagnostics. This is bidirectional —
  a drifted inference makes the relevant checker emit `reportAssertTypeFailure` /
  `type-assertion-failure` / `assert-type`, which the fixture surfaces as an unexpected
  diagnostic.
- **Negative cases** pass `expect=` a mapping of checker → the exact `(line, code)` pairs
  it must produce; a checker omitted from the mapping must be clean. The match is exact on
  both line and code, so the test fails if the expected error moves, changes code,
  disappears, *or* is joined by an unrelated one — a looser "any error" check would let an
  unrelated error mask the disappearance of the real one (a false negative). This asserts
  the divergence matrix directly and needs no `# type: ignore`: e.g. `ask[Literal[...]]` →
  `{pyright: [(N, "reportArgumentType")], ty: [(N, "invalid-argument-type")]}` (pyrefly
  omitted — it accepts the form); the mismatched `parser=` call pins two pyright codes
  (`reportArgumentType` + `reportCallIssue`) plus ty/pyrefly `no-matching-overload`.

Both directions were verified by tampering (a wrong `assert_type`, a wrong pinned line, and
a negative claiming an error a checker doesn't raise) and confirming the fixture fails —
the exact-match caught a real case where pyright emits a second code the first draft
missed, and the pyrefly-preset detail caught a config-dependent false pass. Because the
fixture is the mechanism, `test/test_io.py` is **not** in the `type-*` env include
sets, and
no unnecessary-ignore config is needed.

### Test specifications

#### High priority

##### TP-001: Non-inferring subscript forms
*(from test-engineer T1, edge-case EC2)*
- **Level:** unit (static type-check). **Seam:** `_Ask.__getitem__` (`yuio/io.py:1480`).
- **Gap:** untested — the only documented breaking change has zero coverage.
- **Approach:** add three lines that must remain type errors:
  ```python
  yuio.io.ask[_t.Literal["coffee", "tea"]]("drink")  # type: ignore
  yuio.io.ask[_t.Annotated[_Beverage, "meta"]]("drink")  # type: ignore
  yuio.io.ask[int | str]("n")  # type: ignore
  ```
- **Per-checker reality (verified):** pyright (`reportArgumentType`) and ty
  (`invalid-argument-type`) reject all three; **pyrefly rejects only `Annotated`**
  (`bad-index`) and accepts `Literal`/union. A bare `# type: ignore` is the correct,
  uniform marker (not a checker-scoped one — ty ignores `# pyright: ignore`). Add a
  one-line comment noting pyrefly guards only the `Annotated` line, so nobody assumes all
  three are protected equally.
- **As implemented:** each form is a separate `assert_types(code, expect=...)` case (see
  [How the tests run](#how-the-tests-run)) pinning exact `(line, code)` per checker —
  `Literal` and union → pyright `reportArgumentType` + ty `invalid-argument-type` (pyrefly
  omitted/clean); `Annotated` → those two plus pyrefly `bad-index`. The exact match fails
  if a code moves, changes, disappears, or if pyrefly starts erroring on `Literal`/union.
- **Priority — HIGH:** pins the contract's only documented breaking change; a caller
  relying on the docs is directly affected if it regresses.

##### TP-002: Parser combined with a subscript
*(from test-engineer T3, edge-case EC3)*
- **Level:** unit (static). **Seam:** `_Ask.__getitem__` → `_Asker[S].__call__`'s
  `parser: Parser[S] | None` (`yuio/io.py:1374`).
- **Gap:** untested — the exact code path rewritten in the recent commit.
- **Approach:**
  ```python
  int_parser: yuio.parse.Parser[int] = yuio.parse.Int()
  _t.assert_type(yuio.io.ask[int]("n", parser=int_parser), int)   # matching → int
  yuio.io.ask[bool]("n", parser=int_parser)  # type: ignore        # mismatched → error
  ```
- **Per-checker reality (verified):** matching case passes on all three; the mismatched
  call errors under all three (pyright `reportArgumentType`/covariance, ty & pyrefly
  `no-matching-overload`). As implemented, the matching case is an `assert_type` in the
  positive snippet; the mismatched call is an `assert_types(code, expect=...)` case (see
  [How the tests run](#how-the-tests-run)) pinning pyright `reportArgumentType` +
  `reportCallIssue` and ty/pyrefly `no-matching-overload`. One finding, two angles (S must
  constrain `parser=`).
- **Priority — HIGH:** highest-recency, highest-risk surface; a refactor introducing a
  fresh type variable in `__call__` instead of reusing the class's `S` would break
  silently.

##### TP-003: Default widening beyond None
*(from test-engineer T2, edge-case EC4)*
- **Level:** unit (static). **Seam:** `_Asker.__call__` overloads (`yuio/io.py:1366-1389`).
- **Gap:** untested — widening only ever exercised with `None`.
- **Approach:**
  ```python
  skip = _t.cast(str, "none")
  _t.assert_type(yuio.io.ask[int]("n", default=skip), int | str)
  _t.assert_type(
      yuio.io.ask[int]("n", default=1, default_non_interactive="skip"), int
  )
  ```
- **Per-checker reality (verified):** the `cast(str, ...)` is load-bearing — a bare
  `default="none"` makes **ty** infer `M` as `Literal["none"]` (not `str`), diverging
  from pyright/pyrefly and failing the assertion only under ty. Related caller pitfall
  (EC4): a `default=` read from a *narrowed local* (`d: int | str = 1`) solves `M` to the
  narrowed type under pyright — use a `cast`/function-return for union-default tests,
  never a narrowed local.
- **Priority — HIGH:** guards the general widening mechanism and the `Any` typing of
  `default_non_interactive` against a `None`-special-casing refactor.

#### Medium priority

##### TP-004: Parser inference through a wrapped parser
*(from test-engineer T4)*
- **Level:** unit (static). **Seam:** `_Ask.__call__`'s `parser: Parser[S] | None`
  (`yuio/io.py:1491`).
- **Gap:** partially tested — the existing parser test uses only a scalar `Int()`.
- **Approach:**
  ```python
  list_int_parser = yuio.parse.List(yuio.parse.Int())
  _t.assert_type(yuio.io.ask("nums", parser=list_int_parser), list[int])
  ```
- **Per-checker reality (verified):** passes on all three.
- **Priority — MEDIUM:** extends an already-partly-tested mechanism to the container
  case; not tied to the recent rewrite.

##### TP-005: Forwarding-wrapper default fallback
*(from edge-case EC5)*
- **Level:** unit (static). **Seam:** `M = TypeVar("M", default=Never)` (`yuio/io.py:541`),
  `default: M | yuio.Missing` (`yuio/io.py:1372`).
- **Gap:** untested — a realistic pattern where a project wraps `ask` and forwards `default`.
- **Approach** (define at module level under `TYPE_CHECKING`, or as a nested def):
  ```python
  def _forward(msg: str, default: int | yuio.Missing = yuio.MISSING) -> int:
      return yuio.io.ask[int](msg, default=default)   # must type-check as int
  ```
  Optionally also `_t.assert_type(yuio.io.ask[int]("n", default=yuio.MISSING), int)`.
- **Per-checker reality (verified):** type-checks as `int` on all three; `M` correctly
  ignores the `Missing` (unfilled) arm and falls back to `Never`, so `S | M = int`.
- **Priority — MEDIUM:** pins a subtler default-fallback mechanism that regresses
  silently if `M`'s default is ever changed from `Never`.

##### TP-006: Collection subscript with an empty default
*(from edge-case EC1)*
- **Level:** unit (static). **Seam:** `_Asker.__call__` (`yuio/io.py:1366-1394`).
- **Gap:** untested — and the naive spelling is a cross-checker trap.
- **Approach:**
  ```python
  empty: list[int] = []
  _t.assert_type(yuio.io.ask[list[int]]("nums", default=empty), list[int])
  ```
- **Per-checker reality (verified):** the annotated-default form infers clean `list[int]`
  on all three. The **bare-literal forms diverge** and must be avoided in the suite:
  `default=[]` → pyright/ty clean but pyrefly adds `| list[Unknown]`; `default={}` →
  pyright clean but ty/pyrefly widen; `default=set()` → all three widen. Add a comment on
  the test recording this so the pattern isn't "fixed" back to the fragile form.
- **Priority — MEDIUM:** a realistic caller pattern plus a documented landmine; the value
  is as much the guard-rail comment as the assertion.

### Deferred tests (YAGNI)

- **EC6 — enum subscript with a wrong-type default widens (`_Beverage | str`).** Reason:
  YAGNI — symmetry with TP-003's widening mechanism (same free-`M` solve, no
  type-specific branch). Trigger: a checker-specific widening bug tied to a particular
  type.
- **EC7 — optional parser + `default=None` composes without duplicate `None`
  (`int | None`).** Reason: YAGNI — this is Python union-deduplication, a language
  guarantee, not `ask` behaviour. Trigger: a checker regresses union dedup for this call
  shape.
- **EC8 — `set[Enum]` subscript (no default).** Reason: YAGNI — symmetry with the
  already-tested `list[int]`/`dict[str,int]`; identical inference, no distinct mechanism.
  Trigger: a real caller/doc uses `ask[set[...]]` and it misbehaves.
- **S1 — `default` of the same non-`bool` type as the subscript.** Reason: YAGNI —
  already proven for `bool` (`ask[bool](…, default=True) → bool`); `M` has no per-type
  branch. Trigger: a numeric-literal-widening divergence surfaces (as the string one did
  in TP-003).
- **S2 — `parser=` and `default=` combined on a bare call.** Reason: YAGNI — `S` and `M`
  are independent variables, each already covered; combining tests no new interaction.
  Trigger: a report of `S` and `M` leaking into each other.
- **S3 — `typing.Union[X, Y]` spelling alongside `X | Y`.** Reason: YAGNI — both desugar
  to the same object and produced byte-identical diagnostics on all three checkers.
  Trigger: a supported checker/Python version treats the two spellings differently here.

### Dropped edge cases

Excluded by the edge-case analysis as having no realistic trigger in this codebase:
`Any`-typed `default` (generic-inference truism, no deliberate caller); string
forward-reference subscripts (`ask["Foo"]` — no caller, and a runtime concern, not
static); `ask[Never]`/`ask[NoReturn]` (no plausible intent); nested double-generics
(`ask[dict[str, list[int]]]` — symmetry with the flat collection cases); and
`default_non_interactive` influencing the return type (typed `Any` by contract — covered
as the negative half of TP-003, no divergence possible).

### Coverage summary

| Priority | Count | IDs |
|----------|-------|-----|
| Critical | 0     | — |
| High     | 3     | TP-001, TP-002, TP-003 |
| Medium   | 3     | TP-004, TP-005, TP-006 |
| Low      | 0     | — |
| Deferred | 6     | EC6, EC7, EC8, S1, S2, S3 |

After TP-001–TP-006, the caller-observable inference surface of `ask` is behaviorally
complete: subscript inference for plain/enum/collection types (existing), bare-call `str`
default (existing), `None` widening (existing), the documented non-inferring forms with
their per-checker nuances (TP-001), `parser=` with a subscript both matching and
mismatched (TP-002), general `default` widening and `default_non_interactive` isolation
(TP-003), container-parser inference (TP-004), the forwarding/`Never`-fallback pattern
(TP-005), and the collection-default trap with its blessed spelling (TP-006).

### Scope

- **Type:** description-driven ("improve coverage for ask typing — default values,
  inference from parser, etc.") + working-tree changes.
- **Files:** `yuio/io.py` (`_Ask`/`_Asker`/`_ask`, `yuio/io.py:1360-1517`; type variables
  `T`/`M`/`S` at `540-542`); `test/test_io.py` (class `TestAskTyping`).
- **Branch:** `main`. **Language:** Python ≥3.10 (checked at 3.14).
- **Test framework:** `typing_extensions.assert_type` under `TYPE_CHECKING`, verified by
  the `type-pyright` / `type-ty` / `type-pyrefly` tox envs; one runtime pytest test
  (`test_ask_subscript_repr`).
