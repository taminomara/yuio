# Secrets (`yuio.secret` + `yuio.parse.Secret`)

```python
@dataclass(frozen=True, unsafe_hash=True, slots=True)
class SecretValue(Generic[T]):
    data: T
```

`SecretValue`/`SecretString` (`SecretString = SecretValue[str]`) live in
`yuio.secret` (canonical); `yuio.parse` re-exports both. `str(v)` → `"***"`,
`repr(v)` → `"SecretValue(***)"` — masking is unconditional; `.data` is the
only way to get the real value back, yielding the raw unmasked value
(a plain `str` for `SecretString`).

A field/param typed `yuio.secret.SecretString` (or `SecretValue[T]` for any
other `T`) needs **no explicit `parser=`** — `SecretValue[T]` has a
type-hint conversion registered via `@register_type_hint_conversion`
(parse.py:6555-6561, same decorator covered in parse.md) that derives
`Secret(from_type_hint(T))` automatically:

```python
class Config(yuio.config.Config):
    #: API token, loaded from CLI, env, or config file.
    token: yuio.secret.SecretString = yuio.config.field(default=yuio.MISSING)
```

`yuio.parse.Secret(inner: Parser[T], /)` wraps any parser's result in
`SecretValue`. In `ask`, `parser.is_secret() == True` short-circuits
straight to `yuio.parse._secret_widget(...)`, never calling `parser.widget()`
on that path (see io-interaction.md); `Secret.widget()`
itself also returns that same masked widget, for callers that invoke it
directly. It also rewrites any `ParsingError` raised by the inner parser to hide the
raw value, keeping only `fallback_msg` (or a generic fallback) in the
re-raised error (`Secret._replace_error`, `parse.py:3646-3661`) — so always
pass a safe `fallback_msg` on custom parsers wrapped in `Secret`:

```python
class Token(yuio.parse.ValidatingParser[str]):
    def _validate(self, value: str, /):
        if not value.startswith("tok_"):
            raise yuio.parse.ParsingError(
                f"invalid token: {value!r}",  # would leak the secret if shown
                fallback_msg="Token must start with 'tok_'",
            )

token: yuio.secret.SecretString = yuio.config.field(
    parser=yuio.parse.Secret(Token(yuio.parse.Str())),
)
```

`ask`'s subscript form `ask[T](...)` is inferred by both pyright and Astral `ty`
for plain types, enums, generic collections, and classes like `SecretString`, so
assigning an `ask[SecretString]` result into a config field needs no ignore:

```python
cfg.token = yuio.io.ask[yuio.secret.SecretString]("Enter API token")
```

(io-interaction.md covers which `ask[...]` subscripts type checkers don't infer.)

Idiom for an env-sourced secret field: `default=None` (so it's optional),
`default_desc` to replace the printed `None` default, and `usage=True` so
the field stays in the `--help` usage line even when an enclosing sub-config
sets `usage=False`/`yuio.COLLAPSE` — a field's own `usage` overrides the
sub-config's default (`config.py:1338-1340`: `field_usage = field.usage;
if field_usage is None: field_usage = usage`; documented at
`config.py:919-920`; full usage-line token semantics — app-cli.md):

```python
class SubConfig(yuio.config.Config):
    token: yuio.secret.SecretString | None = yuio.config.field(
        default=None, default_desc="Read from TOKEN env var", usage=True,
    )

class Config(yuio.config.Config):
    sub: SubConfig = yuio.config.field(usage=False)
```

Renders as `[--sub-token <str>]` in the usage line — nested-config flag
auto-prefixing (config.md) plus the metavar from
`parser.describe_or_def()` (`cli.py:1508`; `Secret` forwards `describe()` to
its inner parser, so `Secret(Str())` yields `<str>`) — and `Default: Read
from TOKEN env var.` in the options listing (`cli.py:1108`).

## See also

- `ask`, masked-input widget dispatch — io-interaction.md.
- `yuio.config.field()` params (`default_desc`, `usage`, `env`, `flags`) —
  app-cli.md.
- `parse.Secret` in the parser catalog, `Union` arm-ordering — parse.md.
