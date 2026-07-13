# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Test launching and closing of ZOS."""

import logging
from pathlib import Path
import warnings

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.zos import ZOS

from .utils import assert_count_log_level, assert_entries_in_data_str, assert_max_log_level

## NOTE: Do not use the zos_conn fixture in any test in this file! These tests are for directly
##       checking the functionality of launching and closing ZOS.


def _check_default_connected(zos: ZOS, expect_version: zmx.versioning.AZOSVersion | Path | str):
    """Sanity checks on a just-launched ZOS instance."""
    assert zos is not None
    assert zos.ZOSAPI is not None
    assert zos.TheApplication is not None

    assert zos.connection_type == zmx.ZOSConnectionType.Standalone

    if not zmx.utilities.misc.is_path_like(expect_version):
        assert zos.version == expect_version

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


def _resolve_installed_version(expect_version: zmx.versioning.AZOSVersion | Path | str) -> zmx.versioning.AZOSVersion:
    if not zmx.utilities.misc.is_path_like(expect_version):
        return expect_version

    version_path = Path(expect_version).resolve()
    return next(version for version, path in zmx.where_zos_versions().items() if path.resolve() == version_path)


def test_list_zos_versions_non_empty():
    assert zmx.where_zos_versions()


def test_launch_with_manual_close(zos_version, caplog):
    zos = zmx.launch_zos(version=zos_version)
    _check_default_connected(zos, expect_version=zos_version)

    zmx.close_zos()
    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_with_other_manual_close(zos_version, caplog):
    zos = zmx.launch_zos(version=zos_version)
    _check_default_connected(zos, expect_version=zos_version)

    zos.close()
    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_with_auto_close(zos_version, caplog):
    with zmx.launch_zos(version=zos_version) as zos:
        _check_default_connected(zos, expect_version=zos_version)

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_stable_version(zos_version, caplog):
    stable_ver, stable_path = tuple(zmx.where_zos_versions(only="stable").items())[0]
    if zmx.utilities.misc.is_path_like(zos_version):
        ver_comp = lambda: zos_version == stable_path
    else:
        ver_comp = lambda: zos_version == stable_ver

    if not ver_comp():
        pytest.skip(
            reason=(
                "Skipping execution of 'test_launch_stable_version' as the AZOS "
                f"version ({zos_version}) being used for this test run is not "
                f"the same as the latest 'stable' version ({stable_ver}); and "
                "different versions cannot be tested during the same Python run-time."
            )
        )
    else:
        with zmx.launch_zos() as zos:
            _check_default_connected(zos, expect_version=zos_version)

        _check_disconnected(zos)

        assert_max_log_level(caplog.records, logging.INFO)


def test_launch_latest_version(zos_version, caplog):
    latest_ver, latest_path = tuple(zmx.where_zos_versions().items())[0]
    if zmx.utilities.misc.is_path_like(zos_version):
        ver_comp = lambda: zos_version == latest_path
    else:
        ver_comp = lambda: zos_version == latest_ver

    if not ver_comp():
        pytest.skip(
            reason=(
                "Skipping execution of 'test_launch_latest_version' as the AZOS "
                f"version ({zos_version}) being used for this test run is not "
                f"the same as the 'latest' version ({latest_ver}); and different versions"
                "cannot be tested during the same Python run-time."
            )
        )
    else:
        with zmx.launch_zos(version="latest") as zos:
            _check_default_connected(zos, expect_version=zos_version)

        _check_disconnected(zos)

        assert_max_log_level(caplog.records, logging.INFO)


def test_launch_version_via_path(zos_version, caplog):
    if zmx.utilities.misc.is_path_like(zos_version):
        pytest.skip(
            reason=(
                "Skipping execution of 'test_launch_version_via_path' as the AZOS "
                f"version ({zos_version}) being used for this test run is already a path."
            )
        )
    else:
        version_path = zmx.where_zos_versions()[zos_version]

        with zmx.launch_zos(version=version_path) as zos:
            _check_default_connected(zos, expect_version=zos_version)

        _check_disconnected(zos)

        assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "sample",
    [
        ("Samples/Sequential/Objectives/Doublet.zmx", "seq"),
        (r"Samples\Sequential\Objectives\Even Asphere.zmx", "seq"),
        ("Samples/Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx", "nsc"),
    ],
)
@pytest.mark.parametrize("no_analyses", [False, True])
def test_launch_and_immediate_load(zos_version, caplog, sample, no_analyses):
    filename, mode = sample
    with zmx.launch_zos(version=zos_version, load=filename, no_analyses=no_analyses) as zos:
        assert zos is not None
        assert zos.ZOSAPI is not None
        assert zos.TheApplication is not None

        assert zos.connection_type == zmx.ZOSConnectionType.Standalone

        assert len(zos.optical_systems) == 1
        assert zos.get_system(0) is zos.primary_system

        assert zos.primary_system.filepath.suffix.casefold() == ".zmx"
        assert Path(filename).as_posix() in zos.primary_system.filepath.with_suffix(".zmx").as_posix()

        if mode == "seq":
            assert zos.primary_system.is_seq
        else:
            assert zos.primary_system.is_nsc

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_launch_with_empty_load_warns(zos_version):
    with pytest.warns(UserWarning, match="Ignoring empty load argument"):
        with zmx.launch_zos(version=zos_version, load="") as zos:
            _check_default_connected(zos, expect_version=zos_version)

    _check_disconnected(zos)


def test_launch_twice_raises(zos_version, caplog):
    with zmx.launch_zos(version=zos_version) as zos:
        with pytest.raises(RuntimeError, match="already active"):
            zmx.launch_zos()

        _check_default_connected(zos, expect_version=zos_version)

    _check_disconnected(zos)

    assert_max_log_level(caplog.records, logging.INFO)


def test_close_without_launch_warns():
    with pytest.warns(UserWarning, match="currently inactive"):
        zmx.close_zos()


def test_close_twice_warns(zos_version):
    with zmx.launch_zos(version=zos_version) as zos:
        _check_default_connected(zos, expect_version=zos_version)

    _check_disconnected(zos)

    with pytest.warns(UserWarning, match="currently inactive"):
        zmx.close_zos()


def test_launch_with_supported_version_window_does_not_warn(zos_version, monkeypatch):
    actual_version = _resolve_installed_version(zos_version)
    monkeypatch.setattr(zmx.versioning, "SUPPORTED_OPTICSTUDIO_MIN", actual_version)
    monkeypatch.setattr(zmx.versioning, "SUPPORTED_OPTICSTUDIO_MAX", actual_version)

    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always")
        with zmx.launch_zos(version=zos_version) as zos:
            _check_default_connected(zos, expect_version=zos_version)

    _check_disconnected(zos)
    assert not [w for w in record if "supported window" in str(w.message)]


def test_launch_with_unsupported_version_window_warns(zos_version, monkeypatch):
    actual_version = _resolve_installed_version(zos_version)
    unsupported_version = zmx.versioning.AZOSVersion(f"{actual_version.epoch}R{actual_version.major + 1}")
    monkeypatch.setattr(zmx.versioning, "SUPPORTED_OPTICSTUDIO_MIN", unsupported_version)
    monkeypatch.setattr(zmx.versioning, "SUPPORTED_OPTICSTUDIO_MAX", unsupported_version)

    with pytest.warns(UserWarning, match="lies outside this supported window"):
        with zmx.launch_zos(version=zos_version) as zos:
            _check_default_connected(zos, expect_version=zos_version)

    _check_disconnected(zos)


def test_launch_invalid_version_arg_raises():
    with pytest.raises(ValueError, match="Invalid formatting for.*version"):
        zmx.launch_zos(version="badly formed")


def test_launch_nonexistent_path_raises():
    with pytest.raises(ValueError, match="version path.*does not exist"):
        zmx.launch_zos(version="nonexist/path/to/azos_install")


@pytest.mark.parametrize("version", ("97R1", "2004R2.01", "1965R1.00 BETA 1965-08-30"))
def test_launch_not_installed_version_raises(version):
    assert zmx.versioning.AZOSVersion(version) not in zmx.where_zos_versions()
    with pytest.raises(ValueError, match=f"Could not locate.*{version}"):
        zmx.launch_zos(version=version)


def test_launch_short_timeout_raises(zos_version, caplog):
    with pytest.raises(
        RuntimeError,
        match="Failed to connect to new OpticStudio application instance within the specified timeout",
    ):
        zmx.launch_zos(version=zos_version, timeout="1 s")

    assert_count_log_level(caplog.records, logging.WARNING, expect_count=1)
    assert_count_log_level(caplog.records, logging.CRITICAL, expect_count=1)


def test_launch_different_version_raises(zos_version):
    versions = zmx.where_zos_versions()
    if len(versions) == 1:
        pytest.skip(
            reason=(
                "Skipping execution of 'test_launch_different_version_raises' as only "
                f"one version ({zos_version}) of AZOS is installed."
            )
        )
    else:
        diff_version = next(v for v in versions if v != zos_version)
        with pytest.raises(RuntimeError, match=f"Cannot change ZOS-API version.*same session"):
            zmx.launch_zos(version=diff_version)
