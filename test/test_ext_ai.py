import io
import subprocess
import sys

import pytest

import yuio._pkg_data
import yuio.app
import yuio.ext.ai
import yuio.ext.ai._resolve
import yuio.io
import yuio.term


def _tty(*, interactive: bool) -> yuio.term.Term:
    return yuio.term.Term(
        io.StringIO(),
        io.StringIO(),
        ostream_is_tty=interactive,
        istream_is_tty=interactive,
    )


def _fake_ask(result):
    """Stand in for ``yuio.io.ask[...]("...")``, returning ``result``."""

    class _Ask:
        def __class_getitem__(cls, item):
            return lambda *args, **kwargs: result

    return _Ask


class TestInstallSkill:
    def test_writes_bundled_skill_to_given_target(self, tmp_path):
        target = tmp_path / "skills"

        dest = yuio.ext.ai._install_skill(target)

        assert dest == target / "SKILL.md"
        assert dest.read_text() == yuio._pkg_data.read_text(yuio.ext.ai._SKILL_SRC)

    def test_no_target_non_interactive_raises_and_writes_nothing(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.setattr(yuio.term, "get_tty", lambda: _tty(interactive=False))

        with pytest.raises(yuio.app.AppError, match="target"):
            yuio.ext.ai._install_skill(None)

        assert list(tmp_path.iterdir()) == []

    def test_no_target_interactive_prompts_and_writes(self, tmp_path, monkeypatch):
        chosen = tmp_path / "prompted"
        monkeypatch.setattr(yuio.term, "get_tty", lambda: _tty(interactive=True))
        monkeypatch.setattr(yuio.io, "ask", _fake_ask(chosen))

        dest = yuio.ext.ai._install_skill(None)

        assert dest == chosen / "SKILL.md"
        assert dest.read_text() == yuio._pkg_data.read_text(yuio.ext.ai._SKILL_SRC)

    def test_overwrites_existing_skill(self, tmp_path):
        target = tmp_path / "skills"
        target.mkdir()
        (target / "SKILL.md").write_text("stale content that must be replaced")

        dest = yuio.ext.ai._install_skill(target)

        assert dest.read_text() == yuio._pkg_data.read_text(yuio.ext.ai._SKILL_SRC)

    def test_missing_bundle_raises_and_writes_nothing(self, tmp_path, monkeypatch):
        monkeypatch.setattr(yuio.ext.ai, "_SKILL_SRC", "ext/ai/_data/does-not-exist.md")
        target = tmp_path / "skills"

        with pytest.raises(yuio.app.AppError, match="not available"):
            yuio.ext.ai._install_skill(target)

        assert not target.exists()

    def test_non_directory_target_raises_no_partial_artifact(self, tmp_path):
        target = tmp_path / "not_a_dir"
        target.write_text("i am a file")

        with pytest.raises(yuio.app.AppError, match="could not create"):
            yuio.ext.ai._install_skill(target)

        assert target.read_text() == "i am a file"

    def test_unwritable_target_raises_no_partial_artifact(self, tmp_path):
        target = tmp_path / "readonly"
        target.mkdir()
        target.chmod(0o500)  # read + execute, no write

        try:
            with pytest.raises(yuio.app.AppError, match="could not write"):
                yuio.ext.ai._install_skill(target)

            assert not (target / "SKILL.md").exists()
        finally:
            target.chmod(0o700)  # restore so tmp cleanup can remove it

    def test_missing_bundle_wheel_keyerror_raises(self, tmp_path, monkeypatch):
        # On a wheel install, a missing bundled member raises KeyError from
        # zipfile; it must map to the same clean "not available" AppError as the
        # source-install FileNotFoundError case (the primary distribution path).
        def _keyerror(rel):
            raise KeyError(rel)

        monkeypatch.setattr(yuio._pkg_data, "read_text", _keyerror)
        target = tmp_path / "skills"

        with pytest.raises(yuio.app.AppError, match="not available"):
            yuio.ext.ai._install_skill(target)

        assert not target.exists()

    def test_reinstall_write_failure_preserves_existing_skill(
        self, tmp_path, monkeypatch
    ):
        target = tmp_path / "skills"
        good = yuio.ext.ai._install_skill(target)
        original = good.read_text()

        def _boom(*args, **kwargs):
            raise OSError("disk full")

        monkeypatch.setattr(yuio.ext.ai.os, "replace", _boom)

        with pytest.raises(yuio.app.AppError, match="could not write"):
            yuio.ext.ai._install_skill(target)

        # The atomic write leaves the previously-good skill untouched and the
        # temp file cleaned up.
        assert good.read_text() == original
        assert list(target.iterdir()) == [good]


class TestCheckSkill:
    def test_missing_target_raises(self):
        with pytest.raises(yuio.app.AppError, match="target"):
            yuio.ext.ai._check_skill(None)

    def test_not_installed_raises(self, tmp_path):
        with pytest.raises(yuio.app.AppError, match="not installed"):
            yuio.ext.ai._check_skill(tmp_path)

    def test_stale_or_modified_raises(self, tmp_path):
        (tmp_path / "SKILL.md").write_text("modified content, not the bundled skill")

        with pytest.raises(yuio.app.AppError, match="differs"):
            yuio.ext.ai._check_skill(tmp_path)

    def test_present_and_current_returns_normally(self, tmp_path):
        yuio.ext.ai._install_skill(tmp_path)  # writes the current bundled skill

        assert yuio.ext.ai._check_skill(tmp_path) is None

    def test_unreadable_installed_skill_raises_clean(self, tmp_path):
        # A SKILL.md that cannot be read (here: a directory) must produce a
        # clean AppError, not a traceback, so check stays CI-safe.
        (tmp_path / "SKILL.md").mkdir()

        with pytest.raises(yuio.app.AppError, match="could not read"):
            yuio.ext.ai._check_skill(tmp_path)

    def test_ignores_newline_differences(self, tmp_path, monkeypatch):
        # A bundled skill read with CRLF (a wheel read) must still compare equal
        # to an installed copy with LF, so check does not falsely report drift.
        (tmp_path / "SKILL.md").write_text("line one\nline two\n")
        monkeypatch.setattr(
            yuio.ext.ai, "_read_bundled_skill", lambda: "line one\r\nline two\r\n"
        )

        assert yuio.ext.ai._check_skill(tmp_path) is None

    def test_present_but_guidance_unavailable_raises(self, tmp_path, monkeypatch):
        # A present-and-current skill whose guidance nonetheless fails to resolve
        # (a too-old/broken bundle) is the false-green D6 closes: check must probe
        # resolve and report a distinct "guidance-unresolvable" failure.
        yuio.ext.ai._install_skill(tmp_path)  # present and current

        def _unavailable():
            raise yuio.ext.ai._resolve.GuidanceUnavailable(
                "guidance is not available in this installation of yuio"
            )

        monkeypatch.setattr(yuio.ext.ai._resolve, "resolve_guidance", _unavailable)

        with pytest.raises(yuio.app.AppError) as exc:
            yuio.ext.ai._check_skill(tmp_path)

        message = str(exc.value)
        # Distinct from the not-installed and stale-or-modified states.
        assert "not installed" not in message
        assert "differs" not in message
        assert "resolve" in message
        # The underlying reason is surfaced and the original error is chained.
        assert "not available in this installation of yuio" in message
        assert isinstance(exc.value.__cause__, yuio.ext.ai._resolve.GuidanceUnavailable)

    def test_present_but_cannot_prepare_guidance_raises(self, tmp_path, monkeypatch):
        # An unusable cache location is the other way resolve fails; check must
        # surface it with the same check-context "guidance-unresolvable" framing,
        # not leak the raw resolve-side error.
        yuio.ext.ai._install_skill(tmp_path)  # present and current

        def _cannot_prepare():
            raise yuio.ext.ai._resolve.CannotPrepareGuidance(
                "could not prepare the yuio AI guidance cache"
            )

        monkeypatch.setattr(yuio.ext.ai._resolve, "resolve_guidance", _cannot_prepare)

        with pytest.raises(yuio.app.AppError) as exc:
            yuio.ext.ai._check_skill(tmp_path)

        message = str(exc.value)
        assert "present and current" in message
        assert "could not be resolved" in message
        assert "could not prepare the yuio AI guidance cache" in message
        assert isinstance(
            exc.value.__cause__, yuio.ext.ai._resolve.CannotPrepareGuidance
        )


class TestCli:
    def test_install_writes_skill_and_exits_zero(self, tmp_path):
        target = tmp_path / "skills"

        with pytest.raises(SystemExit) as exc:
            yuio.ext.ai.main.run(["install", str(target)])

        assert exc.value.code == 0
        assert (target / "SKILL.md").read_text() == yuio._pkg_data.read_text(
            yuio.ext.ai._SKILL_SRC
        )

    def test_check_present_and_current_exits_zero(self, tmp_path):
        yuio.ext.ai._install_skill(tmp_path)

        with pytest.raises(SystemExit) as exc:
            yuio.ext.ai.main.run(["check", str(tmp_path)])

        assert exc.value.code == 0

    def test_check_not_installed_exits_nonzero(self, tmp_path):
        with pytest.raises(SystemExit) as exc:
            yuio.ext.ai.main.run(["check", str(tmp_path)])

        assert exc.value.code == 1

    def test_check_unresolvable_guidance_exits_nonzero(self, tmp_path, monkeypatch):
        # A present-and-current skill whose guidance does not resolve must fail
        # the CI-facing check, not pass on the pointer alone (D6 false green).
        yuio.ext.ai._install_skill(tmp_path)

        def _unavailable():
            raise yuio.ext.ai._resolve.GuidanceUnavailable("nope")

        monkeypatch.setattr(yuio.ext.ai._resolve, "resolve_guidance", _unavailable)

        with pytest.raises(SystemExit) as exc:
            yuio.ext.ai.main.run(["check", str(tmp_path)])

        assert exc.value.code == 1

    def test_unknown_subcommand_exits_nonzero(self):
        with pytest.raises(SystemExit) as exc:
            yuio.ext.ai.main.run(["definitely-not-a-subcommand"])

        assert exc.value.code == 1

    def test_python_m_entrypoint_installs(self, tmp_path):
        target = tmp_path / "skills"

        result = subprocess.run(
            [sys.executable, "-m", "yuio.ext.ai", "install", str(target)],
            check=False,
            capture_output=True,
        )

        assert result.returncode == 0
        assert (target / "SKILL.md").read_text() == yuio._pkg_data.read_text(
            yuio.ext.ai._SKILL_SRC
        )

    def test_resolve_prints_only_the_index_path_to_stdout(self):
        result = subprocess.run(
            [sys.executable, "-m", "yuio.ext.ai", "resolve"],
            check=False,
            capture_output=True,
            text=True,
        )

        expected = yuio.ext.ai._resolve.resolve_guidance()
        assert result.returncode == 0
        # The machine-output contract: stdout carries only the index path, so an
        # automated caller can consume it directly.
        assert result.stdout == f"{expected}\n"

    def test_resolve_exits_nonzero_when_guidance_unresolvable(self, monkeypatch):
        def _unavailable():
            raise yuio.ext.ai._resolve.GuidanceUnavailable("nope")

        monkeypatch.setattr(yuio.ext.ai._resolve, "resolve_guidance", _unavailable)

        with pytest.raises(SystemExit) as exc:
            yuio.ext.ai.main.run(["resolve"])

        assert exc.value.code == 1
