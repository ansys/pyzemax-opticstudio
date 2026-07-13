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

"""Test various tools associated with sequential systems."""

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


def test_remove_and_apply_coatings(double_gauss_sys):
    opsys = double_gauss_sys

    removed = opsys.remove_coatings()
    assert all(not surf.coating for surf in opsys)
    assert all(not surf.has_coating for surf in opsys)
    # Surfaces which have glass-air boundaries should have had their coatings removed
    assert removed == opsys.get_boundary_surfaces()

    removed_again = opsys.remove_coatings()
    assert removed_again == []

    added = opsys.apply_coating("AR")
    # Coatings should only be applied to surfaces with glass-air boundaries, which should
    # be the same surfaces that had coatings removed
    assert added == opsys.get_boundary_surfaces()
    for surf in opsys:
        if surf in added:
            assert surf.coating.value == "AR"
        else:
            assert not surf.has_coating

    added_again = opsys.apply_coating("AR")
    assert added_again == []


def test_apply_nonexistent_coating_raises(double_gauss_sys):
    opsys = double_gauss_sys
    with pytest.raises(ValueError, match="Coating 'Nonexistent' is not in the list of available coatings"):
        opsys.apply_coating("Nonexistent")


@pytest.mark.parametrize("to_aperture_type", ["circular", "floating"])
def test_convert_semi_diameters_to_apertures(double_gauss_sys, to_aperture_type):
    opsys = double_gauss_sys

    removed = opsys.remove_apertures()
    # This file has no apertures defined, so nothing should be removed
    assert removed == []

    added = opsys.convert_semi_diameters(to_aperture_type)
    assert len(added) == len(opsys) - 2  # all but the object and image surfaces should have apertures added
    assert opsys.object_surface not in added
    assert opsys.image_surface not in added

    for surf in opsys:
        if surf.is_object or surf.is_image:
            assert surf.aperture_type is None
            assert surf.aperture is None
        else:
            match to_aperture_type:
                case "circular":
                    assert surf.aperture_type == zmx.enums.apertures.SurfaceApertureType.CircularAperture
                    assert isinstance(surf.aperture, zmx.typing.CircularApertureSettings)
                    assert surf.aperture.decenter_x.value.m == 0
                    assert surf.aperture.decenter_y.value.m == 0
                    assert surf.aperture.min_radius.value.m == 0
                    assert surf.aperture.max_radius.value == surf.clear_sdia.value
                case "floating":
                    assert surf.aperture_type == zmx.enums.apertures.SurfaceApertureType.FloatingAperture
                    assert isinstance(surf.aperture, zmx.typing.FloatingApertureSettings)

    removed_again = opsys.remove_apertures()
    assert removed_again == added
    assert all(surf.aperture_type is None and surf.aperture is None for surf in opsys)
