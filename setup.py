from __future__ import annotations

import pathlib
import subprocess
import sys

from setuptools import setup
from setuptools.command.build_py import build_py

STUB_GENERATOR = "scripts/make_stubs"


class BuildPy(build_py):
    def get_source_files(self):
        # Puts the generator in the sdist, which wheels are built from.
        return [*super().get_source_files(), STUB_GENERATOR]

    def run(self):
        super().run()
        if not self.editable_mode:
            out = pathlib.Path(self.build_lib, "yuio")
            subprocess.run(
                [sys.executable, STUB_GENERATOR, "yuio", str(out)], check=True
            )


setup(cmdclass={"build_py": BuildPy})
