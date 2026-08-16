Configs
=======

    Working with configuration files.


.. invisible-code-block: python

    from typing import Annotated
    import yuio.app


Defining a config
-----------------

Let's create a config for our :doc:`hello world app <hello_world>`:

.. code-block:: python

    import yuio.config

    class Config(yuio.config.Config):
        #: What kind of greeting does a user want?  [1]_
        use_formal_greeting: bool = False

        #: Who the greeting is coming from?
        sender_name: str | None = None

.. code-annotations::

    1.  Yuio can parse comments above config fields or
        docstrings below them, similar to Sphinx.


Configs are similar to dataclasses, but designed specifically for being loaded
from multiple sources.


Customizing field parsing
-------------------------

We can use parsers described in the previous chapter to customize parsing
of config fields:

.. code-block:: python
    :emphasize-lines: 3

    class Config(yuio.config.Config):
        #: Number of threads to use for executing model.
        n_threads: Annotated[int, yuio.parse.Gt(0)] = 4

        ...


Loading a config
----------------

Let's load our config. We can load it from a file, from environment variables,
and from CLI arguments:

.. code-block:: python
    :emphasize-lines: 8-11

    @yuio.app.app
    def main(
        #: Configuration options [1]_
        cli_config: Config = yuio.app.field(
            flags=["--cfg"]  # [2]_
        )
    ):
        config = Config()
        config |= Config.load_from_json_file(".greet_cfg.json")
        config |= Config.load_from_env(prefix="GREET")
        config |= cli_config

.. code-annotations::

    1.  If you provide a documentation comment, or your config has a docstring,
        then all of its fields will be grouped together.

        See details in the :ref:`next section <argument-groups>`.
    2.  All flags from config will be prefixed with ``--cfg-...``.

        Use :func:`yuio.config.inline <yuio.app.inline>` to disable prefixing.

We simply load configs from all available sources and merge them together.

Configs support the ``|`` and ``|=`` operators for merging, similar to
:class:`dict`. The ``|=`` operator updates a config in-place (like
:meth:`~yuio.config.Config.update`), while ``|`` creates a new merged config
without modifying either operand::

    >>> class Config(yuio.config.Config):
    ...     a: str = "default a"
    ...     b: str = "default b"

    >>> config_1 = Config(a="custom a", b="custom b")

    >>> # `|=` updates `config_1` in-place:
    >>> config_1 |= Config(a="custom a 2")
    >>> config_1
    Config(a='custom a 2', b='custom b')

    >>> # `|` creates a new config without modifying the originals:
    >>> config_2 = Config(a="from 2")
    >>> config_3 = Config(b="from 3")
    >>> merged = config_2 | config_3
    >>> merged
    Config(a='from 2', b='from 3')

Note that neither operator will override fields that have
defaults, but aren't present in a particular config instance. This makes it safe
to merge configs from multiple sources.


Complex field merging
---------------------

By default, :meth:`~yuio.config.Config.update` (and the ``|`` / ``|=`` operators)
overrides fields from the initial config with fields present in the new config.
Sometimes you need to merge them, though.

You can provide a custom merging function to achieve this:

.. code-block:: python
    :emphasize-lines: 4

    class Config(yuio.config.Config):
        plugins: list[str] = yuio.config.field(
            default=[],
            merge=lambda left, right: left + right,
        )

.. warning::

    Merge function shouldn't mutate its arguments.
    It should produce a new value instead.

.. warning::

    Merge function will not be called for default value. It's advisable to keep the
    default value empty, and add the actual default to the initial empty config:

    .. skip: next

    .. code-block:: python

        config = Config(plugins=["markdown", "rst"])
        config.update(...)


Renaming config fields
----------------------

You can adjust names of config fields when loading configs from CLI arguments
or environment variables:

.. code-block:: python
    :emphasize-lines: 5-6,12-13

    class Config(yuio.config.Config):
        #: What kind of greeting does a user want?
        sender_name: str | None = yuio.config.field(
            default=None,
            flags=["-s", "--sender"],
            env="SENDER",
        )

        #: Whether to use formal or informal template.
        use_formal_greeting: bool = yuio.config.field(
            default=False,
            flags=["-f", "--formal"],
            env="FORMAL",
        )

You've already seen that we can prefix all environment variable names when loading
a config:

.. code-block:: python

    # `config.sender_name` will be loaded from `GREET_SENDER`.
    config = Config.load_from_env(prefix="GREET")


Skipping config fields
----------------------

Similarly, you can skip loading a field from a certain source:

.. code-block:: python
    :emphasize-lines: 5,4

    class Config(yuio.config.Config):
        use_formal_greeting: bool = yuio.config.field(
            default=False,
            flags=yuio.DISABLED,
            env=yuio.DISABLED,
        )

        ...


Nesting configs
---------------

Configs can be nested:

.. code-block:: python

    class ExecutorConfig(yuio.config.Config):
        #: Number of threads to use for executing model.
        threads: Annotated[int, yuio.parse.Ge(1)] = 4

        #: Enable or disable gpu.
        gpu: bool = True

    class AppConfig(yuio.config.Config):
        #: Executor options.
        executor: ExecutorConfig

When loading from file, nested configs are parsed from nested objects:

.. code-block:: json

    {
        "executor": {
            "threads": 16,
            "gpu": true
        }
    }

When loading from environment or CLI, names for fields of the nested config
will be prefixed by the name of its field in the parent config. In our example,
``AppConfig.executor.threads`` will be loaded from flag :flag:`--executor-threads`
and environment variable ``EXECUTOR_THREADS``.

You can change prefixes by overriding field's name in the parent config:

.. code-block:: python
    :emphasize-lines: 4-5

    class AppConfig(yuio.config.Config):
        #: Executor options.
        executor: ExecutorConfig = yuio.config.field(
            flags="--ex",
            env="EX",
        )

You can also disable prefixing by using :func:`yuio.config.inline <yuio.app.inline>`:

.. code-block:: python
    :emphasize-lines: 3

    class AppConfig(yuio.config.Config):
        #: Executor options.
        executor: ExecutorConfig = yuio.config.inline()


Cross-field validation
----------------------

Field-level parsers handle one value at a time -- type, range, regex. But some
invariants span multiple fields: "``lo`` must be ``<=`` ``hi``", "if ``ssl`` is
true, ``cert_path`` must be set". These can't be expressed in a field's type.

For these cases, override :meth:`~yuio.config.Config._post_validate` on your
config class. Inside, check whatever invariants span fields, and raise
:class:`~yuio.parse.ParsingError` on failure:

.. code-block:: python

    class Range(yuio.config.Config):
        lo: int = 0
        hi: int = 10

        def _post_validate(self) -> None:
            if self.lo > self.hi:
                raise yuio.parse.ParsingError(
                    "lo must be <= hi (got lo=%r, hi=%r)",
                    self.lo, self.hi,
                )

The ``_post_validate`` override runs when you call
:meth:`~yuio.config.Config.post_validate` on the merged config -- typically as
the final step of your load pipeline:

.. skip: next

.. code-block:: python

    cfg = Range.load_from_yaml_file("config.yaml")
    cfg |= Range.load_from_env(prefix="MYAPP")
    cfg.post_validate(path="config.yaml")

It is intentionally separate from loading: the load methods produce partial
configs, and you don't want cross-field checks failing until you have the final
merged result.

Nested validation works automatically. Sub-configs in fields, ``list[MyConfig]``,
``dict[str, MyConfig]`` -- all of them get validated automatically.
:class:`~yuio.config.ConfigParser` passes the parsing context through to each
nested :meth:`~yuio.config.Config.post_validate`, so when an error is raised,
the framework attaches a path like ``items[2]`` pointing at the offending
element. Children are validated **before** parents (bottom-up), so by the time
your ``_post_validate`` runs, every nested config is already self-consistent.


Splitting configs across files
------------------------------

Once a config grows past a few dozen options, you'll usually want to split it
across files -- shared defaults in one place, per-environment overrides
elsewhere, and so on. For this, subclass
:class:`~yuio.config.IncludableConfig` and use
:meth:`~yuio.config.IncludableConfig.load_with_includes` instead of
:meth:`~yuio.config.Config.load_from_json_file`:

.. code-block:: python

    class AppConfig(yuio.config.IncludableConfig):
        host: str = "localhost"
        port: int = 8080

Any loaded file may reference other files via the ``include`` field. Here
``prod.json`` pulls in the shared defaults and overrides one of them:

.. code-block:: json

    {
        "include": ["./base.json"],
        "host": "prod-host"
    }

Paths in ``include`` are resolved relative to the file that contains them, so
includes can be reorganized into subdirectories without breaking references.
A single string is accepted for the common one-include case:

.. code-block:: json

    { "include": "./base.json" }

When you call :meth:`~yuio.config.IncludableConfig.load_with_includes`,
each include is fully resolved (its own includes applied first), then includes
are merged in list order via :meth:`~yuio.config.Config.update` and the
including file is applied last. So a file overrides what it includes --
includes are the base you fall back to:

.. skip: next

.. code-block:: python

    config = AppConfig.load_with_includes("./prod.json")

So ``host`` ends up ``"prod-host"`` whatever ``base.json`` says. Among several
includes, the last one wins. For fields with a custom
:func:`merge function <yuio.config.field>`, the callback is invoked in
``include``-list order and then once more for the including file's own value,
so list-merging includes concatenate their contributions with the including
file's last. The same file reached through multiple include chains is
loaded each time -- so a fragment that's pulled in twice contributes twice
through whatever per-field merge function the field uses.


Customizing include resolution
------------------------------

The default behavior raises :class:`~yuio.parse.ParsingError` for missing
files and include cycles. If you need different behavior -- skip silently,
warn, or substitute a placeholder -- override
:meth:`~yuio.config.IncludableConfig._on_missing` or
:meth:`~yuio.config.IncludableConfig._on_cycle`. Return :data:`None` to
skip, or return a partial of the same type to substitute:

.. code-block:: python

    class AppConfig(yuio.config.IncludableConfig):
        host: str = "localhost"

        @classmethod
        def _on_missing(cls, path, chain):
            # Tolerate missing optional overrides.
            return None

To support config formats beyond ``.json``, ``.yaml``, and ``.toml``,
override :meth:`~yuio.config.IncludableConfig._load_one`:

.. code-block:: python

    class AppConfig(yuio.config.IncludableConfig):
        host: str = "localhost"

        @classmethod
        def _load_one(cls, path):
            if path.suffix == ".ini":
                return cls.load_from_parsed_file(_parse_ini(path))
            return super()._load_one(path)

And to read includes from a differently-named field, or to transform paths
(env-var expansion, globs, ...), override
:meth:`~yuio.config.IncludableConfig._include_paths`.
