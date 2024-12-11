"""Hooks for modifying test configuration and fixtures shared by all tests."""

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="session")
def zos_conn():
    """Fixture to open a connection to the API and launch ZOS.

    This has a "session" scope so that any test which needs a connection can
    reuse this application instance.
    """
    with zmx.launch_zos() as zos:
        yield zos


# TODO (sjr) May want to change scope of this in the future, in order to test different
#            zmx.configure options. That would require tear-down code after yield too
#            for clearing any configured environment settings.
@pytest.fixture(scope="session", autouse=True)
def auto_configure():
    """Fixture, used by all tests, to set-up some PyZemax environment setting defaults."""
    zmx.configure()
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
