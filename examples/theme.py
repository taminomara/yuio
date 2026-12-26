import time

import yuio.io
import yuio.theme


class BlockProgressTheme(yuio.theme.DefaultTheme):
    # Make spinner faster.
    spinner_update_rate_ms = 100

    colors = {
        # Custom accent colors.
        "accent_color": "red",
        "accent_color_2": "magenta",
    }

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
        # By default, color of the first level heading is `accent_color`;
        # Reset it to `heading_color`.
        "heading[level=1]": "heading_color",
        # Progress bar for tasks.
        "task > bar > done": yuio.theme.GRADIENT(
            "term_bright_yellow", "term_bright_red"
        ),
    }


if __name__ == "__main__":
    yuio.io.setup(theme=BlockProgressTheme())

    yuio.io.heading("Theme with custom colors and decorations")

    with yuio.io.Task("Doing something") as task:
        time.sleep(4)

        for progress in range(101):
            task.progress(progress / 100)
            time.sleep(0.05)
