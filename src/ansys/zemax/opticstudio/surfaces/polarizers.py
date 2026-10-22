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

"""Polarizer-like surface types and associated logic."""

from dataclasses import dataclass, field
import math

import numpy as np

from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.polarization import JonesMatrixCoefficientParameter, MuellerMatrixElementParameter
from ..utilities._type_aliases import (
    ComplexArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import lens_quantity
from .surface import BooleanArrayTy, Surface, SurfaceData


@dataclass(init=False, frozen=True)
class JonesMatrixSurfaceData(SurfaceData):
    """Data associated with a Jones matrix surface."""

    matrix: ComplexArrayTy = field(default_factory=lambda: np.eye(2, dtype=np.complex128))
    """Jones matrix of the surface."""

    _surf_type = SurfaceType.JonesMatrix

    _exclude_from_auto_str = ("chip_zone", "mech_sdia", "radius", "curv", "tce", "conic")

    def __init__(
        self,
        matrix: ComplexArrayTy = np.eye(2, dtype=np.complex128),
        *,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the Jones matrix surface data.

        Parameters
        ----------
        matrix : numpy.ndarray
            Jones matrix of the surface as a complex-valued 2x2 numpy array.

            Default: 2x2 identity matrix.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.
        """
        super().__init__(
            thickness=thickness,
            material=material,
            coating=coating,
            clear_sdia=clear_sdia,
        )
        object.__setattr__(self, "matrix", np.asarray(matrix, dtype=np.complex128).reshape((2, 2)))


class JonesMatrixSurface(Surface[JonesMatrixSurfaceData]):
    """A Jones matrix surface."""

    data_class_type = JonesMatrixSurfaceData

    _api_data_name = "ISurfaceJonesMatrix"

    _param_metadata = {
        **Surface._param_metadata,
        "a_real": _ParameterInfo(JonesMatrixCoefficientParameter, "TheData.Ar_Cell", element="A", part="Real"),
        "a_imag": _ParameterInfo(JonesMatrixCoefficientParameter, "TheData.Ai_Cell", element="A", part="Imag"),
        "b_real": _ParameterInfo(JonesMatrixCoefficientParameter, "TheData.Br_Cell", element="B", part="Real"),
        "b_imag": _ParameterInfo(JonesMatrixCoefficientParameter, "TheData.Bi_Cell", element="B", part="Imag"),
        "c_real": _ParameterInfo(JonesMatrixCoefficientParameter, "TheData.Cr_Cell", element="C", part="Real"),
        "c_imag": _ParameterInfo(JonesMatrixCoefficientParameter, "TheData.Ci_Cell", element="C", part="Imag"),
        "d_real": _ParameterInfo(JonesMatrixCoefficientParameter, "TheData.Dr_Cell", element="D", part="Real"),
        "d_imag": _ParameterInfo(JonesMatrixCoefficientParameter, "TheData.Di_Cell", element="D", part="Imag"),
    }

    @property
    def a_real(self) -> JonesMatrixCoefficientParameter:
        """Real part of the A Jones matrix coefficient."""
        return self._a_real

    @a_real.setter
    def a_real(self, value: RealValueOrQuantityTy):
        self._a_real.value = value

    @property
    def a_imag(self) -> JonesMatrixCoefficientParameter:
        """Imaginary part of the A Jones matrix coefficient."""
        return self._a_imag

    @a_imag.setter
    def a_imag(self, value: RealValueOrQuantityTy):
        self._a_imag.value = value

    @property
    def b_real(self) -> JonesMatrixCoefficientParameter:
        """Real part of the B Jones matrix coefficient."""
        return self._b_real

    @b_real.setter
    def b_real(self, value: RealValueOrQuantityTy):
        self._b_real.value = value

    @property
    def b_imag(self) -> JonesMatrixCoefficientParameter:
        """Imaginary part of the B Jones matrix coefficient."""
        return self._b_imag

    @b_imag.setter
    def b_imag(self, value: RealValueOrQuantityTy):
        self._b_imag.value = value

    @property
    def c_real(self) -> JonesMatrixCoefficientParameter:
        """Real part of the C Jones matrix coefficient."""
        return self._c_real

    @c_real.setter
    def c_real(self, value: RealValueOrQuantityTy):
        self._c_real.value = value

    @property
    def c_imag(self) -> JonesMatrixCoefficientParameter:
        """Imaginary part of the C Jones matrix coefficient."""
        return self._c_imag

    @c_imag.setter
    def c_imag(self, value: RealValueOrQuantityTy):
        self._c_imag.value = value

    @property
    def d_real(self) -> JonesMatrixCoefficientParameter:
        """Real part of the D Jones matrix coefficient."""
        return self._d_real

    @d_real.setter
    def d_real(self, value: RealValueOrQuantityTy):
        self._d_real.value = value

    @property
    def d_imag(self) -> JonesMatrixCoefficientParameter:
        """Imaginary part of the D Jones matrix coefficient."""
        return self._d_imag

    @d_imag.setter
    def d_imag(self, value: RealValueOrQuantityTy):
        self._d_imag.value = value

    @property
    def a(self) -> complex:
        """Complex A Jones matrix coefficient."""
        return complex(self.a_real.value.m, self.a_imag.value.m)

    @a.setter
    def a(self, value: complex | float):
        value = complex(value)
        self.a_real = value.real
        self.a_imag = value.imag

    @property
    def b(self) -> complex:
        """Complex B Jones matrix coefficient."""
        return complex(self.b_real.value.m, self.b_imag.value.m)

    @b.setter
    def b(self, value: complex | float):
        value = complex(value)
        self.b_real = value.real
        self.b_imag = value.imag

    @property
    def c(self) -> complex:
        """Complex C Jones matrix coefficient."""
        return complex(self.c_real.value.m, self.c_imag.value.m)

    @c.setter
    def c(self, value: complex | float):
        value = complex(value)
        self.c_real = value.real
        self.c_imag = value.imag

    @property
    def d(self) -> complex:
        """Complex D Jones matrix coefficient."""
        return complex(self.d_real.value.m, self.d_imag.value.m)

    @d.setter
    def d(self, value: complex | float):
        value = complex(value)
        self.d_real = value.real
        self.d_imag = value.imag

    @property
    def jones_matrix(self) -> ComplexArrayTy:
        """Full Jones matrix as a 2x2 complex array."""
        return np.array([[self.a, self.b], [self.c, self.d]], dtype=np.complex128)

    @jones_matrix.setter
    def jones_matrix(self, value):
        matrix = np.asarray(value, dtype=np.complex128)
        if matrix.shape != (2, 2):
            raise ValueError("Jones matrix must be a 2x2 array of complex values.")

        self.a = matrix[0, 0]
        self.b = matrix[0, 1]
        self.c = matrix[1, 0]
        self.d = matrix[1, 1]

    @property
    def matrix(self) -> ComplexArrayTy:
        """Alias for :attr:`.jones_matrix`."""
        return self.jones_matrix

    @matrix.setter
    def matrix(self, value):
        self.jones_matrix = value

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the Jones matrix surface.

        Jones matrix surfaces act as flat polarization elements in the LDE, so the
        wrapped surface presents a zero-sag profile for plotting and sampling.
        """
        opsys = self.opsys
        x_ = lens_quantity(x, opsys=opsys).m
        y_ = lens_quantity(y, opsys=opsys).m
        z = np.zeros_like(np.asarray(x_) + np.asarray(y_), dtype=float)
        return lens_quantity(z, opsys=opsys)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the surface aperture."""
        return self._std_sag_mask(nx, ny)


@dataclass(init=False, frozen=True)
class MuellerMatrixSurfaceData(SurfaceData):
    """Data associated with a Mueller matrix surface."""

    matrix: DoubleArrayTy = field(default_factory=lambda: np.eye(4, dtype=np.float64))
    """Mueller matrix of the surface."""
    depolarize: bool = False
    """Whether the surface depolarizes incident light."""

    _surf_type = SurfaceType.MuellerMatrix

    _exclude_from_auto_str = ("chip_zone", "mech_sdia", "radius", "curv", "tce", "conic")

    def __init__(
        self,
        matrix: DoubleArrayTy = np.eye(4, dtype=np.float64),
        *,
        depolarize: bool = False,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the Mueller matrix surface data.

        Parameters
        ----------
        matrix : numpy.ndarray
            Mueller matrix of the surface as a 4x4 numpy array of floats.

            Default: 4x4 identity matrix.

        depolarize : bool
            Whether the surface depolarizes incident light.

            Default: False.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.
        """
        super().__init__(
            thickness=thickness,
            material=material,
            coating=coating,
            clear_sdia=clear_sdia,
            conic=math.inf,
        )
        object.__setattr__(self, "matrix", np.asarray(matrix, dtype=np.float64).reshape((4, 4)))
        object.__setattr__(self, "depolarize", bool(depolarize))


class MuellerMatrixSurface(Surface[MuellerMatrixSurfaceData]):
    """A Mueller matrix surface."""

    data_class_type = MuellerMatrixSurfaceData

    _api_data_name = "ISurfaceMuellerMatrix"

    _param_metadata = {
        **Surface._param_metadata,
        "m00": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M00_Cell", row=0, col=0),
        "m01": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M01_Cell", row=0, col=1),
        "m02": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M02_Cell", row=0, col=2),
        "m03": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M03_Cell", row=0, col=3),
        "m10": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M10_Cell", row=1, col=0),
        "m11": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M11_Cell", row=1, col=1),
        "m12": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M12_Cell", row=1, col=2),
        "m13": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M13_Cell", row=1, col=3),
        "m20": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M20_Cell", row=2, col=0),
        "m21": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M21_Cell", row=2, col=1),
        "m22": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M22_Cell", row=2, col=2),
        "m23": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M23_Cell", row=2, col=3),
        "m30": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M30_Cell", row=3, col=0),
        "m31": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M31_Cell", row=3, col=1),
        "m32": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M32_Cell", row=3, col=2),
        "m33": _ParameterInfo(MuellerMatrixElementParameter, "TheData.M33_Cell", row=3, col=3),
    }

    @property
    def depolarize(self) -> bool:
        """Whether the surface is set to depolarize rays."""
        return bool(self.TheData.Depolarize)

    @depolarize.setter
    def depolarize(self, value: bool):
        self.TheData.Depolarize = 1.0 if value else 0.0

    @property
    def m00(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M00."""
        return self._m00

    @m00.setter
    def m00(self, value: RealValueOrQuantityTy):
        self._m00.value = value

    @property
    def m01(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M01."""
        return self._m01

    @m01.setter
    def m01(self, value: RealValueOrQuantityTy):
        self._m01.value = value

    @property
    def m02(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M02."""
        return self._m02

    @m02.setter
    def m02(self, value: RealValueOrQuantityTy):
        self._m02.value = value

    @property
    def m03(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M03."""
        return self._m03

    @m03.setter
    def m03(self, value: RealValueOrQuantityTy):
        self._m03.value = value

    @property
    def m10(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M10."""
        return self._m10

    @m10.setter
    def m10(self, value: RealValueOrQuantityTy):
        self._m10.value = value

    @property
    def m11(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M11."""
        return self._m11

    @m11.setter
    def m11(self, value: RealValueOrQuantityTy):
        self._m11.value = value

    @property
    def m12(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M12."""
        return self._m12

    @m12.setter
    def m12(self, value: RealValueOrQuantityTy):
        self._m12.value = value

    @property
    def m13(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M13."""
        return self._m13

    @m13.setter
    def m13(self, value: RealValueOrQuantityTy):
        self._m13.value = value

    @property
    def m20(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M20."""
        return self._m20

    @m20.setter
    def m20(self, value: RealValueOrQuantityTy):
        self._m20.value = value

    @property
    def m21(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M21."""
        return self._m21

    @m21.setter
    def m21(self, value: RealValueOrQuantityTy):
        self._m21.value = value

    @property
    def m22(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M22."""
        return self._m22

    @m22.setter
    def m22(self, value: RealValueOrQuantityTy):
        self._m22.value = value

    @property
    def m23(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M23."""
        return self._m23

    @m23.setter
    def m23(self, value: RealValueOrQuantityTy):
        self._m23.value = value

    @property
    def m30(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M30."""
        return self._m30

    @m30.setter
    def m30(self, value: RealValueOrQuantityTy):
        self._m30.value = value

    @property
    def m31(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M31."""
        return self._m31

    @m31.setter
    def m31(self, value: RealValueOrQuantityTy):
        self._m31.value = value

    @property
    def m32(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M32."""
        return self._m32

    @m32.setter
    def m32(self, value: RealValueOrQuantityTy):
        self._m32.value = value

    @property
    def m33(self) -> MuellerMatrixElementParameter:
        """Mueller matrix element M33."""
        return self._m33

    @m33.setter
    def m33(self, value: RealValueOrQuantityTy):
        self._m33.value = value

    @property
    def mueller_matrix(self) -> DoubleArrayTy:
        """Full Mueller matrix as a 4x4 real array."""
        return np.array(
            [
                [self.m00.value.m, self.m01.value.m, self.m02.value.m, self.m03.value.m],
                [self.m10.value.m, self.m11.value.m, self.m12.value.m, self.m13.value.m],
                [self.m20.value.m, self.m21.value.m, self.m22.value.m, self.m23.value.m],
                [self.m30.value.m, self.m31.value.m, self.m32.value.m, self.m33.value.m],
            ],
            dtype=np.float64,
        )

    @mueller_matrix.setter
    def mueller_matrix(self, value):
        matrix = np.asarray(value, dtype=np.float64)
        if matrix.shape != (4, 4):
            raise ValueError("Mueller matrix must be a 4x4 array of real values.")

        self.m00 = matrix[0, 0]
        self.m01 = matrix[0, 1]
        self.m02 = matrix[0, 2]
        self.m03 = matrix[0, 3]
        self.m10 = matrix[1, 0]
        self.m11 = matrix[1, 1]
        self.m12 = matrix[1, 2]
        self.m13 = matrix[1, 3]
        self.m20 = matrix[2, 0]
        self.m21 = matrix[2, 1]
        self.m22 = matrix[2, 2]
        self.m23 = matrix[2, 3]
        self.m30 = matrix[3, 0]
        self.m31 = matrix[3, 1]
        self.m32 = matrix[3, 2]
        self.m33 = matrix[3, 3]

    @property
    def matrix(self) -> DoubleArrayTy:
        """Alias for :attr:`.mueller_matrix`."""
        return self.mueller_matrix

    @matrix.setter
    def matrix(self, value):
        self.mueller_matrix = value

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the Mueller matrix surface.

        Mueller matrix surfaces act as flat polarization elements in the LDE, so the
        wrapped surface presents a zero-sag profile for plotting and sampling.
        """
        opsys = self.opsys
        x_ = lens_quantity(x, opsys=opsys).m
        y_ = lens_quantity(y, opsys=opsys).m
        z = np.zeros_like(np.asarray(x_) + np.asarray(y_), dtype=float)
        return lens_quantity(z, opsys=opsys)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the surface aperture."""
        return self._std_sag_mask(nx, ny)
