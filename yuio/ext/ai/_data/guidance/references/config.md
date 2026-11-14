# Configs (`yuio.config` + `yuio.json_schema`)

Base class `yuio.config.Config`. Fields come from class annotations, dataclass-style,
but with `dataclass_transform` semantics tuned for config loading. `field()`, `inline()`,
the `*_option()` factories, `OptionCtor`, `OptionSettings` are all canonical in
`yuio.config` — `yuio.app` only re-exports them. Full `field()` parameter
list (CLI-facing: `flags`, `completer`, `mutex_group`, `help`, ...) is in
`app-cli.md`; this file covers only the params that matter for loading,
merging, nesting, and schema generation: `default`, `parser`, `env`, `flags`, `merge`.

## Defining and instantiating

Document a field with a preceding `#:` comment or a trailing string literal; when
both are present, the literal wins (docstrings.md for the shared rules and syntax):

```python
class MyConfig(yuio.config.Config):
    #: Verbosity level.
    verbosity: int = 0

    log_file: pathlib.Path | None = None
    """Where to write logs. Defaults to stderr."""
```

Defaults live on the **class**, never copied into instances. A field with no default
raises `AttributeError` on read until something sets it:

```python
class MyConfig(yuio.config.Config):
    items: list[str]  # no default

cfg = MyConfig()
cfg.items  # AttributeError: items is not configured
```

Corollary — **a mutable default is one shared object for every instance** (not
deep-copied per instance):

```python
class MyConfig(yuio.config.Config):
    plugins: list[str] = yuio.config.field(default=[])

c1, c2 = MyConfig(), MyConfig()
c1.plugins is c2.plugins  # True
c1.plugins.append("x")
c2.plugins  # ["x"] -- mutated for every instance that hasn't overridden it
```

**Seeding a fresh value per instance (`MyConfig(plugins=[])`) fixes the sharing
but breaks merging**, because an explicitly-set field always wins over the left
operand — a seeded empty list clobbers rather than falls back:

```python
(MyConfig(plugins=["x"]) | MyConfig()).plugins             # ["x"]
(MyConfig(plugins=["x"]) | MyConfig(plugins=[])).plugins   # []  -- seed wins
```

There's no way to have both. Either treat configs as read-only (never mutate a
field in place, so sharing is harmless), or type the field `list[str] | None`
with `default=None` and materialize the list after loading.

`Config(cfg1, cfg2, ..., field1=value1, ...)` applies each positional arg (another
`Config` of a compatible class, or a `dict[str, Any]`) via `update()` in order, then
applies the keyword args last — later arguments win.

**The constructor and `update()`/`|`/`|=` never invoke parsers.** They expect already
Python-typed values, not raw strings:

```python
class MyConfig(yuio.config.Config):
    n: int = 0

MyConfig(n="5").n  # "5" (str!) -- not parsed, not coerced to int
```

Use `load_from_json_file` / `load_from_yaml_file` / `load_from_toml_file` /
`load_from_env` / `load_from_parsed_file` whenever values need to go through a field's
parser: `load_from_env` calls `parser.parse(str)` on raw env-var strings; the other four
call `parser.parse_config_with_ctx(ctx)` on already-structured values (`load_from_parsed_file`
itself takes a `dict[str, object]` of type-rich values, e.g. straight from `yaml.load`/
`json.loads` — not raw strings; the three other file loaders (json/yaml/toml) just
read+parse the file text into that same shape first).

**Underscore-prefixed annotations are not fields.** They're skipped entirely — no
flag, no env var, no loading, no constructor keyword — so use them for
implementation state only. Assigning `field()` to a private name raises
`TypeError` ("fields can't be private").

## Loading

```python
@classmethod
def load_from_json_file(cls, path: str | pathlib.Path, /, *,
                         ignore_unknown_fields: bool = False,
                         ignore_missing_file: bool = False) -> Self: ...
@classmethod
def load_from_yaml_file(cls, path, /, *, ignore_unknown_fields=False,
                         ignore_missing_file=False) -> Self: ...  # needs PyYAML
@classmethod
def load_from_toml_file(cls, path, /, *, ignore_unknown_fields=False,
                         ignore_missing_file=False) -> Self: ...  # needs `toml` or stdlib `tomllib`
@classmethod
def load_from_env(cls, prefix: str = "") -> Self: ...
@classmethod
def load_from_parsed_file(cls, parsed: dict[str, object], /, *,
                           ignore_unknown_fields: bool = False,
                           path: str | pathlib.Path | None = None) -> Self: ...
```

`ignore_missing_file=True` returns `cls()` (all-defaults) instead of raising when the
file is absent — for optional home-directory configs. `load_from_parsed_file`'s `path=`
is used only for error reporting. `load_from_yaml_file` raises
`ImportError` if PyYAML isn't installed; `load_from_toml_file` tries `toml` then falls
back to stdlib `tomllib`, raising `ImportError` if neither is present. A `"$schema"` key
is always silently ignored on load (even without `ignore_unknown_fields`), at any
nesting level — safe to keep in config files (top-level or on any subconfig object) for
IDE schema association.

`load_from_env(prefix="APP")` reads `APP_<FIELD>` for each field (uppercased field
name, or the field's own `env=` override); for a nested config field, its own `env`
becomes the prefix segment for its children (`env=""` on the nested field drops that
segment, so children fall back to just the outer prefix — see Nested configs below).

The canonical multi-source precedence recipe merges lowest-priority first, each
subsequent `|=` overriding only what it explicitly sets:

```python
@yuio.app.app
def main(cli_config: MyConfig = yuio.app.field()):
    config = MyConfig()
    config |= MyConfig.load_from_json_file(".app_cfg.json")
    config |= MyConfig.load_from_env(prefix="APP")
    config |= cli_config  # CLI wins for anything the user actually passed
```

`cli_config: MyConfig` as an app parameter is a subconfig, not a single value flag —
its CLI surface is the flattened per-field `--cli-config-<field>` flags (`field(flags=...)`
on a subconfig sets a prefix, not a flag; see the Nested configs section below and
`app-cli.md` for wiring `Config` classes as app parameters). `cli_config` only has
`__dict__` entries for flags the user actually passed (others stay unset), so merging
it last overrides file/env exactly where the user overrode them and leaves everything
else alone.

## Merging (`update`, `|`, `|=`)

`config.update(other)` / `config |= other` mutate in place; `config | other` returns a
new merged instance, mutating neither operand. Both only apply fields **explicitly
present** in `other` (present in `other.__dict__`, i.e. set via constructor/update, not
just defaulted) — a field left at its default in `other` never clobbers a
previously-set value in `self`. This is what makes multi-source merging safe, and it's
also why an unset dict/list field raises `AttributeError` on read rather than
returning something merge-able: `getattr(cfg, name, default)` if the field may be
unconfigured.

Per-field `merge=` callback, signature `(current, incoming) -> merged`, must not
mutate its arguments:

```python
class MyConfig(yuio.config.Config):
    plugins: list[str] = yuio.config.field(
        default=[], merge=lambda left, right: [*left, *right],
    )
```

**`merge=` only fires if the field is already present in `self.__dict__`** — i.e.
already explicitly set on `self`, not merely defaulted. Merging into a fresh
`MyConfig()` the first time just assigns the incoming value outright (no concat).
Seed the initial config with an explicit (even if empty-equivalent) value so every
subsequent merge actually invokes the callback:

```python
config = MyConfig(plugins=["markdown", "rst"])  # seeds __dict__, not just class default
config.update(MyConfig.load_from_toml_file(path))  # now concatenates
```

Seed only the accumulator you merge *into*. Seeding a config that later appears on
the right of a merge makes its value explicit, so it overrides instead of
contributing (see the mutable-default caveat above).

For dict-typed fields, `yuio.util.merge_dicts(merge_values)` / `merge_dicts_opt(...)`
are aliased into `yuio.config` and build a ready-made `merge=`; both handle `None`
operands at runtime — use `merge_dicts_opt` when the field is typed `dict[...] |
None` so the callable's type signature matches. The result carries keys from both
sides, calling `merge_values` only for keys present in both.

**Adopter pattern — a replacing field paired with an accumulating one.** A plain
field always overrides, which forces a downstream layer to restate the whole
collection just to add one entry. Ship a second `extra_*` field carrying a
`merge=` callback so layers accumulate:

```python
class MyConfig(yuio.config.Config):
    #: Hosts per environment. A later layer replaces this wholesale.
    hosts: dict[str, set[str]] = yuio.config.field(default={})

    #: Hosts to add on top of ``hosts``. Every layer contributes.
    extra_hosts: dict[str, set[str]] = yuio.config.field(
        default={}, merge=yuio.config.merge_dicts(lambda l, r: l | r),
    )

base = MyConfig(hosts={"prod": {"a"}}, extra_hosts={"prod": {"b"}})
base |= MyConfig.load_from_toml_file(path)  # extra_hosts unions, hosts replaces
```

Resolve the pair where you consume it (`hosts | extra_hosts`), not in the config
class.

## Nested configs

A nested `Config`-typed field auto-prefixes its CLI flags and env vars with its own
field name — **there is no per-field `prefix=` param**; the only `prefix=` is
`Config.load_from_env(prefix=...)`. Override or disable the prefix via `field(flags=,
env=)` on the sub-config field itself (`flags=` takes a single flag — a string or a
one-element list; an empty string `""` disables prefixing for that axis):

```python
class AppConfig(yuio.config.Config):
    executor: ExecutorConfig = yuio.config.field(flags="--ex", env="EX")
    # or, to flatten entirely:
    executor2: ExecutorConfig = yuio.config.inline()  # == field(flags="", env="")
```

A subconfig field must never carry an actual **default value** — yuio auto-instantiates
a fresh instance of the nested type on every `Config()` call (before processing
constructor args), so the field's own value is always this fresh instance, never a
class-level default that could be shared. A bare annotation (`executor: ExecutorConfig`)
or `field(flags=, env=)` with no `default=` kwarg (as above, only overriding prefixing)
are both fine; `executor: ExecutorConfig = ExecutorConfig()` or `field(default=...)`
raises `TypeError` ("nested configs can't have defaults"). Subconfig fields also can't
be positional, required, or carry a `parser=`/`merge=`/`mutex_group=`/`option_ctor=`.

`inline()`/`flags=""` only affects **CLI flags and env var names** — JSON/YAML/TOML
file structure always mirrors the Python attribute nesting regardless of `inline()`;
there's no way to flatten a nested config in a config *file*.

`field(config_key="if")` renames a field's key in config *files* only — loading,
`to_json_value`, the JSON schema, and `$.`-style error paths use the key, while the
Python attribute, env var, and CLI flags keep the field name. It works on nested-config
fields too (`sub: Sub = field(config_key="s")`). Two fields can't share a key; the
class raises `TypeError` on first use.

`field(help_group=yuio.COLLAPSE)` (nested-config fields only) collapses the whole
sub-config into one `--help` group: the group's title comes from the sub-config
field's docstring first paragraph and its help from the rest, and the group's flags
render as a single `--prefix-*` line (`--help=all` expands them). This affects CLI
help only, not file/env loading.

`list[MyConfig]` / `dict[str, MyConfig]` fields work too: `yuio.config.ConfigParser`
(auto-registered via `register_type_hint_conversion`) parses each element from an
embedded JSON string (used when such fields come from CLI/env) or from a nested object
(when the collection itself is inside a parsed file); schema generation and
`post_validate` recursion both go through it automatically.

## Cross-field validation

Override the zero-arg `Config._post_validate()` for invariants spanning multiple
fields; raise `yuio.parse.ParsingError` (see `parse.md` for
`ParsingError` and per-field `post_validate_with_ctx` hooks). It is **not** automatic and **not**
`__post_init__` — call `Config.post_validate(*, path=, ctx=)` yourself after
loading/merging is complete:

```python
class Range(yuio.config.Config):
    lo: int = 0
    hi: int = 10

    def _post_validate(self) -> None:
        if self.lo > self.hi:
            raise yuio.parse.ParsingError(
                "lo must be <= hi (got lo=%r, hi=%r)", self.lo, self.hi,
            )

cfg = Range.load_from_yaml_file("config.yaml")
cfg |= Range.load_from_env(prefix="MYAPP")
cfg.post_validate(path="config.yaml")  # attaches "Invalid config <path>:" wrapping
```

`post_validate` recurses bottom-up: every nested `Config` field, and every element of a
`list[Config]`/`dict[str, Config]` field, is validated (and gets its own
`_post_validate()` invoked) **before** the parent's `_post_validate` runs — so
cross-field checks can safely assume children are already self-consistent. Field-level
parser `post_validate_with_ctx` hooks run in the same bottom-up pass, ahead of
`_post_validate`.

## JSON schema

`Config.to_json_schema(ctx)` returns a `Ref`, not a serializable value — you must call
`ctx.render(...)` on the **same** `JsonSchemaContext` used to build it, since `render`
serializes that context's accumulated `$defs`. A fresh context at render time produces
dangling `$ref`s:

```python
ctx = yuio.json_schema.JsonSchemaContext()
schema = MyConfig.to_json_schema(ctx)
schema_json = json.dumps(ctx.render(schema, id="https://example.com/schema.json"), indent=2)
```

`JsonSchemaContext.render(root, /, *, id=None)` wraps `root.render()` with
`$schema`/`$id`/`$defs`. `JsonSchemaContext.add_type(key, /, name, make_schema)` is how
`to_json_schema` implementations dedupe by Python type (`key`) into `$defs`, returning
a `Ref`. (`get_type(ref)` looks a schema back up by bare name — pass `ref.name`, not
`ref.ref`.) Every `Config.to_json_schema` output also declares a `"$schema": string`
property, matching the loaders' tolerance of a stray `$schema` key.

`Config.to_json_value(*, include_defaults: bool = True)` serializes an instance (not
the schema) to a JSON-safe value; `include_defaults=False` skips fields that were never
explicitly set on that instance. Raises `TypeError` if a field's parser can't render
its current value to JSON.

The schema type zoo (all frozen dataclasses in `yuio.json_schema`, each with
`.render() -> dict`, `.pprint() -> str` (TypeScript-ish), `.remove_opaque()`):
`Object`, `Ref`, `Array`, `Tuple`, `Dict`, `String`, `Integer`, `Number`, `Boolean`,
`Null`, `Enum`, `OneOf`, `AnyOf`, `AllOf`, `Any`, `Never`, `Opaque`, `Meta`. Notes:
`OneOf`/`AnyOf`/`AllOf` flatten nested instances of their own kind and drop `Never`
members at construction time (via `__new__`, not `__init__`); a single remaining item
collapses to that item directly (no wrapper). `Meta(item, title=, description=,
default=)` layers title/description/default onto any inner type without changing its
JSON shape — this is how `Config`'s own schema attaches documentation and defaults:
a field's `#:`/`help` becomes that property's `description`, the `Config` class
docstring becomes the object's top-level `description` (with `title` = the class
name), and field defaults collect into one top-level `default`. `Opaque(schema)`
embeds an arbitrary raw JSON-schema dict for constraints
none of the typed classes can express.

**Adopter idiom:** a `schema --check` subcommand that renders the schema fresh and
diffs it against the checked-in file, wired into both pre-commit and pytest, keeps a
published JSON schema from drifting out of sync with the `Config` class. Sphinx
projects can instead regenerate it on every doc build via the `write-started` event
(`app.connect("write-started", callback)`, guarding on `StandaloneHTMLBuilder`) — see
`sphinx.md` for wiring that hook.

## Includes (`IncludableConfig`)

`IncludableConfig` (subclass of `Config`) adds a hidden `include: list[str] | str |
None` field (`env=yuio.DISABLED, flags=yuio.DISABLED` — file-only) and
`load_with_includes(path, /)` as the loading entry point in place of
`load_from_*_file`:

```python
class AppConfig(yuio.config.IncludableConfig):
    host: str = "localhost"
    port: int = 8080

# base.json: {"host": "base-host", "port": 8080}
# prod.json: {"include": "base.json", "host": "prod-host"}
config = AppConfig.load_with_includes("prod.json")
```

Resolution is depth-first: each include's own includes are resolved first, then all
includes are merged in list order and **the including file is applied last, so it
overrides what it includes** — includes are the base you fall back to. Above,
`config.host` is `"prod-host"` (prod.json wins) and `config.port` is `8080` (only
base.json sets it — same "only-explicit-fields" rule as plain `update()`). Among
multiple includes, list order is merge order and **the last include wins** for scalar
fields; for fields with a custom `merge=`, the callback fires once per include in list
order and once more for the including file's own value (so a list-concatenating field
collects every include's contribution, then the includer's). Paths in `include` resolve
relative to the directory of the file that declares them, not the root file, so
includes can be relocated into subdirectories without breaking references. The same
file reached through multiple chains is loaded and merged once per chain.

**`post_validate()` is not called automatically after include resolution** — call
`cfg.post_validate()` yourself once loading is complete.

Missing files and include cycles raise `yuio.parse.ParsingError` by default. Override
the hooks to customize:

- `_include_paths(self, source: Path) -> Iterable[Path]` — **instance method** (`self`,
  no `@classmethod`); default reads `self.include` resolved against `source.parent`;
  override for a different field name, glob/env-var expansion, or to disable includes
  (return `()`).
- `_load_one(cls, path: Path) -> Self` — classmethod; default dispatches on suffix
  (`.json`/`.yaml`/`.yml`/`.toml`); override (calling `super()._load_one(path)` for the
  fallback) to add formats.
- `_on_missing(cls, path, chain) -> Self | None` — default raises; return `None` to
  skip the include silently, or a substitute instance.
- `_on_cycle(cls, path, chain) -> Self | None` — same contract, for re-entrant
  includes. `chain` is root-first, the list of files that led to `path`.

```python
class AppConfig(yuio.config.IncludableConfig):
    host: str = "localhost"

    @classmethod
    def _on_missing(cls, path, chain):
        return None  # tolerate missing optional overlay files
```
