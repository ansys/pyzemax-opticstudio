"""Test package metadata."""

import ansys.zos.com as pyzos


def test_pkg_version():
    assert pyzos.__version__ == "0.1.dev0"
