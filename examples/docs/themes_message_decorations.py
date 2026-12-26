import yuio.io
import yuio.theme
import yuio.app

class Theme(yuio.theme.DefaultTheme):
    rules = {
        "heading[level=1]": yuio.theme.MARKER("=> "),
        "msg[tag=info]": yuio.theme.MARKER("-> "),
    }

@yuio.app.app
def main():
    yuio.io.heading("Custom decorations")
    yuio.io.info("This is an info message")

main.theme = Theme()

if __name__ == "__main__":
    main.run()
