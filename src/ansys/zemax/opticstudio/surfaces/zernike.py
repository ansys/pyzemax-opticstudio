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

"""Zernike sequential surface types and associated logic."""

from dataclasses import dataclass
import math

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.asphere_coeff import (
    NormalizationRadiusParameter,
    NumPolynomialTermsParameter,
    ZernikeStandardCoefficientParameter,
)
from ..parameter.base import _ParameterInfo
from ..parameter.coord import DecenterParameter
from ..utilities._type_aliases import (
    AnyArrayTy,
    BooleanArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealArrayQuantityTy,
    RealArrayTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import get_lens_units, lens_quantity, to_quantity
from .asphere import EvenAsphere
from .surface import SurfaceData

Ty_ZernikeCoeffs = RealArrayTy | RealArrayQuantityTy | dict[int, ConvertableToRealScalarQuantityTy]


def _parse_zernike_coeffs(
    coeffs: Ty_ZernikeCoeffs,
    max_terms: int,
    min_terms: int = 0,
    miss_key_fill_value: float = 0.0,
    opsys=None,
) -> RealArrayQuantityTy:
    if isinstance(coeffs, dict):
        if not coeffs:
            return lens_quantity(np.zeros(min_terms), opsys=opsys)

        max_term = max(max(coeffs.keys()), min_terms)
        if max_term > max_terms:
            raise ValueError(f"Maximum term index for coefficients is {max_terms}.")
        if any(term < 1 for term in coeffs.keys()):
            raise ValueError("All Zernike term indices must be positive integers.")

        arr = np.zeros(max_term, dtype=np.float64)
        arr.fill(miss_key_fill_value)
        for term, value in coeffs.items():
            arr[term - 1] = float(lens_quantity(value, opsys=opsys).m)
        return lens_quantity(arr, opsys=opsys)

    qv = lens_quantity(coeffs, opsys=opsys)
    if qv.m.size > max_terms:
        raise ValueError(f"Maximum number of Zernike coefficients is {max_terms}.")
    if qv.m.size < min_terms:
        arr = np.zeros(min_terms, dtype=np.float64)
        arr[: qv.m.size] = qv.m
        qv = lens_quantity(arr, opsys=opsys)
    return qv


def _format_zernike_coeffs(coeffs: DoubleArrayQuantityTy) -> str:
    s = ""
    for i in range(coeffs.m.size):
        coeff = coeffs[i]  # pyright: ignore[reportIndexIssue]
        if coeff != 0:
            s += f"A{i + 1} = {coeff:~P}, "
    return s.strip(", ") if s else "All coefficients are zero."


@dataclass(init=False, frozen=True)
class ZernikeStandardSagData(SurfaceData):
    """Data associated with a Zernike Standard Sag surface."""

    a1: RealQuantityTy = Quantity(0.0, "mm**-1")
    """First even aspheric coefficient (r² term)."""
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    """Second even aspheric coefficient (r⁴ term)."""
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    """Third even aspheric coefficient (r⁶ term)."""
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    """Fourth even aspheric coefficient (r⁸ term)."""
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    """Fifth even aspheric coefficient (r¹⁰ term)."""
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    """Sixth even aspheric coefficient (r¹² term)."""
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    """Seventh even aspheric coefficient (r¹⁴ term)."""
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")
    """Eighth even aspheric coefficient (r¹⁶ term)."""
    extrapolate: bool = True
    """Whether to extrapolate Zernike terms beyond the normalization radius."""
    zernike_decenter_x: RealQuantityTy = Quantity(0.0, "mm")
    """Zernike decenter in the X direction."""
    zernike_decenter_y: RealQuantityTy = Quantity(0.0, "mm")
    """Zernike decenter in the Y direction."""
    norm_radius: RealQuantityTy = Quantity(100.0, "mm")
    """Normalization radius for the Zernike terms."""
    zcoeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")
    """Array of Zernike coefficients."""

    _surf_type = SurfaceType.ZernikeStandardSag

    _name_formatter = {
        **SurfaceData._name_formatter,
        "a1": "Alpha 1 (r²)",
        "a2": "Alpha 2 (r⁴)",
        "a3": "Alpha 3 (r⁶)",
        "a4": "Alpha 4 (r⁸)",
        "a5": "Alpha 5 (r¹⁰)",
        "a6": "Alpha 6 (r¹²)",
        "a7": "Alpha 7 (r¹⁴)",
        "a8": "Alpha 8 (r¹⁶)",
        "zernike_decenter_x": "Zernike Decenter X",
        "zernike_decenter_y": "Zernike Decenter Y",
        "norm_radius": "Normalization Radius",
        "zcoeffs": "Zernike Coefficients",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "zcoeffs": _format_zernike_coeffs,
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "zcoeffs": lambda v: tuple((f"z{i + 1}", f"A{i + 1}") for i in range(v.m.size)),
    }

    def __init__(
        self,
        *,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        extrapolate: bool = True,
        zernike_decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        zernike_decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
        zcoeffs: Ty_ZernikeCoeffs | None = None,
        norm_radius: ConvertableToRealScalarQuantityTy = 100.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = math.inf,
        chip_zone: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the Zernike Standard Sag surface data.

        Parameters
        ----------
        a1 : :class:`pint.Quantity` | float | int | str
            First even aspheric coefficient (r² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a2 : :class:`pint.Quantity` | float | int | str
            Second even aspheric coefficient (r⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a3 : :class:`pint.Quantity` | float | int | str
            Third even aspheric coefficient (r⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a4 : :class:`pint.Quantity` | float | int | str
            Fourth even aspheric coefficient (r⁸ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁷
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a5 : :class:`pint.Quantity` | float | int | str
            Fifth even aspheric coefficient (r¹⁰ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁹
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a6 : :class:`pint.Quantity` | float | int | str
            Sixth even aspheric coefficient (r¹² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹¹
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a7 : :class:`pint.Quantity` | float | int | str
            Seventh even aspheric coefficient (r¹⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a8 : :class:`pint.Quantity` | float | int | str
            Eighth even aspheric coefficient (r¹⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        extrapolate : bool
            Whether to extrapolate the Zernike coefficients beyond the specified norm_radius.

            Default: False.

        zernike_decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter of the Zernike coefficients in the x-direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        zernike_decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter of the Zernike coefficients in the y-direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        zcoeffs : :class:`numpy.ndarray` or :class:`pint.Quantity` of array or dict
            Zernike coefficients for the lens surface.

            This can be given as:

                - a dictionary with keys as coefficient numbers and values as the corresponding coefficients
                - an array containing the coefficients in order
                - a :class:`pint.Quantity` representing the coefficients as a single array

            Any values specified without units are assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: None, meaning no coefficients are specified.

        norm_radius : :class:`pint.Quantity` | float | int | str
            Normalization radius for the aspheric coefficients.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 100.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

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

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "a1", to_quantity(a1, get_lens_units() ** -1))
        object.__setattr__(self, "a2", to_quantity(a2, get_lens_units() ** -3))
        object.__setattr__(self, "a3", to_quantity(a3, get_lens_units() ** -5))
        object.__setattr__(self, "a4", to_quantity(a4, get_lens_units() ** -7))
        object.__setattr__(self, "a5", to_quantity(a5, get_lens_units() ** -9))
        object.__setattr__(self, "a6", to_quantity(a6, get_lens_units() ** -11))
        object.__setattr__(self, "a7", to_quantity(a7, get_lens_units() ** -13))
        object.__setattr__(self, "a8", to_quantity(a8, get_lens_units() ** -15))
        object.__setattr__(self, "extrapolate", bool(extrapolate))
        object.__setattr__(self, "zernike_decenter_x", lens_quantity(zernike_decenter_x))
        object.__setattr__(self, "zernike_decenter_y", lens_quantity(zernike_decenter_y))
        object.__setattr__(self, "norm_radius", lens_quantity(norm_radius))
        if zcoeffs is None:
            zcoeffs = lens_quantity(np.array([]))
        object.__setattr__(self, "zcoeffs", _parse_zernike_coeffs(zcoeffs, max_terms=231))


class ZernikeStandardSag(EvenAsphere):
    """A sequential Zernike Standard Sag surface."""

    data_class_type = ZernikeStandardSagData

    _api_data_name = "ISurfaceZernikeStandardSag"

    _param_metadata = {
        **EvenAsphere._param_metadata,
        "zernike_decenter_x": _ParameterInfo(DecenterParameter, "TheData.ZernikeDecenter_X_Cell", axis="x"),
        "zernike_decenter_y": _ParameterInfo(DecenterParameter, "TheData.ZernikeDecenter_Y_Cell", axis="y"),
        "norm_radius": _ParameterInfo(NormalizationRadiusParameter, "TheData.NormRadiusCell"),
        "num_zernike_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=231),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(1, self.num_zernike_terms.value + 1):
            self._dynamic_param_metadata[f"z{n}"] = _ParameterInfo(
                ZernikeStandardCoefficientParameter,
                "TheData.NthZernikeCoefficientCell",
                n,
                term=n,
            )

    @property
    def extrapolate(self) -> bool:
        """Whether to extrapolate Zernike terms beyond the normalization radius."""
        return bool(self.TheData.Extrapolate)

    @extrapolate.setter
    def extrapolate(self, value: bool):
        self.TheData.Extrapolate = int(bool(value))

    @property
    def zernike_decenter_x(self) -> DecenterParameter:
        """Zernike decenter in x."""
        return self._zernike_decenter_x

    @zernike_decenter_x.setter
    def zernike_decenter_x(self, value: ConvertableToRealScalarQuantityTy):
        self._zernike_decenter_x.value = value

    @property
    def zernike_decenter_y(self) -> DecenterParameter:
        """Zernike decenter in y."""
        return self._zernike_decenter_y

    @zernike_decenter_y.setter
    def zernike_decenter_y(self, value: ConvertableToRealScalarQuantityTy):
        self._zernike_decenter_y.value = value

    @property
    def norm_radius(self) -> NormalizationRadiusParameter:
        """Zernike normalization radius."""
        return self._norm_radius

    @norm_radius.setter
    def norm_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._norm_radius.value = value

    @property
    def num_zernike_terms(self) -> NumPolynomialTermsParameter:
        """Number of active Zernike coefficients."""
        return self._num_zernike_terms

    @num_zernike_terms.setter
    def num_zernike_terms(self, value: int):
        old_value = self.num_zernike_terms.value
        self._num_zernike_terms.value = value
        if old_value != value:
            self._init_params()

    @property
    def zcoeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of the Zernike coefficient parameters."""
        return np.array([getattr(self, f"_z{n}") for n in range(1, self.num_zernike_terms.value + 1)])

    @zcoeffs.setter
    def zcoeffs(self, values: Ty_ZernikeCoeffs):
        qv = _parse_zernike_coeffs(values, max_terms=231, miss_key_fill_value=math.nan, opsys=self.opsys)

        if self.num_zernike_terms.value != qv.m.size:
            self.num_zernike_terms = qv.m.size

        for n in range(1, min(self.num_zernike_terms.value, qv.m.size) + 1):
            if not math.isnan(qv.m[n - 1]):
                getattr(self, f"_z{n}").value = qv.m[n - 1]

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any aspheric or Zernike coefficient is non-zero."""
        return np.any(self.get_coeff_values() != 0) or np.any(self.get_zernike_coeff_values() != 0)

    def get_zernike_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current Zernike coefficient values."""
        return np.array([float(getattr(self, f"_z{n}")) for n in range(1, self.num_zernike_terms.value + 1)])

    def zernike(
        self, n: int, value: ConvertableToRealScalarQuantityTy | None = None
    ) -> ZernikeStandardCoefficientParameter:
        """Get or set the coefficient parameter for the ``n``-th Zernike term.

        Parameters
        ----------
        n : int
            The index of the Zernike term (1-based).

        value : :class:`pint.Quantity` | float | int | str | None
            The value to set for the ``n``-th Zernike coefficient. If ``None``, the current value is not changed.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: None.

        Returns
        -------
        :class:`.ZernikeStandardCoefficientParameter`
            The coefficient parameter for the ``n``-th Zernike term.
        """
        if n < 1 or n > self.num_zernike_terms.value:
            raise ValueError(f"Zernike term index must be between 1 and {self.num_zernike_terms.value}.")
        coeff_param = getattr(self, f"_z{n}")
        if value is not None:
            coeff_param.value = value
        return coeff_param

    def zero_zcoeffs(self):
        """Set all Zernike coefficients to zero."""
        for coeff_param in self.zcoeffs:
            coeff_param.value = 0

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the surface aperture."""
        return self._std_sag_mask(nx, ny)
