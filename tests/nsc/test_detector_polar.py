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

"""Tests for DetectorPolarObjectData validation and defaults."""

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.nsc_objects.detectors.polar import DetectorPolarObjectData


@pytest.fixture(scope="module")
def default_nsc_sys(zos_conn):
    zos_conn.reset_system(mode="nsc")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def active_nsc_session(default_nsc_sys):
    yield default_nsc_sys


def test_detector_polar_data_defaults():
    data = DetectorPolarObjectData()

    assert data.max_angle.m == 180
    assert data.radial_size.m == 10
    assert data.num_angular_pixels == 180
    assert data.num_radial_pixels == 181
    assert data.mirroring == zmx.DetectorMirroringMode.OFF
    assert data.mirroring_conserve_energy


@pytest.mark.parametrize("value", (0, 9, 722, 1.5))
def test_detector_polar_data_invalid_num_radial_pixels_raises(value):
    with pytest.raises(ValueError, match="num_radial_pixels"):
        DetectorPolarObjectData(num_radial_pixels=value)


@pytest.mark.parametrize("value", (0, 8, 721, 14, 1.5))
def test_detector_polar_data_invalid_num_angular_pixels_raises(value):
    with pytest.raises(ValueError, match="num_angular_pixels"):
        DetectorPolarObjectData(num_angular_pixels=value)


@pytest.mark.parametrize("value", (0, 0.9, 180.1, 181))
def test_detector_polar_data_invalid_max_angle_raises(value):
    with pytest.raises(ValueError, match="max_angle"):
        DetectorPolarObjectData(max_angle=value)


@pytest.mark.parametrize("value", (0, -1))
def test_detector_polar_data_invalid_radial_size_raises(value):
    with pytest.raises(ValueError, match="radial_size"):
        DetectorPolarObjectData(radial_size=value)


def test_detector_polar_data_accepts_mirroring_string_alias():
    data = DetectorPolarObjectData(mirroring="both")
    assert data.mirroring == zmx.DetectorMirroringMode.BOTH
