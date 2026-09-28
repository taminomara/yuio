import yuio.app
import yuio.color
import yuio.io
import yuio.term
import yuio.theme

class Theme(yuio.theme.DefaultTheme):
    def for_term(
        self,
        term: yuio.term.Term,
        palette: yuio.term.TerminalPalette | None,
        /,
    ):
        theme = super().for_term(term, palette)

        if palette is None:
            return theme

        background = palette.background
        magenta = palette.magenta

        match palette.lightness:
            case yuio.term.Lightness.LIGHT:
                # Slightly darker than background.
                dark_magenta = magenta.match_luminosity(background.darken(0.2))
            case yuio.term.Lightness.DARK:
                # Slightly lighter than background.
                dark_magenta = magenta.match_luminosity(background.lighten(0.2))
            case _:
                # As dark as background.
                dark_magenta = magenta.match_luminosity(background)

        theme._set_color_if_not_overridden(
            "dark_magenta_bg", yuio.color.Color(back=dark_magenta)
        )

        return theme

@yuio.app.app
def main():
    yuio.io.info("This is a <c dark_magenta_bg>dark magenta background!</c>")

main.theme = Theme()

if __name__ == "__main__":
    main.run()
