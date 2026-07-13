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

"""Test parameter solvers in non-sequential systems."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.parameter.solvers.base import CommonParameterSolver
from ansys.zemax.opticstudio.parameter.solvers.material import MaterialParameterSolver

from ..utils import assert_count_log_level, assert_max_log_level


@pytest.fixture(scope="module")
def default_nsc_sys(zos_conn):
    zos_conn.reset_system(mode="nsc")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system
    yield opsys_


def test_default_state_param_solvers(default_nsc_sys, caplog):
    opsys = default_nsc_sys

    for param in opsys.iter_params():
        if param.category == zmx.ParameterCategory.Material:
            assert param.is_solvable
            assert isinstance(param.solver, MaterialParameterSolver)

        if param.is_solvable:
            if param.category != zmx.ParameterCategory.Material:
                assert isinstance(param.solver, CommonParameterSolver)
            assert not bool(param.solver.settings)  # default settings should be empty

            for solve_type in param.solver._nominally_supported_solve_types:
                if solve_type == zmx.ParameterSolveType.SurfacePickup:
                    continue
                if (
                    param.category == zmx.ParameterCategory.Material
                    and solve_type
                    in (
                        zmx.ParameterSolveType.MaterialModel,
                        zmx.ParameterSolveType.MaterialSubstitute,
                        zmx.ParameterSolveType.MaterialOffset,
                    )
                    and isinstance(param.owner, zmx.typing.NullObject)
                ):
                    assert not param.solver.supports(solve_type)
                else:
                    assert param.solver.supports(solve_type)
        else:
            with pytest.raises(AttributeError, match="does not have an associated solver"):
                _ = param.solver

    assert_max_log_level(caplog.records, logging.INFO)


def test_set_all_params_as_variable(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    num_set = opsys.set_all_params_variable()
    assert num_set > 0

    for param in opsys.iter_params():
        if param.can_be_variable:
            assert param.solver.solve_type == zmx.ParameterSolveType.Variable
    assert len(opsys.get_variable_params()) == num_set

    num_cleared = opsys.clear_variable_params()
    assert num_cleared == num_set

    for param in opsys.iter_params():
        if param.can_be_variable:
            assert param.solver.solve_type != zmx.ParameterSolveType.Variable

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "data",
    (
        {"target": (10, "z"), "ref": (9, "z"), "offset": 60},
        {"target": (2, "tx"), "ref": (2, "y")},
        {"target": (13, "y"), "ref": (12, "y"), "scale": 0.1, "offset": -zmx.Quantity("24 um")},
        {"target": (8, "material"), "ref": (5, "material")},
        {"target": (7, "thickness"), "ref": (3, "front_radius"), "scale": 0.1},
    ),
)
def test_solve_valid_object_pickups(double_gauss_sys, data, caplog):
    opsys = double_gauss_sys

    target_surf, target_pname = data["target"]
    target_param = getattr(opsys[target_surf], target_pname)

    ref_surf, ref_pname = data["ref"]
    ref_param = getattr(opsys[ref_surf], ref_pname)

    scale = data.get("scale", None)
    offset = data.get("offset", None)

    assert target_param.is_solvable
    orig_solve_type = target_param.solver.solve_type
    orig_value = target_param.value
    with target_param.solver.temp_solve(
        "pickup", pickup_param=ref_param, scale_factor=scale, offset=offset, reset_value=True
    ) as result:
        solve_settings = target_param.solver.settings
        assert solve_settings.pickup_param is ref_param

        assert target_param.solver.solve_type == zmx.ParameterSolveType.ObjectPickup
        assert result.old_value == orig_value
        assert target_param.value == result.new_value

        if target_param.is_numeric:
            scale = scale or 1
            if target_pname in ("radius", "curv"):
                # for curvature parameters, scale factor applies to curvature, not radius
                scale = 1 / scale

            if not isinstance(offset, zmx.Quantity):
                offset = zmx.Quantity(offset or 0, ref_param.value.units)

            expect_value = scale * ref_param.value + offset
            if target_pname == "curv":
                expect_value = 1 / expect_value
            assert pytest.approx(result.new_value) == expect_value
        else:
            assert result.new_value == ref_param.value

        assert_max_log_level(caplog.records, logging.INFO)

        with pytest.raises(RuntimeError, match="Cannot set value.*clear the solver"):
            target_param.value = orig_value  # should not be able to set value while solver is active
            assert_count_log_level(caplog.records, logging.ERROR, expect_count=1)

        assert result.exec_time < zmx.Quantity("40 ms")  # should solve quickly

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context


def test_solve_invalid_object_pickup_ref_surf_after_current(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    target_param = opsys[5].z
    ref_param = opsys[9].z  # object 9 is after object 5, so should not be a valid pickup reference

    assert target_param.is_solvable
    orig_solve_type = target_param.solver.solve_type
    orig_value = target_param.value
    with pytest.raises(ValueError, match="later object than the current object"):
        with target_param.solver.temp_solve("pickup", pickup_param=ref_param, reset_value=True):
            pass

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)


def test_solve_invalid_object_pickup_ref_param_after_current(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    target_param = opsys[2].ty
    ref_param = opsys[2].tz  # Tilt about Z param comes after Tilt about Y in the NCE

    assert target_param.is_solvable
    orig_solve_type = target_param.solver.solve_type
    orig_value = target_param.value
    with pytest.raises(ValueError, match="later column.*than the current parameter"):
        with target_param.solver.temp_solve("pickup", pickup_param=ref_param, reset_value=True):
            pass

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)


def test_solve_invalid_object_pickup_data_type_mismatch(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    target_param = opsys[8].front_radius
    ref_param = opsys[4].material  # material param is a different data type than radius

    assert target_param.is_solvable
    orig_solve_type = target_param.solver.solve_type
    orig_value = target_param.value
    with pytest.raises(ValueError, match="must be of the same data type"):
        with target_param.solver.temp_solve("pickup", pickup_param=ref_param, reset_value=True):
            pass

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)
