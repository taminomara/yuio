# Debug/bug reports (`yuio.dbg`)

```python
@yuio.app.app(bug_report=True)  # or bug_report=yuio.dbg.ReportSettings(...)
def main(): ...
```

`bug_report` (default `False`) adds a `--bug-report` flag that dumps a
Markdown-fenced environment report and exits. Passing `True` uses default
settings; pass a `ReportSettings` for customization:

```python
@dataclass(slots=True)
class ReportSettings:
    package: str | types.ModuleType | None = None   # root package for dependency listing
    dependencies: list[str | types.ModuleType] | None = None  # extra deps to report
    collectors: list[EnvCollector | Report] | None = None      # extra collectors to run
```

`EnvCollector = Callable[[], Report]`. Built-in sections are System, Versions,
Terminal and CLI; `settings.collectors` run after those, in order, followed
by any collectors registered under the `yuio.dbg.env_collector` entry-points
group (plugin discovery — a collector that raises during
`importlib.metadata` loading is captured as its own error `Report`, not
propagated).

```python
@dataclass(slots=True)
class Report:
    title: str
    items: list[str | tuple[str, str]] = dataclasses.field(default_factory=list)
```

Each item is either a plain string (rendered as an indented paragraph) or a
`(key, value)` pair (rendered right-aligned). Use `report_exc` to collect a
partial report without letting one failing item abort the rest:

```python
def collect_db_version() -> yuio.dbg.Report:
    report = yuio.dbg.Report("Database")
    with yuio.dbg.report_exc(report, "server_version"):
        report.items.append(("server_version", query_version()))
    return report

@yuio.app.app(
    bug_report=yuio.dbg.ReportSettings(collectors=[collect_db_version]),
)
def main(): ...
```

`report_exc(report: Report, key: str | None)` is a plain (not keyword-only)
two-arg context manager: on exception it appends `(key, "can't collect this
item: {e}")` (or an unkeyed string if `key is None`) instead of raising.

`print_report(*, dest: TextIO | None = None, settings: ReportSettings | bool
| None = None, app: yuio.app.App | None = None)` is what `--bug-report`
calls internally; call it directly only for scripting/testing, not as part
of normal app wiring.

**Gotcha:** define the `@app`-decorated function outside `if __name__ ==
"__main__":` — the Versions section resolves the app's package and its
dependencies from `app.__module__`, which is always `"__main__"` (no dotted
path to resolve) if the app is defined in the entry script itself:

```python
# mypkg/cli.py
@yuio.app.app(bug_report=True)
def main(): ...
```

```python
# mypkg/__main__.py
from mypkg.cli import main

if __name__ == "__main__":
    main.run()
```

**Escape hatch for an app shipped with `bug_report=False`:** `App.run()` handles
the undocumented `--yuio-bug-report--` argument before parsing anything else, so
it prints the report regardless of the `bug_report` setting. Use it to get a
report out of an already-released build; `--bug-report` remains the flag to
document for users.

## See also

- `@yuio.app.app(...)` params and app wiring — app-cli.md.
- PEP 723 single-file distribution of a yuio CLI — scripts.md.
