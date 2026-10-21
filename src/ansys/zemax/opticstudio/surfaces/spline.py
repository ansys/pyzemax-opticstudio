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

"""Cubic spline surface type and associated logic."""

from dataclasses import dataclass

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.spline import (
    CubicSplineSagParameter,
    ExtendedCubicSplineSagParameter,
    NumSplineStepsParameter,
    SplineStepSizeParameter,
)
from ..utilities._type_aliases import (
    AnyArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    RealQuantityTy,
)
from ..utilities.units import lens_quantity
from .surface import Surface, SurfaceData


def _parse_extended_cubic_spline_sags(sags, opsys=None) -> DoubleArrayQuantityTy:
    arr = np.asarray(lens_quantity(sags, opsys=opsys).m, dtype=np.float64).reshape(-1)
    return lens_quantity(arr, opsys=opsys)


def _split_extended_cubic_spline_sag_columns(sags: DoubleArrayQuantityTy) -> tuple[tuple[str, str], ...]:
    return tuple((f"sag{i + 1}", f"Sag {i + 1}") for i in range(sags.m.size))


@dataclass(init=False, frozen=True)
class CubicSplineData(SurfaceData):
    """Data associated with a cubic spline surface."""

    sag_1_8: RealQuantityTy = Quantity(0.0, "mm")
    """Sag at 1/8 of the clear semi-diameter."""
    sag_2_8: RealQuantityTy = Quantity(0.0, "mm")
    """Sag at 2/8 of the clear semi-diameter."""
    sag_3_8: RealQuantityTy = Quantity(0.0, "mm")
    """Sag at 3/8 of the clear semi-diameter."""
    sag_4_8: RealQuantityTy = Quantity(0.0, "mm")
    """Sag at 4/8 of the clear semi-diameter."""
    sag_5_8: RealQuantityTy = Quantity(0.0, "mm")
    """Sag at 5/8 of the clear semi-diameter."""
    sag_6_8: RealQuantityTy = Quantity(0.0, "mm")
    """Sag at 6/8 of the clear semi-diameter."""
    sag_7_8: RealQuantityTy = Quantity(0.0, "mm")
    """Sag at 7/8 of the clear semi-diameter."""
    sag_8_8: RealQuantityTy = Quantity(0.0, "mm")
    """Sag at 8/8 of the clear semi-diameter."""

    _surf_type = SurfaceType.CubicSpline

    _name_formatter = {
        **SurfaceData._name_formatter,
        "sag_1_8": "Sag @ 1/8 SDIA",
        "sag_2_8": "Sag @ 2/8 SDIA",
        "sag_3_8": "Sag @ 3/8 SDIA",
        "sag_4_8": "Sag @ 4/8 SDIA",
        "sag_5_8": "Sag @ 5/8 SDIA",
        "sag_6_8": "Sag @ 6/8 SDIA",
        "sag_7_8": "Sag @ 7/8 SDIA",
        "sag_8_8": "Sag @ 8/8 SDIA",
    }

    _exclude_from_auto_str = ("radius", "curv", "conic", "chip_zone", "mech_sdia")

    def __init__(
        self,
        *,
        sag_1_8: ConvertableToRealScalarQuantityTy = 0.0,
        sag_2_8: ConvertableToRealScalarQuantityTy = 0.0,
        sag_3_8: ConvertableToRealScalarQuantityTy = 0.0,
        sag_4_8: ConvertableToRealScalarQuantityTy = 0.0,
        sag_5_8: ConvertableToRealScalarQuantityTy = 0.0,
        sag_6_8: ConvertableToRealScalarQuantityTy = 0.0,
        sag_7_8: ConvertableToRealScalarQuantityTy = 0.0,
        sag_8_8: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the cubic spline surface data.

        Parameters
        ----------
        sag_1_8 : :class:`pint.Quantity` | float | int | str
            Sag at 1/8 of the clear semi-diameter.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        sag_2_8 : :class:`pint.Quantity` | float | int | str
            Sag at 2/8 of the clear semi-diameter.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        sag_3_8 : :class:`pint.Quantity` | float | int | str
            Sag at 3/8 of the clear semi-diameter.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        sag_4_8 : :class:`pint.Quantity` | float | int | str
            Sag at 4/8 of the clear semi-diameter.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        sag_5_8 : :class:`pint.Quantity` | float | int | str
            Sag at 5/8 of the clear semi-diameter.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        sag_6_8 : :class:`pint.Quantity` | float | int | str
            Sag at 6/8 of the clear semi-diameter.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        sag_7_8 : :class:`pint.Quantity` | float | int | str
            Sag at 7/8 of the clear semi-diameter.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        sag_8_8 : :class:`pint.Quantity` | float | int | str
            Sag at 8/8 of the clear semi-diameter.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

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

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            thickness=thickness,
            material=material,
            coating=coating,
            clear_sdia=clear_sdia,
            tce=tce,
        )
        object.__setattr__(self, "sag_1_8", lens_quantity(sag_1_8))
        object.__setattr__(self, "sag_2_8", lens_quantity(sag_2_8))
        object.__setattr__(self, "sag_3_8", lens_quantity(sag_3_8))
        object.__setattr__(self, "sag_4_8", lens_quantity(sag_4_8))
        object.__setattr__(self, "sag_5_8", lens_quantity(sag_5_8))
        object.__setattr__(self, "sag_6_8", lens_quantity(sag_6_8))
        object.__setattr__(self, "sag_7_8", lens_quantity(sag_7_8))
        object.__setattr__(self, "sag_8_8", lens_quantity(sag_8_8))


class CubicSpline(Surface[CubicSplineData]):
    """A sequential cubic spline surface type."""

    data_class_type = CubicSplineData

    _api_data_name = "ISurfaceCubicSpline"

    _param_metadata = {
        **Surface._param_metadata,
        "sag_1_8": _ParameterInfo(CubicSplineSagParameter, "TheData.Z_nEigthsCell", cell_func_args=1, eighth=1),
        "sag_2_8": _ParameterInfo(CubicSplineSagParameter, "TheData.Z_nEigthsCell", cell_func_args=2, eighth=2),
        "sag_3_8": _ParameterInfo(CubicSplineSagParameter, "TheData.Z_nEigthsCell", cell_func_args=3, eighth=3),
        "sag_4_8": _ParameterInfo(CubicSplineSagParameter, "TheData.Z_nEigthsCell", cell_func_args=4, eighth=4),
        "sag_5_8": _ParameterInfo(CubicSplineSagParameter, "TheData.Z_nEigthsCell", cell_func_args=5, eighth=5),
        "sag_6_8": _ParameterInfo(CubicSplineSagParameter, "TheData.Z_nEigthsCell", cell_func_args=6, eighth=6),
        "sag_7_8": _ParameterInfo(CubicSplineSagParameter, "TheData.Z_nEigthsCell", cell_func_args=7, eighth=7),
        "sag_8_8": _ParameterInfo(CubicSplineSagParameter, "TheData.Z_nEigthsCell", cell_func_args=8, eighth=8),
    }

    @property
    def sag_1_8(self) -> CubicSplineSagParameter:
        """Sag at one eighth of the clear semi-diameter."""
        return self._sag_1_8

    @sag_1_8.setter
    def sag_1_8(self, value: ConvertableToRealScalarQuantityTy):
        self._sag_1_8.value = value

    @property
    def sag_2_8(self) -> CubicSplineSagParameter:
        """Sag at two eighths of the clear semi-diameter."""
        return self._sag_2_8

    @sag_2_8.setter
    def sag_2_8(self, value: ConvertableToRealScalarQuantityTy):
        self._sag_2_8.value = value

    @property
    def sag_3_8(self) -> CubicSplineSagParameter:
        """Sag at three eighths of the clear semi-diameter."""
        return self._sag_3_8

    @sag_3_8.setter
    def sag_3_8(self, value: ConvertableToRealScalarQuantityTy):
        self._sag_3_8.value = value

    @property
    def sag_4_8(self) -> CubicSplineSagParameter:
        """Sag at four eighths of the clear semi-diameter."""
        return self._sag_4_8

    @sag_4_8.setter
    def sag_4_8(self, value: ConvertableToRealScalarQuantityTy):
        self._sag_4_8.value = value

    @property
    def sag_5_8(self) -> CubicSplineSagParameter:
        """Sag at five eighths of the clear semi-diameter."""
        return self._sag_5_8

    @sag_5_8.setter
    def sag_5_8(self, value: ConvertableToRealScalarQuantityTy):
        self._sag_5_8.value = value

    @property
    def sag_6_8(self) -> CubicSplineSagParameter:
        """Sag at six eighths of the clear semi-diameter."""
        return self._sag_6_8

    @sag_6_8.setter
    def sag_6_8(self, value: ConvertableToRealScalarQuantityTy):
        self._sag_6_8.value = value

    @property
    def sag_7_8(self) -> CubicSplineSagParameter:
        """Sag at seven eighths of the clear semi-diameter."""
        return self._sag_7_8

    @sag_7_8.setter
    def sag_7_8(self, value: ConvertableToRealScalarQuantityTy):
        self._sag_7_8.value = value

    @property
    def sag_8_8(self) -> CubicSplineSagParameter:
        """Sag at eight eighths of the clear semi-diameter."""
        return self._sag_8_8

    @sag_8_8.setter
    def sag_8_8(self, value: ConvertableToRealScalarQuantityTy):
        self._sag_8_8.value = value

    def sag_mask(self, nx: int, ny: int):
        """Boolean mask indicating valid sag points across the clear semi-diameter."""
        return self._std_sag_mask(nx, ny)


@dataclass(init=False, frozen=True)
class ExtendedCubicSplineData(SurfaceData):
    """Data associated with an extended cubic spline surface."""

    number_of_steps: int = 4
    """Number of sag sample points along the surface extent."""
    step_size: RealQuantityTy = Quantity(1.0, "mm")
    """Distance between adjacent sag sample points."""
    sags: DoubleArrayQuantityTy = Quantity(np.zeros(4), "mm")
    """Sag values at each sample point along the surface extent."""

    _surf_type = SurfaceType.ExtendedCubicSpline

    _name_formatter = {
        **SurfaceData._name_formatter,
        "number_of_steps": "Number of Steps",
        "step_size": "Step Size",
        "sags": "Sags",
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "sags": _split_extended_cubic_spline_sag_columns,
    }

    _exclude_from_auto_str = ("radius", "curv", "conic", "chip_zone", "mech_sdia")

    def __init__(
        self,
        sags: (
            AnyArrayTy
            | DoubleArrayQuantityTy
            | list[ConvertableToRealScalarQuantityTy]
            | tuple[ConvertableToRealScalarQuantityTy, ...]
            | None
        ) = None,
        *,
        number_of_steps: int | None = None,
        step_size: ConvertableToRealScalarQuantityTy = 1.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the extended cubic spline surface data.

        Parameters
        ----------
        sags : array-like or :class:`pint.Quantity`
            Sag values at each sample point along the surface extent.

            If this argument is not specified, the sag values array is initialized to zeros with
            a length equal to ``number_of_steps``.

        number_of_steps : int | None
            Number of sag sample points along the surface extent.

            Default: 4 if ``sags`` is not specified, otherwise it is inferred from the length of ``sags``.

        step_size : :class:`pint.Quantity` | float | int | str
            Distance between adjacent sag sample points.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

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

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            thickness=thickness,
            material=material,
            coating=coating,
            clear_sdia=clear_sdia,
            tce=tce,
        )

        if sags is None:
            num_steps = 4 if number_of_steps is None else int(number_of_steps)
            q_sags = lens_quantity(np.zeros(num_steps, dtype=np.float64))
        else:
            q_sags = _parse_extended_cubic_spline_sags(sags)
            num_steps = q_sags.m.size if number_of_steps is None else int(number_of_steps)
            if q_sags.m.size != num_steps:
                raise ValueError("Length of sags array must match the number_of_steps value.")

        if num_steps < 4 or num_steps > 240:
            raise ValueError("number_of_steps must be between 4 and 240 inclusive.")

        object.__setattr__(self, "number_of_steps", num_steps)
        object.__setattr__(self, "step_size", lens_quantity(step_size))
        object.__setattr__(self, "sags", q_sags)


class ExtendedCubicSpline(Surface[ExtendedCubicSplineData]):
    """A sequential extended cubic spline surface type."""

    data_class_type = ExtendedCubicSplineData

    _api_data_name = "ISurfaceExtendedCubicSpline"

    _param_metadata = {
        **Surface._param_metadata,
        "number_of_steps": _ParameterInfo(NumSplineStepsParameter, "TheData.NumberOfStepsCell"),
        "step_size": _ParameterInfo(SplineStepSizeParameter, "TheData.StepSizeCell"),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for step_number in range(1, self.number_of_steps.value + 1):
            self._dynamic_param_metadata[f"sag{step_number}"] = _ParameterInfo(
                ExtendedCubicSplineSagParameter,
                "TheData.SagAtNthStepCell",
                cell_func_args=step_number,
                step_number=step_number,
            )

    @property
    def number_of_steps(self) -> NumSplineStepsParameter:
        """Number of sag sample points along the surface extent."""
        return self._number_of_steps

    @number_of_steps.setter
    def number_of_steps(self, value: int):
        old_value = self.number_of_steps.value
        self._number_of_steps.value = value
        if old_value != value:
            self._init_params()

    @property
    def step_size(self) -> SplineStepSizeParameter:
        """Distance between adjacent sag sample points."""
        return self._step_size

    @step_size.setter
    def step_size(self, value: ConvertableToRealScalarQuantityTy):
        self._step_size.value = value

    @property
    def sags(self) -> AnyArrayTy:
        """Current sag sample parameters, ordered by step index."""
        return np.array([getattr(self, f"_sag{i}") for i in range(1, self.number_of_steps.value + 1)])

    @sags.setter
    def sags(
        self,
        value: (
            AnyArrayTy
            | DoubleArrayQuantityTy
            | list[ConvertableToRealScalarQuantityTy]
            | tuple[ConvertableToRealScalarQuantityTy, ...]
        ),
    ):
        qv = _parse_extended_cubic_spline_sags(value, opsys=self.opsys)
        target_steps = qv.m.size
        if target_steps < 4 or target_steps > 240:
            raise ValueError("Extended cubic spline surfaces require between 4 and 240 sag samples.")

        if self.number_of_steps.value != target_steps:
            self.number_of_steps = target_steps

        for step_number in range(1, target_steps + 1):
            getattr(self, f"_sag{step_number}").value = qv.m[step_number - 1]

    def nth_sag(self, step_number: int) -> ExtendedCubicSplineSagParameter:
        """Get the sag parameter for the specified 1-based step index.

        Parameters
        ----------
        step_number : int
            1-based index of the sag sample point.

        Returns
        -------
        :class:`.ExtendedCubicSplineSagParameter`
            Sag parameter corresponding to the specified step index.
        """
        if step_number < 1 or step_number > self.number_of_steps.value:
            raise ValueError(f"step_number must be between 1 and {self.number_of_steps.value}, got {step_number}.")
        return getattr(self, f"_sag{step_number}")

    def sag_mask(self, nx: int, ny: int):
        """Boolean mask indicating valid sag points across the clear semi-diameter."""
        return self._std_sag_mask(nx, ny)
