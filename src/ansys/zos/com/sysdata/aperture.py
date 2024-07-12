"""System explorer aperture data classes."""

from ..enums.apertures import ApodizationType, SystemApertureType


class SystemAperture:
    """A wrapper around the system explorer aperture data."""

    def __init__(self, TheAperture):
        """Construct the system aperture data wrapper."""
        self.__TheAperture = TheAperture

    # TODO (sjr) Implement handling of the GCRS property of ISDApertureData, needs more thought

    # TODO (sjr) Implement handling of the various flags of ISDApertureData

    @property
    def aper_type(self) -> SystemApertureType:
        """Get and set the system aperture type definition."""
        return SystemApertureType(int(self.TheAperture.ApertureType))

    @aper_type.setter
    def aper_type(self, value: SystemApertureType | str):
        from .. import _SESSION

        if isinstance(value, str):
            value = getattr(SystemApertureType, value)

        self.TheAperture.ApertureType = _SESSION.ZOSAPI.SystemData.ZemaxApertureType(value.value)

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
    def apodization_type(self, value: ApodizationType | str):
        from .. import _SESSION

        if isinstance(value, str):
            value = getattr(ApodizationType, value)

        self.TheAperture.ApodizationType = _SESSION.ZOSAPI.SystemData.ZemaxApodizationType(
            value.value
        )

    @property
    def sdia_margin(self) -> float:
        """Get and set the semi-diameter margin value."""
        return float(self.TheAperture.SemiDiameterMargin)

    @sdia_margin.setter
    def sdia_margin(self, value: float):
        self.TheAperture.SemiDiameterMargin = float(value)

    @property
    def sdia_margin_pct(self) -> float:
        """Get and set the semi-diameter margin percent value."""
        return float(self.TheAperture.SemiDiameterMarginPct)

    @sdia_margin_pct.setter
    def sdia_margin_pct(self, value: float):
        self.TheAperture.SemiDiameterMarginPct = float(value)

    # TODO (sjr) Will probably change this to a pint.Quantity again when units support added
    @property
    def value(self) -> float:
        """Get and set the system aperture value."""
        return float(self.TheAperture.ApertureValue)

    @value.setter
    def value(self, value: float):
        self.TheAperture.ApertureValue = float(value)

    @property
    def TheAperture(self):
        """A reference to the underlying aperture data object.

        Type: ``ZOSAPI.SystemData.ISDApertureData``
        """
        return self.__TheAperture
