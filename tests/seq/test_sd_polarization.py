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

"""Test system explorer polarization data."""

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.utilities.misc import is_iterable


@pytest.fixture(scope="module")
def cooke_triplet_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Cooke 40 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_

    pd = opsys_.system_data.polarization
    pd.Jx = 0.0 + 0.0j
    pd.Jy = 1.0 + 0.0j
    pd.unpolarized = True


def test_default_system_polarization_data(cooke_triplet_sys):
    opsys = cooke_triplet_sys
    pd = opsys.system_data.polarization

    assert pd.unpolarized is True
    assert pd.axis_reference == "x"
    assert pd.convert_thin_film_phase is True

    assert pd.jx_magnitude == 0.0
    assert pd.jx_phase == zmx.Quantity(0.0, "deg")
    assert pd.jy_magnitude == 1.0
    assert pd.jy_phase == zmx.Quantity(0.0, "deg")

    assert pd.Jx == 0.0 + 0.0j
    assert pd.Jy == 1.0 + 0.0j

    assert (pd.J == np.array([0.0 + 0.0j, 1.0 + 0.0j], dtype=np.complex128)).all()


@pytest.mark.parametrize(
    "J",
    (
        [1.0, 0.0],  # linear horizontal
        [0.0, 1.0],  # linear vertical
        1.0 / np.sqrt(2),  # linear +45 deg
        (1 / np.sqrt(2)) * np.array([1.0, -1.0]),  # linear -45 deg
        (1 / np.sqrt(2)) * np.array([1.0 + 0.0j, 0.0 - 1.0j]),  # right circular
        (1 / np.sqrt(2)) * np.array([1.0 + 0.0j, 0.0 + 1.0j]),  # left circular
    ),
)
def test_set_jones_vector(cooke_triplet_sys, J):
    opsys = cooke_triplet_sys
    pd = opsys.system_data.polarization

    pd.J = J

    assert pd.unpolarized is False

    expected_J = np.array(J, dtype=np.complex128)
    if not is_iterable(J):
        expected_J = np.array([J, J], dtype=np.complex128)

    np.testing.assert_allclose(pd.J, expected_J, rtol=1e-12, atol=1e-12)
    assert np.isclose(pd.Jx, expected_J[0], rtol=1e-12, atol=1e-12)
    assert np.isclose(pd.Jy, expected_J[1], rtol=1e-12, atol=1e-12)

    if expected_J[0].imag == 0.0:
        if expected_J[0].real >= 0.0:
            assert pd.jx_phase == zmx.Quantity(0.0, "deg")
        else:
            assert pd.jx_phase == zmx.Quantity(180.0, "deg")
    if expected_J[1].imag == 0.0:
        if expected_J[1].real >= 0.0:
            assert pd.jy_phase == zmx.Quantity(0.0, "deg")
        else:
            assert pd.jy_phase == zmx.Quantity(180.0, "deg")
