# Utilities (`yuio.util`)

```python
yuio.util.to_dash_case(msg: str, /) -> str
```

`CamelCase`/`snake_case` → `dash-case`; ASCII-only.

```python
>>> to_dash_case("SomeClass")
'some-class'
>>> to_dash_case("HTTP20XMLUberParser")
'http-20-xml-uber-parser'
```

```python
yuio.util.dedent(msg: str, /) -> str
```

Strips a triple-quote docstring's common leading indentation from the
second line onward, then strips overall leading/trailing whitespace and
appends a trailing `\n`. Meant for `__doc__`/similar literals, not general
text.

```python
yuio.util.find_docs(obj: Any, /) -> dict[str, str]
```

Extracts per-field/per-parameter documentation from a class body or
function signature by parsing its source with `ast`. For a class, a field's
doc can be authored as a preceding `#:` comment **or** a trailing string
literal right after the assignment — both are supported, and **if both are
present for the same field, the trailing string literal wins** (the comment
is only used when no trailing-literal doc was found; `util.py:225-237`). For a function, it
matches `#:` comments preceding each positional-only/positional/`*args`/
keyword-only parameter (this is how `@yuio.app.app`-decorated function
parameters and `Config` fields both get their `--help` text — app-cli.md).
Does not inspect `__init__` bodies or return per-method docs.
Results are cached per-object (`WeakKeyDictionary`).

```python
yuio.util.merge_dicts(merge_values: Callable[[V, V], V], /) -> Callable[[dict[K, V], dict[K, V]], dict[K, V]]
yuio.util.merge_dicts_opt(merge_values, /) -> Callable[[dict[K, V] | None, dict[K, V] | None], dict[K, V] | None]
```

Builds a dict-merging function for `field(merge=...)` (config.md): keys in
both dicts are combined with `merge_values(left_value, right_value)`, keys
in only one are copied as-is. Both variants already handle `None` at
runtime (a `None` operand short-circuits to a copy of the other side, or
`None` if both are `None`); `merge_dicts_opt` exists purely so the return
type accepts/returns `dict | None` for static typing — pick it when the
field itself is `Optional`.

```python
extra_env: dict[str, str] = yuio.config.field(
    default={}, merge=yuio.util.merge_dicts(lambda l, r: l | r),
)
```

`commonprefix(m: Collection[str]) -> str` — longest common string prefix
(`""` for an empty collection); used internally to build a `--foo-*`
placeholder when collapsing a help group (`cli.py:3267`).

`ClosedIO` — a `TextIO` that is closed immediately on construction; use as a
placeholder stream where an API requires a `TextIO` argument that should
never actually be read from or written to.

`UserString(str)` — base class for string-like wrapper types where every
string method (`split`, `strip`, `format`, slicing, `%`, `+`, ...) returns
another wrapped instance instead of plain `str` (unlike
`collections.UserString`, which loses the wrapper on most operations).
Add `__slots__` when subclassing (otherwise instances get a `__dict__`).
Override `_wrap(self, data: str) -> Self` to customize how results are
re-wrapped; default is `self.__class__(data)`.

```python
class Esc(yuio.util.UserString):
    __slots__ = ()
```

## See also

- `field(merge=...)`, config merge semantics — config.md.
- `find_docs`-driven `--help` text for App params and `Config` fields —
  app-cli.md.
