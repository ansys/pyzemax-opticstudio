"""Polarizer-like surface types and associated logic."""

from dataclasses import dataclass

import numpy as np

from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.polarization import JonesMatrixCoefficientParameter
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import lens_quantity
from .surface import BooleanArrayTy, Surface, SurfaceData


@dataclass(init=False, frozen=True)
class JonesMatrixSurfaceData(SurfaceData):
    """Data associated with a Jones matrix surface."""

    a: complex = complex(1.0, 0.0)
    b: complex = complex(0.0, 0.0)
    c: complex = complex(0.0, 0.0)
    d: complex = complex(1.0, 0.0)

    _surf_type = SurfaceType.JonesMatrix

    _exclude_from_auto_str = ("chip_zone", "mech_sdia", "radius", "tce", "conic")

    def __init__(
        self,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        a: complex = complex(1.0, 0.0),
        b: complex = complex(0.0, 0.0),
        c: complex = complex(0.0, 0.0),
        d: complex = complex(1.0, 0.0),
    ):
        """Construct the Jones matrix surface data."""
        super().__init__(
            thickness=thickness,
            material=material,
            coating=coating,
            clear_sdia=clear_sdia,
        )
        object.__setattr__(self, "a", complex(a))
        object.__setattr__(self, "b", complex(b))
        object.__setattr__(self, "c", complex(c))
        object.__setattr__(self, "d", complex(d))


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
    def jones_matrix(self) -> np.ndarray:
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
    def matrix(self) -> np.ndarray:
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
