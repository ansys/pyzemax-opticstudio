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

"""Surface aperture related parameter classes."""

from typing import ClassVar

from ..enums.parameters import ParameterCategory
from .base import DimensionlessFloatParameter, IntegerParameter, LensQuantityParameter


class _ApertureParameterMixin:
    """Mixin providing shared aperture parameter behaviour.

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

    _category: ClassVar[ParameterCategory] = ParameterCategory.Aperture

    _static_cell_proxy_name = "owner.TheSettings.__implementation__"

    # Subclasses should set this to the cell tag that matches the
    # parameter type (e.g. "<Double>", "<Integer>").
    _cell_type_tag: ClassVar[str] = "<Double>"

    def __init__(self, *args, **kwargs):
        """Initialize the aperture parameter."""
        kwargs["cell"] = self._cell_type_tag
        super().__init__(*args, **kwargs)

    def _static_cell_proxy_setter(self, value):
        AperData = self.owner.owner.TheRow.ApertureData  # type: ignore
        SettingsObj = AperData.CurrentTypeSettings.__implementation__
        setattr(SettingsObj, self._static_cell_proxy_attr, value)  # type: ignore
        if not AperData.ChangeApertureTypeSettings(SettingsObj):
            raise RuntimeError(
                f"Failed to set '{self.name}' to {value}. The underlying ChangeApertureTypeSettings "  # type: ignore
                "call did not succeed."
            )


class SurfaceApertureDecenterXParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing a surface aperture decenter value."""

    _name = "Aperture Decenter X"

    _static_cell_proxy_attr = "ApertureXDecenter"


class SurfaceApertureDecenterYParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing a surface aperture decenter value."""

    _name = "Aperture Decenter Y"

    _static_cell_proxy_attr = "ApertureYDecenter"


class SurfaceCircularApertureMinRadiusParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the minimum radius of a circular aperture."""

    _name = "Circular Aperture Min Radius"

    _static_cell_proxy_attr = "MinimumRadius"


class SurfaceCircularApertureMaxRadiusParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the maximum radius of a circular aperture."""

    _name = "Circular Aperture Max Radius"

    _static_cell_proxy_attr = "MaximumRadius"


class SurfaceCircularObscurationMinRadiusParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the minimum radius of a circular obscuration."""

    _name = "Circular Obscuration Min Radius"

    _static_cell_proxy_attr = "MinimumRadius"


class SurfaceCircularObscurationMaxRadiusParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the maximum radius of a circular obscuration."""

    _name = "Circular Obscuration Max Radius"

    _static_cell_proxy_attr = "MaximumRadius"


class SurfaceEllipticalApertureHalfWidthXParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the half-width in x of a elliptical aperture."""

    _name = "Elliptical Aperture Half-Width X"

    _static_cell_proxy_attr = "XHalfWidth"


class SurfaceEllipticalApertureHalfWidthYParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the half-width in y of a elliptical aperture."""

    _name = "Elliptical Aperture Half-Width Y"

    _static_cell_proxy_attr = "YHalfWidth"


class SurfaceEllipticalObscurationHalfWidthXParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the half-width in x of a elliptical obscuration."""

    _name = "Elliptical Obscuration Half-Width X"

    _static_cell_proxy_attr = "XHalfWidth"


class SurfaceEllipticalObscurationHalfWidthYParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the half-width in y of a elliptical obscuration."""

    _name = "Elliptical Obscuration Half-Width Y"

    _static_cell_proxy_attr = "YHalfWidth"


class SurfaceRectangularApertureHalfWidthXParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the half-width in x of a rectangular aperture."""

    _name = "Rectangular Aperture Half-Width X"

    _static_cell_proxy_attr = "XHalfWidth"


class SurfaceRectangularApertureHalfWidthYParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the half-width in y of a rectangular aperture."""

    _name = "Rectangular Aperture Half-Width Y"

    _static_cell_proxy_attr = "YHalfWidth"


class SurfaceRectangularObscurationHalfWidthXParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the half-width in x of a rectangular obscuration."""

    _name = "Rectangular Obscuration Half-Width X"

    _static_cell_proxy_attr = "XHalfWidth"


class SurfaceRectangularObscurationHalfWidthYParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the half-width in y of a rectangular obscuration."""

    _name = "Rectangular Obscuration Half-Width Y"

    _static_cell_proxy_attr = "YHalfWidth"


class SurfaceSpiderApertureArmWidthParameter(_ApertureParameterMixin, LensQuantityParameter):
    """A parameter representing the width of a spider aperture arm."""

    _name = "Spider Aperture Arm Width"

    _static_cell_proxy_attr = "WidthOfArms"


class SurfaceSpiderNumberOfArmsParameter(_ApertureParameterMixin, IntegerParameter):
    """A parameter representing the number of arms in a spider aperture."""

    _name = "Spider Aperture Number of Arms"

    _cell_type_tag = "<Integer>"
    _static_cell_proxy_attr = "NumberOfArms"


class SurfaceUserDefinedApertureScaleParameter(_ApertureParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the scale of a user-defined aperture."""

    _name = "User Defined Aperture Scale"

    _static_cell_proxy_attr = "UDASCale"
