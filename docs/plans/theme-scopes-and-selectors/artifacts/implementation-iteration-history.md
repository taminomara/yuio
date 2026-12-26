# Implementation Iteration History: Theme Scopes and Selectors

This file records how the implementation plan evolved across discussion rounds. Committed decisions live in
[implementation-decision-log.md](implementation-decision-log.md) and the primary plan lives in
[../feature-implementation-plan.md](../feature-implementation-plan.md).

Finding identifiers: `ARCH-` is the software architect, `CON-` the concurrency analyst, `JD-` the junior developer.
`M1` to `M5` are maintainer decisions made while round 1 was running; they are in the escalation register.

## R1: Parallel specialist review

- **Specialists engaged:** software-architect, concurrency-analyst, junior-developer.
- **New input provided:** The feature specification, its decision log (D1 to D35 at dispatch), `scope-model.md`, the
  inventory in `scope-audit/`, and `.discovery-notes.md`. Five maintainer decisions arrived during the round (M1 to M5)
  and were relayed to the architect before it reported.
- **Claim ledger:**

  | # | Claim | Raised by | State | Note |
  | --- | --- | --- | --- | --- |
  | 1 | The theme declares two class tables, parsed into one block per class when the class is created and compiled lazily; `ThemeError` is the error type; additions go to the running class's block or to an outside block | ARCH-A1, JD-009 | Evidenced | `yuio/theme.py:689-813`, `:932-950` |
  | 2 | One grammar for names (`[a-z][a-z0-9_-]*`) and a wider one for testable values (`[A-Za-z0-9_:-]+`) | ARCH-A1, JD-012 | Evidenced | `yuio/io.py:5098-5106`, `yuio/doc.py:1298-1320`. Corrected in aggregation: an attribute name is passed as a keyword argument, so it cannot hold `-` |
  | 3 | Slot hierarchy: `Slot[T]`, `StackingSlot`, `InheritingSlot`, opaque `SlotValue`, five kinds, `COLOR`; unset values per kind | ARCH-A2 | Evidenced | Corrected in aggregation: the frames kind reads as a sequence of strings, per the maintainer during the API revision: "spinner is actually `Sequence[str]`, multi-char spinners can work" |
  | 4 | Every built-in slot is defined in `yuio/theme.py`, because the default theme's rules reference them and `theme` cannot import a component | ARCH-A2, ARCH-A7, JD-002 | Evidenced | Import direction checked by both |
  | 5 | One context base carries the chain; `scope(name, /, **attrs)`, `scopes(spec)`, `get_color(spec)`, `get(slot)`; a `ReprContext` made by a `RenderContext` starts at its node | ARCH-A3, JD-006, JD-011, CON-C6 | Evidenced | `yuio/widget.py:1085-1125`, `yuio/string.py:2351-2375` |
  | 6 | What the drawing context's current colour is after a scope opens, and who opens `widget` | JD-007 | Anecdotal | ARCH-A3 and ARCH-A6 answer frames and `set_color`, not this. Becomes OQ-3 |
  | 7 | Placement rule: a rendered value is closed with the colour of the place; `colorize` becomes one pass; `default_color=`, `base_color=`, `color=` take names or a colour value | ARCH-A4, JD-010 | Evidenced | `yuio/string.py:1398-1420`, `:1773`; worked example in the report |
  | 8 | Highlighter: a template method opens `hl[syntax]`; a token is a leaf read of nested names; token names are checked when the highlighter is defined | ARCH-A5, JD-008, JD-005 | Evidenced | 7794 coloured runs in the 1900-line highlight, measured by the architect |
  | 9 | Generic widgets take `scope=`; every `*_decoration_path` parameter goes; the bar lerps over the part's colour | ARCH-A6 | Evidenced | `yuio/widget.py:1818-1821`, `:5007-5031` |
  | 10 | Resolver: a tree of seen chains per compiled theme, a rule index by last name, right-to-left matching, values cached on nodes, a fan-out cap of 256 | ARCH-B1, JD-004 | Evidenced | Prototype measurements: hit 75 ns, scope open and close 0.30 µs, miss 10.9 µs per node, parse 0.69 ms, compile 0.05 ms |
  | 11 | Workload totals under the new design | ARCH-B2 | Unverified | Derived from unit costs, not measured end to end. Disposition: verification not attempted; a benchmark unit would settle it |
  | 12 | The recursion sentinel in the shared colour cache causes false recursion warnings under threads; loop state belongs on the call stack | CON-C1, ARCH-B1 | Evidenced | Reproduced on a free-threaded 3.14 build: 7475 false warnings over 300 themes read by 8 threads. Not run on 3.15t. Disposition: verification not attempted |
  | 13 | Mutators can publish a stale tree or cache; fix by swapping an immutable snapshot | CON-C2, CON-Y2 | Evidenced, then superseded | M1: themes are not mutated after hand-over, so no snapshot or writer lock |
  | 14 | A theme and its copy must not share the compiled state or the warned flag | CON-C3, ARCH-A1 | Evidenced | `yuio/theme.py:942-950` |
  | 15 | Lazy compilation needs no lock; a doubled build gives equal results | CON-C5, CON-Y1, ARCH-B1 | Evidenced | The claim about `cached_property` locking on 3.10 and 3.11 is from memory. Disposition: verification not attempted; the recommendation does not depend on it |
  | 16 | A colour inside a loop can depend on which name is asked first | CON-C7 | Evidenced | Settled in aggregation, see OQ-4 |
  | 17 | Forbid `yield` inside `with ctx.scope(...)` | CON Q3 | Superseded | M5: dropped entirely. ARCH-A3's exit check and `prepare()` assertion are dropped with it |
  | 18 | "Efficient" has no pass criterion; no benchmark harness exists | JD-003 | Evidenced | Discovery notes, Gaps. Becomes OQ-1 |
  | 19 | Work units U0 to U9 keep the suite green through a transitional bridge that reads one colours table two ways; the record of today's output is captured before any rendering change | ARCH-C1, JD-001 | Evidenced | 1,050 recorded outputs draw with `test/conftest.py:41`. Staged or single-step becomes OQ-2 |
  | 20 | The record's layout: one JSON file with a chain, what is read, and a baseline per terminal kind | ARCH-C1, JD-017 | Evidenced | Pinned with an example |
  | 21 | Places that ignore their surroundings today will inherit under the new model, and a built-in scope named like a colour picks up that colour | ARCH (D19 risks), JD-013 | Evidenced | `yuio/theme.py:1344`, `:1702`; `scope-audit/cli-doc.md` §4.2. Goes to the record unit |
  | 22 | The promise that type checkers reject three mistakes has no test | JD-018 | Evidenced | No static-typing tests under `test/`. Becomes OQ-5 |
  | 23 | Deliverables the specification does not list: AI guidance, `themes.rst`, the path reference, examples, changelog, renamed colours in the documentation's theme files | JD-019 | Evidenced | Goes to the definition of done |
  | 24 | `log` meant two things in the scope model | JD-014 | Evidenced | Fixed during the round: the pane under a task is `pane` |
  | 25 | The table slot kind has no reader; rules in theme files have no user | JD-015, JD-016, ARCH (M2, M3) | Evidenced | M2 and M3; specification updated (D36, D37) |
  | 26 | Order-dependent rules in the default theme must be explained without citing plan identifiers | JD-020 | Evidenced | `AGENTS.md`, comment etiquette |
  | 27 | Deferred by the architect: a separate engine module, an escape-code cache, shared compiled state for copies, a selector automaton, a global node limit, a generic `SlotValue`, a public base context | ARCH (YAGNI list) | Evidenced | Each with a reopening trigger |

- **Open Questions raised:**
  - **OQ-1:** What must "efficient" pass, and is a benchmark kept in the repository? (JD-003)
  - **OQ-2:** Does the change land in stages behind a transitional bridge, or in one step? (ARCH-C1, JD-001)
  - **OQ-3:** On the drawing context, does opening a scope set the current colour, and which code opens `widget`?
    (JD-007)
  - **OQ-4:** Which word closes a loop reached from either side? (CON-C7)
  - **OQ-5:** How are the three type-checker rejections tested? (JD-018)
  - **OQ-6:** Names of the slot kind classes (OI-2 of the specification). (ARCH-A2)
- **Spec-maturity tags:** `plan-level`: every finding except two. `spec-level`: JD-007 (the specification is silent on
  the drawing colour under a scope) and the second half of CON "once per theme object" (silent on a loop created by a
  later change). Two findings from two specialists, so the gate did not trip. No technical-notes file exists, so no
  `T#` findings apply.
- **Contract pinning:** N. Unpinned after the round: the drawing context's colour under an open scope (OQ-3), the pass
  criteria for efficiency (OQ-1), and the worked example for a loop (OQ-4, pinned below).
- **Resolution source:**
  - OQ-4: evidence. A value computed while a loop was cut is not stored, except for the name the lookup started from.
    With `a = "b"` and `b = "a bold"`, asking for `a` gives bold and asking for `b` gives bold, in either order. This
    follows the specification's row "the word that closes the loop adds nothing, and the rest of each value applies".
  - OQ-1, OQ-2: user input, pending.
  - OQ-3, OQ-5, OQ-6: deferred to next round.
- **Decisions produced:** D-1, D-2, D-3, D-4, D-5, D-6, D-7, D-8, D-9, D-10, D-11, D-12, D-13, D-14, D-15, D-16, D-17,
  D-18, D-19, D-20, D-21, D-22
- **Changed in plan:** Constraints and Boundaries; Implementation Approach; Work Units and Sequencing; Definition of
  Done; Testing Strategy; Risks and Assumptions; Deferred (YAGNI); Open Items; Specialist Handoffs for Implementation
- **Next-step recommendation:** Continue iterating. Escalate OQ-1 and OQ-2 to the maintainer, then re-engage the
  architect with the answers, the two corrections in the ledger, and OQ-3, OQ-5 and OQ-6.

## R2: Resolution of the open questions

- **Specialists engaged:** None. Every open question was settled by evidence or by the maintainer.
- **New input provided:** The maintainer's answers E6 to E12 below, the existing typing-test fixture, and the
  class-naming precedents in the codebase.
- **Claim ledger:**

  | # | Claim | Raised by | State | Note |
  | --- | --- | --- | --- | --- |
  | 28 | A fixture already type-checks snippets with pyright, ty and pyrefly and can assert exact expected errors | maintainer, verified | Evidenced | `test/conftest.py:728`, used at `test/test_io.py:4268`. Refutes JD-018's "no static-typing tests" |
  | 29 | Class names are bare when the module makes the meaning obvious; `theme.Text` would not be | maintainer | Evidenced | 17 names repeat across modules; `yuio.parse` suffixes its abstract bases only; `yuio.cli` suffixes concrete classes |
  | 30 | A colour is set and then used at once: 45 of the 46 calls that set a colour in `yuio/widget.py` are followed directly by a write | aggregation | Evidenced | Counted with a script over `yuio/widget.py` |
  | 31 | Every coloured string that reaches a write is built by a context made from the drawing context, built by hand with explicit colours, or built earlier by a channel | `scope-audit/widget.md` §3 and §4 | Evidenced | |
  | 32 | Three components keep coloured text across draws, and one never refreshes it | `scope-audit/widget.md` §5.6 | Evidenced | `yuio/widget.py:4893-4900`, `:2648-2650`, `:2700` |

- **Open Questions raised:** None new.
- **Spec-maturity tags:** No new findings. The two `spec-level` findings of R1 are closed: the drawing colour under a
  scope by E8 and E9, and a loop created by a later change by E1 (a theme does not change after hand-over).
- **Contract pinning:** Y. The drawing context's write contract, the cache key, the pass criteria for efficiency and
  the loop example are pinned in this round's resolutions.
- **Resolution source:**
  - OQ-1: user input (E6).
  - OQ-2: user input (E12).
  - OQ-3: user input (E8, E9, E10, E11).
  - OQ-5: evidence, pointed to by the maintainer (claim 28).
  - OQ-6: user input (E7).
- **Decisions produced:** D-3, D-5, D-6, D-7, D-14, D-16, D-18
- **Changed in plan:** Outcome; Implementation Approach; Work Units and Sequencing; Definition of Done; Testing
  Strategy; Risks and Assumptions; Deferred (YAGNI)
- **Next-step recommendation:** Go to synthesis.

## Unaudited evidence classes

- The `assert_types` fixture and its use in `TestAskTyping` (`test/conftest.py:722-733`, `test/test_io.py:4271`),
  supporting D-18. No specialist received it, because the maintainer pointed to it after round one and round two engaged
  no specialist.
- The class-naming precedents across Yuio's modules (claim 29), supporting D-3. No specialist received them, for the
  same reason.
- The count of colour-setting calls in `yuio/widget.py` that are followed directly by a write (claim 30), supporting
  D-5. It was counted with a script during aggregation, and no specialist received it.

## Escalation register

### E1: May a theme be changed after it is handed to Yuio?

- **Round:** R1. Raised by the maintainer on reading the concurrency analyst's recommendation; not asked.
- **Answer:** "We can just declare that themes should not be mutated after they've been passed to yuio, and that
  mutation is not thread safe." (M1)
- **Landed in:**
  [D-11](implementation-decision-log.md#d-11-themes-are-read-without-locks-and-not-changed-after-hand-over), in the
  plan's Implementation Approach (What is safe across threads), and the deferral "An immutable snapshot swapped on
  change, and a writer lock" under Deferred (YAGNI).

### E2: Should component authors be told not to `yield` inside `with ctx.scope(...)`?

- **Round:** R1. The maintainer asked why the analyst wanted the rule, then answered.
- **Answer:** "drop it entirely" (M5)
- **Landed in:** [D-12](implementation-decision-log.md#d-12-a-scope-guard-restores-its-node-unconditionally), in the
  plan's Implementation Approach (Opening scopes and reading slots), and the deferral "Checks and guidance for code that
  suspends inside a scope" under Deferred (YAGNI).

### E3: Does this work build the slot kind for a table's parts?

- **Round:** R1.
- **Answer:** "defer the table slot kind" (M2)
- **Landed in:** specification decision D37, and the deferral "A slot kind for a table's parts" under the plan's
  Deferred (YAGNI).

### E4: May a theme file write rules, or colours only?

- **Round:** R1.
- **Answer:** "colours only in theme files" (M3)
- **Landed in:** specification decision D36; [D-19](implementation-decision-log.md#trivial-decisions), the loader
  setting colours only, in Work Units and Sequencing; and the deferral "Rules in theme files" under Deferred (YAGNI).

### E5: In what order does this work merge with the two unmerged branches?

- **Round:** R1.
- **Answer:** "branches will land after this change is fully implemented" (M4)
- **Landed in:** [D-17](implementation-decision-log.md#d-17-the-plan-targets-main-and-the-two-open-branches-land-after),
  in the plan's Constraints and Boundaries.

### E6: What must "efficient" pass?

- **Round:** R1 (OQ-1). Options offered: A, no slower than today, checked by a script kept in the repository; B, A plus
  a target for improvement; C, no script, measured once by hand.
- **Answer:** "Go with A."
- **Landed in:** [D-16](implementation-decision-log.md#d-16-efficient-means-no-workload-slower-than-main), in the plan's
  Implementation Approach (What "efficient" has to pass) and work unit 3; and the deferral "The benchmark in CI" under
  Deferred (YAGNI).

### E7: What are the slot kind classes called?

- **Round:** R1 (OQ-6). The maintainer asked for the codebase's precedents first.
- **Answer:** "Ah, I remember convention now: bare name if module makes it obvious: `widget.Text` is a widget for text.
  `theme.Text` is nonsense, so we need to add namespace or go with a suffix; I vote suffix, like in cli."
- **Landed in:** [D-3](implementation-decision-log.md#d-3-slot-kinds-carry-a-slot-suffix-and-fixed-read-types), in the
  plan's Implementation Approach (Slot kinds and what each reads as).

### E8: How does a widget say what colour it draws in?

- **Round:** R1 (OQ-3).
- **Answer:** "For drawing in rc, we need to think through this API separately. `rc.set_color` is usually pretty local:
  we call it, then write a few strings right away; we could remove `set_color` and instead accept additional colors in
  writing method." On the spelling of the argument: "Better `rc.write(marker, scope="marker")` (or `color=`?)".
  `color=` was recommended in reply and the maintainer raised no objection.
- **Landed in:** specification decision D38;
  [D-5](implementation-decision-log.md#d-5-a-write-names-its-colour-and-the-drawing-context-keeps-none), in the plan's
  Implementation Approach (How a widget names its colour when it draws).

### E9: Is a coloured string written inside a scope drawn as built, or laid over the colour of the place?

- **Round:** R1 (OQ-3).
- **Answer:** "ok. I was hoping to get rid of "base color" concept, but not today, it seems." (laid over the colour of
  the place)
- **Landed in:** specification decision D39;
  [D-6](implementation-decision-log.md#d-6-rendered-and-placed-text-is-laid-over-the-colour-of-its-place), in the plan's
  Implementation Approach (How text takes the colour of its place).

### E10: How does a component that keeps rendered text know when to rebuild it?

- **Round:** R1 (OQ-3).
- **Answer:** "maybe render context can carry some helper that produces cache key?"
- **Landed in:** specification decision D40;
  [D-7](implementation-decision-log.md#d-7-a-context-gives-a-cache-key-built-from-its-chain-node), in the plan's
  Implementation Approach (How kept text knows when to rebuild).

### E11: What does the cache key cover?

- **Round:** R2. A key of scope and width had been sketched.
- **Answer:** "mm, I was thinking cache key already includes scope, width and height. Repr context doesn't know about
  height because it assumes output to scrollable terminal; widgets, though, use height to cache grid layout."
- **Landed in:** specification decision D40;
  [D-7](implementation-decision-log.md#d-7-a-context-gives-a-cache-key-built-from-its-chain-node), which keys the
  drawing context on chain, width and height and the string context on chain and width.

### E12: Does the work land in stages, or in one step?

- **Round:** R1 (OQ-2). Options offered: A, ten units behind temporary code that reads old paths and new names side by
  side; B, one step with no temporary code.
- **Answer:** "Units are ok."
- **Landed in:**
  [D-14](implementation-decision-log.md#d-14-the-work-lands-in-eleven-units-behind-a-transitional-bridge), in the plan's
  Implementation Approach (Landing in units behind a transitional bridge) and Work Units and Sequencing.
