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

"""Test references to objects, in particular when inserting / removing."""

from dataclasses import fields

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


def test_basic_object_access(default_nsc_sys):
    opsys = default_nsc_sys

    assert len(opsys) == opsys.NCE.NumberOfObjects

    for i in range(len(opsys)):
        assert opsys[i + 1] is opsys.get(i + 1)

    for obj in opsys:
        assert opsys[obj.name] is obj


def test_access_appended_object(default_nsc_sys):
    opsys = default_nsc_sys

    orig_last_obj = opsys[1]

    obj = opsys.append()
    assert len(opsys) == opsys.NCE.NumberOfObjects
    assert opsys[len(opsys)] is obj
    assert opsys[obj.number] is obj
    assert obj is not orig_last_obj
    assert obj.number == orig_last_obj.number + 1


def test_insert_object_check_references(default_nsc_sys):
    opsys = default_nsc_sys

    orig_obj = opsys[1]
    orig_obj_z = orig_obj.z
    orig_obj.z = 5

    new_obj = opsys.insert(1, data=zmx.nsc_objects.NullObjectData(x=-1, y=1, z=12))
    assert len(opsys) == opsys.NCE.NumberOfObjects

    assert opsys[1] is new_obj
    assert new_obj.z is not orig_obj.z
    assert new_obj.z is not orig_obj_z
    assert new_obj.z.value != orig_obj_z.value

    assert opsys[2] is orig_obj
    assert opsys[2].TheRow is orig_obj.TheRow
    assert opsys[2].z is orig_obj_z
    assert opsys[2].z.TheCell is orig_obj_z.TheCell
    assert opsys[2].z.value == orig_obj_z.value


def test_remove_object_check_references(default_nsc_sys):
    opsys = default_nsc_sys
    z_v = 1

    orig_obj = opsys[1]
    orig_obj.z = z_v

    new_obj = opsys.append()
    new_z = new_obj.z
    assert len(opsys) == opsys.NCE.NumberOfObjects

    data = opsys.remove(orig_obj)
    assert len(opsys) == opsys.NCE.NumberOfObjects

    assert data.z.m == z_v

    assert opsys[1] is new_obj
    assert opsys[1].TheRow is new_obj.TheRow
    assert opsys[1].z is new_z
    assert opsys[1].z.TheCell is new_z.TheCell


@pytest.mark.parametrize(
    "new_type",
    [
        (zmx.NscObjectType.Annulus, zmx.typing.AnnulusObject),
        (zmx.NscObjectType.DetectorRectangle, zmx.typing.DetectorRectangleObject),
        (zmx.NscObjectType.DetectorColor, zmx.typing.DetectorColorObject),
        (zmx.NscObjectType.DetectorPolar, zmx.typing.DetectorPolarObject),
        (zmx.NscObjectType.Ellipse, zmx.typing.EllipseObject),
        (zmx.NscObjectType.StandardLens, zmx.typing.StandardLensObject),
        (zmx.NscObjectType.StandardSurface, zmx.typing.StandardSurfaceObject),
        (zmx.NscObjectType.SourcePoint, zmx.typing.SourcePointObject),
        (zmx.NscObjectType.SourceEllipse, zmx.typing.SourceEllipseObject),
        (zmx.NscObjectType.SourceRay, zmx.typing.SourceRayObject),
        (zmx.NscObjectType.SourceVolumeElliptical, zmx.typing.SourceVolumeEllipseObject),
        (zmx.NscObjectType.StopElliptical, zmx.typing.StopEllipticalObject),
        (zmx.NscObjectType.StopRectangular, zmx.typing.StopRectangularObject),
        (zmx.NscObjectType.Triangle, zmx.typing.TriangleObject),
    ],
)
def test_change_object_type_check_references(default_nsc_sys, new_type):
    opsys = default_nsc_sys

    obj = opsys[1]
    orig_params = obj.get_params()

    typ, expect_cls = new_type
    obj = obj.change_type(typ)
    assert isinstance(obj, expect_cls)
    assert obj.data_type == typ
    assert obj.data_class_type == expect_cls.data_class_type
    assert opsys[1] is obj

    for field in fields(obj.data_class_type):
        assert hasattr(obj, field.name)

    for op, cp in zip(orig_params, obj.get_params()):
        if type(op) == type(cp):
            assert cp is not op
