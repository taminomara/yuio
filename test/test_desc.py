import pytest

import yuio.string
from yuio.color import Color
from yuio.desc import Choice, Desc, List, Metavar, Text, Tuple
from yuio.string import NO_WRAP_END, NO_WRAP_START

_PLAIN_CASES = [
    (Metavar("int", discardable=True), "<int>", True),
    (Metavar("commit"), "<commit>", False),
    (Text("a region"), "a region", False),
    (Text(""), "", False),
    (Choice(()), "{}", True),
    (Choice(("a",)), "a", False),
    (Choice(("a", "b")), "{a|b}", False),
    (
        Choice((Metavar("int"), "a", "b", Metavar("str"))),
        "{<int>|a|b|<str>}",
        False,
    ),
    (Choice((Choice(("a", "b")), Metavar("str"))), "{a|b|<str>}", False),
    (Choice((Choice(()), Metavar("str"))), "<str>", False),
    (
        Choice((List(Choice(("a", "b")), None), Metavar("str"))),
        "{{a|b}[ ...]|<str>}",
        False,
    ),
    (Choice(("a|b", "us east")), "{a|b|us east}", False),
    (List(Choice(("a", "b", "c")), ","), "{a|b|c}[,...]", False),
    (List(Metavar("int"), None), "<int>[ ...]", False),
    (Tuple((Metavar("int"), Metavar("str")), " "), "<int> <str>", False),
    (Tuple((Metavar("int"),), " "), "<int>", False),
]


@pytest.mark.parametrize(("node", "plain", "discardable"), _PLAIN_CASES)
def test_plain_form_and_discardable(node: Desc, plain: str, discardable: bool):
    assert str(node) == plain
    assert node.is_discardable() is discardable


def test_nested_choice_flattens_at_construction():
    assert Choice((Choice(("a", "b")), Metavar("str"))) == Choice(
        ("a", "b", Metavar("str"))
    )
    assert Choice((Metavar("int"), Choice((Choice(("a",)), "b")))) == Choice(
        (Metavar("int"), "a", "b")
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("<shell>", Metavar("shell")),
        ("<*.toml>", Metavar("*.toml")),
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
    node = Metavar("int", discardable=True)
    assert Desc.of(node) is node


@pytest.fixture
def ctx() -> yuio.string.ReprContext:
    ctx = yuio.string.ReprContext.make_dummy()
    ctx.theme.set_color("hl/metavar:sh-usage", Color.FORE_RED)
    ctx.theme.set_color("hl/punct:sh-usage", Color.FORE_CYAN)
    return ctx


def _texts(rendered: yuio.string.ColorizedString) -> str:
    return "".join(p for p in rendered if isinstance(p, str))


@pytest.mark.parametrize("node", [case[0] for case in _PLAIN_CASES])
def test_colorized_text_equals_plain(node: Desc, ctx: yuio.string.ReprContext):
    assert _texts(ctx.str(node)) == str(node)


def test_metavar_is_one_nowrap_token_in_metavar_color(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Metavar("int")))
    assert parts.index(NO_WRAP_START) < parts.index("<int>") < parts.index(NO_WRAP_END)
    assert parts[parts.index("<int>") - 1] == ctx.get_color("hl/metavar:sh-usage")


def test_choice_values_are_nowrap_and_punctuation_is_punct_colored(
    ctx: yuio.string.ReprContext,
):
    parts = list(ctx.str(Choice(("us-east", "eu-west"))))
    punct_color = ctx.get_color("hl/punct:sh-usage")
    metavar_color = ctx.get_color("hl/metavar:sh-usage")
    for punct in "{|}":
        assert parts[parts.index(punct) - 1] == punct_color
    assert parts.count(NO_WRAP_START) == 2
    for value in ("us-east", "eu-west"):
        i = parts.index(value)
        assert parts[i - 2 : i + 2] == [
            NO_WRAP_START,
            metavar_color,
            value,
            NO_WRAP_END,
        ]


def test_text_keeps_the_legacy_split_and_wraps_freely(ctx: yuio.string.ReprContext):
    parts = list(ctx.str(Text("YYYY-MM-DD[ HH:MM:SS]")))
    assert NO_WRAP_START not in parts
    assert "[ " in parts
    assert parts[parts.index("[ ") - 1] == ctx.get_color("hl/punct:sh-usage")


def test_a_wrapped_choice_breaks_only_at_bars(ctx: yuio.string.ReprContext):
    lines = ctx.str(Choice(("us-west-2", "us-east-1", "eu-west-1"))).wrap(14)
    assert [str(line) for line in lines] == ["{us-west-2|", "us-east-1|", "eu-west-1}"]


REGIONS = tuple(f"region-{i:02}" for i in range(10))


@pytest.mark.parametrize(
    ("node", "width", "expected"),
    [
        (Metavar("int"), 5, Metavar("int")),
        (Metavar("region-00"), 8, Text("<region…")),
        (Metavar("region-00"), 0, Text("…")),
        (Text("YYYY-MM-DD[ HH:MM:SS]"), 12, Text("YYYY-MM-DD[…")),
        (Choice(("a", "b")), 5, Choice(("a", "b"))),
        (Choice(("a", "bb")), 5, Choice(("a", "…"))),
        (Choice(("a", "b")), 4, Choice(("…",))),
        (Choice(("a", "b")), 2, Choice(("…",))),
        (Choice(("a", "b")), 0, Choice(("…",))),
        (
            Choice((Metavar("region"), "b")),
            8,
            Choice((Text("<re…"), "…")),
        ),
        (Choice(("region", "b")), 7, Choice((Text("re…"), "…"))),
        (
            Tuple((Metavar("region"), Metavar("str")), " "),
            7,
            Tuple((Text("<reg…"), Text("…")), " "),
        ),
        (
            List(Choice(REGIONS), None),
            50,
            List(Choice(REGIONS[:4] + ("…",)), None),
        ),
        (List(Metavar("int"), ","), 6, List(Text("…"), ",")),
        (
            Tuple((Metavar("int"), Metavar("str"), Metavar("bool")), " "),
            12,
            Tuple((Metavar("int"), Text("…")), " "),
        ),
        (
            Tuple((Metavar("int"), Metavar("str")), " "),
            3,
            Tuple((Text("…"),), " "),
        ),
    ],
)
def test_truncate(node: Desc, width: int, expected: Desc):
    assert node.truncate(width) == expected


def test_truncate_returns_a_fitting_node_as_is():
    node = List(Choice(REGIONS), None)
    assert node.truncate(len(str(node))) is node


def test_truncated_list_renders_the_worked_example():
    truncated = str(List(Choice(REGIONS), None).truncate(50))
    assert truncated == "{region-00|region-01|region-02|region-03|…}[ ...]"
    assert len(truncated) == 49


def test_truncate_shortens_a_first_value_too_wide_to_keep_whole():
    truncated = str(Choice((List(Choice(REGIONS), None), Metavar("str"))).truncate(50))
    assert truncated == "{{region-00|region-01|region-02|…}[ ...]|…}"
    assert len(truncated) <= 50


MULTILINE_REGIONS = (
    "{\n" + "".join(f"  {r} |\n" for r in REGIONS[:-1]) + f"  {REGIONS[-1]}\n" + "}"
)


def test_multiline_choice_breaks_one_value_per_line(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=True, width=30):
        assert str(ctx.str(Choice(REGIONS))) == MULTILINE_REGIONS


def test_multiline_list_appends_its_tail_to_the_last_line(
    ctx: yuio.string.ReprContext,
):
    with ctx.with_settings(multiline=True, width=30):
        assert str(ctx.str(List(Choice(REGIONS), None))) == MULTILINE_REGIONS + "[ ...]"


def test_multiline_list_breaks_its_item_when_only_the_tail_overflows(
    ctx: yuio.string.ReprContext,
):
    # The item fits in 18 columns, the item with its tail doesn't.
    with ctx.with_settings(multiline=True, width=18):
        assert (
            str(ctx.str(List(Choice(("aaa", "bbb", "ccc")), None)))
            == "{\n  aaa |\n  bbb |\n  ccc\n}[ ...]"
        )


def test_multiline_choice_that_fits_stays_on_one_line(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=True, width=30):
        assert str(ctx.str(Choice(("a", "b")))) == "{a|b}"


def test_multiline_nested_choice_indents_one_level_deeper(
    ctx: yuio.string.ReprContext,
):
    node = Tuple((Choice(REGIONS), Metavar("int")), " ")
    with ctx.with_settings(multiline=True, width=30):
        rendered = str(ctx.str(node))
    assert rendered.startswith("{\n  region-00 |\n")
    assert rendered.endswith("\n} <int>")


def test_multiline_is_off_without_a_width(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=True, width=None):
        assert str(ctx.str(Choice(REGIONS))) == str(Choice(REGIONS))


def test_multiline_is_off_without_the_flag(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=False, width=30):
        assert str(ctx.str(Choice(REGIONS))) == str(Choice(REGIONS))


def test_multiline_nested_list_breaks_at_its_own_indent(
    ctx: yuio.string.ReprContext,
):
    node = Choice((List(Choice(REGIONS), None), Metavar("str")))
    expected = (
        "{\n  {\n"
        + "".join(f"    {r} |\n" for r in REGIONS[:-1])
        + f"    {REGIONS[-1]}\n"
        + "  }[ ...] |\n  <str>\n}"
    )
    with ctx.with_settings(multiline=True, width=30):
        assert str(ctx.str(node)) == expected


def test_multiline_nested_item_that_fits_its_indent_stays_on_one_line(
    ctx: yuio.string.ReprContext,
):
    node = Choice((Choice(("a", "b")), List(Choice(("c", "d")), ","), "x" * 20))
    with ctx.with_settings(multiline=True, width=30):
        assert str(ctx.str(node)) == (
            "{\n  a |\n  b |\n  {c|d}[,...] |\n  " + "x" * 20 + "\n}"
        )


def test_multiline_keeps_colors_and_nowrap_values(ctx: yuio.string.ReprContext):
    with ctx.with_settings(multiline=True, width=30):
        parts = list(ctx.str(Choice(REGIONS)))
    punct_color = ctx.get_color("hl/punct:sh-usage")
    metavar_color = ctx.get_color("hl/metavar:sh-usage")
    assert parts.count(NO_WRAP_START) == len(REGIONS)
    for punct in ("{", " |", "}"):
        assert parts[parts.index(punct) - 1] == punct_color
    i = parts.index(REGIONS[0])
    assert parts[i - 2 : i + 2] == [
        NO_WRAP_START,
        metavar_color,
        REGIONS[0],
        NO_WRAP_END,
    ]
