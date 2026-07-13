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

"""Non-sequential surface analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal
import warnings

from .. import Quantity
from .._setting_info import _convert_lensquantity, _SettingInfo, _validate_lensquantity
from ..enums.analyses import AnalysisType
from ..task import ConfigSettingsView
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .analysis import Analysis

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
_TY_MODE = Literal["surface", "x", "y"]
_TY_REMOVE = Literal["none", "base", "bfs", "average", "min"]
_TY_BFS_OPTION = Literal["vol", "rms", "rms + offset"]


def _validate_sampling(value, *_):
    if value not in _TY_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING.__args__}")
    return f"S_{value}"


def _convert_sampling(value, *_):
    return value.removeprefix("S_")


def _validate_mode(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "surface":
                return "Surface"
            case "x" | "x_crosssection":
                return "X_CrossSection"
            case "y" | "y_crosssection":
                return "Y_CrossSection"

    raise ValueError(f"Expected mode to be one of: {_TY_MODE.__args__}")


def _convert_mode(value, *_):
    match value:
        case "Surface" | "Contour" | "GreyScale" | "InverseGreyScale" | "FalseColor" | "InverseFalseColor":
            return "surface"
        case "X_CrossSection":
            return "x"
        case "Y_CrossSection":
            return "y"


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


class NscSurfaceSagAnalysis(Analysis):
    """A non-sequential mode surface sag analysis."""

    _setting_metadata = {
        "obj": _SettingInfo("ObjectNumber"),
        "face": _SettingInfo("FaceNumber"),
        "sampling": _SettingInfo("Sampling", validator=_validate_sampling, converter=_convert_sampling),
        "mode": _SettingInfo("ShowAs", validator=_validate_mode, converter=_convert_mode),
        "offset": _SettingInfo("Offset", validator=_validate_lensquantity, converter=_convert_lensquantity),
        "width": _SettingInfo("Width", validator=_validate_lensquantity, converter=_convert_lensquantity),
        "rotation": _SettingInfo("Rotation", validator=_validate_rotation, converter=_convert_rotation),
        "xdec": _SettingInfo("Decenter_X", validator=_validate_lensquantity, converter=_convert_lensquantity),
        "ydec": _SettingInfo("Decenter_Y", validator=_validate_lensquantity, converter=_convert_lensquantity),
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
    def obj(self) -> int:
        """Object number."""
        return self.settings_view.obj

    @obj.setter
    def obj(self, value: int):
        self.settings_view.obj = value

    @property
    def face(self) -> int:
        """Face number of selected :attr:`NscSurfaceSagAnalysis.obj`."""
        return self.settings_view.face

    @face.setter
    def face(self, value: int):
        self.settings_view.face = value

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of probe ray grid used to sample the selected face."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value

    @property
    def mode(self) -> str:
        """Mode of computation."""
        return self.settings_view.mode

    @mode.setter
    def mode(self, value: Literal["surface", "x", "y"]):
        self.settings_view.mode = value

    @property
    def offset(self) -> Quantity:
        """Offset to apply to all sag data values as a :class:`pint.Quantity` in lens units."""
        return self.settings_view.offset

    @offset.setter
    def offset(self, value: Quantity | float):
        self.settings_view.offset = value

    @property
    def width(self) -> Quantity:
        """Width of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return self.settings_view.width

    @width.setter
    def width(self, value: Quantity | float):
        self.settings_view.width = value

    @property
    def rotation(self) -> Quantity:
        """Rotation of the sampling grid as a :class:`pint.Quantity` in degrees."""
        return self.settings_view.rotation

    @rotation.setter
    def rotation(self, value: Quantity | float):
        self.settings_view.rotation = value

    @property
    def xdec(self) -> Quantity:
        """Decenter in x of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return self.settings_view.xdec

    @xdec.setter
    def xdec(self, value: Quantity | float):
        self.settings_view.xdec = value

    @property
    def ydec(self) -> Quantity:
        """Decenter in y of the sampling grid as a :class:`pint.Quantity` in lens units."""
        return self.settings_view.ydec

    @ydec.setter
    def ydec(self, value: Quantity | float):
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
    def bfs_option(self):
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
    def probe_offset(self) -> Quantity:
        """Offset of the probe ray (from the vertex of measured face) as a :class`pint.Quantity`."""
        return self.settings_view.probe_offset

    @probe_offset.setter
    def probe_offset(self, value: Quantity | float):
        self.settings_view.probe_offset = value

    @property
    def keep_zrd(self) -> bool:
        """Whether to keep the ZRD file generated when tracing the probe rays."""
        return self.settings_view.keep_zrd

    @keep_zrd.setter
    def keep_zrd(self, value: bool):
        self.settings_view.keep_zrd = value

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
        probe_offset: Quantity | float = None,
        keep_zrd: bool = None,
    ):
        """Validate and pre-process kwargs to pass to base methods."""
        kwargs = filter_none_to_dict(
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
        )

        if kwargs.get("keep_tilt"):
            if kwargs.get("remove", "None") != "None":
                raise ValueError("remove cannot be specified when keep_tilt is True")

            self.remove = False
        if kwargs.get("bfs_option") and "bfs" not in (self.remove, kwargs.get("remove")):
            raise ValueError('bfs_option can only be specified when remove="bfs"')
        if kwargs.get("bfs_reverse"):
            if "bfs" not in (self.remove, kwargs.get("remove")):
                raise ValueError('bfs_option can only be specified when remove="bfs"')
            if "vol" not in (self.bfs_option, kwargs.get("bfs_option")):
                warnings.warn("Ignoring bfs_reverse as bfs_option is not minimum volume")

        return kwargs

    def run(
        self,
        name: str = None,
        *,
        show_progress: bool = False,
        obj: int = None,
        face: int = None,
        sampling: _TY_SAMPLING = None,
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
        probe_offset: Quantity | float = None,
        keep_zrd: bool = None,
    ):
        """Execute the NSC Surface Sag analysis with the specified settings.

        Parameters
        ----------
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
            name=name,
            show_progress=show_progress,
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
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        )

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        obj: int = None,
        face: int = None,
        sampling: _TY_SAMPLING = None,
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
        probe_offset: Quantity | float = None,
        keep_zrd: bool = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the NSC Surface Sag analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        obj : int
            Object number.

            Default: None, meaning this setting will not updated.

        face : int
            Face number of the object to analyse.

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
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        obj: int = None,
        face: int = None,
        sampling: _TY_SAMPLING = None,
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
        probe_offset: Quantity | float = None,
        keep_zrd: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        obj : int
            Object number.

            Default: None, meaning this setting will not updated.

        face : int
            Face number of the object to analyse.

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
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            ),
        ):
            yield
