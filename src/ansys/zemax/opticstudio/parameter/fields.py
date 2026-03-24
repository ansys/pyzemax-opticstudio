"""Field of view related parameter classes."""

from ..enums.parameters import ParameterCategory
from .base import DimensionlessFloatParameter, QuantityParameter
from .validation import _BoundsValidator


class SystemFieldParameterBase(QuantityParameter):
    """Base class for system field of view parameters."""

    _category = ParameterCategory.FieldOfView

    _static_cell_proxy_name = "owner.TheField"

    def __init__(self, *args, **kwargs):
        """Initialize the field of view parameter."""
        kwargs["cell"] = "<Double>"
        super().__init__(lambda: self.owner.owner.units, *args, **kwargs)


class SystemFieldXParameter(SystemFieldParameterBase):
    """A parameter representing a system field of view in the x direction."""

    _name = "Field X"

    _static_cell_proxy_attr = "X"


class SystemFieldYParameter(SystemFieldParameterBase):
    """A parameter representing a system field of view in the y direction."""

    _name = "Field Y"

    _static_cell_proxy_attr = "Y"


class SystemFieldWeightParameter(DimensionlessFloatParameter):
    """A parameter representing a dimensionless relative weight value for a system field."""

    _name = "Field Weight"

    _category = ParameterCategory.FieldOfView

    _static_cell_proxy_name = "owner.TheField"
    _static_cell_proxy_attr = "Weight"

    def __init__(self, *args, **kwargs):
        """Initialize the field weight parameter."""
        kwargs["cell"] = "<Double>"
        kwargs.setdefault("validator", _BoundsValidator(0.0, 1.0))
        super().__init__(*args, **kwargs)


class SystemFieldVignetteParameterBase(DimensionlessFloatParameter):
    """Base class for system field vignetting parameters."""

    _category = ParameterCategory.FieldOfView

    _static_cell_proxy_name = "owner.TheField"

    def __init__(self, *args, **kwargs):
        """Initialize the field vignette parameter."""
        kwargs["cell"] = "<Double>"
        super().__init__(*args, **kwargs)


class SystemFieldVDXParameter(SystemFieldVignetteParameterBase):
    """A parameter representing the vdx vignetting factor for a system field."""

    _name = "Field VDX"

    _static_cell_proxy_attr = "VDX"


class SystemFieldVDYParameter(SystemFieldVignetteParameterBase):
    """A parameter representing the vdy vignetting factor for a system field."""

    _name = "Field VDY"

    _static_cell_proxy_attr = "VDY"


class SystemFieldVCXParameter(SystemFieldVignetteParameterBase):
    """A parameter representing the vcx vignetting factor for a system field."""

    _name = "Field VCX"

    _static_cell_proxy_attr = "VCX"


class SystemFieldVCYParameter(SystemFieldVignetteParameterBase):
    """A parameter representing the vcy vignetting factor for a system field."""

    _name = "Field VCY"

    _static_cell_proxy_attr = "VCY"


class SystemFieldVANParameter(SystemFieldVignetteParameterBase):
    """A parameter representing the van vignetting factor for a system field."""

    _name = "Field VAN"

    _static_cell_proxy_attr = "VAN"


class SystemFieldTANParameter(SystemFieldVignetteParameterBase):
    """A parameter representing the tan vignetting factor for a system field."""

    _name = "Field TAN"

    _static_cell_proxy_attr = "TAN"
