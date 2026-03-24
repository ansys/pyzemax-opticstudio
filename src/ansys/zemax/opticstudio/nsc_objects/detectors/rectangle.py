"""Detector rectangle NSC object."""

import abc
from dataclasses import dataclass
import logging
import numbers

from ... import Quantity
from ..._typing import TypeVar
from ...enums import NscObjectType
from ...enums.detectors import (
    _TY_MIRRORING_MODE,
    _TY_POLARIZATION_MODE,
)
from ...enums.detectors import DetectorMirroringMode as MirrMode
from ...enums.detectors import DetectorPolarizationMode as PolMode
from ...parameter.base import _ParameterInfo
from ...parameter.coord import MaxTransverseAngleParameter, MinTransverseAngleParameter
from ...parameter.detectors import NumPixelsParameter
from ...parameter.sdia import HalfWidthParameter
from ...parameter.validation import _BoundsValidator
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.strings import quoted
from ...utilities.units import lens_quantity, to_quantity
from .base import DetectorObject, DetectorObjectData

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class BaseDetectorRectangleObjectData(DetectorObjectData):
    """Data associated with a non-sequential flat detector rectangle."""

    x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    num_x_pixels: int = 0
    num_y_pixels: int = 0
    min_x_angle: RealQuantityTy = Quantity(0.0, "degrees")
    max_x_angle: RealQuantityTy = Quantity(0.0, "degrees")
    min_y_angle: RealQuantityTy = Quantity(0.0, "degrees")
    max_y_angle: RealQuantityTy = Quantity(0.0, "degrees")
    polarization: PolMode = PolMode.IGNORE
    mirroring: MirrMode = MirrMode.OFF
    mirroring_conserve_energy: bool = True
    front_only: bool = False

    _name_formatter = {
        **DetectorObjectData._name_formatter,
        "num_x_pixels": "Number of X Pixels",
        "num_y_pixels": "Number of Y Pixels",
    }

    _value_formatter = {
        **DetectorObjectData._value_formatter,
        "polarization": lambda v: quoted(v.name.lower()),
        "mirroring": lambda v: quoted(v.name.lower()),
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        x_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        y_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        num_x_pixels: int = 1,
        num_y_pixels: int = 1,
        min_x_angle: ConvertableToRealScalarQuantityTy = -90.0,
        max_x_angle: ConvertableToRealScalarQuantityTy = 90.0,
        min_y_angle: ConvertableToRealScalarQuantityTy = -90.0,
        max_y_angle: ConvertableToRealScalarQuantityTy = 90.0,
        polarization: PolMode | _TY_POLARIZATION_MODE = PolMode.IGNORE,
        mirroring: MirrMode | _TY_MIRRORING_MODE = MirrMode.OFF,
        mirroring_conserve_energy: bool = True,
        front_only: bool = False,
    ):
        """Construct the detector rectangle data."""
        super().__init__(material=material, x=x, y=y, z=z, tx=tx, ty=ty, tz=tz)

        if not isinstance(num_x_pixels, numbers.Integral) or num_x_pixels <= 0:
            raise ValueError("num_x_pixels must be a positive integer")
        if not isinstance(num_y_pixels, numbers.Integral) or num_y_pixels <= 0:
            raise ValueError("num_y_pixels must be a positive integer")

        object.__setattr__(self, "x_half_width", lens_quantity(x_half_width))
        object.__setattr__(self, "y_half_width", lens_quantity(y_half_width))
        object.__setattr__(self, "num_x_pixels", num_x_pixels)
        object.__setattr__(self, "num_y_pixels", num_y_pixels)
        object.__setattr__(self, "min_x_angle", to_quantity(min_x_angle, "degrees"))
        object.__setattr__(self, "max_x_angle", to_quantity(max_x_angle, "degrees"))
        object.__setattr__(self, "min_y_angle", to_quantity(min_y_angle, "degrees"))
        object.__setattr__(self, "max_y_angle", to_quantity(max_y_angle, "degrees"))
        object.__setattr__(
            self,
            "polarization",
            PolMode.from_string(polarization) if isinstance(polarization, str) else polarization,
        )
        object.__setattr__(
            self,
            "mirroring",
            MirrMode.from_string(mirroring) if isinstance(mirroring, str) else mirroring,
        )
        object.__setattr__(self, "mirroring_conserve_energy", mirroring_conserve_energy)
        object.__setattr__(self, "front_only", front_only)


T_DetRectObjData = TypeVar(
    "T_DetRectObjData", bound=BaseDetectorRectangleObjectData, covariant=True, default=BaseDetectorRectangleObjectData
)


class BaseDetectorRectangleObject(DetectorObject[T_DetRectObjData], abc.ABC):
    """Base non-sequential detector rectangle object."""

    data_class_type = BaseDetectorRectangleObjectData

    _param_metadata = {
        **DetectorObject._param_metadata,
        "x_half_width": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "y_half_width": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
        "num_x_pixels": _ParameterInfo(NumPixelsParameter, "TheData.NumberXPixelsCell", axis="x"),
        "num_y_pixels": _ParameterInfo(NumPixelsParameter, "TheData.NumberYPixelsCell", axis="y"),
        "min_x_angle": _ParameterInfo(
            MinTransverseAngleParameter,
            "TheData.XAngleMinCell",
            axis="x",
            validator=_BoundsValidator(vmin=-90, vmax=90 - 1e-13),
        ),
        "max_x_angle": _ParameterInfo(
            MaxTransverseAngleParameter,
            "TheData.XAngleMaxCell",
            axis="x",
            validator=_BoundsValidator(vmin=-90 + 1e-13, vmax=90),
        ),
        "min_y_angle": _ParameterInfo(
            MinTransverseAngleParameter,
            "TheData.YAngleMinCell",
            axis="y",
            validator=_BoundsValidator(vmin=-90, vmax=90 - 1e-13),
        ),
        "max_y_angle": _ParameterInfo(
            MaxTransverseAngleParameter,
            "TheData.YAngleMaxCell",
            axis="y",
            validator=_BoundsValidator(vmin=-90 + 1e-13, vmax=90),
        ),
    }

    @property
    def front_only(self) -> bool:
        """Whether the detector only detects rays from the front side."""
        return int(self.TheData.FrontOnly) == 1

    @front_only.setter
    def front_only(self, value: bool):
        self.TheData.FrontOnly = 1 if value else 0

    @property
    def min_x_angle(self) -> MinTransverseAngleParameter:
        """Minimum detection angle in the x direction.

        .. note::

            This only applies when detecting radiant intensity or radiance in angle space.
        """
        return self._min_x_angle

    @min_x_angle.setter
    def min_x_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._min_x_angle.value = value

    @property
    def max_x_angle(self) -> MaxTransverseAngleParameter:
        """Maximum detection angle in the x direction.

        .. note::

            This only applies when detecting radiant intensity or radiance in angle space.
        """
        return self._max_x_angle

    @max_x_angle.setter
    def max_x_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._max_x_angle.value = value

    @property
    def min_y_angle(self) -> MinTransverseAngleParameter:
        """Minimum detection angle in the y direction.

        .. note::

            This only applies when detecting radiant intensity or radiance in angle space.
        """
        return self._min_y_angle

    @min_y_angle.setter
    def min_y_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._min_y_angle.value = value

    @property
    def max_y_angle(self) -> MaxTransverseAngleParameter:
        """Maximum detection angle in the y direction.

        .. note::

            This only applies when detecting radiant intensity or radiance in angle space.
        """
        return self._max_y_angle

    @max_y_angle.setter
    def max_y_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._max_y_angle.value = value

    @property
    def num_x_pixels(self) -> NumPixelsParameter:
        """Number of pixels in the x direction."""
        return self._num_x_pixels

    @num_x_pixels.setter
    def num_x_pixels(self, value: int):
        self._num_x_pixels.value = value

    @property
    def num_y_pixels(self) -> NumPixelsParameter:
        """Number of pixels in the y direction."""
        return self._num_y_pixels

    @num_y_pixels.setter
    def num_y_pixels(self, value: int):
        self._num_y_pixels.value = value

    @property
    def mirroring(self) -> MirrMode:
        """Get or set detector mirroring mode."""
        flag = int(self.TheData.Mirroring)
        if flag > 3:
            flag -= 3
        if flag < 0:
            flag = 0
        return MirrMode(flag)

    @mirroring.setter
    def mirroring(self, value: MirrMode | _TY_MIRRORING_MODE):
        if isinstance(value, str):
            value = MirrMode.from_string(value)
        if not isinstance(value, MirrMode):
            raise TypeError("mirroring must be a DetectorMirroringMode or string alias")
        self.TheData.Mirroring = int(value.value)

    @property
    def mirroring_conserve_energy(self) -> bool:
        """Get or set detector mirroring conserve energy flag."""
        return int(self.TheData.Mirroring) <= 3

    @mirroring_conserve_energy.setter
    def mirroring_conserve_energy(self, value: bool):
        mirr_flag = int(self.TheData.Mirroring)
        if value:
            if mirr_flag > 3:
                mirr_flag -= 3
        else:
            if mirr_flag == 0:
                logger.warning(
                    "Mirroring is switched off, so attempting to disable "
                    "mirroring energy conservation has no effect."
                )
            elif mirr_flag <= 3:
                mirr_flag += 3
        self.TheData.Mirroring = mirr_flag

    @property
    def polarization(self) -> PolMode:
        """Get or set detector polarization mode.

        Returns an enum indicating how polarization is handled. Setting accepts
        either a DetectorPolarizationMode enum or a case-insensitive string with one of:
        - "ignore" (ignore polarization)
        - "x_with_phase", "y_with_phase", "z_with_phase"
        - "xy_no_phase", "xz_no_phase", "yz_no_phase"
        - "x_no_phase", "y_no_phase", "z_no_phase"
        """
        flag = int(self.TheData.Polarization)
        if flag < 0 or flag > 9:
            flag = 0
        return PolMode(flag)

    @polarization.setter
    def polarization(self, value: PolMode | _TY_POLARIZATION_MODE):
        if isinstance(value, str):
            value = PolMode.from_string(value)
        if not isinstance(value, PolMode):
            raise TypeError("polarization must be a DetectorPolarizationMode or string alias")
        self.TheData.Polarization = int(value.value)

    @property
    def nx(self) -> int:
        """Get the number of pixels in the x direction.

        .. note::

            This is an alias for :attr:`num_x_pixels.value`.
        """
        return self.num_x_pixels.value

    @property
    def ny(self) -> int:
        """Get the number of pixels in the y direction.

        .. note::

            This is an alias for :attr:`num_y_pixels.value`.
        """
        return self.num_y_pixels.value

    @property
    def dx(self) -> RealQuantityTy:
        """Get the pixel size in the x direction."""
        return (2 * self.x_half_width.value) / self.nx

    @property
    def dy(self) -> RealQuantityTy:
        """Get the pixel size in the y direction."""
        return (2 * self.y_half_width.value) / self.ny

    @property
    def shape(self) -> tuple[int, int]:
        """Get the detector resolution as (num_x_pixels, num_y_pixels)."""
        return self.nx, self.ny

    @property
    def x_half_width(self) -> HalfWidthParameter:
        """Half width in the x direction."""
        return self._x_half_width

    @x_half_width.setter
    def x_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._x_half_width.value = value

    @property
    def y_half_width(self) -> HalfWidthParameter:
        """Half width in the y direction."""
        return self._y_half_width

    @y_half_width.setter
    def y_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._y_half_width.value = value


@dataclass(init=False, frozen=True)
class DetectorRectangleObjectData(BaseDetectorRectangleObjectData):
    """Data associated with a non-sequential detector rectangle object."""

    _obj_type = NscObjectType.DetectorRectangle


class DetectorRectangleObject(BaseDetectorRectangleObject[DetectorRectangleObjectData]):
    """Base non-sequential detector rectangle object."""

    data_class_type = DetectorRectangleObjectData

    _api_data_name = "IObjectDetectorRectangle"


@dataclass(init=False, frozen=True)
class DetectorColorObjectData(BaseDetectorRectangleObjectData):
    """Data associated with a non-sequential detector color object."""

    _obj_type = NscObjectType.DetectorColor


class DetectorColorObject(BaseDetectorRectangleObject[DetectorColorObjectData]):
    """Base non-sequential detector color object."""

    data_class_type = DetectorColorObjectData

    _api_data_name = "IObjectDetectorColor"
