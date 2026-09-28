import logging
import os
import pathlib

import pytest

import yuio.exec
import yuio.io

from typing import Any


def make_script(exitcode=0, as_shell=False):
    if os.name == "nt":
        command = f"echo out_message & echo err_message 1>&2 & exit {exitcode}"
        if as_shell:
            return [command]
        else:
            return ["cmd", "/k", command]
    else:
        command = f"echo out_message && echo err_message 1>&2 && exit {exitcode}"
        if as_shell:
            return [command]
        else:
            return ["sh", "-c", command]


@pytest.mark.parametrize(
    ("handler", "logger_name", "expected_level"),
    [
        (None, "yuio.exec", logging.DEBUG),
        ("custom.logger", "custom.logger", logging.DEBUG),
        (logging.getLogger("custom.logger"), "custom.logger", logging.DEBUG),
    ],
)
def test_exec(capsys, caplog, handler, logger_name, expected_level):
    caplog.set_level(logging.DEBUG)

    if handler is None:
        result = yuio.exec.exec(*make_script())
    else:
        result = yuio.exec.exec(*make_script(), stderr=yuio.exec.with_prefix(handler))

    assert result.stdout.strip() == "out_message"
    assert result.stderr.strip() == "err_message"

    res = capsys.readouterr()
    assert res.out == ""
    assert res.err == ""

    records = [(n, l, m.strip()) for n, l, m in caplog.record_tuples]
    assert (logger_name, expected_level, "-> err_message") in records


def test_exec_stderr_level_via_logger_method(caplog):
    caplog.set_level(logging.DEBUG)
    logger = logging.getLogger("custom.level.logger")

    result = yuio.exec.exec(*make_script(), stderr=logger.info)
    assert result.stdout.strip() == "out_message"

    records = [(n, l, m.strip()) for n, l, m in caplog.record_tuples]
    assert ("custom.level.logger", logging.INFO, "err_message") in records


def test_input():
    if os.name == "nt":
        args = [
            "powershell",
            "-noprofile",
            "-command",
            "[Console]::In.ReadToEnd() | Write-Host -NoNewline",
        ]
    else:
        args = ["cat"]
    result = yuio.exec.exec(*args, input="hello\n")
    assert result.stdout.strip() == "hello"


def test_large_input():
    if os.name == "nt":
        args = [
            "powershell",
            "-noprofile",
            "-command",
            "[Console]::In.ReadToEnd() | Write-Host -NoNewline",
        ]
    else:
        args = ["cat"]
    data = "x" * 1024 * 1024
    result = yuio.exec.exec(*args, input=data + "\n")
    assert result.stdout.strip() == data


def test_env():
    if os.name == "nt":
        args = ["cmd", "/k", "echo %FOO% & exit 0"]
    else:
        args = ["printenv", "FOO"]

    result = yuio.exec.exec(*args, env={"FOO": "BAR"})
    assert result.stdout.strip() == "BAR"


def test_cwd(tmp_path):
    if os.name == "nt":
        args = ["cmd", "/k", "cd & exit 0"]
    else:
        args = ["pwd"]
    result = yuio.exec.exec(*args, cwd=tmp_path)
    assert result.stdout.strip() == str(tmp_path)


@pytest.mark.linux
@pytest.mark.darwin
def test_path(tmp_path):
    yuio.exec.exec("ls", pathlib.Path(tmp_path))


def test_fail():
    try:
        yuio.exec.exec(*make_script(2))
    except yuio.exec.ExecError as e:
        assert "err_message" in e.stderr
        assert e.stdout.strip() == "out_message"
        assert e.returncode == 2
    else:
        assert False, "didn't fail"


def test_dont_capture_io(capsys, caplog):
    caplog.set_level(logging.DEBUG, "yuio.exec")

    result = yuio.exec.exec(*make_script(), capture_io=False)
    assert result is None

    res = capsys.readouterr()
    assert res.out == ""
    assert res.err == ""
    assert " ".join(make_script()) in caplog.messages


def test_no_handlers_when_capture_io_false():
    with pytest.raises(ValueError, match="capture_io"):
        yuio.exec.exec(*make_script(), capture_io=False, stdout=print)  # type: ignore[call-overload]
    with pytest.raises(ValueError, match="capture_io"):
        yuio.exec.exec(*make_script(), capture_io=False, stderr=print)  # type: ignore[call-overload]


def test_dont_capture_io_failing():
    with pytest.raises(yuio.exec.ExecError) as exc_info:
        yuio.exec.exec(*make_script(3), capture_io=False)
    assert exc_info.value.returncode == 3


def test_stderr_none_suppresses_default_forwarding(caplog):
    caplog.set_level(logging.DEBUG, "yuio.exec")
    yuio.exec.exec(*make_script(), stderr=None)
    forwarded = [m for m in caplog.messages if m.startswith("-> ")]
    assert forwarded == []


def test_stdout_handler_callable():
    seen: list[str] = []
    result = yuio.exec.exec(
        *make_script(), stdout=yuio.exec.as_line_handler(seen.append)
    )
    assert "out_message" in seen
    assert result.stdout.strip() == "out_message"


def test_stdout_handler_list():
    seen_a: list[str] = []
    seen_b: list[str] = []
    result = yuio.exec.exec(
        *make_script(),
        stdout=[
            yuio.exec.as_line_handler(seen_a.append),
            yuio.exec.as_line_handler(seen_b.append),
        ],
    )
    assert "out_message" in seen_a
    assert "out_message" in seen_b
    assert result.stdout.strip() == "out_message"


def test_as_line_handler_passes_through():
    seen: list[str] = []
    h = yuio.exec.as_line_handler(seen.append)
    h("plain")
    h("%s formatted", "value")
    assert seen == ["plain", "value formatted"]


def test_stderr_to_message_channel():
    from yuio.io import MessageChannel

    raw_calls: list[tuple[str, tuple[Any, ...]]] = []

    class _Cap(MessageChannel):
        def info(self, msg, *args, **kwargs):
            raw_calls.append((msg, args))

    result = yuio.exec.exec(*make_script(), stderr=_Cap(yuio.io.stderr.term))
    # Line is passed as a format arg, never as the format string itself.
    assert ("%s", ("err_message",)) in raw_calls
    assert result.stderr.strip() == "err_message"


def test_text_false_returns_bytes():
    result = yuio.exec.exec(*make_script(), text=False)
    assert isinstance(result.stdout, bytes)
    assert isinstance(result.stderr, bytes)
    assert result.stdout.strip() == b"out_message"


def test_exec_result_dataclass_str():
    result = yuio.exec.ExecResult[str](stdout="o", stderr="e")
    assert result.stdout == "o"
    assert result.stderr == "e"


def test_exec_result_dataclass_bytes():
    result = yuio.exec.ExecResult[bytes](stdout=b"o", stderr=b"e")
    assert result.stdout == b"o"
    assert result.stderr == b"e"


def test_resolve_handler_callable():
    seen: list[tuple[str, tuple[object, ...]]] = []

    def sink(msg, *args):
        seen.append((msg, args))

    h = yuio.exec._resolve_handler(sink)
    h("hello %s", "world")
    assert seen == [("hello %s", ("world",))]


def test_resolve_handler_logger():
    logger = logging.getLogger("test.resolve.handler.logger")
    assert yuio.exec._resolve_handler(logger) == logger.debug


def test_resolve_handler_logger_name():
    h = yuio.exec._resolve_handler("test.resolve.handler.string")
    assert h == logging.getLogger("test.resolve.handler.string").debug


def test_resolve_handler_message_channel():
    from yuio.io import MessageChannel

    channel = MessageChannel(yuio.io.stderr.term)
    assert yuio.exec._resolve_handler(channel) == channel.info


def test_resolve_handler_message_channel_base():
    from yuio.io import LogTask, SuspendOutput

    with SuspendOutput() as suspender:
        assert yuio.exec._resolve_handler(suspender.stderr) == suspender.stderr.info
    with LogTask("t") as task:
        assert yuio.exec._resolve_handler(task.channel) == task.channel.info


def test_resolve_handler_invalid():
    with pytest.raises(TypeError, match=r"MessageChannelBase"):
        yuio.exec._resolve_handler(123)  # type: ignore[arg-type]


def test_with_prefix_default():
    seen: list[str] = []
    h = yuio.exec.with_prefix(seen.append)
    h("hello")
    h("world")
    assert seen == ["-> hello", "-> world"]


def test_with_prefix_custom():
    seen: list[str] = []
    h = yuio.exec.with_prefix(seen.append, prefix="[stderr] ")
    h("x")
    assert seen == ["[stderr] x"]


def test_with_prefix_resolves_logger():
    logger = logging.getLogger("test.with_prefix.logger")
    h = yuio.exec.with_prefix(logger)
    with pytest.raises(AssertionError):
        # Sanity: it's not the bare logger.debug — it's a wrapper.
        assert h is logger.debug


def test_with_prefix_invokes_resolved_handler(caplog):
    caplog.set_level(logging.DEBUG)
    logger = logging.getLogger("test.with_prefix.invokes")
    h = yuio.exec.with_prefix(logger)
    h("payload")
    assert (
        "test.with_prefix.invokes",
        logging.DEBUG,
        "-> payload",
    ) in caplog.record_tuples
