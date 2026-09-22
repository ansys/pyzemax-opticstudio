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

"""Parameters associated with non-sequential source objects."""

from typing import ClassVar, Literal

from pint.facets.plain import PlainQuantity

from ..utilities.refs import get_owning_opsys
from .base import (
    DimensionlessFloatParameter,
    IntegerParameter,
    LensQuantityParameter,
    QuantityParameter,
)
from .solvers.base import CommonParameterSolver
from .validation import _BoundsValidator


class NumRaysParameter(IntegerParameter[CommonParameterSolver[int]]):
    """A number of rays type parameter."""

    _name = "Num"

    _solver_class_type = CommonParameterSolver[int]

    def __init__(self, rays_type: str, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=0, *args, **kwargs)
        self._name_suffix = f" {rays_type} rays"


class PowerParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A power type parameter."""

    _name = "Power"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__("W", *args, **kwargs)


class GaussianBeamSizeParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the Gaussian beam radius at the 1/e^2 intensity point."""

    _name = "Beam Size"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class GaussianBeamPositionParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the distance from the apparent divergence point to the source plane."""

    _name = "Position"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class TubeLengthParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the length of a source tube."""

    _name = "Length"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class TubeRadiusParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the radius of a source tube."""

    _name = "Radius A"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class FilamentLengthParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the length of a source filament."""

    _name = "Length"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class FilamentRadiusParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the radius of a source filament."""

    _name = "Radius A"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class FilamentTurnsParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the number of turns in a source filament."""

    _name = "Turns"
    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class ChordToleranceParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the chord tolerance of a source object."""

    _name = "Chord Tol"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class SourceImportedScaleParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the dimensionless scale factor of an imported source."""

    _name = "Scale"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class DiodeAstigmatismParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the astigmatism offset of a source diode."""

    _name = "Astigmatism"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class DiodeDivergenceParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the angular divergence of a source diode."""

    _name = "Divergence"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__("degrees", *args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class DiodeSuperGaussParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the angular super-Gaussian factor of a source diode."""

    _name = "Super Gauss"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class DiodeNumberParameter(IntegerParameter[CommonParameterSolver[int]]):
    """A parameter representing the number of source diodes along an axis."""

    _name = "Number"

    _solver_class_type = CommonParameterSolver[int]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=1, *args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class DiodeDeltaParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing source diode spacing along an axis."""

    _name = "Delta"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class DiodeSigmaParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the Gaussian width of a source diode spatial distribution."""

    _name = "Sigma"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class DiodeWidthParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the half-width of a source diode emitting region."""

    _name = "Width"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class DiodeWidthSuperGaussParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the spatial super-Gaussian factor of a source diode."""

    _name = "Width H"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class WavenumberParameter(IntegerParameter[CommonParameterSolver[int]]):
    """A wave-number type parameter."""

    _name = "Wave Number"

    _solver_class_type = CommonParameterSolver[int]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(
            vmin=0,
            vmax=lambda: get_owning_opsys(self).system_data.wavelengths.num,
            *args,
            **kwargs,
        )


class SourceDistanceParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing distance along the local z-axis from source point to object."""

    _name = "Source Distance"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class CosineExponentParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing power on cosine term of cosine distribution for a source."""

    _name = "Cn"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class GaussDistributionParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing a term in a Gaussian distribution for a source."""

    _name = "Gauss"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class DirectionCosineParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing a source ray direction cosine."""

    _name = "Direction Cosine"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, cosine: Literal["l", "m", "n"], *args, **kwargs):
        """Construct from the underlying cell object."""
        kwargs.setdefault("validator", _BoundsValidator(-1.0, 1.0))
        super().__init__(*args, **kwargs)
        self.__cosine: Literal["l", "m", "n"] = cosine
        self._name_suffix = f" {self.cosine}"

    @property
    def cosine(self) -> Literal["l", "m", "n"]:
        """The direction cosine component, either 'l', 'm', or 'n'."""
        return self.__cosine


class ConeAngleParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A cone angle type parameter."""

    _name = "Cone angle"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__("degrees", *args, **kwargs)


class SourceTwoAngleHalfAngleParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A half-angle type parameter for a source two angle object."""

    _name = "Half Angle"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        kwargs.setdefault("validator", _BoundsValidator(0.0, 89.0))
        super().__init__("degrees", *args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class SourceRadialAngleParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An angle type parameter for a source radial object."""

    _name = "Angle"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, angle_type: Literal["min", "max"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__("degrees", *args, **kwargs)
        self.__angle_type: Literal["min", "max"] = angle_type
        self._name_suffix = f" {self.angle_type}"

    @property
    def angle_type(self) -> Literal["min", "max"]:
        """The angle type, either 'min' or 'max'."""
        return self.__angle_type


class SourceRadialNumPointsParameter(IntegerParameter[CommonParameterSolver[int]]):
    """A parameter representing the number of source radial intensity points."""

    _name = "Number of Points"
    _solver_class_type = CommonParameterSolver[int]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=5, vmax=181, *args, **kwargs)


class SourceRadialIntensityParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A relative intensity type parameter for a source radial object."""

    _name = "Relative Intensity"
    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, index: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__index = index
        self._name_suffix = f" {self.index}"

    @property
    def index(self) -> int:
        """The 1-based source radial intensity point index."""
        return self.__index


class _SourceArrayParameterMixin:
    """Mixin providing shared source array parameter behaviour.

    This mixin supplies the ``_static_cell_proxy_setter`` implementation
    and a cooperative ``__init__`` that sets a default *cell* keyword
    argument.  It is designed to be combined with a concrete parameter
    base class (e.g. ``LensQuantityParameter``, ``DimensionlessFloatParameter``,
    ``IntegerParameter``) via multiple inheritance::

        class MyParam(_ApertureParameterMixin, LensQuantityParameter):
            ...

    Place the mixin **first** in the MRO so that its ``__init__`` can
    inject the ``cell`` kwarg before the parameter base's ``__init__``
    runs via ``super()``.
    """

    _static_cell_proxy_name = "owner.TheSettings"

    # Subclasses should set this to the cell tag that matches the
    # parameter type (e.g. "<Double>", "<Integer>").
    _cell_type_tag: ClassVar[str] = "<Double>"

    def __init__(self, *args, **kwargs):
        """Initialize the source array parameter."""
        kwargs["cell"] = self._cell_type_tag
        super().__init__(*args, **kwargs)

    def _static_cell_proxy_setter(self, value):
        SourcesData = self.owner.owner.TheRow.SourcesData
        setattr(SourcesData, self._static_cell_proxy_attr, value)  # pyright: ignore[reportArgumentType]


class SourceArrayNumSourcesParameter(_SourceArrayParameterMixin, IntegerParameter):
    """Parameter representing the number of sources in a source array."""

    _name = "Number of Sources"

    _cell_type_tag = "<Integer>"
    _static_cell_proxy_attr = "ArrayNumber"


class SourceArrayRectNumXSourcesParameter(_SourceArrayParameterMixin, IntegerParameter):
    """Parameter representing the number of sources in the X direction of a rectangular source array."""

    _name = "X-Number of Sources"

    _cell_type_tag = "<Integer>"
    _static_cell_proxy_attr = "ArrayNumberX"


class SourceArrayRectNumYSourcesParameter(_SourceArrayParameterMixin, IntegerParameter):
    """Parameter representing the number of sources in the Y direction of a rectangular source array."""

    _name = "Y-Number of Sources"

    _cell_type_tag = "<Integer>"
    _static_cell_proxy_attr = "ArrayNumberY"


class SourceArrayRectSpacingXParameter(_SourceArrayParameterMixin, LensQuantityParameter):
    """Parameter representing the spacing of sources in the X direction of a rectangular source array."""

    _name = "X-Spacing of Sources"

    _static_cell_proxy_attr = "ArraySpacingX"


class SourceArrayRectSpacingYParameter(_SourceArrayParameterMixin, LensQuantityParameter):
    """Parameter representing the spacing of sources in the Y direction of a rectangular source array."""

    _name = "Y-Spacing of Sources"

    _static_cell_proxy_attr = "ArraySpacingY"


class SourceArrayCircleRadiusParameter(_SourceArrayParameterMixin, LensQuantityParameter):
    """Parameter representing the radius of a circular source array."""

    _name = "Radius of Circular Array"

    _static_cell_proxy_attr = "ArrayRadius"


class SourceArrayNumSourceRingsParameter(_SourceArrayParameterMixin, IntegerParameter):
    """Parameter representing the number of source rings in a hexapolar or hexagonal source array."""

    _name = "Number of Source Rings"

    _cell_type_tag = "<Integer>"
    _static_cell_proxy_attr = "ArrayRings"


class SourceArrayRingSpacingParameter(_SourceArrayParameterMixin, LensQuantityParameter):
    """Parameter representing the spacing of adjacent source rings in a hexapolar or hexagonal source array."""

    _name = "Spacing of Adjacent Source Rings"

    _static_cell_proxy_attr = "ArraySpacing"
