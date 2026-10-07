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

"""Test system explorer aperture data."""

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def cooke_triplet_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Cooke 40 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


def test_default_system_aperture_data(cooke_triplet_sys):
    opsys = cooke_triplet_sys
    ad = opsys.system_data.aperture

    assert ad.aper_type == zmx.SystemApertureType.EntrancePupilDiameter
    assert ad.value.u == opsys.lens_units
    assert ad.value == zmx.Quantity(10.0, opsys.lens_units)
    assert ad.apodization_type == zmx.ApodizationType.Uniform
    assert ad.apodization_factor == 0.0
    assert ad.sdia_margin == zmx.Quantity(0.0, opsys.lens_units)
    assert ad.sdia_margin_pct == 0.0

    pd = opsys.pupil_data
    assert pd.aperture_type == ad.aper_type
    assert pd.aperture_value == ad.value
    assert pd.entrance_diameter == ad.value
    assert pd.exit_diameter > pd.entrance_diameter
    assert pd.apodization_type is None
    assert pd.apodization_factor == 0.0


def test_default_apodization_map(cooke_triplet_sys):
    opsys = cooke_triplet_sys
    apod = opsys.apodization_map(nx=33, ny=33)
    assert isinstance(apod, np.ndarray)
    assert apod.shape == (33, 33)
    assert apod.dtype == np.float64
    assert np.all(apod == 1.0)

    assert opsys.apodization(0, 0) == 1.0
