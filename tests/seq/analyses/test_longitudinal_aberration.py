"""Test longitudinal aberration analyses."""

import logging

import numpy as np

from ...utils import assert_max_log_level, assert_no_nan_or_inf, get_expected_waves


def test_verify_longitudinal_aberration_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_longitudinal_aberration() as an:
        assert an.is_open

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_longitudinal_aberration(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    out = opsys.analyses.run_longitudinal_aberration()

    assert out.units_x == opsys.lens_units
    assert out.units_y.dimensionless

    expect_waves = get_expected_waves({}, opsys=opsys)

    xq = out.x
    assert xq.units == out.units_x
    x = xq.m

    y = out.y
    assert len(y.dtype.names) == len(expect_waves)

    for wave in expect_waves:
        assert out.has_wave_data(wave)

        data = out.get(wave)
        assert isinstance(data, np.ndarray)
        assert data.shape == x.shape
        assert_no_nan_or_inf(data)

    assert_max_log_level(caplog.records, logging.INFO)
