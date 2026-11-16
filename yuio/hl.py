# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
Yuio supports basic code highlighting; it is just enough to format help messages
for CLI, and color tracebacks when an error occurs.

Yuio supports the following languages:

- ``python``,
- ``traceback``,
- ``bash``,
- ``diff``,
- ``json``,
- ``yaml``,
- ``toml``.


Highlighters registry
---------------------

.. autofunction:: get_highlighter

.. autofunction:: register_highlighter


Highlighter base class
----------------------

.. autoclass:: SyntaxHighlighter
    :members:

.. autoclass:: ReSyntaxHighlighter
    :members:

.. autoclass:: Rule
    :members:


Implementing regexp-based highlighter
-------------------------------------

Let's implement a syntax highlighter for JSON.

We will start by creating regular expressions for JSON tokens. We will need:

-   built-in literals: ``\\b(true|false|null)\\b``, token name ``"lit/builtin"``;
-   numbers: ``-?\\d+(\\.\\d+)?([eE][+-]?\\d+)?``, token name ``lit/num``;
-   strings: ``"(\\\\.|[^\\\\"])*"``, token name ``str``;
-   punctuation: ``[{}\\[\\],:]``, token name ``punct``.

Now that we know our tokens and regular expressions to parse them, we can pass them
to :class:`ReSyntaxHighlighter`:

.. code-block:: python

    json_highlighter = yuio.hl.ReSyntaxHighlighter(
        [
            (
                # Literals.
                r"\\b(true|false|null)\\b",
                "lit/builtin",
            ),
            (
                # Numbers.
                r"-?\\d+(\\.\\d+)?([eE][+-]?\\d+)?",
                "lit/num",
            ),
            (
                # Strings.
                r'"(\\\\.|[^\\\\"])*"',
                "str",
            ),
            (
                # Punctuation.
                r"[{}\\[\\],:]",
                "punct",
            ),
        ],
    )

:class:`ReSyntaxHighlighter` will scan source code and look for given regular
expressions. If found, it will color matched part of the code depending on the
associated token name.

We can also color different parts of matched code with different colors, and even
pass them to nested syntax highlighters.

For example, let's define a highlighter that searches for escape sequences in strings:

.. code-block:: python

    str_highlighter = yuio.hl.ReSyntaxHighlighter(
        [
            (
                # Escape sequence.
                r'\\([\\/"bfnrt]|u[0-9a-fA-F]{4})',
                "str/esc",
            )
        ],
        base_color="str",
    )

We can now apply ``str_highlighter`` to strings when ``json_highlighter`` matches them:

.. code-block:: python

    json_highlighter = yuio.hl.ReSyntaxHighlighter(
        [
            ...,
            (
                # Strings.
                r'(")(\\\\.|[^\\\\"])*(")',
                ("str", str_highlighter, "str"),
            ),
            ...,
        ],
    )

Our regular expression for strings contains three capturing groups:

.. raw:: html

    <div class="highlight-text notranslate">
    <div class="highlight">
    <pre class="ascii-graphics">
        <span class="k">(</span>"<span class="k">)</span><span class="k">(</span><span class="w">(?:</span>\\\\.|[^\\\\"]<span class="w">)</span>*<span class="k">)(</span>"<span class="k">)</span>
         │  └┬────────────┘  │
         │   │              #2, matches closing quote
         │   └ #1, matches string content
         └ #0, matches opening quote
    </pre>
    </div>
    </div>

And we've passed token names and highlighters for each of these groups:

.. raw:: html

    <div class="highlight-text notranslate">
    <div class="highlight">
    <pre class="ascii-graphics">
        (<span class="s">"str"</span>, str_highlighter, <span class="s">"str"</span>)
         └┬──┘  └┬────────────┘  └┬──┘
          │      │                │
          │      │               highlights contents of group #2
          │      └ highlights contents of group #1
          └ highlights contents of group #0
    </pre>
    </div>
    </div>


Nested states
-------------

Some syntax can't be found by a single regular expression: code interpolated
into strings, brackets nested to any depth, or text that ends at a delimiter
chosen earlier. For these, a :class:`Rule` can push another highlighter, which
handles the code until one of its rules pops it.

Let's highlight JSON strings with a separate highlighter. A rule that matches
an opening quote pushes it, and a rule that matches the closing quote pops it:

.. code-block:: python

    json_string = yuio.hl.ReSyntaxHighlighter(
        [
            (r'\\\\([\\\\/"bfnrt]|u[0-9a-fA-F]{4})', "str/esc"),
            yuio.hl.Rule(r'"', "str", pop=1),
        ],
        base_color="str",
    )

    json_highlighter = yuio.hl.ReSyntaxHighlighter(
        [
            yuio.hl.Rule(r'"', "str", push=json_string),
            (r"[{}\\[\\],:]", "punct"),
        ],
    )

A highlighter can push itself to follow nesting. It can't refer to itself while
it's being created, so pass a function that returns it:

.. code-block:: python

    brackets = yuio.hl.ReSyntaxHighlighter(
        [
            yuio.hl.Rule(r"\\[", "punct", push=lambda: brackets),
            yuio.hl.Rule(r"\\]", "punct", pop=1),
            (r"\\w+", "str"),
        ],
    )

A function given to ``push`` receives the rule's capturing groups, so the pushed
highlighter can depend on the matched text. For example, it can end at
a delimiter that the rule captured:

.. invisible-code-block: python

    import functools, re

.. code-block:: python

    @functools.lru_cache
    def heredoc_body(delimiter: str):
        return yuio.hl.ReSyntaxHighlighter(
            [yuio.hl.Rule(rf"^{re.escape(delimiter)}$", "kwd", pop=1)],
            base_color="str",
        )


    heredoc = yuio.hl.Rule(r"<<(\\w+)\\n", "kwd", push=heredoc_body)

.. invisible-code-block: python

    import yuio.theme

    theme = yuio.theme.Theme()
    heredoc_highlighter = yuio.hl.ReSyntaxHighlighter([heredoc])
    for highlighter, code in [
        (json_highlighter, '{"a\\\\n": "b"}'),
        (brackets, "[a [b]] c"),
        (heredoc_highlighter, "<<EOF\\nbody\\nEOF\\nnext"),
    ]:
        result = highlighter.highlight(code, theme=theme, syntax="test")
        assert str(result) == code

"""

from __future__ import annotations

import abc
import dataclasses
import functools
import re
import warnings

import yuio.color
import yuio.string
import yuio.theme

import yuio._typing_ext as _tx
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t

__all__ = [
    "ReSyntaxHighlighter",
    "Rule",
    "SyntaxHighlighter",
    "TokenDescription",
    "TokenHighlight",
    "get_highlighter",
    "register_highlighter",
]


class SyntaxHighlighter(abc.ABC):
    @abc.abstractmethod
    def highlight(
        self,
        code: str,
        /,
        *,
        theme: yuio.theme.Theme,
        syntax: str,
        default_color: yuio.color.Color | str | None = None,
    ) -> yuio.string.ColorizedString:
        """
        Highlight the given code using the given theme.

        :param code:
            code to highlight.
        :param syntax:
            canonical name of the syntax.
        :param theme:
            theme that will be used to look up color tags.
        :param default_color:
            color or color path to apply to the entire code.

        """

        raise NotImplementedError()

    def _get_default_color(
        self,
        theme: yuio.theme.Theme,
        default_color: yuio.color.Color | str | None,
        syntax: str,
    ) -> yuio.color.Color:
        return theme.to_color(default_color) | theme.get_color(
            f"msg/text:code/{syntax}"
        )


_SYNTAXES: dict[str, tuple[SyntaxHighlighter, str]] = {}


def register_highlighter(syntaxes: list[str], highlighter: SyntaxHighlighter):
    """
    Register a highlighter in a global registry, and allow looking it up
    via the :meth:`~get_highlighter` method.

    :param syntaxes:
        syntax names which correspond to this highlighter. The first syntax
        is considered *canonical*, meaning that it should be used to look up
        colors in a theme.
    :param highlighter:
        a highlighter instance.

    """

    canonical_syntax = syntaxes[0]
    for syntax in syntaxes:
        _SYNTAXES[syntax.lower().replace("_", "-")] = highlighter, canonical_syntax


def get_highlighter(syntax: str, /) -> tuple[SyntaxHighlighter, str]:
    """
    Look up highlighter by a syntax name.

    :param syntax:
        name of the syntax highlighter.
    :returns:
        a highlighter instance and a string with canonical syntax name.
        If highlighter with the given name can't be found, returns a dummy
        highlighter that does nothing.
    :example:
        .. invisible-code-block: python

            import yuio.hl, yuio.theme
            code = ""
            theme = yuio.theme.Theme()

        .. code-block:: python

            highlighter, syntax_name = yuio.hl.get_highlighter("python")

            highlighted = highlighter.highlight(
                code,
                theme=theme,
                syntax=syntax_name,
            )

    """

    result = _SYNTAXES.get(syntax.lower().replace("_", "-"))
    if result is not None:
        return result
    if syntax:
        warnings.warn(
            f"no highlighter registered for syntax {syntax!r}; "
            f"rendering it without highlighting",
            yuio.YuioWarning,
            stacklevel=2,
        )
    return _DummySyntaxHighlighter(), syntax


class _DummySyntaxHighlighter(SyntaxHighlighter):
    def highlight(
        self,
        code: str,
        /,
        *,
        theme: yuio.theme.Theme,
        syntax: str,
        default_color: yuio.color.Color | str | None = None,
    ) -> yuio.string.ColorizedString:
        return yuio.string.ColorizedString(
            self._get_default_color(theme, default_color, syntax),
            code,
            yuio.color.Color.NONE,
        )


register_highlighter(["text", "plain", "plain-text"], _DummySyntaxHighlighter())


TokenHighlight: _t.TypeAlias = (
    str | SyntaxHighlighter | None | tuple[str | SyntaxHighlighter | None, ...]
)
"""
See :class:`ReSyntaxHighlighter`.

"""

TokenDescription: _t.TypeAlias = tuple[str, TokenHighlight]
"""
See :class:`ReSyntaxHighlighter`.

"""


@dataclasses.dataclass(frozen=True, slots=True)
class Rule:
    """
    A pattern for :class:`ReSyntaxHighlighter` that can also switch highlighters.

    A plain ``(pattern, highlight)`` tuple is equivalent to
    ``Rule(pattern, highlight)``.

    """

    pattern: str
    """
    Regular expression to match.

    """

    highlight: TokenHighlight = None
    """
    Token name or highlighter for the match, or a tuple of them,
    one for every capturing group.

    """

    _: dataclasses.KW_ONLY

    pop: int = 0
    """
    Number of highlighters to remove from the stack after the match. The
    highlighter that started highlighting is never removed.

    """

    push: ReSyntaxHighlighter | _t.Callable[..., ReSyntaxHighlighter] | None = None
    """
    Highlighter that handles the code after the match, until one of its rules
    pops it. Applied after `pop`.

    If this is a callable, it is called with the rule's capturing groups
    as positional arguments, and should return the highlighter to push.

    """


_MAX_DEPTH = 32


@dataclasses.dataclass(eq=False)
class _HighlightContext:
    code: str
    theme: yuio.theme.Theme
    syntax: str
    root_color: yuio.color.Color
    out: yuio.string.ColorizedString
    depth: int = 0
    _colors: dict[tuple[str | None, str | None], yuio.color.Color] = dataclasses.field(
        default_factory=dict, init=False, repr=False
    )

    def color(self, base: str | None, token: str | None) -> yuio.color.Color:
        key = (base, token)
        if (color := self._colors.get(key)) is None:
            color = self.root_color
            if base:
                color = color | self.theme.get_color(f"hl/{base}:{self.syntax}")
            if token:
                color = color | self.theme.get_color(f"hl/{token}:{self.syntax}")
            self._colors[key] = color
        return color


class ReSyntaxHighlighter(SyntaxHighlighter):
    """
    A highlighter implementation that uses regular expressions to tokenize source code.

    This highlighter accepts regular expressions for tokens, and corresponding token
    names.

    Regular expressions are compiled with flag :data:`re.MULTILINE`; they should not
    contain global flags, named groups, or numbered backreferences.
    :class:`ReSyntaxHighlighter` will combine all given regexps into a single regular
    expression, which renumbers their groups, and run it using :func:`re.finditer`
    (similar to a tokenizer example from `Python documentation`__).

    __ https://docs.python.org/3/library/re.html#writing-a-tokenizer

    A rule can also switch highlighters: after it matches, it pops highlighters from
    a stack (see :attr:`Rule.pop`), then pushes a new one (see :attr:`Rule.push`).
    The highlighter on top of the stack handles the code until one of its rules
    pops it. A rule that matches an empty string switches highlighters without
    consuming code. Nesting deeper than 32 levels is highlighted without the deeper
    highlighters.

    If :attr:`Rule.push` builds highlighters from captured groups, cache the function
    that builds them, for example with :func:`functools.lru_cache`: every new
    highlighter compiles its own regular expression.

    :param patterns:
        regular expressions and corresponding colors that will be used to tokenize
        code.

        Each pattern is a :class:`Rule`, or a tuple of two elements:

        -   the first is a string with a regular expression, which will be combined
            with multiline flag;

        -   the second is name of a token, or another :class:`SyntaxHighlighter`.

            It can also be a tuple of token names and syntax highlighters, one for
            every capturing group in the regular expression.

            Token names will be converted to colors by looking up
            :color-path:`hl/{token}:{syntax}` in a :class:`~yuio.theme.Theme`.
            A highlighter given for a capturing group searches the whole code within
            the group's bounds: lookbehind sees text before the group, ``^`` matches
            only at line starts, and ``$`` matches at the group's end.
    :param base_color:
        color that will be added to the tokens of this highlighter and to the text
        between them. It does not apply to highlighters given for capturing groups.

    """

    def __init__(
        self,
        patterns: list[Rule | TokenDescription],
        *,
        base_color: str | None = None,
    ):
        self._patterns = patterns
        self._base_color = base_color

    @functools.cached_property
    def _tokenizer_data(
        self,
    ) -> tuple[re.Pattern[str], dict[str, tuple[int, int, Rule]]]:
        first_group = 0
        all_patterns: list[str] = []
        all_rules: dict[str, tuple[int, int, Rule]] = {}
        for i, rule in enumerate(self._patterns):
            if not isinstance(rule, Rule):
                rule = Rule(*rule)
            first_group += 1
            pattern = re.compile(rule.pattern, re.MULTILINE)
            pattern_name = f"_p_{i}_"
            all_patterns.append(f"(?P<{pattern_name}>{pattern.pattern})")
            all_rules[pattern_name] = (first_group, pattern.groups, rule)
            first_group += pattern.groups
        return re.compile("|".join(all_patterns), re.MULTILINE), all_rules

    def highlight(
        self,
        code: str,
        /,
        *,
        theme: yuio.theme.Theme,
        syntax: str,
        default_color: yuio.color.Color | str | None = None,
    ) -> yuio.string.ColorizedString:
        ctx = _HighlightContext(
            code,
            theme,
            syntax,
            self._get_default_color(theme, default_color, syntax),
            yuio.string.ColorizedString(),
        )
        self._highlight(ctx, 0, len(code))
        return ctx.out

    def _highlight(self, ctx: _HighlightContext, pos: int, endpos: int):
        stack: list[ReSyntaxHighlighter] = [self]
        # Zero-width transitions can cycle without consuming input,
        # so their number at one position is capped.
        zero_width_pos, zero_width_steps = -1, 0
        while True:
            top = stack[-1]
            pattern, rules = top._tokenizer_data
            for match in pattern.finditer(ctx.code, pos, endpos):
                top._append(ctx, None, pos, match.start())
                assert match.lastgroup
                first_group, n_groups, rule = rules[match.lastgroup]
                top._process_groups(ctx, match, first_group, rule.highlight, len(stack))
                pos = match.end()
                if not rule.pop and rule.push is None:
                    continue
                if match.start() == pos:
                    if zero_width_pos != pos:
                        zero_width_pos, zero_width_steps = pos, 0
                    if zero_width_steps >= _MAX_DEPTH:
                        continue
                    zero_width_steps += 1
                groups = match.groups()[first_group : first_group + n_groups]
                if self._transition(ctx, stack, rule, groups):
                    break
            else:
                top._append(ctx, None, pos, endpos)
                return

    @staticmethod
    def _transition(
        ctx: _HighlightContext,
        stack: list[ReSyntaxHighlighter],
        rule: Rule,
        groups: tuple[str | None, ...],
    ) -> bool:
        changed = False
        if (pop := min(rule.pop, len(stack) - 1)) > 0:
            del stack[-pop:]
            changed = True
        if rule.push is not None and ctx.depth + len(stack) < _MAX_DEPTH:
            push = rule.push
            stack.append(
                push if isinstance(push, ReSyntaxHighlighter) else push(*groups)
            )
            changed = True
        return changed

    def _append(self, ctx: _HighlightContext, token: str | None, start: int, end: int):
        if start < end:
            ctx.out.append_color(ctx.color(self._base_color, token))
            ctx.out.append_str(ctx.code[start:end])

    def _process_groups(
        self,
        ctx: _HighlightContext,
        match: _tx.StrReMatch,
        first_group_index: int,
        groups: TokenHighlight,
        stack_depth: int,
    ):
        if groups is None or isinstance(groups, str):
            self._append(ctx, groups, match.start(), match.end())
        elif isinstance(groups, SyntaxHighlighter):
            self._highlight_nested(ctx, groups, match.start(), match.end(), stack_depth)
        else:
            pos = match.start()
            last_group = min(first_group_index + len(groups), match.re.groups)
            for i in range(first_group_index, last_group):
                group = groups[i - first_group_index]
                start, end = match.span(i + 1)
                if not group or start == end or start < pos:
                    continue
                self._append(ctx, None, pos, start)
                if isinstance(group, str):
                    self._append(ctx, group, start, end)
                else:
                    self._highlight_nested(ctx, group, start, end, stack_depth)
                pos = end
            self._append(ctx, None, pos, match.end())

    def _highlight_nested(
        self,
        ctx: _HighlightContext,
        highlighter: SyntaxHighlighter,
        start: int,
        end: int,
        stack_depth: int,
    ):
        if (
            isinstance(highlighter, ReSyntaxHighlighter)
            and type(highlighter).highlight is ReSyntaxHighlighter.highlight
        ):
            if ctx.depth + stack_depth >= _MAX_DEPTH:
                self._append(ctx, None, start, end)
            else:
                ctx.depth += stack_depth
                highlighter._highlight(ctx, start, end)
                ctx.depth -= stack_depth
        else:
            ctx.out.append_colorized_str(
                highlighter.highlight(
                    ctx.code[start:end],
                    theme=ctx.theme,
                    syntax=ctx.syntax,
                    default_color=ctx.root_color,
                )
            )


_PY_STRING_ESCAPE_RULES: list[Rule | TokenDescription] = [
    (
        r"\\[\n\'\"\\abfnrtv]",
        "str/esc",
    ),
    (
        r"\\[0-7]{3}",
        "str/esc",
    ),
    (
        r"\\x[0-9a-fA-F]{2}",
        "str/esc",
    ),
    (
        r"\\u[0-9a-fA-F]{4}",
        "str/esc",
    ),
    (
        r"\\U[0-9a-fA-F]{8}",
        "str/esc",
    ),
    (
        r"\\N\{[^}\n]+\}",
        "str/esc",
    ),
]

_PY_STRING_ESCAPES = ReSyntaxHighlighter(
    [
        *_PY_STRING_ESCAPE_RULES,
        (
            r"{{|}}",
            "str/esc",
        ),
        (
            r"{[^}]*?}",
            "str/esc",
        ),
        (
            r"%(?:\([^)]*\))?[#0\-+ ]*(?:\*|\d+)?(?:\.(?:\*|\d*))?[hlL]?.",
            "str/esc",
        ),
    ],
    base_color="str",
)


_PY_RULES: list[Rule | TokenDescription] = [
    (
        (
            r"\b(?:and|as|assert|async|await|break|class|continue|def|del|elif|else|except"
            r"|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise"
            r"|return|try|while|with|yield)\b"
        ),
        "kwd",
    ),
    Rule(
        r"(?<!\w)([rR]?[fFtT][rR]?)(\"\"\"|'''|\"|')",
        ("str/prefix", "str"),
        push=lambda prefix, quote: _py_fstring(quote, "r" in prefix.lower()),
    ),
    (
        r'([rfut]*)(""")((?:\\[\s\S]|[^\\])*?)(?:(""")|(\Z))',
        ("str/prefix", "str", _PY_STRING_ESCAPES, "str", "error"),
    ),
    (
        r"([rfut]*)(''')((?:\\[\s\S]|[^\\])*?)(?:(''')|(\Z))",
        ("str/prefix", "str", _PY_STRING_ESCAPES, "str", "error"),
    ),
    (
        r'([rfut]*)(")((?:\\.|[^\\"])*)(?:(")|(\n|$))',
        ("str/prefix", "str", _PY_STRING_ESCAPES, "str", "error"),
    ),
    (
        r"([rfut]*)(')((?:\\.|[^\\'])*)(?:(')|(\n|$))",
        ("str/prefix", "str", _PY_STRING_ESCAPES, "str", "error"),
    ),
    (
        r"(?<![\.\w])[+-]?\d+(?:\.\d*(?:e[+-]?\d+)?)?",
        "lit/num/dec",
    ),
    (
        r"(?<![\.\w])[+-]?\.\d+(?:e[+-]?\d+)?",
        "lit/num/dec",
    ),
    (
        r"(?<![\.\w])[+-]?0x[0-9a-fA-F]+",
        "lit/num/hex",
    ),
    (
        r"(?<![\.\w])[+-]?0o[0-7]+",
        "lit/num/oct",
    ),
    (
        r"(?<![\.\w])[+-]?0b[01]+",
        "lit/num/bin",
    ),
    (
        r"(?<![\.\w])\b(?:None|True|False)\b",
        "lit/builtin",
    ),
    (
        (
            r"\b(?:str|int|float|complex|list|tuple|range|dict|set|frozenset|bool"
            r"|bytes|bytearray|memoryview)\b"
        ),
        "type/builtin",
    ),
    (
        r"\b(?:[A-Z](?:[A-Z0-9_]*?[a-z]\w*)?)\b",
        "type/user",
    ),
    (
        r"[{}()\[\]\\;,]",
        "punct",
    ),
    (
        r"\#.*$",
        "comment",
    ),
]

_PY_HIGHLIGHTER_INNER = ReSyntaxHighlighter(_PY_RULES)

_PY_CLOSERS = {"(": ")", "[": "]", "{": "}"}

# Brackets in an f-string field are tracked, so that a `:` or `}`
# inside them doesn't end the field.
_PY_OPEN_BRACKET = Rule(
    r"([(\[{])",
    "punct",
    push=lambda opener: _py_bracket(_PY_CLOSERS[opener]),
)


@functools.cache
def _py_bracket(close: str) -> ReSyntaxHighlighter:
    return ReSyntaxHighlighter(
        [
            Rule(re.escape(close), "punct", pop=1),
            _PY_OPEN_BRACKET,
            *_PY_RULES,
        ]
    )


_PY_FSTRING_SPEC = ReSyntaxHighlighter(
    [
        Rule(r"\{", "str/esc", push=lambda: _PY_FSTRING_EXPR),
        Rule(r"\}", "str/esc", pop=2),
    ],
    base_color="str",
)

_PY_FSTRING_EXPR = ReSyntaxHighlighter(
    [
        Rule(r"\}", "str/esc", pop=1),
        (r"![rsa](?=[:}])", "str/esc"),
        Rule(r":", "str/esc", push=_PY_FSTRING_SPEC),
        _PY_OPEN_BRACKET,
        *_PY_RULES,
    ]
)


@functools.cache
def _py_fstring(quote: str, raw: bool) -> ReSyntaxHighlighter:
    rules: list[Rule | TokenDescription] = [
        (r"\{\{|\}\}", "str/esc"),
        Rule(r"\{", "str/esc", push=_PY_FSTRING_EXPR),
    ]
    if raw:
        # A backslash doesn't escape anything, but a quote after it
        # doesn't end the string.
        rules.append((r"\\[^{]", None))
    else:
        rules.extend(_PY_STRING_ESCAPE_RULES)
    rules.append(Rule(re.escape(quote), "str", pop=1))
    if len(quote) == 1:
        rules.append(Rule(r"\n", "error", pop=1))
    return ReSyntaxHighlighter(rules, base_color="str")


class _PyHighlighter(SyntaxHighlighter):
    def highlight(
        self,
        code: str,
        /,
        *,
        theme: yuio.theme.Theme,
        syntax: str,
        default_color: yuio.color.Color | str | None = None,
    ) -> yuio.string.ColorizedString:
        if not code.startswith(">>>"):
            return _PY_HIGHLIGHTER_INNER.highlight(
                code, theme=theme, syntax=syntax, default_color=default_color
            )

        default_color = theme.to_color(default_color)

        blocks = []

        PLAIN_TEXT, CODE = 1, 2
        state = PLAIN_TEXT

        block: list[str] = []
        results: list[str] = []
        for line in code.splitlines(keepends=True):
            if state == PLAIN_TEXT:
                if line.startswith(">>>"):
                    if block:
                        blocks.append((block, results))
                    state = CODE
                    block = [line[3:]]
                    results = []
                else:
                    results.append(line)
            else:
                if line.startswith("..."):
                    block.append(line[3:])
                else:
                    results.append(line)
                    state = PLAIN_TEXT
        if block:
            blocks.append((block, results))

        res = yuio.string.ColorizedString(default_color)
        indent_a = yuio.string.ColorizedString(
            default_color | theme.get_color(f"hl/doctest_marker/start:{syntax}"),
            ">>>",
        )
        indent_b = yuio.string.ColorizedString(
            default_color | theme.get_color(f"hl/doctest_marker/continue:{syntax}"),
            "...",
        )

        for block, results in blocks:
            code = "".join(block)
            res.append_colorized_str(
                _PY_HIGHLIGHTER_INNER.highlight(
                    code,
                    theme=theme,
                    syntax=syntax,
                    default_color=default_color,
                ).indent(indent_a, indent_b)
            )
            res.append_str("".join(results))

        return res


register_highlighter(
    ["py", "py3", "py-3", "python", "python3", "python-3", "repr"],
    _PyHighlighter(),
)


_SH_PROG = r"[\w./~](?:[\w.@/-]|\\.)+"

_SH_SUBST_START = Rule(
    rf"(\$\()(\s*)({_SH_PROG})?",
    ("kwd", None, "prog"),
    push=lambda *_: _SH_SUBST,
)

_SH_BACKTICK_START = Rule(
    rf"(`)(\s*)({_SH_PROG})?",
    ("kwd", None, "prog"),
    push=lambda *_: _SH_BACKTICK,
)

_SH_ARITH_START = Rule(
    r"\$\(\(",
    "kwd",
    push=lambda: _SH_ARITH,
)

_SH_EXPANSIONS: list[Rule | TokenDescription] = [
    _SH_ARITH_START,
    _SH_SUBST_START,
    _SH_BACKTICK_START,
]

_SH_VARIABLES: list[Rule | TokenDescription] = [
    Rule(
        r"\$\{",
        "str/esc",
        push=lambda: _SH_PARAMETER,
    ),
    (
        r"\$(?:\w+|[@*#?$!0-9-])",
        "str/esc",
    ),
]

_SH_ARITH_COMMAND = Rule(
    r"(?<![^\s;&|])\(\(",
    "kwd",
    push=lambda: _SH_ARITH,
)

_SH_RULES: list[Rule | TokenDescription] = [
    (
        (
            r"\b(?:if|then|elif|else|fi|time|for|in|until|while|do|done|case|"
            r"esac|coproc|select|function)\b"
        ),
        "kwd",
    ),
    (
        r"\[\[",
        "kwd",
    ),
    (
        r"\]\]",
        "kwd",
    ),
    (
        rf"(^|\|\|?|&&)(?:\s*)({_SH_PROG})",
        ("kwd", "prog"),
    ),
    (
        rf"(^\$)(?:\s*)({_SH_PROG})",
        ("punct", "prog"),
    ),
    *_SH_EXPANSIONS,
    _SH_ARITH_COMMAND,
    (
        r"\|\|?|&&",
        "kwd",
    ),
    (
        r"'[^']*'",
        "str",
    ),
    Rule(
        r'"',
        "str",
        push=lambda: _SH_DQ,
    ),
    Rule(
        r"<<(?!<)(-?)[ \t]*(['\"]?)([A-Za-z_]\w*)['\"]?",
        "kwd",
        push=lambda dash, quote, delim: _sh_heredoc_line(delim, bool(dash), not quote),
    ),
    (
        r"<{1,3}",
        "kwd",
    ),
    (
        r"[12]?>{1,2}(?:&[12])?",
        "kwd",
    ),
    (
        r"(?<![^\s;&|])\#.*$",
        "comment",
    ),
    (
        r"(?<![\w-])-[a-zA-Z0-9_-]+\b",
        "flag",
    ),
    (
        r"[{}()\[\]\\;!&|]",
        "punct",
    ),
]

_SH_DQ = ReSyntaxHighlighter(
    [
        (r'\\[\\"$`\n]', "str/esc"),
        *_SH_EXPANSIONS,
        *_SH_VARIABLES,
        Rule(r'"', "str", pop=1),
    ],
    base_color="str",
)

_SH_PARAMETER = ReSyntaxHighlighter(
    [
        Rule(r"\}", "str/esc", pop=1),
        Rule(r"(?=\n)", pop=1),
        *_SH_EXPANSIONS,
        *_SH_VARIABLES,
    ],
    base_color="str/esc",
)

# Arithmetic has no strings, comments or redirections, so `<<` here is a shift.
_SH_ARITH = ReSyntaxHighlighter(
    [
        Rule(r"\)\)", "kwd", pop=1),
        Rule(r"\(", "punct", push=lambda: _SH_ARITH_PAREN),
        *_SH_EXPANSIONS,
    ]
)

_SH_ARITH_PAREN = ReSyntaxHighlighter(
    [
        Rule(r"\)", "punct", pop=1),
        Rule(r"\(", "punct", push=lambda: _SH_ARITH_PAREN),
        *_SH_EXPANSIONS,
    ]
)

_SH_SUBST = ReSyntaxHighlighter(
    [
        Rule(r"\)", "kwd", pop=1),
        _SH_ARITH_COMMAND,
        Rule(r"\(", "punct", push=lambda: _SH_PAREN),
        *_SH_RULES,
    ]
)

_SH_PAREN = ReSyntaxHighlighter(
    [
        Rule(r"\)", "punct", pop=1),
        _SH_ARITH_COMMAND,
        Rule(r"\(", "punct", push=lambda: _SH_PAREN),
        *_SH_RULES,
    ]
)

_SH_BACKTICK = ReSyntaxHighlighter(
    [
        Rule(r"`", "kwd", pop=1),
        *_SH_RULES,
    ]
)


# The rest of a heredoc's `<<` line is still shell code; the body starts
# on the next line and ends at a line that holds only the delimiter.
@functools.lru_cache(maxsize=64)
def _sh_heredoc_line(delim: str, strip_tabs: bool, expand: bool) -> ReSyntaxHighlighter:
    return ReSyntaxHighlighter(
        [
            Rule(r"\n", pop=1, push=_sh_heredoc_body(delim, strip_tabs, expand)),
            *_SH_RULES,
        ]
    )


@functools.lru_cache(maxsize=64)
def _sh_heredoc_body(delim: str, strip_tabs: bool, expand: bool) -> ReSyntaxHighlighter:
    indent = r"\t*" if strip_tabs else ""
    rules: list[Rule | TokenDescription] = [
        Rule(rf"^{indent}{re.escape(delim)}(?=\r?$)", "kwd", pop=1),
    ]
    if expand:
        rules.extend([*_SH_EXPANSIONS, *_SH_VARIABLES])
    return ReSyntaxHighlighter(rules, base_color="str")


register_highlighter(["sh", "bash", "console"], ReSyntaxHighlighter(_SH_RULES))

register_highlighter(
    ["sh-usage", "bash-usage"],
    ReSyntaxHighlighter(
        [
            (
                (
                    r"\b(?:if|then|elif|else|fi|time|for|in|until|while|do|done|case|"
                    r"esac|coproc|select|function)\b"
                ),
                "kwd",
            ),
            (
                r"%\(prog\)s",
                "prog",
            ),
            (
                r"'[^']*'",
                "str",
            ),
            (
                r'"(?:\\.|[^\\"])*"',
                "str",
            ),
            (
                r"\#.*$",
                "comment",
            ),
            (
                r"(?<![\w-])-[a-zA-Z0-9_-]+\b",
                "flag",
            ),
            (
                r"<options>",
                "flag",
            ),
            (
                r"<[^>]+>",
                "metavar",
            ),
            (
                r"[{}()\[\]\\;!&|]",
                "punct",
            ),
            (
                r"^\$",
                "punct",
            ),
            (
                r"(?<=[{(\[|])(?!\s)([^})\]|\n\r\t\v\b]*?)(?<!\s)(?=[})\]|])",
                "metavar",
            ),
        ],
    ),
)

register_highlighter(
    ["diff"],
    ReSyntaxHighlighter(
        [
            (
                r"^(\-\-\-|\+\+\+|\@\@)[^\r\n]*$",
                "meta",
            ),
            (
                r"^\+[^\r\n]*$",
                "added",
            ),
            (
                r"^\-[^\r\n]*$",
                "removed",
            ),
        ],
    ),
)

_JSON_STRING_ESCAPES = ReSyntaxHighlighter(
    [
        (
            r'\\([\\/"bfnrt]|u[0-9a-fA-F]{4})',
            "str/esc",
        )
    ],
    base_color="str",
)

register_highlighter(
    ["json"],
    ReSyntaxHighlighter(
        [
            (
                r"\b(?:true|false|null)\b",
                "lit/builtin",
            ),
            (
                r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?",
                "lit/num/dec",
            ),
            (
                r'(")((?:\\.|[^\\"])*)(")',
                ("str", _JSON_STRING_ESCAPES, "str"),
            ),
            (
                r"[{}\[\],:]",
                "punct",
            ),
        ],
    ),
)

# A scalar starts after whitespace, a flow indicator, or a colon (as in `{"a":1}`),
# and ends before a comment or the end of line. Inside a flow collection,
# a flow indicator ends it too.
_YAML_SCALAR_START = r"(?<![^\s\[{,:])"
_YAML_BLOCK_SCALAR_END = r"(?=[ \t]*\r?$|[ \t]+\#)"
_YAML_FLOW_SCALAR_END = r"(?=[ \t]*\r?$|[ \t]+\#|[ \t]*[,\[\]{}])"


def _yaml_plain(flow_indicators: str) -> str:
    # The scalar ends on a non-space character, so spaces after it are matched
    # only by the pattern that follows; otherwise long runs of spaces backtrack.
    return (
        rf"(?:[^\s\#'\"\[\]{{}},&*!|>%@`?:-]|[?:-](?=[^\s{flow_indicators}]))"
        rf"(?:[ \t]*(?:[^\s:\#{flow_indicators}]|:(?=[^\s{flow_indicators}])"
        r"|(?<=\S)\#))*?"
    )


_YAML_BLOCK_PLAIN = _yaml_plain("")
_YAML_FLOW_PLAIN = _yaml_plain(r",\[\]{}")
_YAML_QUOTED_KEY = r"(?:\"(?:\\.|[^\\\"\n])*\"|'(?:''|[^'\n])*')"

_YAML_BLOCK_HEADER_REST = (
    r"(?:---[ \t]+)?(?:[-?:][ \t]+)*"
    rf"(?:(?:{_YAML_BLOCK_PLAIN}|{_YAML_QUOTED_KEY})[ \t]*:[ \t]+)?"
    r"(?:[!&]\S*[ \t]+)*[|>][-+0-9]*(?:[ \t]+\#.*)?[ \t]*\r?$"
)

_YAML_DQ_STRING_ESCAPES = ReSyntaxHighlighter(
    [
        (
            (
                r"\\(?:[0abtnvfre \"/\\N_LP\t]|x[0-9a-fA-F]{2}"
                r"|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|(?=\n))"
            ),
            "str/esc",
        )
    ],
    base_color="str",
)

_YAML_SQ_STRING_ESCAPES = ReSyntaxHighlighter(
    [
        (
            r"''",
            "str/esc",
        )
    ],
    base_color="str",
)


def _yaml_node_patterns(plain: str, end: str) -> list[TokenDescription]:
    start = _YAML_SCALAR_START
    return [
        (
            rf"{start}({plain})([ \t]*)(:)(?=\s|$)",
            ("key", None, "punct"),
        ),
        (
            rf"{start}({_YAML_QUOTED_KEY})([ \t]*)(:)",
            ("key", None, "punct"),
        ),
        (
            rf"{start}!(?:[\w-]*!)?[^\s,\[\]{{}}]*",
            "type",
        ),
        (
            rf"{start}[&*][^\s,\[\]{{}}]+",
            "anchor",
        ),
        (
            r'(")((?:\\[\s\S]|[^\\"])*)(?:(")|\Z)',
            ("str", _YAML_DQ_STRING_ESCAPES, "str"),
        ),
        (
            r"(')((?:''|[^'])*)(')",
            ("str", _YAML_SQ_STRING_ESCAPES, "str"),
        ),
        (
            # YAML 1.1 booleans, as PyYAML loads them.
            (
                rf"{start}(?:true|True|TRUE|false|False|FALSE"
                r"|yes|Yes|YES|no|No|NO|on|On|ON|off|Off|OFF"
                rf"|null|Null|NULL|~){end}"
            ),
            "lit/builtin",
        ),
        (
            (
                rf"{start}\d{{4}}-\d\d?-\d\d?"
                r"(?:(?:[Tt]|[ \t]+)\d\d?:\d\d:\d\d(?:\.\d*)?"
                rf"(?:[ \t]*(?:Z|[-+]\d\d?(?::\d\d)?))?)?{end}"
            ),
            "lit/date",
        ),
        (
            rf"{start}[-+]?0x[0-9a-fA-F_]+{end}",
            "lit/num/hex",
        ),
        (
            rf"{start}[-+]?0o[0-7_]+{end}",
            "lit/num/oct",
        ),
        (
            rf"{start}[-+]?0b[01_]+{end}",
            "lit/num/bin",
        ),
        (
            (
                rf"{start}(?:[-+]?(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)"
                r"(?:[eE][-+]?\d+)?|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))"
                rf"{end}"
            ),
            "lit/num/dec",
        ),
        (
            rf"{start}{plain}{end}",
            "str",
        ),
    ]


_YAML_FLOW_HIGHLIGHTER = ReSyntaxHighlighter(
    [
        (
            r"(?<!\S)\#.*$",
            "comment",
        ),
        Rule(
            r"[\[{]",
            "punct",
            push=lambda: _YAML_FLOW_HIGHLIGHTER,
        ),
        Rule(
            r"[\]}]",
            "punct",
            pop=1,
        ),
        *_yaml_node_patterns(_YAML_FLOW_PLAIN, _YAML_FLOW_SCALAR_END),
        (
            r"[,:?]",
            "punct",
        ),
    ],
)

_YAML_BLOCK_LINE_RULES: list[Rule | TokenDescription] = [
    (
        r"^(?:---|\.\.\.)(?=[ \t]|$)",
        "meta",
    ),
    (
        r"^%.*$",
        "meta",
    ),
    (
        r"(?<!\S)\#.*$",
        "comment",
    ),
    (
        r"(?<!\S)[|>][-+0-9]*(?=[ \t]*\r?$|[ \t]+\#)",
        "punct",
    ),
    (
        r"^([ \t]*)((?:[-?:][ \t]+)*[-?:])(?=[ \t]|$)",
        (None, "punct"),
    ),
    Rule(
        rf"{_YAML_SCALAR_START}[\[{{]",
        "punct",
        push=_YAML_FLOW_HIGHLIGHTER,
    ),
    *_yaml_node_patterns(_YAML_BLOCK_PLAIN, _YAML_BLOCK_SCALAR_END),
    (
        r"[{}\[\],]",
        "punct",
    ),
]


# A block scalar's content is indented deeper than its header line,
# and its first non-blank line sets the indentation for the rest of it.
@functools.lru_cache(maxsize=64)
def _yaml_block_scalar_header(indent: int) -> ReSyntaxHighlighter:
    return ReSyntaxHighlighter(
        [
            Rule(r"\n", pop=1, push=_yaml_block_scalar(indent)),
            *_YAML_BLOCK_LINE_RULES,
        ]
    )


@functools.lru_cache(maxsize=64)
def _yaml_block_scalar(indent: int) -> ReSyntaxHighlighter:
    return ReSyntaxHighlighter(
        [
            Rule(rf"^(?= {{0,{indent}}}\S)", pop=1),
            Rule(
                rf"^(?=( {{{indent + 1},}})\S)",
                pop=1,
                push=lambda body: _yaml_block_scalar_body(len(body)),
            ),
        ],
        base_color="str",
    )


@functools.lru_cache(maxsize=64)
def _yaml_block_scalar_body(indent: int) -> ReSyntaxHighlighter:
    return ReSyntaxHighlighter(
        [Rule(rf"^(?! {{{indent}}}|[ \t]*\r?$)", pop=1)],
        base_color="str",
    )


_YAML_BLOCK_HIGHLIGHTER = ReSyntaxHighlighter(
    [
        Rule(
            rf"^(?=( *){_YAML_BLOCK_HEADER_REST})",
            push=lambda indent: _yaml_block_scalar_header(len(indent)),
        ),
        *_YAML_BLOCK_LINE_RULES,
    ],
)

register_highlighter(["yaml", "yml"], _YAML_BLOCK_HIGHLIGHTER)

_TOML_SIMPLE_KEY = r"(?:[A-Za-z0-9_-]+|\"(?:\\.|[^\\\"\n])*\"|'[^'\n]*')"
_TOML_KEY = rf"{_TOML_SIMPLE_KEY}(?:[ \t]*\.[ \t]*{_TOML_SIMPLE_KEY})*"

_TOML_KEY_HIGHLIGHTER = ReSyntaxHighlighter(
    [
        (
            r'"(?:\\.|[^\\"\n])*"',
            None,
        ),
        (
            r"'[^'\n]*'",
            None,
        ),
        (
            r"\.",
            "punct",
        ),
    ],
    base_color="key",
)

_TOML_STRING_ESCAPES = ReSyntaxHighlighter(
    [
        (
            r'\\(?:[btnfr"\\]|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|(?=[ \t]*\n))',
            "str/esc",
        )
    ],
    base_color="str",
)

register_highlighter(
    ["toml"],
    ReSyntaxHighlighter(
        [
            (
                r"\#.*$",
                "comment",
            ),
            (
                rf"^([ \t]*)(\[\[?)([ \t]*{_TOML_KEY}[ \t]*)(\]\]?)(?=[ \t]*(?:\#|$))",
                (None, "punct", _TOML_KEY_HIGHLIGHTER, "punct"),
            ),
            (
                rf"(?<![^\s{{,])({_TOML_KEY})([ \t]*)(=)",
                (_TOML_KEY_HIGHLIGHTER, None, "punct"),
            ),
            (
                r'(""")((?:\\[\s\S]|[^\\])*?)(?:(""")|\Z)',
                ("str", _TOML_STRING_ESCAPES, "str"),
            ),
            (
                r"'''[\s\S]*?(?:'''|\Z)",
                "str",
            ),
            (
                r'(")((?:\\.|\\$|[^\\"\n])*)(?:(")|$)',
                ("str", _TOML_STRING_ESCAPES, "str"),
            ),
            (
                r"'[^'\n]*'",
                "str",
            ),
            (
                (
                    r"(?<![\w.:-])\d{4}-\d{2}-\d{2}(?:[Tt ]\d{2}:\d{2}"
                    r"(?::\d{2}(?:\.\d+)?)?(?:[Zz]|[+-]\d{2}:\d{2})?)?(?![\w:])"
                ),
                "lit/date",
            ),
            (
                r"(?<![\w.:-])\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?![\w:])",
                "lit/date",
            ),
            (
                r"(?<![\w.+-])0x[0-9a-fA-F_]+(?![\w.])",
                "lit/num/hex",
            ),
            (
                r"(?<![\w.+-])0o[0-7_]+(?![\w.])",
                "lit/num/oct",
            ),
            (
                r"(?<![\w.+-])0b[01_]+(?![\w.])",
                "lit/num/bin",
            ),
            (
                (
                    r"(?<![\w.+-])(?:[+-]?\d[\d_]*(?:\.\d[\d_]*)?"
                    r"(?:[eE][+-]?\d[\d_]*)?|[+-]?(?:inf|nan))(?![\w.])"
                ),
                "lit/num/dec",
            ),
            (
                r"(?<![\w-])(?:true|false)(?![\w-])",
                "lit/builtin",
            ),
            (
                r"[{}\[\],=]",
                "punct",
            ),
        ],
    ),
)


class _TbHighlighter(SyntaxHighlighter):
    class _StackColors:
        def __init__(
            self, theme: yuio.theme.Theme, default_color: yuio.color.Color, tag: str
        ):
            self.file_color = default_color | theme.get_color(f"tb/frame/{tag}/file")
            self.file_path_color = default_color | theme.get_color(
                f"tb/frame/{tag}/file/path"
            )
            self.file_line_color = default_color | theme.get_color(
                f"tb/frame/{tag}/file/line"
            )
            self.file_module_color = default_color | theme.get_color(
                f"tb/frame/{tag}/file/module"
            )
            self.code_color = default_color | theme.get_color(f"tb/frame/{tag}/code")
            self.highlight_color = default_color | theme.get_color(
                f"tb/frame/{tag}/highlight"
            )

    _TB_RE = re.compile(
        r"^(?P<indent>[ |+]*)(Stack|Traceback|Exception Group Traceback) \(most recent call last\):$"
    )
    _TB_MSG_RE = re.compile(r"^(?P<indent>[ |+]*)[A-Za-z_][A-Za-z0-9_]*($|:.*$)")
    _TB_LINE_FILE = re.compile(
        r'^[ |+]*File (?P<file>"[^"]*"), line (?P<line>\d+)(?:, in (?P<loc>.*))?$'
    )
    _TB_LINE_HIGHLIGHT = re.compile(r"^[ |+^~-]*$")
    _SITE_PACKAGES = re.compile(r"[/\\]lib[/\\]site-packages[/\\]")
    _LIB_PYTHON = re.compile(r"[/\\]lib(64)?[/\\]python")

    def highlight(
        self,
        code: str,
        /,
        *,
        theme: yuio.theme.Theme,
        syntax: str,
        default_color: yuio.color.Color | str | None = None,
    ) -> yuio.string.ColorizedString:
        default_color = self._get_default_color(theme, default_color, syntax)

        py_highlighter, py_highlighter_syntax_name = get_highlighter("py")

        heading_color = default_color | theme.get_color("tb/heading")
        message_color = default_color | theme.get_color("tb/message")

        stack_normal_colors = self._StackColors(theme, default_color, "usr")
        stack_lib_colors = self._StackColors(theme, default_color, "lib")
        stack_colors = stack_normal_colors

        res = yuio.string.ColorizedString()

        PLAIN_TEXT, STACK, MESSAGE = 1, 2, 3
        state = PLAIN_TEXT
        stack_indent = ""
        message_indent = ""

        for line in code.splitlines(keepends=True):
            if state is STACK:
                if line.startswith(stack_indent):
                    # We're still in the stack.
                    if match := self._TB_LINE_FILE.match(line):
                        file, line, loc = match.group("file", "line", "loc")

                        if self._SITE_PACKAGES.search(file) or self._LIB_PYTHON.search(
                            file
                        ):
                            stack_colors = stack_lib_colors
                        else:
                            stack_colors = stack_normal_colors

                        res += yuio.color.Color.NONE
                        res += stack_indent
                        res += stack_colors.file_color
                        res += "File "
                        res += stack_colors.file_path_color
                        res += file
                        res += stack_colors.file_color
                        res += ", line "
                        res += stack_colors.file_line_color
                        res += line
                        res += stack_colors.file_color

                        if loc:
                            res += ", in "
                            res += stack_colors.file_module_color
                            res += loc
                            res += stack_colors.file_color

                        res += "\n"
                    elif match := self._TB_LINE_HIGHLIGHT.match(line):
                        res += yuio.color.Color.NONE
                        res += stack_indent
                        res += stack_colors.highlight_color
                        res += line[len(stack_indent) :]
                    else:
                        res += yuio.color.Color.NONE
                        res += stack_indent
                        res += py_highlighter.highlight(
                            line[len(stack_indent) :],
                            theme=theme,
                            syntax=py_highlighter_syntax_name,
                            default_color=stack_colors.code_color,
                        )
                    continue
                else:
                    # Stack has ended, this line is actually a message.
                    state = MESSAGE

            if state is MESSAGE:
                if line and line != "\n" and line.startswith(message_indent):
                    # We're still in the message.
                    res += yuio.color.Color.NONE
                    res += message_indent
                    res += message_color
                    res += line[len(message_indent) :]
                    continue
                else:
                    # Message has ended, this line is actually a plain text.
                    state = PLAIN_TEXT

            if state is PLAIN_TEXT:
                if match := self._TB_RE.match(line):
                    # Plain text has ended, this is actually a heading.
                    message_indent = match.group("indent").replace("+", "|")
                    stack_indent = message_indent + "  "

                    res += yuio.color.Color.NONE
                    res += message_indent
                    res += heading_color
                    res += line[len(message_indent) :]

                    state = STACK
                    continue
                elif match := self._TB_MSG_RE.match(line):
                    # Plain text has ended, this is an error message (without a traceback).
                    message_indent = match.group("indent").replace("+", "|")
                    stack_indent = message_indent + "  "

                    res += yuio.color.Color.NONE
                    res += message_indent
                    res += message_color
                    res += line[len(message_indent) :]

                    state = MESSAGE
                    continue
                else:
                    # We're still in plain text.
                    res += yuio.color.Color.NONE
                    res += line
                    continue

        return res


register_highlighter(
    [
        "tb",
        "traceback",
        "py-tb",
        "py3-tb",
        "py-3-tb",
        "py-traceback",
        "py3-traceback",
        "py-3-traceback",
        "python-tb",
        "python3-tb",
        "python-3-tb",
        "python-traceback",
        "python3-traceback",
        "python-3-traceback",
    ],
    _TbHighlighter(),
)
