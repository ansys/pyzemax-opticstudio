"""Test basic properties and functionality of different surface types."""

from dataclasses import fields
import math
import warnings

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.parameter.base import NumericParameter, Parameter

from ..utils import assert_entries_in_data_str


@pytest.fixture(scope="module")
def default_seq_sys(zos_conn):
    zos_conn.reset_system(mode="seq")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def reset_to_default(zos_conn, default_seq_sys):
    yield default_seq_sys
    zos_conn.reset_system(default_seq_sys, mode="seq")


@pytest.mark.parametrize(
    "type_info",
    (
        (zmx.SurfaceType.Standard, zmx.typing.Standard),
        (zmx.surfaces.StandardData, zmx.typing.Standard),
        (zmx.SurfaceType.BlackBoxLens, zmx.typing.BlackBoxSurface),
        (zmx.surfaces.BlackBoxSurfaceData, zmx.typing.BlackBoxSurface),
        (zmx.SurfaceType.EvenAspheric, zmx.typing.EvenAsphere),
        (zmx.surfaces.EvenAsphereData, zmx.typing.EvenAsphere),
        (zmx.SurfaceType.ExtendedAsphere, zmx.typing.ExtendedEvenAsphere),
        (zmx.surfaces.ExtendedEvenAsphereData, zmx.typing.ExtendedEvenAsphere),
        (zmx.SurfaceType.OddAsphere, zmx.typing.OddAsphere),
        (zmx.surfaces.OddAsphereData, zmx.typing.OddAsphere),
        (zmx.SurfaceType.ExtendedOddAsphere, zmx.typing.ExtendedOddAsphere),
        (zmx.surfaces.ExtendedOddAsphereData, zmx.typing.ExtendedOddAsphere),
        (zmx.SurfaceType.QTypeAsphere, zmx.typing.QTypeAsphere),
        (zmx.surfaces.QTypeAsphereData, zmx.typing.QTypeAsphere),
        (zmx.SurfaceType.DiffractionGrating, zmx.typing.DiffractionGratingSurface),
        (zmx.surfaces.DiffractionGratingData, zmx.typing.DiffractionGratingSurface),
        (zmx.SurfaceType.Paraxial, zmx.typing.ParaxialSurface),
        (zmx.surfaces.ParaxialData, zmx.typing.ParaxialSurface),
        (zmx.SurfaceType.ParaxialXY, zmx.typing.ParaxialXYSurface),
        (zmx.surfaces.ParaxialXYData, zmx.typing.ParaxialXYSurface),
        (zmx.SurfaceType.CoordinateBreak, zmx.typing.CoordinateBreak),
        (zmx.surfaces.CoordinateBreakData, zmx.typing.CoordinateBreak),
    ),
)
def test_surface_type_objects(default_seq_sys, type_info):
    opsys = default_seq_sys

    surf_type_or_data, expect_cls = type_info

    if isinstance(surf_type_or_data, zmx.SurfaceType):
        surf_type = surf_type_or_data
        surf = opsys.insert(1, surf_type=surf_type)
    else:
        assert issubclass(surf_type_or_data, zmx.surfaces.SurfaceData)
        surf_type = surf_type_or_data.surf_type
        surf = opsys.insert(1, data=surf_type_or_data())

    assert isinstance(surf, expect_cls)
    assert surf.data_type == surf_type
    assert surf.surf_type == surf_type
    assert surf.data_class_type == expect_cls.data_class_type

    default_data = expect_cls.data_class_type()
    for field in fields(expect_cls.data_class_type):
        assert hasattr(surf, field.name)
        p = getattr(surf, field.name)
        expect = getattr(default_data, field.name)
        if isinstance(p, Parameter):
            if not p.is_enabled:
                if isinstance(expect, zmx.Quantity):
                    assert isinstance(p.value, zmx.Quantity)
                    assert math.isnan(p.value.m)
                else:
                    assert isinstance(p.value, str)
                    assert not p.value

                assert "DISABLED" in str(p)

                continue

            assert "DISABLED" not in str(p)

            p = p.value
        if isinstance(p, str) and p.casefold() == "none":
            p = ""

        if zmx.utilities.misc.is_iterable(expect):
            assert zmx.utilities.misc.is_iterable(p)
            if len(p) > 0 and all(isinstance(x, NumericParameter) for x in p):
                p = zmx.Quantity(np.array([x.value.m for x in p]), p[0]._get_units())
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                assert zmx.utilities.arrays.check_arrays_match(p, expect)
        else:
            assert p == expect

    assert surf.is_flat
    if thick := getattr(default_data, "thickness", None):
        if isinstance(thick, zmx.Quantity):
            thick = thick.m
        if math.isinf(thick):
            assert surf.is_inf_thick
    else:
        assert not surf.is_inf_thick
    assert not surf.has_coating
    assert not surf.has_material

    assert_entries_in_data_str(str(surf), expect_cls.data_class_type)
