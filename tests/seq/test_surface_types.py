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
        (zmx.SurfaceType.ABCD, zmx.typing.ABCDSurface),
        (zmx.surfaces.ABCDData, zmx.typing.ABCDSurface),
        (zmx.SurfaceType.Atmospheric, zmx.typing.AtmosphericSurface),
        (zmx.surfaces.AtmosphericData, zmx.typing.AtmosphericSurface),
        (zmx.SurfaceType.Standard, zmx.typing.Standard),
        (zmx.surfaces.StandardData, zmx.typing.Standard),
        (zmx.SurfaceType.Biconic, zmx.typing.BiconicSurface),
        (zmx.surfaces.BiconicData, zmx.typing.BiconicSurface),
        (zmx.SurfaceType.BlackBoxLens, zmx.typing.BlackBoxSurface),
        (zmx.surfaces.BlackBoxSurfaceData, zmx.typing.BlackBoxSurface),
        (zmx.SurfaceType.EvenAspheric, zmx.typing.EvenAsphere),
        (zmx.surfaces.EvenAsphereData, zmx.typing.EvenAsphere),
        (zmx.SurfaceType.AlternateEven, zmx.typing.AlternateEvenAsphere),
        (zmx.surfaces.AlternateEvenAsphereData, zmx.typing.AlternateEvenAsphere),
        (zmx.SurfaceType.ExtendedAsphere, zmx.typing.ExtendedEvenAsphere),
        (zmx.surfaces.ExtendedEvenAsphereData, zmx.typing.ExtendedEvenAsphere),
        (zmx.SurfaceType.OddAsphere, zmx.typing.OddAsphere),
        (zmx.surfaces.OddAsphereData, zmx.typing.OddAsphere),
        (zmx.SurfaceType.AlternateOdd, zmx.typing.AlternateOddAsphere),
        (zmx.surfaces.AlternateOddAsphereData, zmx.typing.AlternateOddAsphere),
        (zmx.SurfaceType.ExtendedOddAsphere, zmx.typing.ExtendedOddAsphere),
        (zmx.surfaces.ExtendedOddAsphereData, zmx.typing.ExtendedOddAsphere),
        (zmx.SurfaceType.Fresnel, zmx.typing.FresnelSurface),
        (zmx.surfaces.FresnelSurfaceData, zmx.typing.FresnelSurface),
        (zmx.SurfaceType.ExtendedFresnel, zmx.typing.ExtendedFresnelSurface),
        (zmx.surfaces.ExtendedFresnelSurfaceData, zmx.typing.ExtendedFresnelSurface),
        (zmx.SurfaceType.CylinderFresnel, zmx.typing.CylinderFresnelSurface),
        (zmx.surfaces.CylinderFresnelSurfaceData, zmx.typing.CylinderFresnelSurface),
        (zmx.SurfaceType.GeneralizedFresnel, zmx.typing.GeneralizedFresnelSurface),
        (zmx.surfaces.GeneralizedFresnelSurfaceData, zmx.typing.GeneralizedFresnelSurface),
        (zmx.SurfaceType.QTypeAsphere, zmx.typing.QTypeAsphere),
        (zmx.surfaces.QTypeAsphereData, zmx.typing.QTypeAsphere),
        (zmx.SurfaceType.ZernikeStandardSag, zmx.typing.ZernikeStandardSag),
        (zmx.surfaces.ZernikeStandardSagData, zmx.typing.ZernikeStandardSag),
        (zmx.SurfaceType.GridSag, zmx.typing.GridSagSurface),
        (zmx.surfaces.GridSagData, zmx.typing.GridSagSurface),
        (zmx.SurfaceType.DiffractionGrating, zmx.typing.DiffractionGratingSurface),
        (zmx.surfaces.DiffractionGratingData, zmx.typing.DiffractionGratingSurface),
        (zmx.SurfaceType.JonesMatrix, zmx.typing.JonesMatrixSurface),
        (zmx.surfaces.JonesMatrixSurfaceData, zmx.typing.JonesMatrixSurface),
        (zmx.SurfaceType.MuellerMatrix, zmx.typing.MuellerMatrixSurface),
        (zmx.surfaces.MuellerMatrixSurfaceData, zmx.typing.MuellerMatrixSurface),
        (zmx.SurfaceType.Irregular, zmx.typing.IrregularSurface),
        (zmx.surfaces.IrregularData, zmx.typing.IrregularSurface),
        (zmx.SurfaceType.CubicSpline, zmx.typing.CubicSpline),
        (zmx.surfaces.CubicSplineData, zmx.typing.CubicSpline),
        (zmx.SurfaceType.ExtendedCubicSpline, zmx.typing.ExtendedCubicSpline),
        (zmx.surfaces.ExtendedCubicSplineData, zmx.typing.ExtendedCubicSpline),
        (zmx.SurfaceType.Paraxial, zmx.typing.ParaxialSurface),
        (zmx.surfaces.ParaxialData, zmx.typing.ParaxialSurface),
        (zmx.SurfaceType.ParaxialXY, zmx.typing.ParaxialXYSurface),
        (zmx.surfaces.ParaxialXYData, zmx.typing.ParaxialXYSurface),
        (zmx.SurfaceType.Polynomial, zmx.typing.PolynomialSurface),
        (zmx.surfaces.PolynomialSurfaceData, zmx.typing.PolynomialSurface),
        (zmx.SurfaceType.ExtendedPolynomial, zmx.typing.ExtendedPolynomialSurface),
        (zmx.surfaces.ExtendedPolynomialSurfaceData, zmx.typing.ExtendedPolynomialSurface),
        (zmx.SurfaceType.Tilted, zmx.typing.TiltedSurface),
        (zmx.surfaces.TiltedSurfaceData, zmx.typing.TiltedSurface),
        (zmx.SurfaceType.CoordinateBreak, zmx.typing.CoordinateBreak),
        (zmx.surfaces.CoordinateBreakData, zmx.typing.CoordinateBreak),
    ),
)
def test_surface_type_objects(default_seq_sys, type_info, tmp_path):
    opsys = default_seq_sys

    surf_type_or_data, expect_cls = type_info

    if isinstance(surf_type_or_data, zmx.SurfaceType):
        surf_type = surf_type_or_data
        surf = opsys.insert(1, surf_type=surf_type)
    else:
        assert issubclass(surf_type_or_data, zmx.surfaces.SurfaceData)
        data = surf_type_or_data()
        surf_type = data.surf_type
        surf = opsys.insert(1, data=data)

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
            if surf_type == zmx.SurfaceType.Biconic:
                # Biconic X radius interprets zero as infinite, so default of 0 should be inf
                if field.name == "radius_x":
                    assert p.m == 0
                    assert math.isinf(expect.m)
                elif field.name == "curv_x":
                    assert math.isinf(p.m)
                    assert expect.m == 0
                else:
                    assert p == expect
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
    assert not surf.is_composite

    assert_entries_in_data_str(str(surf), expect_cls.data_class_type)

    # For surface types that have a clear extent, test that plotting the sag profile
    # via PyVista works. We only do this for the SurfaceType cases since the data class
    # cases are just testing the same underlying data but with a different wrapper.
    if isinstance(surf_type_or_data, zmx.SurfaceType):
        extra_exclude = (zmx.SurfaceType.BlackBoxLens, zmx.SurfaceType.DiffractionGrating)
        if surf.clear_sdia.is_enabled and surf_type not in extra_exclude:
            surf.clear_sdia = 10.0  # Set some non-default SDIA to verify it is used for plotting

            # If possible, give the surface some curvature to ensure sag is not flat
            if surf.radius.is_enabled:
                if math.isinf(surf.radius.value.m):
                    surf.radius = 100
            else:
                if surf_type == zmx.SurfaceType.Biconic:
                    surf.radius_x = 99
                    surf.radius_y = 101

            pl = surf.plot_sag(nx=17, ny=17, show=False, off_screen=True)
            assert pl is not None
            expected_path = tmp_path / f"{surf_type.name}_sag.png"
            pl.show(screenshot=expected_path)
            assert expected_path.is_file()


def test_extended_fresnel_facet_data_roundtrip(default_seq_sys):
    facet_coeffs = np.array([1e-3, 0.0, 2e-9])
    data = zmx.surfaces.ExtendedFresnelSurfaceData(
        a1=1e-4,
        num_facet_terms=3,
        facet_curv=0.02,
        facet_conic=-0.25,
        facet_coeffs=facet_coeffs,
    )

    surf = default_seq_sys.insert(1, data=data)

    assert isinstance(surf, zmx.typing.ExtendedFresnelSurface)
    assert len(surf.coeffs) == 8
    assert len(surf.facet_coeffs) == 3
    assert surf.a1.value.m == pytest.approx(1e-4)
    assert surf.facet_curv.value.m == pytest.approx(0.02)
    assert surf.facet_conic.value.m == pytest.approx(-0.25)
    np.testing.assert_allclose(surf.get_facet_coeff_values(), facet_coeffs)

    roundtrip = surf.getdata()

    assert roundtrip.num_facet_terms == 3
    assert roundtrip.facet_curv.m == pytest.approx(0.02)
    assert roundtrip.facet_conic.m == pytest.approx(-0.25)
    np.testing.assert_allclose(roundtrip.facet_coeffs.m, facet_coeffs)


def test_fresnel_surface_data_classes_inherit_surface_data_directly():
    assert zmx.surfaces.ExtendedFresnelSurfaceData.__bases__ == (zmx.surfaces.SurfaceData,)
    assert zmx.surfaces.CylinderFresnelSurfaceData.__bases__ == (zmx.surfaces.SurfaceData,)


def test_cylinder_fresnel_facet_data_roundtrip_and_sag(default_seq_sys):
    facet_coeffs = np.array([1e-3, 0.0, 2e-9])
    data = zmx.surfaces.CylinderFresnelSurfaceData(
        a1=1e-4,
        num_facet_terms=3,
        facet_curv=0.02,
        facet_conic=-0.25,
        facet_coeffs=facet_coeffs,
    )

    surf = default_seq_sys.insert(1, data=data)

    assert isinstance(surf, zmx.typing.CylinderFresnelSurface)
    assert len(surf.coeffs) == 8
    assert len(surf.facet_coeffs) == 3
    assert surf.a1.value.m == pytest.approx(1e-4)
    assert surf.facet_curv.value.m == pytest.approx(0.02)
    assert surf.facet_conic.value.m == pytest.approx(-0.25)
    np.testing.assert_allclose(surf.get_facet_coeff_values(), facet_coeffs)

    y = 2.0
    assert surf.sag(0.0, y).m == pytest.approx(1e-4 * y**2)
    assert surf.sag(0.0, y).m == pytest.approx(surf.sag(5.0, y).m)

    roundtrip = surf.getdata()

    assert roundtrip.num_facet_terms == 3
    assert roundtrip.facet_curv.m == pytest.approx(0.02)
    assert roundtrip.facet_conic.m == pytest.approx(-0.25)
    np.testing.assert_allclose(roundtrip.facet_coeffs.m, facet_coeffs)


def test_abcd_surface_matrix_helpers(default_seq_sys):
    surf = default_seq_sys.insert(1, surf_type=zmx.SurfaceType.ABCD)

    xmatrix = np.array([[1.0, 2.0], [3.0, 4.0]])
    ymatrix = np.array([[5.0, 6.0], [7.0, 8.0]])

    surf.xmatrix = xmatrix
    surf.ymatrix = ymatrix

    assert np.array_equal(surf.xmatrix, xmatrix)
    assert np.array_equal(surf.ymatrix, ymatrix)


def test_irregular_sag_uses_decenter_and_tilts(default_seq_sys):
    surf = default_seq_sys.insert(1, surf_type=zmx.SurfaceType.Irregular)
    surf.clear_sdia = 10.0
    surf.xdec = 1.0
    surf.ydec = -1.0
    surf.xtilt = 30.0
    surf.ytilt = 20.0
    surf.spherical = 0.0
    surf.astigmatism = 2.0
    surf.coma = 0.0
    surf.angle = 0.0

    x = 2.5
    y = 3.0

    x0 = x - surf.xdec.value.m
    y0 = y - surf.ydec.value.m

    ytilt = np.radians(surf.ytilt.value.m)
    x1 = np.cos(ytilt) * x0
    z1 = np.sin(ytilt) * x0

    xtilt = np.radians(surf.xtilt.value.m)
    y1 = np.cos(xtilt) * y0 + np.sin(xtilt) * z1

    expected = surf.astigmatism.value.m * (y1 / surf.clear_sdia.value.m) ** 2

    assert np.isclose(surf.sag(x, y).to("mm").m, expected)


def test_atmospheric_surface_absolute_flag(default_seq_sys):
    surf = default_seq_sys.insert(1, surf_type=zmx.SurfaceType.Atmospheric)

    surf.is_absolute = True
    assert surf.is_absolute

    surf.is_absolute = False
    assert not surf.is_absolute


def test_gridsag_surface_interpolate_and_import_helpers(default_seq_sys, tmp_path):
    surf = default_seq_sys.insert(1, surf_type=zmx.SurfaceType.GridSag)

    assert surf.interpolate_method == "bicubic"

    surf.interpolate_method = "linear"
    assert surf.interpolate_method == "linear"

    surf.interpolate_method = 0
    assert surf.interpolate_method == "bicubic"

    with pytest.raises(ValueError, match="Interpolation method"):
        surf.interpolate_method = "cubic"

    grid = np.zeros(
        (5, 5),
        dtype=[
            ("z", np.float64),
            ("dzdx", np.float64),
            ("dzdy", np.float64),
            ("d2zdxdy", np.float64),
            ("nodata", np.int64),
        ],
    )
    grid["z"] = np.arange(25, dtype=np.float64).reshape(5, 5)
    grid["dzdx"] = 1.5
    grid["nodata"][0, 0] = 1

    out_path = surf.write_grid_data_file(grid, filename=tmp_path / "grid_sag_test.DAT", delta_x=0.5, delta_y=0.25)

    assert out_path.is_file()
    lines = out_path.read_text(encoding="ascii").splitlines()
    assert lines[0].split()[:5] == ["5", "5", "0.5", "0.25", "0"]
    assert lines[1].split() == ["0", "1.5", "0", "0", "1"]
    assert lines[5].split() == ["4", "1.5", "0", "0", "0"]
    assert lines[6].split() == ["5", "1.5", "0", "0", "0"]

    parsed = zmx.utilities.gridsag.parse_grid_data_file(out_path)
    assert isinstance(parsed, zmx.utilities.gridsag.StructuredGridSagData)
    assert parsed.unitflag == 0
    assert parsed.delta_x.m == pytest.approx(0.5)
    assert parsed.delta_y.m == pytest.approx(0.25)
    assert isinstance(parsed.z, zmx.Quantity)
    assert parsed.z.units == zmx.Unit("mm")
    assert parsed.d2zdxdy.units == zmx.Unit("1/mm")
    assert parsed[0, 0]["nodata"] == 1

    roundtrip_path = surf.write_grid_data_file(parsed, filename=tmp_path / "grid_sag_roundtrip.DAT")
    assert roundtrip_path.read_text(encoding="ascii") == out_path.read_text(encoding="ascii")

    imported_path = surf.import_grid_data(grid, filename=tmp_path / "grid_sag_import.DAT", delta_x=0.5, delta_y=0.25)
    assert imported_path.is_file()


def test_gridsag_surface_parse_grid_data_file(tmp_path):
    grid_file = tmp_path / "parsed_grid_sag.DAT"
    grid_file.write_text(
        "\n".join(
            (
                "! Example Grid Sag data",
                "5 5 0.5 0.25 0 0.0 0.0",
                "! First row",
                "0 1 2 3 1",
                "4 5 6 7",
                "8 9 10 11 0",
                "12 13 14 15 0",
                "16 17 18 19 0",
                "20 21 22 23 0",
                "24 25 26 27 0",
                "28 29 30 31 0",
                "32 33 34 35 0",
                "36 37 38 39 0",
                "40 41 42 43 0",
                "44 45 46 47 0",
                "48 49 50 51 0",
                "52 53 54 55 0",
                "56 57 58 59 0",
                "60 61 62 63 0",
                "64 65 66 67 0",
                "68 69 70 71 0",
                "72 73 74 75 0",
                "76 77 78 79 0",
                "80 81 82 83 0",
                "84 85 86 87 0",
                "88 89 90 91 0",
                "92 93 94 95 0",
                "96 97 98 99 0",
            )
        )
        + "\n",
        encoding="ascii",
    )

    grid = zmx.utilities.gridsag.parse_grid_data_file(grid_file)

    assert grid.shape == (5, 5)
    assert grid.dtype.names == ("z", "dzdx", "dzdy", "d2zdxdy", "nodata")
    assert grid.unitflag == 0
    assert grid.delta_x.m == pytest.approx(0.5)
    assert grid.delta_y.m == pytest.approx(0.25)
    assert grid.xdec.m == pytest.approx(0.0)
    assert grid.ydec.m == pytest.approx(0.0)
    assert grid.get_units("z") == zmx.Unit("mm")
    assert grid[0, 0].tolist() == (0.0, 1.0, 2.0, 3.0, 1)
    assert grid[0, 1].tolist() == (4.0, 5.0, 6.0, 7.0, 0)
    assert grid[4, 4].tolist() == (96.0, 97.0, 98.0, 99.0, 0)


def test_jones_matrix_surface_matrix_properties(default_seq_sys):
    surf = default_seq_sys.insert(1, surf_type=zmx.SurfaceType.JonesMatrix)

    expected = np.array(
        [
            [1.0 + 2.0j, 3.5 - 4.5j],
            [-5.25 + 6.25j, 7.75 + 8.75j],
        ],
        dtype=np.complex128,
    )

    surf.jones_matrix = expected

    np.testing.assert_allclose(surf.jones_matrix, expected)
    np.testing.assert_allclose(surf.matrix, expected)
    assert surf.a == expected[0, 0]
    assert surf.b == expected[0, 1]
    assert surf.c == expected[1, 0]
    assert surf.d == expected[1, 1]
    assert surf.a_real.value.m == pytest.approx(expected[0, 0].real)
    assert surf.a_imag.value.m == pytest.approx(expected[0, 0].imag)

    surf.matrix = [[0.0 + 1.0j, 2.0 + 0.0j], [3.0 - 1.0j, 4.0 + 2.0j]]
    np.testing.assert_allclose(
        surf.jones_matrix,
        np.array([[1j, 2.0 + 0.0j], [3.0 - 1.0j, 4.0 + 2.0j]], dtype=np.complex128),
    )

    with pytest.raises(ValueError, match="2x2"):
        surf.jones_matrix = np.array([1.0 + 0.0j, 2.0 + 0.0j], dtype=np.complex128)


def test_mueller_matrix_surface_matrix_properties(default_seq_sys):
    surf = default_seq_sys.insert(1, surf_type=zmx.SurfaceType.MuellerMatrix)

    expected = np.array(
        [
            [1.0, 0.5, -0.5, 0.25],
            [0.1, 0.9, 0.2, -0.2],
            [0.0, 0.3, 0.8, 0.4],
            [-0.1, 0.0, 0.6, 1.1],
        ],
        dtype=np.float64,
    )

    surf.mueller_matrix = expected
    surf.depolarize = True

    np.testing.assert_allclose(surf.mueller_matrix, expected)
    np.testing.assert_allclose(surf.matrix, expected)
    assert surf.depolarize is True
    assert surf.m00.value.m == pytest.approx(expected[0, 0])
    assert surf.m13.value.m == pytest.approx(expected[1, 3])
    assert surf.m32.value.m == pytest.approx(expected[3, 2])

    surf.matrix = np.eye(4, dtype=np.float64)
    np.testing.assert_allclose(surf.mueller_matrix, np.eye(4, dtype=np.float64))

    with pytest.raises(ValueError, match="4x4"):
        surf.mueller_matrix = np.array([1.0, 2.0, 3.0], dtype=np.float64)


def test_zernike_standard_sag_infers_num_terms_from_zcoeffs(default_seq_sys):
    surf = default_seq_sys.insert(1, surf_type=zmx.SurfaceType.ZernikeStandardSag)

    assert isinstance(surf.extrapolate, bool)
    assert surf.extrapolate

    surf.extrapolate = False
    assert not surf.extrapolate

    surf.zcoeffs = [0.1, 0.2, 0.3]
    assert int(surf.num_zernike_terms) == 3
    np.testing.assert_allclose(surf.get_zernike_coeff_values(), [0.1, 0.2, 0.3])

    surf.zcoeffs = [0.4, 0.5]
    assert int(surf.num_zernike_terms) == 2
    np.testing.assert_allclose(surf.get_zernike_coeff_values(), [0.4, 0.5])

    surf.zcoeffs = []
    assert int(surf.num_zernike_terms) == 0
    assert surf.get_zernike_coeff_values().size == 0


@pytest.mark.parametrize(
    "type_info",
    (
        (
            zmx.enums.apertures.SurfaceApertureType.CircularAperture,
            zmx.typing.CircularApertureSettings,
            {"min_radius": 1.2, "max_radius": 5.6, "decenter_x": 0.1, "decenter_y": -0.2},
        ),
        (
            zmx.enums.apertures.SurfaceApertureType.CircularObscuration,
            zmx.typing.CircularObscurationSettings,
            {"min_radius": 0.5, "max_radius": 2.5, "decenter_x": -0.05, "decenter_y": 0.05},
        ),
        (
            zmx.enums.apertures.SurfaceApertureType.EllipticalAperture,
            zmx.typing.EllipticalApertureSettings,
            {"half_width_x": 2.5, "half_width_y": 1.5, "decenter_x": -0.1, "decenter_y": 0.2},
        ),
        (
            zmx.enums.apertures.SurfaceApertureType.EllipticalObscuration,
            zmx.typing.EllipticalObscurationSettings,
            {"half_width_x": 1.0, "half_width_y": 0.5, "decenter_x": 0.05, "decenter_y": -0.05},
        ),
        (
            zmx.enums.apertures.SurfaceApertureType.RectangularAperture,
            zmx.typing.RectangularApertureSettings,
            {"half_width_x": 3.0, "half_width_y": 2.0, "decenter_x": -0.09, "decenter_y": -0.03},
        ),
        (
            zmx.enums.apertures.SurfaceApertureType.RectangularObscuration,
            zmx.typing.RectangularObscurationSettings,
            {"half_width_x": 1.5, "half_width_y": 1.0, "decenter_x": -0.02, "decenter_y": 0.07},
        ),
        (
            zmx.enums.apertures.SurfaceApertureType.Spider,
            zmx.typing.SpiderApertureSettings,
            {"num_arms": 8, "arm_width": 0.1},
        ),
        (
            zmx.enums.apertures.SurfaceApertureType.UserAperture,
            zmx.typing.UserDefinedApertureSettings,
            {"filename": "hexagon.uda"},
        ),
        (
            zmx.enums.apertures.SurfaceApertureType.UserObscuration,
            zmx.typing.UserDefinedObscurationSettings,
            {"filename": "letterC.uda", "scale_factor": 1.5},
        ),
    ),
)
def test_surface_aperture_settings(default_seq_sys, type_info):
    opsys = default_seq_sys
    aperture_type, expect_cls, init_kwargs = type_info

    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Standard)
    surf.clear_sdia = 10.0  # Set some non-default SDIA to verify aperture settings applied correctly
    assert not surf.has_aperture

    aper = surf.change_aperture_type(aperture_type, **init_kwargs)
    assert isinstance(aper, expect_cls)
    assert surf.has_aperture
    assert surf.aperture is aper

    for k, v in init_kwargs.items():
        val = getattr(aper, k)
        if isinstance(val, Parameter):
            assert np.isclose(zmx.value_magnitude(val.value), v)
        else:
            assert val == v

    assert_entries_in_data_str(str(aper), expect_cls.data_class_type)

    if isinstance(aper, (zmx.typing.UserDefinedApertureSettings, zmx.typing.UserDefinedObscurationSettings)):
        assert aper.filename == init_kwargs["filename"]
        expect_path = zmx.get_zos().metadata.data_dir / "Objects" / "Apertures" / init_kwargs["filename"]
        assert aper.filepath == expect_path

        # Read the file content from both methods and compare
        # Try UTF-16-LE first, then fall back to UTF-8/ASCII
        aper_content = aper.read_file().strip()

        try:
            expected_content = expect_path.read_text(encoding="utf-16-le").strip()
        except UnicodeDecodeError:
            try:
                expected_content = expect_path.read_text(encoding="utf-8").strip()
            except UnicodeDecodeError:
                expected_content = expect_path.read_text(encoding="ascii").strip()

        assert aper_content == expected_content


def test_invalid_aperture_uda_filename(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Standard)

    with pytest.raises(ValueError, match="UDA filename.*is invalid"):
        surf.change_aperture_type(
            zmx.enums.apertures.SurfaceApertureType.UserAperture,
            filename="non_existent_file.uda",
        )


def test_invalid_black_box_lens_filename(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Standard)

    bbl = surf.change_type("BlackBoxLens")
    with pytest.raises(ValueError, match="Black box lens filename.*is invalid"):
        bbl.filename = "non_existent_file.zbb"


def test_invalid_coating(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Standard)

    with pytest.raises(ValueError, match="invalid for parameter.*Coating"):
        surf.coating = "NonExistentCoating"


def test_invalid_material(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Standard)

    with pytest.raises(ValueError, match="invalid for parameter.*Material"):
        surf.material = "NonExistentMaterial"


def test_inactive_material(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Standard)

    assert "HIKARI" not in opsys.system_data.material_catalogs.active
    with pytest.raises(ValueError, match="invalid for parameter.*Material.*exists in the inactive catalog 'HIKARI'"):
        surf.material = "NIFS-V"

    opsys.system_data.material_catalogs.activate("HIKARI")
    surf.material = "NIFS-V"
    assert surf.material.value == "NIFS-V"
    opsys.system_data.material_catalogs.deactivate("HIKARI")


@pytest.mark.parametrize(
    "surf_type",
    (
        zmx.SurfaceType.EvenAspheric,
        zmx.SurfaceType.AlternateEven,
        zmx.SurfaceType.ExtendedAsphere,
        zmx.SurfaceType.OddAsphere,
        zmx.SurfaceType.AlternateOdd,
        zmx.SurfaceType.ExtendedOddAsphere,
        zmx.SurfaceType.Fresnel,
        zmx.SurfaceType.QTypeAsphere,
    ),
)
def test_asphere_coeffs_setter_array(default_seq_sys, surf_type):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=surf_type)
    # Set via array; choose 4 terms for simplicity
    arr = np.array([1.0, 2.0, 0.0, 4.0], dtype=np.float64)
    surf.coeffs = arr

    vals = surf.get_coeff_values()
    assert vals.shape[0] >= arr.size
    assert np.isclose(vals[: arr.size], arr).all()
    assert surf.has_nonzero_terms

    # zero and verify
    surf.zero_coeffs()
    vals2 = surf.get_coeff_values()
    assert np.all(vals2 == 0.0)
    assert not surf.has_nonzero_terms


@pytest.mark.parametrize(
    "surf_type, dict_vals",
    (
        # Even-asphere dict uses even radial powers
        (zmx.SurfaceType.EvenAspheric, {2: 1.5, 6: 3.0}),
        (zmx.SurfaceType.ExtendedAsphere, {2: 1.5, 8: 2.5}),
        (zmx.SurfaceType.Fresnel, {2: 1e-3, 6: 1e-4, 10: 1e-5}),
        # Odd-asphere dict uses odd powers starting at 1
        (zmx.SurfaceType.OddAsphere, {1: 0.25, 4: 0.75}),
        (zmx.SurfaceType.ExtendedOddAsphere, {3: 0.5, 5: 1.25}),
        # Q-type allows even powers starting at 0 (a0, a1, ...)
        (zmx.SurfaceType.QTypeAsphere, {0: 0.1, 4: 0.3}),
    ),
)
def test_asphere_coeffs_setter_dict(default_seq_sys, surf_type, dict_vals):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=surf_type)

    # Setting via dict should map powers to correct a_n terms
    surf.coeffs = dict_vals
    vals = surf.get_coeff_values()
    assert surf.has_nonzero_terms

    # Validate expected mapping by checking non-zero locations
    nonzero_ix = np.where(vals != 0.0)[0]
    assert nonzero_ix.size > 0

    # Validate specific expected indices according to type/power mapping rules
    if surf_type in (zmx.SurfaceType.EvenAspheric, zmx.SurfaceType.ExtendedAsphere, zmx.SurfaceType.Fresnel):
        # alpha(n) corresponds to r^(2n); index n-1
        for power, v in dict_vals.items():
            n = power // 2
            assert np.isclose(vals[n - 1], v)
    elif surf_type in (zmx.SurfaceType.OddAsphere, zmx.SurfaceType.ExtendedOddAsphere):
        # alpha(n) corresponds to r^n; index n-1
        for power, v in dict_vals.items():
            assert np.isclose(vals[power - 1], v)
    else:
        # Q-type: start_index=0, min_terms=2. index = (power + 2)//2 - 1
        # powers 0,2,4 map to a0,a1,a2 => indices 0,1,2
        for power, v in dict_vals.items():
            idx = (power + 2) // 2 - 1
            assert np.isclose(vals[idx], v)

    # Ensure coeffs dict does not clear unspecified terms (NaN fill preserves)
    # Any index not set should remain zero
    for i, val in enumerate(vals):
        if surf_type in (zmx.SurfaceType.EvenAspheric, zmx.SurfaceType.ExtendedAsphere, zmx.SurfaceType.Fresnel):
            power = 2 * (i + 1)
            if power not in dict_vals:
                assert val == 0.0
        elif surf_type in (zmx.SurfaceType.OddAsphere, zmx.SurfaceType.ExtendedOddAsphere):
            power = i + 1
            if power not in dict_vals:
                assert val == 0.0
        else:
            # Q-type mapping: i -> power 2*i (except a0->power 0)
            power = 2 * (i + 1) - 2
            if power not in dict_vals:
                assert val == 0.0


@pytest.mark.parametrize(
    "surf_type, alpha_index, value",
    (
        (zmx.SurfaceType.EvenAspheric, 1, 1.1),  # r^2
        (zmx.SurfaceType.EvenAspheric, 3, 3.3),  # r^6
        (zmx.SurfaceType.AlternateEven, 4, 4.4),  # r^8
        (zmx.SurfaceType.OddAsphere, 1, 0.9),  # r^1
        (zmx.SurfaceType.OddAsphere, 4, 4.4),  # r^4
        (zmx.SurfaceType.AlternateOdd, 5, 5.5),  # r^5
    ),
)
def test_asphere_alpha_set_get(default_seq_sys, surf_type, alpha_index, value):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=surf_type)

    p = surf.alpha(alpha_index)

    surf.alpha(alpha_index, value=value)
    vals = surf.get_coeff_values()
    # Indexing into get_coeff_values uses start_index alignment
    idx = alpha_index - getattr(surf, "_start_index", 1)
    assert np.isclose(vals[idx], value)
    assert surf.has_nonzero_terms


@pytest.mark.parametrize(
    "surf_type, radial_power_value, set_value, expect_index",
    (
        # Even-asphere: radial_power(2) -> alpha(1), index 0
        (zmx.SurfaceType.EvenAspheric, 2, 1.23, 0),
        (zmx.SurfaceType.EvenAspheric, 8, 8.76, 3),
        # Odd-asphere: radial_power(n) -> alpha(n), index n-1
        (zmx.SurfaceType.OddAsphere, 1, 0.12, 0),
        (zmx.SurfaceType.OddAsphere, 5, 5.67, 4),
    ),
)
def test_asphere_radial_power_set_get(default_seq_sys, surf_type, radial_power_value, set_value, expect_index):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=surf_type)

    # Set via radial_power and verify mapping
    surf.radial_power(radial_power_value, value=set_value)
    vals = surf.get_coeff_values()
    assert np.isclose(vals[expect_index], set_value)
    assert surf.has_nonzero_terms


def test_asphere_invalid_inputs(default_seq_sys):
    opsys = default_seq_sys
    even = opsys.insert(1, surf_type=zmx.SurfaceType.EvenAspheric)
    odd = opsys.insert(2, surf_type=zmx.SurfaceType.OddAsphere)
    qtype = opsys.insert(3, surf_type=zmx.SurfaceType.QTypeAsphere)

    # Even-asphere rejects odd radial powers
    with pytest.raises(ValueError):
        even.radial_power(3, value=1.0)
    # Negative power rejected
    with pytest.raises(ValueError):
        even.radial_power(-2, value=1.0)
    # Alpha out-of-range
    with pytest.raises(ValueError):
        even.alpha(999, value=1.0)

    # Odd-asphere accepts odd/even non-negative
    odd.radial_power(3, value=0.3)
    odd.radial_power(4, value=0.4)
    vals_odd = odd.get_coeff_values()
    assert np.isclose(vals_odd[2], 0.3)
    assert np.isclose(vals_odd[3], 0.4)

    # Q-type coeffs setter should expand num_terms when array longer than current
    qtype.num_terms.value = 2
    qtype.coeffs = np.array([0.1, 0.2, 0.3])
    assert int(qtype.num_terms) >= 3
    vals_q = qtype.get_coeff_values()
    assert np.isclose(vals_q[:3], np.array([0.1, 0.2, 0.3])).all()


def test_polynomial_coeffs_setter_array(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Polynomial)

    arr = np.array(
        [
            [1.0, 2.0, 0.0, 4.0],
            [0.5, 0.0, 3.0, 0.0],
        ],
        dtype=np.float64,
    )
    surf.coeffs = arr

    vals = surf.get_coeff_values()
    assert vals.shape == (2, 4)
    assert np.isclose(vals, arr).all()
    assert surf.has_nonzero_terms

    surf.zero_coeffs()
    vals2 = surf.get_coeff_values()
    assert np.all(vals2 == 0.0)
    assert not surf.has_nonzero_terms


def test_polynomial_coeffs_x_y_setters(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Polynomial)

    xvals = np.array([1.1, 2.2, 3.3, 4.4], dtype=np.float64)
    yvals = np.array([5.5, 6.6, 7.7, 8.8], dtype=np.float64)
    surf.coeffs_x = xvals
    surf.coeffs_y = yvals

    vals = surf.get_coeff_values()
    assert np.isclose(vals[0], xvals).all()
    assert np.isclose(vals[1], yvals).all()
    assert surf.has_nonzero_terms


@pytest.mark.parametrize(
    "powers, value",
    (
        ((2, 0), 1.25),
        ((4, 0), 2.5),
        ((6, 0), 3.75),
        ((8, 0), 5.0),
        ((0, 2), 0.5),
        ((0, 4), 1.0),
        ((0, 6), 1.5),
        ((0, 8), 2.0),
    ),
)
def test_polynomial_power_set_get(default_seq_sys, powers, value):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Polynomial)

    nx, ny = powers
    p = surf.power(nx, ny)
    p.value = value

    vals = surf.get_coeff_values()
    if nx > 0:
        idx = nx // 2 - 1
        assert np.isclose(vals[0, idx], value)
    else:
        idx = ny // 2 - 1
        assert np.isclose(vals[1, idx], value)
    assert surf.has_nonzero_terms


def test_polynomial_invalid_inputs(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.Polynomial)

    with pytest.raises(ValueError, match=r"shape \(2, 4\)"):
        surf.coeffs = np.array([1.0, 2.0, 3.0, 4.0])

    with pytest.raises(ValueError, match=r"shape \(4,\)"):
        surf.coeffs_x = np.array([1.0, 2.0, 3.0])

    with pytest.raises(ValueError, match=r"shape \(4,\)"):
        surf.coeffs_y = np.array([1.0, 2.0, 3.0])

    with pytest.raises(ValueError, match="Invalid powers"):
        surf.power(2, 2)


def test_extended_polynomial_coeffs_setter_array(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.ExtendedPolynomial)

    surf.num_terms.value = 3
    arr = np.array([0.1, 0.2, 0.3, 0.4, 0.5], dtype=np.float64)
    surf.coeffs = arr

    assert int(surf.num_terms) >= arr.size
    vals = surf.get_coeff_values()
    assert vals.shape[0] >= arr.size
    assert np.isclose(vals[: arr.size], arr).all()
    assert surf.has_nonzero_terms


def test_extended_polynomial_coeffs_setter_dict(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.ExtendedPolynomial)

    dict_vals = {
        (1, 0): 1.1,
        (2, 0): 2.2,
        (3, 0): 3.3,
        (4, 0): 4.4,
    }
    surf.coeffs = dict_vals

    assert surf.has_nonzero_terms
    vals = surf.get_coeff_values()
    assert np.isclose(vals[0], 1.1)
    assert np.isclose(vals[1], 2.2)
    assert np.isclose(vals[2], 3.3)
    assert np.isclose(vals[3], 4.4)


def test_extended_polynomial_power_set_get(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.ExtendedPolynomial)

    surf.max_order = 3
    p = surf.power(1, 1)
    p.value = 0.75

    vals = surf.get_coeff_values()
    term_index = (1 + 1) * (1 + 1 + 1) // 2 + 1
    assert np.isclose(vals[term_index - 1], 0.75)
    assert surf.has_nonzero_terms


def test_extended_polynomial_invalid_inputs(default_seq_sys):
    opsys = default_seq_sys
    surf = opsys.insert(1, surf_type=zmx.SurfaceType.ExtendedPolynomial)

    with pytest.raises(ValueError, match="Maximum order must be at least 1"):
        surf.max_order = 0

    with pytest.raises(ValueError, match="Powers must be non-negative"):
        surf.power(-1, 0)

    with pytest.raises(ValueError, match="At least one of nx or ny must be greater than zero"):
        surf.power(0, 0)

    with pytest.raises(ValueError, match="Invalid term index"):
        surf.coeffs = {(0, 0): 1.0}
