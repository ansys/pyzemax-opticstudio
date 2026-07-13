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

"""Test usage of temporary parameter context managers."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from .utils import assert_max_log_level


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    yield zos_conn.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")


@pytest.mark.parametrize(
    "param_info",
    (
        (1, "thickness", (8.6, False), None),
        (1, "thickness", (1.04, True), 8.7),
        (3, "radius", (36.0, False), None),
        (3, "curv", (0.97, True), None),
        (10, "conic", (-0.5, False), None),
        (4, "material", ("SK2", False), "N-BK7"),
        (7, "coating", ("None", False), None),
        (6, "clear_sdia", (1.25, True), None),
    ),
)
def test_single_temp_param_context(double_gauss_sys, param_info, caplog):
    opsys = double_gauss_sys

    surf_num, pname, (first_temp_value, is_frac), second_temp_value = param_info
    param = getattr(opsys[surf_num], pname)
    assert isinstance(param, zmx.parameter.Parameter)

    original_value = param.value
    with param.temp_value(first_temp_value, fractional=is_frac):
        if is_frac:
            expect_value = original_value * first_temp_value
        else:
            expect_value = first_temp_value
        if pname == "material" or pname == "coating":
            assert param.value == expect_value
        else:
            assert pytest.approx(param.value, abs=1e-12) == expect_value

        if second_temp_value is not None:
            param.value = second_temp_value
            if pname == "material" or pname == "coating":
                assert param.value == second_temp_value
            else:
                assert pytest.approx(param.value, abs=1e-12) == second_temp_value

    if pname == "material" or pname == "coating":
        assert param.value == original_value
    else:
        assert pytest.approx(param.value, abs=1e-12) == original_value

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "param_info",
    (
        ("wavelengths", 1, "wavelength", "500 nm"),
        ("fields", 1, "y", 0.5),
        ("wavelengths", "primary", "weight", 0.9),
        ("fields", 2, "x", "0.1 rad"),
        ("fields", 2, "vdy", 0.02),
    ),
)
def test_single_temp_nocell_param_context(double_gauss_sys, param_info, caplog):
    """Test that temp context works for a parameter that doesn't have a cell."""
    opsys = double_gauss_sys

    attr, key, pname, temp_value = param_info
    param = getattr(getattr(opsys, attr)[key], pname)
    assert isinstance(param, zmx.parameter.Parameter)

    original_value = param.value
    with param.temp_value(temp_value):
        expect_value = zmx.Quantity(temp_value).to(original_value.u) if isinstance(temp_value, str) else temp_value
        assert pytest.approx(param.value, abs=1e-12) == expect_value

    assert pytest.approx(param.value, abs=1e-12) == original_value

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "param_info",
    (
        (1, {"thickness": 8.9, "material": "N-BK7", "radius": 35.0}),
        (3, {"curv": 0.05, "conic": -0.3, "coating": "GOLD"}),
        (4, {"material": "SK2", "thickness": "500 um"}),
        (7, {"coating": "None", "clear_sdia": "0.45 in"}),
    ),
)
def test_surface_temp_param_context(double_gauss_sys, param_info, caplog):
    """Test that changes to multiple parameters on a surface are tracked and reversed."""
    opsys = double_gauss_sys

    surf_num, temp_values = param_info
    surf = opsys[surf_num]

    original_values = {pname: getattr(surf, pname).value for pname in temp_values}
    with surf.temp_params():
        for pname, temp_value in temp_values.items():
            setattr(surf, pname, temp_value)

        for pname, temp_value in temp_values.items():
            param = getattr(surf, pname)
            assert isinstance(param, zmx.parameter.Parameter)
            if pname == "material" or pname == "coating":
                assert param.value == temp_value
            else:
                expect_value = zmx.Quantity(temp_value).to(param.value.u) if isinstance(temp_value, str) else temp_value
                assert pytest.approx(param.value, abs=1e-12) == expect_value

    for pname, original_value in original_values.items():
        param = getattr(surf, pname)
        if pname == "material" or pname == "coating":
            assert param.value == original_value
        else:
            assert pytest.approx(param.value, abs=1e-12) == original_value

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "param_info",
    (
        {
            1: {"thickness": 9.2, "material": "N-BK7", "radius": 55.0},
            3: {"curv": 0.08, "conic": 0.222, "coating": "GOLD"},
            4: {"material": "SK2", "thickness": "500 um"},
            7: {"coating": "None"},
        },
    ),
)
def test_opsys_temp_param_context(double_gauss_sys, param_info, caplog):
    """Test that changes to multiple parameters on the system are tracked and reversed."""
    opsys = double_gauss_sys

    surf_params = param_info
    original_values = {
        surf_num: {pname: getattr(opsys[surf_num], pname).value for pname in temp_values}
        for surf_num, temp_values in surf_params.items()
    }
    with opsys.temp_params():
        for surf_num, temp_values in surf_params.items():
            surf = opsys[surf_num]
            for pname, temp_value in temp_values.items():
                setattr(surf, pname, temp_value)

        for surf_num, temp_values in surf_params.items():
            surf = opsys[surf_num]
            for pname, temp_value in temp_values.items():
                param = getattr(surf, pname)
                assert isinstance(param, zmx.parameter.Parameter)
                if pname == "material" or pname == "coating":
                    assert param.value == temp_value
                else:
                    expect_value = (
                        zmx.Quantity(temp_value).to(param.value.u) if isinstance(temp_value, str) else temp_value
                    )
                    assert pytest.approx(param.value, abs=1e-12) == expect_value

    for surf_num, temp_values in original_values.items():
        surf = opsys[surf_num]
        for pname, original_value in temp_values.items():
            param = getattr(surf, pname)
            if pname == "material" or pname == "coating":
                assert param.value == original_value
            else:
                assert pytest.approx(param.value, abs=1e-12) == original_value

    assert_max_log_level(caplog.records, logging.INFO)
