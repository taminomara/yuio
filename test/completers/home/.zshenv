# Skip global startup files (/etc/zprofile, /etc/zshrc, /etc/zlogin) so terminal
# shell-integration hooks can't inject escape sequences into the captured output.
unsetopt GLOBAL_RCS
