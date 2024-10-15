"""Standard lens non-sequential object types."""

from dataclasses import dataclass
import math

from .. import Quantity
from ..enums import NscObjectType
from ..parameter.radius import ConicParameter, CurvatureParameter, RadiusOfCurvParameter
from ..parameter.sdia import ClearSDIAParameter, MechSDIAParameter
from ..parameter.thickness import ThicknessParameter
from ..utilities.math import curv_from_radius, radius_from_curv
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity
from .nscobj import NscObject, NscObjectData


@dataclass(init=False, frozen=True)
class StandardSurfaceObjectData(NscObjectData):
    """Data associated with a standard surface non-sequential object."""

    conic: Quantity = Quantity(0.0)
    curv: Quantity = Quantity(0.0, "1/mm")
    min_aper: Quantity = Quantity(0.0, "mm")
    max_aper: Quantity = Quantity(0.0, "mm")
    radius: Quantity = Quantity(math.inf, "mm")

    _obj_type = NscObjectType.StandardSurface

    def __init__(
        self,
        material: str = "",
        x: Quantity | float | str = 0,
        y: Quantity | float | str = 0,
        z: Quantity | float | str = 0,
        tx: Quantity | float | str = 0,
        ty: Quantity | float | str = 0,
        tz: Quantity | float | str = 0,
        conic: Quantity | float = 0.0,
        curv: Quantity | float | str = 0.0,
        min_aper: Quantity | float | str = 0.0,
        max_aper: Quantity | float | str = 0.0,
        radius: Quantity | float | str = math.inf,
    ):
        """Construct the surface data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        curv = to_quantity(curv, 1 / get_lens_units())
        radius = lens_quantity(radius)

        if curv.m != 0 and not math.isinf(radius.m):
            raise ValueError("Cannot specify both curv and radius arguments!")
        using_curv = curv.m != 0

        object.__setattr__(self, "conic", dimensionless_quantity(conic))
        object.__setattr__(self, "curv", curv if using_curv else curv_from_radius(radius))
        object.__setattr__(self, "min_aper", lens_quantity(min_aper))
        object.__setattr__(self, "max_aper", lens_quantity(max_aper))
        object.__setattr__(self, "radius", radius if not using_curv else radius_from_curv(curv))

    def __str__(self) -> str:
        """Make a string representation of the surface data."""
        return (
            super().__str__()
            + f"""
    Radius     : {self.radius:~P}
    Curvature  : {self.curv:~P}
    Conic      : {self.conic:~P}
    Min. Aper. : {self.min_aper:~P}
    Max. Aper. : {self.max_aper:~P}"""
        )


class StandardSurfaceObject(NscObject):
    """A standard surface non-sequential object type."""

    data_class_type = StandardSurfaceObjectData

    def _init_params(self):
        from .. import _SESSION

        super()._init_params()

        Data = _SESSION.zos.ZOSAPI.Editors.NCE.IObjectStandardSurface(self.TheNCERow.ObjectData)
        self.__conic = ConicParameter(self, Data.ConicCell)
        self.__radius = RadiusOfCurvParameter(self, Data.RadiusCell)
        self.__curvature = CurvatureParameter(self, Data.RadiusCell)
        # TODO (sjr) Make aperture parameter class and use here for min, max aper

    @property
    def conic(self) -> ConicParameter:
        """Conic constant value."""
        return self.__conic

    @conic.setter
    def conic(self, value: float | Quantity):
        self.__conic.value = value

    @property
    def curv(self) -> CurvatureParameter:
        """Curvature (reciprocal of radius of curvature) of the standard surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            NCE corresponding to curvature. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.StandardSurfaceObject.radius`
            (i.e., the radius cell). The :attr:`.CurvatureParameter.value` property will
            apply the reciprocal to the value of the underlying cell to get / set the radius
            from the curvature.

            In short, this parameter exists as a convenient way for you to work with
            curvatures instead of radius of curvatures if you so desire.
        """
        return self.__curvature

    @curv.setter
    def curv(self, value: float | Quantity | str):
        self.__curvature.value = value

    @property
    def is_flat(self):
        """Whether the surface is flat (i.e., has infinite-valued radius)."""
        return not self.radius.is_enabled or math.isinf(self.radius)

    @property
    def radius(self) -> RadiusOfCurvParameter:
        """Radius of curvature of the surface."""
        return self.__radius

    @radius.setter
    def radius(self, value: float | Quantity | str):
        self.__radius.value = value

    def flatten(self):
        """Flatten the surface, setting the :attr:`.StandardSurfaceObject.radius` to infinite."""
        self.radius = math.inf


@dataclass(init=False, frozen=True)
class StandardLensObjectData(NscObjectData):
    """Data associated with a standard lens non-sequential object."""

    front_conic: Quantity = Quantity(0.0)
    front_curv: Quantity = Quantity(0.0, "1/mm")
    front_radius: Quantity = Quantity(math.inf, "mm")
    front_clear_sdia: Quantity = Quantity(0.0, "mm")
    front_mech_sdia: Quantity = Quantity(0.0, "mm")
    back_conic: Quantity = Quantity(0.0)
    back_curv: Quantity = Quantity(0.0, "1/mm")
    back_radius: Quantity = Quantity(math.inf, "mm")
    back_clear_sdia: Quantity = Quantity(0.0, "mm")
    back_mech_sdia: Quantity = Quantity(0.0, "mm")
    thickness: Quantity = Quantity(0.0, "mm")

    _obj_type = NscObjectType.StandardLens

    def __init__(
        self,
        material: str = "",
        x: Quantity | float | str = 0,
        y: Quantity | float | str = 0,
        z: Quantity | float | str = 0,
        tx: Quantity | float | str = 0,
        ty: Quantity | float | str = 0,
        tz: Quantity | float | str = 0,
        front_conic: Quantity | float = 0.0,
        front_curv: Quantity | float | str = 0.0,
        front_radius: Quantity | float | str = math.inf,
        front_clear_sdia: Quantity | float | str = 0.0,
        front_mech_sdia: Quantity | float | str = 0.0,
        back_conic: Quantity | float = 0.0,
        back_curv: Quantity | float | str = 0.0,
        back_radius: Quantity | float | str = math.inf,
        back_clear_sdia: Quantity | float | str = 0.0,
        back_mech_sdia: Quantity | float | str = 0.0,
        thickness: Quantity | float | str = 0.0,
    ):
        """Construct the standard lens data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        front_curv = to_quantity(front_curv, 1 / get_lens_units())
        front_radius = lens_quantity(front_radius)

        if front_curv.m != 0 and not math.isinf(front_radius.m):
            raise ValueError("Cannot specify both curv1 and radius1 arguments!")
        using_curv1 = front_curv.m != 0

        back_curv = to_quantity(back_curv, 1 / get_lens_units())
        back_radius = lens_quantity(back_radius)

        if back_curv.m != 0 and not math.isinf(back_radius.m):
            raise ValueError("Cannot specify both curv2 and radius2 arguments!")
        using_curv2 = back_curv.m != 0

        object.__setattr__(self, "front_clear_sdia", lens_quantity(front_clear_sdia))
        object.__setattr__(self, "front_conic", dimensionless_quantity(front_conic))
        object.__setattr__(
            self, "front_curv", front_curv if using_curv1 else curv_from_radius(front_radius)
        )
        object.__setattr__(
            self, "front_radius", front_radius if not using_curv1 else radius_from_curv(front_curv)
        )
        object.__setattr__(self, "front_mech_sdia", lens_quantity(front_mech_sdia))
        object.__setattr__(self, "back_clear_sdia", lens_quantity(back_clear_sdia))
        object.__setattr__(self, "back_conic", dimensionless_quantity(back_conic))
        object.__setattr__(
            self, "back_curv", back_curv if using_curv2 else curv_from_radius(back_radius)
        )
        object.__setattr__(
            self, "back_radius", back_radius if not using_curv2 else radius_from_curv(back_curv)
        )
        object.__setattr__(self, "back_mech_sdia", lens_quantity(back_mech_sdia))
        object.__setattr__(self, "thickness", lens_quantity(thickness))

    def __str__(self) -> str:
        """Make a string representation of the standard lens data."""
        return (
            super().__str__()
            + f"""
    Front Radius     : {self.front_radius:~P}
    Front Curvature  : {self.front_curv:~P}
    Front Conic      : {self.front_conic:~P}
    Front Clear SDIA : {self.front_clear_sdia:~P}
    Front Mech  SDIA : {self.front_mech_sdia:~P}
    Back  Radius     : {self.back_radius:~P}
    Back  Curvature  : {self.back_curv:~P}
    Back  Conic      : {self.back_conic:~P}
    Back  Clear SDIA : {self.back_clear_sdia:~P}
    Back  Mech  SDIA : {self.back_mech_sdia:~P}"""
        )


class StandardLensObject(NscObject):
    """A standard lens non-sequential object type."""

    data_class_type = StandardLensObjectData

    def _init_params(self):
        from .. import _SESSION

        super()._init_params()

        Data = _SESSION.zos.ZOSAPI.Editors.NCE.IObjectStandardLens(self.TheNCERow.ObjectData)
        self.__front_conic = ConicParameter(self, Data.Conic1Cell)
        self.__front_radius = RadiusOfCurvParameter(self, Data.Radius1Cell)
        self.__front_curvature = CurvatureParameter(self, Data.Radius1Cell)
        self.__front_clear_sdia = ClearSDIAParameter(self, Data.Clear1Cell)
        self.__front_mech_sdia = MechSDIAParameter(self, Data.Edge1Cell)
        self.__back_conic = ConicParameter(self, Data.Conic2Cell)
        self.__back_radius = RadiusOfCurvParameter(self, Data.Radius2Cell)
        self.__back_curvature = CurvatureParameter(self, Data.Radius2Cell)
        self.__back_clear_sdia = ClearSDIAParameter(self, Data.Clear2Cell)
        self.__back_mech_sdia = MechSDIAParameter(self, Data.Edge2Cell)
        self.__thickness = ThicknessParameter(self, Data.ThicknessCell)

    @property
    def front_clear_sdia(self) -> ClearSDIAParameter:
        """Clear semi-diameter of the front surface."""
        return self.__front_clear_sdia

    @front_clear_sdia.setter
    def front_clear_sdia(self, value: float | Quantity | str):
        self.__front_clear_sdia.value = value

    @property
    def back_clear_sdia(self) -> ClearSDIAParameter:
        """Clear semi-diameter of the back surface."""
        return self.__back_clear_sdia

    @back_clear_sdia.setter
    def back_clear_sdia(self, value: float | Quantity | str):
        self.__back_clear_sdia.value = value

    @property
    def front_mech_sdia(self) -> MechSDIAParameter:
        """Mechanical semi-diameter of the front surface."""
        return self.__front_mech_sdia

    @front_mech_sdia.setter
    def front_mech_sdia(self, value: float | Quantity | str):
        self.__front_mech_sdia.value = value

    @property
    def back_mech_sdia(self) -> MechSDIAParameter:
        """Mechanical semi-diameter of the back surface."""
        return self.__back_mech_sdia

    @back_mech_sdia.setter
    def back_mech_sdia(self, value: float | Quantity | str):
        self.__back_mech_sdia.value = value

    @property
    def front_conic(self) -> ConicParameter:
        """Conic constant value for the front surface."""
        return self.__front_conic

    @front_conic.setter
    def front_conic(self, value: float | Quantity):
        self.__front_conic.value = value

    @property
    def back_conic(self) -> ConicParameter:
        """Conic constant value for the back surface."""
        return self.__back_conic

    @back_conic.setter
    def back_conic(self, value: float | Quantity):
        self.__back_conic.value = value

    @property
    def front_curv(self) -> CurvatureParameter:
        """Curvature (reciprocal of radius of curvature) of the front surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            NCE corresponding to curvature. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.StandardSurfaceObject.front_radius`
            (i.e., the radius cell). The :attr:`.CurvatureParameter.value` property will
            apply the reciprocal to the value of the underlying cell to get / set the radius
            from the curvature.

            In short, this parameter exists as a convenient way for you to work with
            curvatures instead of radius of curvatures if you so desire.
        """
        return self.__front_curvature

    @front_curv.setter
    def front_curv(self, value: float | Quantity | str):
        self.__front_curvature.value = value

    @property
    def back_curv(self) -> CurvatureParameter:
        """Curvature (reciprocal of radius of curvature) of the back surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            NCE corresponding to curvature. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.StandardSurfaceObject.back_radius`
            (i.e., the radius cell). The :attr:`.CurvatureParameter.value` property will
            apply the reciprocal to the value of the underlying cell to get / set the radius
            from the curvature.

            In short, this parameter exists as a convenient way for you to work with
            curvatures instead of radius of curvatures if you so desire.
        """
        return self.__back_curvature

    @back_curv.setter
    def back_curv(self, value: float | Quantity | str):
        self.__back_curvature.value = value

    @property
    def is_front_flat(self):
        """Whether the front surface is flat."""
        return not self.front_radius.is_enabled or math.isinf(self.front_radius)

    @property
    def is_back_flat(self):
        """Whether the back surface is flat."""
        return not self.back_radius.is_enabled or math.isinf(self.back_radius)

    @property
    def is_flat(self):
        """Whether the surface is flat (i.e., both sides have infinite-valued radius)."""
        return self.is_front_flat and self.is_back_flat

    @property
    def front_radius(self) -> RadiusOfCurvParameter:
        """Radius of curvature of the front surface."""
        return self.__front_radius

    @front_radius.setter
    def front_radius(self, value: float | Quantity | str):
        self.__front_radius.value = value

    @property
    def back_radius(self) -> RadiusOfCurvParameter:
        """Radius of curvature of the back surface."""
        return self.__back_radius

    @back_radius.setter
    def back_radius(self, value: float | Quantity | str):
        self.__back_radius.value = value

    @property
    def thickness(self) -> ThicknessParameter:
        """Thickness of the surface."""
        return self.__thickness

    @thickness.setter
    def thickness(self, value: float | Quantity | str):
        self.__thickness.value = value

    def flatten_front(self):
        """Flatten the front surface."""
        self.front_radius = math.inf

    def flatten_back(self):
        """Flatten the back surface."""
        self.back_radius = math.inf

    def flatten(self):
        """Flatten both sides of the surface."""
        self.flatten_front()
        self.flatten_back()
