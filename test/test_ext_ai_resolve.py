import os
import pathlib
import zipfile
import zipimport

import pytest

import yuio
import yuio._pkg_data
from yuio.ext.ai import _resolve

_ROOT = _resolve._GUIDANCE_ROOT  # "ext/ai/_data/guidance"


def _wheel_bundle(tmp_path, monkeypatch, *, members):
    """Install a fake wheel: a temp zip loaded by a real zipimporter.

    ``members`` maps a path below the guidance root to its bytes. After this,
    ``yuio._pkg_data`` reads as if yuio were installed from that wheel.
    """

    zip_path = tmp_path / "yuio.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        for rel, data in members.items():
            archive.writestr(f"yuio/{_ROOT}/{rel}", data)
    loader = zipimport.zipimporter(str(zip_path))
    monkeypatch.setattr(yuio._pkg_data, "__loader__", loader)


class TestResolveGuidance:
    def test_returns_on_disk_index_for_source_install(self):
        result = _resolve.resolve_guidance()

        expected = (
            pathlib.Path(yuio.__file__).parent
            / "ext"
            / "ai"
            / "_data"
            / "guidance"
            / "index.md"
        )
        assert result == expected
        assert result.is_file()

    def test_missing_index_on_disk_raises_guidance_unavailable(
        self, tmp_path, monkeypatch
    ):
        # A real on-disk bundle whose index is absent must be reported as
        # unavailable; resolve must not return the unverified index path.
        empty_bundle = tmp_path / "guidance"
        empty_bundle.mkdir()
        monkeypatch.setattr(yuio._pkg_data, "real_path", lambda rel: empty_bundle)

        with pytest.raises(_resolve.GuidanceUnavailable):
            _resolve.resolve_guidance()

    def test_wheel_install_materializes_and_returns_version_keyed_index(
        self, tmp_path, monkeypatch
    ):
        _wheel_bundle(
            tmp_path,
            monkeypatch,
            members={
                "index.md": b"# index from wheel\n",
                "references/topics.md": b"# topics from wheel\n",
            },
        )
        cache = tmp_path / "cache"
        monkeypatch.setattr(_resolve, "_cache_root", lambda: cache)

        result = _resolve.resolve_guidance()

        version_dir = cache / _resolve._safe_version(yuio.__version__)
        assert result == version_dir / "index.md"
        assert result.read_bytes() == b"# index from wheel\n"
        # The whole tree is materialized, not just the index.
        assert (version_dir / "references" / "topics.md").read_bytes() == (
            b"# topics from wheel\n"
        )

    def test_second_call_reuses_cache_without_re_extracting(
        self, tmp_path, monkeypatch
    ):
        _wheel_bundle(tmp_path, monkeypatch, members={"index.md": b"# index\n"})
        monkeypatch.setattr(_resolve, "_cache_root", lambda: tmp_path / "cache")

        extract_calls = []
        real_extract = yuio._pkg_data.extract_tree

        def counting_extract(rel, dest):
            extract_calls.append(rel)
            return real_extract(rel, dest)

        monkeypatch.setattr(yuio._pkg_data, "extract_tree", counting_extract)

        first = _resolve.resolve_guidance()
        second = _resolve.resolve_guidance()

        assert first == second
        assert len(extract_calls) == 1

    def test_cannot_prepare_cache_raises_distinct_error(self, tmp_path, monkeypatch):
        _wheel_bundle(tmp_path, monkeypatch, members={"index.md": b"# index\n"})
        monkeypatch.setattr(_resolve, "_cache_root", lambda: tmp_path / "cache")

        def _boom(*args, **kwargs):
            raise OSError("read-only file system")

        monkeypatch.setattr(_resolve.tempfile, "mkdtemp", _boom)

        with pytest.raises(_resolve.CannotPrepareGuidance) as exc:
            _resolve.resolve_guidance()

        # "cannot prepare" is distinct from "guidance unavailable" so the
        # assistant can tell an unwritable cache from a too-old/broken bundle.
        assert not isinstance(exc.value, _resolve.GuidanceUnavailable)

    def test_no_home_dir_raises_cannot_prepare(self, tmp_path, monkeypatch):
        # A wheel install where no per-user cache dir can be located
        # (pathlib.Path.home() raises RuntimeError, e.g. a restricted-UID
        # container with $HOME and $XDG_CACHE_HOME unset) must surface as a
        # typed CannotPrepareGuidance, keeping resolve's return-or-raise-AppError
        # contract intact rather than leaking a bare RuntimeError.
        _wheel_bundle(tmp_path, monkeypatch, members={"index.md": b"# index\n"})
        monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
        monkeypatch.delenv("LOCALAPPDATA", raising=False)

        def _no_home():
            raise RuntimeError("Could not determine home directory.")

        monkeypatch.setattr(pathlib.Path, "home", staticmethod(_no_home))

        with pytest.raises(_resolve.CannotPrepareGuidance):
            _resolve.resolve_guidance()

    def test_lost_publish_race_reuses_winners_complete_tree(
        self, tmp_path, monkeypatch
    ):
        _wheel_bundle(
            tmp_path, monkeypatch, members={"index.md": b"# index from this call\n"}
        )
        cache = tmp_path / "cache"
        monkeypatch.setattr(_resolve, "_cache_root", lambda: cache)
        stable = cache / _resolve._safe_version(yuio.__version__)

        def racing_replace(src, dst):
            # A competing writer publishes a complete tree at `stable` first,
            # so this call's atomic publish loses and fails.
            pathlib.Path(dst).mkdir(parents=True, exist_ok=True)
            (pathlib.Path(dst) / "index.md").write_text("# index from race winner\n")
            raise OSError("target already exists")

        monkeypatch.setattr(_resolve.os, "replace", racing_replace)

        result = _resolve.resolve_guidance()

        # Losing the race is not a failure: the winner's complete tree is reused.
        assert result == stable / "index.md"
        assert result.read_text() == "# index from race winner\n"

    def test_a_failed_extraction_onto_a_damaged_cache_reports_the_cause(
        self, tmp_path, monkeypatch
    ):
        _wheel_bundle(tmp_path, monkeypatch, members={"index.md": b"# index\n"})
        cache = tmp_path / "cache"
        monkeypatch.setattr(_resolve, "_cache_root", lambda: cache)
        # A leftover tree without an index at the cache path.
        (cache / _resolve._safe_version(yuio.__version__)).mkdir(parents=True)

        def failing_extract(rel, dest):
            raise OSError("disk full")

        monkeypatch.setattr(yuio._pkg_data, "extract_tree", failing_extract)

        with pytest.raises(_resolve.CannotPrepareGuidance) as exc:
            _resolve.resolve_guidance()

        assert isinstance(exc.value.__cause__, OSError)

    def test_materialized_wheel_bundle_without_index_raises_unavailable(
        self, tmp_path, monkeypatch
    ):
        # A wheel bundle that extracts a tree but carries no index resolves to
        # "unavailable" (same outcome as a too-old yuio), never an unverified path.
        _wheel_bundle(
            tmp_path, monkeypatch, members={"references/topics.md": b"# topics\n"}
        )
        monkeypatch.setattr(_resolve, "_cache_root", lambda: tmp_path / "cache")

        with pytest.raises(_resolve.GuidanceUnavailable):
            _resolve.resolve_guidance()

    def test_repeat_call_on_index_less_bundle_stays_unavailable(
        self, tmp_path, monkeypatch
    ):
        # The same index-less bundle must raise GuidanceUnavailable on EVERY
        # call — not switch to CannotPrepareGuidance once the (index-less) tree
        # is published to the cache. The two error classes stay distinct (F8).
        _wheel_bundle(
            tmp_path, monkeypatch, members={"references/topics.md": b"# topics\n"}
        )
        monkeypatch.setattr(_resolve, "_cache_root", lambda: tmp_path / "cache")

        with pytest.raises(_resolve.GuidanceUnavailable):
            _resolve.resolve_guidance()
        with pytest.raises(_resolve.GuidanceUnavailable):
            _resolve.resolve_guidance()

    def test_unsafe_or_corrupt_archive_raises_cannot_prepare(
        self, tmp_path, monkeypatch
    ):
        # extract_tree rejects a traversal member with ValueError (and would
        # raise BadZipFile on a corrupt archive); materialize must map either to
        # a clean CannotPrepareGuidance and leave no staging dir behind.
        zip_path = tmp_path / "yuio.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            archive.writestr(f"yuio/{_ROOT}/../../escape.md", b"pwned\n")
        loader = zipimport.zipimporter(str(zip_path))
        monkeypatch.setattr(yuio._pkg_data, "__loader__", loader)
        cache = tmp_path / "cache"
        monkeypatch.setattr(_resolve, "_cache_root", lambda: cache)

        with pytest.raises(_resolve.CannotPrepareGuidance):
            _resolve.resolve_guidance()

        # The staging directory was cleaned up; nothing is left under the cache.
        assert list(cache.iterdir()) == []

    def test_unreadable_index_on_disk_raises_guidance_unavailable(
        self, tmp_path, monkeypatch
    ):
        # An index that exists and is a file but cannot be read must be treated
        # as unavailable (F7), not returned as a "verified" path.
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            pytest.skip("root bypasses file permission bits")
        bundle = tmp_path / "guidance"
        bundle.mkdir()
        idx = bundle / "index.md"
        idx.write_text("# present but unreadable\n")
        idx.chmod(0o000)
        monkeypatch.setattr(yuio._pkg_data, "real_path", lambda rel: bundle)

        try:
            with pytest.raises(_resolve.GuidanceUnavailable):
                _resolve.resolve_guidance()
        finally:
            idx.chmod(0o600)


class TestCacheRoot:
    def test_uses_per_user_cache_not_system_temp(self, tmp_path, monkeypatch):
        # The materialization cache must live in a per-user dir, not the
        # world-writable system temp root, so a co-user cannot pre-plant guidance
        # a local resolve would trust (SEC-001).
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))

        root = _resolve._cache_root()

        assert root.name == "ai_guidance"
        assert root.parent.name == "yuio"
        if os.name != "nt":
            # Honors the per-user XDG cache dir, not a hardcoded temp path.
            assert root == tmp_path / "xdg" / "yuio" / "ai_guidance"
