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
