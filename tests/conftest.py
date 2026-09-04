# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Hooks for modifying test configuration and fixtures shared by all tests."""

from pathlib import Path

import pytest

import ansys.zemax.opticstudio as zmx


def pytest_addoption(parser):
    """Add a zos_version option to enable specification of AZOS version for test-run."""
    parser.addoption(
        "--zos-version",
        action="store",
        default=None,
        help="Specify the Ansys Zemax OpticStudio application version to use for testing.",
    )


@pytest.fixture(scope="session")
def zos_version(request):
    version = request.config.getoption("--zos-version")

    if not version:  # default to latest stable version
        version = tuple(zmx.where_zos_versions(only="stable").keys())[0]
    else:
        if zmx.utilities.misc.is_path_like(version):
            version = Path(version).expanduser().resolve()
            if not version.exists():
                pytest.exit(reason=f"Specified path --zos-version={version} does not exist!")
            if not version.is_dir():
                pytest.exit(reason=f"Specified path --zos-version={version} is not a directory!")
            if not (version / "ZOSAPI.dll").is_file():
                pytest.exit(reason=f"Specified path --zos-version={version} does not contain a ZOSAPI.dll file!")
        else:
            version = zmx.versioning.AZOSVersion(version)
            installed = zmx.where_zos_versions()
            if version not in installed:
                pytest.exit(
                    reason=(
                        f"Specified --zos-version={version.info} is invalid / not installed. "
                        "The following installed versions were detected: " + ", ".join((str(v.info) for v in installed))
                    )
                )

    return version


@pytest.fixture(scope="session")
def zos_conn(zos_version):
    """Fixture to open a connection to the API and launch ZOS.

    This has a "session" scope so that any test which needs a connection can
    reuse this application instance.
    """
    with zmx.launch_zos(version=zos_version) as zos:
        yield zos


# TODO (sjr) May want to change scope of this in the future, in order to test different
#            zmx.configure options. That would require tear-down code after yield too
#            for clearing any configured environment settings.
@pytest.fixture(scope="session", autouse=True)
def auto_configure():
    """Fixture, used by all tests, to set-up some PyZemax environment setting defaults."""
    zmx.auto_configure(log_level="TRACE", log_system_status_verbosity="All")
    yield


def pytest_collection_modifyitems(config, items):
    """Modify run-order so that metadata tests run first, then launch tests, then everything else."""
    metadata_tests = []
    launch_tests = []
    other_tests = []

    for item in items:
        if "test_metadata.py" in item.nodeid:
            metadata_tests.append(item)
        elif "test_launch.py" in item.nodeid:
            launch_tests.append(item)
        else:
            other_tests.append(item)

    items[:] = metadata_tests + launch_tests + other_tests
