# PEP 723 single-file scripts (adopter pattern)

Ship a yuio CLI as one self-contained script instead of an installed
package with a `[project.scripts]` entry point — inline PEP 723 metadata
declares the dependency, `uv` resolves it into an ephemeral environment at
run time:

```python
#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["yuio"]
# ///

import yuio.app


@yuio.app.app
def main(): ...


if __name__ == "__main__":
    main.run()
```

Run as `./mytool.py` (mark executable; the shebang invokes `uv run
--script`) or explicitly as `uv run --script mytool.py` — no project
install, `pip install`, or manual virtualenv needed by the person running
it. Fits small single-file ops/deploy tools distributed standalone rather
than as part of a package.

## See also

- Minimal `@yuio.app.app` + `main.run()` wiring — app-cli.md.
- `--bug-report` support tooling for a distributed CLI — dbg.md.
