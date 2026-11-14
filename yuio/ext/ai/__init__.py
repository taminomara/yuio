# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
Install and check the yuio AI guidance skill.

"""

from __future__ import annotations

import os
import pathlib

import yuio._pkg_data
import yuio.app
import yuio.io
from yuio.ext.ai import _resolve

__all__ = [
    "check",
    "install",
    "main",
    "resolve",
]


def _normalize_newlines(text: str) -> str:
    # The bundled skill is read via ``yuio._pkg_data.read_text``, whose on-disk
    # (source install) and zip (wheel install) branches differ in newline
    # handling; normalize before comparing so ``check`` does not report a
    # spurious difference across install types.
    return text.replace("\r\n", "\n").replace("\r", "\n")


# Path to the bundled pointer skill, relative to the ``yuio`` package root.
# Isolated to a named constant so a later unit can adjust the bundle layout.
_SKILL_SRC = "ext/ai/_data/SKILL.md"

# Name of the skill file written into (and looked for in) the target directory.
_SKILL_DST = "SKILL.md"


def _read_bundled_skill() -> str:
    try:
        return yuio._pkg_data.read_text(_SKILL_SRC)
    except (FileNotFoundError, KeyError) as e:
        raise yuio.app.AppError(
            "The yuio AI guidance skill is not available in this installation of yuio"
        ) from e


def _install_skill(target: pathlib.Path | None) -> pathlib.Path:
    if target is None:
        # TODO: offer `select` with custom options when one lands.
        try:
            target = yuio.io.ask[pathlib.Path]("Directory to install the skill into")
        except yuio.io.UserIoError as e:
            raise yuio.app.AppError("A target directory is required: %s", e) from e
    content = _read_bundled_skill()
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise yuio.app.AppError(
            "Could not create the target directory <c path>%s</c>: %s", target, e
        ) from e
    dest = target / _SKILL_DST
    tmp = target / f".{_SKILL_DST}.tmp"
    try:
        tmp.write_text(content)
        os.replace(tmp, dest)
    except OSError as e:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise yuio.app.AppError(
            "Could not write the skill to <c path>%s</c>: %s", dest, e
        ) from e
    return dest


def _check_skill(target: pathlib.Path) -> None:
    installed = target / _SKILL_DST
    if not installed.exists():
        raise yuio.app.AppError(
            "The skill is not installed in <c path>%s</c>: run `install` first",
            target,
        )
    try:
        installed_content = installed.read_text()
    except OSError as e:
        raise yuio.app.AppError(
            "Could not read the installed skill in <c path>%s</c>: %s", installed, e
        ) from e
    if _normalize_newlines(installed_content) != _normalize_newlines(
        _read_bundled_skill()
    ):
        raise yuio.app.AppError(
            "The installed skill in <c path>%s</c> differs from the current "
            "bundled skill: reinstall to update it",
            target,
        )

    try:
        _resolve.resolve_guidance()
    except (_resolve.GuidanceUnavailable, _resolve.CannotPrepareGuidance) as e:
        raise yuio.app.AppError(
            "The installed skill in <c path>%s</c> is present and current, but "
            "its guidance could not be resolved: %s",
            target,
            e,
        ) from e


@yuio.app.app(prog="python -m yuio.ext.ai")
def main():
    """Install and check the yuio AI guidance skill."""


@main.subcommand
def install(target: pathlib.Path | None = None, /):
    """
    Install the yuio AI guidance skill into a directory.

    If no target is given and the terminal is interactive, you'll be prompted
    for one.

    """

    dest = _install_skill(target)
    yuio.io.success("Installed the skill to <c path>%s</c>", dest)


@main.subcommand
def check(target: pathlib.Path, /):
    """
    Check that the yuio AI guidance skill is installed, current, and resolvable.

    """

    _check_skill(target)
    yuio.io.success("The installed skill is present, current, and resolvable")


@main.subcommand
def resolve():
    """
    Print the path to the version-matched yuio AI guidance index.

    Only the resolved path is written to stdout; all notes and errors go to
    stderr, and a failure to resolve exits with a non-zero status, so an AI
    assistant can consume the path directly.

    """

    yuio.io.stdout.info("<c path>%s</c>", _resolve.resolve_guidance())
