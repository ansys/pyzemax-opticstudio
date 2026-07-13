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

"""ABCD surface type and associated logic."""

from dataclasses import dataclass, field

import numpy as np

from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.polarization import ABCDMatrixElementParameter
from ..utilities._type_aliases import (
    BooleanArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import lens_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class ABCDData(SurfaceData):
    """Data associated with an ABCD surface."""

    xmatrix: DoubleArrayTy = field(default_factory=lambda: np.eye(2, dtype=np.float64))
    ymatrix: DoubleArrayTy = field(default_factory=lambda: np.eye(2, dtype=np.float64))

    _surf_type = SurfaceType.ABCD

    _exclude_from_auto_str = ("radius", "curv", "conic", "mech_sdia", "chip_zone", "tce")

    _name_formatter = {
        **SurfaceData._name_formatter,
        "xmatrix": "X Matrix",
        "ymatrix": "Y Matrix",
    }

    def __init__(
        self,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        xmatrix: DoubleArrayTy = np.eye(2, dtype=np.float64),
        ymatrix: DoubleArrayTy = np.eye(2, dtype=np.float64),
    ):
        """Construct the ABCD surface data."""
        super().__init__(
            thickness=thickness,
            material=material,
            coating=coating,
            clear_sdia=clear_sdia,
        )
        object.__setattr__(self, "xmatrix", np.asarray(xmatrix, dtype=np.float64).reshape((2, 2)))
        object.__setattr__(self, "ymatrix", np.asarray(ymatrix, dtype=np.float64).reshape((2, 2)))


class ABCDSurface(Surface[ABCDData]):
    """An ABCD surface."""

    data_class_type = ABCDData

    _api_data_name = "ISurfaceABCD"

    _param_metadata = {
        **Surface._param_metadata,
        "ax": _ParameterInfo(ABCDMatrixElementParameter, "TheData.AxCell", axis="X", element="A"),
        "bx": _ParameterInfo(ABCDMatrixElementParameter, "TheData.BxCell", axis="X", element="B"),
        "cx": _ParameterInfo(ABCDMatrixElementParameter, "TheData.CxCell", axis="X", element="C"),
        "dx": _ParameterInfo(ABCDMatrixElementParameter, "TheData.DxCell", axis="X", element="D"),
        "ay": _ParameterInfo(ABCDMatrixElementParameter, "TheData.AyCell", axis="Y", element="A"),
        "by": _ParameterInfo(ABCDMatrixElementParameter, "TheData.ByCell", axis="Y", element="B"),
        "cy": _ParameterInfo(ABCDMatrixElementParameter, "TheData.CyCell", axis="Y", element="C"),
        "dy": _ParameterInfo(ABCDMatrixElementParameter, "TheData.DyCell", axis="Y", element="D"),
    }

    @property
    def ax(self) -> ABCDMatrixElementParameter:
        """X-direction A matrix coefficient."""
        return self._ax

    @ax.setter
    def ax(self, value: RealValueOrQuantityTy):
        self._ax.value = value

    @property
    def bx(self) -> ABCDMatrixElementParameter:
        """X-direction B matrix coefficient."""
        return self._bx

    @bx.setter
    def bx(self, value: RealValueOrQuantityTy):
        self._bx.value = value

    @property
    def cx(self) -> ABCDMatrixElementParameter:
        """X-direction C matrix coefficient."""
        return self._cx

    @cx.setter
    def cx(self, value: RealValueOrQuantityTy):
        self._cx.value = value

    @property
    def dx(self) -> ABCDMatrixElementParameter:
        """X-direction D matrix coefficient."""
        return self._dx

    @dx.setter
    def dx(self, value: RealValueOrQuantityTy):
        self._dx.value = value

    @property
    def ay(self) -> ABCDMatrixElementParameter:
        """Y-direction A matrix coefficient."""
        return self._ay

    @ay.setter
    def ay(self, value: RealValueOrQuantityTy):
        self._ay.value = value

    @property
    def by(self) -> ABCDMatrixElementParameter:
        """Y-direction B matrix coefficient."""
        return self._by

    @by.setter
    def by(self, value: RealValueOrQuantityTy):
        self._by.value = value

    @property
    def cy(self) -> ABCDMatrixElementParameter:
        """Y-direction C matrix coefficient."""
        return self._cy

    @cy.setter
    def cy(self, value: RealValueOrQuantityTy):
        self._cy.value = value

    @property
    def dy(self) -> ABCDMatrixElementParameter:
        """Y-direction D matrix coefficient."""
        return self._dy

    @dy.setter
    def dy(self, value: RealValueOrQuantityTy):
        self._dy.value = value

    @property
    def xmatrix(self) -> DoubleArrayTy:
        """Full x-direction ABCD matrix as a 2x2 real array."""
        return np.array(
            [[self.ax.value.m, self.bx.value.m], [self.cx.value.m, self.dx.value.m]],
            dtype=np.float64,
        )

    @xmatrix.setter
    def xmatrix(self, value):
        matrix = np.asarray(value, dtype=np.float64)
        if matrix.shape != (2, 2):
            raise ValueError("X ABCD matrix must be a 2x2 array of real values.")

        self.ax = matrix[0, 0]
        self.bx = matrix[0, 1]
        self.cx = matrix[1, 0]
        self.dx = matrix[1, 1]

    @property
    def ymatrix(self) -> DoubleArrayTy:
        """Full y-direction ABCD matrix as a 2x2 real array."""
        return np.array(
            [[self.ay.value.m, self.by.value.m], [self.cy.value.m, self.dy.value.m]],
            dtype=np.float64,
        )

    @ymatrix.setter
    def ymatrix(self, value):
        matrix = np.asarray(value, dtype=np.float64)
        if matrix.shape != (2, 2):
            raise ValueError("Y ABCD matrix must be a 2x2 array of real values.")

        self.ay = matrix[0, 0]
        self.by = matrix[0, 1]
        self.cy = matrix[1, 0]
        self.dy = matrix[1, 1]

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the ABCD surface."""
        opsys = self.opsys
        x_ = lens_quantity(x, opsys=opsys).m
        y_ = lens_quantity(y, opsys=opsys).m
        z = np.zeros_like(np.asarray(x_) + np.asarray(y_), dtype=float)
        return lens_quantity(z, opsys=opsys)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the surface aperture."""
        return self._std_sag_mask(nx, ny)
