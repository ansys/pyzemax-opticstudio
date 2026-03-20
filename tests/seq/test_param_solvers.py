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

from ..utils import assert_max_log_level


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
                assert param.solver.supports(solve_type)

    assert_max_log_level(caplog.records, logging.INFO)


def test_set_all_params_as_variable(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    num_set = opsys.set_all_params_variable()
    assert num_set > 0

    for param in opsys.iter_params():
        if param.can_be_variable:
            assert param.solver.solve_type.casefold() == "variable"
    assert len(opsys.get_variable_params()) == num_set

    num_cleared = opsys.clear_variable_params()
    assert num_cleared == num_set

    for param in opsys.iter_params():
        if param.can_be_variable:
            assert param.solver.solve_type.casefold() != "variable"

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("data", ({"target": (10, "radius"), "ref": (2, "radius")},))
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

        assert target_param.solver.solve_type.casefold() == "surfacepickup"
        assert result.old_value == orig_value
        assert target_param.value == result.new_value

        scale = scale or 1
        offset = zmx.Quantity(offset or 0, ref_param.value.units)

        assert pytest.approx(result.new_value) == scale * ref_param.value + offset

        assert result.exec_time < zmx.Quantity("15 ms")  # should solve quickly

    assert target_param.solver.solve_type == orig_solve_type
    assert pytest.approx(target_param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("pname", ("radius", "curv"))
def test_solve_last_surface_curvature_marginal_ray_angle(double_gauss_sys, pname, caplog):
    opsys = double_gauss_sys

    param = getattr(opsys.last_surface, pname)
    orig_solve_type = param.solver.solve_type
    orig_value = param.value
    assert param.is_solvable
    with param.solver.temp_solve("marginal ray angle", angle=-0.15, reset_value=True) as result:
        solve_settings = param.solver.settings
        assert solve_settings.angle.value == zmx.Quantity(-0.15, "deg")

        assert param.solver.solve_type.casefold() == "marginalrayangle"
        if pname == "radius":
            assert result.new_value < orig_value
        else:
            assert result.new_value > orig_value
        assert result.old_value == orig_value
        assert param.value == result.new_value

        assert result.exec_time < zmx.Quantity("5 ms")  # should solve quickly

    assert param.solver.solve_type == orig_solve_type
    assert pytest.approx(param.value) == orig_value  # value should be reset after context

    assert_max_log_level(caplog.records, logging.INFO)
