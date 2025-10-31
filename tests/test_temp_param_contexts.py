"""Test usage of temporary parameter context managers."""

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    opsys_.analyses.close_all()
    yield opsys_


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
def test_single_temp_param_context(double_gauss_sys, param_info):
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
