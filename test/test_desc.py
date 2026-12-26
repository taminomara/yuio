import pytest

import yuio.string
import yuio.theme
from yuio.color import Color
from yuio.desc import (
    Choice,
    Concat,
    Desc,
    Ellipsis,
    List,
    Metavar,
    Optional,
    Text,
    Tuple,
)
from yuio.string import NO_WRAP_END, NO_WRAP_START

from .conftest import terminal_kinds

_PLAIN_CASES = [
    (Metavar("<int>", discardable=True), "<int>", True),
    (Metavar("<commit>"), "<commit>", False),
    (Metavar("HH"), "HH", False),
    (Text("a region"), "a region", False),
    (Text(""), "", False),
    (Choice(()), "{}", True),
    (Choice(("a",)), "a", False),
    (Choice(("a", "b")), "{a|b}", False),
    (
        Choice((Metavar("<int>"), "a", "b", Metavar("<str>"))),
        "{<int>|a|b|<str>}",
        False,
    ),
    (Choice((Choice(("a", "b")), Metavar("<str>"))), "{a|b|<str>}", False),
    (Choice((Choice(()), Metavar("<str>"))), "<str>", False),
    (
        Choice((List(Choice(("a", "b")), None), Metavar("<str>"))),
        "{{a|b}[ ...]|<str>}",
        False,
    ),
    (Choice(("a|b", "us east")), "{a|b|us east}", False),
    (List(Choice(("a", "b", "c")), ","), "{a|b|c}[,...]", False),
    (List(Metavar("<int>"), None), "<int>[ ...]", False),
    (Tuple((Metavar("<int>"), Metavar("<str>")), " "), "<int> <str>", False),
    (Tuple((Metavar("<int>"),), " "), "<int>", False),
    (Concat((Metavar("HH"), Text(":"), Metavar("MM"))), "HH:MM", False),
    (Optional(Metavar("<int>")), "[<int>]", False),
    (Optional(Metavar("<int>", discardable=True)), "[<int>]", True),
    (Optional(Choice(("+", "-"))), "[+|-]", False),
    (Optional(Choice(("+",))), "[+]", False),
    (Ellipsis(), "…", False),
    (
        Concat(
            (
                Concat(
                    (
                        Metavar("YYYY"),
                        Text("-"),
                        Metavar("MM"),
                        Text("-"),
                        Metavar("DD"),
                    )
                ),
                Optional(
                    Concat(
                        (
                            Text(" "),
                            Concat((Metavar("HH"), Text(":"), Metavar("MM"))),
                        )
                    )
                ),
            )
        ),
        "YYYY-MM-DD[ HH:MM]",
        False,
    ),
]


@pytest.mark.parametrize(("node", "plain", "discardable"), _PLAIN_CASES)
def test_plain_form_and_discardable(node: Desc, plain: str, discardable: bool):
    assert str(node) == plain
    assert node.is_discardable() is discardable


@pytest.mark.parametrize(
    ("node", "expected"),
    [
        (Metavar("<int>"), Metavar("<int>")),
        (Choice(("a", "b")), Choice(("a", "b"))),
        (List(Metavar("<int>"), None), Metavar("<int>")),
        (List(Choice(("a", "b")), ","), Choice(("a", "b"))),
        (
            Tuple((Metavar("<int>"), Metavar("<str>")), " "),
            (Metavar("<int>"), Metavar("<str>")),
        ),
        (
            List(Tuple((Metavar("<int>"), Metavar("<str>")), ":"), None),
            Tuple((Metavar("<int>"), Metavar("<str>")), ":"),
        ),
        (
            Concat((Metavar("HH"), Text(":"), Metavar("MM"))),
            Concat((Metavar("HH"), Text(":"), Metavar("MM"))),
        ),
    ],
)
def test_element_names_what_one_argument_takes(node: Desc, expected):
    assert node.element() == expected


def test_listing_renders_a_set_of_values_one_per_line(ctx: yuio.string.ReprContext):
    listing = Choice(("a", "b")).listing(ctx)
    assert listing is not None
    assert listing.note is None
    assert str(listing.body) == "- a\n- b"

    listing = List(Choice(("a", "b")), ",").listing(ctx)
    assert listing is not None
    assert listing.note == "comma-separated"
    assert str(listing.body) == "- a\n- b"

    assert List(Choice(("a",)), None).listing(ctx).note == "space-separated"
    assert List(Choice(("a",)), ";").listing(ctx).note == 'separated by ";"'
    assert Metavar("<int>").listing(ctx) is None
    assert List(Metavar("<int>"), None).listing(ctx) is None

    nested = List(List(Choice(("a", "b")), None), ",").listing(ctx)
    assert nested is not None
    assert nested.note == "comma-separated, each space-separated"
    assert str(nested.body) == "- a\n- b"


def test_grouped_rendering_drops_the_braces_of_a_choice(ctx: yuio.string.ReprContext):
    assert str(Choice(("a", "b")).grouped(ctx)) == "a|b"
    assert str(Metavar("<int>").grouped(ctx)) == "<int>"
    assert str(Optional(Choice(("+", "-"))).grouped(ctx)) == "[+|-]"


def test_ellipsis_checks_are_structural():
    assert Ellipsis().is_ellipsis()
    assert Choice((Ellipsis(),)).is_ellipsis()
    assert Tuple((Ellipsis(),), " ").is_ellipsis()
    assert not Text("…").is_ellipsis()
    assert Tuple((Metavar("<a>"), Ellipsis()), " ").ends_with_ellipsis()
    assert Concat((Metavar("<a>"), Ellipsis())).ends_with_ellipsis()
    assert not Choice(("a", Ellipsis())).ends_with_ellipsis()
    assert not Optional(Ellipsis()).ends_with_ellipsis()


def test_choice_normalizes_items_at_construction():
    assert Choice(("a", "b")) == Choice((Text("a"), Text("b")))
    assert Choice((Choice(("a", "b")), Metavar("<str>"))) == Choice(
        (Text("a"), Text("b"), Metavar("<str>"))
    )
    assert Choice((Metavar("<int>"), Choice((Choice(("a",)), "b")))) == Choice(
        (Metavar("<int>"), Text("a"), Text("b"))
    )


def test_concat_is_not_a_tuple():
    assert Concat((Text("a"), Text("b"))) != Tuple((Text("a"), Text("b")), "")
    assert not isinstance(Concat(()), Tuple)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("<shell>", Metavar("<shell>")),
        ("<*.toml>", Metavar("<*.toml>")),
        ("a region", Text("a region")),
        ("", Text("")),
        ("<a> <b>", Text("<a> <b>")),
        ("<>", Text("<>")),
        ("<a>\n", Text("<a>\n")),
    ],
)
def test_of_parses_metavar_spelling(value: str, expected: Desc):
    assert Desc.of(value) == expected
    assert not Desc.of(value).is_discardable()


def test_of_returns_a_node_as_is():
    node = Metavar("<int>", discardable=True)
    assert Desc.of(node) is node


METAVAR, PUNCT, VALUE = Color.FORE_RED, Color.FORE_CYAN, Color.FORE_BLUE


@pytest.fixture
def ctx() -> yuio.string.ReprContext:
    theme = yuio.theme.Theme()
    for leaf, color in [("metavar", METAVAR), ("punct", PUNCT), ("value", VALUE)]:
        theme.add_rule(f"hl[syntax=sh-usage] {leaf}", color)
    return yuio.string.ReprContext.make_dummy(theme=theme)


def _texts(rendered: yuio.string.ColorizedString) -> str:
    return "".join(p for p in rendered if isinstance(p, str))


@pytest.mark.parametrize("node", [case[0] for case in _PLAIN_CASES])
def test_colorized_text_equals_plain(node: Desc, ctx: yuio.string.ReprContext):
    assert _texts(ctx.str(node)) == str(node)


def test_metavar_is_one_nowrap_token_in_metavar_color(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Metavar("<int>")))
    assert parts.index(NO_WRAP_START) < parts.index("<int>") < parts.index(NO_WRAP_END)
    assert parts[parts.index("<int>") - 1] == METAVAR


def test_text_is_one_nowrap_token_in_value_color(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Text("a region")))
    assert parts == [
        NO_WRAP_START,
        VALUE,
        "a region",
        NO_WRAP_END,
    ]


def test_choice_values_are_nowrap_and_punctuation_is_punct_colored(
    ctx: yuio.string.ReprContext,
):
    parts = list(ctx.str(Choice(("us-east", "eu-west"))))
    for punct in "{|}":
        assert parts[parts.index(punct) - 1] == PUNCT
    assert parts.count(NO_WRAP_START) == 2
    for value in ("us-east", "eu-west"):
        i = parts.index(value)
        assert parts[i - 2 : i + 2] == [
            NO_WRAP_START,
            VALUE,
            value,
            NO_WRAP_END,
        ]


def test_a_wrapped_choice_breaks_only_at_bars(ctx: yuio.string.ReprContext):
    lines = ctx.str(Choice(("us-west-2", "us-east-1", "eu-west-1"))).wrap(14)
    assert [str(line) for line in lines] == ["{us-west-2|", "us-east-1|", "eu-west-1}"]


def test_delimiters_are_colored_as_values(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Tuple((Metavar("<a>"), Metavar("<b>")), ":")))
    assert PUNCT not in parts
    assert parts[parts.index(":") - 1] == VALUE
    parts = list(ctx.str(List(Metavar("<a>"), ",")))
    assert parts[parts.index("[") - 1] == PUNCT
    assert parts[parts.index(",") - 1] == VALUE
    assert parts[parts.index("...]") - 1] == PUNCT


def test_optional_brackets_and_ellipsis_are_punctuation(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Optional(Metavar("<int>"))))
    assert parts[parts.index("[") - 1] == PUNCT
    assert parts[parts.index("]") - 1] == PUNCT
    parts = list(ctx.str(Ellipsis()))
    assert parts == [PUNCT, "…"]


def test_a_node_reads_its_colors_under_the_usage_scope():
    theme = yuio.theme.Theme()
    theme.add_rule("hl[syntax=sh-usage] metavar", METAVAR)
    theme.add_rule("q hl[syntax=sh-usage] metavar", Color.FORE_GREEN)
    theme.add_rule("q", Color.STYLE_BOLD)
    theme.add_rule("hl punct", PUNCT)
    theme.add_rule("hl value", VALUE)
    # Matches only an item drawn inside `hl`.
    theme.add_rule("hl hl value", Color.FORE_GREEN)
    ctx = yuio.string.ReprContext.make_dummy(theme=theme)
    assert list(ctx.str(Metavar("<x>"))) == [NO_WRAP_START, METAVAR, "<x>", NO_WRAP_END]
    with ctx.scope("q"):
        parts = list(ctx.str(Metavar("<x>")))
    assert parts == [
        NO_WRAP_START,
        Color.STYLE_BOLD | Color.FORE_GREEN,
        "<x>",
        NO_WRAP_END,
    ]
    parts = list(ctx.str(Choice(("a", "b"))))
    assert parts[parts.index("a") - 2 : parts.index("a")] == [NO_WRAP_START, VALUE]


@pytest.mark.parametrize("kind", list(terminal_kinds()))
def test_the_default_theme_colors_a_node_over_its_base(kind):
    support, palette = terminal_kinds()[kind]

    class Theme(yuio.theme.DefaultTheme):
        colors = {"primary_color": "blue"}

    ctx = yuio.string.ReprContext.make_dummy(
        theme=Theme(), color_support=support, palette=palette
    )
    color = ctx.theme.resolve_color
    base = color("primary_color")  # what the command line lays under a node
    parts = list(ctx.str(Choice((Metavar("<int>"), "a"))).with_base_color(base))
    assert parts[parts.index("{") - 1] == base | color("secondary_color")
    assert parts[parts.index("<int>") - 1] == base | color("bold")
    assert parts[parts.index("a") - 1] == base | color("normal")


REGIONS = tuple(f"region-{i:02}" for i in range(10))


@pytest.mark.parametrize(
    ("node", "width", "expected"),
    [
        (Metavar("<int>"), 5, Metavar("<int>")),
        (Metavar("<region-00>"), 8, Ellipsis()),
        (Metavar("<region-00>"), 0, Ellipsis()),
        (Text("a region"), 5, Ellipsis()),
        (Choice(("abcdefghij", "b")), 6, Choice((Ellipsis(),))),
        (Choice(("a", "b")), 5, Choice(("a", "b"))),
        (Choice(("a", "bb")), 5, Choice(("a", Ellipsis()))),
        (Choice(("a", "b")), 4, Choice((Ellipsis(),))),
        (Choice(("a", "b")), 2, Choice((Ellipsis(),))),
        (Choice(("a", "b")), 0, Choice((Ellipsis(),))),
        (
            Choice((Metavar("<region>"), "b")),
            8,
            Choice((Ellipsis(),)),
        ),
        (
            Choice(("region", "b")),
            7,
            Choice((Ellipsis(),)),
        ),
        (
            Tuple((Metavar("<region>"), Metavar("<str>")), " "),
            7,
            Tuple((Ellipsis(),), " "),
        ),
        (
            Concat((Metavar("HH"), Text(":"), Metavar("MM"))),
            5,
            Concat((Metavar("HH"), Text(":"), Metavar("MM"))),
        ),
        (Concat((Metavar("HH"), Text(":"), Metavar("MM"))), 4, Ellipsis()),
        (Concat((Metavar("<reg"), Ellipsis())), 3, Ellipsis()),
        (
            List(Choice(REGIONS), None),
            50,
            List(Choice(REGIONS[:4] + (Ellipsis(),)), None),
        ),
        (List(Metavar("<int>"), ","), 6, List(Ellipsis(), ",")),
        (
            Tuple((Metavar("<int>"), Metavar("<str>"), Metavar("<bool>")), " "),
            12,
            Tuple((Metavar("<int>"), Ellipsis()), " "),
        ),
        (
            Tuple((Metavar("<int>"), Metavar("<str>")), " "),
            3,
            Tuple((Ellipsis(),), " "),
        ),
        (
            Optional(Metavar("<region>")),
            6,
            Optional(Ellipsis()),
        ),
        (Ellipsis(), 0, Ellipsis()),
    ],
)
def test_truncate(node: Desc, width: int, expected: Desc, ctx: yuio.string.ReprContext):
    assert node.truncate(ctx, width) == expected


def test_truncate_returns_a_fitting_node_as_is(ctx: yuio.string.ReprContext):
    node = List(Choice(REGIONS), None)
    assert node.truncate(ctx, len(str(node))) is node


def test_truncated_list_renders_the_worked_example(ctx: yuio.string.ReprContext):
    truncated = str(List(Choice(REGIONS), None).truncate(ctx, 50))
    assert truncated == "{region-00|region-01|region-02|region-03|…}[ ...]"
    assert len(truncated) == 49


def test_truncate_shortens_a_first_value_too_wide_to_keep_whole(
    ctx: yuio.string.ReprContext,
):
    truncated = str(
        Choice((List(Choice(REGIONS), None), Metavar("<str>"))).truncate(ctx, 50)
    )
    assert truncated == "{{region-00|region-01|region-02|…}[ ...]|…}"
    assert len(truncated) <= 50


def test_ellipsis_renders_the_overflow_slot():
    theme = yuio.theme.Theme()
    theme.add_rule("*", yuio.theme.OVERFLOW("…", ascii="~"))
    ascii_ctx = yuio.string.ReprContext.make_dummy(theme=theme, is_unicode=False)
    assert str(ascii_ctx.str(Ellipsis())) == "~"
    assert str(ascii_ctx.str(Choice(("a", Ellipsis())))) == "{a|~}"
    assert str(Ellipsis()) == "…"


def test_width_measures_the_rendered_form(ctx: yuio.string.ReprContext):
    assert Metavar("<int>").width(ctx) == 5
    assert Choice(("日本語", "b")).width(ctx) == 10


def test_width_is_measured_once_for_a_scope_and_its_settings():
    measured = []

    class Marked(Desc):
        __slots__ = ()

        def __colorized_str__(self, ctx):
            measured.append(self)
            return yuio.string.ColorizedString(ctx.get(yuio.theme.MARKER))

        def truncate(self, ctx, width, /):
            return self

    theme = yuio.theme.Theme()
    theme.add_rule("a", yuio.theme.MARKER("*"))
    theme.add_rule("b", yuio.theme.MARKER("***"))
    node = Marked()
    term = yuio.string.ReprContext.make_dummy().term
    first = yuio.string.ReprContext(term=term, theme=theme)
    second = yuio.string.ReprContext(term=term, theme=theme)
    with first.scope("a"), second.scope("a"):
        assert [node.width(first), node.width(second)] == [1, 1]
    assert len(measured) == 1
    with first.scope("b"):
        assert node.width(first) == 3


def test_truncate_measures_display_width(ctx: yuio.string.ReprContext):
    # Each CJK character takes two columns.
    assert Text("日本語テキスト").truncate(ctx, 7) == Ellipsis()
    truncated = Choice(("日本語", "English")).truncate(ctx, 10)
    assert truncated == Choice(("日本語", Ellipsis()))
    assert yuio.string.line_width(str(truncated)) <= 10


def test_a_list_or_optional_of_nothing_but_an_ellipsis_is_an_ellipsis():
    assert List(Ellipsis(), ",").is_ellipsis()
    assert Optional(Ellipsis()).is_ellipsis()
    assert Optional(Choice((Ellipsis(),))).is_ellipsis()
    assert not List(Metavar("<int>"), ",").is_ellipsis()
