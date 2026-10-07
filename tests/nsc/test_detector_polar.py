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
