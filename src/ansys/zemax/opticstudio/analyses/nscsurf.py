# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

# pyright: reportReturnType=false

"""Non-sequential surface analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

from .._setting_info import (
    _convert_lensquantity,
    _NscObjectFaceSettingInfo,
    _NscObjectSettingInfo,
    _SettingInfo,
    _validate_lensquantity,
)
from ..enums.analyses import AnalysisType
from ..nsc_objects import NscObject, NscObjectFace
from ..results.outputs.analyses.surface import (
    NscSurfaceSagCrossExecMetadata,
    NscSurfaceSagCrossOutput,
    NscSurfaceSagExecMetadata,
    NscSurfaceSagOutput,
)
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.net import get_zosapi_symbol
from ..utilities.units import to_quantity
from .analysis import Analysis, T_Out

_TY_SAMPLING = Literal[
    "33x33",
    "65x65",
    "129x129",
    "257x257",
    "513x513",
    "1025x1025",
    "2049x2049",
    "4097x4097",
    "8193x8193",
]
_TY_REMOVE = Literal["none", "base", "bfs", "average", "min"]
_TY_BFS_OPTION = Literal["vol", "rms", "rms + offset"]


def _validate_sampling(value, *_):
    if value not in _TY_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING.__args__}")
    return f"S_{value}"


def _convert_sampling(value, *_):
    return value.removeprefix("S_")


def _validate_rotation(value, *_):
    return to_quantity(value, "degrees").m


def _convert_rotation(value, *_):
    return to_quantity(value, "degrees")


def _validate_remove(value, *_):
    if not value:
        return "None"

    if isinstance(value, str):
        match value.casefold():
            case "none":
                return "None"
            case "base" | "baseroc":
                return "BaseROC"
            case "bfs" | "bestfitsphere":
                return "BestFitSphere"
            case "average" | "mean" | "averagesag":
                return "AverageSag"
            case "min" | "minimum" | "minimumsag":
                return "MinimumSag"

    raise ValueError(f"Expected remove to be one of: {_TY_REMOVE.__args__}")


def _convert_remove(value, *_):
    match value:
        case "BaseROC":
            return "base"
        case "BestFitSphere":
            return "bfs"
        case "AverageSag":
            return "average"
        case "MinimumSag":
            return "min"


def _validate_bfsoption(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "vol" | "volume" | "minimumvolume":
                return "MinimumVolume"
            case "rms" | "minimumrms":
                return "MinimumRMS"
            case "rms + offset" | "minimumrmswithoffset":
                return "MinimumRMSWithOffset"

    raise ValueError(f"Expected bfs_option to be one of: {_TY_BFS_OPTION.__args__}")


def _convert_bfs_option(value, *_):
    match value:
        case "MinimumVolume":
            return "vol"
        case "MinimumRMS":
            return "rms"
        case "MinimumRMSWithOffset":
            return "rms + offset"


class BaseNscSurfaceSagAnalysis(Analysis[T_Out]):
    """A non-sequential mode surface sag analysis."""

    _setting_metadata = {
        "obj": _NscObjectSettingInfo("ObjectNumber"),
        "face": _NscObjectFaceSettingInfo("FaceNumber"),
        "sampling": _SettingInfo("Sampling", validator=_validate_sampling, converter=_convert_sampling),
        "offset": _SettingInfo("Offset", validator=_validate_lensquantity, converter=_convert_lensquantity),
        "width": _SettingInfo("Width", validator=_validate_lensquantity, converter=_convert_lensquantity),
        "xdec": _SettingInfo("Decenter_X", validator=_validate_lensquantity, converter=_convert_lensquantity),
        "ydec": _SettingInfo("Decenter_Y", validator=_validate_lensquantity, converter=_convert_lensquantity),
        "rotation": _SettingInfo("Rotation", validator=_validate_rotation, converter=_convert_rotation),
        "keep_tilt": _SettingInfo("KeepObjectTilts"),
        "remove": _SettingInfo("RemoveOption", validator=_validate_remove, converter=_convert_remove),
        "bfs_option": _SettingInfo("BestFitSphereOption", validator=_validate_bfsoption, converter=_convert_bfs_option),
        "bfs_reverse": _SettingInfo("BFSReverseDirection"),
        "probe_offset": _SettingInfo(
            "ProbeRayOffset", validator=_validate_lensquantity, converter=_convert_lensquantity
        ),
        "keep_zrd": _SettingInfo("KeepZRD"),
    }

    _only_enabled_for = "nsc"

    def __init__(self, opsys=None, **kwargs):
        """Construct the NSC Surface Sag analysis."""
        super().__init__(AnalysisType.NSCSurfaceSag, opsys, **kwargs)

    @property
    def obj(self) -> NscObject:
        """Object number."""
        return self.settings_view.obj

    @obj.setter
    def obj(self, value: NscObject | int | str):
        self.settings_view.obj = value

    @property
    def face(self) -> NscObjectFace:
        """Selected face of :attr:`NscSurfaceSagAnalysis.obj`."""
        return self.settings_view.face

    @face.setter
    def face(self, value: NscObjectFace | int | str):
        self.settings_view.face = value

    @staticmethod
    def _resolve_surf_argument(
        surf: NscObjectFace | str | None,
        obj: NscObject | int | str | None,
        face: NscObjectFace | int | str | None,
    ) -> tuple[NscObject | int | str | None, NscObjectFace | int | str | None]:
        if surf is None:
            return obj, face
        if obj is not None or face is not None:
            raise ValueError("Specify either surf, or obj and face, but not both.")
        if isinstance(surf, str):
            try:
                obj, face = tuple(int(x.strip()) for x in surf.split("."))
                return obj, face
            except ValueError:
                raise ValueError(f"Expected surf to be a string in the format 'objnum.facenum', got: {surf}")
        return surf.owner, surf

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of probe ray grid used to sample the selected face."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value

    @property
    def rotation(self) -> RealQuantityTy:
        """Rotation of the sampling grid as a :class:`pint.Quantity` in degrees."""
        return self.settings_view.rotation

    @rotation.setter
    def rotation(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.rotation = value

    @property
    def offset(self) -> RealQuantityTy:
        """Offset to apply to all sag data values as a :class:`pint.Quantity` in lens units."""
        return self.settings_view.offset

    @offset.setter
    def offset(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.offset = value

    @property
    def width(self) -> RealQuantityTy:
        """Width of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return self.settings_view.width

    @width.setter
    def width(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.width = value

    @property
    def xdec(self) -> RealQuantityTy:
        """Decenter in x of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return self.settings_view.xdec

    @xdec.setter
    def xdec(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.xdec = value

    @property
    def ydec(self) -> RealQuantityTy:
        """Decenter in y of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return self.settings_view.ydec

    @ydec.setter
    def ydec(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.ydec = value

    @property
    def keep_tilt(self) -> bool:
        """Whether to preserve the object's original x and y tilts."""
        return self.settings_view.keep_tilt

    @keep_tilt.setter
    def keep_tilt(self, value: bool):
        self.settings_view.keep_tilt = value

    @property
    def remove(self) -> Literal["base", "bfs", "average", "min"] | None:
        """Option for removing some type of value from the sag data.

        When setting, this can be any of:

        - ``False`` / "None": switches off removal option.
        - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
        - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion identified
        via `bfs_option`.
        - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
        - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.
        """
        return self.settings_view.remove

    @remove.setter
    def remove(self, value: Literal["base", "bfs", "average", "min"] | None | bool):
        self.settings_view.remove = value

    @property
    def bfs_option(self) -> Literal["vol", "rms", "rms + offset"]:
        """Criterion for BFS fitting, only used when `remove == "bfs"`.

        When setting, this can be any of:

        - "vol": minimum volume best-fit-sphere removal.
        - "rms": minimum rms best-fit-sphere removal.
        - "rms + offset": minimum rms with variable offset best-fit-sphere removal.
        """
        return self.settings_view.bfs_option

    @bfs_option.setter
    def bfs_option(self, value: Literal["vol", "rms", "rms + offset"]):
        self.settings_view.bfs_option = value

    @property
    def bfs_reverse(self) -> bool:
        """Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal."""
        return self.settings_view.bfs_reverse

    @bfs_reverse.setter
    def bfs_reverse(self, value: bool):
        self.settings_view.bfs_reverse = value

    @property
    def probe_offset(self) -> RealQuantityTy:
        """Offset of the probe ray (from the vertex of measured face) as a :class:`pint.Quantity`."""
        return self.settings_view.probe_offset

    @probe_offset.setter
    def probe_offset(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.probe_offset = value

    @property
    def keep_zrd(self) -> bool:
        """Whether to keep the ZRD file generated when tracing the probe rays."""
        return self.settings_view.keep_zrd

    @keep_zrd.setter
    def keep_zrd(self, value: bool):
        self.settings_view.keep_zrd = value


class NscSurfaceSagAnalysis(BaseNscSurfaceSagAnalysis[NscSurfaceSagOutput]):
    """A non-sequential mode surface sag map analysis."""

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: NscObjectFace | str | None = None,
        obj: NscObject | int | str | None = None,
        face: NscObjectFace | int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        offset: ConvertableToRealScalarQuantityTy | None = None,
        width: ConvertableToRealScalarQuantityTy | None = None,
        rotation: ConvertableToRealScalarQuantityTy | None = None,
        xdec: ConvertableToRealScalarQuantityTy | None = None,
        ydec: ConvertableToRealScalarQuantityTy | None = None,
        keep_tilt: bool | None = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool | None = None,
        **_,
    ) -> NscSurfaceSagOutput:
        """Execute the NSC Surface Sag analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.NscObjectFace` | str | None
            Object face to analyse. If specified, `obj` and `face` are set automatically from this face and must not
            also be specified.

            If given as a string, the expected format is "objnum.facenum", for example "3.1" for object 3, face 1.

            Default: None.

        obj : :class:`.NscObject` | int | str | None
            Object number.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.obj` is used.

        face : :class:`.NscObjectFace` | int | str | None
            Face number, or name, of the object to analyse. When a string is given, the face will be looked-up on the
            object using a regular expression search with caseless matching - for example, if the object has a face
            named "1, Front Face" then `face="front"` will match this face.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.face` is used.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.sampling` is used.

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

        remove : Literal["base", "bfs", "average", "min"] | bool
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
        out : :class:`.SurfaceSagOutput`
            An object containing the results from the analysis execution.
        """
        obj, face = self._resolve_surf_argument(surf, obj, face)

        # always ensure that the ShowAs setting is set to Surface for this analysis
        self.TheSettings.ShowAs = get_zosapi_symbol("Analysis.Settings.NSCSurface.NSCSagShowAs.Surface")
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                obj=obj,
                face=face,
                sampling=sampling,
                offset=offset,
                width=width,
                rotation=rotation,
                xdec=xdec,
                ydec=ydec,
                keep_tilt=keep_tilt,
                remove=remove,
                bfs_option=bfs_option,
                bfs_reverse=bfs_reverse,
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_obj: NscObject = settings_cache["obj"]
        stg_face: NscObjectFace = settings_cache["face"]

        meta = NscSurfaceSagExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_obj.get_basic_info(),
            face=stg_face.name,
            remove_option=settings_cache["remove"],
            criterion=settings_cache["bfs_option"],
            reversed=settings_cache["bfs_reverse"],
            lens_units=self.opsys.lens_units,
        )
        return NscSurfaceSagOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        obj: NscObject | int | str | None = None,
        face: int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        offset: ConvertableToRealScalarQuantityTy | None = None,
        width: ConvertableToRealScalarQuantityTy | None = None,
        rotation: ConvertableToRealScalarQuantityTy | None = None,
        xdec: ConvertableToRealScalarQuantityTy | None = None,
        ydec: ConvertableToRealScalarQuantityTy | None = None,
        keep_tilt: bool | None = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the NSC Surface Sag analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        obj : NscObject | int | str | None
            Object to use, can be specified as an :class:`.NscObject` instance, object number, or object name.

            Default: None, meaning this setting will not updated.

        face : int | str | None
            Face number, or name, of the object to analyse. When a string is given, the face will be looked-up on the
            object using a regular expression search with caseless matching - for example, if the object has a face
            named "1, Front Face" then `face="front"` will match this face.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, meaning this setting will not updated.

        offset : :class:`pint.Quantity` | float
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        width : :class:`pint.Quantity` | float
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        rotation : :class:`pint.Quantity` | float
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: None, meaning this setting will not updated.

        xdec : :class:`pint.Quantity` | float
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        ydec : :class:`pint.Quantity` | float
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: None, meaning this setting will not updated.

        remove : str | bool
            Option for removing some type of value from the sag data. This can be any of:

            - ``False`` / "None": switches off removal option.
            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None, meaning this setting will not updated.

        bfs_option : str
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None, meaning this setting will not updated.

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None, meaning this setting will not updated.

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock,
            **filter_none_to_dict(
                obj=obj,
                face=face,
                sampling=sampling,
                offset=offset,
                width=width,
                rotation=rotation,
                xdec=xdec,
                ydec=ydec,
                keep_tilt=keep_tilt,
                remove=remove,
                bfs_option=bfs_option,
                bfs_reverse=bfs_reverse,
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        obj: NscObject | int | str | None = None,
        face: int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        offset: ConvertableToRealScalarQuantityTy | None = None,
        width: ConvertableToRealScalarQuantityTy | None = None,
        rotation: ConvertableToRealScalarQuantityTy | None = None,
        xdec: ConvertableToRealScalarQuantityTy | None = None,
        ydec: ConvertableToRealScalarQuantityTy | None = None,
        keep_tilt: bool | None = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        obj : int | str
            Object number.

            Default: None, meaning this setting will not updated.

        face : int | str | None
            Face number, or name, of the object to analyse. When a string is given, the face will be looked-up on the
            object using a regular expression search with caseless matching - for example, if the object has a face
            named "1, Front Face" then `face="front"` will match this face.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, meaning this setting will not updated.

        offset : :class:`pint.Quantity` | float
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        width : :class:`pint.Quantity` | float
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        rotation : :class:`pint.Quantity` | float
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        xdec : :class:`pint.Quantity` | float
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        ydec : :class:`pint.Quantity` | float
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: None, meaning this setting will not updated.

        remove : str | bool
            Option for removing some type of value from the sag data. This can be any of:

            - ``False`` / "None": switches off removal option.
            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None, meaning this setting will not updated.

        bfs_option : str
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None, meaning this setting will not updated.

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None, meaning this setting will not updated.

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                obj=obj,
                face=face,
                sampling=sampling,
                offset=offset,
                width=width,
                rotation=rotation,
                xdec=xdec,
                ydec=ydec,
                keep_tilt=keep_tilt,
                remove=remove,
                bfs_option=bfs_option,
                bfs_reverse=bfs_reverse,
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        ) as settings_view:
            yield settings_view


def _validate_mode(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "x" | "x_crosssection":
                return "X_CrossSection"
            case "y" | "y_crosssection":
                return "Y_CrossSection"

    raise ValueError(f"Expected mode to be one of: 'x' or 'y'")


def _convert_mode(value, *_):
    match value:
        case "X_CrossSection":
            return "x"
        case "Y_CrossSection":
            return "y"


class NscSurfaceSagCrossAnalysis(BaseNscSurfaceSagAnalysis[NscSurfaceSagCrossOutput]):
    """A non-sequential mode surface sag cross-section analysis."""

    _setting_metadata = {
        **BaseNscSurfaceSagAnalysis._setting_metadata,
        "mode": _SettingInfo("ShowAs", validator=_validate_mode, converter=_convert_mode),
    }

    def __init__(self, opsys=None, **kwargs):
        """Construct the NSC Surface Sag Cross analysis."""
        super().__init__(opsys=opsys, **kwargs)
        self.mode = "x"  # default to x cross-section

    @property
    def mode(self) -> Literal["x", "y"]:
        """Direction of the cross-section, either 'x' or 'y'."""
        return self.settings_view.mode

    @mode.setter
    def mode(self, value: Literal["x", "y"]):
        self.settings_view.mode = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: NscObjectFace | str | None = None,
        obj: NscObject | int | str | None = None,
        face: NscObjectFace | int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        mode: Literal["x", "y"] | None = None,
        offset: ConvertableToRealScalarQuantityTy | None = None,
        width: ConvertableToRealScalarQuantityTy | None = None,
        rotation: ConvertableToRealScalarQuantityTy | None = None,
        xdec: ConvertableToRealScalarQuantityTy | None = None,
        ydec: ConvertableToRealScalarQuantityTy | None = None,
        keep_tilt: bool | None = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool | None = None,
        **_,
    ) -> NscSurfaceSagCrossOutput:
        """Execute the NSC Surface Sag analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.NscObjectFace` | str | None
            Object face to analyse. If specified, `obj` and `face` are set automatically from this face and must not
            also be specified.

            If given as a string, the expected format is "objnum.facenum", for example "3.1" for object 3, face 1.

            Default: None.

        obj : :class:`.NscObject` | int | str | None
            Object number or name.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.obj` is used.

        face : :class:`.NscObjectFace` | int | str | None
            Face number, or name, of the object to analyse. When a string is given, the face will be looked-up on the
            object using a regular expression search with caseless matching - for example, if the object has a face
            named "1, Front Face" then `face="front"` will match this face.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.face` is used.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.sampling` is used.

        mode : str
            Mode of computation, can be: "x" for X cross-section, "y" for Y cross-section.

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

        remove : Literal["base", "bfs", "average", "min"] | bool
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
        out : :class:`.NscSurfaceSagCrossOutput`
            An object containing the results from the analysis execution.
        """
        obj, face = self._resolve_surf_argument(surf, obj, face)

        if mode is None and self.mode not in ("x", "y"):
            mode = "x"  # default to x if not specified and not set in settings
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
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
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_obj: NscObject = settings_cache["obj"]
        stg_face: NscObjectFace = settings_cache["face"]

        meta = NscSurfaceSagCrossExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_obj.get_basic_info(),
            face=stg_face.name,
            axis=settings_cache["mode"],
            angle=settings_cache["rotation"],
            remove_option=settings_cache["remove"],
            criterion=settings_cache["bfs_option"],
            reversed=settings_cache["bfs_reverse"],
            lens_units=self.opsys.lens_units,
        )
        return NscSurfaceSagCrossOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        obj: NscObject | int | str | None = None,
        face: int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        mode: Literal["x", "y"] | None = None,
        offset: ConvertableToRealScalarQuantityTy | None = None,
        width: ConvertableToRealScalarQuantityTy | None = None,
        rotation: ConvertableToRealScalarQuantityTy | None = None,
        xdec: ConvertableToRealScalarQuantityTy | None = None,
        ydec: ConvertableToRealScalarQuantityTy | None = None,
        keep_tilt: bool | None = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the NSC Surface Sag analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        obj : NscObject | int | str | None
            Object to use, can be specified as an :class:`.NscObject` instance, object number, or object name.

            Default: None, meaning this setting will not updated.

        face : int | str | None
            Face number, or name, of the object to analyse. When a string is given, the face will be looked-up on the
            object using a regular expression search with caseless matching - for example, if the object has a face
            named "1, Front Face" then `face="front"` will match this face.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, meaning this setting will not updated.

        mode : str
            Mode of computation, can be: "surface" for full 2D sag profile, "x" for X cross-section,
            "y" for Y cross-section.

            Default: None, meaning this setting will not updated.

        offset : :class:`pint.Quantity` | float
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        width : :class:`pint.Quantity` | float
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        rotation : :class:`pint.Quantity` | float
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: None, meaning this setting will not updated.

        xdec : :class:`pint.Quantity` | float
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        ydec : :class:`pint.Quantity` | float
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: None, meaning this setting will not updated.

        remove : str | bool
            Option for removing some type of value from the sag data. This can be any of:

            - ``False`` / "None": switches off removal option.
            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None, meaning this setting will not updated.

        bfs_option : str
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None, meaning this setting will not updated.

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None, meaning this setting will not updated.

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock,
            **filter_none_to_dict(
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
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        obj: NscObject | int | str | None = None,
        face: int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        mode: Literal["x", "y"] | None = None,
        offset: ConvertableToRealScalarQuantityTy | None = None,
        width: ConvertableToRealScalarQuantityTy | None = None,
        rotation: ConvertableToRealScalarQuantityTy | None = None,
        xdec: ConvertableToRealScalarQuantityTy | None = None,
        ydec: ConvertableToRealScalarQuantityTy | None = None,
        keep_tilt: bool | None = None,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        obj : int | str
            Object number.

            Default: None, meaning this setting will not updated.

        face : int | str | None
            Face number, or name, of the object to analyse. When a string is given, the face will be looked-up on the
            object using a regular expression search with caseless matching - for example, if the object has a face
            named "1, Front Face" then `face="front"` will match this face.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, meaning this setting will not updated.

        mode : str
            Mode of computation, can be: "surface" for full 2D sag profile, "x" for X cross-section,
            "y" for Y cross-section.

            Default: None, meaning this setting will not updated.

        offset : :class:`pint.Quantity` | float
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        width : :class:`pint.Quantity` | float
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        rotation : :class:`pint.Quantity` | float
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        xdec : :class:`pint.Quantity` | float
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        ydec : :class:`pint.Quantity` | float
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, meaning this setting will not updated.

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: None, meaning this setting will not updated.

        remove : str | bool
            Option for removing some type of value from the sag data. This can be any of:

            - ``False`` / "None": switches off removal option.
            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None, meaning this setting will not updated.

        bfs_option : str
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None, meaning this setting will not updated.

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None, meaning this setting will not updated.

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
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
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        ) as settings_view:
            yield settings_view
