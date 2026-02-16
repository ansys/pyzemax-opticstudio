"""Surface aperture related parameter classes."""

from .base import DimensionlessFloatParameter, IntegerParameter, LensQuantityParameter


class _ApertureParameterBase(LensQuantityParameter):
    """Base class for surface aperture parameters."""

    _static_cell_proxy_name = "owner.TheSettings.__implementation__"

    def __init__(self, *args, **kwargs):
        """Initialize the aperture parameter."""
        kwargs["cell"] = "<Double>"
        super().__init__(*args, **kwargs)

    def _static_cell_proxy_setter(self, value):
        AperData = self.owner.owner.TheRow.ApertureData
        SettingsObj = AperData.CurrentTypeSettings.__implementation__
        setattr(SettingsObj, self._static_cell_proxy_attr, value)  # pyright: ignore[reportArgumentType]
        if not AperData.ChangeApertureTypeSettings(SettingsObj):
            raise RuntimeError(
                f"Failed to set '{self.name}' to {value}. The underlying ChangeApertureTypeSettings "
                "call did not succeed."
            )


class SurfaceApertureDecenterXParameter(_ApertureParameterBase):
    """A parameter representing a surface aperture decenter value."""

    _name = "Aperture Decenter X"

    _static_cell_proxy_attr = "ApertureXDecenter"


class SurfaceApertureDecenterYParameter(_ApertureParameterBase):
    """A parameter representing a surface aperture decenter value."""

    _name = "Aperture Decenter Y"

    _static_cell_proxy_attr = "ApertureYDecenter"


class SurfaceCircularApertureMinRadiusParameter(_ApertureParameterBase):
    """A parameter representing the minimum radius of a circular aperture."""

    _name = "Circular Aperture Min Radius"

    _static_cell_proxy_attr = "MinimumRadius"


class SurfaceCircularApertureMaxRadiusParameter(_ApertureParameterBase):
    """A parameter representing the maximum radius of a circular aperture."""

    _name = "Circular Aperture Max Radius"

    _static_cell_proxy_attr = "MaximumRadius"


class SurfaceCircularObscurationMinRadiusParameter(_ApertureParameterBase):
    """A parameter representing the minimum radius of a circular obscuration."""

    _name = "Circular Obscuration Min Radius"

    _static_cell_proxy_attr = "MinimumRadius"


class SurfaceCircularObscurationMaxRadiusParameter(_ApertureParameterBase):
    """A parameter representing the maximum radius of a circular obscuration."""

    _name = "Circular Obscuration Max Radius"

    _static_cell_proxy_attr = "MaximumRadius"


class SurfaceEllipticalApertureHalfWidthXParameter(_ApertureParameterBase):
    """A parameter representing the half-width in x of a elliptical aperture."""

    _name = "Elliptical Aperture Half-Width X"

    _static_cell_proxy_attr = "XHalfWidth"


class SurfaceEllipticalApertureHalfWidthYParameter(_ApertureParameterBase):
    """A parameter representing the half-width in y of a elliptical aperture."""

    _name = "Elliptical Aperture Half-Width Y"

    _static_cell_proxy_attr = "YHalfWidth"


class SurfaceEllipticalObscurationHalfWidthXParameter(_ApertureParameterBase):
    """A parameter representing the half-width in x of a elliptical obscuration."""

    _name = "Elliptical Obscuration Half-Width X"

    _static_cell_proxy_attr = "XHalfWidth"


class SurfaceEllipticalObscurationHalfWidthYParameter(_ApertureParameterBase):
    """A parameter representing the half-width in y of a elliptical obscuration."""

    _name = "Elliptical Obscuration Half-Width Y"

    _static_cell_proxy_attr = "YHalfWidth"


class SurfaceRectangularApertureHalfWidthXParameter(_ApertureParameterBase):
    """A parameter representing the half-width in x of a rectangular aperture."""

    _name = "Rectangular Aperture Half-Width X"

    _static_cell_proxy_attr = "XHalfWidth"


class SurfaceRectangularApertureHalfWidthYParameter(_ApertureParameterBase):
    """A parameter representing the half-width in y of a rectangular aperture."""

    _name = "Rectangular Aperture Half-Width Y"

    _static_cell_proxy_attr = "YHalfWidth"


class SurfaceRectangularObscurationHalfWidthXParameter(_ApertureParameterBase):
    """A parameter representing the half-width in x of a rectangular obscuration."""

    _name = "Rectangular Obscuration Half-Width X"

    _static_cell_proxy_attr = "XHalfWidth"


class SurfaceRectangularObscurationHalfWidthYParameter(_ApertureParameterBase):
    """A parameter representing the half-width in y of a rectangular obscuration."""

    _name = "Rectangular Obscuration Half-Width Y"

    _static_cell_proxy_attr = "YHalfWidth"


class SurfaceSpiderApertureArmWidthParameter(_ApertureParameterBase):
    """A parameter representing the width of a spider aperture arm."""

    _name = "Spider Aperture Arm Width"

    _static_cell_proxy_attr = "WidthOfArms"


class SurfaceSpiderNumberOfArmsParameter(IntegerParameter):
    """A parameter representing the number of arms in a spider aperture."""

    _name = "Spider Aperture Number of Arms"

    _static_cell_proxy_name = "owner.TheSettings.__implementation__"
    _static_cell_proxy_attr = "NumberOfArms"

    def __init__(self, *args, **kwargs):
        """Initialize the aperture parameter."""
        kwargs["cell"] = "<Integer>"
        super().__init__(*args, **kwargs)

    def _static_cell_proxy_setter(self, value):
        AperData = self.owner.owner.TheRow.ApertureData
        SettingsObj = AperData.CurrentTypeSettings.__implementation__
        setattr(SettingsObj, self._static_cell_proxy_attr, value)  # pyright: ignore[reportArgumentType]
        if not AperData.ChangeApertureTypeSettings(SettingsObj):
            raise RuntimeError(
                f"Failed to set '{self.name}' to {value}. The underlying ChangeApertureTypeSettings "
                "call did not succeed."
            )


class SurfaceUserDefinedApertureScaleParameter(DimensionlessFloatParameter):
    """A parameter representing the scale of a user-defined aperture."""

    _name = "User Defined Aperture Scale"

    _static_cell_proxy_name = "owner.TheSettings.__implementation__"
    _static_cell_proxy_attr = "UDASCale"

    def __init__(self, *args, **kwargs):
        """Initialize the aperture parameter."""
        kwargs["cell"] = "<Double>"
        super().__init__(*args, **kwargs)

    def _static_cell_proxy_setter(self, value):
        AperData = self.owner.owner.TheRow.ApertureData
        SettingsObj = AperData.CurrentTypeSettings.__implementation__
        setattr(SettingsObj, self._static_cell_proxy_attr, value)  # pyright: ignore[reportArgumentType]
        if not AperData.ChangeApertureTypeSettings(SettingsObj):
            raise RuntimeError(
                f"Failed to set '{self.name}' to {value}. The underlying ChangeApertureTypeSettings "
                "call did not succeed."
            )
