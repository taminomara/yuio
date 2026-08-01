import pathlib
import zipfile
import zipimport

import pytest

import yuio
import yuio._pkg_data


class TestRealPath:
    def test_returns_package_relative_path_on_source_install(self):
        rel = "_complete/complete.bash"

        result = yuio._pkg_data.real_path(rel)

        expected = pathlib.Path(yuio.__file__).parent / "_complete" / "complete.bash"
        assert result == expected
        assert result is not None
        assert result.exists()

    def test_returns_none_under_zip_loader(self, tmp_path, monkeypatch):
        zip_path = tmp_path / "yuio.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            archive.writestr("yuio/_complete/complete.bash", b"data")
        loader = zipimport.zipimporter(str(zip_path))
        monkeypatch.setattr(yuio._pkg_data, "__loader__", loader)

        assert yuio._pkg_data.real_path("_complete/complete.bash") is None


class TestReadText:
    def test_reads_bundled_file_on_source_install(self):
        rel = "_complete/complete.bash"
        on_disk = pathlib.Path(yuio.__file__).parent / "_complete" / "complete.bash"

        assert yuio._pkg_data.read_text(rel) == on_disk.read_text()

    def test_reads_member_from_zip_matching_on_disk(self, tmp_path, monkeypatch):
        rel = "_complete/complete.bash"
        on_disk = pathlib.Path(yuio.__file__).parent / "_complete" / "complete.bash"
        expected = on_disk.read_text()

        zip_path = tmp_path / "yuio.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            archive.writestr("yuio/" + rel, expected.encode())
        loader = zipimport.zipimporter(str(zip_path))
        monkeypatch.setattr(yuio._pkg_data, "__loader__", loader)

        assert yuio._pkg_data.read_text(rel) == expected


class TestExtractTree:
    def test_extracts_subtree_preserving_layout(self, tmp_path, monkeypatch):
        reldir = "ext/ai/_data"
        a_bytes = b"# guidance index\n"
        b_bytes = b"nested content\n"

        zip_path = tmp_path / "yuio.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            archive.writestr("yuio/" + reldir + "/a.md", a_bytes)
            archive.writestr("yuio/" + reldir + "/sub/b.md", b_bytes)
            # A sibling outside the subtree that must not be extracted.
            archive.writestr("yuio/other.md", b"unrelated\n")
        loader = zipimport.zipimporter(str(zip_path))
        monkeypatch.setattr(yuio._pkg_data, "__loader__", loader)

        dest = tmp_path / "dest"
        yuio._pkg_data.extract_tree(reldir, dest)

        assert (dest / "a.md").read_bytes() == a_bytes
        assert (dest / "sub" / "b.md").read_bytes() == b_bytes
        assert not (dest / "other.md").exists()
        extracted = sorted(
            p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()
        )
        assert extracted == ["a.md", "sub/b.md"]

    def test_extracts_nothing_when_no_members_match(self, tmp_path, monkeypatch):
        zip_path = tmp_path / "yuio.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            archive.writestr("yuio/other/x.md", b"unrelated\n")
        loader = zipimport.zipimporter(str(zip_path))
        monkeypatch.setattr(yuio._pkg_data, "__loader__", loader)

        dest = tmp_path / "dest"
        yuio._pkg_data.extract_tree("ext/ai/_data", dest)

        # No members matched, so nothing was extracted and dest was never created.
        assert not dest.exists()

    def test_rejects_member_escaping_dest(self, tmp_path, monkeypatch):
        reldir = "ext/ai/_data"
        zip_path = tmp_path / "yuio.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            # A traversal member that would resolve outside `dest`.
            archive.writestr("yuio/" + reldir + "/../../../escape.md", b"pwned\n")
        loader = zipimport.zipimporter(str(zip_path))
        monkeypatch.setattr(yuio._pkg_data, "__loader__", loader)

        dest = tmp_path / "dest"
        with pytest.raises(ValueError, match="escapes destination"):
            yuio._pkg_data.extract_tree(reldir, dest)

        # Nothing was written outside dest.
        assert not (tmp_path / "escape.md").exists()
