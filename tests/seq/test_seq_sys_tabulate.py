"""Test tabulation of surface data in sequential systems."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ..utils import assert_max_log_level


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


def test_tabulate_surfaces(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    tables = opsys.tabulate()
    base_table = tables.get("*")
    assert base_table is not None
    assert base_table.row_count == opsys.num_surfaces
    assert len(tables) == 1  # only Standard surfaces in this system

    assert_max_log_level(caplog.records, logging.INFO)
