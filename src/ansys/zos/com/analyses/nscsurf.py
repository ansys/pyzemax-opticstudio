"""Non-sequential surface analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal
import warnings

from .. import Quantity
from ..enums.analyses import AnalysisType
from ..utilities.settings import _generate_settings
from ..utilities.units import lens_quantity, to_quantity
from .analysis import Analysis


class NscSurfaceSagAnalysis(Analysis):
    """A non-sequential mode surface sag analysis."""

    _setting_aliases = {
        **Analysis._setting_aliases,
        **{
            "mode": "ShowAs",
            "sampling": "Sampling",
            "xdec": "Decenter_X",
            "ydec": "Decenter_Y",
            "keep_tilt": "KeepObjectTilts",
            "remove": "RemoveOption",
            "bfs_option": "BestFitSphereOption",
            "bfs_reverse": "BFSReverseDirection",
            "probe_offset": "ProbeRayOffset",
            "keep_zrd": "KeepZRD",
        },
    }

    def __init__(self, opsys=None):
        """Construct the NSC Surface Sag analysis."""
        super().__init__(AnalysisType.NSCSurfaceSag, opsys)

    @property
    def obj(self) -> int:
        """Object number."""
        return self.get("obj")

    @obj.setter
    def obj(self, value: int):
        self.settings(obj=value)

    @property
    def face(self) -> int:
        """Face number of selected :attr:`NscSurfaceSagAnalysis.obj`."""
        return self.get("face")

    @face.setter
    def face(self, value: int):
        self.settings(face=value)

    @property
    def sampling(self) -> str:
        """Resolution of probe ray grid used to sample the selected face."""
        return str(self.get("sampling")).replace("S_", "")

    @sampling.setter
    def sampling(
        self,
        value: Literal[
            "33x33",
            "65x65",
            "129x129",
            "257x257",
            "513x513",
            "1025x1025",
            "2049x2049",
            "4097x4097",
            "8193x8193",
        ],
    ):
        self.settings(sampling=value)

    @property
    def mode(self) -> str:
        """Mode of computation."""
        return str(self.get("mode"))

    @mode.setter
    def mode(self, value: Literal["surface", "x", "y"]):
        self.settings(mode=value)

    @property
    def offset(self) -> Quantity:
        """Offset to apply to all sag data values as a :class:`pint.Quantity` in lens units."""
        return lens_quantity(self.get("offset"), opsys=self.opsys)

    @offset.setter
    def offset(self, value: Quantity | float):
        self.settings(offset=value)

    @property
    def width(self) -> Quantity:
        """Width of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return lens_quantity(self.get("width"), opsys=self.opsys)

    @width.setter
    def width(self, value: Quantity | float):
        self.settings(width=value)

    @property
    def rotation(self) -> Quantity:
        """Rotation of the sampling grid as a :class:`pint.Quantity` in degrees."""
        return to_quantity(self.get("rotation"), "degrees")

    @rotation.setter
    def rotation(self, value: Quantity | float):
        self.settings(rotation=value)

    @property
    def xdec(self) -> Quantity:
        """Decenter in x of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return lens_quantity(self.get("xdec"), opsys=self.opsys)

    @xdec.setter
    def xdec(self, value: Quantity | float):
        self.settings(xdec=value)

    @property
    def ydec(self) -> Quantity:
        """Decenter in y of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return lens_quantity(self.get("ydec"), opsys=self.opsys)

    @ydec.setter
    def ydec(self, value: Quantity | float):
        self.settings(ydec=value)

    @property
    def keep_tilt(self) -> bool:
        """Whether to preserve the object's original x and y tilts."""
        return self.get("keep_tilt")

    @keep_tilt.setter
    def keep_tilt(self, value: bool):
        self.settings(keep_tilt=value)

    @property
    def remove(self):
        """Option for removing some type of value from the sag data.

        When setting, this can be any of:

        - ``False`` / "None": switches off removal option.
        - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
        - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion identified
        via `bfs_option`.
        - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
        - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.
        """
        return str(self.get("remove"))

    @remove.setter
    def remove(self, value: Literal["base", "bfs", "average", "min"] | None | bool):
        self.settings(remove=value)

    @property
    def bfs_option(self):
        """Criterion for BFS fitting, only used when `remove == "bfs"`.

        When setting, this can be any of:

        - "vol": minimum volume best-fit-sphere removal.
        - "rms": minimum rms best-fit-sphere removal.
        - "rms + offset": minimum rms with variable offset best-fit-sphere removal.
        """
        return str(self.get("bfs_option"))

    @bfs_option.setter
    def bfs_option(self, value: Literal["vol", "rms", "rms + offset"]):
        self.settings(bfs_option=value)

    @property
    def bfs_reverse(self) -> bool:
        """Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal."""
        return self.get("bfs_reverse")

    @bfs_reverse.setter
    def bfs_reverse(self, value: bool):
        self.settings(bfs_reverse=value)

    @property
    def keep_zrd(self) -> bool:
        """Whether to keep the ZRD file generated when tracing the probe rays."""
        return self.get("keep_zrd")

    @keep_zrd.setter
    def keep_zrd(self, value: bool):
        self.settings(keep_zrd=value)

    def __make_kwargs(
        self,
        obj: int = None,
        face: int = None,
        sampling: str = None,
        mode: str = None,
        offset: Quantity | float = None,
        width: Quantity | float = None,
        rotation: Quantity | float = None,
        xdec: Quantity | float = None,
        ydec: Quantity | float = None,
        keep_tilt: bool = None,
        remove: str = None,
        bfs_option: str = None,
        bfs_reverse: bool = None,
        keep_zrd: bool = None,
    ):
        """Validate and pre-process kwargs to pass to base methods."""

        def _validate_sampling(value):
            expect = (
                "33x33",
                "65x65",
                "129x129",
                "257x257",
                "513x513",
                "1025x1025",
                "2049x2049",
                "4097x4097",
                "8193x8193",
            )
            if value not in expect:
                raise ValueError(f"sampling must be one of: {expect}")
            return value

        def _validate_mode(value):
            aliases = {
                "surface": "Surface",
                "x": "X_CrossSection",
                "y": "Y_CrossSection",
            }
            value = aliases.get(value) or value
            expect = set(aliases.values()).union(
                ["Contour", "GreyScale", "InverseGreyScale", "FalseColor", "InverseFalseColor"]
            )
            if value not in expect:
                raise ValueError(f"mode must be one of: {expect}, or an alias: {aliases.keys()}")
            return value

        def _validate_remove(value):
            if not value or value.casefold() == "none":
                return "None"

            aliases = {
                "base": "BaseROC",
                "bfs": "BestFitSphere",
                "average": "AverageSag",
                "mean": "AverageSag",
                "minimum": "MinimumSag",
                "min": "MinimumSag",
            }
            value = aliases.get(value) or value
            expect = set(aliases.values())
            if value not in expect:
                raise ValueError(
                    f"remove must be one of: {expect}, or one of the "
                    f"aliases to these: {aliases.keys()}, or False"
                )
            return value

        def _validate_bfsoption(value):
            aliases = {
                "vol": "MinimumVolume",
                "rms": "MinimumRMS",
                "rms + offset": "MinimumRMSWithOffset",
            }
            value = aliases.get(value) or value
            expect = set(aliases.values())
            if value not in expect:
                raise ValueError(
                    f"remove must be one of: {expect}, or one of the "
                    f"aliases to these: {aliases.keys()}"
                )
            return value

        opsys = self.opsys

        kwargs = _generate_settings(
            obj=obj,
            face=face,
            sampling=(sampling, _validate_sampling),
            mode=(mode, _validate_mode),
            offset=lens_quantity(offset, opsys=opsys).m if offset is not None else None,
            width=lens_quantity(width, opsys=opsys).m if width is not None else None,
            rotation=to_quantity(rotation, "degrees").m if rotation is not None else None,
            xdec=lens_quantity(xdec, opsys=opsys).m if xdec is not None else None,
            ydec=lens_quantity(ydec, opsys=opsys).m if ydec is not None else None,
            keep_tilt=keep_tilt,
            remove=(remove, _validate_remove),
            bfs_option=(bfs_option, _validate_bfsoption),
            bfs_reverse=bfs_reverse,
            keep_zrd=keep_zrd,
        )

        if kwargs.get("keep_tilt"):
            if kwargs.get("remove", "None") != "None":
                raise ValueError("remove cannot be specified when keep_tilt is True")

            self.remove = False
        if kwargs.get("bfs_option") and "BestFitSphere" not in (self.remove, kwargs.get("remove")):
            raise ValueError('bfs_option can only be specified when remove="bfs"')
        if kwargs.get("bfs_reverse"):
            if "BestFitSphere" not in (self.remove, kwargs.get("remove")):
                raise ValueError('bfs_option can only be specified when remove="bfs"')
            if "MinimumVolume" not in (self.bfs_option, kwargs.get("bfs_option")):
                warnings.warn("Ignoring bfs_reverse as bfs_option is not minimum volume")

        return kwargs

    def run(
        self,
        key: str = None,
        label: str = None,
        obj: int = None,
        face: int = None,
        sampling: Literal[
            "33x33",
            "65x65",
            "129x129",
            "257x257",
            "513x513",
            "1025x1025",
            "2049x2049",
            "4097x4097",
            "8193x8193",
        ] = None,
        mode: Literal["surface", "x", "y"] = None,
        offset: Quantity | float = None,
        width: Quantity | float = None,
        rotation: Quantity | float = None,
        xdec: Quantity | float = None,
        ydec: Quantity | float = None,
        keep_tilt: bool = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] = None,
        bfs_reverse: bool = None,
        keep_zrd: bool = None,
    ):
        """Execute the NSC Surface Sag analysis with the specified settings.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.NscSurfaceSagAnalysis.settings`
        method, or the corresponding properties of this class.

        Parameters
        ----------
        key : str | None
            An optional key to assign to the :class:`.Output` object generated from
            this run call. This can be used to conveniently access the results when
            storing the outputs in a :class:`.Solution` instance. If this is not
            specified, but ``label`` is, then the ``key`` will be set equal to the
            ``label``.

        label : str | None
            An optional label to assign to the :class:`.Output` object generated from
            this run call. If the output is stored in a :class:`.Solution` instance,
            then this label is grabbed when performing the automated plotting from that
            object. If this is not specified, but ``key`` is, then the ``label`` will
            be set equal to the ``key``.

        obj : int
            Object number.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.obj` is used.

        face : int
            Face number of the object to analyse.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.face` is used.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.sampling` is used.

        mode : str
            Mode of computation, can be: "surface" for full 2D sag profile, "x" for X cross-section,
            "y" for Y cross-section.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.mode` is used.

        offset : :class:`pint.Quantity` | float
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.offset` is used.

        width : :class:`pint.Quantity` | float
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.width` is used.

        rotation : :class:`pint.Quantity` | float
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.rotation` is used.

        xdec : :class:`pint.Quantity` | float
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.xdec` is used.

        ydec : :class:`pint.Quantity` | float
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.ydec` is used.

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.keep_tilt` is used.

        remove : str | bool
            Option for removing some type of value from the sag data. This can be any of:

            - ``False`` / "None": switches off removal option.
            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.remove` is used.

        bfs_option : str
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.bfs_option` is used.

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.bfs_reverse` is used.

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.keep_zrd` is used.

        Returns
        -------
        out : :class:`.BaseOutput`
            An object containing the results from the analysis execution.
        """
        return super().run(
            key,
            label,
            **self.__make_kwargs(
                obj=obj,
                face=face,
                sampling=sampling,
                mode=mode,
                offset=offset,
                width=width,
                rotation=rotation,
                xdec=xdec,
                ydec=ydec,
                keep_tilt=keep_tilt,
                remove=remove,
                bfs_option=bfs_option,
                bfs_reverse=bfs_reverse,
                keep_zrd=keep_zrd,
            ),
        )

    def settings(
        self,
        cfg_file: str = None,
        lock: bool | str | Iterable[str] = False,
        obj: int = None,
        face: int = None,
        sampling: Literal[
            "33x33",
            "65x65",
            "129x129",
            "257x257",
            "513x513",
            "1025x1025",
            "2049x2049",
            "4097x4097",
            "8193x8193",
        ] = None,
        mode: Literal["surface", "x", "y"] = None,
        offset: Quantity | float = None,
        width: Quantity | float = None,
        rotation: Quantity | float = None,
        xdec: Quantity | float = None,
        ydec: Quantity | float = None,
        keep_tilt: bool = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] = None,
        bfs_reverse: bool = None,
        keep_zrd: bool = None,
    ) -> dict[str]:
        """Specify / retrieve values for the NSC Surface Sag analysis settings.

        If the path to a .cfg file is given (via the argument `cfg_file`), then the settings
        are loaded from this file first. Then, all the other specified settings are used. Note
        that any of these other settings will override the corresponding settings in `cfg_file`.

        Parameters
        ----------
        cfg_file : str | None
            An optional .cfg file to load settings from.

            Default: None

        lock : bool | str | Iterable[str]
            Optional flag, setting name or sequence of setting names to lock. If this is set
            to ``True``, then all the specified settings will be locked.

            Default: False

        obj : int
            Object number.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        face : int
            Face number of the object to analyse.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        mode : str
            Mode of computation, can be: "surface" for full 2D sag profile, "x" for X cross-section,
            "y" for Y cross-section.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        offset : :class:`pint.Quantity` | float
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        width : :class:`pint.Quantity` | float
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        rotation : :class:`pint.Quantity` | float
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        xdec : :class:`pint.Quantity` | float
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        ydec : :class:`pint.Quantity` | float
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        remove : str | bool
            Option for removing some type of value from the sag data. This can be any of:

            - ``False`` / "None": switches off removal option.
            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        bfs_option : str
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        return super().settings(
            cfg_file,
            lock,
            **self.__make_kwargs(
                obj=obj,
                face=face,
                sampling=sampling,
                mode=mode,
                offset=offset,
                width=width,
                rotation=rotation,
                xdec=xdec,
                ydec=ydec,
                keep_tilt=keep_tilt,
                remove=remove,
                bfs_option=bfs_option,
                bfs_reverse=bfs_reverse,
                keep_zrd=keep_zrd,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        cfg_file: str = None,
        lock: bool | str | Iterable[str] = False,
        obj: int = None,
        face: int = None,
        sampling: Literal[
            "33x33",
            "65x65",
            "129x129",
            "257x257",
            "513x513",
            "1025x1025",
            "2049x2049",
            "4097x4097",
            "8193x8193",
        ] = None,
        mode: Literal["surface", "x", "y"] = None,
        offset: Quantity | float = None,
        width: Quantity | float = None,
        rotation: Quantity | float = None,
        xdec: Quantity | float = None,
        ydec: Quantity | float = None,
        keep_tilt: bool = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] = None,
        bfs_reverse: bool = None,
        keep_zrd: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        If the path to a .cfg file is given (via the argument `cfg_file`), then the settings
        are loaded from this file first. Then, all the other specified settings are used. Note
        that any of these other settings will override the corresponding settings in `cfg_file`.

        Parameters
        ----------
        cfg_file : str | None
            An optional .cfg file to load settings from.

            Default: None

        lock : bool | str | Iterable[str]
            Optional flag, setting name or sequence of setting names to lock. If this is set
            to ``True``, then all the specified settings will be locked.

            Default: False

        obj : int
            Object number.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        face : int
            Face number of the object to analyse.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        mode : str
            Mode of computation, can be: "surface" for full 2D sag profile, "x" for X cross-section,
            "y" for Y cross-section.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        offset : :class:`pint.Quantity` | float
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        width : :class:`pint.Quantity` | float
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        rotation : :class:`pint.Quantity` | float
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        xdec : :class:`pint.Quantity` | float
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        ydec : :class:`pint.Quantity` | float
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        remove : str | bool
            Option for removing some type of value from the sag data. This can be any of:

            - ``False`` / "None": switches off removal option.
            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        bfs_option : str
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).
        """
        with super().temp_settings(
            cfg_file,
            lock,
            **self.__make_kwargs(
                obj=obj,
                face=face,
                sampling=sampling,
                mode=mode,
                offset=offset,
                width=width,
                rotation=rotation,
                xdec=xdec,
                ydec=ydec,
                keep_tilt=keep_tilt,
                remove=remove,
                bfs_option=bfs_option,
                bfs_reverse=bfs_reverse,
                keep_zrd=keep_zrd,
            ),
        ):
            yield
