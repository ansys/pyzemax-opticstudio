"""Wavelength related parameter classes."""

from .. import Unit
from ..enums.parameters import ParameterCategory
from .base import DimensionlessFloatParameter, QuantityParameter
from .validation import _BoundsValidator


class SystemWavelengthParameter(QuantityParameter):
    """A parameter representing a system wavelength."""

    _name = "Wavelength"

    _category = ParameterCategory.Wavelength

    _static_cell_proxy_name = "owner.TheWavelength"
    _static_cell_proxy_attr = "Wavelength"

    def __init__(self, *args, **kwargs):
        """Initialize the wavelength parameter."""
        kwargs["cell"] = "<Double>"
        super().__init__(Unit("um"), *args, **kwargs)


class SystemWavelengthWeightParameter(DimensionlessFloatParameter):
    """A parameter representing a dimensionless relative weight value."""

    _name = "Wavelength Weight"

    _category = ParameterCategory.Wavelength

    _static_cell_proxy_name = "owner.TheWavelength"
    _static_cell_proxy_attr = "Weight"

    def __init__(self, *args, **kwargs):
        """Initialize the weight parameter."""
        kwargs["cell"] = "<Double>"
        kwargs.setdefault("validator", _BoundsValidator(0.0, 1.0))
        super().__init__(*args, **kwargs)
