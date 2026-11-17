import re
import time

import pytest

import yuio.hl
import yuio.string
from yuio.color import Color


def serialize_colorized_string(code: str, s: yuio.string.ColorizedString):
    result = "".join(map(str, s))
    return f"{code}\n\n----------\n\n{result}\n"


def labeled(
    result: yuio.string.ColorizedString, labels: dict[str, Color]
) -> list[tuple[str | None, str]]:
    """
    Text runs of `result` keyed by the label whose color they have; `None` for any
    other color. Adjacent runs with the same label are merged.

    """

    names = {str(color): label for label, color in labels.items()}
    runs: list[tuple[str | None, str]] = []
    label = None
    for part in result:
        if isinstance(part, Color):
            label = names.get(str(part))
        elif isinstance(part, str) and part:
            if runs and runs[-1][0] == label:
                runs[-1] = (label, runs[-1][1] + part)
            else:
                runs.append((label, part))
    return runs


@pytest.fixture(autouse=True)
def setup_hl_colors(theme):
    """Setup theme colors for syntax highlighting tests."""
    # Python highlighter colors
    theme.set_color("hl/kwd:py", Color.FORE_RED)
    theme.set_color("hl/str:py", Color.FORE_GREEN)
    theme.set_color("hl/str/prefix:py", Color.FORE_GREEN)
    theme.set_color("hl/str/esc:py", Color.FORE_BLUE)
    theme.set_color("hl/lit/num/dec:py", Color.FORE_YELLOW)
    theme.set_color("hl/lit/num/hex:py", Color.FORE_YELLOW)
    theme.set_color("hl/lit/num/oct:py", Color.FORE_YELLOW)
    theme.set_color("hl/lit/num/bin:py", Color.FORE_YELLOW)
    theme.set_color("hl/lit/builtin:py", Color.FORE_CYAN)
    theme.set_color("hl/type/builtin:py", Color.FORE_MAGENTA)
    theme.set_color("hl/type/user:py", Color.FORE_MAGENTA)
    theme.set_color("hl/punct:py", Color.FORE_WHITE)
    theme.set_color("hl/comment:py", Color.FORE_BLACK)
    theme.set_color("hl/error:py", Color.FORE_RED | Color.STYLE_BOLD)

    # Bash highlighter colors
    theme.set_color("hl/kwd:sh", Color.FORE_RED)
    theme.set_color("hl/prog:sh", Color.FORE_CYAN)
    theme.set_color("hl/str:sh", Color.FORE_GREEN)
    theme.set_color("hl/str/esc:sh", Color.FORE_BLUE)
    theme.set_color("hl/flag:sh", Color.FORE_YELLOW)
    theme.set_color("hl/punct:sh", Color.FORE_WHITE)
    theme.set_color("hl/comment:sh", Color.FORE_BLACK)

    # JSON highlighter colors
    theme.set_color("hl/lit/builtin:json", Color.FORE_CYAN)
    theme.set_color("hl/lit/num/dec:json", Color.FORE_YELLOW)
    theme.set_color("hl/str:json", Color.FORE_GREEN)
    theme.set_color("hl/str/esc:json", Color.FORE_BLUE)
    theme.set_color("hl/punct:json", Color.FORE_WHITE)

    # YAML and TOML highlighter colors
    for syntax in ("yaml", "toml"):
        theme.set_color(f"hl/key:{syntax}", Color.FORE_MAGENTA)
        theme.set_color(f"hl/str:{syntax}", Color.FORE_GREEN)
        theme.set_color(f"hl/str/esc:{syntax}", Color.FORE_BLUE)
        theme.set_color(f"hl/lit:{syntax}", Color.FORE_YELLOW)
        theme.set_color(f"hl/lit/builtin:{syntax}", Color.FORE_CYAN)
        theme.set_color(f"hl/lit/date:{syntax}", Color.STYLE_BOLD)
        theme.set_color(f"hl/punct:{syntax}", Color.FORE_WHITE)
        theme.set_color(f"hl/comment:{syntax}", Color.FORE_BLACK)
    theme.set_color("hl/meta:yaml", Color.FORE_RED)
    theme.set_color("hl/type:yaml", Color.FORE_CYAN | Color.STYLE_BOLD)
    theme.set_color("hl/anchor:yaml", Color.FORE_RED | Color.STYLE_BOLD)

    # Diff highlighter colors
    theme.set_color("hl/meta:diff", Color.FORE_CYAN)
    theme.set_color("hl/added:diff", Color.FORE_GREEN)
    theme.set_color("hl/removed:diff", Color.FORE_RED)

    # Traceback highlighter colors
    theme.set_color("tb/heading", Color.FORE_RED)
    theme.set_color("tb/message", Color.FORE_RED)
    theme.set_color("tb/frame/usr/file", Color.FORE_WHITE)
    theme.set_color("tb/frame/usr/file/path", Color.FORE_CYAN)
    theme.set_color("tb/frame/usr/file/line", Color.FORE_YELLOW)
    theme.set_color("tb/frame/usr/file/module", Color.FORE_MAGENTA)
    theme.set_color("tb/frame/usr/code", Color.FORE_WHITE)
    theme.set_color("tb/frame/usr/highlight", Color.FORE_RED)
    theme.set_color("tb/frame/lib/file", Color.FORE_BLACK)
    theme.set_color("tb/frame/lib/file/path", Color.FORE_BLACK)
    theme.set_color("tb/frame/lib/file/line", Color.FORE_BLACK)
    theme.set_color("tb/frame/lib/file/module", Color.FORE_BLACK)
    theme.set_color("tb/frame/lib/code", Color.FORE_BLACK)
    theme.set_color("tb/frame/lib/highlight", Color.FORE_BLACK)


class TestGetHighlighter:
    def test_get_python_highlighter(self):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        assert isinstance(highlighter, yuio.hl._PyHighlighter)
        assert syntax == "py"

    def test_get_unknown_highlighter_returns_dummy(self):
        with pytest.warns(
            yuio.YuioWarning, match="no highlighter registered for syntax"
        ):
            highlighter, syntax = yuio.hl.get_highlighter("unknown-language")
        assert isinstance(highlighter, yuio.hl._DummySyntaxHighlighter)
        assert syntax == "unknown-language"

    def test_get_highlighter_empty_syntax_does_not_warn(self):
        import warnings

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            highlighter, _ = yuio.hl.get_highlighter("")
        assert isinstance(highlighter, yuio.hl._DummySyntaxHighlighter)

    @pytest.mark.parametrize(
        ("name", "expected_syntax"),
        [
            ("py", "py"),
            ("py3", "py"),
            ("python", "py"),
            ("python3", "py"),
            ("python-3", "py"),
            ("repr", "py"),
        ],
    )
    def test_python_highlighter_variations(self, name, expected_syntax):
        highlighter, syntax = yuio.hl.get_highlighter(name)
        assert isinstance(highlighter, yuio.hl._PyHighlighter)
        assert syntax == expected_syntax

    @pytest.mark.parametrize(
        ("name", "expected_syntax"),
        [
            ("bash", "sh"),
            ("sh", "sh"),
        ],
    )
    def test_bash_highlighter_variations(self, name, expected_syntax):
        highlighter, syntax = yuio.hl.get_highlighter(name)
        assert isinstance(highlighter, yuio.hl.ReSyntaxHighlighter)
        assert syntax == expected_syntax

    @pytest.mark.parametrize(
        ("name", "expected_syntax"),
        [
            ("tb", "tb"),
            ("traceback", "tb"),
            ("python-traceback", "tb"),
        ],
    )
    def test_traceback_highlighter_variations(self, name, expected_syntax):
        highlighter, syntax = yuio.hl.get_highlighter(name)
        assert isinstance(highlighter, yuio.hl._TbHighlighter)
        assert syntax == expected_syntax

    @pytest.mark.parametrize(
        ("name", "expected_syntax"),
        [
            ("yaml", "yaml"),
            ("yml", "yaml"),
            ("toml", "toml"),
        ],
    )
    def test_config_highlighter_variations(self, name, expected_syntax):
        highlighter, syntax = yuio.hl.get_highlighter(name)
        assert not isinstance(highlighter, yuio.hl._DummySyntaxHighlighter)
        assert syntax == expected_syntax

    def test_syntax_name_case_insensitive(self):
        _, s1 = yuio.hl.get_highlighter("Python")
        _, s2 = yuio.hl.get_highlighter("PYTHON")
        _, s3 = yuio.hl.get_highlighter("python")
        assert s1 == s2 == s3 == "py"

    def test_syntax_name_underscore_to_dash(self):
        _, s1 = yuio.hl.get_highlighter("python_3")
        _, s2 = yuio.hl.get_highlighter("python-3")
        assert s1 == s2 == "py"


class TestRegisterHighlighter:
    def test_register_custom_highlighter(self):
        custom = yuio.hl.ReSyntaxHighlighter([])
        yuio.hl.register_highlighter(["custom-lang"], custom)

        highlighter, syntax = yuio.hl.get_highlighter("custom-lang")
        assert highlighter is custom
        assert syntax == "custom-lang"

    def test_register_multiple_syntax_names(self):
        custom = yuio.hl.ReSyntaxHighlighter([])
        yuio.hl.register_highlighter(["custom1", "custom2", "custom3"], custom)

        h1, s1 = yuio.hl.get_highlighter("custom1")
        h2, s2 = yuio.hl.get_highlighter("custom2")
        h3, s3 = yuio.hl.get_highlighter("custom3")

        assert h1 is h2 is h3 is custom
        assert s1 == s2 == s3 == "custom1"


class TestTextHighlighter:
    def test_simple(self, theme, file_regression):
        code = "Foo bar!\nBar baz!\n"
        highlighter, syntax = yuio.hl.get_highlighter("text")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )


class TestPythonHighlighter:
    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("if True:", id="keyword_if"),
            pytest.param("def foo():", id="keyword_def"),
            pytest.param("return None", id="keyword_return_and_builtin"),
            pytest.param("import os", id="keyword_import"),
            pytest.param("class MyClass:", id="keyword_class"),
            pytest.param("async def bar():", id="keyword_async"),
            pytest.param("await func()", id="keyword_await"),
            pytest.param("for x in range(10):", id="keyword_for_and_builtin_type"),
            pytest.param("lambda x: x + 1", id="keyword_lambda"),
            pytest.param("with open() as f:", id="keyword_with_as"),
        ],
    )
    def test_keywords(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param('"hello"', id="double_quote"),
            pytest.param("'world'", id="single_quote"),
            pytest.param('"""triple"""', id="triple_double_quote"),
            pytest.param("'''triple'''", id="triple_single_quote"),
            pytest.param('"""first\nsecond"""', id="triple_double_multiline"),
            pytest.param("'''first\nsecond'''", id="triple_single_multiline"),
            pytest.param('"""first \\\nsecond"""', id="triple_line_continuation"),
            pytest.param(
                'def f():\n    """Doc.\n\n    More.\n    """\n    return 1',
                id="docstring",
            ),
            pytest.param('"""unterminated\nx = 1', id="triple_unterminated"),
            pytest.param('r"raw"', id="raw_string"),
            pytest.param('f"format"', id="f_string"),
            pytest.param('b"bytes"', id="bytes_string"),
            pytest.param('u"unicode"', id="unicode_string"),
        ],
    )
    def test_strings(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param(r'"hello\nworld"', id="newline"),
            pytest.param(r'"tab\there"', id="tab"),
            pytest.param(r'"\x41"', id="hex_escape"),
            pytest.param(r'"\101"', id="octal_escape"),
            pytest.param(r'"\u0041"', id="unicode_4"),
            pytest.param(r'"\U00000041"', id="unicode_8"),
            pytest.param(r'"\N{LATIN CAPITAL LETTER A}"', id="unicode_name"),
            pytest.param(r'"quote\"here"', id="escaped_quote"),
            pytest.param(r'"{}"', id="format_brackets"),
            pytest.param(r'"%s"', id="percent_format"),
        ],
    )
    def test_string_escapes(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("42", id="decimal"),
            pytest.param("3.14", id="float"),
            pytest.param("-10", id="negative"),
            pytest.param("1.5e10", id="scientific"),
            pytest.param("0xFF", id="hex"),
            pytest.param("0o77", id="octal"),
            pytest.param("0b101", id="binary"),
            pytest.param(".5", id="leading_dot"),
        ],
    )
    def test_numbers(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("None", id="none"),
            pytest.param("True", id="true"),
            pytest.param("False", id="false"),
        ],
    )
    def test_builtins(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("str", id="str"),
            pytest.param("int", id="int"),
            pytest.param("float", id="float"),
            pytest.param("list", id="list"),
            pytest.param("dict", id="dict"),
            pytest.param("bool", id="bool"),
        ],
    )
    def test_builtin_types(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("MyClass", id="simple"),
            pytest.param("HTTPServer", id="with_acronym"),
            pytest.param("URLParser", id="all_caps_start"),
        ],
    )
    def test_user_types(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("# comment", id="simple"),
            pytest.param("x = 1  # inline comment", id="inline"),
        ],
    )
    def test_comments(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param('f"{d["k"]} done"', id="nested_quotes"),
            pytest.param('f"{x:{width}} {y}"', id="nested_spec"),
            pytest.param('f"{{lit}} {x!r:>10}"', id="conversion_and_spec"),
            pytest.param('f"{len(xs)} items"', id="call"),
            pytest.param("f\"{ {'a': 1}['a'] }\"", id="dict_in_expr"),
            pytest.param("f'{xs[1:2]} {(y:=3)}'", id="colon_in_brackets"),
            pytest.param(r'rf"\d{x}"', id="raw"),
            pytest.param(r'rf"a\"{x}"', id="raw_escaped_quote"),
            pytest.param("f'''a\n{x}\nb'''", id="triple"),
            pytest.param('t"{x}"', id="tstring"),
            pytest.param('f"{x', id="fstring_unterminated"),
            pytest.param(">>> f\"{x}\"\n'1'\n", id="doctest"),
        ],
    )
    def test_fstrings(self, theme, code, file_regression):
        _check_highlight("python", code, theme, file_regression)

    def test_complex_code(self, theme, file_regression):
        code = (
            'def foo(x: int) -> str:\n    """Docstring."""\n    return f"result: {x}"'
        )
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_doctests(self, theme, file_regression):
        code = ">>> for i in x:\n...     print(i)\n1\n2\n3\nNone\n"
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_doctests_multiple_statements(self, theme, file_regression):
        code = ">>> for i in x:\n...     print(i)\n1\n2\n3\n>>> print('hello!')\n'hello!'\n"
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )


class TestBashHighlighter:
    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("if [ -f file ]; then echo ok; fi", id="if_statement"),
            pytest.param("for x in *; do echo $x; done", id="for_loop"),
            pytest.param("while true; do sleep 1; done", id="while_loop"),
            pytest.param("case $x in esac", id="case_statement"),
            pytest.param("[[ -f file ]]", id="double_brackets"),
        ],
    )
    def test_keywords(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("bash")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("ls -la", id="ls_with_flags"),
            pytest.param("cat file.txt", id="cat"),
            pytest.param("grep pattern", id="grep"),
            pytest.param("echo hello", id="echo"),
        ],
    )
    def test_programs(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("bash")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param('"hello world"', id="double_quotes"),
            pytest.param("'single quotes'", id="single_quotes"),
        ],
    )
    def test_strings(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("bash")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("cat file | grep pattern", id="pipe"),
            pytest.param("cmd1 && cmd2", id="and"),
            pytest.param("cmd1 || cmd2", id="or"),
        ],
    )
    def test_operators(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("bash")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param('echo "$(cat "a b") done"', id="nested_quotes"),
            pytest.param('echo "$(date)" -n', id="in_string"),
            pytest.param('echo "$HOME and ${USER}"', id="variables"),
            pytest.param("echo `date`", id="backticks"),
            pytest.param("echo $( (cd x; ls) )", id="subshell"),
            pytest.param('echo "$(ls', id="subst_unterminated"),
            pytest.param('n="$(echo ${#arr[@]})" done', id="hash_in_variable"),
            pytest.param('echo "$(curl http://x/#frag)" done', id="hash_in_url"),
            pytest.param("echo $# ${#x} a#b;# comment", id="hash_not_comment"),
            pytest.param('echo "\\"$(x)\\" \\$(y)"', id="escapes_in_string"),
        ],
    )
    def test_substitutions(self, theme, code, file_regression):
        _check_highlight("bash", code, theme, file_regression)

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param(
                "cat <<EOF | grep x\nHi $USER, $(date)\nEOF\necho done",
                id="expanding",
            ),
            pytest.param("cat <<'EOF'\nHi $USER\nEOF", id="quoted"),
            pytest.param("cat <<-EOF\n\tbody\n\tEOF\necho done", id="strip_tabs"),
            pytest.param(
                "cat <<-'EOF'\n\t$x\n\tEOF\necho done", id="quoted_strip_tabs"
            ),
            pytest.param("cat <<EOF\n\tEOF\nEOF\necho done", id="tab_before_delimiter"),
            pytest.param("cat <<EOF\nEOF is here\nNOEOF\nEOF", id="delimiter_in_body"),
            pytest.param("x=$(cat <<EOF\n$y\nEOF\n)\necho done", id="in_substitution"),
            pytest.param("cat <<EOF\nbody", id="heredoc_unterminated"),
            pytest.param("cat <<EOF", id="heredoc_without_body"),
            pytest.param('cat <<< "x"', id="herestring"),
            pytest.param("x=$(( a<<2 ))\necho hi", id="arithmetic_shift"),
            pytest.param("x=$(( a << b ))\necho hi", id="arithmetic_shift_variable"),
            pytest.param("(( x << 4 ))\necho hi", id="arithmetic_command"),
            pytest.param("(( x = a << b ))\necho hi", id="arithmetic_command_variable"),
        ],
    )
    def test_heredocs(self, theme, code, file_regression):
        _check_highlight("bash", code, theme, file_regression)

    def test_heredoc_crlf(self, theme):
        # A golden file can't keep CRLF: the line-ending hook rewrites it.
        code = "cat <<EOF\r\nbody\r\nEOF\r\necho done\r\n"
        highlighter, syntax = yuio.hl.get_highlighter("bash")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        assert labeled(
            result,
            {
                "kwd": Color.FORE_RED,
                "prog": Color.FORE_CYAN,
                "str": Color.FORE_GREEN,
            },
        ) == [
            ("prog", "cat"),
            (None, " "),
            ("kwd", "<<EOF"),
            (None, "\r\n"),
            ("str", "body\r\n"),
            ("kwd", "EOF"),
            (None, "\r\n"),
            ("prog", "echo"),
            (None, " "),
            ("kwd", "done"),
            (None, "\r\n"),
        ]

    def test_comment(self, theme, file_regression):
        code = "# This is a comment"
        highlighter, syntax = yuio.hl.get_highlighter("bash")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )


class TestJsonHighlighter:
    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("true", id="true"),
            pytest.param("false", id="false"),
            pytest.param("null", id="null"),
        ],
    )
    def test_keywords(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("json")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("42", id="integer"),
            pytest.param("3.14", id="float"),
            pytest.param("-10", id="negative"),
            pytest.param("1.5e10", id="scientific"),
            pytest.param("0", id="zero"),
        ],
    )
    def test_numbers(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("json")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param('"hello"', id="simple"),
            pytest.param(r'"with\nnewline"', id="escape_newline"),
            pytest.param(r'"with\ttab"', id="escape_tab"),
            pytest.param(r'"with\u0041unicode"', id="escape_unicode"),
            pytest.param(r'"quote\"here"', id="escape_quote"),
            pytest.param(r'"backslash\\"', id="escape_backslash"),
        ],
    )
    def test_strings_and_escapes(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("json")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_complex_json(self, theme, file_regression):
        code = '{"key": [1, 2, 3], "nested": {"value": true}}'
        highlighter, syntax = yuio.hl.get_highlighter("json")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )


def _check_highlight(syntax_name, code, theme, file_regression):
    highlighter, syntax = yuio.hl.get_highlighter(syntax_name)
    result = highlighter.highlight(code, theme=theme, syntax=syntax)
    assert str(result) == code
    file_regression.check(serialize_colorized_string(code, result), encoding="utf-8")


class TestYamlHighlighter:
    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("key: value", id="plain"),
            pytest.param('"quoted key": value', id="double_quoted"),
            pytest.param("'quoted key': value", id="single_quoted"),
            pytest.param("key with spaces: value", id="with_spaces"),
            pytest.param("key  : value", id="space_before_colon"),
            pytest.param("a:b: value", id="colon_inside"),
            pytest.param("key:", id="no_value"),
            pytest.param("<<: *base", id="merge"),
            pytest.param("- name: foo\n  value: bar", id="in_sequence"),
            pytest.param("parent:\n  child:\n    leaf: 1", id="nested"),
            pytest.param("url: http://example.com:8080", id="colon_in_value"),
            pytest.param("key:value", id="no_space_after_colon"),
        ],
    )
    def test_yaml_keys(self, theme, code, file_regression):
        _check_highlight("yaml", code, theme, file_regression)

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("key: true", id="true"),
            pytest.param("key: False", id="false"),
            pytest.param("key: yes", id="yes"),
            pytest.param("key: null", id="null"),
            pytest.param("key: ~", id="tilde"),
            pytest.param("key: 42", id="int"),
            pytest.param("key: -1.5e3", id="float"),
            pytest.param("key: 1_000", id="underscores"),
            pytest.param("key: 0x1F", id="hex"),
            pytest.param("key: 0o17", id="octal"),
            pytest.param("key: 0b101", id="binary"),
            pytest.param("key: .inf", id="inf"),
            pytest.param("key: -.Inf", id="negative_inf"),
            pytest.param("key: .nan", id="nan"),
            pytest.param("key: 2001-12-14", id="date"),
            pytest.param("key: 2001-12-14T21:59:43.10-05:00", id="timestamp"),
            pytest.param("key: 42 # comment", id="literal_before_comment"),
            pytest.param("key: 1.5 GB", id="number_prefix_is_string"),
            pytest.param("key: trueish", id="literal_prefix_is_string"),
            pytest.param("key: hello world", id="plain_string"),
            pytest.param("key: foo#bar", id="hash_inside_string"),
            pytest.param("key: foo # comment", id="string_before_comment"),
            pytest.param("key: see [docs]", id="string_before_bracket"),
            pytest.param("key: a, b", id="comma_inside_string"),
            pytest.param("key: 1, 2", id="number_list_is_string"),
            pytest.param(
                "key: ${{ github.workflow }}-${{ github.ref }}",
                id="braces_inside_string",
            ),
            pytest.param(
                "key: ${{ !startsWith(github.ref, 'refs/tags/') }}",
                id="tag_like_inside_string",
            ),
            pytest.param("key: a &b *c", id="anchor_like_inside_string"),
            pytest.param("- 1\n- two\n- null", id="sequence"),
        ],
    )
    def test_yaml_scalars(self, theme, code, file_regression):
        _check_highlight("yaml", code, theme, file_regression)

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param(r'key: "a\tb\u00e9\"c"', id="double_quoted_escapes"),
            pytest.param("key: 'it''s'", id="single_quoted_escape"),
            pytest.param("key: 'a\\tb'", id="single_quoted_backslash"),
            pytest.param('key: "first\n  second"', id="double_quoted_multiline"),
            pytest.param('key: "# not a comment"', id="hash_in_quotes"),
            pytest.param('key: "a: b"', id="colon_in_quotes"),
        ],
    )
    def test_yaml_strings(self, theme, code, file_regression):
        _check_highlight("yaml", code, theme, file_regression)

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param(
                'script: |\n  echo "a: b"\n  # not a comment\nnext: 1',
                id="literal",
            ),
            pytest.param("text: >-\n  first\n\n  second\nnext: 1", id="folded"),
            pytest.param("text: |+ # comment\n  body\nnext: 1", id="with_comment"),
            pytest.param(
                "steps:\n  - run: |\n      echo hi\n    shell: bash",
                id="in_sequence_item",
            ),
            pytest.param("- |\n  body\n- next", id="sequence_entry"),
            pytest.param("empty: |\nnext: 1", id="empty"),
            pytest.param("key: !!str |\n  body", id="with_tag"),
            pytest.param("key: |\n    deeper\n  less: 1", id="ends_at_dedent"),
            pytest.param("key: 'a |'\nnext: 1", id="not_a_header"),
        ],
    )
    def test_yaml_block_scalars(self, theme, code, file_regression):
        _check_highlight("yaml", code, theme, file_regression)

    def test_yaml_block_scalar_crlf(self, theme):
        # A golden file can't keep CRLF: the line-ending hook rewrites it.
        code = "script: |\r\n  echo a\r\n\r\n  echo b\r\nnext: 1\r\n"
        highlighter, syntax = yuio.hl.get_highlighter("yaml")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        assert labeled(
            result,
            {
                "key": Color.FORE_MAGENTA,
                "str": Color.FORE_GREEN,
                "punct": Color.FORE_WHITE,
                "num": Color.FORE_YELLOW,
            },
        ) == [
            ("key", "script"),
            ("punct", ":"),
            (None, " "),
            ("punct", "|"),
            (None, "\r\n"),
            ("str", "  echo a\r\n\r\n  echo b\r\n"),
            ("key", "next"),
            ("punct", ":"),
            (None, " "),
            ("num", "1"),
            (None, "\r\n"),
        ]

    def test_yaml_markers_crlf(self, theme):
        # A golden file can't keep CRLF: the line-ending hook rewrites it.
        code = '---\r\n-\r\n  a: "x\\\r\n  y"\r\n...\r\n'
        highlighter, syntax = yuio.hl.get_highlighter("yaml")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        assert labeled(
            result,
            {
                "meta": Color.FORE_RED,
                "key": Color.FORE_MAGENTA,
                "str": Color.FORE_GREEN,
                "esc": Color.FORE_BLUE,
                "punct": Color.FORE_WHITE,
            },
        ) == [
            ("meta", "---"),
            (None, "\r\n"),
            ("punct", "-"),
            (None, "\r\n  "),
            ("key", "a"),
            ("punct", ":"),
            (None, " "),
            ("str", '"x'),
            ("esc", "\\"),
            ("str", '\r\n  y"'),
            (None, "\r\n"),
            ("meta", "..."),
            (None, "\r\n"),
        ]

    def test_yaml_default_color(self, theme):
        code = "key: |\n  body\nk2: v"
        highlighter, syntax = yuio.hl.get_highlighter("yaml")
        result = highlighter.highlight(
            code, theme=theme, syntax=syntax, default_color=Color.STYLE_BOLD
        )
        assert labeled(
            result,
            {
                "key": Color.FORE_MAGENTA | Color.STYLE_BOLD,
                "str": Color.FORE_GREEN | Color.STYLE_BOLD,
                "punct": Color.FORE_WHITE | Color.STYLE_BOLD,
                "text": Color.STYLE_BOLD,
            },
        ) == [
            ("key", "key"),
            ("punct", ":"),
            ("text", " "),
            ("punct", "|"),
            ("text", "\n"),
            ("str", "  body\n"),
            ("key", "k2"),
            ("punct", ":"),
            ("text", " "),
            ("str", "v"),
        ]

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("{a: 1, b: [x, 'y']}", id="flow"),
            pytest.param('{"a":1}', id="flow_json"),
            pytest.param("key: {a: [1, {b: c}], d: 'x'}", id="flow_nested"),
            pytest.param("key: [a,  # comment\n  b\n]", id="flow_multiline"),
            pytest.param('key: [don\'t, "a, b"]', id="flow_quotes"),
            pytest.param("- [a, b]\n- c, d", id="flow_in_sequence"),
            pytest.param("key: [a, b", id="flow_unterminated"),
            pytest.param("key: [[[[[a]]]], b]  # c", id="flow_deep"),
            pytest.param("{a: {b: {c: {d: {e: 1}}}}}", id="flow_deep_mapping"),
            pytest.param("base: &base\n  a: 1\nderived: *base", id="anchors"),
            pytest.param("key: !!str 123", id="tag"),
            pytest.param("key: !custom value", id="custom_tag"),
            pytest.param("- - nested\n  - seq", id="nested_sequence"),
            pytest.param("? complex\n: value", id="explicit_key"),
            pytest.param("# comment\nkey: value  # trailing", id="comments"),
            pytest.param("%YAML 1.2\n---\nkey: value\n...", id="document"),
            pytest.param("--- text", id="document_scalar"),
        ],
    )
    def test_yaml_structure(self, theme, code, file_regression):
        _check_highlight("yaml", code, theme, file_regression)

    def test_yaml_complex(self, theme, file_regression):
        code = """\
# Application config.
app:
  name: "My App"
  debug: false
  workers: 4
  tags: [web, 'api']
  db: &db
    host: localhost
    port: 5432
  replica: *db
  script: |
    echo "starting: $NAME"
    # still script
  timeout: 1.5
"""
        _check_highlight("yaml", code, theme, file_regression)


class TestTomlHighlighter:
    @pytest.mark.parametrize(
        "code",
        [
            pytest.param('key = "value"', id="bare"),
            pytest.param("bare-key_1 = 1", id="bare_with_dashes"),
            pytest.param('"quoted key" = 1', id="double_quoted"),
            pytest.param("'quoted key' = 1", id="single_quoted"),
            pytest.param("a.b.c = 1", id="dotted"),
            pytest.param('a . "b.c" = 1', id="dotted_quoted"),
            pytest.param("1234 = 1", id="digits"),
            pytest.param("  indented = 1", id="indented"),
        ],
    )
    def test_toml_keys(self, theme, code, file_regression):
        _check_highlight("toml", code, theme, file_regression)

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("[table]", id="table"),
            pytest.param("[[array]]", id="array_of_tables"),
            pytest.param('[a."b.c".d]', id="dotted_quoted"),
            pytest.param("[ a . b ]  # comment", id="spaced_with_comment"),
        ],
    )
    def test_toml_tables(self, theme, code, file_regression):
        _check_highlight("toml", code, theme, file_regression)

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param(r'key = "a\tb\u00E9\"c"', id="basic_escapes"),
            pytest.param(r"key = 'C:\path\n'", id="literal"),
            pytest.param('key = """\nfirst \\\n  second"""', id="multiline_basic"),
            pytest.param("key = '''\nraw \\n\n'''", id="multiline_literal"),
            pytest.param('key = "# not a comment"', id="hash_in_string"),
            pytest.param('key = "a = b"', id="equals_in_string"),
        ],
    )
    def test_toml_strings(self, theme, code, file_regression):
        _check_highlight("toml", code, theme, file_regression)

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("key = true", id="true"),
            pytest.param("key = false", id="false"),
            pytest.param("key = +99", id="positive"),
            pytest.param("key = -17", id="negative"),
            pytest.param("key = 1_000", id="underscores"),
            pytest.param("key = 3.14", id="float"),
            pytest.param("key = 6.626e-34", id="exponent"),
            pytest.param("key = 0xDEAD_BEEF", id="hex"),
            pytest.param("key = 0o755", id="octal"),
            pytest.param("key = 0b1101", id="binary"),
            pytest.param("key = inf", id="inf"),
            pytest.param("key = -inf", id="negative_inf"),
            pytest.param("key = nan", id="nan"),
            pytest.param("key = 1979-05-27T07:32:00Z", id="datetime"),
            pytest.param("key = 1979-05-27 07:32:00.999-07:00", id="datetime_space"),
            pytest.param("key = 1979-05-27", id="date"),
            pytest.param("key = 07:32:00", id="time"),
        ],
    )
    def test_toml_values(self, theme, code, file_regression):
        _check_highlight("toml", code, theme, file_regression)

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("ports = [8000, 8001]", id="array"),
            pytest.param("point = { x = 1, y = 2 }", id="inline_table"),
            pytest.param("ports = [\n  8000,\n  8001,\n]", id="multiline_array"),
            pytest.param("m = [\n  [1],\n  [2]\n]\n[table]", id="nested_arrays"),
            pytest.param("# comment\nkey = 1  # trailing", id="comments"),
        ],
    )
    def test_toml_structure(self, theme, code, file_regression):
        _check_highlight("toml", code, theme, file_regression)

    def test_toml_complex(self, theme, file_regression):
        code = """\
# Application config.
title = "My App"

[server]
host = "localhost"
port = 8080
enabled = true
started = 1979-05-27T07:32:00Z

[server.limits]
timeout = 1.5
paths = ['/tmp', "/var/tmp"]
owner = { name = "root", uid = 0 }

[[users]]
name = "admin"
"""
        _check_highlight("toml", code, theme, file_regression)

    def test_toml_crlf(self, theme):
        # A golden file can't keep CRLF: the line-ending hook rewrites it.
        code = '[package]\r\nname = """a\\\r\n  b"""\r\n'
        highlighter, syntax = yuio.hl.get_highlighter("toml")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        assert labeled(
            result,
            {
                "key": Color.FORE_MAGENTA,
                "str": Color.FORE_GREEN,
                "esc": Color.FORE_BLUE,
                "punct": Color.FORE_WHITE,
            },
        ) == [
            ("punct", "["),
            ("key", "package"),
            ("punct", "]"),
            (None, "\r\n"),
            ("key", "name"),
            (None, " "),
            ("punct", "="),
            (None, " "),
            ("str", '"""a'),
            ("esc", "\\"),
            ("str", '\r\n  b"""'),
            (None, "\r\n"),
        ]


class TestDiffHighlighter:
    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("--- a/file.py", id="old_file"),
            pytest.param("+++ b/file.py", id="new_file"),
            pytest.param("@@ -1,3 +1,3 @@", id="hunk_header"),
        ],
    )
    def test_metadata(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("diff")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "code",
        [
            pytest.param("+added line", id="added"),
            pytest.param("-removed line", id="removed"),
            pytest.param(" context line", id="context"),
        ],
    )
    def test_lines(self, theme, code, file_regression):
        highlighter, syntax = yuio.hl.get_highlighter("diff")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )


class TestTracebackHighlighter:
    def test_heading(self, theme, file_regression):
        code = "Traceback (most recent call last):"
        highlighter, syntax = yuio.hl.get_highlighter("traceback")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_exception_group_heading(self, theme, file_regression):
        code = "Exception Group Traceback (most recent call last):"
        highlighter, syntax = yuio.hl.get_highlighter("traceback")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_file_line(self, theme, file_regression):
        code = 'Traceback (most recent call last):\n  File "test.py", line 10, in foo'
        highlighter, syntax = yuio.hl.get_highlighter("traceback")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_error_message(self, theme, file_regression):
        code = "ValueError: invalid value"
        highlighter, syntax = yuio.hl.get_highlighter("traceback")
        result = highlighter.highlight(code, theme=theme, syntax=syntax)
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_full_traceback(self, theme, file_regression):
        tb = """Traceback (most recent call last):
  File "test.py", line 10, in foo
    x = 1 / 0
        ~~^~~
ZeroDivisionError: division by zero"""
        highlighter, syntax = yuio.hl.get_highlighter("traceback")
        result = highlighter.highlight(tb, theme=theme, syntax=syntax)
        file_regression.check(serialize_colorized_string(tb, result), encoding="utf-8")

    def test_library_frames(self, theme, file_regression):
        tb = """Traceback (most recent call last):
  File "/lib/site-packages/module.py", line 10, in foo
    x = 1
ValueError: error"""
        highlighter, syntax = yuio.hl.get_highlighter("traceback")
        result = highlighter.highlight(tb, theme=theme, syntax=syntax)
        file_regression.check(serialize_colorized_string(tb, result), encoding="utf-8")

    def test_fstring_in_traceback_frame(self, theme, file_regression):
        tb = """Traceback (most recent call last):
  File "/lib/site-packages/module.py", line 10, in foo
    print(f"{x}")
ValueError: error"""
        highlighter, syntax = yuio.hl.get_highlighter("traceback")
        result = highlighter.highlight(tb, theme=theme, syntax=syntax)
        file_regression.check(serialize_colorized_string(tb, result), encoding="utf-8")

    def test_traceback_stack(self, theme, file_regression):
        tb = """Traceback (most recent call last):
  File "test.py", line 10, in foo
    x = 1 / 0
        ~~^~~
ZeroDivisionError: division by zero

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "test2.py", line 4, in bar
    assert False
           ^^^^^
AssertionError"""
        highlighter, syntax = yuio.hl.get_highlighter("traceback")
        result = highlighter.highlight(tb, theme=theme, syntax=syntax)
        file_regression.check(serialize_colorized_string(tb, result), encoding="utf-8")


class TestHighlightEngine:
    LABELS = {"x": Color.FORE_GREEN, "outer": Color.FORE_RED}

    @pytest.fixture(autouse=True)
    def setup_labels(self, theme):
        for label, color in self.LABELS.items():
            theme.set_color(f"hl/{label}:test", color)

    def run(self, states, code, theme):
        highlighter = yuio.hl.ReSyntaxHighlighter(states)
        result = highlighter.highlight(code, theme=theme, syntax="test")
        assert str(result) == code
        return labeled(result, self.LABELS)

    def test_group_state_sees_left_context(self, theme):
        states = {
            "root": [(r"(\[)(.*?)(\])", (None, yuio.hl.Nested("inner"), None))],
            "inner": [(r"(?<=\[)x", "x")],
        }
        assert self.run(states, "[x x]", theme) == [
            (None, "["),
            ("x", "x"),
            (None, " x]"),
        ]

    def test_group_state_does_not_inherit_base_color(self, theme):
        states = {
            "root": yuio.hl.State(
                [(r"(\()(.*?)(\))", (None, yuio.hl.Nested("inner"), None))],
                base_color="outer",
            ),
            "inner": [(r"x", "x")],
        }
        assert self.run(states, "a(x y)b", theme) == [
            ("outer", "a("),
            ("x", "x"),
            (None, " y"),
            ("outer", ")b"),
        ]

    def test_group_state_caret_needs_line_start(self, theme):
        states = {
            "root": [(r"(\()(.*?)(\))", (None, yuio.hl.Nested("inner"), None))],
            "inner": [(r"^x", "x")],
        }
        assert self.run(states, "a(x)", theme) == [(None, "a(x)")]

    def test_whole_match_state(self, theme):
        states = {
            "root": [(r"\(.*?\)", yuio.hl.Nested("inner"))],
            "inner": [(r"x", "x")],
        }
        assert self.run(states, "x(x)", theme) == [
            (None, "x("),
            ("x", "x"),
            (None, ")"),
        ]

    def test_empty_state(self, theme):
        assert self.run([], "x\ny", theme) == [(None, "x\ny")]


class TestHighlightStates:
    LABELS = {"a": Color.FORE_RED, "b": Color.FORE_GREEN}

    @pytest.fixture(autouse=True)
    def setup_labels(self, theme):
        for label, color in self.LABELS.items():
            theme.set_color(f"hl/{label}:test", color)
        theme.set_color("hl/bold:test", Color.STYLE_BOLD)

    def run(self, states, code, theme):
        highlighter = yuio.hl.ReSyntaxHighlighter(states)
        result = highlighter.highlight(code, theme=theme, syntax="test")
        assert str(result) == code
        return labeled(
            result, {**self.LABELS, "bold_b": Color.FORE_GREEN | Color.STYLE_BOLD}
        )

    def test_list_is_root_state(self, theme):
        highlighter = yuio.hl.ReSyntaxHighlighter([(r"x", "b")], base_color="bold")
        result = highlighter.highlight("x", theme=theme, syntax="test")
        assert labeled(result, {"bold_b": Color.FORE_GREEN | Color.STYLE_BOLD}) == [
            ("bold_b", "x")
        ]

    def test_include_adds_rules_in_place(self, theme):
        before = {
            "root": [yuio.hl.Include("short"), (r"ab", "a")],
            "short": [(r"a", "b")],
        }
        after = {
            "root": [(r"ab", "a"), yuio.hl.Include("short")],
            "short": [(r"a", "b")],
        }
        assert self.run(before, "ab", theme) == [("b", "a"), (None, "b")]
        assert self.run(after, "ab", theme) == [("a", "ab")]

    def test_include_is_transitive(self, theme):
        states = {
            "root": [yuio.hl.Include("middle")],
            "middle": [yuio.hl.Include("leaf")],
            "leaf": [(r"x", "a")],
        }
        assert self.run(states, "x", theme) == [("a", "x")]

    def test_included_rules_use_base_color_of_including_state(self, theme):
        states = {
            "root": yuio.hl.State([yuio.hl.Include("leaf")], base_color="bold"),
            "leaf": yuio.hl.State([(r"x", "b")], base_color="a"),
        }
        assert self.run(states, "x", theme) == [("bold_b", "x")]

    def test_include_cycle(self):
        with pytest.raises(ValueError, match="includes itself: root -> a -> root"):
            yuio.hl.ReSyntaxHighlighter(
                {"root": [yuio.hl.Include("a")], "a": [yuio.hl.Include("root")]}
            )

    @pytest.mark.parametrize(
        "rule",
        [
            pytest.param(yuio.hl.Include("missing"), id="include"),
            pytest.param(yuio.hl.Rule(r"x", push="missing"), id="push"),
            pytest.param((r"x", yuio.hl.Nested("missing")), id="nested"),
            pytest.param((r"(x)", ("a", yuio.hl.Nested("missing"))), id="nested_group"),
        ],
    )
    def test_unknown_state(self, rule):
        with pytest.raises(ValueError, match="unknown state 'missing'"):
            yuio.hl.ReSyntaxHighlighter({"root": [rule]})

    def test_no_root_state(self):
        with pytest.raises(ValueError, match="no 'root' state"):
            yuio.hl.ReSyntaxHighlighter({"main": []})

    def test_base_color_with_states(self):
        with pytest.raises(TypeError):
            yuio.hl.ReSyntaxHighlighter({"root": []}, base_color="a")


class TestRuleGroups:
    LABELS = {"a": Color.FORE_RED, "b": Color.FORE_GREEN}

    @pytest.fixture(autouse=True)
    def setup_labels(self, theme):
        for label, color in self.LABELS.items():
            theme.set_color(f"hl/{label}:test", color)

    def run(self, rules, code, theme):
        highlighter = yuio.hl.ReSyntaxHighlighter(rules)
        result = highlighter.highlight(code, theme=theme, syntax="test")
        assert str(result) == code
        return labeled(result, self.LABELS)

    def test_backreference(self, theme):
        rules = [(r"<(?P<tag>\w+)>.*?</(?P=tag)>", "a")]
        assert self.run(rules, "<p>x</q></p>y", theme) == [
            ("a", "<p>x</q></p>"),
            (None, "y"),
        ]

    def test_same_group_name_in_two_rules(self, theme):
        rules = [
            (r"'(?P<word>\w+)'(?P=word)", "a"),
            (r'"(?P<word>\w+)"(?P=word)', "b"),
        ]
        assert self.run(rules, "'x'x \"y\"y", theme) == [
            ("a", "'x'x"),
            (None, " "),
            ("b", '"y"y'),
        ]

    def test_conditional_pattern(self, theme):
        rules = [(r"(?P<open>\()?x(?(open)\))", "a")]
        assert self.run(rules, "(x) x)", theme) == [
            ("a", "(x)"),
            (None, " "),
            ("a", "x"),
            (None, ")"),
        ]

    def test_named_groups_take_highlights_in_order(self, theme):
        rules = [(r"(?P<first>a)(b)", ("b", "a"))]
        assert self.run(rules, "ab", theme) == [("b", "a"), ("a", "b")]

    def test_group_syntax_in_character_class_is_literal(self, theme):
        rules = [(r"[(?P<x>)]+", "a")]
        assert self.run(rules, "(?P<x>)_p", theme) == [
            ("a", "(?P<x>)"),
            (None, "_p"),
        ]

    def test_escaped_parenthesis_is_literal(self, theme):
        rules = [(r"\(?P<x>", "a")]
        assert self.run(rules, "P<x>", theme) == [("a", "P<x>")]

    @pytest.mark.parametrize(
        "pattern",
        [
            pytest.param(r"(a)\1", id="backreference"),
            pytest.param(r"(a)?(?(1)b)", id="conditional"),
        ],
    )
    def test_group_number_reference(self, pattern, theme):
        highlighter = yuio.hl.ReSyntaxHighlighter([(pattern, "a")])
        with pytest.raises(ValueError, match="refer to a group by its number"):
            highlighter.highlight("aa", theme=theme, syntax="test")

    def test_invalid_pattern_reports_the_rule(self, theme):
        highlighter = yuio.hl.ReSyntaxHighlighter([(r"x", "a"), (r"(y", "b")])
        with pytest.raises(re.error) as info:
            highlighter.highlight("x", theme=theme, syntax="test")
        assert info.value.pattern == "(y"


class TestHighlightStack:
    LABELS = {
        "a": Color.FORE_RED,
        "b": Color.FORE_GREEN,
        "open": Color.FORE_BLUE,
        "close": Color.FORE_MAGENTA,
        "bold_b": Color.FORE_GREEN | Color.STYLE_BOLD,
    }

    INNER = [yuio.hl.Rule(r"\)", "close", pop=1), (r"x", "b")]

    @pytest.fixture(autouse=True)
    def setup_labels(self, theme):
        for label in ("a", "b", "open", "close"):
            theme.set_color(f"hl/{label}:test", self.LABELS[label])

    @pytest.fixture
    def outer(self):
        return yuio.hl.ReSyntaxHighlighter(
            {
                "root": [yuio.hl.Rule(r"\(", "open", push="inner"), (r"x", "a")],
                "inner": self.INNER,
            }
        )

    @pytest.fixture
    def nest(self):
        return yuio.hl.ReSyntaxHighlighter(
            [
                yuio.hl.Rule(r"\(", "open", push="root"),
                yuio.hl.Rule(r"\)", "close", pop=1),
                (r"x", "a"),
            ]
        )

    def run(self, highlighter, code, theme, **kwargs):
        if not isinstance(highlighter, yuio.hl.ReSyntaxHighlighter):
            highlighter = yuio.hl.ReSyntaxHighlighter(highlighter)
        result = highlighter.highlight(code, theme=theme, syntax="test", **kwargs)
        assert str(result) == code
        return labeled(result, self.LABELS)

    def test_push_and_pop(self, outer, theme):
        assert self.run(outer, "x(x)x", theme) == [
            ("a", "x"),
            ("open", "("),
            ("b", "x"),
            ("close", ")"),
            ("a", "x"),
        ]

    def test_pop_then_push_in_one_rule(self, theme):
        states = {
            "root": [yuio.hl.Rule(r"\(", "open", push="first"), (r"x", "a")],
            "first": [yuio.hl.Rule(r";", "close", pop=1, push="second")],
            "second": [yuio.hl.Rule(r"\)", "close", pop=1), (r"x", "b")],
        }
        assert self.run(states, "(x;x)x", theme) == [
            ("open", "("),
            (None, "x"),
            ("close", ";"),
            ("b", "x"),
            ("close", ")"),
            ("a", "x"),
        ]

    def test_pop_count(self, theme):
        states = {
            "root": [yuio.hl.Rule(r"\(", "open", push="mid"), (r"x", "a")],
            "mid": [yuio.hl.Rule(r"\[", "open", push="top"), (r"x", "b")],
            "top": [yuio.hl.Rule(r"\]", "close", pop=2)],
        }
        assert self.run(states, "([x]x", theme) == [
            ("open", "(["),
            (None, "x"),
            ("close", "]"),
            ("a", "x"),
        ]

    def test_pop_below_bottom_is_ignored(self, theme):
        assert self.run(self.INNER, "x)x", theme) == [
            ("b", "x"),
            ("close", ")"),
            ("b", "x"),
        ]

    def test_open_state_at_end_of_input(self, outer, theme):
        assert self.run(outer, "x(x", theme) == [
            ("a", "x"),
            ("open", "("),
            ("b", "x"),
        ]

    def test_pushed_state_ends_at_group_end(self, theme):
        states = {
            "root": [
                (r"(\[)([^\]]*)(\])", ("a", yuio.hl.Nested("group"), "a")),
                (r"x", "a"),
            ],
            "group": [yuio.hl.Rule(r"\(", "open", push="inner")],
            "inner": self.INNER,
        }
        assert self.run(states, "[(x]x", theme) == [
            ("a", "["),
            ("open", "("),
            ("b", "x"),
            ("a", "]x"),
        ]

    def test_empty_match_pops(self, theme):
        states = {
            "root": [yuio.hl.Rule(r"\(", "open", push="inner"), (r";", "a")],
            "inner": [yuio.hl.Rule(r"(?=;)", pop=1), (r"x", "b")],
        }
        assert self.run(states, "(x;", theme) == [
            ("open", "("),
            ("b", "x"),
            ("a", ";"),
        ]

    def test_empty_match_does_not_push(self, theme):
        states = {
            "root": [yuio.hl.Rule(r"(?=x)", push="inner"), (r"y", "a")],
            "inner": [(r"x", "b")],
        }
        assert self.run(states, "yx", theme) == [("a", "y"), (None, "x")]

    def test_empty_match_without_transition_advances(self, theme):
        assert self.run([(r"(?=x)", "a"), (r"x", "b")], "xx", theme) == [("b", "xx")]

    def test_depth_limit(self, nest, theme):
        code = "(" * 40 + "x" + ")" * 40
        assert self.run(nest, code, theme) == [
            ("open", "(" * 40),
            ("a", "x"),
            ("close", ")" * 40),
        ]

    def test_deep_input_keeps_text(self, nest, theme):
        self.run(nest, "(" * 100_000, theme)

    def test_group_nesting_depth_limit(self, theme):
        rules = [
            (r"(\()(.*)(\))", (None, yuio.hl.Nested("root"), None)),
            (r"x", "a"),
        ]
        code = "(" * 40 + "x" + ")" * 40
        assert ("a", "x") not in self.run(rules, code, theme)

    def test_default_color_applies_inside_pushed_state(self, outer, theme):
        result = self.run(outer, "(x)", theme, default_color=Color.STYLE_BOLD)
        assert ("bold_b", "x") in result

    def test_pushed_base_color_stays_in_its_state(self, theme):
        states = {
            "root": [yuio.hl.Rule(r"\(", "open", push="inner"), (r"x", "a")],
            "inner": yuio.hl.State(self.INNER, base_color="b"),
        }
        assert self.run(states, "(y)y", theme) == [
            ("open", "("),
            ("b", "y"),
            ("close", ")"),
            (None, "y"),
        ]

    def test_tuple_rules_still_work(self, theme):
        tuples = [(r"x", "a")]
        rules = [yuio.hl.Rule(r"x", "a")]
        assert self.run(tuples, "xyx", theme) == self.run(rules, "xyx", theme)


class TestAdversarialInput:
    # Each input takes seconds when a rule rescans the rest of the code
    # from every start position, and a small fraction of a second when it doesn't.
    @pytest.mark.parametrize(
        ("syntax", "code"),
        [
            pytest.param("yaml", ']\\"\n' * 6_000, id="yaml_unclosed_quotes"),
            pytest.param("yaml", "a" + " " * 24_000 + "b", id="yaml_long_spaces"),
            pytest.param("yaml", "a " * 6_000 + "\u00a0x", id="yaml_odd_whitespace"),
            pytest.param("yaml", "[" + "a " * 6_000 + "a:,", id="yaml_flow_colon"),
            pytest.param("yaml", '"\\' * 10_000, id="yaml_trailing_backslash"),
            pytest.param("toml", '\\"""\n' * 8_000, id="toml_unclosed_multiline"),
            pytest.param("toml", '\\"' * 10_000, id="toml_unclosed_basic"),
            pytest.param(
                "toml", '\\"""\n' * 5_000 + "\\", id="toml_trailing_backslash"
            ),
            pytest.param("toml", "a . " * 6_000, id="toml_spaced_dotted_keys"),
            pytest.param("py", '\\"""\\\n' * 5_000 + "\\", id="py_trailing_backslash"),
            pytest.param("py", '"""\n' + "{x\n" * 16_000, id="py_unmatched_braces"),
            pytest.param("py", '"""\n' + "%(x\n" * 32_000, id="py_unmatched_percent"),
            pytest.param("bash", '"' + "${" * 32_000, id="bash_unclosed_parameter"),
            pytest.param(
                "bash",
                "".join(f"cat <<D{i}x # <<D{i}x\n" for i in range(20_000)),
                id="bash_unclosed_heredocs",
            ),
            pytest.param(
                "bash",
                "".join(f"cat <<D{i}\nbody\nD{i}\n" for i in range(5_000)),
                id="bash_distinct_heredoc_delimiters",
            ),
            pytest.param(
                "yaml",
                "".join(f"{' ' * i}k: |\n{' ' * (i + 1)}x\n" for i in range(2_000)),
                id="yaml_distinct_block_indents",
            ),
        ],
    )
    def test_highlighting_is_linear(self, theme, syntax, code):
        highlighter, name = yuio.hl.get_highlighter(syntax)
        start = time.perf_counter()
        result = highlighter.highlight(code, theme=theme, syntax=name)
        assert time.perf_counter() - start < 1
        assert str(result) == code


class TestReSyntaxHighlighter:
    def test_no_color(self, theme, file_regression):
        highlighter = yuio.hl.ReSyntaxHighlighter([(r"\d+", None)])
        theme.set_color("hl/number:test", Color.FORE_YELLOW)
        code = "The answer is 42"
        result = highlighter.highlight(code, theme=theme, syntax="test")
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_basic_pattern(self, theme, file_regression):
        highlighter = yuio.hl.ReSyntaxHighlighter([(r"\d+", "number")])
        theme.set_color("hl/number:test", Color.FORE_YELLOW)
        code = "The answer is 42"
        result = highlighter.highlight(code, theme=theme, syntax="test")
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_multiple_patterns(self, theme, file_regression):
        highlighter = yuio.hl.ReSyntaxHighlighter(
            [(r"\d+", "number"), (r"[a-z]+", "word")]
        )
        theme.set_color("hl/number:test", Color.FORE_YELLOW)
        theme.set_color("hl/word:test", Color.FORE_CYAN)
        code = "abc 123 def 456"
        result = highlighter.highlight(code, theme=theme, syntax="test")
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_base_color(self, theme, file_regression):
        highlighter = yuio.hl.ReSyntaxHighlighter(
            [(r"\d+", "number")], base_color="base"
        )
        theme.set_color("hl/base:test", Color.FORE_RED)
        theme.set_color("hl/number:test", Color.FORE_YELLOW)
        code = "text 42 more"
        result = highlighter.highlight(code, theme=theme, syntax="test")
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_capturing_groups(self, theme, file_regression):
        highlighter = yuio.hl.ReSyntaxHighlighter(
            [(r'(")(.*?)(")', ("quote", "content", "quote"))]
        )
        theme.set_color("hl/quote:test", Color.FORE_RED)
        theme.set_color("hl/content:test", Color.FORE_GREEN)
        code = '"hello world"'
        result = highlighter.highlight(code, theme=theme, syntax="test")
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_overlapping_capturing_groups(self, theme, file_regression):
        highlighter = yuio.hl.ReSyntaxHighlighter(
            [(r'(")(hello (world))(")', ("quote", "content", "content2", "quote"))]
        )
        theme.set_color("hl/quote:test", Color.FORE_RED)
        theme.set_color("hl/content:test", Color.FORE_GREEN)
        theme.set_color("hl/content2:test", Color.FORE_RED)
        code = '"hello world"'
        result = highlighter.highlight(code, theme=theme, syntax="test")
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_nested_highlighter(self, theme, file_regression):
        outer = yuio.hl.ReSyntaxHighlighter(
            {
                "root": [(r"(\[)(.*?)(\])", yuio.hl.Nested("inner"))],
                "inner": yuio.hl.State([(r"x", "x")], base_color="inner"),
            }
        )
        theme.set_color("hl/inner:test", Color.FORE_GREEN)
        theme.set_color("hl/x:test", Color.FORE_RED)
        code = "[x and x]"
        result = outer.highlight(code, theme=theme, syntax="test")
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )

    def test_nested_highlighter_for_group(self, theme, file_regression):
        outer = yuio.hl.ReSyntaxHighlighter(
            {
                "root": [(r"(\[)(.*?)(\])", (None, yuio.hl.Nested("inner"), None))],
                "inner": yuio.hl.State([(r"x", "x")], base_color="inner"),
            }
        )
        theme.set_color("hl/inner:test", Color.FORE_GREEN)
        theme.set_color("hl/x:test", Color.FORE_RED)
        code = "[x and x]"
        result = outer.highlight(code, theme=theme, syntax="test")
        file_regression.check(
            serialize_colorized_string(code, result), encoding="utf-8"
        )
