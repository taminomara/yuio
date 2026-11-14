# Contributing to Yuio

## Set up your environment

We use [`uv`] and [`poe`] to run tasks, but it is possible to use pure pip as well.

[`uv`]: https://docs.astral.sh/uv/
[`poe`]: https://poethepoet.natn.io/index.html

### Using pip

1. Create a virtual environment with python `3.14` or newer
   (dev tools are pinned for it, see `.python-version`).

2. Make sure your pip is up to date:

   ```shell
   pip install -U pip
   ```

3. Install Yuio in development mode, and install dev dependencies
   (they include `poe`):

   ```shell
   pip install -e . --group dev
   ```

4. Install pre-commit hooks:

   ```shell
   prek install
   ```

### Using uv

1. Sync your virtual environment:

   ```shell
   uv sync
   ```

2. Install pre-commit hooks:

   ```shell
   uv run prek install
   ```

3. Run `poe` through uv, or [install `poe`] globally:

   ```shell
   uv run poe --help
   uv tool install poethepoet
   ```

[install `poe`]: https://poethepoet.natn.io/installation.html


## Run commands

We use `poe` for most of the tasks:

```shell
poe lint  # Lint and fix code style.
poe type  # Run type checkers.
poe test  # Run tests.
poe test-all  # Run lint, type checkers, and tests for all pythons.
poe test-extra  # Same as test-all, including slow tests.
```

Extra arguments to `test`, `test-all` and `test-extra` go to pytest:

```shell
poe test -k test_io -x
```

Note: `prek` skips untracked files, track new files with `git add -N` first.

You can see all commands in `poe`'s help:

```shell
poe --help
```

Note: the full test suite requires `bash`, `zsh`, `fish`, and `pwsh`
installed on your system.


## Build docs

To build docs, you'll need to install a latest [`VHS`] release.
If you run linux, [`sphinx-vhs`] will download the binaries for you,
otherwise you will have to install it yourself. Note that if you're running WSL
or other system that doesn't have a browser,
you might need to install additional packages:

```shell
sudo apt-get update
sudo apt-get install -y \
    libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 \
    libxkbcommon0 libxdamage1 libgbm1 libpango1.0-0 libasound2
```

After that, use `poe` commands:

```shell
poe doc  # Build HTML.
poe doc-watch  # Run sphinx-autobuild.
```

The first build will take a couple of minutes to record terminal GIFs.

[`VHS`]: https://github.com/charmbracelet/vhs?tab=readme-ov-file#installation
[`sphinx-vhs`]: https://github.com/taminomara/sphinx-vhs
