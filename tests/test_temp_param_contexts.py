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

"""Test usage of temporary parameter context managers."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from .utils import assert_max_log_level


def _assert_value_approx(actual, expected):
    if isinstance(actual, zmx.Quantity):
        expected_value = expected.to(actual.u).magnitude if isinstance(expected, zmx.Quantity) else expected
        assert pytest.approx(actual.magnitude, abs=1e-12) == expected_value
    else:
        expected_value = expected.magnitude if isinstance(expected, zmx.Quantity) else expected
        assert pytest.approx(actual, abs=1e-12) == expected_value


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
            _assert_value_approx(param.value, expect_value)

        if second_temp_value is not None:
            param.value = second_temp_value
            if pname == "material" or pname == "coating":
                assert param.value == second_temp_value
            else:
                _assert_value_approx(param.value, second_temp_value)

    if pname == "material" or pname == "coating":
        assert param.value == original_value
    else:
        _assert_value_approx(param.value, original_value)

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
        _assert_value_approx(param.value, expect_value)

    _assert_value_approx(param.value, original_value)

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
                _assert_value_approx(param.value, expect_value)

    for pname, original_value in original_values.items():
        param = getattr(surf, pname)
        if pname == "material" or pname == "coating":
            assert param.value == original_value
        else:
            _assert_value_approx(param.value, original_value)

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
                    _assert_value_approx(param.value, expect_value)

    for surf_num, temp_values in original_values.items():
        surf = opsys[surf_num]
        for pname, original_value in temp_values.items():
            param = getattr(surf, pname)
            if pname == "material" or pname == "coating":
                assert param.value == original_value
            else:
                _assert_value_approx(param.value, original_value)

    assert_max_log_level(caplog.records, logging.INFO)
