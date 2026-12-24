"""Build the independent engine in place on Linux or macOS."""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig

import pybind11


def main():
    here = Path(__file__).resolve().parent
    output = here / ("_engine" + sysconfig.get_config_var("EXT_SUFFIX"))
    flags = ["-undefined", "dynamic_lookup"] if sys.platform == "darwin" else []
    subprocess.run([*shlex.split(os.getenv("CXX", "c++")), "-O3", "-Wall", "-Wextra",
                    "-std=c++17", "-shared", "-fPIC", "-fvisibility=hidden", *flags,
                    "-I" + pybind11.get_include(), "-I" + sysconfig.get_path("include"),
                    str(here / "engine.cpp"), "-o", str(output)], check=True)


if __name__ == "__main__":
    main()
