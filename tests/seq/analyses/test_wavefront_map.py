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

"""Test FFT-PSF analysis."""

import logging

import pytest

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_wavefront_map_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_wavefront_map() as an:
        assert an.is_open

        assert an.surf is opsys.image_surface
        assert an.field is opsys.get_field(1)
        assert an.wave is opsys.primary_wavelength
        assert an.sampling == "64x64"
        assert an.polarization is None
        assert not an.ref_to_primary
        assert an.use_exit_pupil
        assert not an.remove_tilt
        assert an.subaper_x == 0
        assert an.subaper_y == 0
        assert an.subaper_r == 1

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag"},
        {"wave": 1, "sampling": "64x64", "use_exit_pupil": False},
        {"wave": "opsys.system_data.wavelengths.maximum", "ref_to_primary": True},
        {"remove_tilt": True, "surf": "opsys.stop_surface", "polarization": "ex"},
        {"wave": 2, "field": 2, "polarization": "ey"},
        {"subaper_x": 0.25, "subaper_y": -0.5, "subaper_r": 0.2},
    ),
)
def test_exec_wavefront_map(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_wavefront_map(**settings)

    assert out.units_x.dimensionless
    assert out.units_y.dimensionless
    assert out.units_z.dimensionless
    assert out.metadata.used_exit_pupil == settings.get("use_exit_pupil", True)
    assert out.metadata.polarization == settings.get("polarization", None)
    assert out.metadata.removed_tilt == settings.get("remove_tilt", False)

    assert len(out.metadata.field) == 1
    assert len(out.metadata.wave) == 1
    assert len(out.metadata.ref_wave) == 1

    if settings.get("ref_to_primary", False):
        assert out.metadata.ref_wave == {opsys.primary_wavelength.name: opsys.primary_wavelength.getdata()}
    else:
        assert out.metadata.ref_wave == out.metadata.wave

    expect_sx, expect_sy, expect_sr = (
        settings.get("subaper_x", 0),
        settings.get("subaper_y", 0),
        settings.get("subaper_r", 1),
    )
    sx, sy, sr = out.metadata.subaper_xyr
    assert sx == pytest.approx(expect_sx)
    assert sy == pytest.approx(expect_sy)
    assert sr == pytest.approx(expect_sr)

    X, Y = out.mesh
    if expect_sx == 0 and expect_sy == 0 and expect_sr == 1:
        assert out.z_masked.mask[X**2 + Y**2 > 1.0 + max(out.dx, out.dy)].all()

    Z = out.z
    assert Z.shape == out.shape

    assert_max_log_level(caplog.records, logging.INFO)
