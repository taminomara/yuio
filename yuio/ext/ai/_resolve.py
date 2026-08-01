# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""Resolve version-matched yuio AI guidance to a readable on-disk location."""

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

# Path to the bundled guidance tree, relative to the ``yuio`` package root, and
# the index file resolve returns from within it. Both are isolated as named
# constants so a later unit can adjust the bundle layout / index contract.
_GUIDANCE_ROOT = "ext/ai/_data/guidance"
_INDEX = "index.md"

# Name of the version-keyed materialization cache under the per-user cache dir.
_CACHE_NAME = "ai_guidance"


class GuidanceUnavailable(yuio.app.AppError):
    """The guidance bundle is missing, or its index is absent or unreadable."""


class CannotPrepareGuidance(yuio.app.AppError):
    """The guidance cache could not be created or the bundle materialized.

    Kept distinct from :class:`GuidanceUnavailable` so an automated caller can
    tell an unwritable/unusable cache location from a too-old or broken bundle.
    """


def resolve_guidance() -> pathlib.Path:
    """Return the path to the guidance index for the installed yuio version."""

    real = yuio._pkg_data.real_path(_GUIDANCE_ROOT)
    if real is not None:
        # Source / editable install: the bundle is a real on-disk tree.
        return _verified_index(real)
    # Wheel/zip install: materialize the bundle once per yuio version.
    try:
        stable = _cache_root() / _safe_version(yuio.__version__)
    except RuntimeError as e:
        # pathlib.Path.home() raises when no home dir can be determined (e.g. a
        # restricted-UID container with $HOME and $XDG_CACHE_HOME both unset);
        # keep resolve's contract of raising a typed AppError, not a bare error.
        raise CannotPrepareGuidance(
            "could not locate a per-user cache directory for the yuio AI guidance: %s",
            e,
        ) from e
    if (idx := _index_if_ok(stable)) is not None:
        # A prior call already published a complete tree here; reuse it.
        return idx
    _materialize(stable)
    return _verified_index(stable)


def _cache_root() -> pathlib.Path:
    # A per-user cache dir, NOT the world-writable system temp root: on a shared
    # host a co-user could otherwise pre-plant guidance at a predictable temp
    # path, which resolve would trust and feed to an AI assistant. Mirrors the
    # platform dirs yuio's completion installer uses.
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
        stable.parent.mkdir(parents=True, exist_ok=True)
        # A sibling of the stable path (same filesystem) so os.replace is atomic.
        tmp = pathlib.Path(tempfile.mkdtemp(dir=stable.parent))
    except OSError as e:
        raise CannotPrepareGuidance(
            "could not prepare the yuio AI guidance cache: %s", e
        ) from e
    try:
        yuio._pkg_data.extract_tree(_GUIDANCE_ROOT, tmp)
        # Atomic publish of an already-complete tree: no partial state is ever
        # observable at `stable`, and no lock is needed.
        os.replace(tmp, stable)
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        # ValueError: an unsafe archive member; BadZipFile: a corrupt archive.
        shutil.rmtree(tmp, ignore_errors=True)
        if not stable.exists():
            # No peer published a tree here, so this is a genuine preparation
            # failure (bad archive, unsafe member, unwritable cache, ...).
            raise CannotPrepareGuidance(
                "could not materialize the yuio AI guidance: %s", e
            ) from e
        # Else a concurrent writer already published a complete tree; reuse it.
        # resolve_guidance verifies its index next, so a complete-but-index-less
        # tree surfaces consistently as GuidanceUnavailable, never as this error.


def _index_if_ok(root: pathlib.Path) -> pathlib.Path | None:
    # Confirm the index exists AND is readable (not just present): F7 requires a
    # location that points at a *readable* index, so a directory-typed or
    # permission-denied index.md is treated as unavailable, not returned.
    idx = root / _INDEX
    try:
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
