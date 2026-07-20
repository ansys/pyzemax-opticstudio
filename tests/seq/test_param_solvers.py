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

"""Test parameter solvers in sequential systems."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.parameter.sdia import ChipZoneParameter, ClearSDIAParameter, MechSDIAParameter
from ansys.zemax.opticstudio.parameter.solvers.base import CommonParameterSolver
from ansys.zemax.opticstudio.parameter.solvers.curvature import SeqCurvatureParameterSolver
from ansys.zemax.opticstudio.parameter.solvers.material import MaterialParameterSolver
from ansys.zemax.opticstudio.parameter.solvers.sdia import (
    ChipZoneParameterSolver,
    ClearSDIAParameterSolver,
    MechanicalSDIAParameterSolver,
)
from ansys.zemax.opticstudio.parameter.solvers.tce import TCEParameterSolver
from ansys.zemax.opticstudio.parameter.solvers.thickness import ThicknessParameterSolver

from ..utils import assert_count_log_level, assert_max_log_level


@pytest.fixture(scope="module")
def default_seq_sys(zos_conn):
    zos_conn.reset_system(mode="seq")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


def test_default_state_param_solvers(default_seq_sys, caplog):
    opsys = default_seq_sys

    for param in opsys.iter_params():
        if param.is_auxiliary:
            assert not param.is_solvable
            with pytest.raises(AttributeError, match="does not have an associated solver"):
                _ = param.solver
            continue

        if param.category == zmx.ParameterCategory.Curvature:
            assert param.is_solvable
            assert isinstance(param.solver, SeqCurvatureParameterSolver)
        elif param.category == zmx.ParameterCategory.Thickness:
            assert param.is_solvable
            assert isinstance(param.solver, ThicknessParameterSolver)
        elif param.category == zmx.ParameterCategory.Material:
            assert param.is_solvable
            assert isinstance(param.solver, MaterialParameterSolver)
        elif param.category == zmx.ParameterCategory.Thermal:
            assert param.is_solvable
            assert isinstance(param.solver, TCEParameterSolver)
        elif param.category == zmx.ParameterCategory.SDIA:
            assert param.is_solvable
            if isinstance(param, ClearSDIAParameter):
                assert isinstance(param.solver, ClearSDIAParameterSolver)
            elif isinstance(param, MechSDIAParameter):
                assert isinstance(param.solver, MechanicalSDIAParameterSolver)
            elif isinstance(param, ChipZoneParameter):
                assert isinstance(param.solver, ChipZoneParameterSolver)
            else:
                assert False, f"Unexpected SDIA parameter type: {type(param)}"
        elif param.category in (zmx.ParameterCategory.SurfaceProfile, zmx.ParameterCategory.Misc):
            assert param.is_solvable
            assert isinstance(param.solver, CommonParameterSolver)
        else:
            assert not param.is_solvable
            with pytest.raises(AttributeError, match="does not have an associated solver"):
                _ = param.solver

        if param.is_solvable:
            assert not bool(param.solver.settings)  # default settings should be empty

            for solve_type in param.solver._nominally_supported_solve_types:
                if solve_type == zmx.ParameterSolveType.ObjectPickup:
                    continue
                assert param.solver.supports(solve_type)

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
        {"target": (10, "radius"), "ref": (2, "radius")},
        {"target": (5, "radius"), "ref": (2, "thickness"), "scale": 0.1},
        {"target": (11, "thickness"), "ref": (10, "thickness"), "scale": 10, "offset": 3},
        {"target": (8, "material"), "ref": (1, "material")},
        {"target": (9, "clear_sdia"), "ref": (8, "clear_sdia"), "scale": 1.1},
        {"target": (11, "thickness"), "ref": (11, "radius"), "scale": -1},
    ),
)
def test_solve_valid_surface_pickups(double_gauss_sys, data, caplog):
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

        assert target_param.solver.solve_type == zmx.ParameterSolveType.SurfacePickup
        assert result.old_value == orig_value
        assert target_param.value == result.new_value

        if target_param.is_numeric:
            scale = scale or 1
            if target_pname in ("radius", "curv"):
                # for curvature parameters, scale factor applies to curvature, not radius
                scale = 1 / scale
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

        assert result.exec_time < zmx.Quantity("30 ms")  # should solve quickly

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context


def test_solve_invalid_surface_pickup_ref_surf_after_current(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    target_param = opsys[10].radius
    ref_param = opsys[12].radius  # surface 12 is after surface 10, so should not be a valid pickup reference

    assert target_param.is_solvable
    orig_solve_type = target_param.solver.solve_type
    orig_value = target_param.value
    with pytest.raises(ValueError, match="later surface than the current surface"):
        with target_param.solver.temp_solve("pickup", pickup_param=ref_param, reset_value=True):
            pass

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)


def test_solve_invalid_surface_pickup_ref_param_after_current(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    target_param = opsys[1].radius
    ref_param = opsys[1].thickness  # thickness param comes after radius in the LDE

    assert target_param.is_solvable
    orig_solve_type = target_param.solver.solve_type
    orig_value = target_param.value
    with pytest.raises(ValueError, match="later column.*than the current parameter"):
        with target_param.solver.temp_solve("pickup", pickup_param=ref_param, reset_value=True):
            pass

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)


def test_solve_invalid_surface_pickup_data_type_mismatch(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    target_param = opsys[3].radius
    ref_param = opsys[1].material  # material param is a different data type than radius

    assert target_param.is_solvable
    orig_solve_type = target_param.solver.solve_type
    orig_value = target_param.value
    with pytest.raises(ValueError, match="must be of the same data type"):
        with target_param.solver.temp_solve("pickup", pickup_param=ref_param, reset_value=True):
            pass

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)


def test_solve_last_surface_curvature_marginal_ray_angle(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    param = opsys.last_surface.radius
    orig_solve_type = param.solver.solve_type
    orig_value = param.value
    assert param.is_solvable
    with param.solver.temp_solve(zmx.ParameterSolveType.MarginalRayAngle, angle=-0.15, reset_value=True) as result:
        solve_settings = param.solver.settings
        assert solve_settings.angle.value == zmx.Quantity(-0.15, "deg")

        assert param.solver.solve_type == zmx.ParameterSolveType.MarginalRayAngle
        assert result.new_value < orig_value
        assert result.old_value == orig_value
        assert param.value == result.new_value

        assert result.exec_time < zmx.Quantity("30 ms")  # should solve quickly

    assert param.solver.solve_type == orig_solve_type
    assert pytest.approx(param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)
