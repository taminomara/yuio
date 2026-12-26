import pytest

import yuio.doc
import yuio.md
import yuio.rst
import yuio.string
import yuio.term
import yuio.theme
from yuio.color import Color


def serialize_formatter_output(
    ast: yuio.doc.AstBase, lines: list[yuio.string.ColorizedString]
):
    result = "\n".join(map(str, lines))
    return f"{ast.dump()}\n\n----------\n\n{result}\n"


@pytest.fixture
def formatter(ctx):
    return yuio.doc.Formatter(ctx)


@pytest.fixture
def formatter_no_headings(ctx):
    return yuio.doc.Formatter(ctx, allow_headings=False)


class TestFormatterBasicText:
    def test_empty_document(self, formatter, file_regression):
        node = yuio.doc.Document(items=[])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_single_paragraph(self, formatter, file_regression):
        node = yuio.doc.Paragraph(items=["Simple text"])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_multiple_paragraphs(self, formatter, file_regression):
        node = yuio.doc.Document(
            items=[
                yuio.doc.Paragraph(items=["First paragraph"]),
                yuio.doc.Paragraph(items=["Second paragraph"]),
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "text_length",
        [50, 100, 200],
        ids=["short_wrap", "medium_wrap", "long_wrap"],
    )
    def test_paragraph_wrapping(self, formatter, text_length, file_regression):
        text = "A" * text_length
        node = yuio.doc.Paragraph(items=[text])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_empty_paragraph(self, formatter, file_regression):
        node = yuio.doc.Paragraph(items=[])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterTextRegions:
    def test_text_with_emphasis(self, formatter, file_regression):
        node = yuio.doc.Paragraph(
            items=[yuio.doc.HighlightedRegion("emphasized", color="em")]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_text_with_multiple_regions(self, formatter, file_regression):
        node = yuio.doc.Paragraph(
            items=[
                "normal ",
                yuio.doc.NoWrapRegion(yuio.doc.HighlightedRegion("code", color="code")),
                " text",
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_text_with_url_colors_supported(self, ctx, file_regression):
        formatter = yuio.doc.Formatter(ctx)
        node = yuio.doc.Paragraph(
            items=[yuio.doc.LinkRegion("link", url="https://example.com")]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_text_with_url_no_colors(self, term, theme, file_regression):
        term_no_colors = yuio.term.Term(
            term.ostream,
            color_support=yuio.term.ColorSupport.NONE,
            ostream_is_tty=False,
        )
        ctx = yuio.string.ReprContext(term=term_no_colors, theme=theme, width=20)
        formatter = yuio.doc.Formatter(ctx)
        node = yuio.doc.Paragraph(
            items=[yuio.doc.LinkRegion("link", url="https://example.com")]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_empty_text_region(self, formatter, file_regression):
        node = yuio.doc.Paragraph(items=[yuio.doc.HighlightedRegion("", color="em")])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterHeadings:
    @pytest.mark.parametrize("level", [1, 2, 3, 4, 5, 6], ids=lambda x: f"level_{x}")
    def test_heading_levels(self, formatter, level, file_regression):
        node = yuio.doc.Heading(items=["Heading"], level=level)
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_heading_with_allow_headings_false(
        self, formatter_no_headings, file_regression
    ):
        node = yuio.doc.Heading(items=["Title"], level=1)
        result = formatter_no_headings.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_empty_heading(self, formatter, file_regression):
        node = yuio.doc.Heading(items=[], level=1)
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_heading_with_inline_formatting(self, formatter, file_regression):
        node = yuio.doc.Heading(
            items=[yuio.doc.HighlightedRegion("Bold Title", color="strong")],
            level=1,
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterLists:
    def test_simple_bullet_list(self, formatter, file_regression):
        node = yuio.doc.List(
            items=[
                yuio.doc.ListItem(
                    items=[yuio.doc.Paragraph(items=["Item 1"])], number=None
                )
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_simple_numbered_list(self, formatter, file_regression):
        node = yuio.doc.List(
            items=[
                yuio.doc.ListItem(items=[yuio.doc.Paragraph(items=["Item"])], number=1)
            ],
            enumerator_kind=yuio.doc.ListEnumeratorKind.NUMBER,
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_empty_list(self, formatter, file_regression):
        node = yuio.doc.List(items=[])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_list_with_empty_items(self, formatter, file_regression):
        node = yuio.doc.List(items=[yuio.doc.ListItem(items=[], number=None)])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_nested_lists(self, formatter, file_regression):
        node = yuio.doc.List(
            items=[
                yuio.doc.ListItem(
                    items=[
                        yuio.doc.Paragraph(items=["Outer"]),
                        yuio.doc.List(
                            items=[
                                yuio.doc.ListItem(
                                    items=[yuio.doc.Paragraph(items=["Inner"])],
                                    number=None,
                                )
                            ]
                        ),
                    ],
                    number=None,
                )
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_nested_lists_indent(self, formatter, file_regression):
        node = yuio.doc.List(
            items=[
                yuio.doc.ListItem(
                    items=[
                        yuio.doc.List(
                            items=[
                                yuio.doc.ListItem(
                                    items=[yuio.doc.Paragraph(items=["First"])],
                                    number=1,
                                ),
                                yuio.doc.ListItem(
                                    items=[yuio.doc.Paragraph(items=["Second"])],
                                    number=2,
                                ),
                            ],
                            enumerator_kind=yuio.doc.ListEnumeratorKind.SMALL_LETTER,
                        ),
                    ],
                    number=1,
                )
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    @pytest.mark.parametrize(
        "enumerator_kind",
        [
            yuio.doc.ListEnumeratorKind.NUMBER,
            yuio.doc.ListEnumeratorKind.SMALL_LETTER,
            yuio.doc.ListEnumeratorKind.CAPITAL_LETTER,
            yuio.doc.ListEnumeratorKind.SMALL_ROMAN,
            yuio.doc.ListEnumeratorKind.CAPITAL_ROMAN,
        ],
        ids=[
            "number",
            "small_letter",
            "capital_letter",
            "small_roman",
            "capital_roman",
        ],
    )
    def test_different_enumerator_kinds(
        self, formatter, enumerator_kind, file_regression
    ):
        node = yuio.doc.List(
            items=[
                yuio.doc.ListItem(items=[yuio.doc.Paragraph(items=["A"])], number=1),
                yuio.doc.ListItem(items=[yuio.doc.Paragraph(items=["B"])], number=2),
                yuio.doc.ListItem(items=[yuio.doc.Paragraph(items=["C"])], number=3),
            ],
            enumerator_kind=enumerator_kind,
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_list_starting_non_one(self, formatter, file_regression):
        node = yuio.doc.List(
            items=[
                yuio.doc.ListItem(items=[yuio.doc.Paragraph(items=["A"])], number=5),
                yuio.doc.ListItem(items=[yuio.doc.Paragraph(items=["B"])], number=6),
            ],
            enumerator_kind=yuio.doc.ListEnumeratorKind.NUMBER,
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_multi_paragraph_list_items(self, formatter, file_regression):
        node = yuio.doc.List(
            items=[
                yuio.doc.ListItem(
                    items=[
                        yuio.doc.Paragraph(items=["First"]),
                        yuio.doc.Paragraph(items=["Second"]),
                    ],
                    number=1,
                ),
                yuio.doc.ListItem(
                    items=[
                        yuio.doc.Paragraph(items=["Third"]),
                    ],
                    number=2,
                ),
            ],
            enumerator_kind=yuio.doc.ListEnumeratorKind.NUMBER,
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_list_with_wide_markers(self, formatter, file_regression):
        items = [
            yuio.doc.ListItem(items=[yuio.doc.Paragraph(items=[f"Item {i}"])], number=i)
            for i in range(98, 102)
        ]
        node = yuio.doc.List(
            items=items, enumerator_kind=yuio.doc.ListEnumeratorKind.NUMBER
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterQuotes:
    def test_simple_quote(self, formatter, file_regression):
        node = yuio.doc.Quote(items=[yuio.doc.Paragraph(items=["Quoted text"])])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_empty_quote(self, formatter, file_regression):
        node = yuio.doc.Quote(items=[])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_nested_quotes(self, formatter, file_regression):
        node = yuio.doc.Quote(
            items=[yuio.doc.Quote(items=[yuio.doc.Paragraph(items=["Inner quote"])])]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_quote_with_multiple_paragraphs(self, formatter, file_regression):
        node = yuio.doc.Quote(
            items=[
                yuio.doc.Paragraph(items=["P1"]),
                yuio.doc.Paragraph(items=["P2"]),
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterAdmonitions:
    @pytest.mark.parametrize(
        "admonition_type",
        ["note", "warning", "error", "tip", "caution"],
        ids=lambda x: f"type_{x}",
    )
    def test_standard_admonition_types(
        self, formatter, admonition_type, file_regression
    ):
        node = yuio.doc.Admonition(
            title=["Title"],
            items=[yuio.doc.Paragraph(items=["Content"])],
            type=admonition_type,
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_admonition_with_custom_title(self, formatter, file_regression):
        node = yuio.doc.Admonition(
            title=["Custom Title"],
            items=[yuio.doc.Paragraph(items=["Content"])],
            type="note",
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_empty_admonition(self, formatter, file_regression):
        node = yuio.doc.Admonition(title=["Title"], items=[], type="note")
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_admonition_empty_title(self, formatter, file_regression):
        node = yuio.doc.Admonition(
            title=[], items=[yuio.doc.Paragraph(items=["Content"])], type="note"
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_admonition_multiple_paragraphs(self, formatter, file_regression):
        node = yuio.doc.Admonition(
            title=["Note"],
            items=[
                yuio.doc.Paragraph(items=["P1"]),
                yuio.doc.Paragraph(items=["P2"]),
            ],
            type="note",
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterCodeBlocks:
    def test_simple_code_block(self, formatter, file_regression):
        node = yuio.doc.Code(lines=["def foo():", "    pass"], syntax="python")
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_code_block_unknown_syntax(self, formatter, file_regression):
        node = yuio.doc.Code(lines=["code"], syntax="unknown-lang")
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_empty_code_block(self, formatter, file_regression):
        node = yuio.doc.Code(lines=[], syntax="python")
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_code_block_with_blank_lines(self, formatter, file_regression):
        node = yuio.doc.Code(lines=["line1", "", "", "line2"], syntax="")
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_very_long_code_line(self, formatter, file_regression):
        node = yuio.doc.Code(lines=["x" * 200], syntax="")
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterFootnotes:
    def test_simple_footnote(self, formatter, file_regression):
        node = yuio.doc.Footnote(
            marker="1", items=[yuio.doc.Paragraph(items=["Note text"])]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_footnote_long_marker(self, formatter, file_regression):
        node = yuio.doc.Footnote(
            marker="[note-123]", items=[yuio.doc.Paragraph(items=["Text"])]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_footnote_container(self, formatter, file_regression):
        node = yuio.doc.FootnoteContainer(
            items=[
                yuio.doc.Footnote(marker="1", items=[yuio.doc.Paragraph(items=["A"])]),
                yuio.doc.Footnote(marker="2", items=[yuio.doc.Paragraph(items=["B"])]),
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_empty_footnote(self, formatter, file_regression):
        node = yuio.doc.Footnote(marker="1", items=[])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterOtherElements:
    def test_thematic_break(self, formatter, file_regression):
        node = yuio.doc.ThematicBreak()
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_raw_colorized_string(self, formatter, file_regression):
        node = yuio.doc.Raw(raw=yuio.string.ColorizedString("pre-formatted text"))
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_no_headings_wrapper(self, formatter, file_regression):
        node = yuio.doc.NoHeadings(items=[yuio.doc.Heading(items=["Title"], level=1)])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterIndentationAndWidth:
    def test_very_narrow_width(self, term, theme, file_regression):
        ctx = yuio.string.ReprContext(term=term, theme=theme, width=10)
        formatter = yuio.doc.Formatter(ctx)
        node = yuio.doc.Paragraph(items=["This is a long paragraph that will wrap"])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_very_wide_width(self, term, theme, file_regression):
        ctx = yuio.string.ReprContext(term=term, theme=theme, width=1000)
        formatter = yuio.doc.Formatter(ctx)
        node = yuio.doc.Paragraph(items=["This is a normal paragraph"])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_complex_nested_indentation(self, formatter, file_regression):
        node = yuio.doc.Quote(
            items=[
                yuio.doc.List(
                    items=[
                        yuio.doc.ListItem(
                            items=[
                                yuio.doc.Quote(
                                    items=[yuio.doc.Paragraph(items=["Text"])]
                                )
                            ],
                            number=None,
                        )
                    ]
                )
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_long_nowrap_text(self, formatter, file_regression):
        node = yuio.doc.Paragraph(items=[yuio.doc.NoWrapRegion("x" * 200)])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterSeparatorLogic:
    def test_first_element_in_document(self, formatter, file_regression):
        node = yuio.doc.Document(items=[yuio.doc.Heading(items=["Title"], level=1)])
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_multiple_headings_succession(self, formatter, file_regression):
        node = yuio.doc.Document(
            items=[
                yuio.doc.Heading(items=["First"], level=1),
                yuio.doc.Heading(items=["Second"], level=2),
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )

    def test_mixed_empty_non_empty_items(self, formatter, file_regression):
        node = yuio.doc.Document(
            items=[
                yuio.doc.Paragraph(items=[]),
                yuio.doc.Paragraph(items=["Text"]),
                yuio.doc.Paragraph(items=[]),
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


class TestFormatterIntegration:
    def test_complete_document_structure(self, formatter, file_regression):
        node = yuio.doc.Document(
            items=[
                yuio.doc.Heading(items=["Document Title"], level=1),
                yuio.doc.Paragraph(items=["Introduction paragraph."]),
                yuio.doc.Heading(items=["Section 1"], level=2),
                yuio.doc.Paragraph(items=["Section content."]),
                yuio.doc.List(
                    items=[
                        yuio.doc.ListItem(
                            items=[yuio.doc.Paragraph(items=["Item 1"])], number=1
                        ),
                        yuio.doc.ListItem(
                            items=[yuio.doc.Paragraph(items=["Item 2"])], number=2
                        ),
                    ],
                    enumerator_kind=yuio.doc.ListEnumeratorKind.NUMBER,
                ),
                yuio.doc.Quote(items=[yuio.doc.Paragraph(items=["A quote."])]),
                yuio.doc.Admonition(
                    title=["Note"],
                    items=[yuio.doc.Paragraph(items=["Important!"])],
                    type="note",
                ),
                yuio.doc.Code(
                    lines=["def example():", "    return True"], syntax="python"
                ),
                yuio.doc.ThematicBreak(),
                yuio.doc.FootnoteContainer(
                    items=[
                        yuio.doc.Footnote(
                            marker="1", items=[yuio.doc.Paragraph(items=["Footnote 1"])]
                        )
                    ]
                ),
            ]
        )
        result = formatter.format(node)
        file_regression.check(
            serialize_formatter_output(node, result), encoding="utf-8"
        )


def _runs(lines):
    # (text, color) for each run of one color; a run never spans two lines.
    runs = []
    for line in lines:
        color, first = Color.NONE, len(runs)
        for part in line:
            if isinstance(part, Color):
                color = part
            elif isinstance(part, str) and part:
                if len(runs) > first and runs[-1][1] == color:
                    runs[-1] = (runs[-1][0] + part, color)
                else:
                    runs.append((part, color))
    return runs


class _Blocks(yuio.theme.Theme):
    colors = {
        "red": Color.FORE_RED,
        "green": Color.FORE_GREEN,
        "blue": Color.FORE_BLUE,
        "yellow": Color.FORE_YELLOW,
        "magenta": Color.FORE_MAGENTA,
        "cyan": Color.FORE_CYAN,
        "bold": Color.STYLE_BOLD,
    }
    rules = {
        "doc > paragraph": "red",
        "heading": "green",
        "heading[level=2]": yuio.theme.MARKER("## "),
        "heading > marker": "blue",
        "list > item": yuio.theme.MARKER("- "),
        "item > marker": "yellow",
        "item > paragraph": "magenta",
        "quote": ["bold", yuio.theme.MARKER("| ")],
        "quote > marker": "cyan",
        "break": ["cyan", yuio.theme.BREAK("~~~")],
        "break > marker": "red",
        "codeblock": ["blue", yuio.theme.MARKER(": ")],
        "codeblock > marker": "yellow",
        "admonition[kind=tip] > title": "magenta",
        "admonition[kind=tip] > body": yuio.theme.MARKER("! "),
        "body > marker": "red",
        "footnote > marker": "green",
    }


def _format(node, **kwargs):
    ctx = yuio.string.ReprContext.make_dummy(theme=_Blocks())
    return yuio.doc.Formatter(ctx, **kwargs).format(node)


_BLOCKS = (
    "## Title\n\ntext\n\n- item\n\n> quoted\n\n---\n\n"
    "```text\ncode\n```\n\n```{tip}\nhint\n```\n"
)


class TestFormatterScopes:
    @pytest.mark.parametrize(
        "run",
        [
            ("## ", Color.FORE_BLUE),
            ("Title", Color.FORE_GREEN),
            ("text", Color.FORE_RED),
            ("- ", Color.FORE_YELLOW),
            ("item", Color.FORE_MAGENTA),
            ("| ", Color.FORE_CYAN | Color.STYLE_BOLD),
            ("quoted", Color.STYLE_BOLD),
            ("~~~", Color.FORE_CYAN),
            (": ", Color.FORE_YELLOW),
            ("code", Color.FORE_BLUE),
            ("Tip", Color.FORE_MAGENTA),
            ("! ", Color.FORE_RED),
        ],
    )
    def test_blocks_open_their_scopes(self, run):
        assert run in _runs(_format(yuio.md.parse(_BLOCKS)))

    def test_headings_off_render_as_paragraphs(self):
        lines = _format(yuio.md.parse("## Title"), allow_headings=False)
        assert _runs(lines) == [("Title", Color.FORE_RED)]

    def test_a_list_item_outside_a_list_has_its_marker(self):
        item = yuio.doc.ListItem(items=[yuio.doc.Paragraph(items=["x"])], number=None)
        assert _runs(_format(item)) == [
            ("- ", Color.FORE_YELLOW),
            ("x", Color.FORE_MAGENTA),
        ]

    def test_a_heading_with_no_marker_rule_has_no_marker(self):
        lines = _format(yuio.doc.Heading(items=["Deep"], level=7))
        assert _runs(lines) == [("Deep", Color.FORE_GREEN)]

    def test_both_footnote_markers_take_the_marker_color(self):
        text = yuio.doc.Paragraph(items=["a"])
        node = yuio.doc.FootnoteContainer(
            items=[
                yuio.doc.Footnote(marker="1", items=[text]),
                yuio.doc.Footnote(marker="[long]", items=[text]),
            ]
        )
        runs = _runs(_format(node))
        assert ("1   ", Color.FORE_GREEN) in runs
        assert ("[long]", Color.FORE_GREEN) in runs

    def test_a_document_renders_inside_the_open_scope(self):
        class _Outer(yuio.theme.Theme):
            colors = {"red": Color.FORE_RED}
            rules = {"outer doc paragraph": "red"}

        ctx = yuio.string.ReprContext.make_dummy(theme=_Outer())
        with ctx.scope("outer"):
            node = ctx._scope
            lines = yuio.doc.Formatter(ctx).format(yuio.doc.Paragraph(items=["text"]))
            assert ctx._scope is node
        assert _runs(lines) == [("text", Color.FORE_RED)]

    def test_emphasis_in_a_block_keeps_the_block_color_under_a_tint(self):
        class _Note(yuio.theme.Theme):
            colors = {"green": Color.FORE_GREEN}
            rules = {"admonition[kind=note] > body": "green"}

        ctx = yuio.string.ReprContext.make_dummy(theme=_Note())
        with ctx.scope(Color.FORE_RED):
            node = yuio.md.parse("```{note}\n*x*\n```")
            lines = yuio.doc.Formatter(ctx).format(node)
        assert ("x", Color.FORE_GREEN) in _runs(lines)


_ROLES_RST = (
    ":flag:`--x` :foo:`y` :menuselection:`A --> B` :literal:`l`\n\n"
    ":flag:`--d`\n   Defined.\n"
)


@pytest.mark.parametrize(
    "run",
    [
        ("--x", Color.FORE_CYAN),
        ("y", Color.STYLE_BOLD),
        ("A → B", Color.FORE_CYAN),
        ("l", Color.STYLE_ITALIC),
        ("--d", Color.FORE_CYAN | Color.STYLE_BOLD),
    ],
)
def test_the_default_theme_colors_each_role(run):
    ctx = yuio.string.ReprContext.make_dummy(
        theme=yuio.theme.DefaultTheme(), color_support=yuio.term.ColorSupport.ANSI_TRUE
    )
    assert run in _runs(yuio.doc.Formatter(ctx).format(yuio.rst.parse(_ROLES_RST)))


class _Roles(yuio.theme.Theme):
    colors = {
        "red": Color.FORE_RED,
        "green": Color.FORE_GREEN,
        "blue": Color.FORE_BLUE,
        "yellow": Color.FORE_YELLOW,
        "magenta": Color.FORE_MAGENTA,
        "cyan": Color.FORE_CYAN,
        "underline": Color.STYLE_UNDERLINE,
        "code": Color.STYLE_BOLD,
    }
    rules = {
        "role[name=flag]": "red",
        "role[name=foo]": "yellow",
        "role[name=guilabel] > accelerator": "underline",
        "role[name=samp] > variable": "green",
        "role[name=menuselection]": yuio.theme.SEPARATOR(" > ", ascii=" / "),
        "role[name=menuselection] > sep": "yellow",
        "link": "magenta",
        "paragraph em": "cyan",
        "em role": "blue",
    }


def _render_rst(theme, rst, **kwargs):
    ctx = yuio.string.ReprContext.make_dummy(theme=theme, **kwargs)
    return yuio.doc.Formatter(ctx).format(yuio.rst.parse(rst))


class TestInlineScopes:
    @pytest.mark.parametrize(
        ("rst", "run"),
        [
            pytest.param(":flag:`--x`", ("--x", Color.FORE_RED), id="known-role"),
            pytest.param(
                ":bar:`y`", ("y", Color.STYLE_BOLD), id="unknown-role-is-code"
            ),
            pytest.param(
                ":foo:`y`",
                ("y", Color.FORE_YELLOW | Color.STYLE_BOLD),
                id="unknown-role-with-a-rule",
            ),
            pytest.param(
                ":a+b:`y`", ("y", Color.STYLE_BOLD), id="role-name-no-selector-tests"
            ),
            pytest.param(
                ":guilabel:`&File`", ("F", Color.STYLE_UNDERLINE), id="accelerator"
            ),
            pytest.param(":samp:`a{b}`", ("{b}", Color.FORE_GREEN), id="variable"),
            pytest.param(
                ":menuselection:`A --> B`", (" > ", Color.FORE_YELLOW), id="separator"
            ),
            pytest.param(
                "`link <https://x.y>`_",
                ("link [https://x.y]", Color.FORE_MAGENTA),
                id="link",
            ),
            pytest.param("*e*", ("e", Color.FORE_CYAN), id="emphasis"),
        ],
    )
    def test_inline_regions_open_their_scopes(self, rst, run):
        assert run in _runs(_render_rst(_Roles(), rst))

    def test_a_region_nested_in_emphasis_sees_the_em_scope(self):
        ctx = yuio.string.ReprContext.make_dummy(theme=_Roles())
        lines = yuio.doc.Formatter(ctx).format(yuio.md.parse("*a `x` b*"))
        assert ("x", Color.FORE_BLUE) in _runs(lines)

    def test_an_unknown_role_is_code_over_its_surroundings(self):
        class _Around(yuio.theme.Theme):
            colors = {"blue": Color.FORE_BLUE, "code": Color.STYLE_BOLD}
            rules = {"paragraph": "blue"}

        runs = _runs(_render_rst(_Around(), ":bar:`y`"))
        assert ("y", Color.FORE_BLUE | Color.STYLE_BOLD) in runs

    def test_a_rule_for_code_in_a_role_restyles_unknown_roles_only(self):
        class _Unknown(yuio.theme.Theme):
            colors = {"red": Color.FORE_RED, "green": Color.FORE_GREEN}
            rules = {"role code": "green", "role[name=flag]": "red"}

        runs = _runs(_render_rst(_Unknown(), ":bar:`y` :flag:`--x`"))
        assert ("y", Color.FORE_GREEN) in runs
        assert ("--x", Color.FORE_RED) in runs

    def test_the_menu_separator_has_an_ascii_form(self):
        lines = _render_rst(_Roles(), ":menuselection:`A --> B`", is_unicode=False)
        assert str(lines[0]) == "A / B"

    def test_a_region_color_that_is_not_names_raises(self):
        ctx = yuio.string.ReprContext.make_dummy()
        doc = yuio.doc.Document(
            items=[
                yuio.doc.Paragraph(
                    items=[yuio.doc.HighlightedRegion("x", color="role/flag")]
                )
            ]
        )
        with pytest.raises(ValueError):
            yuio.doc.Formatter(ctx).format(doc)

    def test_region_reprs(self):
        assert (
            repr(yuio.doc.HighlightedRegion("x", color="em"))
            == "HighlightedRegion(content=['x'], color='em')"
        )
        assert (
            repr(yuio.doc.HighlightedRegion("x", role="cli:flag"))
            == "HighlightedRegion(content=['x'], color='', role='cli:flag')"
        )
        assert yuio.doc._process_role("x", "py:class") == yuio.doc.NoWrapRegion(
            yuio.doc.HighlightedRegion("x", color="code", role="py:class")
        )
        assert (
            repr(yuio.doc.DecorationRegion(yuio.theme.SEPARATOR))
            == "DecorationRegion(content=[], slot=<TextSlot SEPARATOR>)"
        )


class TestRoles:
    """Tests for @_role decorated functions and role processing."""

    @pytest.mark.parametrize(
        ("role_name", "text"),
        [
            ("flag", "value"),
            ("code", "snippet"),
            ("literal", "text"),
            ("math", "x^2"),
            ("abbr", "ABBR (Description)"),
            ("command", "ls -la"),
            ("dfn", "term"),
            ("mailheader", "Content-Type"),
            ("makevar", "CFLAGS"),
            ("mimetype", "text/plain"),
            ("newsgroup", "comp.lang.python"),
            ("program", "python"),
            ("regexp", "[a-z]+"),
            ("cve", "CVE-2021-1234"),
            ("cwe", "CWE-89"),
            ("pep", "PEP-8"),
            ("rfc", "RFC-2616"),
            ("manpage", "ls(1)"),
            ("kbd", "Ctrl+C"),
            ("any", "module.Class"),
            ("any", "~module.Class"),
            ("any", ".Class"),
            ("any", "~.Class"),
            ("any", "custom title <module.Class>"),
            ("doc", "getting_started"),
            ("download", "file.zip"),
            ("envvar", "PATH"),
            ("keyword", "async"),
            ("numref", "fig:example"),
            ("option", "--verbose"),
            ("cmdoption", "--help"),
            ("ref", "section_name"),
            ("term", "glossary_term"),
            ("token", "if"),
            ("eq", "ref"),
            ("cli:cfg", "server.host"),
            ("cli:field", "user.name"),
            ("cli:field", "~user.name"),
            ("cli:field", ".name"),
            ("cli:field", "~.name"),
            ("cli:obj", "obj.attr"),
            ("cli:env", "HOME.path"),
            ("cli:any", "any.thing"),
            ("cli:cmd", "command subcommand"),
            ("cli:cmd", "~command sub subcommand"),
            ("cli:cmd", "~command sub\\\\ subcommand"),
            ("cli:cmd", "~command \\<sub subcommand>"),
            ("cli:cmd", "~command 1 (sub subcommand)"),
            ("cli:cmd", "~command 2 [sub subcommand]"),
            ("cli:cmd", "~command 3 {sub subcommand}"),
            ("cli:cmd", "~command 4 'sub subcommand'"),
            ("cli:cmd", "~command 5 'sub \\\\' subcommand'"),
            ("cli:cmd", ". subcommand"),
            ("cli:cmd", ".subcommand"),
            ("cli:flag", "--verbose"),
            ("cli:arg", "<filename>"),
            ("cli:arg", "cmd \\<filename>"),
            ("cli:arg", "cmd <filename>"),
            ("cli:opt", "--option=value"),
            ("cli:cli", "tool command"),
            ("guilabel", "File"),
            ("guilabel", "&File"),
            ("guilabel", "&File && More"),
            ("guilabel", "A&B&C"),
            ("menuselection", "File"),
            ("menuselection", "File --> Edit"),
            ("menuselection", "File --> Edit --> Copy"),
            ("menuselection", "&File --> &Edit"),
            ("file", "/path/to/file"),
            ("file", "/path/{variable}"),
            ("file", "/path/{var1}/mid/{var2}"),
            ("file", "/path/\\{escaped\\}"),
            ("file", "/path/{var{brace}inside}"),
            ("file", "/path/{}"),
            ("file", "{"),
            ("samp", "text"),
            ("samp", "text{var}"),
            ("samp", "{var1}{var2}"),
            ("samp", "text\\{escaped\\}"),
            ("unknown_role", "text"),
            ("my:custom:role", "text <target>"),
        ],
    )
    def test_roles(self, role_name, text, file_regression):
        result = yuio.doc._process_role(text, role_name)
        file_regression.check(
            f"Role: {role_name}\nText: {text}\nResult: {result}\n",
            encoding="utf-8",
        )


def parse_with_directive(doc_format: str, directive: str) -> yuio.doc.Document:
    if doc_format == "md":
        src = f"Before\n\n```{{{directive}}}\nInside\n```\n\nAfter"
        return yuio.md.MdParser().parse(src)
    else:
        src = f"Before\n\n.. {directive}::\n\n   Inside\n\nAfter"
        return yuio.rst.RstParser().parse(src)


def paragraph_texts(document: yuio.doc.Document) -> list[str]:
    return [
        "".join(item for item in node.items if isinstance(item, str))
        for node in document.items
        if isinstance(node, yuio.doc.Paragraph)
    ]


@pytest.mark.parametrize("doc_format", ["md", "rst"])
class TestConditionalDirectives:
    """Tests for directives whose meaning inverts between CLI and Sphinx."""

    @pytest.mark.parametrize("directive", ["if-not-sphinx", "if-opt-doc"])
    def test_content_kept_outside_sphinx(self, doc_format, directive):
        document = parse_with_directive(doc_format, directive)
        assert paragraph_texts(document) == ["Before", "Inside", "After"]

    @pytest.mark.parametrize("directive", ["if-sphinx", "if-not-opt-doc"])
    def test_content_dropped_outside_sphinx(self, doc_format, directive):
        document = parse_with_directive(doc_format, directive)
        assert paragraph_texts(document) == ["Before", "After"]

    def test_cut_truncates_the_rest_of_the_document(self, doc_format):
        document = parse_with_directive(doc_format, "cut-if-not-sphinx")
        assert paragraph_texts(document) == ["Before"]
