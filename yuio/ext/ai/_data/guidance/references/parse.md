# Parsing & validation (`yuio.parse` + `yuio.ty`)

Everything below is `yuio.parse` unless stated otherwise. Examples assume
`from yuio.parse import *` (or use `yuio.parse.X`).

## Parser basics — `parse`/`parse_many`/`parse_config`/`post_validate`

Every parser is a `Parser[T]`, with four public entry points — `parse`,
`parse_config`, `post_validate` are `@final`; `parse_many` is a non-final
template method (subclasses override `parse_many_with_ctx`):

```python
parser.parse(value: str, /) -> T                    # from a CLI arg / raw string
parser.parse_many(value: Sequence[str], /) -> T      # from pre-split items (collections only)
parser.parse_config(value: object, /) -> T           # from a JSON/YAML/TOML-loaded value
parser.post_validate(value: object, /) -> None       # recurse into nested Configs, run cross-field checks
```

All raise `ParsingError` on failure. `parse_many` raises `RuntimeError` if the
parser doesn't support it (check `parser.supports_parse_many()` first — scalar
parsers like `Int()` don't).

```python
>>> parser = Set(Int())
>>> parser.parse_many(['1', '2', '3'])
{1, 2, 3}
>>> import json
>>> parser.parse_config(json.loads('[1, 2, 3]'))
{1, 2, 3}
```

## The parser catalog

Value parsers, zero-arg constructors unless noted:

- `Str`, `Int`, `Float`, `Bool`, `Decimal`, `Fraction`.
- `DateTime`, `Date`, `Time`, `TimeDelta`, `Seconds` (`Seconds` subclasses
  `TimeDelta`, parses ints/floats as a number of seconds).
- `Enum(enum_type, /, *, by_name=None, to_dash_case=None, doc_inline=None)`,
  `Literal(*values)` — dispatch (by name vs. by value, dash-case) is normally
  driven by class-level markers (`__yuio_by_name__`, `__yuio_to_dash_case__`)
  on the enum, overridable via these kwargs. Full marker mechanics — the
  *Enum & `Config` class-level markers* section below.
- `Path(*, extensions=None)`, `NonExistentPath`, `ExistingPath` — all return
  `pathlib.Path`. `File` and `Dir` extend `Path` and only require that an
  *existing* path is a regular file or a directory — a missing path passes, so
  they suit output locations. `File` keeps the `extensions` param (e.g.
  `File(extensions=[".json"])`); `Dir` drops it and completes directory names.
  `ExistingFile`/`ExistingDir` add a must-exist check; `NonExistentFile`/
  `NonExistentDir` require the path to be absent. `GitRepo` extends
  `ExistingDir` (adds a `.git` subdirectory check).
- `Json(inner: Parser[T] | None = None, /)` — JSON-decodes the string, then
  (if `inner` given) re-validates the decoded value through
  `inner.parse_config_with_ctx`.
- Collections: `List(inner, /, *, delimiter=None)`, `Set(...)`,
  `FrozenSet(...)`, `Dict(key, value, /, *, delimiter=None, pair_delimiter=":")`,
  `Tuple(*parsers, delimiter=None)` (fixed arity). `delimiter=None` splits on
  whitespace.
- `Optional(inner, /)`; `Union(*parsers)` — order matters, see Pitfalls.
- `Secret(inner, /)` — wraps the result in `SecretValue`, masks the `ask()`
  widget and scrubs error messages (see `fallback_msg` below). Full
  `SecretValue`/`SecretString` semantics and the masked-`ask` flow —
  `secrets.md`.

Base classes for building custom parsers: `PartialParser` (abstract root),
`Parser` (adds `parse`/`parse_many`/`parse_config`/`post_validate`),
`ValueParser` (single scalar value — implement `parse_with_ctx`,
`parse_config_with_ctx`, `to_json_schema`, `to_json_value`),
`WrappingParser`/`MappingParser` (wrap one inner parser), `ValidatingParser`
(wrap + validate, see below), `CollectionParser` (split → parse each → build
via a `ctor`).

Contexts, used when raising `ParsingError` from a custom `parse_with_ctx`/
`parse_config_with_ctx` override (pass as `ctx=`):
`StrParsingContext(content, /, *, n_arg=None)` tracks position in the source
string; `ConfigParsingContext(value, /, *, parent=None, key=None, desc=None)`
tracks a JSON-path-like path through a config.

## Validators (wrap another parser, same output type)

`Bound`, `LenBound`, `OneOf(inner, values, /)` are classes.

`Regex(inner, regex, /, *, group=0)` is a module-level factory function
returning `Parser[str]` — not a class, same pattern as `Gt`/`Ge` below.
`regex` is positional-only.

**`Gt`/`Ge`/`Lt`/`Le` and `LenGt`/`LenGe`/`LenLt`/`LenLe` are module-level
factory functions, not classes** — they return `Bound[Cmp]` / `LenBound[Sz]`:

```python
Gt(Int(), 0)            # Bound[int], requires value > 0
LenGe(List(Str()), 1)   # LenBound[list[str]], requires len(value) >= 1
```

`Bound(inner, /, *, lower=None, lower_inclusive=None, upper=None, upper_inclusive=None)`
— `lower`/`lower_inclusive` are mutually exclusive (same for the upper pair).
`LenBound` takes identical kwargs but bounds `len(value)` instead of `value`.

`OneOf(inner, values, /)` checks membership in a fixed collection — for
parsing enum members or `Literal[...]` type hints, use `Enum`/`Literal`
instead; `OneOf` validates an already-parsed value.

## Auxiliary combinators — `Map`, `Apply`, `Lower`/`Upper`/`CaseFold`/`Strip`, `WithMeta`

`Map(inner, fn, rev=None, /)` transforms the parsed value. **Give `rev`
whenever the value must round-trip through `describe_value`/`to_json_value`**
— without it those show the mapped (not source) form. `to_json_schema` is
unaffected by `rev`: it always forwards to the inner parser and reflects the
source type:

```python
>>> parser = Map(Int(), lambda x: 2 ** x, lambda x: int(math.log2(x)))
>>> parser.parse("10")
1024
>>> parser.describe_value(1024)
'10'
```

`Apply(inner, fn, /)` runs `fn` for its side effect and returns `inner`'s value
unchanged; `fn` rejects by raising `ParsingError`, not by returning a
replacement.

`Lower(inner, /)`, `Upper(inner, /)`, `CaseFold(inner, /)`, `Strip(inner, /)`
are module-level functions, not classes — same pattern as `Regex`/`Gt` above.
Each returns `Map(inner, str.lower)` (resp. `str.upper`/`str.casefold`/
`str.strip`); all also work as partial parsers (call with zero args inside
`Annotated`).

`WithMeta(inner, /, *, desc=None, completer=MISSING)` overrides the
CLI/widget hint text and/or completer of a wrapped parser — `completer=None`
disables completion, omitting the kwarg keeps the inner parser's completer.
**Canonical location is `yuio.parse`, not `yuio.complete`.**

## Composition, `Annotated`, and `from_type_hint`

Any validator/combinator can take an explicit inner parser, or be built as a
**partial parser** (inner omitted) and placed in `Annotated`, where Yuio
derives the inner parser from the type hint:

```python
>>> ident = Regex(Str(), r'^[a-zA-Z_][a-zA-Z0-9_]*$')
>>> idents = LenGe(List(ident), 1)          # non-empty list of identifiers
>>> idents.parse('sys os enum dataclasses')
['sys', 'os', 'enum', 'dataclasses']
```

```python
from typing import Annotated

class AppConfig(yuio.config.Config):
    count: Annotated[int, Gt(0)] = 1        # Gt(0) here is partial: no inner parser given
```

`from_type_hint(ty, /) -> Parser[T]` derives a full parser from a type hint —
this is what `Config`/`field()`/`app()` call internally:

```python
>>> from_type_hint(list[int] | None)
Optional(List(Int))
```

Register a converter for a new type (e.g. a `NewType`) with
`register_type_hint_conversion`, usable bare or as
`@register_type_hint_conversion(uses_delim=True)`. The callback receives
`(ty, origin, args)` and returns a `Parser` or `None`:

```python
@register_type_hint_conversion
def my_type_conversion(ty, origin, args):
    if ty is MyType:
        return MyTypeParser()
    return None
```

If the converter builds a collection parser, request a delimiter distinct
from any enclosing collection's via `suggest_delim_for_type_hint_conversion()`
— only valid when the callback was registered with `uses_delim=True`:

```python
@register_type_hint_conversion(uses_delim=True)
def my_collection_conversion(ty, origin, args):
    if origin is MyCollection:
        return MyCollectionParser(
            from_type_hint(args[0]),
            delimiter=suggest_delim_for_type_hint_conversion(),
        )
    return None
```

`register_type_hint_conversion_for(ty, cb, *, uses_delim=False)` registers the
same kind of callback for one type: `cb` runs only when the hint is `ty` itself
or `ty[...]` (its origin is `ty`), so no `is` check is needed inside it.

PEP 695 aliases (`type UserId = int`, `type Pair[A] = tuple[A, A]`) are offered
to the registered converters first — a converter registered for `UserId` wins —
and otherwise fall back to the aliased value with type arguments substituted:
`Pair[int]` derives `Tuple(Int, Int)`. Parameter defaults (PEP 696) fill missing
arguments, a `TypeVarTuple` packs the leftover ones (3.11+), and a bare generic
alias with no defaults raises `TypeError` naming the alias.

## Pitfalls

- **`Union` order matters — put unfailing parsers (`Str()`) last.** Parsers
  are tried in the given order; `Str()` never fails, so putting it first
  starves every parser after it:

  ```python
  >>> Union(Str(), Int()).parse("10")
  '10'                        # wrong: Int never gets tried
  >>> Union(Int(), Str()).parse("10")
  10
  >>> Union(Int(), Str()).parse("not an int")
  'not an int'
  ```

- **`parse()` splits on the collection's delimiter; `parse_many()` does not**
  — `parse_many` treats each sequence item as an already-split element:

  ```python
  >>> List(Int(), delimiter=",").parse("1,2,3")
  [1, 2, 3]
  >>> List(Int(), delimiter=",").parse_many(["1", "2", "3"])
  [1, 2, 3]
  ```

- **Partial parsers raise `TypeError` on direct use**, not only when misused
  in `Annotated`: calling `.parse()` (or any parse method) on a parser
  instantiated without its inner parser raises
  `TypeError: <ClassName> requires an inner parser`, e.g.
  `List(delimiter=",").parse(...)`.

- **`Map` needs `rev` to round-trip** — see the `Map` combinator above.

- **A type-changing `Map` can't live in `Annotated[...]` — build the full
  parser instead.** Inside `Annotated[T, Map(...)]` the `Map` must be partial,
  and its inner parser is derived from `T` (the *output* type). A `Map` that
  parses one type and returns another (e.g. `Str()` → `int`) then has nowhere to
  put its real inner: `Annotated[int, Map(Str(), ...)]` raises `TypeError`
  ("don't provide inner parser"), and the partial `Annotated[int, Map(...)]`
  would wrongly derive `Int()`. Blessed workarounds: (1) define a `NewType` and
  register a parser via `register_type_hint_conversion`, or (2) pass the whole
  parser explicitly, `field(parser=Map(Str(), ...))`.

- **Put `| None` *outside* the `Annotated`, not inside its base type.** An
  annotation wraps the parser inferred from the annotated base type — there is
  no special handling for `| None`/`Optional`. `Annotated[int, Gt(0)] | None`
  builds `Optional(Bound(Int))` (`None` accepted, `Gt` guards the int);
  `Annotated[int | None, Gt(0)]` builds `Bound(Optional(Int))`, so `Gt` runs on
  the optional value and **crashes on `None`** (`TypeError: '<' not supported
  between 'int' and 'NoneType'`). Same rule for any wrapping annotation.

## Custom parsers and validators

Prefer `ValidatingParser` (override `_validate`) over hand-rolling — it
subclasses `Apply`, so a `ParsingError` raised inside `_validate` is
automatically stamped with position/path context:

```python
class IsLower(ValidatingParser[str]):
    def _validate(self, value: str, /):
        if not value.islower():
            raise ParsingError(
                "Value should be lowercase: `%r`",
                value,
                fallback_msg="Value should be lowercase",
            )
```

`fallback_msg` (a `ParsingError` kwarg) must be a literal string that never
embeds the faulty value — it replaces `msg` when the parser is wrapped by
`Secret`, so raw secret contents never leak into an error message.

Override `post_validate_with_ctx(ctx, value, /)` — not `post_validate`, which
is `@final` — when a combinator parser must recurse into children for
cross-field validation; leaf `ValueParser`s treat it as a no-op.

**For whole-`Config` cross-field invariants, override `Config._post_validate()`
and call `Config.post_validate()` after loading/merging — do not hand-roll an
`Apply`/`Map` validator for this, and it is not `__post_init__`.**
`post_validate()` is not automatic on construction; you must call it. Full
loading/merging story and recursion order — `config.md`.

## Enum & `Config` class-level markers

`yuio.parse.Enum(enum_type, /, *, by_name=None, to_dash_case=None,
doc_inline=None)` and `Config` read a few behaviors off the class itself via
`getattr`, **not** as constructor arguments passed through the type hint:

| Marker | Read by | Effect when `True` |
|---|---|---|
| `__yuio_by_name__` | `Enum` parser, `Literal` (for enum-valued literals) | match/serialize by enum member **name** instead of `.value` |
| `__yuio_to_dash_case__` | `Enum` parser | dash-case the matched token — applies to parsing, `to_json_schema`, **and** `to_json_value`, so the serialized token matches what a user typed |
| `__yuio_doc_inline__` | `Enum` parser | inline the enum in the JSON schema instead of a separate `$defs` section — JSON schema only, **not** read by the Sphinx layer |
| `__yuio_short_help__` | `Config` | truncate each field's help to its first paragraph in CLI `--help` (full text still used elsewhere) |

Explicit keyword args to `Enum(...)` override the class markers when given;
otherwise it falls back to `getattr(self._inner, "__yuio_by_name__", False)`
etc.; the dash-case propagation into `to_json_value` is `Enum._value_to_json`.

`Literal(...)` has no override kwargs but reads `__yuio_by_name__` and
`__yuio_to_dash_case__` off each enum-valued literal's own class, so a
`Literal(SomeEnum.A, SomeEnum.B)` built from members of an enum with those
markers parses **and** serializes the same by-name/dash-cased tokens the `Enum`
parser would. The converted token is computed once at construction and reused by
`parse`/`to_json_value`, so round-trips match.

```python
import enum
import yuio.parse

class LogLevel(enum.Enum):
    __yuio_by_name__ = True
    __yuio_to_dash_case__ = True

    DEBUG_VERBOSE = 0
    INFO = 1

parser = yuio.parse.from_type_hint(LogLevel)
parser.parse("debug-verbose")                   # -> LogLevel.DEBUG_VERBOSE
parser.to_json_value(LogLevel.DEBUG_VERBOSE)     # -> "debug-verbose" (round-trips)
```

**Documenting enum members.** Give each member a `#:` comment or trailing string
literal (docstrings.md); `find_docs` keeps the first paragraph. The docs show in
`--help`/interactive prompts as each choice's comment, and in the JSON schema:
`to_json_schema` emits a `oneOf` of `{const, description}` objects (a bare `enum`
list when no member is documented), while the enum class's own docstring becomes the
type's schema `description`.

```python
class Cuteness(enum.Enum):
    #: Cats!
    CATS = "Cats"
    #: Sharkie!
    BLAHAJ = ":3"
# schema -> oneOf: [{const: "Cats", description: "Cats!"}, {const: ":3", description: "Sharkie!"}]
```

Marker-free alternative: a plain `enum.Enum` whose members hold a dash-case
`str` value (`INFO = "info"`, optionally with a `__str__` override) parses/
serializes by value with no class markers, since `by_name`/`to_dash_case`
default to `False`.

## `yuio.ty` shortcuts

`Annotated` type aliases for common validated types — use these instead of
hand-writing `Annotated[int, Gt(0)]`:

| Alias | Canonical form |
|---|---|
| `PosInt` | `Annotated[int, Gt(0)]` |
| `NonNegInt` | `Annotated[int, Ge(0)]` |
| `PosFloat` | `Annotated[float, Gt(0)]` |
| `NonNegFloat` | `Annotated[float, Ge(0)]` |
| `NonEmptyStr` | `Annotated[str, LenGt(0)]` |
| `NonEmptyList` | `Annotated[list[T], LenGt(0)]` |
| `NonEmptySet` | `Annotated[set[T], LenGt(0)]` |
| `NonEmptyFrozenSet` | `Annotated[frozenset[T], LenGt(0)]` |
| `NonEmptyDict` | `Annotated[dict[K, V], LenGt(0)]` |
| `Pair` | `Annotated[tuple[K, V], Tuple(delimiter=":")]` (colon-separated) |
| `Path` | `pathlib.Path` (plain alias) |
| `NonExistentPath` | `Annotated[Path, NonExistentPath()]` |
| `ExistingPath` | `Annotated[Path, ExistingPath()]` |
| `File` | `Annotated[Path, File()]` (may not exist yet) |
| `ExistingFile` | `Annotated[Path, ExistingFile()]` |
| `NonExistentFile` | `Annotated[Path, NonExistentFile()]` |
| `Dir` | `Annotated[Path, Dir()]` (may not exist yet) |
| `ExistingDir` | `Annotated[Path, ExistingDir()]` |
| `NonExistentDir` | `Annotated[Path, NonExistentDir()]` |
| `GitRepo` | `Annotated[Path, GitRepo()]` |
| `TimeDelta` | `datetime.timedelta` (plain alias) |
| `PosTimeDelta` | `Annotated[TimeDelta, Gt(timedelta(0)), WithMeta(desc="HH:MM:SS")]` |
| `NonNegTimeDelta` | `Annotated[TimeDelta, Ge(timedelta(0)), WithMeta(desc="HH:MM:SS")]` |
| `Seconds` | `Annotated[datetime.timedelta, Seconds()]` |
| `PosSeconds` | `Annotated[Seconds, Gt(timedelta(0))]` |
| `NonNegSeconds` | `Annotated[Seconds, Ge(timedelta(0))]` |

```python
from yuio.ty import PosInt, NonEmptyStr, Pair

class Config(yuio.config.Config):
    retries: PosInt = 3
    name: NonEmptyStr = "app"
    header: Pair[str, str] = ("Content-Type", "text/plain")
```

`yuio.ty` also re-exports `JsonValue` (from `yuio.json_schema`) and
`SecretString`/`SecretValue` (from `yuio.secret`).
