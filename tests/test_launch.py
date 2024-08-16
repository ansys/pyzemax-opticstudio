"""Test launching and closing of ZOS."""

import logging

import pytest

import ansys.zos.com as pyzos
from ansys.zos.com.zos import ZOS

from .utils import assert_max_log_level


def _check_default_connected(zos: ZOS):
    """Sanity checks on a just-launched ZOS instance."""
    assert zos is not None
    assert zos.ZOSAPI is not None
    assert zos.TheApplication is not None

    assert zos.connection_type == pyzos.ZOSConnectionType.Standalone

    assert len(zos.optical_systems) == 1
    assert zos.get_system("primary") is zos.primary_system
    assert zos.get_system(0) is zos.primary_system


def _check_disconnected(zos: ZOS):
    with pytest.raises(RuntimeError, match="Not connected to ZOS-API"):
        zos.ZOSAPI

    with pytest.raises(RuntimeError, match="Not connected to ZOS-API"):
        zos.TheApplication

    assert zos.connection_type == pyzos.ZOSConnectionType.NotConnected

    assert len(zos.optical_systems) == 0
    assert zos.primary_system is None


def test_launch_with_manual_close(caplog):
    zos = pyzos.launch_zos()
    _check_default_connected(zos)

    pyzos.close_zos()
    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_with_auto_close(caplog):
    with pyzos.launch_zos() as zos:
        _check_default_connected(zos)

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_twice_raises(caplog):
    with pyzos.launch_zos() as zos:
        with pytest.raises(RuntimeError, match="already active"):
            pyzos.launch_zos()

        _check_default_connected(zos)

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_nonexist_dllpath_raises():
    with pytest.raises(FileNotFoundError):
        pyzos.launch_zos(dll_path="non_existent")
