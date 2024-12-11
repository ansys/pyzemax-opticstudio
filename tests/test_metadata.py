"""Test package metadata."""

import ansys.zemax.opticstudio as zmx


def test_pkg_version():
    assert zmx.__version__ == "0.1.dev0"
