# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Conversion of sequential lens systems to non-sequential components."""

from contextlib import contextmanager
from io import StringIO
import logging
import numbers
from typing import Generator, Iterable, Literal, cast

from rich.console import Console

from .. import Quantity
from .._setting_info import (
    _convert_lensquantity,
    _SettingInfo,
    _SurfaceSettingInfo,
    _validate_lensquantity,
)
from ..enums.conn import LicenseType
from ..enums.logs import ActionSystemStatusLogVerbosity
from ..enums.nscobjects import NscObjectType
from ..enums.tools import ToolType
from ..env import _DETAIL_LOG_LEVEL, logdetail
from ..opsys import NscSystem, SeqSystem
from ..results.outputs.tools.convert_to_nsc import (
    ConvertToNscExecMetadata,
    ConvertToNscOutput,
)
from ..surfaces import Surface
from ..task import SettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.net import get_zosapi_symbol
from ..utilities.reqs import requires_zos_license
from ..versioning import AZOSVersion
from .tool import Tool

logger = logging.getLogger(__name__)


def _was_opsys_converted(opsys) -> bool:
    return isinstance(opsys, NscSystem) or opsys.TheSystem.Mode == get_zosapi_symbol("SystemType.NonSequential")


def _validate_first_surf(surf, opsys, sview: SettingsView):
    if _was_opsys_converted(opsys):
        if isinstance(surf, Surface):
            return surf.number
        return surf  # No validation needed after conversion

    surf_obj = _SurfaceSettingInfo._validate_surf(surf, opsys)
    last_surf = cast(Surface, sview.last_surf)
    if surf_obj.number > last_surf.number:
        raise ValueError(f"First surface ({surf_obj.number}) must be before last surface " f"({last_surf.number}).")
    return surf_obj.number


def _validate_last_surf(surf, opsys, sview: SettingsView):
    if _was_opsys_converted(opsys):
        if isinstance(surf, Surface):
            return surf.number
        return surf  # No validation needed after conversion

    if isinstance(surf, numbers.Integral):
        surf = min(surf, opsys.num_surfaces - 1)

    surf_obj = _SurfaceSettingInfo._validate_surf(surf, opsys)
    first_surf = cast(Surface, sview.first_surf)
    if surf_obj.number < first_surf.number:
        raise ValueError(f"Last surface ({surf_obj.number}) must be after first surface " f"({first_surf.number}).")
    return min(surf_obj.number + 1, opsys.num_surfaces)


def _convert_first_surf(surf, opsys, *_):
    if _was_opsys_converted(opsys):
        return surf  # No conversion needed after conversion

    return _SurfaceSettingInfo._convert_surf(surf, opsys, *_)


def _convert_last_surf(surf, opsys, *_):
    if _was_opsys_converted(opsys):
        return surf  # No conversion needed after conversion

    if isinstance(surf, numbers.Integral):
        surf = min(surf, opsys.num_surfaces - 1)

    return _SurfaceSettingInfo._convert_surf(surf, opsys, *_)


def _validate_create_sources_detectors(value, opsys, sview: SettingsView):
    value = bool(value)
    if value and not _was_opsys_converted(opsys):
        logger.debug(
            "Setting FirstSurface and LastSurface to cover entire system " "as CreateSourcesAndDetectors is True."
        )
        sview.first_surf = 1
        sview.last_surf = opsys.num_surfaces
    return value


def _validate_stop_mech_hwidth(value, opsys: SeqSystem, *_):
    if value is None:  # allowed such that linked flag can disable Stop conversion
        return None

    if _was_opsys_converted(opsys):  # No validation needed after conversion
        if isinstance(value, Quantity):
            return value.m
        return value

    if isinstance(value, str):
        if value.casefold() == "none":
            return None
        if value.casefold() == "auto":
            return _validate_lensquantity(opsys.stop_surface.mech_sdia.value * 1.1, opsys, *_)

    value = _validate_lensquantity(value, opsys, *_)
    if value <= opsys.stop_surface.mech_sdia.value.m:
        raise ValueError(
            "Stop mechanical half-width must be greater than the stop surface "
            f"mechanical semi-diameter ({opsys.stop_surface.mech_sdia.value:~P})"
        )
    return value


def _convert_stop_mech_hwidth(value, opsys, sview: SettingsView):
    if not sview.ConvertStopToNSCAperture:
        return None

    return _convert_lensquantity(value, opsys, sview)


_TY_HIGH_FIDELITY_RESOLUTION = Literal[
    "33x33",
    "65x65",
    "129x129",
    "257x257",
    "513x513",
    "1025x1025",
    "2049x2049",
]


def _validate_high_fidelity_resolution(value, *_):
    if value not in _TY_HIGH_FIDELITY_RESOLUTION.__args__:
        raise ValueError(f"Expected high fidelity resolution must be one of {_TY_HIGH_FIDELITY_RESOLUTION.__args__}")
    return f"S_{value}"


def _convert_high_fidelity_resolution(value: str, *_) -> str:
    return value.removeprefix("S_")


class ConvertToNSCTool(Tool):
    """A tool to convert sequential lens systems to non-sequential components."""

    _setting_metadata = {
        "first_surf": _SettingInfo("FirstSurface", validator=_validate_first_surf, converter=_convert_first_surf),
        "last_surf": _SettingInfo("LastSurface", validator=_validate_last_surf, converter=_convert_last_surf),
        "ignore_err": _SettingInfo("IgnoreErrors"),
        "convert_system": _SettingInfo("ConvertFileToNSC"),
        "create_sources_detectors": _SettingInfo(
            "CreateSourcesAndDetectors",
            validator=_validate_create_sources_detectors,
        ),
        "to_global_coords": _SettingInfo("ConvertToGlobalCoordinates"),
        "stop_mech_hwidth": _SettingInfo(
            "StopMechanicalHalfWidth",
            validator=_validate_stop_mech_hwidth,  # pyright: ignore[reportArgumentType]
            converter=_convert_stop_mech_hwidth,
            linked_flag="ConvertStopToNSCAperture",
        ),
        "overfill_factor": _SettingInfo("OverfillFactor"),
        "high_fidelity_resolution": _SettingInfo(
            "HighFidelityResolution",
            validator=_validate_high_fidelity_resolution,
            converter=_convert_high_fidelity_resolution,
            linked_flag="HighFidelityConversion",
            min_version=AZOSVersion("25R2"),
        ),
    }

    _only_enabled_for = "seq"

    _action_severity = ActionSystemStatusLogVerbosity.FullSystemChanges

    @requires_zos_license(LicenseType.ProfessionalEdition, feature_name="ConvertToNSCTool")
    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.ConvertToNSCGroup, opsys)

    @property
    def first_surf(self) -> Surface:
        """The first surface of the lens group to be converted."""
        return self.settings_view.first_surf

    @first_surf.setter
    def first_surf(self, value: Surface | str | int):
        self.settings_view.first_surf = value

    @property
    def last_surf(self) -> Surface:
        """The last surface of the lens group to be converted."""
        return self.settings_view.last_surf

    @last_surf.setter
    def last_surf(self, value: Surface | str | int):
        self.settings_view.last_surf = value

    @property
    def ignore_err(self) -> bool:
        """Whether errors generated by the conversion are ignored."""
        return self.settings_view.ignore_err

    @ignore_err.setter
    def ignore_err(self, value: bool):
        self.settings_view.ignore_err = value

    @property
    def convert_system(self) -> bool:
        """Whether to perform a conversion of the underlying system to a :class:`.NscSystem`."""
        return self.settings_view.convert_system

    @convert_system.setter
    def convert_system(self, value: bool):
        self.settings_view.convert_system = value

    @property
    def create_sources_detectors(self) -> bool:
        """Whether to create sources and detectors in the NSC system."""
        return self.settings_view.create_sources_detectors

    @create_sources_detectors.setter
    def create_sources_detectors(self, value: bool):
        self.settings_view.create_sources_detectors = value

    @property
    def to_global_coords(self) -> bool:
        """Whether to convert surface positions to global coordinates."""
        return self.settings_view.to_global_coords

    @to_global_coords.setter
    def to_global_coords(self, value: bool):
        self.settings_view.to_global_coords = value

    @property
    def stop_mech_hwidth(self) -> RealQuantityTy:
        """The mechanical half-width of the stop in the NSC system."""
        return self.settings_view.stop_mech_hwidth

    @stop_mech_hwidth.setter
    def stop_mech_hwidth(self, value: ConvertableToRealScalarQuantityTy | Literal["auto", "none"]):
        self.settings_view.stop_mech_hwidth = value

    @property
    def overfill_factor(self) -> float:
        """The overfill factor for sources in the NSC system."""
        return self.settings_view.overfill_factor

    @overfill_factor.setter
    def overfill_factor(self, value: float):
        self.settings_view.overfill_factor = value

    @property
    def high_fidelity_resolution(self) -> _TY_HIGH_FIDELITY_RESOLUTION:
        """The high fidelity resolution for surface to Grid Sag Surface object conversion.

        This can be any of: '33x33', '65x65', '129x129', '257x257', '513x513', '1025x1025', '2049x2049'.
        """
        return self.settings_view.high_fidelity_resolution

    @high_fidelity_resolution.setter
    def high_fidelity_resolution(self, value: _TY_HIGH_FIDELITY_RESOLUTION):
        self.settings_view.high_fidelity_resolution = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        first_surf: Surface | str | int | None = None,
        last_surf: Surface | str | int | None = None,
        ignore_err: bool | None = None,
        convert_system: bool | None = None,
        create_sources_detectors: bool | None = None,
        to_global_coords: bool | None = None,
        stop_mech_hwidth: ConvertableToRealScalarQuantityTy | Literal["auto", "none"] | None = None,
        overfill_factor: float | None = None,
        high_fidelity_resolution: _TY_HIGH_FIDELITY_RESOLUTION | None = None,
        **_,
    ) -> ConvertToNscOutput:
        """Execute the conversion with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        first_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        last_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        ignore_err : bool
            Whether errors generated by the conversion are ignored.

            Default: None, such that the current value of this setting is used.

        convert_system : bool
            Whether to perform a conversion of the underlying system to a :class:`.NscSystem`.

            Default: None, such that the current value of this setting is used.

        create_sources_detectors : bool
            Whether to create sources and detectors in the NSC system.

            Default: None, such that the current value of this setting is used.

        to_global_coords : bool
            Whether to convert surface positions to global coordinates.

            Default: None, such that the current value of this setting is used.

        stop_mech_hwidth : :class:`pint.Quantity` | float | int | str | {"auto", "none"}
            The mechanical half-width of the stop in the NSC system.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            If set to "auto", the mechanical half-width will be determined automatically by the tool.

            If set to "none", the STOP will not be converted to a NSC stop aperture.

            Default: None, such that the current value of this setting is used.

        overfill_factor : float
            The overfill factor for sources in the NSC system.

            Default: None, such that the current value of this setting is used.

        high_fidelity_resolution : {'33x33', '65x65', '129x129', '257x257', '513x513', '1025x1025', '2049x2049'}
            The high fidelity resolution for surface to Grid Sag Surface object conversion.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.ConvertToNscOutput`
            The output object containing information about the conversion.
        """
        if isinstance(self.opsys, NscSystem):
            raise RuntimeError(f"The system '{self.opsys.name}' was already converted to a pure NscSystem!")

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                first_surf=first_surf,
                last_surf=last_surf,
                ignore_err=ignore_err,
                convert_system=convert_system,
                create_sources_detectors=create_sources_detectors,
                to_global_coords=to_global_coords,
                stop_mech_hwidth=stop_mech_hwidth,
                overfill_factor=overfill_factor,
                high_fidelity_resolution=high_fidelity_resolution,
            ),
        )

        opsys = self.opsys
        settings_cache = self.get_last_settings()
        if settings_cache.get("convert_system", self.convert_system):
            # If system was converted, dynamically change the opsys to NscSystem
            opsys._switch_cls_type()
            if title := self.opsys.title:
                opsys.title = title + " (NSC)"
            logger.info(
                "The system '%s' has been converted to a NscSystem object.\n\nNote: if you used the "
                "type-hint 'SeqSystem' for any reference to this system object, you may want to change "
                "it now to 'NscSystem' to avoid type-checking issues and enhance any code-completion.",
                opsys.name,
            )

            if logger.isEnabledFor(_DETAIL_LOG_LEVEL):
                try:
                    tables = opsys.tabulate(show=False, leading=0)
                    console = Console(file=StringIO(), record=True)
                    console.print(*tables.values())
                    rendered = console.export_text()
                    logdetail(logger, "%s", rendered, extra={"renderable": True})
                except Exception as ex:
                    logger.warning("Failed to tabulate converted NSC system: %s", ex)

        warn_no_stop = False
        if smhw := settings_cache.get("stop_mech_hwidth", self.stop_mech_hwidth):
            if smhw != "none":
                if self.TheTool.StopObjectNumber <= 0:
                    warn_no_stop = True
                else:
                    if isinstance(opsys, NscSystem):
                        maybe_stop = opsys[self.TheTool.StopObjectNumber]
                        warn_no_stop = maybe_stop.obj_type not in (
                            NscObjectType.StopElliptical,
                            NscObjectType.StopRectangular,
                            NscObjectType.Annulus,
                            NscObjectType.RectangularPipe,
                        )

            if warn_no_stop:
                logger.warning(
                    "The stop mechanical half-width value (%s) was ignored as no Stop aperture "
                    "object was created in the converted NSC system.",
                    self.stop_mech_hwidth,
                )

        num_sources = 0
        num_detectors = 0
        num_grid_sag_surfs = 0
        stop_object = None
        if isinstance(opsys, NscSystem):
            num_sources = sum(1 for obj in opsys if obj.is_source)
            num_detectors = sum(1 for obj in opsys if obj.is_detector)
            num_grid_sag_surfs = sum(1 for obj in opsys if obj.obj_type == NscObjectType.GridSagSurface)
            if not warn_no_stop and self.TheTool.StopObjectNumber > 0:
                stop_object = opsys[self.TheTool.StopObjectNumber]

        meta = ConvertToNscExecMetadata(
            **base_meta.asdict(),
            num_sources=num_sources,
            num_detectors=num_detectors,
            num_grid_sag_surfs=num_grid_sag_surfs,
            stop_object=stop_object.get_basic_info() if stop_object else None,
        )
        return ConvertToNscOutput(opsys, meta, name=name)  # pyright: ignore[reportArgumentType]

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        first_surf: Surface | str | int | None = None,
        last_surf: Surface | str | int | None = None,
        ignore_err: bool | None = None,
        convert_system: bool | None = None,
        create_sources_detectors: bool | None = None,
        to_global_coords: bool | None = None,
        stop_mech_hwidth: ConvertableToRealScalarQuantityTy | Literal["auto", "none"] | None = None,
        overfill_factor: float | None = None,
        high_fidelity_resolution: _TY_HIGH_FIDELITY_RESOLUTION | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Convert to NSC settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        first_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        last_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        ignore_err : bool
            Whether errors generated by the conversion are ignored.

            Default: None, meaning this setting will not be updated.

        convert_system : bool
            Whether to perform a conversion of the underlying system to a :class:`.NscSystem`.

            Default: None, meaning this setting will not be updated.

        create_sources_detectors : bool
            Whether to create sources and detectors in the NSC system.

            Default: None, meaning this setting will not be updated.

        to_global_coords : bool
            Whether to convert surface positions to global coordinates.

            Default: None, meaning this setting will not be updated.

        stop_mech_hwidth : :class:`pint.Quantity` | float | int | str | {"auto", "none"}
            The mechanical half-width of the stop in the NSC system.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            If set to "auto", the mechanical half-width will be determined automatically by the tool.

            If set to "none", the STOP will not be converted to a NSC stop aperture.

            Default: None, meaning this setting will not be updated.

        overfill_factor : float
            The overfill factor for sources in the NSC system.

            Default: None, meaning this setting will not be updated.

        high_fidelity_resolution : {'33x33', '65x65', '129x129', '257x257', '513x513', '1025x1025', '2049x2049'}
            The high fidelity resolution for surface to Grid Sag Surface object conversion.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                first_surf=first_surf,
                last_surf=last_surf,
                ignore_err=ignore_err,
                convert_system=convert_system,
                create_sources_detectors=create_sources_detectors,
                to_global_coords=to_global_coords,
                stop_mech_hwidth=stop_mech_hwidth,
                overfill_factor=overfill_factor,
                high_fidelity_resolution=high_fidelity_resolution,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        first_surf: Surface | str | int | None = None,
        last_surf: Surface | str | int | None = None,
        ignore_err: bool | None = None,
        convert_system: bool | None = None,
        create_sources_detectors: bool | None = None,
        to_global_coords: bool | None = None,
        stop_mech_hwidth: ConvertableToRealScalarQuantityTy | Literal["auto", "none"] | None = None,
        overfill_factor: float | None = None,
        high_fidelity_resolution: _TY_HIGH_FIDELITY_RESOLUTION | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        first_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        last_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        ignore_err : bool
            Whether errors generated by the conversion are ignored.

            Default: None, meaning this setting will not be updated.

        convert_system : bool
            Whether to perform a conversion of the underlying system to a :class:`.NscSystem`.

            Default: None, meaning this setting will not be updated.

        create_sources_detectors : bool
            Whether to create sources and detectors in the NSC system.

            Default: None, meaning this setting will not be updated.

        to_global_coords : bool
            Whether to convert surface positions to global coordinates.

            Default: None, meaning this setting will not be updated.

        stop_mech_hwidth : :class:`pint.Quantity` | float | int | str | {"auto", "none"}
            The mechanical half-width of the stop in the NSC system.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            If set to "auto", the mechanical half-width will be determined automatically by the tool.

            If set to "none", the STOP will not be converted to a NSC stop aperture.

            Default: None, meaning this setting will not be updated.

        overfill_factor : float
            The overfill factor for sources in the NSC system.

            Default: None, meaning this setting will not be updated.

        high_fidelity_resolution : {'33x33', '65x65', '129x129', '257x257', '513x513', '1025x1025', '2049x2049'}
            The high fidelity resolution for surface to Grid Sag Surface object conversion.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                first_surf=first_surf,
                last_surf=last_surf,
                ignore_err=ignore_err,
                convert_system=convert_system,
                create_sources_detectors=create_sources_detectors,
                to_global_coords=to_global_coords,
                stop_mech_hwidth=stop_mech_hwidth,
                overfill_factor=overfill_factor,
                high_fidelity_resolution=high_fidelity_resolution,
            ),
        ) as settings_view:
            yield settings_view
