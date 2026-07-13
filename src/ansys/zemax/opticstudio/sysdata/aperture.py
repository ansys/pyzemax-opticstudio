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

"""System explorer aperture data classes."""

from typing import TYPE_CHECKING
import weakref

from ..enums.apertures import (
    ApodizationType,
    SystemApertureType,
    _Ty_ApodizationType,
    _Ty_SystemApertureType,
)
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import PrintableBase
from ..utilities.net import get_zosapi_symbol, raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.units import lens_quantity

if TYPE_CHECKING:
    from .seqsd import SeqSystemData


class SystemAperture(PrintableBase):
    """A wrapper around the system explorer aperture data."""

    def __init__(self, TheAperture, owner: "SeqSystemData"):
        """Construct the system aperture data wrapper."""
        self.__TheAperture = TheAperture
        self.__owner = weakref.ref(owner)

    # TODO (sjr) Implement handling of the GCRS property of ISDApertureData, needs more thought

    # TODO (sjr) Implement handling of the various flags of ISDApertureData

    def __str__(self) -> str:
        """Make a string representation of the system aperture data."""
        return f"""Aperture data
    Aperture Type      : {self.aper_type.name}
    Aperture Value     : {self.value:~P}
    Apodization Type   : {self.apodization_type.name}
    Apodization Factor : {self.apodization_factor}
    SDIA Margin        : {self.sdia_margin}
    SDIA Margin %      : {self.sdia_margin_pct}%"""

    @property
    def aper_type(self) -> SystemApertureType:
        """Get and set the system aperture type definition."""
        return SystemApertureType(int(self.TheAperture.ApertureType))

    @aper_type.setter
    def aper_type(self, value: SystemApertureType | _Ty_SystemApertureType):
        if isinstance(value, str):
            value = SystemApertureType[value]

        ZemAperType = get_zosapi_symbol("SystemData.ZemaxApertureType")
        self.TheAperture.ApertureType = ZemAperType(value.value)
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    @property
    def apodization_factor(self) -> float:
        """Get and set the system apodization factor value."""
        return float(self.TheAperture.ApodizationFactor)

    @apodization_factor.setter
    def apodization_factor(self, value: float):
        self.TheAperture.ApodizationFactor = float(value)

    @property
    def apodization_type(self) -> ApodizationType:
        """Get and set the system apodization type."""
        return ApodizationType(int(self.TheAperture.ApodizationType))

    @apodization_type.setter
    def apodization_type(self, value: ApodizationType | _Ty_ApodizationType):
        if isinstance(value, str):
            value = ApodizationType[value]

        ZemApoType = get_zosapi_symbol("SystemData.ZemaxApodizationType")
        self.TheAperture.ApodizationType = ZemApoType(value.value)

    @property
    @raise_if_owner_destroyed("system data", "aperture data")
    def owner(self) -> "SeqSystemData":
        """The :class:`.SeqSystemData` which owns this aperture data object."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def sdia_margin(self) -> RealQuantityTy:
        """Get and set the semi-diameter margin value."""
        return lens_quantity(float(self.TheAperture.SemiDiameterMargin), opsys=get_owning_opsys(self))

    @sdia_margin.setter
    def sdia_margin(self, value: ConvertableToRealScalarQuantityTy):
        self.TheAperture.SemiDiameterMargin = float(lens_quantity(value, opsys=get_owning_opsys(self)).m)

    @property
    def sdia_margin_pct(self) -> float:
        """Get and set the semi-diameter margin percent value."""
        return float(self.TheAperture.SemiDiameterMarginPct)

    @sdia_margin_pct.setter
    def sdia_margin_pct(self, value: float):
        self.TheAperture.SemiDiameterMarginPct = float(value)

    @property
    def value(self) -> RealQuantityTy:
        """Get and set the system aperture value."""
        return lens_quantity(float(self.TheAperture.ApertureValue), opsys=get_owning_opsys(self))

    @value.setter
    def value(self, value: ConvertableToRealScalarQuantityTy):
        opsys = get_owning_opsys(self)
        self.TheAperture.ApertureValue = float(lens_quantity(value, opsys=opsys).m)
        opsys._auto_check_status("MajorValueChanges")

    @property
    @raise_if_disconnected
    def TheAperture(self):
        """A reference to the underlying aperture data object.

        Type: ``ZOSAPI.SystemData.ISDApertureData``
        """
        return self.__TheAperture
