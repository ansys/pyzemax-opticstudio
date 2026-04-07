"""NSC ray trace tool related classes."""

import logging
from typing import Literal, cast

import numpy as np

from .. import Quantity
from .._setting_info import _FieldSettingInfo, _WavelengthSettingInfo
from ..enums.tools import ToolType
from ..enums.tracing import BatchRayTraceMode
from ..results.outputs.tools.seq_ray_trace import BatchRayTraceExecMetadata, BatchRayTraceResults
from ..surfaces.surface import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import Task
from ..utilities._type_aliases import DoubleArrayQuantityTy, RealFlexTy, RealMaybeArrayTy, RealQuantityMaybeArrayTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.net import get_zosapi_symbol
from ..utilities.units import dimensionless_quantity, lens_quantity
from .tool import Tool

logger = logging.getLogger(__name__)


class BatchRayTraceBase(Tool):
    """Batch ray trace tool base class."""

    _only_enabled_for = "seq"

    def __init__(self, opsys=None):
        """Initialize the batch ray trace tool with default settings."""
        super().__init__(ToolType.BatchRayTrace, opsys)
        self.__trace_type: Literal["real", "paraxial"] = "real"

        self.__end_surf: Surface = self.opsys.image_surface

        self.__wave: Wavelength | Literal["all"] = self.opsys.primary_wavelength

    @property
    def ray_trace_type(self) -> Literal["real", "paraxial"]:
        """The type of rays to trace for the batch ray trace."""
        return self.__trace_type

    @ray_trace_type.setter
    def ray_trace_type(self, value: Literal["real", "paraxial"]):
        if value not in ("real", "paraxial"):
            raise ValueError("ray_trace_type must be either 'real' or 'paraxial'")
        self.__trace_type = value

    @property
    def end_surf(self) -> Surface:
        """The ending surface for the batch ray trace."""
        return self.__end_surf

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """The wavelength for the batch ray trace."""
        return self.__wave

    @wave.setter
    def wave(self, value: Wavelength | int | str | Literal["all"]):
        self.__wave = _WavelengthSettingInfo("Wave")._validate_wave(value, self.opsys)


class BatchRayTracePupilUnpolarized(BatchRayTraceBase):
    """Batch ray trace tool for non-polarized light using normalized pupil targets."""

    def __init__(self, opsys=None):
        """Initialize the batch ray trace tool with default settings."""
        super().__init__(opsys)

        self.__field: Field | None = self.opsys.fields[1]
        self.__hx: RealMaybeArrayTy | None = None
        self.__hy: RealMaybeArrayTy | None = None
        self.__px: RealMaybeArrayTy = 0.0
        self.__py: RealMaybeArrayTy = 0.0

    @property
    def start_surf(self) -> Surface:
        """The starting surface, which is always the object surface for this batch ray trace."""
        return self.opsys.infer_as("seq").object_surface

    @property
    def field(self) -> Field | None:
        """The field for which the ray trace will be performed, if applicable."""
        return self.__field

    @field.setter
    def field(self, value: Field | int | str | None):
        if value is None:
            self.__field = None
        else:
            fsi = _FieldSettingInfo("Field", allow_all=False)
            self.__field = cast(Field, fsi._validate_field(value, self.opsys))
            self.hx = None
            self.hy = None

    @property
    def hx(self) -> RealMaybeArrayTy | None:
        """The normalized object height in X for the batch ray trace, if applicable."""
        return self.__hx

    @hx.setter
    def hx(self, value: RealMaybeArrayTy | None):
        if value is None:
            self.__hx = None
        else:
            hx = dimensionless_quantity(value).m
            if np.any(hx < -1) or np.any(hx > 1):
                raise ValueError("hx values are normalized field coordinates, and so must be in the range [-1, 1]")
            self.__hx = cast(RealMaybeArrayTy, hx)
            self.field = None

    @property
    def hy(self) -> RealMaybeArrayTy | None:
        """The normalized object height in Y for the batch ray trace, if applicable."""
        return self.__hy

    @hy.setter
    def hy(self, value: RealMaybeArrayTy | None):
        if value is None:
            self.__hy = None
        else:
            hy = dimensionless_quantity(value).m
            if np.any(hy < -1) or np.any(hy > 1):
                raise ValueError("hy values are normalized field coordinates, and so must be in the range [-1, 1]")
            self.__hy = cast(RealMaybeArrayTy, hy)
            self.field = None

    @property
    def px(self) -> RealMaybeArrayTy:
        """The normalized object height in X for the batch ray trace."""
        return self.__px

    @px.setter
    def px(self, value: RealMaybeArrayTy):
        px = dimensionless_quantity(value).m
        if np.any(px < -1) or np.any(px > 1):
            raise ValueError("px values are normalized pupil coordinates, and so must be in the range [-1, 1]")
        self.__px = cast(RealMaybeArrayTy, px)

    @property
    def py(self) -> RealMaybeArrayTy:
        """The normalized object height in Y for the batch ray trace."""
        return self.__py

    @py.setter
    def py(self, value: RealMaybeArrayTy):
        py = dimensionless_quantity(value).m
        if np.any(py < -1) or np.any(py > 1):
            raise ValueError("py values are normalized pupil coordinates, and so must be in the range [-1, 1]")
        self.__py = cast(RealMaybeArrayTy, py)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        ray_trace_type: Literal["real", "paraxial"] | None = None,
        wave: Wavelength | int | str | None = None,
        end_surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        hx: RealMaybeArrayTy | None = None,
        hy: RealMaybeArrayTy | None = None,
        px: RealMaybeArrayTy | None = None,
        py: RealMaybeArrayTy | None = None,
        **_,
    ) -> BatchRayTraceResults:
        """Run the batch ray trace with the specified settings, overriding any corresponding instance settings.

        Parameters
        ----------
        name : str | None
            An optional name for the results of this ray trace run.

        ray_trace_type : Literal["real", "paraxial"] | None
            The type of rays to trace for the batch ray trace. If None, will use the value of the `ray_trace_type`
            property of the tool instance.

        wave : Wavelength | int | str | None
            The wavelength for the batch ray trace. Can be given as a Wavelength object or as an integer or string
            corresponding to a wavelength defined in the system. If None, will use the value of the `wave` property.

        end_surf : Surface | int | str | None
            The ending surface for the batch ray trace. Can be given as a Surface object or as an integer or string
            corresponding to a surface defined in the system. If None, will use the value of the `end_surf` property.

        field : Field | int | str | None
            The field for which the ray trace will be performed. Can be given as a Field object or as an integer or
            string corresponding to a field defined in the system. If None, will use the value of the `field` property.

        hx : RealMaybeArrayTy | None
            The normalized object height in X for the batch ray trace. Must be in the range [-1, 1]. If None, will use
            the value of the `hx` property.

        hy : RealMaybeArrayTy | None
            The normalized object height in Y for the batch ray trace. Must be in the range [-1, 1]. If None, will use
            the value of the `hy` property.

        px : RealMaybeArrayTy | None
            The normalized pupil coordinate in X for the batch ray trace. Must be in the range [-1, 1]. If None, will
            use the value of the `px` property.

        py : RealMaybeArrayTy | None
            The normalized pupil coordinate in Y for the batch ray trace. Must be in the range [-1, 1]. If None, will
            use the value of the `py` property.

        Returns
        -------
        results : :class:`.BatchRayTraceResults`
            The results of the batch ray trace run, including the traced ray data and metadata about the execution.
        """
        spec_settings = filter_none_to_dict(
            ray_trace_type=ray_trace_type,
            wave=wave,
            end_surf=end_surf,
            field=field,
            hx=hx,
            hy=hy,
            px=px,
            py=py,
        )
        _get_setting = lambda key: spec_settings.get(key, getattr(self, key))

        opsys = self.opsys.infer_as("seq")

        stg_wave: Wavelength | Literal["all"] = _get_setting("wave")
        if stg_wave == "all":
            wave_nums = [w.number for w in opsys.wavelengths]
        else:
            wave_nums = [stg_wave.number]

        TraceType = get_zosapi_symbol(f"Tools.RayTrace.RaysType.{_get_setting("ray_trace_type").capitalize()}")
        to_surf: Surface | int | str = _get_setting("end_surf")
        if isinstance(to_surf, (str, int)):
            to_surf = opsys[to_surf]

        # Process the OBJECT input ray settings, which can be given either as a field or as
        # normalized field coordinates (hx, hy)

        stg_field: Field | str | int | None = _get_setting("field")
        if isinstance(stg_field, (str, int)):
            stg_field = opsys.fields[stg_field]
        hx_: RealMaybeArrayTy | None = _get_setting("hx")
        hy_: RealMaybeArrayTy | None = _get_setting("hy")
        if stg_field is None and (hx_ is None or hy_ is None):
            raise ValueError("Either 'field' or both 'hx' and 'hy' must be specified.")
        if stg_field is not None and (hx_ is not None or hy_ is not None):
            raise ValueError("Both 'field' and 'hx'/'hy' cannot be specified together.")
        if (hx_ is not None and hy_ is None) or (hx_ is None and hy_ is not None):
            raise ValueError("Both 'hx' and 'hy' must be specified together.")

        if stg_field is not None:
            max_x = opsys.fields.maximum_x.x.value.m
            max_y = opsys.fields.maximum_y.y.value.m
            hx_ = stg_field.x.value.m / max_x if max_x != 0 else 0.0
            hy_ = stg_field.y.value.m / max_y if max_y != 0 else 0.0

        assert hx_ is not None and hy_ is not None
        hx = np.atleast_1d(hx_)
        hy = np.atleast_1d(hy_)
        if hx.shape != hy.shape:
            raise ValueError(f"hx and hy must have the same shape, but got {hx.shape} and {hy.shape}")

        # Handle the normalized pupil coordinates (px, py), which are required for this mode

        px_: RealMaybeArrayTy | None = _get_setting("px")
        py_: RealMaybeArrayTy | None = _get_setting("py")
        if px_ is None or py_ is None:
            raise ValueError("Both 'px' and 'py' must be specified.")
        px = np.atleast_1d(px_)
        py = np.atleast_1d(py_)
        if px.shape != py.shape:
            raise ValueError(f"px and py must have the same shape, but got {px.shape} and {py.shape}")

        # Determine the number of rays we need to trace based on the input settings
        num_rays_per_wave = max(hx.size, hy.size) * max(px.size, py.size)
        num_rays = num_rays_per_wave * len(wave_nums)

        Data = self.TheTool.CreateNormUnpol(num_rays, TraceType, to_surf.number)
        opd_mode = get_zosapi_symbol("Tools.RayTrace.OPDMode.None")
        for wave_num in wave_nums:
            for i in range(num_rays_per_wave):
                hx_i = hx[i % hx.size]
                hy_i = hy[i % hy.size]
                px_i = px[i % px.size]
                py_i = py[i % py.size]
                if not Data.AddRay(wave_num, hx_i, hy_i, px_i, py_i, opd_mode):
                    raise RuntimeError(
                        f"Failed to add ray {i} to batch ray trace tool with settings: "
                        f"wave={wave_num}, hx={hx_i}, hy={hy_i}, px={px_i}, py={py_i}"
                    )

        base_meta = self._base_run(show_progress=show_progress)
        meta = BatchRayTraceExecMetadata(
            **base_meta.asdict(),
            mode=BatchRayTraceMode.NormalizedPupilUnpolarized,
            num_rays=num_rays,
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            lens_units=opsys.lens_units,
        )
        return BatchRayTraceResults(Data, meta, name=name)


class BatchRayTraceDirectUnpolarized(BatchRayTraceBase):
    """Batch ray trace tool for non-polarized light using direct rays."""

    def __init__(self, opsys=None):
        """Initialize the batch ray trace tool with default settings."""
        super().__init__(opsys)

        self.__start_surf: Surface = self.opsys.infer_as("seq").object_surface
        self.__x: RealQuantityMaybeArrayTy = lens_quantity(0.0, opsys=self.opsys)
        self.__y: RealQuantityMaybeArrayTy = lens_quantity(0.0, opsys=self.opsys)
        self.__z: RealQuantityMaybeArrayTy = lens_quantity(0.0, opsys=self.opsys)
        self.__l: RealMaybeArrayTy = 0.0
        self.__m: RealMaybeArrayTy = 0.0
        self.__n: RealMaybeArrayTy = 1.0

    @property
    def start_surf(self) -> Surface:
        """The starting surface from which rays will be traced."""
        return self.__start_surf

    @property
    def x(self) -> RealQuantityMaybeArrayTy:
        """The X coordinate(s) of the ray intersection on the starting surface for the batch ray trace."""
        return self.__x

    @x.setter
    def x(self, value: RealFlexTy):
        self.__x = lens_quantity(value, opsys=self.opsys)  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def y(self) -> RealQuantityMaybeArrayTy:
        """The Y coordinate(s) of the ray intersection on the starting surface for the batch ray trace."""
        return self.__y

    @y.setter
    def y(self, value: RealFlexTy):
        self.__y = lens_quantity(value, opsys=self.opsys)  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def z(self) -> RealQuantityMaybeArrayTy:
        """The Z coordinate(s) of the ray intersection on the starting surface for the batch ray trace."""
        return self.__z

    @z.setter
    def z(self, value: RealFlexTy):
        self.__z = lens_quantity(value, opsys=self.opsys)  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def l(self) -> RealMaybeArrayTy:
        """The direction cosine(s) in X of the ray for the batch ray trace."""
        return self.__l

    @l.setter
    def l(self, value: RealMaybeArrayTy):
        self.__l = cast(RealMaybeArrayTy, dimensionless_quantity(value).m)

    @property
    def m(self) -> RealMaybeArrayTy:
        """The direction cosine(s) in Y of the ray for the batch ray trace."""
        return self.__m

    @m.setter
    def m(self, value: RealMaybeArrayTy):
        self.__m = cast(RealMaybeArrayTy, dimensionless_quantity(value).m)

    @property
    def n(self) -> RealMaybeArrayTy:
        """The direction cosine(s) in Z of the ray for the batch ray trace."""
        return self.__n

    @n.setter
    def n(self, value: RealMaybeArrayTy):
        self.__n = cast(RealMaybeArrayTy, dimensionless_quantity(value).m)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        ray_trace_type: Literal["real", "paraxial"] | None = None,
        wave: Wavelength | int | str | None = None,
        start_surf: Surface | int | str | None = None,
        end_surf: Surface | int | str | None = None,
        x: RealFlexTy | None = None,
        y: RealFlexTy | None = None,
        z: RealFlexTy | None = None,
        l: RealMaybeArrayTy | None = None,
        m: RealMaybeArrayTy | None = None,
        n: RealMaybeArrayTy | None = None,
        **_,
    ) -> BatchRayTraceResults:
        """Run the batch ray trace with the specified settings, overriding any corresponding instance settings.

        Parameters
        ----------
        name : str | None
            An optional name for the results of this ray trace run.

        ray_trace_type : Literal["real", "paraxial"] | None
            The type of rays to trace for the batch ray trace. If None, will use the value of the `ray_trace_type`
            property of the tool instance.

        wave : Wavelength | int | str | None
            The wavelength for the batch ray trace. Can be given as a Wavelength object or as an integer or string
            corresponding to a wavelength defined in the system. If None, will use the value of the `wave` property.

        start_surf : Surface | int | str | None
            The starting surface for the batch ray trace. Can be given as a Surface object or as an integer or string
            corresponding to a surface defined in the system. If None, will use the value of the `start_surf` property.

        end_surf : Surface | int | str | None
            The ending surface for the batch ray trace. Can be given as a Surface object or as an integer or string
            corresponding to a surface defined in the system. If None, will use the value of the `end_surf` property.

        x : RealFlexTy | None
            The X coordinate(s) of the ray intersection on the starting surface for the batch ray trace. Can be given
            as a single value or as an array of values. If None, will use the value of the `x` property.

        y : RealFlexTy | None
            The Y coordinate(s) of the ray intersection on the starting surface for the batch ray trace. Can be given
            as a single value or as an array of values. If None, will use the value of the `y` property.

        z : RealFlexTy | None
            The Z coordinate(s) of the ray intersection on the starting surface for the batch ray trace. Can be given
            as a single value or as an array of values. If None, will use the value of the `z` property.

        l : RealMaybeArrayTy | None
            The direction cosine(s) in X of the ray for the batch ray trace. Can be given as a single value or as an
            array of values. If None, will use the value of the `l` property.

        m : RealMaybeArrayTy | None
            The direction cosine(s) in Y of the ray for the batch ray trace. Can be given as a single value or as an
            array of values. If None, will use the value of the `m` property.

        n : RealMaybeArrayTy | None
            The direction cosine(s) in Z of the ray for the batch ray trace. Can be given as a single value or as an
            array of values. If None, will use the value of the `n` property.

        Returns
        -------
        results : :class:`.BatchRayTraceResults`
            The results of the batch ray trace run, including the traced ray data and metadata about the execution.
        """
        spec_settings = filter_none_to_dict(
            ray_trace_type=ray_trace_type,
            wave=wave,
            start_surf=start_surf,
            end_surf=end_surf,
            x=x,
            y=y,
            z=z,
            l=l,
            m=m,
            n=n,
        )
        _get_setting = lambda key: spec_settings.get(key, getattr(self, key))

        opsys = self.opsys.infer_as("seq")

        stg_wave: Wavelength | Literal["all"] = _get_setting("wave")
        if stg_wave == "all":
            wave_nums = [w.number for w in opsys.wavelengths]
        else:
            wave_nums = [stg_wave.number]

        TraceType = get_zosapi_symbol(f"Tools.RayTrace.RaysType.{_get_setting("ray_trace_type").capitalize()}")
        from_surf: Surface = _get_setting("start_surf")
        if isinstance(from_surf, (str, int)):
            from_surf = opsys[from_surf]
        to_surf: Surface = _get_setting("end_surf")
        if isinstance(to_surf, (str, int)):
            to_surf = opsys[to_surf]

        # Process the direct input ray settings

        x_: RealFlexTy = _get_setting("x")
        y_: RealFlexTy = _get_setting("y")
        z_: RealFlexTy = _get_setting("z")
        assert x_ is not None and y_ is not None and z_ is not None
        xt = lens_quantity(x_)
        yt = lens_quantity(y_)
        zt = lens_quantity(z_)
        xa: DoubleArrayQuantityTy = Quantity(np.atleast_1d(xt.m), xt.units)
        ya: DoubleArrayQuantityTy = Quantity(np.atleast_1d(yt.m), yt.units)
        za: DoubleArrayQuantityTy = Quantity(np.atleast_1d(zt.m), zt.units)
        if xa.m.shape != ya.m.shape or xa.m.shape != za.m.shape:
            raise ValueError(f"x, y, z must have the same shapes, but got {xa.m.shape}, {ya.m.shape}, {za.m.shape}")

        l_: RealMaybeArrayTy = _get_setting("l")
        m_: RealMaybeArrayTy = _get_setting("m")
        n_: RealMaybeArrayTy = _get_setting("n")
        l = np.atleast_1d(l_)
        m = np.atleast_1d(m_)
        n = np.atleast_1d(n_)
        if l.shape != m.shape or l.shape != n.shape:
            raise ValueError(f"l, m, n must have the same shapes, but got {l.shape}, {m.shape}, {n.shape}")

        # Determine the number of rays we need to trace based on the input settings
        num_rays_per_wave = max(xa.m.size, ya.m.size, za.m.size) * max(l.size, m.size, n.size)
        num_rays = num_rays_per_wave * len(wave_nums)

        Data = self.TheTool.CreateDirectUnpol(num_rays, TraceType, from_surf.number, to_surf.number)
        for wave_num in wave_nums:
            for i in range(num_rays_per_wave):
                x_i = xa.m[i % xa.m.size]
                y_i = ya.m[i % ya.m.size]
                z_i = za.m[i % za.m.size]
                l_i = l[i % l.size]
                m_i = m[i % m.size]
                n_i = n[i % n.size]
                if not Data.AddRay(wave_num, x_i, y_i, z_i, l_i, m_i, n_i):
                    raise RuntimeError(
                        f"Failed to add ray {i} to batch ray trace tool with settings: "
                        f"wave={wave_num}, x={x_i}, y={y_i}, z={z_i}, l={l_i}, m={m_i}, n={n_i}"
                    )

        base_meta = self._base_run(show_progress=show_progress)
        meta = BatchRayTraceExecMetadata(
            **base_meta.asdict(),
            mode=BatchRayTraceMode.DirectUnpolarized,
            num_rays=num_rays,
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            lens_units=opsys.lens_units,
        )
        return BatchRayTraceResults(Data, meta, name=name)
