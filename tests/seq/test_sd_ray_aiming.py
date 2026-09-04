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

"""Test system explorer ray aiming settings."""

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def default_seq_sys(zos_conn):
    zos_conn.reset_system(mode="seq")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(scope="module")
def wide_angle_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Wide angle lens 210 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


def test_empty_system_ray_aiming_settings(default_seq_sys):
    opsys = default_seq_sys
    ray_aiming = opsys.system_data.ray_aiming

    assert ray_aiming.mode is None
    assert ray_aiming.algorithm is None
    assert not ray_aiming.is_enabled


def test_wide_angle_system_ray_aiming_settings(wide_angle_sys):
    opsys = wide_angle_sys
    ray_aiming = opsys.system_data.ray_aiming

    assert ray_aiming.mode == "paraxial"
    assert ray_aiming.algorithm == "default"
    assert ray_aiming.is_enabled
    assert ray_aiming.use_cache
    assert not ray_aiming.auto_compute_pupil_shifts
    assert not ray_aiming.scale_pupil_shifts
    assert ray_aiming.pupil_shift_x == zmx.Quantity(0.0, opsys.lens_units)
    assert ray_aiming.pupil_shift_y == zmx.Quantity(0.0, opsys.lens_units)
    assert ray_aiming.pupil_shift_z == zmx.Quantity(0.0, opsys.lens_units)
    assert ray_aiming.pupil_compress_x == 0.0
    assert ray_aiming.pupil_compress_y == 0.0
    pshifts = ray_aiming.pupil_shifts
    assert isinstance(pshifts, zmx.Quantity)
    assert isinstance(pshifts.m, np.ndarray)
    assert pshifts.m.shape == (3,)
    assert pshifts.m.dtype == np.float64
    assert np.all(pshifts.m == 0.0)
    pcompress = ray_aiming.pupil_compression
    assert isinstance(pcompress, np.ndarray)
    assert pcompress.shape == (2,)
    assert pcompress.dtype == np.float64
    assert np.all(pcompress == 0.0)


@pytest.mark.parametrize("ray_aim_mode", ["paraxial", "real", None])
def test_wide_angle_system_pupil_aberrations_switching_mode(wide_angle_sys, ray_aim_mode):
    opsys = wide_angle_sys
    ray_aiming = opsys.system_data.ray_aiming

    ray_aiming.mode = ray_aim_mode
    assert ray_aiming.mode == ray_aim_mode

    out = opsys.analyses.run_pupil_aberration_fan(field=opsys.fields.maximum_mag, wave=opsys.primary_wavelength)
    y = out[(opsys.fields.maximum_mag, opsys.primary_wavelength)]
    assert isinstance(y.m, np.ndarray)
    assert y.dimensionless

    if ray_aim_mode is None:
        # With ray aiming off, the widest angle field will not succeed in tracing rays
        # to the pupil, so the pupil aberration fan analysis should return NaN values
        assert np.all(np.isnan(y.m))
    else:
        # With ray aiming on, the pupil aberration fan analysis should return valid values
        # for the widest angle field, and since this is a paraxial lens design, the values
        # should be close to zero.
        assert not np.any(np.isnan(y.m))
        assert np.all(np.abs(y.m) < 1e-6)
