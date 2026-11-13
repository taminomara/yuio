# Error handling (`yuio.PrettyException`, `AppError`)

`yuio.PrettyException` is defined in **`yuio/__init__.py`, not `yuio.util`**.
Base class for pretty-printable exceptions whose message supports `<c ...>` tags
and `%`-args the same way `yuio.io.info`/`error` do; a t-string `Template` is
accepted alone, in place of message + args:

```python
class MyError(yuio.PrettyException):
    pass

try:
    # any version: message + %-args
    raise MyError("A formatted <c b>error message</c> for `%s`", path)
    # 3.14+: t-string, passed alone
    raise MyError(t"A formatted <c b>error message</c> for `{path}`")
except MyError as e:
    yuio.io.error_with_tb(e)
```

`__str__`/`__colorized_str__` render through `to_colorable()`; catch and
print via `yuio.io.error_with_tb`/`failure_with_tb` (io-output.md)
to get a formatted traceback alongside the pretty message.

## Which exception to raise

`yuio.app.AppError` (subclass of `PrettyException`) is for runtime/business-logic
errors a command wants to report cleanly, without a traceback.
`yuio.parse.ParsingError` is the counterpart for input errors — raise it from a
custom parser/validator (`ValidatingParser._validate`, `Apply`, ..., parse.md)
when a *value* fails to parse or validate.

Subclass `AppError` per failure domain and catch the specific subclass at
whatever boundary needs to react — don't rely on string matching.

```python
class ConfigNotFoundError(yuio.app.AppError):
    pass

@yuio.app.app
def main():
    if not path.exists():
        raise ConfigNotFoundError("Config file `%s` does not exist", path)
```

**Convention: capitalize the message.** yuio's own errors read like sentences
("Config file `%s` does not exist", "Can't parse ...") — it does **not**
auto-capitalize, so start your own `AppError`/`ParsingError`/`PrettyException`
messages with a capital letter.

**Compose an error from a caught one by indenting it** with `yuio.string.Indent`
(the message is a `Colorable`, so the inner exception renders under a heading):

```python
try:
    deploy()
except DeployError as e:
    # 3.14+: t-string
    raise yuio.app.AppError(t"Deployment failed:\n{yuio.string.Indent(e)}") from e
    # any version: pass Indent(e) as a %s arg
    raise yuio.app.AppError("Deployment failed:\n%s", yuio.string.Indent(e)) from e
```

## How `App.run()` handles exceptions

`main.run()` catches everything and always calls `sys.exit`:

| Escaping exception | Printed via | Exit code |
|---|---|---|
| — (normal completion) | — | `0` |
| `yuio.cli.ArgumentError` (malformed CLI input, e.g. a missing required flag) | `yuio.io.raw` | `1` |
| `AppError`, `yuio.parse.ParsingError` | `yuio.io.failure` | `1` |
| `KeyboardInterrupt` | `yuio.io.failure` | `130` |
| any other exception | `yuio.io.failure_with_tb` | `3` |

Only the last row prints a traceback.

## Testing

Messages can carry `<c ...>` color tags and backtick code-spans;
`PrettyException.__str__` (which `AppError`/`ParsingError` inherit) strips all
markup down to plain text, so `pytest.raises(match=...)` can target the plain
substring. Because the exact wrapping/highlighting behavior isn't a stability
guarantee, keep `match=` patterns to short, markup-free substrings rather than
whole-message regexes.

## Warnings

`YuioWarning(RuntimeWarning)` is the base of yuio's own warning family;
`YuioDeprecationWarning` and `YuioPendingDeprecationWarning` also subclass the
matching stdlib class, so a stdlib-targeted `warnings.filterwarnings` catches
them. Filter on `yuio.YuioWarning` to silence or escalate everything yuio emits.

## See also

- `yuio.io.error_with_tb`/`failure_with_tb`, `<c ...>` tag and backtick syntax,
  routing `warnings` into logging — io-output.md.
- `ParsingError` from custom parsers and validators — parse.md.
- `App.is_dev_mode` and the rest of app wiring — app-cli.md.
