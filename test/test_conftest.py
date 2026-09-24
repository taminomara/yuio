import io
import os.path

import yuio.term
from yuio import _t

from .conftest import MergedOStreams


class TestMockedTerminal:
    def test_the_two_sides_are_one_device(
        self, ostream: io.StringIO, istream: _t.TextIO
    ):
        assert yuio.term._same_device(ostream, istream) is True

    def test_the_standard_streams_are_places_of_their_own(
        self, ostream: io.StringIO, stdout: io.StringIO, stderr: io.StringIO
    ):
        assert yuio.term._same_device(ostream, stdout) is False
        assert yuio.term._same_device(ostream, stderr) is False
        assert yuio.term._same_device(stdout, stderr) is False


class TestMergedOStreams:
    def test_merged_streams_are_the_same_open_file(
        self, merged_ostreams: MergedOStreams
    ):
        assert os.path.sameopenfile(
            merged_ostreams.first.fileno(), merged_ostreams.second.fileno()
        )

    def test_other_stream_is_a_different_open_file(
        self, merged_ostreams: MergedOStreams
    ):
        assert not os.path.sameopenfile(
            merged_ostreams.first.fileno(), merged_ostreams.other.fileno()
        )
        assert not os.path.sameopenfile(
            merged_ostreams.second.fileno(), merged_ostreams.other.fileno()
        )

    def test_merged_streams_share_a_write_position(
        self, merged_ostreams: MergedOStreams
    ):
        merged_ostreams.first.write("a\n")
        merged_ostreams.second.write("b\n")

        assert merged_ostreams.merged_path.read_text() == "a\nb\n"
