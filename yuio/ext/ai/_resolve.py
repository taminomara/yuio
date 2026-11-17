# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
Resolve version-matched yuio AI guidance to a readable on-disk location.

"""

from __future__ import annotations

import os
import pathlib
import re
import shutil
import tempfile
import zipfile

import yuio
import yuio._pkg_data
import yuio.app

_GUIDANCE_ROOT = "ext/ai/_data/guidance"
_INDEX = "index.md"
_CACHE_NAME = "ai_guidance"


class GuidanceUnavailable(yuio.app.AppError):
    """
    The guidance bundle is missing, or its index is absent or unreadable.

    """


class CannotPrepareGuidance(yuio.app.AppError):
    """
    The guidance cache could not be created or the bundle materialized.

    """


def resolve_guidance() -> pathlib.Path:
    """
    Return the path to the guidance index for the installed yuio version.

    """

    real = yuio._pkg_data.real_path(_GUIDANCE_ROOT)
    if real is not None:
        # Source / editable install: the bundle is a real on-disk tree.
        return _verified_index(real)
    # Wheel/zip install: materialize the bundle once per yuio version.
    try:
        stable = _cache_root() / _safe_version(yuio.__version__)
    except RuntimeError as e:
        raise CannotPrepareGuidance(
            "Could not locate a per-user cache directory for the yuio AI guidance: %s",
            e,
        ) from e
    if (idx := _index_if_ok(stable)) is not None:
        return idx
    _materialize(stable)
    return _verified_index(stable)


def _cache_root() -> pathlib.Path:
    if os.name == "nt":
        base = pathlib.Path(
            os.environ.get("LOCALAPPDATA") or (pathlib.Path.home() / "AppData/Local")
        )
    else:
        base = pathlib.Path(
            os.environ.get("XDG_CACHE_HOME") or (pathlib.Path.home() / ".cache")
        )
    return base / "yuio" / _CACHE_NAME


def _safe_version(version: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", version)


def _materialize(stable: pathlib.Path) -> None:
    try:
        stable.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        tmp = pathlib.Path(tempfile.mkdtemp(dir=stable.parent))
    except OSError as e:
        raise CannotPrepareGuidance(
            "Could not prepare the yuio AI guidance cache: %s", e
        ) from e
    extracted = False
    try:
        yuio._pkg_data.extract_tree(_GUIDANCE_ROOT, tmp)
        extracted = True
        os.replace(tmp, stable)
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        shutil.rmtree(tmp, ignore_errors=True)
        # A publish lost to a concurrent call leaves that call's tree at
        # `stable`; the caller verifies its index.
        if not (extracted and stable.exists()):
            raise CannotPrepareGuidance(
                "Could not materialize the yuio AI guidance: %s", e
            ) from e


def _index_if_ok(root: pathlib.Path) -> pathlib.Path | None:
    idx = root / _INDEX
    try:
        if not idx.exists() or not idx.is_file():
            return None
        # Try reading to rule out existing but unreadable file.
        with idx.open("rb") as f:
            f.read(1)
    except OSError:
        return None
    return idx


def _verified_index(root: pathlib.Path) -> pathlib.Path:
    idx = _index_if_ok(root)
    if idx is None:
        raise GuidanceUnavailable(
            "the yuio AI guidance is not available in this installation of yuio"
        )
    return idx
