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

"""Test Spot analyses."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
    get_expected_fields,
    get_expected_waves,
)


def test_verify_standard_spot_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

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
def test_exec_standard_spot(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_standard_spot(**settings)

    assert out.metadata.spatial_units == zmx.Unit("um")
    assert out.metadata.lens_units == opsys.lens_units

    expect_fields = get_expected_fields(settings, opsys=opsys)
    expect_waves = get_expected_waves(settings, opsys=opsys)

    assert len(out.spot_info) == len(expect_fields) * len(expect_waves)

    refer_to = settings.get("refer_to", "chief")
    for field in expect_fields:
        for wave in expect_waves:
            info = out[(field, wave)]

            assert info.field == field.getdata()
            assert info.wavelength == wave.getdata()

            if field.x.value.m == 0 or refer_to == "middle" or refer_to == "vertex":
                assert info.x_reference.m == pytest.approx(0)
            else:
                assert info.x_reference.m != pytest.approx(0)

            if field.y.value.m == 0 or refer_to == "middle" or refer_to == "vertex":
                assert info.y_reference.m == pytest.approx(0)
            else:
                assert info.y_reference.m != pytest.approx(0)

    wgt_geo = out.weighted_geo_spot_size
    wgt_rms = out.weighted_rms_spot_size
    assert_no_nan_or_inf(wgt_geo.m)
    assert_no_nan_or_inf(wgt_rms.m)
    assert wgt_geo >= wgt_rms

    assert_max_log_level(caplog.records, logging.INFO)
