"""Sequential optical system wrapper class and associated logic."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
import math
from typing import TYPE_CHECKING, Literal, Optional, cast, overload

import numpy as np
import rich
from rich import box as _rich_Box
from rich.table import Table as _rich_Table
from rich.text import Text as _rich_Text

from .. import Quantity
from ..enums import SurfaceType
from ..enums.apertures import PupilApodizationType, SystemApertureType, _Ty_SystemApertureType
from ..enums.fields import FieldType
from ..env import logtrace
from ..parameter.base import NumericParameter, Parameter
from ..surfaces import Surface, SurfaceData
from ..surfaces.tools import get_surface_class, wrap_surface
from ..sysdata import SeqSystemData
from ..sysdata.field import Field
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayTy,
    RealMaybeArrayTy,
    RealQuantityTy,
)
from ..utilities.data import BaseFrozenData
from ..utilities.misc import timed_op
from ..utilities.net import get_zosapi_symbol, raise_if_disconnected
from ..utilities.plotting import auto_plot_output_2D_data, auto_process_figure, get_fig_ax
from ..utilities.strings import indent
from ..utilities.units import lens_quantity, to_quantity
from .base import OpticalSystem

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure
    from mpl_toolkits.mplot3d import Axes3D

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SeqFirstOrderData(BaseFrozenData):
    """First order data describing a sequential lens system."""

    efl: RealQuantityTy
    parax_wfnum: float
    real_wfnum: float
    parax_im_height: RealQuantityTy
    parax_magnif: float

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "efl": "Estimated Focal Length",
        "parax_wfnum": "Paraxial Working f#",
        "real_wfnum": "Real Working f#",
        "parax_im_height": "Paraxial Image Height",
        "parax_magnif": "Paraxial Magnification",
    }


@dataclass(frozen=True)
class SeqPupilData(BaseFrozenData):
    """Pupil data describing a sequential lens system."""

    aperture_type: SystemApertureType
    aperture_value: RealQuantityTy
    entrance_diameter: RealQuantityTy
    entrance_position: RealQuantityTy
    exit_diameter: RealQuantityTy
    exit_position: RealQuantityTy
    apodization_type: PupilApodizationType | None
    apodization_factor: float

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "entrance_diameter": "Entrance Pupil Diameter",
        "entrance_position": "Entrance Pupil Position",
        "exit_diameter": "Exit Pupil Diameter",
        "exit_position": "Exit Pupil Position",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "aperture_type": lambda v: v.name,
        "apodization_type": lambda v: v.name if v is not None else "None",
    }


class SeqSystem(OpticalSystem[Surface, SurfaceData, SeqSystemData]):
    """A sequential optical system.

    Surfaces can be accessed via dict-like lookup, specifying either an integer (for surface number) or
    a string (for an alias to the surface). The alias string for a surface can be set via the property
    :attr:`.Component.name` of any held surface. Some example patterns for getting surfaces follow:

    .. code:: python

        opsys: zmx.typing.SeqSystem = zos.primary_system

        opsys[3] # gets the 4th surface (index = 3)
        opsys["second lens back surf"] # gets a surface by possible Comment Cell string

        # Set an alias name for a surface, in this case the second surface in the system
        opsys[1].name = "first_lens"
        opsys["first_lens"] # now you can access this with the alias

        # Convenience properties also exist for accessing the key surfaces:
        opsys.object_surface # gets the OBJECT surface
        opsys.stop_surface   # gets the STOP surface
        opsys.image_surface  # gets the IMAGE surface

    This class supports iteration via generator expressions, such that looping over an instance of this
    class will yield each surface object in-turn (in the order in which they are defined in the underlying
    LDE). This then allows complex filtering and other related Pythonic patterns. For example, if you wanted
    a list of all non-flat surfaces which have positive radius of curvature you could simply do:

    .. code:: python

        conc_lenses = [surf for surf in zos.primary_system if surf.radius > 0 and not surf.is_flat]

    You can also combine with other functions such as sort, e.g. here we can easily get a list of
    all the surfaces representing gaps between lenses, sorted in order of ascending thickness:

    .. code:: python

        asc_gaps = sorted(
            filter(lambda surf: not surf.has_material, zos.primary_system),
            key=lambda surf: surf.thickness.value
        )
    """

    _reserved_comp_names = {
        "object": "object_surface",
        "stop": "stop_surface",
        "image": "image_surface",
    }

    def _init_data(self):
        self._sysdata = SeqSystemData(self.TheSystem.SystemData, self)
        self._refresh_all_containers()

    def _check_index(self, index: int) -> int:
        if index < 0 or index >= self.num_surfaces:
            raise ValueError(f"Index {index} is not in surface range [0, {self.num_surfaces})")

        return index

    def _refresh_container(self):
        super()._refresh_container()

        LDE = self.LDE
        for i in range(LDE.NumberOfSurfaces):
            LDERow = LDE.GetSurfaceAt(i)
            if LDERow is None:
                raise RuntimeError(f"Could not retrieve LDE Row number: {i}")

            self._append_component(wrap_surface(LDERow, self))

    def __str__(self) -> str:
        """Make a string representation of all surfaces in the system, in order."""
        return (
            super().__str__()
            + "\n\nFirst Order Data\n"
            + indent(str(self.first_order_data))
            + "\n\nPupil Data\n"
            + indent(str(self.pupil_data))
        )

    @property
    def analyses(self):
        """An interface to open and run sequential analyses on the optical system."""
        from ..analyses import SeqSystemAnalyses

        return SeqSystemAnalyses(self)

    @property
    def is_seq(self) -> Literal[True]:
        """Whether the system is in sequential mode."""
        return True

    @property
    def aperture_type(self) -> SystemApertureType:
        """Get and set the aperture type definition for this system.

        This is a short-hand for :attr:`.SystemAperture.aper_type`, which is
        accessed in long-form via ``opsys.system_data.aperture.aper_type``.
        """
        return self.system_data.aperture.aper_type

    @aperture_type.setter
    def aperture_type(self, value: SystemApertureType | _Ty_SystemApertureType):
        self.system_data.aperture.aper_type = value

    @property
    def aperture_value(self) -> RealQuantityTy:
        """Get and set the system aperture value for this system.

        This is a short-hand for :attr:`.SystemAperture.value`, which is
        accessed in long-form via ``opsys.system_data.aperture.value``.
        """
        return self.system_data.aperture.value

    @aperture_value.setter
    def aperture_value(self, value: ConvertableToRealScalarQuantityTy):
        self.system_data.aperture.value = value

    @property
    def field_type(self) -> FieldType:
        """Get and set the field type definition used by all fields in this system.

        This is a short-hand for :attr:`.SystemFields.field_type`, which is
        accessed in long-form via ``opsys.system_data.fields.field_type``.
        """
        return self.system_data.fields.field_type

    @field_type.setter
    def field_type(self, value: FieldType | str):
        self.system_data.fields.field_type = value

    @property
    def first_order_data(self) -> SeqFirstOrderData:
        """First order data associated with the system."""
        efl, pwfn, rwfn, pih, pm = self.LDE.GetFirstOrderData()
        return SeqFirstOrderData(
            efl=lens_quantity(float(efl), opsys=self),
            parax_wfnum=pwfn,
            real_wfnum=rwfn,
            parax_im_height=lens_quantity(float(pih), opsys=self),
            parax_magnif=pm,
        )

    @property
    def pupil_data(self) -> SeqPupilData:
        """Pupil data associated with the system."""
        (
            aperture_type,
            aperture_value,
            entrance_diameter,
            entrance_position,
            exit_diameter,
            exit_position,
            apodization_type,
            apodization_factor,
        ) = self.LDE.GetPupil()
        return SeqPupilData(
            aperture_type=SystemApertureType(int(aperture_type)),
            aperture_value=lens_quantity(float(aperture_value), opsys=self),
            entrance_diameter=lens_quantity(float(entrance_diameter), opsys=self),
            entrance_position=lens_quantity(float(entrance_position), opsys=self),
            exit_diameter=lens_quantity(float(exit_diameter), opsys=self),
            exit_position=lens_quantity(float(exit_position), opsys=self),
            apodization_type=(PupilApodizationType(int(apodization_type)) if int(apodization_type) != 0 else None),
            apodization_factor=apodization_factor,
        )

    @property
    def image_surface(self) -> Surface:
        """Get the Image surface."""
        return self[self.num_surfaces - 1]

    @property
    def front_surface(self) -> Surface:
        """Get the surface immediately after the Object surface."""
        return self[1]

    @property
    def last_surface(self) -> Surface:
        """Get the surface immediately before the Image surface."""
        return self[self.num_surfaces - 2]

    @property
    def num_surfaces(self) -> int:
        """Number of surfaces in the system."""
        return len(self)

    @property
    def object_surface(self) -> Surface:
        """Get the Object surface."""
        return self[0]

    @property
    def stop_surface(self) -> Surface:
        """Get the Stop surface."""
        return next(filter(lambda s: s.is_stop, self))

    @property
    def system_data(self) -> SeqSystemData:
        """Get the wrapped system explorer data."""
        return super().system_data

    @property
    def tools(self):
        """An interface to open and run sequential tools on the optical system."""
        from ..tools import SeqSystemTools

        return SeqSystemTools(self)

    @property
    @raise_if_disconnected
    def LDE(self):
        """The underlying Lens Data Editor object.

        Type: ``ZOSAPI.Editors.LDE.ILensDataEditor``
        """
        return self.TheSystem.LDE

    @staticmethod
    def _change_LDERow_type(LDERow, surf_type: SurfaceType):
        if surf_type.value != int(LDERow.Type):
            prev_type = SurfaceType(int(LDERow.Type))
            LDERow.ChangeType(LDERow.GetSurfaceTypeSettings(type(LDERow.Type)(surf_type.value)))
            logtrace(
                logger,
                "Changed surface type of LDERow number %d from %s -> %s",
                LDERow.SurfaceNumber,
                prev_type.name,
                surf_type.name,
            )

    def apodization(self, px: RealMaybeArrayTy, py: RealMaybeArrayTy) -> RealMaybeArrayTy:
        """Get the apodization factor(s) at the given normalized pupil coordinates.

        Parameters
        ----------
        px : float | :class:`numpy.ndarray`
            Normalized pupil x-coordinate(s) (in range [-1, 1]).

        py : float | :class:`numpy.ndarray`
            Normalized pupil y-coordinate(s) (in range [-1, 1]).

        Returns
        -------
        apod_factor : float | :class:`numpy.ndarray`
            The apodization factor(s) of ray(s) at the given pupil coordinates.
        """

        def _compute_apod(px_, py_):
            return float(self.LDE.GetApodization(float(px_), float(py_)))

        compute_apod = np.vectorize(_compute_apod)
        return compute_apod(px, py)

    def apodization_map(self, nx: int, ny: int) -> DoubleArrayTy:
        """Get a 2D map of apodization factors across the pupil.

        Parameters
        ----------
        nx : int
            Number of points in the x-direction.

        ny : int
            Number of points in the y-direction.

        Returns
        -------
        apod_map : :class:`numpy.ndarray`
            A 2D array of shape (nx, ny) containing the apodization factors across the pupil.
        """
        X, Y = np.mgrid[-1 : 1 : nx * 1j, -1 : 1 : ny * 1j]
        return cast(DoubleArrayTy, self.apodization(X, Y))

    def append(
        self,
        surf_type: SurfaceType | str | None = None,
        data: SurfaceData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> Surface:
        """Append a new surface at the end of the optical system.

        If neither `surf_type` nor `data` are specified, then the surface type of the added
        surface will default to a :class:`.Standard` surface.

        Parameters
        ----------
        surf_type : :class:`.SurfaceType` | str
            Optional type of surface to add. Use this alongside the relevant `kwargs` to
            add a specific surface.

        data : :class:`.SurfaceData`
            Optional surface specific data. Specifying this will change the added surface
            type to correspond to the type associated with the surface data. This is an
            alternative to giving `surf_type` and `kwargs`.

        key : str, optional
            Optional alias / key to assign to the surface.

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified `surf_type` for setting
            surface specific data for the added surface.

        Returns
        -------
        surface : :class:`.Surface`
            The surface which was added.

        Raises
        ------
        ex_v : ValueError
            If both `surf_type` and `data` are given as not-None arguments.

        ex_r : RuntimeError
            If the surface could not be added via the underlying ZOS-API.

        Examples
        --------
        Add a Standard surface with default values:

        .. code:: python

            surf = opsys.append()

            # giving a key will also automatically alias the new surface:
            opsys.append(key="S")
            surf = opsys["S"]

        Add a Standard surface with radius and thickness overridden:

        .. code:: python

            # 1. via kwargs:
            surf = opsys.append(radius=10, thickness=2.5)
            # 2. via Data object (can be more convenient as the <Type>Data classes
            #    implicitly "know" what fields the surface has, so will auto-complete):
            surf = opsys.append(data=zmx.surfaces.StandardData(radius=10, thickness=2.5))

            # can also specify appropriate units for any parameter:
            surf = opsys.append(radius="5.5 cm", thickness="1 in")

        Add a surface with the same data (a copy) of an existing surface:

        .. code:: python

            # here "S_front" is an alias to an existing surface in the system
            surf = opsys.append(data=opsys["S_front"].getdata())

        For all of the above, one can also easily modify the added surface after
        it has been appended to the system:

        .. code:: python

            surf = opsys.append()
            surf.radius = -33
            surf.conic = 0.1
        """
        if surf_type and data:
            raise ValueError("Cannot specify both 'surf_type' and 'data'!")

        if surf_type:
            if isinstance(surf_type, str):
                surf_type = SurfaceType[surf_type]
        else:
            surf_type = data.surf_type if data else SurfaceType.Standard
        surf_type.verify_version()

        LDERow = self.LDE.AddSurface()
        if LDERow is None:
            raise RuntimeError(f"Failed to add {surf_type.name} surface to system '{self.name}'")

        logtrace(logger, "Added LDERow object to system '%s'", self.name)
        self._change_LDERow_type(LDERow, surf_type)

        surf = wrap_surface(LDERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        logger.info("Added a new %s surface at the end of system '%s'", surf_type.name, self.name)
        return self._append_component(surf, key=key)

    def get_field(self, key: str | int | Callable[[Field], bool]) -> Field | None:
        """Get the :class:`.Field` object pointed to by key.

        Exactly equivalent to ``opsys.system_data.fields.get(key)``.

        Parameters
        ----------
        key : str | int | Callable[[Field], bool]
            The alias name, field number, or a unary predicate. If the latter is used, this
            function must take a single :class:`.Field` instance and return a bool - the
            result is such that the first field for which this predicate is true is returned.

        Returns
        -------
        field : :class:`.Field`
            The field object, or ``None`` if `key` was invalid.
        """
        return self.system_data.fields.get(key)

    def insert(
        self,
        index: int,
        surf_type: SurfaceType | str | None = None,
        data: SurfaceData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> Surface:
        """Insert a new surface at the specified index of the optical system.

        If neither `surf_type` nor `data` are specified, then the surface type of the inserted
        surface will default to a :class:`.Standard` surface.

        Parameters
        ----------
        index : int
            Surface number at which to insert the new surface.

        surf_type : :class:`.SurfaceType` | str
            Optional type of surface to add. Use this alongside the relevant `kwargs` to
            add a specific surface.

        data : :class:`.SurfaceData`
            Optional surface specific data. Specifying this will change the inserted surface
            type to correspond to the type associated with the surface data.

        key : str, optional
            Optional alias / key to assign to the surface.

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified `surf_type` for setting
            surface specific data for the added surface.

        Returns
        -------
        surface : :class:`.Surface`
            The surface which was inserted.

        Raises
        ------
        ex_v : ValueError
            If `index` is a number which is not in the expected range.

            If both `surf_type` and `data` are given as not-None arguments.

        ex_r : RuntimeError
            If the surface could not be inserted via the underlying ZOS-API.
        """
        self._check_index(index)

        if surf_type and data:
            raise ValueError("Cannot specify both 'surf_type' and 'data'!")

        if surf_type:
            if isinstance(surf_type, str):
                surf_type = SurfaceType[surf_type]
        else:
            surf_type = data.surf_type if data else SurfaceType.Standard
        surf_type.verify_version()

        LDERow = self.LDE.InsertNewSurfaceAt(index)
        if LDERow is None:
            raise RuntimeError(
                f"Failed to insert {surf_type.name} surface at index {index} of system '{self.name}'",
            )

        logtrace(
            logger,
            "Inserted LDERow object at index %d of system '%s'",
            index,
            self.name,
        )
        self._change_LDERow_type(LDERow, surf_type)

        surf = wrap_surface(LDERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        logger.info("Inserted a new %s surface at index %d of system '%s'", surf_type.name, index, self.name)
        return self._insert_component(surf, key=key)

    def make_focal(self, focal_length: ConvertableToRealScalarQuantityTy):
        """Scale the lens system to the desired focal length.

        Parameters
        ----------
        focal_length : :class:`pint.Quantity` | float | str
            The desired focal length.

        Raises
        ------
        ex_r : RuntimeError
            If the execution of the Make Focal tool failed.
        """
        fl_quantity = lens_quantity(focal_length, opsys=self)
        dur, status = timed_op(lambda: self.LDE.RunTool_MakeFocal(float(fl_quantity.m)))
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of Make Focal tool, on system '{self.name}', " f"failed with message: {status.Text}"
            )
        logger.info(f"System '{self.name}' scaled to focal length {fl_quantity:~P} in {dur:.3f~#P}")

    @overload
    def plot_apodization_map(  # pyright: ignore[reportOverlappingOverload]
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        nx: int = 129,
        ny: int = 129,
        plot_type: Literal["image", "contour", "contourf"] = "image",
        cmap: str | None = None,
        show: bool = True,
        **surface_kwargs,
    ) -> tuple["Figure", "Axes"]: ...

    @overload
    def plot_apodization_map(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        nx: int = 129,
        ny: int = 129,
        plot_type: Literal["surface"] = "surface",
        cmap: str | None = None,
        show: bool = True,
        **surface_kwargs,
    ) -> tuple["Figure", "Axes3D"]: ...

    @auto_process_figure()
    def plot_apodization_map(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        nx: int = 129,
        ny: int = 129,
        plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
        cmap: str | None = None,
        show: bool = True,
        **surface_kwargs,
    ):
        """Plot the apodization map for the system pupil.

        Parameters
        ----------
        fig : matplotlib.figure.Figure, optional
            Figure in which to plot the apodization map. If ``None``, a new figure will be created.

        header : str | bool, optional
            Header text to display above the plot. If ``True``, a default header will be used.
            If ``False``, no header will be displayed.

            Default: ``True``

        title : str | bool, optional
            Title for the plot. If ``True``, a default title will be used.
            If ``False``, no title will be displayed.

            Default: ``True``

        nx : int, optional
            Number of points in the x-direction.

            Default: 129

        ny : int, optional
            Number of points in the y-direction.

            Default: 129

        plot_type : Literal["image", "surface", "contour", "contourf"], optional
            Type of plot to create.

            Default: "image"

        cmap : str, optional
            Colormap to use for the plot.

            Default: None, which uses the default colormap for the plotting library.

        show : bool, optional
            Whether to display the figure immediately.

            Default: ``True``

        surface_kwargs : Keyword Arguments
            Additional keyword arguments to pass to the surface plotting function.

        Returns
        -------
        fig : matplotlib.figure.Figure
            The figure object containing the plot.

        ax : matplotlib.axes.Axes
            The axes object containing the plot.
        """
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        X, Y = np.mgrid[-1 : 1 : nx * 1j, -1 : 1 : ny * 1j]
        Z = self.apodization_map(nx, ny)
        extent = [-1, 1, -1, 1]
        ax, _ = auto_plot_output_2D_data(
            {
                "z": Z,
                "extent": extent,
                "mesh": (X, Y),
                "xmin": -1,
                "xmax": 1,
                "ymin": -1,
                "ymax": 1,
                "zlabel": "Apodization Factor",
            },
            ax,
            plot_type=plot_type,
            cmap=cmap,
            **surface_kwargs,
        )

        ax.set_xlabel("Normalized Pupil X Coordinate")
        ax.set_ylabel("Normalized Pupil Y Coordinate")

        if title == True:
            title = f"Apodization Map for System '{self.name}'"
        if title:
            ax.set_title(title)

        return fig, ax

    def remove(self, comp: Surface | str | int) -> SurfaceData:
        """Remove a surface from the system.

        .. hint::

            You can also use the ``del`` statement on the system to remove a surface. For
            example:

            .. code:: python

                del opsys[5]
                # is equivalent to
                opsys.remove(5)

                del opsys["rear"]
                # is equivalent to
                opsys.remove(opsys["rear"])

        Parameters
        ----------
        surface : :class:`.Surface` | str | int
            The surface, surface name, or number of the surface, to remove.

        Returns
        -------
        data : :class:`.SurfaceData`
            A copy of the data associated with the removed surface.

        Raises
        ------
        ex_v : ValueError
            If `surface` is a number which is not in the expected range.

        ex_r : RuntimeError
            If the surface could not be removed via the underlying ZOS-API.
        """
        surface = comp
        if isinstance(surface, Surface):
            surface = surface.number
        else:
            surface = self[surface].number

        index = self._check_index(surface)
        data = self._comps[index].getdata()

        if not self.LDE.RemoveSurfaceAt(surface):
            raise RuntimeError(f"Failed to remove surface number {surface} from system '{self.name}'")

        logger.info("Removed surface number %d (%s) from system '%s'", surface, data.description, self.name)
        return self._remove_component(surface, data)

    def transform_elements(
        self,
        first: Surface | str | int,
        last: Surface | str | int,
        order: Literal["decenter -> tilt", "tilt -> decenter"] = "decenter -> tilt",
        use_global_coords: bool = False,
        dec_x: ConvertableToRealScalarQuantityTy = 0,
        dec_y: ConvertableToRealScalarQuantityTy = 0,
        tilt_x: ConvertableToRealScalarQuantityTy = 0,
        tilt_y: ConvertableToRealScalarQuantityTy = 0,
        tilt_z: ConvertableToRealScalarQuantityTy = 0,
        pivot_x: ConvertableToRealScalarQuantityTy = 0,
        pivot_y: ConvertableToRealScalarQuantityTy = 0,
        pivot_z: ConvertableToRealScalarQuantityTy = 0,
    ):
        """Apply coordinate transformations to a range of surfaces via the Tilt/Decenter Element tool.

        Parameters
        ----------
        first : :class:`.Surface` | str | int
            First surface in range to transform.

        last : :class:`.Surface` | str | int
            Last surface in range to transform.

        order : Literal["decenter -> tilt", "tilt -> decenter"]
            Order of coordinate transformation operations.

            Default: "decenter -> tilt", such that decenter is applied first then tilt.

        use_global_coords : bool
            Whether to use global coordinates.

            Default: False

        dec_x : :class:`pint.Quantity` | float | str
            Decenter in x-direction.

            Default: 0

        dec_y : :class:`pint.Quantity` | float | str
            Decenter in y-direction.

            Default: 0

        tilt_x : :class:`pint.Quantity` | float | str
            Tilt angle about the x-axis.

            Default: 0

        tilt_y : :class:`pint.Quantity` | float | str
            Tilt angle about the y-axis.

            Default: 0

        tilt_z : :class:`pint.Quantity` | float | str
            Tilt angle about the z-axis.

            Default: 0

        pivot_x : :class:`pint.Quantity` | float | str
            Point of rotation x-coordinate (either local or global depending on `global_coords`).

            Default: 0

        pivot_y : :class:`pint.Quantity` | float | str
            Point of rotation y-coordinate (either local or global depending on `global_coords`).

            Default: 0

        pivot_z : :class:`pint.Quantity` | float | str
            Point of rotation z-coordinate (either local or global depending on `global_coords`).

            Default: 0
        """
        if isinstance(first, Surface):
            first = first.number
        else:
            first = self[first].number
        if isinstance(last, Surface):
            last = last.number
        else:
            last = self[last].number

        dec_x = lens_quantity(dec_x, opsys=self)
        dec_y = lens_quantity(dec_y, opsys=self)
        dec = lens_quantity(np.array([dec_x.m, dec_y.m], dtype=np.float64), opsys=self)

        tilt_x = to_quantity(tilt_x, "deg")
        tilt_y = to_quantity(tilt_y, "deg")
        tilt_z = to_quantity(tilt_z, "deg")
        tilt = to_quantity(np.array([tilt_x.m, tilt_y.m, tilt_z.m], dtype=np.float64), "deg")

        pivot_x = lens_quantity(pivot_x, opsys=self)
        pivot_y = lens_quantity(pivot_y, opsys=self)
        pivot_z = lens_quantity(pivot_z, opsys=self)
        pivot = lens_quantity(np.array([pivot_x.m, pivot_y.m, pivot_z.m], dtype=np.float64), opsys=self)

        ptype = "global" if use_global_coords else "local"
        match order.replace(" ", "").lower():
            case "decenter->tilt":
                order_type = get_zosapi_symbol("Editors.LDE.TiltDecenterOrderType.Decenter_Tilt")
                logger.info(
                    f"Applying following transform to surfaces {first} to {last}:\n"
                    f"    Decenter: {dec:~P}\n"
                    f"    Tilt: {tilt:~P}\n"
                    f"about the Pivot point: {pivot:~P} in {ptype} coordinates."
                )
            case "tilt->decenter":
                order_type = get_zosapi_symbol("Editors.LDE.TiltDecenterOrderType.Tilt_Decenter")
                logger.info(
                    f"Applying following transform to surfaces {first} to {last}:\n"
                    f"    Tilt: {tilt:~P}\n"
                    f"    Decenter: {dec:~P}\n"
                    f"about the Pivot point: {pivot:~P} in {ptype} coordinates."
                )
            case _:
                raise ValueError(
                    f"Expected order to be either 'decenter -> tilt' or 'tilt -> decenter', but got {order}"
                )

        ToolSettings = self.LDE.GetTool_TiltDecenterElements()
        ToolSettings.FirstSurface = first
        ToolSettings.LastSurface = last
        ToolSettings.Order = order_type
        ToolSettings.UseGlobalCoordinates = use_global_coords
        ToolSettings.DecenterX, ToolSettings.DecenterY = dec.m
        ToolSettings.TiltX, ToolSettings.TiltY, ToolSettings.TiltZ = tilt.m
        ToolSettings.PivotX, ToolSettings.PivotY, ToolSettings.PivotZ = pivot.m

        dur, status = timed_op(lambda: self.LDE.RunTool_TiltDecenterElements(ToolSettings))
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of Tilt/Decenter Element tool, on system '{self.name}', "
                f"failed with message: {status.Text}"
            )
        logger.info(
            f"Applied Tilt/Decenter Element tool to surfaces {first} to {last}, "
            f"of system '{self.name}', in {dur:.3f~#P}",
        )

        self._refresh_container()
        logger.warning(
            "Any previous Surface references have been invalidated for system '%s'. This is due "
            "to the LDE potentially being significantly altered by the Tilt/Decenter Element "
            "tool, resulting in a required refresh of the internal Surface list.",
            self.name,
        )

    def tabulate(
        self,
        row_styler: Optional[Callable[[Surface], str]] = None,
        show: bool = True,
        double_fmt=".5g",
        **kwargs,
    ) -> tuple[_rich_Table, dict[SurfaceType, _rich_Table]]:
        """Construct a table of the surface data.

        Parameters
        ----------
        row_styler : Callable[[Surface], str], optional
            A function which takes a :class:`.Surface` instance and returns a string
            representing the style to apply to the corresponding row in the table.

            If ``None``, a default styling scheme will be used, where the Object,
            Image, and Stop surfaces are highlighted.

            Default: ``None``

        show : bool
            Whether to display the generated table via a :func:`rich.print` call.

            Default: True

        double_fmt : str
            The format specifier for displaying floating point values in the table.

            Default: ``".5g"``

        kwargs: Keyword Arguments
            Arguments to forward to the :class:`rich.table.Table` constructor.

        Returns
        -------
        base_table : :class:`rich.table.Table`
            The base table containing common surface data for all surfaces.

        type_tables : dict[:class:`.SurfaceType`, :class:`rich.table.Table`]
            A dictionary mapping each surface type (other than Standard) to its corresponding
            table containing surface-type-specific data.
        """
        import matplotlib.pyplot as plt

        if row_styler is None:

            def _row_styler(surf: Surface) -> str:
                if surf.is_object:
                    return "bold on grey23"
                elif surf.is_image:
                    return "bold on grey27"
                elif surf.is_stop:
                    return "italic on grey46"
                return ""

            row_styler = _row_styler

        var_limits: dict[str, tuple[float, float]] = {}
        for surf in self:
            for pname, param in surf.get_params_dict().items():
                if not param.is_enabled or not param.is_numeric:
                    continue

                if pname not in var_limits:
                    var_limits[pname] = (float("inf"), -1 * float("inf"))

                min_val, max_val = var_limits[pname]
                val = param.value.m if isinstance(param.value, Quantity) else param.value
                if not math.isinf(val):
                    min_val = min(min_val, val)
                    max_val = max(max_val, val)
                var_limits[pname] = (min_val, max_val)

        kwargs.setdefault("box", _rich_Box.SIMPLE)
        kwargs.setdefault("leading", 1)

        lu = self.lens_units

        base_table = _rich_Table(title=f"Base data in '{self.name}'", **kwargs)
        base_table.add_column("Number", justify="right", no_wrap=True)
        base_table.add_column("Name", justify="right", no_wrap=True)
        base_table.add_column("Type")
        base_table.add_column(rf"Radius \[{lu:~P}]")
        base_table.add_column(rf"Thickness \[{lu:~P}]")
        base_table.add_column("Material")
        base_table.add_column("Coating")
        base_table.add_column(rf"Clear SDIA \[{lu:~P}]")
        base_table.add_column(rf"Chip Zone \[{lu:~P}]")
        base_table.add_column(rf"Mech SDIA \[{lu:~P}]")
        base_table.add_column("Conic")
        base_table.add_column(rf"TCE \[{self.object_surface.tce._get_units():~P}]")

        def _make_value_text(surf: Surface, name):
            param: Parameter = getattr(surf, f"_{name}")
            if not param.is_enabled:
                return _rich_Text("-")

            val: float = param.value.m if isinstance(param.value, Quantity) else param.value
            if math.isinf(val):
                return _rich_Text("\u221e")  # infinity symbol

            style = ""
            if name in var_limits:
                min_v, max_v = var_limits[name]
                if max_v > min_v:
                    norm_v = (val - min_v) / (max_v - min_v)

                    cmap = plt.get_cmap(param.default_cmap)
                    r, g, b = cmap(norm_v, bytes=True)[:3]
                    style = f"rgb({r},{g},{b})"
            return _rich_Text(f"{val:{double_fmt}}", style=style)

        tables: dict[SurfaceType, _rich_Table] = {}
        for surf in self:
            special = ""
            if surf.is_object:
                special = " (OBJECT)"
            elif surf.is_stop:
                special = " (STOP)"
            elif surf.is_image:
                special = " (IMAGE)"

            base_table.add_row(
                _rich_Text(f"{surf.number}" + special),
                surf.name,
                surf.surf_type.name,
                _make_value_text(surf, "radius"),
                _make_value_text(surf, "thickness"),
                surf.material.value if surf.has_material else "",
                surf.coating.value if surf.has_coating else "",
                _make_value_text(surf, "clear_sdia"),
                _make_value_text(surf, "chip_zone"),
                _make_value_text(surf, "mech_sdia"),
                _make_value_text(surf, "conic"),
                _make_value_text(surf, "tce"),
                style=row_styler(surf),
            )

            surf_type = surf.surf_type
            if surf_type == SurfaceType.Standard:
                continue

            try:
                get_surface_class(surf_type)
            except NotImplementedError:
                logger.warning(
                    "Cannot create detailed table for surface %s (type: %s) - "
                    "no wrapper class implemented for this surface yet.",
                    surf.name,
                    surf_type.name,
                )
                continue

            table = tables.get(surf_type)
            if table is None:
                table = _rich_Table(title=f"{surf_type.name} surface data in '{self.name}'", **kwargs)
                table.add_column("Number", justify="right", no_wrap=True)
                table.add_column("Name", justify="right", no_wrap=True)

                for pname, param in surf.get_params_dict().items():
                    if pname in Surface._param_metadata.keys():
                        continue

                    table.add_column(
                        f"{' '.join(param.name.split()[1:]).title()}"
                        + (rf" \[{param._get_units():~P}]" if isinstance(param, NumericParameter) else ""),
                    )
                tables[surf_type] = table

            row_values = [_rich_Text(f"{surf.number}" + special), surf.name]
            for pname, param in surf.get_params_dict().items():
                if pname in Surface._param_metadata.keys():
                    continue

                row_values.append(_make_value_text(surf, pname))
            table.add_row(*row_values, style=row_styler(surf))

        if show:
            if tables:
                rich.print(*([base_table] + list(tables.values())))
            else:
                rich.print(base_table)

        return base_table, tables
