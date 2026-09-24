Require python

Set Shell "zsh"
Set Theme "Dark Pastel"
Set Framerate 24  # See https://github.com/charmbracelet/vhs/issues/88

Env "PYTHONSAFEPATH" "1"
Env "CI" ""
Env "GITHUB_ACTIONS" ""
Env "YUIO_FORCE_FULL_TERM_SUPPORT" "1"
Env "YUIO_THEME_PATH" "docs/source/_tapes/theme.json"

Hide
Type@0s "clear"
Enter
Wait
Show
