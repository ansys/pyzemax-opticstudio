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
