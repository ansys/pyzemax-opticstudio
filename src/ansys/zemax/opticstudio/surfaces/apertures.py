# pyright: reportAttributeAccessIssue=false

"""Sequential surface apertures."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, overload

from .. import Quantity
from .._typing import TypeVar
from ..enums.apertures import SurfaceApertureType
from ..model_dep_base import OpticalModelDependentBase, OpticalModelDependentData
from ..parameter.apertures import (
    SurfaceApertureDecenterXParameter,
    SurfaceApertureDecenterYParameter,
    SurfaceCircularApertureMaxRadiusParameter,
    SurfaceCircularApertureMinRadiusParameter,
    SurfaceCircularObscurationMaxRadiusParameter,
    SurfaceCircularObscurationMinRadiusParameter,
    SurfaceEllipticalApertureHalfWidthXParameter,
    SurfaceEllipticalApertureHalfWidthYParameter,
    SurfaceEllipticalObscurationHalfWidthXParameter,
    SurfaceEllipticalObscurationHalfWidthYParameter,
    SurfaceRectangularApertureHalfWidthXParameter,
    SurfaceRectangularApertureHalfWidthYParameter,
    SurfaceRectangularObscurationHalfWidthXParameter,
    SurfaceRectangularObscurationHalfWidthYParameter,
)
from ..parameter.base import _ParameterInfo
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import classproperty
from ..utilities.units import lens_quantity

if TYPE_CHECKING:
    from .surface import Surface


@dataclass(frozen=True)
class SurfaceApertureData(OpticalModelDependentData):
    """Data class representing the frozen aperture data for a surface."""

    _aper_type: ClassVar[SurfaceApertureType]

    @classproperty
    def aperture_type(cls) -> SurfaceApertureType:
        """The type of aperture."""
        return cls._aper_type

    @property
    def description(self) -> str:
        """A brief, one-liner description of the aperture data."""
        return f"{self.aperture_type.name} Data"


T_AperData = TypeVar("T_AperData", bound=SurfaceApertureData)


class BaseApertureSettings(OpticalModelDependentBase[T_AperData, "Surface"]):
    """Base class for aperture settings."""

    data_class_type = SurfaceApertureData

    @property
    def aperture_type(self) -> SurfaceApertureType | None:
        """The type of aperture."""
        at = int(self.TheSettings.Type)
        if at == 0:
            return None
        return SurfaceApertureType(at)

    @property
    def is_read_only(self) -> bool:
        """Whether the aperture settings are read-only."""
        return bool(self.TheSettings.IsReadOnly)

    @property
    def TheSettings(self):
        """The settings for the current aperture type."""
        return self.owner.TheLDERow.ApertureData.CurrentTypeSettings

    # fmt: off
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.FloatingAperture, "FloatingAperture"]) -> "FloatingApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.CircularAperture, "CircularAperture"]) -> "CircularApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.CircularObscuration, "CircularObscuration"]) -> "CircularObscurationSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.EllipticalAperture, "EllipticalAperture"]) -> "EllipticalApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.EllipticalObscuration, "EllipticalObscuration"]) -> "EllipticalObscurationSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.RectangularAperture, "RectangularAperture"]) -> "RectangularApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.RectangularObscuration, "RectangularObscuration"]) -> "RectangularObscurationSettings": ... # noqa: E501
    # fmt: on

    def infer_as(self, aper_type: SurfaceApertureType | str):  # pyright: ignore[reportInconsistentOverload]
        return self


@dataclass(frozen=True)
class FloatingApertureData(SurfaceApertureData):
    """Data class representing the frozen aperture data for a floating aperture."""

    _aper_type = SurfaceApertureType.FloatingAperture


class FloatingApertureSettings(BaseApertureSettings[FloatingApertureData]):
    """Aperture settings for a floating aperture, which does not support decentering."""

    data_class_type = FloatingApertureData


@dataclass(init=False, frozen=True)
class DecenterableApertureData(SurfaceApertureData):
    """Data class representing the frozen aperture data for an aperture that supports decentering."""

    decenter_x: RealQuantityTy = Quantity(0.0, "mm")
    decenter_y: RealQuantityTy = Quantity(0.0, "mm")

    def __init__(
        self,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the decenterable aperture data."""
        object.__setattr__(self, "decenter_x", lens_quantity(decenter_x))
        object.__setattr__(self, "decenter_y", lens_quantity(decenter_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the decenterable aperture data."""
        dx = self.format_value("decenter_x", spec=".3f")
        dy = self.format_value("decenter_y", spec=".3f")
        return super().description + f": (dx, dy) = ({dx}, {dy})"


T_DecAperData = TypeVar("T_DecAperData", bound=DecenterableApertureData, default=DecenterableApertureData)


class DecenterableApertureSettings(BaseApertureSettings[T_DecAperData]):
    """Aperture settings for aperture types that support decentering."""

    data_class_type = DecenterableApertureData

    _param_metadata = {
        **BaseApertureSettings._param_metadata,
        "decenter_x": _ParameterInfo(SurfaceApertureDecenterXParameter),
        "decenter_y": _ParameterInfo(SurfaceApertureDecenterYParameter),
    }

    @property
    def decenter_x(self) -> SurfaceApertureDecenterXParameter:
        """The x decenter value for the aperture."""
        return self._decenter_x

    @decenter_x.setter
    def decenter_x(self, value: ConvertableToRealScalarQuantityTy):
        self._decenter_x.value = value

    @property
    def decenter_y(self) -> SurfaceApertureDecenterYParameter:
        """The y decenter value for the aperture."""
        return self._decenter_y

    @decenter_y.setter
    def decenter_y(self, value: ConvertableToRealScalarQuantityTy):
        self._decenter_y.value = value


@dataclass(init=False, frozen=True)
class CircularApertureData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a circular aperture."""

    _aper_type = SurfaceApertureType.CircularAperture

    min_radius: RealQuantityTy = Quantity(0.0, "mm")
    max_radius: RealQuantityTy = Quantity(0.0, "mm")

    def __init__(
        self,
        min_radius: ConvertableToRealScalarQuantityTy = 0.0,
        max_radius: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the circular aperture data."""
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "min_radius", lens_quantity(min_radius))
        object.__setattr__(self, "max_radius", lens_quantity(max_radius))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the circular aperture data."""
        min_r = self.format_value("min_radius", spec=".3f")
        max_r = self.format_value("max_radius", spec=".3f")
        return super().description + f", (rmin, rmax) = ({min_r}, {max_r})"


class CircularApertureSettings(DecenterableApertureSettings[CircularApertureData]):
    """Aperture settings for a circular aperture."""

    data_class_type = CircularApertureData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "min_radius": _ParameterInfo(SurfaceCircularApertureMinRadiusParameter),
        "max_radius": _ParameterInfo(SurfaceCircularApertureMaxRadiusParameter),
    }

    @property
    def min_radius(self) -> SurfaceCircularApertureMinRadiusParameter:
        """The minimum radius for the circular aperture."""
        return self._min_radius

    @min_radius.setter
    def min_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._min_radius.value = value

    @property
    def max_radius(self) -> SurfaceCircularApertureMaxRadiusParameter:
        """The maximum radius for the circular aperture."""
        return self._max_radius

    @max_radius.setter
    def max_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._max_radius.value = value


@dataclass(init=False, frozen=True)
class CircularObscurationData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a circular obscuration."""

    _aper_type = SurfaceApertureType.CircularObscuration

    min_radius: RealQuantityTy = Quantity(0.0, "mm")
    max_radius: RealQuantityTy = Quantity(0.0, "mm")

    def __init__(
        self,
        min_radius: ConvertableToRealScalarQuantityTy = 0.0,
        max_radius: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the circular obscuration data."""
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "min_radius", lens_quantity(min_radius))
        object.__setattr__(self, "max_radius", lens_quantity(max_radius))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the circular obscuration data."""
        min_r = self.format_value("min_radius", spec=".3f")
        max_r = self.format_value("max_radius", spec=".3f")
        return super().description + f", (rmin, rmax) = ({min_r}, {max_r})"


class CircularObscurationSettings(DecenterableApertureSettings[CircularObscurationData]):
    """Aperture settings for a circular obscuration."""

    data_class_type = CircularObscurationData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "min_radius": _ParameterInfo(SurfaceCircularObscurationMinRadiusParameter),
        "max_radius": _ParameterInfo(SurfaceCircularObscurationMaxRadiusParameter),
    }

    @property
    def min_radius(self) -> SurfaceCircularObscurationMinRadiusParameter:
        """The minimum radius for the circular obscuration."""
        return self._min_radius

    @min_radius.setter
    def min_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._min_radius.value = value

    @property
    def max_radius(self) -> SurfaceCircularObscurationMaxRadiusParameter:
        """The maximum radius for the circular obscuration."""
        return self._max_radius

    @max_radius.setter
    def max_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._max_radius.value = value


@dataclass(init=False, frozen=True)
class EllipticalApertureData(DecenterableApertureData):
    """Data class representing the frozen aperture data for an elliptical aperture."""

    _aper_type = SurfaceApertureType.EllipticalAperture

    half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    half_width_y: RealQuantityTy = Quantity(0.0, "mm")

    def __init__(
        self,
        half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the elliptical aperture data."""
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the elliptical aperture data."""
        half_w_x = self.format_value("half_width_x", spec=".3f")
        half_w_y = self.format_value("half_width_y", spec=".3f")
        return super().description + f", (hw_x, hw_y) = ({half_w_x}, {half_w_y})"


class EllipticalApertureSettings(DecenterableApertureSettings[EllipticalApertureData]):
    """Aperture settings for an elliptical aperture."""

    data_class_type = EllipticalApertureData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "half_width_x": _ParameterInfo(SurfaceEllipticalApertureHalfWidthXParameter),
        "half_width_y": _ParameterInfo(SurfaceEllipticalApertureHalfWidthYParameter),
    }

    @property
    def half_width_x(self) -> SurfaceEllipticalApertureHalfWidthXParameter:
        """The half-width in x for the elliptical aperture."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> SurfaceEllipticalApertureHalfWidthYParameter:
        """The half-width in y for the elliptical aperture."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value


@dataclass(init=False, frozen=True)
class EllipticalObscurationData(DecenterableApertureData):
    """Data class representing the frozen aperture data for an elliptical obscuration."""

    _aper_type = SurfaceApertureType.EllipticalObscuration

    half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    half_width_y: RealQuantityTy = Quantity(0.0, "mm")

    def __init__(
        self,
        half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the elliptical obscuration data."""
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the elliptical obscuration data."""
        half_w_x = self.format_value("half_width_x", spec=".3f")
        half_w_y = self.format_value("half_width_y", spec=".3f")
        return super().description + f", (hw_x, hw_y) = ({half_w_x}, {half_w_y})"


class EllipticalObscurationSettings(DecenterableApertureSettings[EllipticalObscurationData]):
    """Aperture settings for an elliptical obscuration."""

    data_class_type = EllipticalObscurationData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "half_width_x": _ParameterInfo(SurfaceEllipticalObscurationHalfWidthXParameter),
        "half_width_y": _ParameterInfo(SurfaceEllipticalObscurationHalfWidthYParameter),
    }

    @property
    def half_width_x(self) -> SurfaceEllipticalObscurationHalfWidthXParameter:
        """The half-width in x for the elliptical obscuration."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> SurfaceEllipticalObscurationHalfWidthYParameter:
        """The half-width in y for the elliptical obscuration."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value


@dataclass(init=False, frozen=True)
class RectangularApertureData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a rectangular aperture."""

    _aper_type = SurfaceApertureType.RectangularAperture

    half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    half_width_y: RealQuantityTy = Quantity(0.0, "mm")

    def __init__(
        self,
        half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the rectangular aperture data."""
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the rectangular aperture data."""
        half_w_x = self.format_value("half_width_x", spec=".3f")
        half_w_y = self.format_value("half_width_y", spec=".3f")
        return super().description + f", (hw_x, hw_y) = ({half_w_x}, {half_w_y})"


class RectangularApertureSettings(DecenterableApertureSettings[RectangularApertureData]):
    """Aperture settings for a rectangular aperture."""

    data_class_type = RectangularApertureData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "half_width_x": _ParameterInfo(SurfaceRectangularApertureHalfWidthXParameter),
        "half_width_y": _ParameterInfo(SurfaceRectangularApertureHalfWidthYParameter),
    }

    @property
    def half_width_x(self) -> SurfaceRectangularApertureHalfWidthXParameter:
        """The half-width in x for the rectangular aperture."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> SurfaceRectangularApertureHalfWidthYParameter:
        """The half-width in y for the rectangular aperture."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value


@dataclass(init=False, frozen=True)
class RectangularObscurationData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a rectangular obscuration."""

    _aper_type = SurfaceApertureType.RectangularObscuration

    half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    half_width_y: RealQuantityTy = Quantity(0.0, "mm")

    def __init__(
        self,
        half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the rectangular obscuration data."""
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the rectangular obscuration data."""
        half_w_x = self.format_value("half_width_x", spec=".3f")
        half_w_y = self.format_value("half_width_y", spec=".3f")
        return super().description + f", (hw_x, hw_y) = ({half_w_x}, {half_w_y})"


class RectangularObscurationSettings(DecenterableApertureSettings[RectangularObscurationData]):
    """Aperture settings for a rectangular obscuration."""

    data_class_type = RectangularObscurationData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "half_width_x": _ParameterInfo(SurfaceRectangularObscurationHalfWidthXParameter),
        "half_width_y": _ParameterInfo(SurfaceRectangularObscurationHalfWidthYParameter),
    }

    @property
    def half_width_x(self) -> SurfaceRectangularObscurationHalfWidthXParameter:
        """The half-width in x for the rectangular obscuration."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> SurfaceRectangularObscurationHalfWidthYParameter:
        """The half-width in y for the rectangular obscuration."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value


def _wrap_aperture_settings(owner: "Surface"):
    match owner.aperture_type:
        case None:
            return None
        case SurfaceApertureType.FloatingAperture:
            return FloatingApertureSettings(owner)
        case SurfaceApertureType.CircularAperture:
            return CircularApertureSettings(owner)
        case SurfaceApertureType.CircularObscuration:
            return CircularObscurationSettings(owner)
        case SurfaceApertureType.EllipticalAperture:
            return EllipticalApertureSettings(owner)
        case SurfaceApertureType.EllipticalObscuration:
            return EllipticalObscurationSettings(owner)
        case SurfaceApertureType.RectangularAperture:
            return RectangularApertureSettings(owner)
        case SurfaceApertureType.RectangularObscuration:
            return RectangularObscurationSettings(owner)
        case _:
            raise NotImplementedError(f"Unsupported aperture type: {owner.aperture_type}")
