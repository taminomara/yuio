import time
import yuio.io
import yuio.theme
import yuio.app

class Theme(yuio.theme.DefaultTheme):
    spinner_update_rate_ms = 100
    rules = {
        # Custom progress bar symbols.
        "task > bar": [
            yuio.theme.BAR_START("|", ascii="["),
            yuio.theme.BAR_END("|", ascii="]"),
            yuio.theme.BAR_DONE("█"),
            yuio.theme.BAR_PENDING(" "),
            yuio.theme.BAR_TRANSITION("█▉▊▋▌▍▎▏ "),
        ],
        # Custom spinner sequence.
        "task[status=running]": yuio.theme.SPINNER("|||/-\\"),
    }

@yuio.app.app
def main():
    yuio.io.heading("Custom progress bar")

    with yuio.io.Task("Example task") as task:
        time.sleep(2)
        for i in range(100):
            task.progress(i, 100)
            time.sleep(0.05)

main.theme = Theme()

if __name__ == "__main__":
    main.run()
