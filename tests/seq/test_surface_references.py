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

"""Test references to surfaces, in particular when inserting / removing."""

from dataclasses import fields

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def default_seq_sys(zos_conn):
    zos_conn.reset_system(mode="seq")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def reset_to_default(zos_conn, default_seq_sys):
    yield default_seq_sys
    zos_conn.reset_system(default_seq_sys, mode="seq")


def test_basic_surface_access(default_seq_sys):
    opsys = default_seq_sys

    assert len(opsys) == opsys.LDE.NumberOfSurfaces

    assert opsys.object_surface is opsys[0]
    assert opsys.stop_surface is opsys[1]
    assert opsys.image_surface is opsys[2]

    for i in range(len(opsys)):
        assert opsys[i] is opsys.get(i)

    for surf in opsys:
        assert opsys[surf.name] is surf


@pytest.mark.parametrize("before_image", [True, False])
def test_access_appended_surface(default_seq_sys, before_image):
    opsys = default_seq_sys

    orig_last_surf = opsys.image_surface

    surf = opsys.append(before_image=before_image)
    assert len(opsys) == opsys.LDE.NumberOfSurfaces
    assert opsys[surf.number] is surf

    if before_image:
        assert surf.number == orig_last_surf.number - 1
        assert opsys.image_surface is orig_last_surf
        assert opsys[len(opsys) - 2] is surf
    else:
        assert surf.number == orig_last_surf.number + 1
        assert opsys[len(opsys) - 1] is surf
        assert surf is not orig_last_surf
        assert opsys.image_surface is surf


def test_insert_surface_check_references(default_seq_sys):
    opsys = default_seq_sys

    middle_surf = opsys[1]
    mid_radius = middle_surf.radius
    middle_surf.radius = 10

    new_second_surf = opsys.insert(1, data=zmx.surfaces.StandardData(radius=-45.5, thickness=2))
    assert len(opsys) == opsys.LDE.NumberOfSurfaces

    assert opsys[1] is new_second_surf
    assert new_second_surf.radius is not middle_surf.radius
    assert new_second_surf.radius is not mid_radius
    assert new_second_surf.radius.value != mid_radius.value

    assert opsys[2] is middle_surf
    assert opsys[2].TheRow is middle_surf.TheRow
    assert opsys[2].radius is mid_radius
    assert opsys[2].radius.TheCell is mid_radius.TheCell
    assert opsys[2].radius.value == mid_radius.value


def test_remove_surface_check_references(default_seq_sys):
    opsys = default_seq_sys

    image_surf = opsys.image_surface
    im_z = image_surf.thickness

    stop_z_v = 1
    stop_k_v = 0.1

    opsys.stop_surface.thickness = stop_z_v
    opsys.stop_surface.conic = stop_k_v
    data = opsys.remove(opsys.stop_surface)
    assert len(opsys) == opsys.LDE.NumberOfSurfaces

    assert data.thickness.m == stop_z_v
    assert data.conic.m == stop_k_v

    assert opsys[1] is image_surf
    assert opsys[1].TheRow is image_surf.TheRow
    assert opsys.image_surface is opsys.stop_surface
    assert opsys[1].thickness is im_z
    assert opsys[1].thickness.TheCell is im_z.TheCell


@pytest.mark.parametrize(
    "new_type",
    [
        (zmx.SurfaceType.Biconic, zmx.typing.BiconicSurface),
        (zmx.SurfaceType.BlackBoxLens, zmx.typing.BlackBoxSurface),
        (zmx.SurfaceType.EvenAspheric, zmx.typing.EvenAsphere),
        (zmx.SurfaceType.AlternateEven, zmx.typing.AlternateEvenAsphere),
        (zmx.SurfaceType.ExtendedAsphere, zmx.typing.ExtendedEvenAsphere),
        (zmx.SurfaceType.OddAsphere, zmx.typing.OddAsphere),
        (zmx.SurfaceType.AlternateOdd, zmx.typing.AlternateOddAsphere),
        (zmx.SurfaceType.ExtendedOddAsphere, zmx.typing.ExtendedOddAsphere),
        (zmx.SurfaceType.Fresnel, zmx.typing.FresnelSurface),
        (zmx.SurfaceType.ExtendedFresnel, zmx.typing.ExtendedFresnelSurface),
        (zmx.SurfaceType.CylinderFresnel, zmx.typing.CylinderFresnelSurface),
        (zmx.SurfaceType.GeneralizedFresnel, zmx.typing.GeneralizedFresnelSurface),
        (zmx.SurfaceType.QTypeAsphere, zmx.typing.QTypeAsphere),
        (zmx.SurfaceType.ZernikeStandardSag, zmx.typing.ZernikeStandardSag),
        (zmx.SurfaceType.CubicSpline, zmx.typing.CubicSpline),
        (zmx.SurfaceType.ExtendedCubicSpline, zmx.typing.ExtendedCubicSpline),
        (zmx.SurfaceType.GridSag, zmx.typing.GridSagSurface),
        (zmx.SurfaceType.DiffractionGrating, zmx.typing.DiffractionGratingSurface),
        (zmx.SurfaceType.Paraxial, zmx.typing.ParaxialSurface),
        (zmx.SurfaceType.ParaxialXY, zmx.typing.ParaxialXYSurface),
        (zmx.SurfaceType.Polynomial, zmx.typing.PolynomialSurface),
        (zmx.SurfaceType.ExtendedPolynomial, zmx.typing.ExtendedPolynomialSurface),
        (zmx.SurfaceType.Tilted, zmx.typing.TiltedSurface),
        (zmx.SurfaceType.CoordinateBreak, zmx.typing.CoordinateBreak),
        (zmx.SurfaceType.Irregular, zmx.typing.IrregularSurface),
        (zmx.SurfaceType.JonesMatrix, zmx.typing.JonesMatrixSurface),
        (zmx.SurfaceType.MuellerMatrix, zmx.typing.MuellerMatrixSurface),
        (zmx.SurfaceType.ABCD, zmx.typing.ABCDSurface),
        (zmx.SurfaceType.Atmospheric, zmx.typing.AtmosphericSurface),
    ],
)
def test_change_surface_type_check_references(default_seq_sys, new_type):
    opsys = default_seq_sys

    surf = opsys[1]
    orig_params = surf.get_params()

    typ, expect_cls = new_type
    surf = surf.change_type(typ)
    assert isinstance(surf, expect_cls)
    assert surf.data_type == typ
    assert surf.data_class_type == expect_cls.data_class_type
    assert opsys[1] is surf

    for field in fields(surf.data_class_type):
        assert hasattr(surf, field.name)

    for op, cp in zip(orig_params, surf.get_params()):
        if type(op) == type(cp):
            assert cp is not op
