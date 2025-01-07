"""Test Spot analyses."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_max_log_level,
    evaluate_lazy_settings,
    get_expected_fields,
    get_expected_waves,
)


@pytest.fixture(scope="module")
def wide_angle_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_standard_spot_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    with opsys.analyses.open_standard_spot() as an:
        assert an.is_open

        assert an.surf is opsys.image_surface
        assert an.field == "all"
        assert an.wave == "all"
        assert an.ray_density == 6
        assert an.pattern == "hexapolar"
        assert an.refer_to == "chief"
        assert not an.use_direction_cosines
        assert not an.use_pol
        assert not an.scatter_rays

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.minimum_mag", "use_pol": True},
        {"refer_to": "centroid", "pattern": "square", "scatter_rays": True},
        {"wave": "opsys.primary_wavelength", "ray_density": 8},
        {"field": 2, "wave": 1, "refer_to": "middle", "pattern": "dithered"},
        {"surf": "opsys.stop_surface", "use_direction_cosines": True},
        {"pattern": "hexapolar", "refer_to": "vertex", "scatter_rays": True, "use_pol": True},
    ),
)
def test_exec_standard_spot(wide_angle_sys, settings, caplog):
    opsys = wide_angle_sys

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_standard_spot(**settings)

    assert out.metadata.spatial_units == opsys.lens_units

    expect_fields = get_expected_fields(settings, opsys=opsys)
    expect_waves = get_expected_waves(settings, opsys=opsys)

    assert len(out.spot_info) == len(expect_fields) * len(expect_waves)

    refer_to = settings.get("refer_to", "chief")
    for field in expect_fields:
        for wave in expect_waves:
            info = out[(field, wave)]

            assert info.field == field.getdata()
            assert info.wavelength == wave.getdata()

            if field.x.m == 0 or refer_to == "middle" or refer_to == "vertex":
                assert info.x_reference.m == pytest.approx(0)
            else:
                assert info.x_reference.m != pytest.approx(0)

            if field.y.m == 0 or refer_to == "middle" or refer_to == "vertex":
                assert info.y_reference.m == pytest.approx(0)
            else:
                assert info.y_reference.m != pytest.approx(0)

    assert_max_log_level(caplog.records, logging.INFO)
