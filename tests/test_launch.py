"""Test launching and closing of ZOS."""

import logging
from pathlib import Path

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.zos import ZOS

from .utils import assert_entries_in_data_str, assert_max_log_level

## NOTE: Do not use the zos_conn fixture in any test in this file! These tests are for directly
##       checking the functionality of launching and closing ZOS.


def _check_default_connected(zos: ZOS):
    """Sanity checks on a just-launched ZOS instance."""
    assert zos is not None
    assert zos.ZOSAPI is not None
    assert zos.TheApplication is not None

    assert zos.connection_type == zmx.ZOSConnectionType.Standalone

    assert len(zos.optical_systems) == 1
    assert zos.get_system("primary") is zos.primary_system
    assert zos.get_system(0) is zos.primary_system

    assert_entries_in_data_str(str(zos), type(zos.metadata))

    assert zmx.get_zos() is zos


def _check_disconnected(zos: ZOS):
    with pytest.raises(RuntimeError, match="Not connected to ZOS-API"):
        zos.ZOSAPI

    with pytest.raises(RuntimeError, match="Not connected to ZOS-API"):
        zos.TheApplication

    with pytest.raises(RuntimeError, match="currently inactive"):
        zmx.get_zos()

    assert zos.connection_type == zmx.ZOSConnectionType.NotConnected

    assert len(zos.optical_systems) == 0
    assert zos.primary_system is None


def test_list_zos_versions_non_empty():
    assert zmx.where_zos_versions()


def test_launch_with_manual_close(caplog):
    zos = zmx.launch_zos()
    _check_default_connected(zos)

    zmx.close_zos()
    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_with_other_manual_close(caplog):
    zos = zmx.launch_zos()
    _check_default_connected(zos)

    zos.close()
    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_with_auto_close(caplog):
    with zmx.launch_zos() as zos:
        _check_default_connected(zos)

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_latest_version(caplog):
    with zmx.launch_zos(version="latest") as zos:
        _check_default_connected(zos)

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("use_path", (True, False))
def test_launch_specific_version(caplog, use_path):
    versions = zmx.where_zos_versions()

    if use_path:
        version = tuple(versions.values())[0]
    else:
        version = tuple(versions.keys())[0]

    with zmx.launch_zos(version=version) as zos:
        _check_default_connected(zos)

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "sample",
    [
        ("Samples/Sequential/Objectives/Doublet.zmx", "seq"),
        (r"Samples\Sequential\Objectives\Even Asphere.zmx", "seq"),
        ("Samples/NSC_Data1.zmx", "nsc"),
    ],
)
def test_launch_and_immediate_load(caplog, sample):
    filename, mode = sample
    with zmx.launch_zos(load=filename) as zos:
        assert zos is not None
        assert zos.ZOSAPI is not None
        assert zos.TheApplication is not None

        assert zos.connection_type == zmx.ZOSConnectionType.Standalone

        assert len(zos.optical_systems) == 1
        assert zos.get_system(0) is zos.primary_system

        assert zos.primary_system.filepath.suffix.casefold() == ".zmx"
        assert (
            Path(filename).as_posix() in zos.primary_system.filepath.with_suffix(".zmx").as_posix()
        )

        if mode == "seq":
            assert zos.primary_system.is_seq
        else:
            assert zos.primary_system.is_nsc

    _check_disconnected(zos)

    # TODO (sjr) Change to just logging.INFO once detector object wrappers implemented, as
    #            currently a warning will be logged for not-yet-wrapped types
    assert_max_log_level(caplog.records, logging.INFO if mode == "seq" else logging.WARNING)


def test_launch_twice_raises(caplog):
    with zmx.launch_zos() as zos:
        with pytest.raises(RuntimeError, match="already active"):
            zmx.launch_zos()

        _check_default_connected(zos)

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_close_without_launch_warns():
    with pytest.warns(UserWarning, match="currently inactive"):
        zmx.close_zos()


def test_close_twice_warns():
    with zmx.launch_zos() as zos:
        _check_default_connected(zos)

    _check_disconnected(zos)

    with pytest.warns(UserWarning, match="currently inactive"):
        zmx.close_zos()


def test_launch_invalid_version_arg_raises():
    with pytest.raises(ValueError, match="Invalid version"):
        zmx.launch_zos(version="badly formed")


def test_launch_nonexistent_path_raises():
    with pytest.raises(ValueError, match="version path.*does not exist"):
        zmx.launch_zos(version="nonexist/path/to/azos_install")


@pytest.mark.parametrize("version", ("97R1", "2004R2.01", "1965R1.00 BETA 1965-08-30"))
def test_launch_not_installed_version_raises(version):
    assert version not in zmx.where_zos_versions()
    with pytest.raises(ValueError, match=f"Could not locate.*{version}"):
        zmx.launch_zos(version=version)
