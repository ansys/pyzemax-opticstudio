"""Test updating optical systems and retrieving their current status."""

import pytest


@pytest.mark.parametrize(
    "sample",
    [
        ("Sequential/Objectives/Doublet.zmx", "seq"),
        ("Sequential/Objectives/Even Asphere.zmx", "seq"),
        ("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx", "nsc"),
    ],
)
def test_get_current_system_status(zos_conn, sample, caplog):
    zos = zos_conn

    filepath, mode = sample
    zos.load_sample(filepath)
    opsys = zos.primary_system
    assert opsys.is_seq if mode == "seq" else opsys.is_nsc

    assert opsys.check_current_status() is None
    assert f"System '{opsys.name}' has no current warning or error" in caplog.text


@pytest.mark.parametrize(
    "sample",
    [
        ("Sequential/Objectives/Doublet.zmx", "seq"),
        ("Sequential/Objectives/Even Asphere.zmx", "seq"),
        ("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx", "nsc"),
    ],
)
def test_update_system_get_status(zos_conn, sample, caplog):
    zos = zos_conn

    filepath, mode = sample
    zos.load_sample(filepath)
    opsys = zos.primary_system
    assert opsys.is_seq if mode == "seq" else opsys.is_nsc

    assert opsys.update() is None
    assert f"System '{opsys.name}' updated successfully" in caplog.text
