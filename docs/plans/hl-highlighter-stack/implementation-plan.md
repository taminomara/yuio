# Highlighter state stack: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a `ReSyntaxHighlighter` rule push another highlighter and pop back to the previous one, then use this to highlight nested YAML, Python f-strings, and Bash substitutions and heredocs correctly.

**Architecture:** `ReSyntaxHighlighter.highlight()` builds a private `_HighlightContext` and calls `_highlight(ctx, pos, endpos)`. That method searches the full input from a position, keeps a stack of highlighters in one loop, and appends to one shared output. A highlighter applied to a group becomes a bounded call on the full string. A new `Rule` dataclass adds `pop` and `push` to rules, and `push` may be a callable that receives the rule's capture groups.

**Tech Stack:** Python ≥3.10, stdlib `re`, pytest with `pytest-regressions` golden files.

**Spec:** [design.md](design.md), decisions D1–D9.

**Prerequisite:** the YAML and TOML highlighters on branch `yaml-toml-highlighters` are committed. Tasks 3 and 4 rewrite them.

## Global Constraints

- **Python ≥3.10.** No atomic groups `(?>…)` and no possessive quantifiers; both need 3.11.
- **No new runtime dependencies.**
- **Rules can't use named groups or numbered backreferences.** Rules are joined into one regex, so group names would collide and group numbers shift. The `ReSyntaxHighlighter` docstring must say this.
- **`pyright` (strict), `ty` and `pyrefly` must be clean.**
  - Inside a `.claude/worktrees/` checkout, `tox -e type-pyrefly` checks no files. Run `.tox/type-pyrefly/bin/pyrefly check --use-ignore-files=false --disable-project-excludes-heuristics --project-excludes '**/__pycache__' --project-excludes yuio/_dist --project-excludes yuio/ext/sphinx --project-excludes yuio/_version.py --project-excludes .venv --project-excludes .tox`.
  - Run `ty` with `--no-respect-ignore-files`.
- **`poe lint` must pass.** Ruff's ISC004 requires implicit string concatenation inside a collection to be parenthesized.
- **Golden file names must be unique across the module.** Golden files live in `test/regression_data/test_hl/` and are named `<test function>_<param id>_.txt` with no class name. Generate new ones with `--force-regen` and review every changed file by hand before committing.
- **Comments follow `AGENTS.md`:** current state only, short, no history, no review IDs.
- **Each task adds its own `CHANGELOG.md` entry** under `## [Unreleased]`: 💥 for breaking changes, ✨ for additions.

## Review Focus

1. **Constructs still open at the end of input:** an open f-string, `$(`, heredoc or flow collection. The output text must equal the input and nothing may raise. Tests: Task 2 `test_open_state_at_end_of_input`, Task 3 `flow_unterminated`, Task 5 `fstring_unterminated`, Task 6 `subst_unterminated` and `heredoc_unterminated`.
2. **Adversarial nesting:** 100 000 nested `(`, `[`, `$(` or `f"{`. Highlighting must finish in roughly linear time and keep the text. Tests: Task 2 `test_deep_input_keeps_text`; the probe steps in Tasks 3, 5 and 6.
3. **CRLF line endings:** a heredoc terminator and the end of a YAML block scalar must still be found on `\r\n` input. Tests: Task 4 `block_scalars[crlf]`, Task 6 `heredoc_crlf`.
4. **A caller's `default_color` inside pushed states:** traceback frame colors must still reach an f-string expression. Tests: Task 2 `test_default_color_applies_inside_pushed_state`, Task 5 `test_fstring_in_traceback_frame`.
5. **Third-party highlighters:** highlighters that use `(pattern, highlight)` tuples, or that apply a non-`Re` highlighter to a group, keep working. Tests: Task 1 `test_non_re_highlighter_on_group_gets_substring`, Task 2 `test_tuple_rules_still_work`.

## Test helper

Tasks 1 and 2 assert token boundaries exactly instead of using golden files. Add this helper to `test/test_hl.py` in Task 1:

```python
def labeled(
    result: yuio.string.ColorizedString, labels: dict[str, Color]
) -> list[tuple[str | None, str]]:
    """
    Text runs of `result` keyed by the label whose color they have; `None` for any
    other color. Adjacent runs with the same label are merged.

    """
```

Engine tests use `syntax="test"` and set `hl/<label>:test` to the color in `labels`.

---

### Task 1: Highlight through a context, with groups searched in the full input

**Files:**
- Modify: `yuio/hl.py`: `ReSyntaxHighlighter`, and the new `_HighlightContext`
- Modify: `CHANGELOG.md`
- Test: `test/test_hl.py`: new class `TestHighlightEngine`

**Interfaces:**
- Produces:
  - `_HighlightContext`, a dataclass in `yuio/hl.py` with these fields:
    - `code: str`
    - `theme: yuio.theme.Theme`
    - `syntax: str`
    - `root_color: yuio.color.Color`
    - `out: yuio.string.ColorizedString`
    - `depth: int = 0`

    It also has a private color cache.
  - `_HighlightContext.color(self, base: str | None, token: str | None) -> yuio.color.Color` returns `root_color`, then `hl/{base}:{syntax}`, then `hl/{token}:{syntax}`, combined with `|` and cached by `(base, token)`.
  - `ReSyntaxHighlighter._highlight(self, ctx: _HighlightContext, pos: int, endpos: int) -> None`
  - `ReSyntaxHighlighter.highlight()` keeps its signature and builds `_HighlightContext(code, theme, syntax, root_color=self._get_default_color(theme, default_color, syntax), out=ColorizedString())`.

- [ ] **Step 1: Record a performance baseline.** Run this before touching the code and note the time:
  `uv run python -c "import time,yuio.hl,yuio.theme;h,s=yuio.hl.get_highlighter('py');c=open('yuio/io.py').read();t=time.perf_counter();h.highlight(c,theme=yuio.theme.Theme(),syntax=s);print(time.perf_counter()-t)"`

- [ ] **Step 2: Write the failing tests** in `TestHighlightEngine`:

| Test | Highlighters | Input | Expected `labeled(...)` |
|---|---|---|---|
| `test_group_highlighter_sees_left_context` | inner `[(r"(?<=\[)x", "x")]`; outer `[(r"(\[)(.*?)(\])", (None, inner, None))]` | `"[x x]"` | `[(None, "["), ("x", "x"), (None, " x]")]` |
| `test_group_highlighter_does_not_inherit_base_color` | inner `[(r"x", "x")]`; outer `[(r"(\()(.*?)(\))", (None, inner, None))]` with `base_color="outer"` | `"a(x y)b"` | `[("outer", "a("), ("x", "x"), (None, " y"), ("outer", ")b")]` |
| `test_group_highlighter_caret_needs_line_start` | inner `[(r"^x", "x")]`; outer as above | `"a(x)"` | `[(None, "a(x)")]` |
| `test_non_re_highlighter_on_group_gets_substring` | a `SyntaxHighlighter` subclass that records the `code` it receives; outer `[(r"(\()(.*?)(\))", (None, rec, None))]` | `"a(xy)b"` | recorded code is `"xy"`; `str(result) == "a(xy)b"` |

  Labels: `x` → `Color.FORE_GREEN`, `outer` → `Color.FORE_RED`.

- [ ] **Step 3: Run the new tests to verify they fail.**
  Run: `uv run pytest test/test_hl.py::TestHighlightEngine -v`
  Expected: the first three FAIL. Today the group gets a substring, so the lookbehind sees nothing, `^` matches at the group start, and ` y` inherits `outer`. The fourth passes and pins existing behavior.

- [ ] **Step 4: Implement the context and `_highlight`.**
  - **Loop:** iterate `regex.search(ctx.code, pos, endpos)` instead of `finditer` over a slice. Unmatched text gets `ctx.color(self._base_color, None)`.
  - **Group handling:** keep `_process_groups`, including how it skips overlapping groups, but adapt it to the context:
    - a token is colored `ctx.color(self._base_color, token)`;
    - an `ReSyntaxHighlighter` applied to a group or to the whole match gets `h._highlight(ctx, start, end)`, with `ctx.depth` incremented around the call;
    - any other `SyntaxHighlighter` gets `h.highlight(ctx.code[start:end], theme=ctx.theme, syntax=ctx.syntax, default_color=ctx.root_color)`, appended to `ctx.out`.
  - **Docstring:** in `ReSyntaxHighlighter`, state that `base_color` applies only to the highlighter's own tokens and unmatched text. State that a highlighter applied to a group searches the whole input, so lookbehind sees earlier text and `^` matches only at line starts.

- [ ] **Step 5: Run the module's tests.**
  Run: `uv run pytest test/test_hl.py -q`
  Expected: all pass, and no golden file changes (`git status test/regression_data` is clean).

- [ ] **Step 6: Re-run the Step 1 command.** Expected: at most 1.5× the baseline.

- [ ] **Step 7: Add a 💥 changelog entry.** Say that a highlighter applied to a captured group now searches the whole code, so lookbehind sees text before the group and `^` matches only at line starts. Say that the outer highlighter's `base_color` no longer applies inside it.

- [ ] **Step 8: Commit.** Message: `Search group highlighters within the whole code`

---

### Task 2: `Rule` with `push` and `pop`

**Files:**
- Modify: `yuio/hl.py`: `Rule`, the `ReSyntaxHighlighter` loop, the module docstring, `__all__`
- Modify: `CHANGELOG.md`
- Test: `test/test_hl.py`: new class `TestHighlightStack`

**Interfaces:**
- Consumes: `_HighlightContext`, `ReSyntaxHighlighter._highlight` (Task 1).
- Produces:
  - `yuio.hl.Rule`, a dataclass declared `@dataclasses.dataclass(frozen=True, slots=True)`, with these fields:
    - `pattern: str`
    - `highlight: TokenHighlight = None`
    - then, keyword-only after `dataclasses.KW_ONLY`:
      - `pop: int = 0`
      - `push: ReSyntaxHighlighter | Callable[..., ReSyntaxHighlighter] | None = None`
  - `ReSyntaxHighlighter(patterns: list[Rule | TokenDescription], *, base_color: str | None = None)`. A tuple means `Rule(pattern, highlight)`.
  - `_MAX_DEPTH = 32` in `yuio/hl.py`.
  - `"Rule"` in `__all__`, documented with `.. autoclass:: Rule` under "Highlighter base class".

- [ ] **Step 1: Write the failing tests.** Define `inner = ReSyntaxHighlighter([Rule(r"\)", "close", pop=1), (r"x", "b")])` and `outer = ReSyntaxHighlighter([Rule(r"\(", "open", push=inner), (r"x", "a")])`. Labels:
  - `a` → `FORE_RED`
  - `b` → `FORE_GREEN`
  - `open` → `FORE_BLUE`
  - `close` → `FORE_MAGENTA`
  - `bold_b` → `FORE_GREEN | STYLE_BOLD`

| Test | Highlighter and input | Expected |
|---|---|---|
| `test_push_and_pop` | `outer`, `"x(x)x"` | `[("a","x"),("open","("),("b","x"),("close",")"),("a","x")]` |
| `test_push_callable_receives_groups` | `Rule(r"<(\w+)>", "open", push=closer)`, where `closer(name)` returns `ReSyntaxHighlighter([Rule(rf"</{name}>", "close", pop=1), (r"x", "b")])`; input `"<p>x</q>x</p>x"`, with `(r"x","a")` in outer | `[("open","<p>"),("b","x"),(None,"</q>"),("b","x"),("close","</p>"),("a","x")]` |
| `test_pop_then_push_in_one_rule` | `second = [Rule(r"\)", "close", pop=1), (r"x","b")]`; `first = [Rule(r";", "close", pop=1, push=second)]`; outer pushes `first` on `(`; input `"(x;x)x"` | `[("open","("),(None,"x"),("close",";"),("b","x"),("close",")"),("a","x")]` |
| `test_pop_count` | outer pushes `mid` on `(`; `mid = [Rule(r"\[", "open", push=top), (r"x","b")]`; `top = [Rule(r"\]", "close", pop=2)]`; input `"([x]x"` | `[("open","(["),(None,"x"),("close","]"),("a","x")]` |
| `test_pop_below_bottom_is_ignored` | `inner.highlight("x)x")` | `[("b","x"),("close",")"),("b","x")]` |
| `test_open_state_at_end_of_input` | `outer`, `"x(x"` | `[("a","x"),("open","("),("b","x")]` |
| `test_pushed_state_ends_at_group_end` | `grp = [Rule(r"\(", "open", push=inner)]`; outer `[(r"(\[)([^\]]*)(\])", ("a", grp, "a")), (r"x","a")]`; input `"[(x]x"` | `[("a","["),("open","("),("b","x"),("a","]x")]` |
| `test_zero_width_push_and_pop` | `zw = [Rule(r"(?=;)", pop=1), (r"x","b")]`; outer `[Rule(r"(?=x)", push=zw), (r"y","a")]`; input `"yx;y"` | `[("a","y"),("b","x"),(None,";"),("a","y")]` |
| `test_zero_width_without_transition_advances` | `[(r"(?=x)", "a"), (r"x", "b")]`, input `"xx"` | `[(None,"xx")]` |
| `test_zero_width_cycle_terminates` | `A = [Rule(r"(?=x)", push=lambda: B)]`, `B = [Rule(r"(?=x)", pop=1)]`, input `"xy"` | returns; `str(result) == "xy"` |
| `test_depth_limit` | `nest = [Rule(r"\(", "open", push=lambda: nest), Rule(r"\)", "close", pop=1), (r"x","a")]`, input `"("*40 + "x" + ")"*40` | `[("open","("*40),("a","x"),("close",")"*40)]` |
| `test_deep_input_keeps_text` | `nest`, input `"(" * 100_000` | returns; `str(result) == code` |
| `test_group_nesting_depth_limit` | 40 levels built in a loop, starting from `h = ReSyntaxHighlighter([(r"x", "a")])` and repeating `h = ReSyntaxHighlighter([(r"(\()(.*)(\))", (None, h, None))])`; input `"("*40 + "x" + ")"*40` | returns; `str(result) == code`; `x` has no `a` label because levels past 32 use the frame color |
| `test_default_color_applies_inside_pushed_state` | `outer.highlight("(x)", default_color=Color.STYLE_BOLD)` | `("bold_b", "x")` is in the result |
| `test_pushed_base_color_stays_in_its_highlighter` | `inner` given `base_color="b"`, input `"(y)y"` | `[("open","("),("b","y"),("close",")"),(None,"y")]` |
| `test_tuple_rules_still_work` | `ReSyntaxHighlighter([(r"x","a")])` and `ReSyntaxHighlighter([Rule(r"x","a")])`, input `"xyx"` | identical results |

- [ ] **Step 2: Run the new tests to verify they fail.**
  Run: `uv run pytest test/test_hl.py::TestHighlightStack -v`
  Expected: FAIL with `ImportError`/`AttributeError` on `yuio.hl.Rule`.

- [ ] **Step 3: Implement `Rule` and the stack.** The signatures and tests don't fully determine the loop in `_highlight`, so here it is:

```text
stack = [self]; zero_width_steps = 0
while pos < endpos:
    top = stack[-1]
    m = top.regex.search(code, pos, endpos)
    if not m: emit code[pos:endpos] with top's unmatched color; break
    emit code[pos:m.start()] with top's unmatched color
    emit the match through top's rule highlight (Task 1 group handling)
    changed = pop min(rule.pop, len(stack) - 1) frames
    if rule.push and ctx.depth + len(stack) < _MAX_DEPTH:
        target = rule.push if isinstance(rule.push, ReSyntaxHighlighter) else rule.push(*rule_groups)
        stack.append(target); changed = True
    if m.start() == m.end():
        if not changed or zero_width_steps >= _MAX_DEPTH:
            emit code[pos] with the current top's unmatched color; pos += 1; zero_width_steps = 0
        else:
            zero_width_steps += 1
        continue
    zero_width_steps = 0; pos = m.end()
```

  `rule_groups` is the rule's own slice of `m.groups()`, located by the first-group index already computed in `_tokenizer_data`.

- [ ] **Step 4: Document it.** In the `ReSyntaxHighlighter` docstring, cover:
  - `Rule`, `push` (a highlighter, or a callable that receives the rule's groups), and `pop`, applied before `push`;
  - zero-width rules;
  - `_MAX_DEPTH`, without naming the constant: "nesting deeper than 32 levels is highlighted without the deeper states";
  - that patterns can't use named groups or numbered backreferences;
  - that factories should be cached.

  Add a module docstring section "Nested states" after the escape-sequence example. It should show a bracket highlighter that pushes itself with `push=lambda: brackets`.

- [ ] **Step 5: Run the module's tests.**
  Run: `uv run pytest test/test_hl.py -q`
  Expected: all pass, and no golden file changes.

- [ ] **Step 6: Add a ✨ changelog entry** for `yuio.hl.Rule` with `push` and `pop`.

- [ ] **Step 7: Commit.** Message: `Let highlighter rules push and pop highlighters`

---

### Task 3: YAML flow collections at any depth

**Files:**
- Modify: `yuio/hl.py`: the YAML section
- Modify: `CHANGELOG.md` (amend the YAML entry)
- Test: `test/test_hl.py` (`TestYamlHighlighter.test_yaml_structure`), golden files

**Interfaces:**
- Consumes: `Rule` (Task 2).
- Produces: `_YAML_FLOW_HIGHLIGHTER` and `_YAML_BLOCK_HIGHLIGHTER`, the same names as today. `_YAML_FLOW_ATOM` and `_YAML_FLOW_COLLECTION` are removed.

- [ ] **Step 1: Add failing golden cases** to `test_yaml_structure`:
  - `flow_deep`: `"key: [[[[[a]]]], b]  # c"`. Expected: every bracket and comma is `punct`, `a` and `b` are `str`, and `# c` is `comment`.
  - `flow_deep_mapping`: `"{a: {b: {c: {d: {e: 1}}}}}"`. Expected: keys `a` through `e` are `key`, and `1` is `lit/num/dec`.

- [ ] **Step 2: Run them and confirm the generated output shows the depth cap.** The fifth level should be colored as a block string. This is the RED evidence.
  Run: `uv run pytest test/test_hl.py -k "flow_deep" --force-regen`

- [ ] **Step 3: Replace the unrolled regex with rules.**
  - In the block rules: `Rule(rf"{_YAML_SCALAR_START}[\[{{]", "punct", push=_YAML_FLOW_HIGHLIGHTER)`.
  - In the flow rules, before the other punctuation: `Rule(r"[\[{]", "punct", push=lambda: _YAML_FLOW_HIGHLIGHTER)` and `Rule(r"[\]}]", "punct", pop=1)`.
  - Delete `_YAML_FLOW_ATOM`, `_YAML_FLOW_COLLECTION`, and their comment.

- [ ] **Step 4: Regenerate and review the golden files.**
  Run: `uv run pytest test/test_hl.py -k yaml --force-regen`, then `git status test/regression_data`.
  Expected changes, and only these:
  - `flow_deep_` and `flow_deep_mapping_` match Step 1.
  - In `flow_unterminated_`, `a` and `b` become flow scalars around a `punct` comma.

- [ ] **Step 5: Probe adversarial input.** `"key: " + "[" * 100_000` and `"key: [" + "a, " * 30_000` each finish in under 1 s and keep the text. Use the `str(result) == code` check.

- [ ] **Step 6: Run `uv run pytest test/test_hl.py -q`.** Expected: all pass.

- [ ] **Step 7: Commit.** Message: `Nest YAML flow collections to any depth`

---

### Task 4: YAML block scalars as rules

**Files:**
- Modify: `yuio/hl.py`: remove `_YamlHighlighter` and `_YAML_BLOCK_HEADER`, and register `_YAML_BLOCK_HIGHLIGHTER` directly
- Test: `test/test_hl.py` (`test_yaml_block_scalars`)

**Interfaces:**
- Consumes: `Rule`, zero-width transitions (Task 2).
- Produces, all in `yuio/hl.py`:
  - `_YAML_BLOCK_LINE_RULES: list[Rule | TokenDescription]`: every block rule except header detection.
  - `_YAML_BLOCK_HIGHLIGHTER = ReSyntaxHighlighter([<header rule>, *_YAML_BLOCK_LINE_RULES])`.
  - `_yaml_block_scalar_header(indent: int) -> ReSyntaxHighlighter`, cached.
  - `_yaml_block_scalar(indent: int) -> ReSyntaxHighlighter`, cached.
  - `_yaml_block_scalar_body(indent: int) -> ReSyntaxHighlighter`, cached.
  - Cached means `functools.lru_cache(maxsize=64)`.

- [ ] **Step 1: Add a failing golden case** to `test_yaml_block_scalars`:
  - `crlf`: `"script: |\r\n  echo a\r\n\r\n  echo b\r\nnext: 1\r\n"`. Expected:
    - `|` is `punct`;
    - both `echo` lines and the blank line between them are `str`;
    - `next` is `key` and `1` is `lit/num/dec`.

  Generate it, review it, and confirm it shows the CRLF bug: the header regex's `$` doesn't match before `\r`. Today the scalar isn't detected, so `echo a` is a plain string and `|` isn't punctuation.

- [ ] **Step 2: Implement the rules.**
  - **Header detection.** `Rule(rf"^(?=( *){_YAML_BLOCK_HEADER_REST})", push=lambda indent: _yaml_block_scalar_header(len(indent)))`. `_YAML_BLOCK_HEADER_REST` is today's header pattern after the indent group, with `\r?` before its `$`.
  - **`_yaml_block_scalar_header(n)`.** `[Rule(r"\n", pop=1, push=_yaml_block_scalar(n)), *_YAML_BLOCK_LINE_RULES]`, with no base color.
  - **`_yaml_block_scalar(n)`**, with `base_color="str"`:
    - `Rule(rf"^(?= {{0,{n}}}\S)", pop=1)` ends an empty scalar;
    - `Rule(rf"^(?=( {{{n + 1},}})\S)", pop=1, push=lambda body: _yaml_block_scalar_body(len(body)))` switches to the body at its first content line.
  - **`_yaml_block_scalar_body(k)`**, with `base_color="str"`: `Rule(rf"^(?! {{{k}}}|[ \t]*\r?$)", pop=1)`.
  - **Block-indicator lookahead.** In the punctuation rule for `|`/`>`, use `\r?$` in place of `$`.

- [ ] **Step 3: Run `uv run pytest test/test_hl.py -q`.** Expected: all pass. The only new golden file is `block_scalars_crlf_`, and the existing block scalar golden files are unchanged.

- [ ] **Step 4: Commit.** Message: `Highlight YAML block scalars with rules`

---

### Task 5: Python f-strings and t-strings

**Files:**
- Modify: `yuio/hl.py`: the Python section
- Modify: `CHANGELOG.md`
- Test: `test/test_hl.py`: `TestPythonHighlighter.test_fstrings` and `TestTracebackHighlighter.test_fstring_in_traceback_frame`

**Interfaces:**
- Consumes: `Rule` (Task 2).
- Produces, all in `yuio/hl.py`:
  - `_PY_RULES: list[Rule | TokenDescription]`: today's `_PY_HIGHLIGHTER_INNER` patterns, plus the f-string rule. `_PY_HIGHLIGHTER_INNER = ReSyntaxHighlighter(_PY_RULES)`.
  - `_py_fstring(quote: str, raw: bool) -> ReSyntaxHighlighter`, cached.
  - `_py_bracket(close: str) -> ReSyntaxHighlighter`, cached.
  - `_PY_FSTRING_EXPR` and `_PY_FSTRING_SPEC`, both `ReSyntaxHighlighter`.

- [ ] **Step 1: Add failing golden cases** to a new parametrized `test_fstrings`:

| id | code | Expected tokens |
|---|---|---|
| `nested_quotes` | `f"{d["k"]} done"` | `{` and `}` are `str/esc`; `d` is uncolored; `[` and `]` are `punct`; the inner `"k"` and ` done` are `str` |
| `nested_spec` | `f"{x:{width}} {y}"` | `x`, `width` and `y` are uncolored; every brace and `:` is `str/esc`; the space is `str` |
| `conversion_and_spec` | `f"{{lit}} {x!r:>10}"` | `{{`, `}}`, `!r`, `:` and the final `}` are `str/esc`; `>10` is `str` |
| `call` | `f"{len(xs)} items"` | `len` and `xs` are uncolored; `(` and `)` are `punct` |
| `dict_in_expr` | `f"{ {'a': 1}['a'] }"` | the inner `{`, `}` and `:` are `punct`, not the field's |
| `raw` | `rf"\d{x}"` | `\d` is `str`, not an escape |
| `triple` | `f'''a\n{x}\nb'''` | one string across three lines |
| `tstring` | `t"{x}"` | prefix `t`; same tokens as an f-string |
| `fstring_unterminated` | `f"{x` | text preserved |
| `doctest` | `>>> f"{x}"\n'1'\n` | field highlighted after the `>>>` marker |

  Also add `test_fstring_in_traceback_frame`: a traceback whose library frame shows `    print(f"{x}")`. Its golden file must show the `tb/frame/lib/code` color on the `x` inside the field.

- [ ] **Step 2: Generate the files and confirm they show today's bugs.** These are the RED evidence:
  - `nested_quotes`: the string ends at the inner `"`;
  - `nested_spec`: the field ends at the first `}`;
  - `call`: the field is one `str/esc` run.

- [ ] **Step 3: Implement the states.**
  - **The f-string rule**, before the other string rules in `_PY_RULES`: `Rule(r"([rRbB]?[fFtT][rRbB]?)(\"\"\"|'''|\"|')", ("str/prefix", "str"), push=lambda prefix, quote: _py_fstring(quote, "r" in prefix.lower()))`.
  - **`_py_fstring(quote, raw)`**, with `base_color="str"`, rules in this order:
    - `\{\{|\}\}` → `str/esc`;
    - `\{` → `str/esc`, push `_PY_FSTRING_EXPR`;
    - the escape rules of `_PY_STRING_ESCAPES` without `{…}` and `%`, only when `raw` is false;
    - `re.escape(quote)` → `str`, pop 1;
    - for a single-character `quote`, `\n` → `error`, pop 1.
  - **`_PY_FSTRING_EXPR`**, rules in this order:
    - `\}` → `str/esc`, pop 1;
    - `![rsa](?=[:}])` → `str/esc`;
    - `:` → `str/esc`, push `_PY_FSTRING_SPEC`;
    - `([(\[{])` → `punct`, push `lambda opener: _py_bracket(_PY_CLOSERS[opener])`, where `_PY_CLOSERS = {"(": ")", "[": "]", "{": "}"}`;
    - `*_PY_RULES`.
  - **`_PY_FSTRING_SPEC`**, with `base_color="str"`:
    - `\{` → `str/esc`, push `_PY_FSTRING_EXPR`;
    - `\}` → `str/esc`, pop 2.
  - **`_py_bracket(close)`**, rules in this order:
    - `re.escape(close)` → `punct`, pop 1;
    - the same `([(\[{])` rule as `_PY_FSTRING_EXPR`;
    - `*_PY_RULES`.
  - `_PY_STRING_ESCAPES`, which colors `{…}` and `%` in non-f strings, stays as it is.

- [ ] **Step 4: Regenerate and review.**
  Run: `uv run pytest test/test_hl.py -k "TestPythonHighlighter or TestTracebackHighlighter" --force-regen`, then `git status test/regression_data`.
  Expected changes outside the new files:
  - `test_complex_code`: in `{x}`, `x` is now uncolored.
  - `test_strings_f_string_` may change in segmentation only. Its colors per character must be the same.

- [ ] **Step 5: Probe adversarial input.** `'f"' + "{" * 100_000` finishes in under 1 s and keeps the text.

- [ ] **Step 6: Run `uv run pytest test/test_hl.py -q`.** Expected: all pass.

- [ ] **Step 7: Add a ✨ changelog entry**, then commit. Entry: f-string and t-string fields are highlighted as Python, including nested quotes and format specs. Commit message: `Highlight f-string fields as Python`

---

### Task 6: Bash substitutions, quoted expansions and heredocs

**Files:**
- Modify: `yuio/hl.py`: the Bash section (`sh`/`bash`/`console`; `sh-usage` is untouched)
- Modify: `CHANGELOG.md`
- Test: `test/test_hl.py`: `TestBashHighlighter.test_substitutions` and `test_heredocs`

**Interfaces:**
- Consumes: `Rule` (Task 2).
- Produces, all in `yuio/hl.py`:
  - `_SH_RULES: list[Rule | TokenDescription]`.
  - `_SH_DQ`, `_SH_SUBST`, `_SH_BACKTICK` and `_SH_PAREN`, all `ReSyntaxHighlighter`.
  - `_sh_heredoc_line(delim: str, strip_tabs: bool, expand: bool) -> ReSyntaxHighlighter`, cached.
  - `_sh_heredoc_body(delim: str, strip_tabs: bool, expand: bool) -> ReSyntaxHighlighter`, cached.

- [ ] **Step 1: Add failing golden cases.**

  `test_substitutions`:

| id | code | Expected tokens |
|---|---|---|
| `nested_quotes` | `echo "$(cat "a b") done"` | `$(` and `)` are `kwd`; `cat` is `prog`; `"a b"` and ` done"` are `str` |
| `in_string` | `echo "$(date)" -n` | `date` is `prog`; `-n` is `flag` |
| `variables` | `echo "$HOME and ${USER}"` | `$HOME` and `${USER}` are `str/esc` |
| `backticks` | ``echo `date` `` | the backticks are `kwd`; `date` is `prog` |
| `subshell` | `echo $( (cd x; ls) )` | the subshell's `(` and `)` are `punct`; the last `)` is `kwd` |
| `subst_unterminated` | `echo "$(ls` | text preserved |

  `test_heredocs`:

| id | code | Expected tokens |
|---|---|---|
| `expanding` | `cat <<EOF \| grep x\nHi $USER, $(date)\nEOF\necho done` | `<<EOF` is `kwd`; `grep` is `prog`; the body is `str`; `$USER` is `str/esc`; `date` is `prog`; the closing `EOF` is `kwd`; `echo` is `prog` |
| `quoted` | `cat <<'EOF'\nHi $USER\nEOF` | the body, including `$USER`, is all `str` |
| `strip_tabs` | `cat <<-EOF\n\tbody\n\tEOF\necho done` | the heredoc closes; `echo` is `prog` |
| `heredoc_crlf` | `cat <<EOF\r\nbody\r\nEOF\r\necho done\r\n` | the heredoc closes; `echo` is `prog` |
| `heredoc_unterminated` | `cat <<EOF\nbody` | text preserved; the body is `str` |
| `herestring` | `cat <<< "x"` | `<<<` is `kwd`; not a heredoc |

- [ ] **Step 2: Generate the files and confirm they show today's bugs.** These are the RED evidence: `nested_quotes` ends the string at the inner quote, and `expanding` colors the body as Bash.

- [ ] **Step 3: Implement the states.**
  - **Root** (`_SH_RULES`), before the existing string rules:
    - `"` → `str`, push `_SH_DQ`;
    - `(\$\()(\s*)([\w./~](?:[\w.@/-]|\\.)+)?` → `("kwd", None, "prog")`, push `_SH_SUBST`;
    - `` (`)(\s*)(…prog…)? `` → the same, push `_SH_BACKTICK`;
    - `<<(?!<)(-?)[ \t]*(['"]?)(\w+)['"]?` → `kwd`, push `lambda dash, quote, delim: _sh_heredoc_line(delim, bool(dash), not quote)`. It comes before the `<{1,3}` rule.

    The old `'"(?:\\.|[^\\"])*"'` rule and the `\$\(` part of the program-after-operator rule are removed.
  - **`_SH_DQ`**, with `base_color="str"`:
    - `\\[\\"$`\n]` → `str/esc`;
    - the `$(` and backtick rules from root;
    - `\$(?:\w+|\{[^}\n]*\}|[@*#?$!0-9-])` → `str/esc`;
    - `"` → `str`, pop 1.
  - **`_SH_SUBST`**:
    - `\)` → `kwd`, pop 1;
    - `\(` → `punct`, push `_SH_PAREN`;
    - `*_SH_RULES`.
  - **`_SH_PAREN`**:
    - `\)` → `punct`, pop 1;
    - `\(` → `punct`, push `_SH_PAREN`;
    - `*_SH_RULES`.
  - **`_SH_BACKTICK`**:
    - `` ` `` → `kwd`, pop 1;
    - `*_SH_RULES`.
  - **`_sh_heredoc_line(d, t, e)`**:
    - `\n` → pop 1, push `_sh_heredoc_body(d, t, e)`;
    - `*_SH_RULES`.
  - **`_sh_heredoc_body(d, t, e)`**, with `base_color="str"`:
    - `^{r"\t*" if t else ""}{re.escape(d)}\r?$` → `kwd`, pop 1;
    - when `e`: the `$(`, backtick and variable rules from `_SH_DQ`.

- [ ] **Step 4: Regenerate and review.**
  Run: `uv run pytest test/test_hl.py -k TestBashHighlighter --force-regen`, then `git status test/regression_data`.
  Expected changes outside the new files:
  - `test_operators_*` and `test_programs_*` are unchanged.
  - `test_strings_double_quotes_` may change in segmentation only.

- [ ] **Step 5: Probe adversarial input.** `"echo " + "$(" * 100_000` and `'"' + "$(" * 50_000` each finish in under 1 s and keep the text.

- [ ] **Step 6: Run the full suite, lint and type checks.**
  - Run `poe test`, `poe lint`, `tox -e type-pyright`, `ty` and `pyrefly`, using the commands in Global Constraints.
  - Expected: all clean.

- [ ] **Step 7: Add a ✨ changelog entry**, then commit. Entry: Bash highlighting follows `$(…)`, backticks and expansions inside strings, and supports heredocs. Commit message: `Highlight Bash substitutions and heredocs`
