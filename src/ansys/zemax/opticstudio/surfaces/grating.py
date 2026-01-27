"""Grating surface types and associated logic."""

from dataclasses import dataclass
import logging
import math

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.diffraction import DiffractionOrderParameter, GratingSpacingAuxParameter, GrooveDensityParameter
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import to_quantity
from .surface import Surface, SurfaceData

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class DiffractionGratingData(SurfaceData):
    """Data associated with a diffraction grating surface."""

    groove_density: RealQuantityTy = Quantity(0.0, "1/um")
    grating_spacing: RealQuantityTy = Quantity(math.inf, "um")
    diffraction_order: int = 1

    _surf_type = SurfaceType.DiffractionGrating

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        groove_density: ConvertableToRealScalarQuantityTy = 0.0,
        grating_spacing: ConvertableToRealScalarQuantityTy = math.inf,
        diffraction_order: int = 1,
    ):
        """Construct the diffraction grating surface data."""
        d = to_quantity(grating_spacing, "um")
        t = to_quantity(groove_density, "1/um")
        if t.m != 0 and not math.isinf(d.m):
            raise ValueError("Cannot specify both groove density and grating spacing; they are reciprocals.")
        using_groove_density = t.m != 0

        super().__init__(
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "groove_density", t if using_groove_density else 1.0 / d)
        object.__setattr__(self, "grating_spacing", d if not using_groove_density else 1.0 / t)
        object.__setattr__(self, "diffraction_order", int(diffraction_order))


class DiffractionGratingSurface(Surface[DiffractionGratingData]):
    """A diffraction grating surface."""

    data_class_type = DiffractionGratingData

    _api_data_name = "ISurfaceDiffractionGrating"

    _param_metadata = {
        **Surface._param_metadata,
        "groove_density": _ParameterInfo(GrooveDensityParameter, "TheData.LinesPerMicroMeterCell"),
        "grating_spacing": _ParameterInfo(GratingSpacingAuxParameter, "TheData.LinesPerMicroMeterCell"),
        "diffraction_order": _ParameterInfo(DiffractionOrderParameter, "TheData.DiffractionOrderCell"),
    }

    _disabled_params = ("chip_zone", "mech_sdia")

    @property
    def groove_density(self) -> GrooveDensityParameter:
        """Groove density parameter."""
        return self._groove_density

    @groove_density.setter
    def groove_density(self, value: ConvertableToRealScalarQuantityTy):
        self._groove_density.value = value

    @property
    def grating_spacing(self) -> GratingSpacingAuxParameter:
        """Grating spacing (reciprocal of groove density) of the surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            LDE corresponding to grating spacing. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.DiffractionGratingSurface.groove_density`
            (i.e., the lines per micron cell). The :attr:`.GratingSpacingAuxParameter.value` property will
            apply the reciprocal to the value of the underlying cell to get / set the spacing from
            the density.

            In short, this parameter exists as a convenient way for you to work with
            grating spacings instead of groove densities if you so desire.
        """
        return self._grating_spacing

    @grating_spacing.setter
    def grating_spacing(self, value: ConvertableToRealScalarQuantityTy):
        self._grating_spacing.value = value

    @property
    def diffraction_order(self) -> DiffractionOrderParameter:
        """Diffraction order parameter."""
        return self._diffraction_order

    @diffraction_order.setter
    def diffraction_order(self, value: int):
        self._diffraction_order.value = value

    def _skip_getdata_member(self, name):
        return super()._skip_getdata_member(name) or name == "grating_spacing"
