# Error handling (`yuio.PrettyException`)

`yuio.PrettyException` is defined in **`yuio/__init__.py`, not
`yuio.util`**. Base class for pretty-printable exceptions whose message
supports `<c ...>` tags and `%`-args the same way `yuio.io.info`/`error` do:

```python
class MyError(yuio.PrettyException):
    pass

try:
    raise MyError("A formatted <c b>error message</c>")
except MyError as e:
    yuio.io.error_with_tb(e)
```

`__str__`/`__colorized_str__` render through `to_colorable()`; catch and
print via `yuio.io.error_with_tb`/`failure_with_tb` (io-output.md)
to get a formatted traceback alongside the pretty message.

## See also

- `yuio.io.error_with_tb`/`failure_with_tb` — io-output.md.
