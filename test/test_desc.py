import pytest

from yuio.desc import Choice, Desc, List, Metavar, Text, Tuple


@pytest.mark.parametrize(
    ("node", "plain", "discardable"),
    [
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
    ],
)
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
    ],
)
def test_of_parses_metavar_spelling(value: str, expected: Desc):
    assert Desc.of(value) == expected
    assert not Desc.of(value).is_discardable()


def test_of_returns_a_node_as_is():
    node = Metavar("int", discardable=True)
    assert Desc.of(node) is node
