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
    :private-members: _highlight_code

.. autoclass:: ReSyntaxHighlighter
    :members:

.. autoclass:: State
    :members:

.. autoclass:: Rule
    :members:

.. autoclass:: Include
    :members:

.. autoclass:: Nested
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
highlight them with different rules.


States
~~~~~~

A highlighter can have several sets of rules, called states. Pass them in a dict
that maps state names to states; highlighting starts in the state named ``"root"``.

For example, let's add a state that searches for escape sequences in strings,
and highlight contents of JSON strings with it:

.. skip: next

.. code-block:: python

    json_highlighter = yuio.hl.ReSyntaxHighlighter(
        {
            "root": [
                ...,
                (
                    # Strings.
                    r'(")((?:\\\\.|[^\\\\"])*)(")',
                    ("str", yuio.hl.Nested("string"), "str"),
                ),
                ...,
            ],
            "string": yuio.hl.State(
                [
                    (
                        # Escape sequence.
                        r'\\\\([\\\\/"bfnrt]|u[0-9a-fA-F]{4})',
                        "str/esc",
                    )
                ],
                base_color="str",
            ),
        }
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

And we've passed token names and states for each of these groups:

.. raw:: html

    <div class="highlight-text notranslate">
    <div class="highlight">
    <pre class="ascii-graphics">
        (<span class="s">"str"</span>, Nested("string"), <span class="s">"str"</span>)
         └┬──┘  └┬─────────────┘  └┬──┘
          │      │                 │
          │      │                highlights contents of group #2
          │      └ highlights contents of group #1
          └ highlights contents of group #0
    </pre>
    </div>
    </div>

A state given for a group gets text before the group as context, but it doesn't
see past the group's end.


Switching states
~~~~~~~~~~~~~~~~

Some syntax can't be found by a single regular expression: code interpolated
into strings, or brackets nested to any depth. For these, a :class:`Rule` can
push another state, which handles the code until one of its rules pops it.

Let's highlight JSON strings with a separate state. A rule that matches
an opening quote pushes it, and a rule that matches the closing quote pops it:

.. code-block:: python

    json_highlighter = yuio.hl.ReSyntaxHighlighter(
        {
            "root": [
                yuio.hl.Rule(r'"', "str", push="string"),
                (r"[{}\\[\\],:]", "punct"),
            ],
            "string": yuio.hl.State(
                [
                    (r'\\\\([\\\\/"bfnrt]|u[0-9a-fA-F]{4})', "str/esc"),
                    yuio.hl.Rule(r'"', "str", pop=1),
                ],
                base_color="str",
            ),
        }
    )

A state can push itself to follow nesting. Here, the ``"root"`` state is given
as a list of rules:

.. code-block:: python

    brackets = yuio.hl.ReSyntaxHighlighter(
        [
            yuio.hl.Rule(r"\\[", "punct", push="root"),
            yuio.hl.Rule(r"\\]", "punct", pop=1),
            (r"\\w+", "str"),
        ],
    )

States that share rules can :class:`Include` them from another state.

A rule can match the same text twice with a named group and a backreference.
For example, a heredoc ends at a line that holds its delimiter:

.. code-block:: python

    heredoc = (
        r"(<<(?P<delim>\\w+))\\n([\\s\\S]*?)(^(?P=delim)$|\\Z)",
        ("kwd", None, "str", "kwd"),
    )

Without ``|\\Z``, an unclosed heredoc would make the highlighter scan the rest
of the code once for every ``<<``.

.. invisible-code-block: python

    import yuio.string

    ctx = yuio.string.ReprContext.make_dummy()
    heredoc_highlighter = yuio.hl.ReSyntaxHighlighter([heredoc])
    for highlighter, code in [
        (json_highlighter, '{"a\\\\n": "b"}'),
        (brackets, "[a [b]] c"),
        (heredoc_highlighter, "<<EOF\\nbody\\nEOF\\nnext"),
    ]:
        result = highlighter.highlight(code, ctx, syntax="test")
        assert str(result) == code

"""

from __future__ import annotations

import abc
import collections.abc
import dataclasses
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
    "Include",
    "Nested",
    "ReSyntaxHighlighter",
    "Rule",
    "State",
    "SyntaxHighlighter",
    "TokenDescription",
    "TokenHighlight",
    "get_highlighter",
    "register_highlighter",
]


@_tx.open
class SyntaxHighlighter(abc.ABC):
    """
    Base class for syntax highlighters.

    A highlighter draws code inside the scope ``hl``, whose attribute ``syntax``
    holds the canonical name of the syntax, so theme rules can style
    ``hl[syntax=py]``. Implement :meth:`~SyntaxHighlighter._highlight_code`
    to write a highlighter of your own.

    """

    def highlight(
        self,
        code: str,
        ctx: yuio.string.ReprContext,
        /,
        *,
        syntax: str,
    ) -> yuio.string.ColorizedString:
        """
        Highlight the given code.

        :param code:
            code to highlight.
        :param ctx:
            context to draw the code in. The code is drawn inside its open
            scopes; open ``ctx.scope(color)`` around the call to lay a color
            under the code.
        :param syntax:
            canonical name of the syntax, as returned by :func:`get_highlighter`.
            It becomes the ``syntax`` attribute of the ``hl`` scope.
        :returns:
            highlighted code.

        """

        with ctx.scope("hl", syntax=syntax):
            return self._highlight_code(code, ctx, syntax=syntax)

    @abc.abstractmethod
    def _highlight_code(
        self,
        code: str,
        ctx: yuio.string.ReprContext,
        /,
        *,
        syntax: str,
    ) -> yuio.string.ColorizedString:
        """
        Highlight the given code; :meth:`~SyntaxHighlighter.highlight` calls it
        with the ``hl`` scope open in `ctx`.

        Read a token's color under ``hl``: the color of a string escape
        is ``ctx.get_color("str esc")``, and text that is not a token
        takes ``ctx.get(yuio.theme.COLOR)``.

        :param code:
            code to highlight.
        :param ctx:
            context with the ``hl`` scope open.
        :param syntax:
            canonical name of the syntax.
        :returns:
            highlighted code.

        """

        raise NotImplementedError()


_SYNTAXES: dict[str, tuple[SyntaxHighlighter, str]] = {}


def register_highlighter(syntaxes: list[str], highlighter: SyntaxHighlighter):
    """
    Register a highlighter in a global registry, and allow looking it up
    via the :meth:`~get_highlighter` method.

    :param syntaxes:
        syntax names which correspond to this highlighter. The first syntax
        is considered *canonical*: it is what the ``syntax`` attribute
        of the ``hl`` scope holds, so theme rules name it, as in ``hl[syntax=py]``.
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

            import yuio.hl, yuio.string
            code = ""

        .. code-block:: python

            highlighter, syntax_name = yuio.hl.get_highlighter("python")

            ctx = yuio.string.ReprContext.make_dummy()
            highlighted = highlighter.highlight(
                code,
                ctx,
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
    @_t.override
    def _highlight_code(
        self,
        code: str,
        ctx: yuio.string.ReprContext,
        /,
        *,
        syntax: str,
    ) -> yuio.string.ColorizedString:
        return yuio.string.ColorizedString(
            ctx.get(yuio.theme.COLOR), code, yuio.color.Color.NONE
        )


register_highlighter(["text", "plain", "plain-text"], _DummySyntaxHighlighter())


@_t.final
@dataclasses.dataclass(frozen=True, slots=True)
class Nested:
    """
    Highlights a match or a capturing group with another state
    of the same :class:`ReSyntaxHighlighter`.

    """

    state: str
    """
    Name of the state.

    """


@_t.final
@dataclasses.dataclass(frozen=True, slots=True)
class Include:
    """
    Adds all rules of another state to a :class:`State`, in place of this item.

    """

    state: str
    """
    Name of the state whose rules are added.

    """


TokenHighlight: _t.TypeAlias = str | Nested | None | tuple[str | Nested | None, ...]
"""
See :class:`ReSyntaxHighlighter`.

"""

TokenDescription: _t.TypeAlias = tuple[str, TokenHighlight]
"""
See :class:`ReSyntaxHighlighter`.

"""


@_t.final
@dataclasses.dataclass(frozen=True, slots=True)
class Rule:
    """
    A pattern for :class:`ReSyntaxHighlighter` that can also switch states.

    A plain ``(pattern, highlight)`` tuple is equivalent to
    ``Rule(pattern, highlight)``.

    """

    pattern: str
    """
    Regular expression to match.

    """

    highlight: TokenHighlight = None
    """
    Token name or :class:`Nested` state for the match, or a tuple of them,
    one for every capturing group.

    """

    pop: int = dataclasses.field(default=0, kw_only=True)
    """
    Number of states to remove from the stack after the match. The state
    that started highlighting is never removed.

    """

    push: str | None = dataclasses.field(default=None, kw_only=True)
    """
    Name of the state that handles the code after the match, until one of its
    rules pops it. Applied after `pop`. A match of an empty string doesn't push.

    """


@_t.final
@dataclasses.dataclass(frozen=True, slots=True)
class State:
    """
    A set of rules for :class:`ReSyntaxHighlighter`.

    """

    rules: _t.Sequence[Rule | TokenDescription | Include]
    """
    Rules of this state, see :class:`ReSyntaxHighlighter`.

    """

    base_color: str | None = dataclasses.field(default=None, kw_only=True)
    """
    Token name of the color of the text between the tokens of this state.
    The state's tokens are read under it: with ``base_color="str"``,
    the token ``"str/esc"`` takes the color of the scopes ``str str esc``
    inside ``hl[syntax=…]``. It does not apply inside states that this state
    pushes or gives to capturing groups.

    """


_ROOT_STATE = "root"

_MAX_DEPTH = 32

# A state joins its rules into one pattern, so each rule's group names
# get a prefix of their own.
_GROUP_NAME_REFERENCE = re.compile(
    r"\\(?P<escape>.)"
    r"|\[\^?\]?(?:\\.|[^\]\\])*\]"
    r"|\(\?P<(?P<define>\w+)>"
    r"|\(\?P=(?P<reference>\w+)\)"
    r"|\(\?\((?P<condition>\w+)\)",
    re.DOTALL,
)


def _prefix_group_names(pattern: str, prefix: str) -> str:
    def replace(match: _tx.StrReMatch) -> str:
        escape, condition = match["escape"], match["condition"]
        if (escape and escape in "123456789") or (condition and condition.isdigit()):
            raise ValueError(
                f"can't refer to a group by its number in {pattern!r}; "
                "give the group a name with (?P<name>...) and refer to it by that name"
            )
        if name := match["define"]:
            return f"(?P<{prefix}{name}>"
        if name := match["reference"]:
            return f"(?P={prefix}{name})"
        if condition:
            return f"(?({prefix}{condition})"
        return match[0]

    return _GROUP_NAME_REFERENCE.sub(replace, pattern)


def _flatten_rules(
    states: _t.Mapping[str, State], name: str, including: tuple[str, ...]
) -> list[Rule]:
    if name in including:
        raise ValueError(f"state includes itself: {' -> '.join((*including, name))}")
    rules: list[Rule] = []
    for item in states[name].rules:
        if isinstance(item, Include):
            if item.state not in states:
                raise ValueError(
                    f"state {name!r} includes unknown state {item.state!r}"
                )
            rules.extend(_flatten_rules(states, item.state, (*including, name)))
        else:
            rules.append(item if isinstance(item, Rule) else Rule(*item))
    return rules


def _check_token(state: str, token: str | None) -> None:
    if not token:
        return
    for step in token.split("/"):
        if not yuio.theme._is_name(step):
            raise ValueError(
                f"state {state!r} has an invalid token name {token!r}: "
                f"{step!r} is not a name"
            )


class _HighlightContext:
    def __init__(self, code: str, ctx: yuio.string.ReprContext, /):
        self.code: str = code
        self.out: yuio.string.ColorizedString = yuio.string.ColorizedString()
        self.depth: int = 0
        self._plain = ctx.get(yuio.theme.COLOR)
        self._color = ctx.get_color

    def append(self, names: str | None, start: int, end: int):
        if start < end:
            self.out.append_color(self._color(names) if names else self._plain)
            self.out.append_str(self.code[start:end])


@dataclasses.dataclass(frozen=True, slots=True)
class _CompiledState:
    pattern: re.Pattern[str]
    # Maps a rule's group name in `pattern` to that group's index, the rule,
    # and the rule's highlight with each token replaced by the names it reads.
    rules: dict[str, tuple[int, Rule, TokenHighlight]]
    base_color: str | None


def _token_names(token: str | Nested | None, base: str | None) -> str | Nested | None:
    if isinstance(token, Nested):
        return token
    if not token:
        return None
    names = token.replace("/", " ")
    return f"{base} {names}" if base else names


def _compile_state(rules: list[Rule], base_color: str | None) -> _CompiledState:
    base = base_color.replace("/", " ") if base_color else None
    names = [f"_p_{i}_" for i in range(len(rules))]
    patterns = [
        f"(?P<{name}>{_prefix_group_names(rule.pattern, name)})"
        for name, rule in zip(names, rules)
    ]
    try:
        pattern = re.compile("|".join(patterns) or "(?!)", re.MULTILINE)
    except re.error:
        for rule in rules:
            re.compile(rule.pattern, re.MULTILINE)
        raise
    compiled: dict[str, tuple[int, Rule, TokenHighlight]] = {}
    for name, rule in zip(names, rules):
        highlight = rule.highlight
        if isinstance(highlight, tuple):
            highlight = tuple(_token_names(item, base) for item in highlight)
        else:
            highlight = _token_names(highlight, base)
        compiled[name] = (pattern.groupindex[name], rule, highlight)
    return _CompiledState(pattern, compiled, base)


@_t.final
class ReSyntaxHighlighter(SyntaxHighlighter):
    """
    A highlighter implementation that uses regular expressions to tokenize source code.

    This highlighter accepts regular expressions for tokens, and corresponding token
    names.

    Regular expressions are compiled with flag :data:`re.MULTILINE`; they should not
    contain global flags. :class:`ReSyntaxHighlighter` will combine all regexps
    of a state into a single regular expression, which renumbers their groups, and run
    it using :func:`re.finditer` (similar to a tokenizer example from
    `Python documentation`__). Because of that, a regexp can't refer to its groups
    by number, but it can use named groups in backreferences and conditional
    patterns.

    __ https://docs.python.org/3/library/re.html#writing-a-tokenizer

    Highlighting starts in the state named ``"root"``. A rule can switch states:
    after it matches, it pops states from a stack (see :attr:`Rule.pop`), then
    pushes a new one (see :attr:`Rule.push`). The state on top of the stack handles
    the code until one of its rules pops it. Nesting deeper than 32 levels
    is highlighted without the deeper states.

    :param patterns:
        rules of the ``"root"`` state, or a dict that maps names of states
        to :class:`State` objects or to lists of rules.

        Each rule is a :class:`Rule`, an :class:`Include`, or a tuple of two elements:

        -   the first is a string with a regular expression, which will be combined
            with multiline flag;

        -   the second is name of a token, or a :class:`Nested` state.

            It can also be a tuple of token names and states, one for
            every capturing group in the regular expression.

            A token name is read as scope names under ``hl[syntax=…]``,
            each ``/``-separated step nested in the one before: ``"str/esc"``
            takes the color of the scope ``esc`` inside ``str``. In a state
            that has a :attr:`~State.base_color`, the token is read under
            the base's names.
            A state given for a capturing group searches the whole code within
            the group's bounds: lookbehind sees text before the group, ``^`` matches
            only at line starts, and ``$`` matches at the group's end.
    :param base_color:
        :attr:`~State.base_color` of the ``"root"`` state, when `patterns`
        is a list of rules.
    :raises:
        :class:`ValueError` if there's no ``"root"`` state, if a state includes
        itself, if a rule refers to a state that doesn't exist, or if a token
        name or a :attr:`~State.base_color` has a ``/``-separated part that
        is not a lowercase name (a letter, then letters, digits, ``-`` or ``_``).

    """

    def __init__(
        self,
        patterns: _t.Sequence[Rule | TokenDescription]
        | _t.Mapping[str, State | _t.Sequence[Rule | TokenDescription | Include]],
        *,
        base_color: str | None = None,
    ):
        if isinstance(patterns, collections.abc.Sequence):
            states = {_ROOT_STATE: State(patterns, base_color=base_color)}
        else:
            if base_color is not None:
                raise TypeError("base_color can't be used with states")
            states = {
                name: state if isinstance(state, State) else State(state)
                for name, state in patterns.items()
            }
        if _ROOT_STATE not in states:
            raise ValueError(f"no {_ROOT_STATE!r} state")

        self._states = states
        self._rules: dict[str, list[Rule]] = {}
        for name in states:
            _check_token(name, states[name].base_color)
            rules = _flatten_rules(states, name, ())
            for rule in rules:
                highlight = rule.highlight
                items = highlight if isinstance(highlight, tuple) else (highlight,)
                for item in items:
                    if isinstance(item, str):
                        _check_token(name, item)
                targets = [item.state for item in items if isinstance(item, Nested)]
                if rule.push is not None:
                    targets.append(rule.push)
                for target in targets:
                    if target not in states:
                        raise ValueError(
                            f"state {name!r} refers to unknown state {target!r}"
                        )
            self._rules[name] = rules
        self._compiled: dict[str, _CompiledState] = {}

    @_t.override
    def _highlight_code(
        self,
        code: str,
        ctx: yuio.string.ReprContext,
        /,
        *,
        syntax: str,
    ) -> yuio.string.ColorizedString:
        context = _HighlightContext(code, ctx)
        self._highlight(context, 0, len(code))
        return context.out

    def _compile(self, name: str) -> _CompiledState:
        if (state := self._compiled.get(name)) is None:
            state = _compile_state(self._rules[name], self._states[name].base_color)
            self._compiled[name] = state
        return state

    def _highlight(
        self, ctx: _HighlightContext, pos: int, endpos: int, state: str = _ROOT_STATE
    ):
        stack = [state]
        while True:
            top = self._compile(stack[-1])
            for match in top.pattern.finditer(ctx.code, pos, endpos):
                start = match.start()
                ctx.append(top.base_color, pos, start)
                assert match.lastgroup
                first_group, rule, highlight = top.rules[match.lastgroup]
                self._highlight_match(
                    ctx, match, first_group, highlight, top.base_color, len(stack)
                )
                pos = match.end()
                if not rule.pop and rule.push is None:
                    continue
                changed = False
                if (pop := min(rule.pop, len(stack) - 1)) > 0:
                    del stack[-pop:]
                    changed = True
                # Pushing on an empty match could switch states forever
                # without consuming any code.
                if (
                    rule.push is not None
                    and start < pos
                    and ctx.depth + len(stack) < _MAX_DEPTH
                ):
                    stack.append(rule.push)
                    changed = True
                if changed:
                    break
            else:
                ctx.append(top.base_color, pos, endpos)
                return

    def _highlight_match(
        self,
        ctx: _HighlightContext,
        match: _tx.StrReMatch,
        first_group: int,
        highlight: TokenHighlight,
        base: str | None,
        depth: int,
    ):
        if highlight is None or isinstance(highlight, str):
            ctx.append(highlight or base, match.start(), match.end())
        elif isinstance(highlight, Nested):
            self._highlight_nested(
                ctx, highlight, match.start(), match.end(), base, depth
            )
        else:
            pos = match.start()
            last_group = min(first_group + len(highlight), match.re.groups)
            for i in range(first_group, last_group):
                group = highlight[i - first_group]
                start, end = match.span(i + 1)
                if not group or start == end or start < pos:
                    continue
                ctx.append(base, pos, start)
                if isinstance(group, str):
                    ctx.append(group, start, end)
                else:
                    self._highlight_nested(ctx, group, start, end, base, depth)
                pos = end
            ctx.append(base, pos, match.end())

    def _highlight_nested(
        self,
        ctx: _HighlightContext,
        nested: Nested,
        start: int,
        end: int,
        base: str | None,
        depth: int,
    ):
        if ctx.depth + depth >= _MAX_DEPTH:
            ctx.append(base, start, end)
        else:
            ctx.depth += depth
            self._highlight(ctx, start, end, nested.state)
            ctx.depth -= depth


_PY_QUOTES = {'"""': "dq3", "'''": "sq3", '"': "dq", "'": "sq"}


def _py_fstring(quote: str, raw: bool) -> State:
    rules: list[Rule | TokenDescription | Include] = [
        (r"\{\{|\}\}", "str/esc"),
        Rule(r"\{", "str/esc", push="fstring_expr"),
    ]
    if raw:
        # A backslash doesn't escape anything, but a quote after it
        # doesn't end the string.
        rules.append((r"\\[^{]", None))
    else:
        rules.append(Include("escapes"))
    rules.append(Rule(re.escape(quote), "str", pop=1))
    if len(quote) == 1:
        rules.append(Rule(r"\n", "error", pop=1))
    return State(rules, base_color="str")


_PY_HIGHLIGHTER_INNER = ReSyntaxHighlighter(
    {
        "root": [
            (
                (
                    r"\b(?:and|as|assert|async|await|break|class|continue|def|del|elif|else|except"
                    r"|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise"
                    r"|return|try|while|with|yield)\b"
                ),
                "kwd",
            ),
            Rule(
                r"(?<!\w)[rR]?[fFtT][rR]?(?=[\"'])",
                "str/prefix",
                push="fstring_start",
            ),
            (
                r'([rfut]*)(""")((?:\\(?:[\s\S]|\Z)|[^\\])*?)(?:(""")|(\Z))',
                ("str/prefix", "str", Nested("string"), "str", "error"),
            ),
            (
                r"([rfut]*)(''')((?:\\(?:[\s\S]|\Z)|[^\\])*?)(?:(''')|(\Z))",
                ("str/prefix", "str", Nested("string"), "str", "error"),
            ),
            (
                r'([rfut]*)(")((?:\\.|[^\\"])*)(?:(")|(\n|$))',
                ("str/prefix", "str", Nested("string"), "str", "error"),
            ),
            (
                r"([rfut]*)(')((?:\\.|[^\\'])*)(?:(')|(\n|$))",
                ("str/prefix", "str", Nested("string"), "str", "error"),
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
        ],
        "escapes": [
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
        ],
        "string": State(
            [
                Include("escapes"),
                (
                    r"{{|}}",
                    "str/esc",
                ),
                # Fields aren't nested here, so a scan for the closing bracket
                # stops at the next opening one.
                (
                    r"\{[^{}]*\}",
                    "str/esc",
                ),
                (
                    r"%(?:\([^()]*\))?[#0\-+ ]*(?:\*|\d+)?(?:\.(?:\*|\d*))?[hlL]?.",
                    "str/esc",
                ),
            ],
            base_color="str",
        ),
        # Brackets in an f-string field are tracked, so that a `:` or `}`
        # inside them doesn't end the field.
        "open_brackets": [
            Rule(r"\(", "punct", push="paren"),
            Rule(r"\[", "punct", push="bracket"),
            Rule(r"\{", "punct", push="brace"),
        ],
        **{
            name: [
                Rule(re.escape(close), "punct", pop=1),
                Include("open_brackets"),
                Include("root"),
            ]
            for name, close in [("paren", ")"), ("bracket", "]"), ("brace", "}")]
        },
        "fstring_expr": [
            Rule(r"\}", "str/esc", pop=1),
            (r"![rsa](?=[:}])", "str/esc"),
            Rule(r":", "str/esc", push="fstring_spec"),
            Include("open_brackets"),
            Include("root"),
        ],
        # The quote picks the kind of f-string, and the prefix before it
        # tells whether it's raw.
        "fstring_start": [
            Rule(
                rf"{lookbehind}{re.escape(quote)}",
                "str",
                pop=1,
                push=f"fstring_{name}{suffix}",
            )
            for quote, name in _PY_QUOTES.items()
            for lookbehind, suffix in [
                (r"(?:(?<=[rR][fFtT])|(?<=[fFtT][rR]))", "_raw"),
                ("", ""),
            ]
        ],
        "fstring_spec": State(
            [
                Rule(r"\{", "str/esc", push="fstring_expr"),
                Rule(r"\}", "str/esc", pop=2),
            ],
            base_color="str",
        ),
        **{
            f"fstring_{name}{'_raw' if raw else ''}": _py_fstring(quote, raw)
            for quote, name in _PY_QUOTES.items()
            for raw in (False, True)
        },
    }
)


class _PyHighlighter(SyntaxHighlighter):
    @_t.override
    def highlight(
        self,
        code: str,
        ctx: yuio.string.ReprContext,
        /,
        *,
        syntax: str,
    ) -> yuio.string.ColorizedString:
        # A doctest's expected output is drawn outside `hl`, and each of its
        # blocks opens `hl` of its own.
        if not code.startswith(">>>"):
            return super().highlight(code, ctx, syntax=syntax)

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

        res = yuio.string.ColorizedString(ctx.get(yuio.theme.COLOR))
        marker = ctx.scope("hl", syntax=syntax).scope("doctest_marker")
        indent_a = yuio.string.ColorizedString(marker.get_color("start"), ">>>")
        indent_b = yuio.string.ColorizedString(marker.get_color("continue"), "...")

        for block, results in blocks:
            code = "".join(block)
            res.append_colorized_str(
                _PY_HIGHLIGHTER_INNER.highlight(code, ctx, syntax=syntax).indent(
                    indent_a, indent_b
                )
            )
            res.append_str("".join(results))

        return res

    @_t.override
    def _highlight_code(
        self,
        code: str,
        ctx: yuio.string.ReprContext,
        /,
        *,
        syntax: str,
    ) -> yuio.string.ColorizedString:
        return _PY_HIGHLIGHTER_INNER._highlight_code(code, ctx, syntax=syntax)


register_highlighter(
    ["py", "py3", "py-3", "python", "python3", "python-3", "repr"],
    _PyHighlighter(),
)


_SH_PROG = r"[\w./~](?:[\w.@/-]|\\.)+"


# The rest of a heredoc's `<<` line is still shell code; the body starts
# on the next line and ends at a line that holds only the delimiter.
def _sh_heredoc(quoted: bool) -> Rule:
    if quoted:
        delimiter = r"(?P<quote>['\"])(?P<delimiter>[A-Za-z_]\w*)(?P=quote)"
        body = "str"
    else:
        delimiter = r"(?P<delimiter>[A-Za-z_]\w*)"
        body = Nested("heredoc")
    return Rule(
        rf"(<<(?!<)(?P<dash>-)?[ \t]*{delimiter})([^\n]*)"
        r"(?:\n([\s\S]*?)(^(?(dash)\t*)(?P=delimiter)(?=\r?$)|\Z)|\Z)",
        ("kwd", *[None] * (3 if quoted else 2), Nested("root"), body, "kwd"),
    )


register_highlighter(
    ["sh", "bash", "console"],
    ReSyntaxHighlighter(
        {
            "root": [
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
                Include("expansions"),
                Include("arith_command"),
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
                    push="dq",
                ),
                _sh_heredoc(quoted=False),
                _sh_heredoc(quoted=True),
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
            ],
            "expansions": [
                Rule(
                    r"\$\(\(",
                    "kwd",
                    push="arith",
                ),
                Rule(
                    rf"(\$\()(\s*)({_SH_PROG})?",
                    ("kwd", None, "prog"),
                    push="subst",
                ),
                Rule(
                    rf"(`)(\s*)({_SH_PROG})?",
                    ("kwd", None, "prog"),
                    push="backtick",
                ),
            ],
            "arith_command": [
                Rule(
                    r"(?<![^\s;&|])\(\(",
                    "kwd",
                    push="arith",
                )
            ],
            "variables": [
                Rule(
                    r"\$\{",
                    "str/esc",
                    push="parameter",
                ),
                (
                    r"\$(?:\w+|[@*#?$!0-9-])",
                    "str/esc",
                ),
            ],
            "dq": State(
                [
                    (r'\\[\\"$`\n]', "str/esc"),
                    Include("expansions"),
                    Include("variables"),
                    Rule(r'"', "str", pop=1),
                ],
                base_color="str",
            ),
            "parameter": State(
                [
                    Rule(r"\}", "str/esc", pop=1),
                    Rule(r"(?=\n)", pop=1),
                    Include("expansions"),
                    Include("variables"),
                ],
                base_color="str/esc",
            ),
            # Arithmetic has no strings, comments or redirections,
            # so `<<` here is a shift.
            "arith": [
                Rule(r"\)\)", "kwd", pop=1),
                Rule(r"\(", "punct", push="arith_paren"),
                Include("expansions"),
            ],
            "arith_paren": [
                Rule(r"\)", "punct", pop=1),
                Rule(r"\(", "punct", push="arith_paren"),
                Include("expansions"),
            ],
            "subst": [
                Rule(r"\)", "kwd", pop=1),
                Include("arith_command"),
                Rule(r"\(", "punct", push="paren"),
                Include("root"),
            ],
            "paren": [
                Rule(r"\)", "punct", pop=1),
                Include("arith_command"),
                Rule(r"\(", "punct", push="paren"),
                Include("root"),
            ],
            "backtick": [
                Rule(r"`", "kwd", pop=1),
                Include("root"),
            ],
            "heredoc": State(
                [Include("expansions"), Include("variables")],
                base_color="str",
            ),
        }
    ),
)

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

register_highlighter(
    ["json"],
    ReSyntaxHighlighter(
        {
            "root": [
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
                    ("str", Nested("string"), "str"),
                ),
                (
                    r"[{}\[\],:]",
                    "punct",
                ),
            ],
            "string": State(
                [
                    (
                        r'\\([\\/"bfnrt]|u[0-9a-fA-F]{4})',
                        "str/esc",
                    )
                ],
                base_color="str",
            ),
        }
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
        r"|(?<=\S)\#))*"
    )


_YAML_BLOCK_PLAIN = _yaml_plain("")
_YAML_FLOW_PLAIN = _yaml_plain(r",\[\]{}")
_YAML_QUOTED_KEY = r"(?:\"(?:\\.|[^\\\"\n])*\"|'(?:''|[^'\n])*')"

_YAML_BLOCK_HEADER = re.compile(
    r"( *)(?:---[ \t]+)?(?:[-?:][ \t]+)*"
    rf"(?:(?:{_YAML_BLOCK_PLAIN}|{_YAML_QUOTED_KEY})[ \t]*:[ \t]+)?"
    r"(?:[!&]\S*[ \t]+)*[|>][-+0-9]*(?:[ \t]+\#.*)?[ \t]*\r?$",
    re.MULTILINE,
)


def _yaml_node_patterns(plain: str, end: str) -> list[Rule | TokenDescription]:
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
            r'(")((?:\\(?:[\s\S]|\Z)|[^\\"])*)(?:(")|\Z)',
            ("str", Nested("dq_string"), "str"),
        ),
        (
            r"(')((?:''|[^'])*)(')",
            ("str", Nested("sq_string"), "str"),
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
            # Without an end check, a scalar that stops at a character `end`
            # doesn't accept, such as a no-break space, is consumed once instead
            # of rescanned from every word in it.
            rf"{start}{plain}",
            "str",
        ),
    ]


_YAML_HIGHLIGHTER = ReSyntaxHighlighter(
    {
        "root": [
            (
                r"^(?:---|\.\.\.)(?=[ \t]|\r?$)",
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
                r"^([ \t]*)((?:[-?:][ \t]+)*[-?:])(?=[ \t]|\r?$)",
                (None, "punct"),
            ),
            Rule(
                rf"{_YAML_SCALAR_START}[\[{{]",
                "punct",
                push="flow",
            ),
            *_yaml_node_patterns(_YAML_BLOCK_PLAIN, _YAML_BLOCK_SCALAR_END),
            (
                r"[{}\[\],]",
                "punct",
            ),
        ],
        "flow": [
            (
                r"(?<!\S)\#.*$",
                "comment",
            ),
            Rule(
                r"[\[{]",
                "punct",
                push="flow",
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
        "dq_string": State(
            [
                (
                    (
                        r"\\(?:[0abtnvfre \"/\\N_LP\t]|x[0-9a-fA-F]{2}"
                        r"|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|(?=\r?\n))"
                    ),
                    "str/esc",
                )
            ],
            base_color="str",
        ),
        "sq_string": State(
            [
                (
                    r"''",
                    "str/esc",
                )
            ],
            base_color="str",
        ),
    }
)


class _YamlHighlighter(SyntaxHighlighter):
    @_t.override
    def _highlight_code(
        self,
        code: str,
        ctx: yuio.string.ReprContext,
        /,
        *,
        syntax: str,
    ) -> yuio.string.ColorizedString:
        context = _HighlightContext(code, ctx)

        # Block scalar content is indented deeper than its header, and its first
        # non-blank line sets the indentation for the rest of it.
        header_indent: int | None = None
        content_indent: int | None = None
        segment_start = pos = 0
        while pos < len(code):
            end = code.find("\n", pos) + 1 or len(code)
            if header_indent is not None:
                line = code[pos:end]
                if line.strip():
                    indent = len(line) - len(line.lstrip(" "))
                    if content_indent is None and indent > header_indent:
                        content_indent = indent
                    elif content_indent is None or indent < content_indent:
                        context.append("str", segment_start, pos)
                        segment_start = pos
                        header_indent = content_indent = None
            if header_indent is None and (
                match := _YAML_BLOCK_HEADER.match(code, pos, end)
            ):
                _YAML_HIGHLIGHTER._highlight(context, segment_start, end)
                segment_start = end
                header_indent = len(match[1])
            pos = end

        if header_indent is None:
            _YAML_HIGHLIGHTER._highlight(context, segment_start, len(code))
        else:
            context.append("str", segment_start, len(code))
        return context.out


register_highlighter(["yaml", "yml"], _YamlHighlighter())

_TOML_SIMPLE_KEY = r"(?:[A-Za-z0-9_-]+|\"(?:\\.|[^\\\"\n])*\"|'[^'\n]*')"
_TOML_KEY = rf"{_TOML_SIMPLE_KEY}(?:[ \t]*\.[ \t]*{_TOML_SIMPLE_KEY})*"

register_highlighter(
    ["toml"],
    ReSyntaxHighlighter(
        {
            "root": [
                (
                    (
                        rf"^([ \t]*)(\[\[?)([ \t]*{_TOML_KEY}[ \t]*)(\]\]?)"
                        r"(?=[ \t]*(?:\#|\r?$))"
                    ),
                    (None, "punct", Nested("key"), "punct"),
                ),
                Include("values"),
            ],
            # Inside an array, a line that looks like a table header
            # is a nested array.
            "array": [
                Rule(r"\]", "punct", pop=1),
                Include("values"),
            ],
            "values": [
                (
                    r"\#.*$",
                    "comment",
                ),
                (
                    rf"(?:^|(?<=[{{,]))([ \t]*)({_TOML_KEY})([ \t]*)(=)",
                    (None, Nested("key"), None, "punct"),
                ),
                (
                    r'(""")((?:\\(?:[\s\S]|\Z)|[^\\])*?)(?:(""")|\Z)',
                    ("str", Nested("string"), "str"),
                ),
                (
                    r"'''[\s\S]*?(?:'''|\Z)",
                    "str",
                ),
                (
                    r'(")((?:\\.|\\$|[^\\"\n])*)(?:(")|$)',
                    ("str", Nested("string"), "str"),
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
                Rule(
                    r"\[",
                    "punct",
                    push="array",
                ),
                (
                    r"[{}\],=]",
                    "punct",
                ),
            ],
            "key": State(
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
            ),
            "string": State(
                [
                    (
                        (
                            r'\\(?:[btnfr"\\]|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}'
                            r"|(?=[ \t]*\r?\n))"
                        ),
                        "str/esc",
                    )
                ],
                base_color="str",
            ),
        },
    ),
)


class _TbHighlighter(SyntaxHighlighter):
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

    @_t.override
    def _highlight_code(
        self,
        code: str,
        ctx: yuio.string.ReprContext,
        /,
        *,
        syntax: str,
    ) -> yuio.string.ColorizedString:
        py_highlighter, py_highlighter_syntax_name = get_highlighter("py")

        res = yuio.string.ColorizedString()

        PLAIN_TEXT, STACK, MESSAGE = 1, 2, 3
        state = PLAIN_TEXT
        stack_indent = ""
        message_indent = ""
        origin = "usr"

        with ctx.scope("traceback"):
            heading_color = ctx.get_color("heading")
            message_color = ctx.get_color("message")

            for line in code.splitlines(keepends=True):
                if state is STACK:
                    if line.startswith(stack_indent):
                        # We're still in the stack.
                        if match := self._TB_LINE_FILE.match(line):
                            file, line, loc = match.group("file", "line", "loc")

                            origin = (
                                "lib"
                                if self._SITE_PACKAGES.search(file)
                                or self._LIB_PYTHON.search(file)
                                else "usr"
                            )

                            res += yuio.color.Color.NONE
                            res += stack_indent
                            with ctx.scope("frame", origin=origin):
                                file_color = ctx.get(yuio.theme.COLOR)
                                res += file_color
                                res += "File "
                                res += ctx.get_color("path")
                                res += file
                                res += file_color
                                res += ", line "
                                res += ctx.get_color("lineno")
                                res += line
                                res += file_color

                                if loc:
                                    res += ", in "
                                    res += ctx.get_color("func")
                                    res += loc
                                    res += file_color

                            res += "\n"
                        elif match := self._TB_LINE_HIGHLIGHT.match(line):
                            res += yuio.color.Color.NONE
                            res += stack_indent
                            res += ctx.scope("frame", origin=origin).get_color("error")
                            res += line[len(stack_indent) :]
                        else:
                            res += yuio.color.Color.NONE
                            res += stack_indent
                            with ctx.scope("frame", origin=origin):
                                res += py_highlighter.highlight(
                                    line[len(stack_indent) :],
                                    ctx,
                                    syntax=py_highlighter_syntax_name,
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
