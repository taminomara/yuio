# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""Read data bundled inside the installed ``yuio`` package.

Every function takes a path *relative to the ``yuio`` package root* (for example
``"_complete/complete.bash"``) and works whether ``yuio`` is installed from a
source checkout (its files exist on disk) or from a wheel (its files live inside
a zip that ``zipimport`` loads). A source/editable install exposes a real
on-disk path; a wheel install does not, so its data is read from the archive.

"""

from __future__ import annotations

import pathlib
import zipfile
import zipimport


def real_path(rel: str) -> pathlib.Path | None:
    """Return the on-disk path of a bundled file, or ``None`` for a wheel install.

    The returned path is *not* checked for existence; ``None`` means the package
    is loaded from a zip and has no on-disk path at all.

    """

    if isinstance(__loader__, zipimport.zipimporter):
        return None
    return pathlib.Path(__file__).parent / rel


def read_text(rel: str) -> str:
    """Read a single bundled text file, from disk or from the wheel archive."""

    if (p := real_path(rel)) is not None:
        return p.read_text()
    # real_path returned None, so yuio is imported directly from a wheel.
    assert isinstance(__loader__, zipimport.zipimporter)
    with zipfile.ZipFile(__loader__.archive) as archive:
        return archive.read("yuio/" + rel).decode()


def extract_tree(rel: str, dest: pathlib.Path) -> None:
    """Extract every bundled file under directory ``rel`` into ``dest``.

    This is the wheel-only counterpart of :func:`real_path`: a source install
    already has the tree on disk (use :func:`real_path`), so this is only called
    when yuio is loaded from a zip. Members are written under ``dest`` preserving
    their layout below ``rel``; a member whose name would resolve outside ``dest``
    (a ``../`` or absolute path) is rejected rather than written, so a corrupt or
    tampered archive cannot escape the destination directory.

    """

    assert isinstance(__loader__, zipimport.zipimporter)
    prefix = "yuio/" + rel.rstrip("/") + "/"
    dest = dest.resolve()
    with zipfile.ZipFile(__loader__.archive) as archive:
        for name in archive.namelist():
            if not name.startswith(prefix) or name.endswith("/"):
                continue
            out = (dest / name[len(prefix) :]).resolve()
            if not out.is_relative_to(dest):
                raise ValueError(f"unsafe archive member escapes destination: {name!r}")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(archive.read(name))
