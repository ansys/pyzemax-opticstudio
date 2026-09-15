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

"""Test references to wavelengths, in particular when appending / removing."""

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def default_nsc_sys(zos_conn):
    zos_conn.reset_system(mode="nsc")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def reset_to_default(zos_conn, default_nsc_sys):
    yield default_nsc_sys
    zos_conn.reset_system(default_nsc_sys, mode="nsc")


def test_basic_wave_access(default_nsc_sys):
    opsys = default_nsc_sys

    wavelengths = opsys.system_data.wavelengths
    assert len(wavelengths) == opsys.TheSystem.SystemData.Wavelengths.NumberOfWavelengths

    for i in range(len(wavelengths)):
        assert wavelengths[i + 1] is opsys.get_wavelength(i + 1)

    for wave in wavelengths:
        assert wavelengths[wave.name] is wave


def test_access_appended_wave(default_nsc_sys):
    opsys = default_nsc_sys

    wavelengths = opsys.system_data.wavelengths

    orig_wave = wavelengths[1]

    new_wave = wavelengths.append(0.6)
    assert len(wavelengths) == opsys.TheSystem.SystemData.Wavelengths.NumberOfWavelengths

    assert wavelengths[len(wavelengths)] is new_wave
    assert wavelengths[new_wave.number] is new_wave
    assert new_wave is not orig_wave
    assert new_wave.number == orig_wave.number + 1


def test_remove_wave_check_references(default_nsc_sys):
    opsys = default_nsc_sys
    wl_v = "500 nm"

    wavelengths = opsys.system_data.wavelengths

    orig_wave = wavelengths[1]
    orig_wave.wavelength = wl_v

    new_wave = wavelengths.append("600 nm")
    new_wl = new_wave.wavelength
    assert len(wavelengths) == opsys.TheSystem.SystemData.Wavelengths.NumberOfWavelengths

    data = wavelengths.remove(orig_wave)
    assert len(wavelengths) == opsys.TheSystem.SystemData.Wavelengths.NumberOfWavelengths
    assert abs(data.wavelength.to_base_units().m - zmx.Quantity(wl_v).to_base_units().m) < 1e-10

    assert wavelengths[1] is new_wave
    assert wavelengths[1].TheRow is new_wave.TheRow
    assert wavelengths[1].wavelength == new_wl
